"""Fosforlu kalem arayüzü: trchunk'a soru sor, yanıtın dayandığı parçaları belgede işaretli gör.

    .venv\\Scripts\\python.exe arayuz\\sunucu.py            # http://127.0.0.1:8790

Yalnız bu bilgisayardan erişilir. Deneylerle aynı ayarlar kullanılır (configs/selected.yaml,
C6 için configs/ablations/full.yaml). Tek fark: deneyler bölüm bölüm, burası bütün belgelerde arar.
Deney önbelleği (cache/embeddings.sqlite) yalnız okunur; yeni vektörler cache/arayuz.sqlite'a yazılır.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sqlite3
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from trchunk.config import PROJECT_ROOT, load_config, selected_overrides
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation.abstention import is_abstention
from trchunk.evaluation.retrieval import retrieval_metrics
from trchunk.generation.answer import NO_ANSWER, AnswerGenerator
from trchunk.retrieval.embedding import Embedder, EmbeddingCache
from trchunk.retrieval.index import ChunkIndex
from trchunk.run import RANK_DEPTH, build_chunker, load_tokenizer, select_context, set_tokenizer
from trchunk.text import tokens

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/results.js": ("results.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
METHODS = {
    "C1": "Sabit boyutlu", "C2": "Özyinelemeli", "C3": "Cümle tabanlı",
    "C4": "Anlamsal", "C5": "Yapı tabanlı", "C6": "Uyarlanabilir",
}
EXAMPLES = ["q053", "q255", "q084", "q223"]  # doğrulama bölümünden; sonuncusunun yanıtı belgede yok
MAX_QUESTION = 1000
FINAL = PROJECT_ROOT / "docs/final"
FEATURES = {"structural_density": "yapı yoğunluğu", "table_ratio": "tablo oranı", "topic_transition_density": "konu geçişi yoğunluğu",
            "sentence_boundary_count": "cümle sınırı", "token_count": "token sayısı"}


def read_csv(path: Path) -> list[dict]:
    """Sayı gibi görünen hücreler sayıya, boş hücreler None'a çevrilir."""
    def value(text: str):
        if text == "":
            return None
        try:
            return float(text)
        except ValueError:
            return text
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def read_markdown_table(path: Path) -> list[list[str]]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for i, line in enumerate(lines) if i != 1]


def decimal(value: float) -> str:
    return f"{value:.2f}".replace(".", ",") if isinstance(value, float) else f"{value:,}".replace(",", ".")


def rule_text(rule: dict, features: dict) -> str:
    parts = []
    for name, checks in rule["when"].items():
        for op, limit in checks.items():
            words = {"gte": "en az", "gt": "üstünde", "lt": "altında", "lte": "en çok", "eq": "eşit"}[op]
            parts.append(f"{FEATURES.get(name, name)} {decimal(features[name])} ({words} {decimal(limit)})")
    return ", ".join(parts)


class LayeredCache(EmbeddingCache):
    """Deney önbelleğinden okur, yeni vektörleri kendi dosyasına yazar."""

    def __init__(self, base: Path, own: Path):
        super().__init__(own)
        self._base = sqlite3.connect(f"{base.as_uri()}?mode=ro", uri=True) if base.exists() else None

    def get_many(self, keys):
        keys = list(keys)
        found = super().get_many(keys)
        if self._base is not None:
            missing = [k for k in keys if k not in found]
            own, self._conn = self._conn, self._base
            try:
                found.update(super().get_many(missing))
            finally:
                self._conn = own
        return found


class Engine:
    """Modeller ve indeksler. GPU ve SQLite işleri tek iş parçacığında, sırayla çalışır."""

    def __init__(self):
        self.docs = {d.doc_id: d for d in load_documents(PROJECT_ROOT / "data/documents.jsonl")}
        self.titles = json.loads((HERE / "basliklar.json").read_text(encoding="utf-8"))
        self.questions = load_questions(PROJECT_ROOT / "data/questions.jsonl")
        self.by_text = {q["question"].strip(): q for q in self.questions}
        splits = json.loads((PROJECT_ROOT / "data/splits.json").read_text(encoding="utf-8"))
        self.split = {doc_id: name for name in ("train", "validation", "test") for doc_id in splits[name]}
        self.recorded: dict[str, list[dict]] = {}
        for row in read_csv(FINAL / "per_question.csv"):
            self.recorded.setdefault(row["qid"], []).append(row)
        self.configs = {m: load_config(PROJECT_ROOT / "configs/ablations/full.yaml") if m == "C6"
                        else load_config(overrides=selected_overrides(m)) for m in METHODS}
        self.indexes: dict[str, ChunkIndex] = {}
        self.sizes: dict[str, dict[str, int]] = {}
        self.llm_state, self.busy, self.error = "bekliyor", "Başlıyor", None
        self.embedder: Embedder | None = None
        self.generator: AnswerGenerator | None = None
        self.worker = ThreadPoolExecutor(max_workers=1)

    def warm_up(self, method: str) -> None:
        try:
            self._index(method)
            self.busy = "Sorgu modeli yükleniyor"
            self.embedder.warm_up()
            self._llm()
        except Exception as error:  # arama yine çalışabilir; sebebi ekranda görünsün
            traceback.print_exc()
            self.error = f"{type(error).__name__}: {error}"
        finally:
            self.busy = None

    def _prepare(self) -> None:
        if self.embedder is None:
            cfg = load_config()
            model = cfg["embedding"]
            set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
            cache = PROJECT_ROOT / cfg["paths"]["cache_dir"]
            self.embedder = Embedder.from_config(cfg, cache=LayeredCache(cache / "embeddings.sqlite", cache / "arayuz.sqlite"))

    def _fingerprint(self, method: str) -> str:
        """Kod, ayar ya da belge değişirse kayıtlı indeks kullanılmaz, yeniden kurulur."""
        h = hashlib.sha256(json.dumps(self.configs[method], sort_keys=True, ensure_ascii=False, default=str).encode())
        for path in sorted([*(PROJECT_ROOT / "src/trchunk").rglob("*.py"), *(PROJECT_ROOT / "configs").glob("*.yaml")]):
            h.update(path.read_bytes())
        for doc in self.docs.values():
            h.update(doc.doc_id.encode() + doc.text.encode("utf-8"))
        return h.hexdigest()[:12]

    def _index(self, method: str) -> ChunkIndex:
        if method in self.indexes:
            return self.indexes[method]
        self._prepare()
        folder = PROJECT_ROOT / "indexes/arayuz" / f"{method}-{self._fingerprint(method)}"
        if (folder / "tamam").exists():
            self.busy = f"{method} indeksi açılıyor"
            index = ChunkIndex.load(folder, self.embedder)
        else:
            chunker = build_chunker(self.configs[method], self.embedder)
            chunks = []
            for i, doc in enumerate(self.docs.values(), start=1):
                self.busy = f"{method}: belgeler parçalanıyor ({i}/{len(self.docs)})"
                chunks += chunker.chunk(doc)
            self.busy = f"{method}: {len(chunks)} parça indeksleniyor"
            index = ChunkIndex.build(chunks, self.embedder)
            index.save(folder)
            (folder / "tamam").touch()  # yarım kalan kayıt açılmasın
        self.sizes[method] = {c.chunk_id: tokens.count_tokens(c.text) for c in index.chunks}
        self.indexes[method] = index
        self.busy = None
        return index

    def _llm(self) -> AnswerGenerator:
        if self.generator is None:
            self.llm_state = "yükleniyor"
            self.busy = "Yanıt modeli yükleniyor"
            try:
                generator = AnswerGenerator.from_config(load_config())
                generator.load()
            except Exception:
                self.llm_state = "açılamadı"
                raise
            finally:
                self.busy = None
            self.generator, self.llm_state = generator, "hazır"
        return self.generator

    def _retrieve(self, method: str, question: str, doc_id: str | None) -> tuple[list, list]:
        """Koşucudaki gibi: tam sıralama ve ondan token bütçesine sığan bağlam."""
        retrieval = self.configs[method]["retrieval"]
        hits = self._index(method).search(question, max(RANK_DEPTH, retrieval["top_k"]), doc_id=doc_id)
        return hits, select_context(hits, retrieval["top_k"], retrieval["context_budget"], self.sizes[method])

    def _measure(self, method: str, question: str, hits: list, context: list) -> dict | None:
        """Veri setindeki bir soruysa doğru yanıt, kanıt ve koşucuyla aynı erişim metrikleri."""
        q = self.by_text.get(question)
        if q is None:
            return None
        k = self.configs[method]["retrieval"]["top_k"]
        full, cut = (retrieval_metrics(q, [h.chunk for h in ranked], document=self.docs[q["doc_id"]],
                                       corpus_chunks=self.indexes[method].chunks, k=k) for ranked in (hits, context))
        return {
            "qid": q["qid"], "doc_id": q["doc_id"], "type": q["question_type"], "split": self.split[q["doc_id"]],
            "reference": q.get("answer"), "evidence": q["evidence"], "k": k,
            "recall": cut[f"evidence_recall_at_{k}"], "coverage": cut[f"evidence_coverage_at_{k}"],
            "precision": cut[f"context_precision_at_{k}"], "mrr": full["mrr_at_10"], "ndcg": full["ndcg_at_10"],
            "fragmentation": full["boundary_fragmentation"],
            "recorded": [{key: row[key] for key in ("method", "answer", "judge_correctness", "judge_completeness", "judge_faithfulness")}
                         for row in self.recorded.get(q["qid"], [])],
        }

    def search(self, method: str, question: str, doc_id: str | None) -> dict:
        hits, context = self._retrieve(method, question, doc_id)
        sources = [{
            "n": n, "doc_id": h.chunk.doc_id, "title": self.titles.get(h.chunk.doc_id, h.chunk.doc_id),
            "start": h.chunk.start_char, "end": h.chunk.end_char, "tokens": self.sizes[method][h.chunk.chunk_id],
        } for n, h in enumerate(context, start=1)]
        return {"sources": sources, "tokens": sum(s["tokens"] for s in sources),
                "measure": self._measure(method, question, hits, context)}

    def answer(self, method: str, question: str, doc_id: str | None) -> dict:
        chunks = [h.chunk for h in self._retrieve(method, question, doc_id)[1]]
        reply = self._llm().answer(question, chunks)
        order = {c.chunk_id: n for n, c in enumerate(chunks, start=1)}
        return {"answer": reply.text, "cited": [order[c] for c in reply.cited_chunk_ids], "no_answer": reply.text == NO_ANSWER,
                "abstained": is_abstention(reply.text), "seconds": reply.seconds, "truncated": reply.truncated}

    def c6_decisions(self) -> list[dict]:
        """Her belge için C6'nın seçtiği yöntem, boyut ve kararı veren kural."""
        self._prepare()
        path = PROJECT_ROOT / "indexes/arayuz" / f"C6-{self._fingerprint('C6')}" / "kararlar.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        self._index("C6")  # klasörü ve cümle vektörlerini hazırlar
        chunker = build_chunker(self.configs["C6"], self.embedder)
        rules = {kind: {r["name"]: r for r in chunker.policy[kind]} for kind in ("strategy_rules", "size_rules")}
        rows = []
        for i, doc in enumerate(self.docs.values(), start=1):
            self.busy = f"C6 kararları okunuyor ({i}/{len(self.docs)})"
            d = chunker.select(doc)
            strategy, size = rules["strategy_rules"].get(d.strategy_rule), rules["size_rules"].get(d.size_rule)
            rows.append({
                "doc_id": doc.doc_id, "title": self.titles.get(doc.doc_id, doc.doc_id), "category": doc.category,
                "method": d.method, "size": d.chunk_size,
                "why_method": rule_text(strategy, d.features) if strategy else "C4 ve C5 kuralları tutmadı, varsayılan",
                "why_size": rule_text(size, d.features) if size else "boyut kuralları tutmadı, varsayılan",
            })
        self.busy = None
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows

    @staticmethod
    def results() -> dict:
        """docs/final altındaki nihai tablolar, dosyadan olduğu gibi."""
        bootstrap = [r for r in read_csv(FINAL / "analysis/bootstrap.csv")
                     if r["category"] == "all" and r["metric"] in ("recall_at_k", "judge_correctness")]
        paired = read_csv(FINAL / "analysis/paired.csv")
        return {
            "summary": read_csv(FINAL / "summary.csv"), "by_category": read_csv(FINAL / "by_category.csv"),
            "by_question_type": read_csv(FINAL / "by_question_type.csv"), "bootstrap": bootstrap,
            "pairs": len({(r["method_a"], r["method_b"]) for r in paired}),
            "significant": [r for r in paired if r["p_holm"] is not None and r["p_holm"] < 0.05],
            "ablations": read_markdown_table(FINAL / "ablations.md"),
        }

    def state(self) -> dict:
        return {"busy": self.busy, "error": self.error, "llm": self.llm_state,
                "ready": {m: len(index) for m, index in self.indexes.items()}}

    def catalog(self) -> dict:
        by_id = {q["qid"]: q for q in self.questions}
        methods = []
        for m, name in METHODS.items():
            c = self.configs[m]["chunking"]
            detail = "boyutu belgeye göre seçer" if m == "C6" else f"{c['chunk_size']} token · %{round(c['overlap'] * 100)} örtüşme"
            methods.append({"id": m, "name": name, "detail": detail})
        return {
            "methods": methods,
            "docs": [{"id": d.doc_id, "title": self.titles.get(d.doc_id, d.doc_id), "category": d.category} for d in self.docs.values()],
            "examples": [by_id[q]["question"] for q in EXAMPLES if q in by_id],
            "questions": [{"text": q["question"].strip(), "doc": q["doc_id"], "type": q["question_type"], "split": self.split[q["doc_id"]]}
                          for q in self.questions],
        }


class Handler(BaseHTTPRequestHandler):
    engine: Engine
    default_method: str
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        if "/api/state" not in str(args[0] if args else ""):
            super().log_message(format, *args)

    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, value, status: int = 200) -> None:
        self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json")

    def _local(self) -> bool:
        """Başka bir site tarayıcı üzerinden bu sunucuya istek atamasın."""
        if urlsplit(f"//{self.headers.get('Host', '')}").hostname in ("127.0.0.1", "localhost"):
            return True
        self._json({"error": "Yalnız yerel erişim"}, 403)
        return False

    def do_GET(self):
        if not self._local():
            return
        url = urlsplit(self.path)
        if url.path in STATIC:
            name, kind = STATIC[url.path]
            self._send(200, (WEB / name).read_bytes(), kind)
        elif url.path == "/api/catalog":
            self._json({**self.engine.catalog(), "default": self.default_method})
        elif url.path == "/api/state":
            self._json(self.engine.state())
        elif url.path in ("/api/results", "/api/c6"):
            try:
                self._json(self.engine.results() if url.path == "/api/results"
                           else self.engine.worker.submit(self.engine.c6_decisions).result())
            except Exception as error:
                traceback.print_exc()
                self._json({"error": f"{type(error).__name__}: {error}"}, 500)
        elif url.path == "/api/doc":
            doc = self.engine.docs.get(parse_qs(url.query).get("id", [""])[0])
            if doc is None:
                self._json({"error": "Belge bulunamadı"}, 404)
            else:
                self._json({"id": doc.doc_id, "title": self.engine.titles.get(doc.doc_id, doc.doc_id),
                            "source": doc.metadata["source"], "text": doc.text})
        else:
            self._json({"error": "Bulunamadı"}, 404)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(size, 20_000))
        if not self._local():
            return
        if size > 20_000 or self.headers.get_content_type() != "application/json":
            self.close_connection = True
            self._json({"error": "Geçersiz istek"}, 400)
            return
        job = {"/api/search": self.engine.search, "/api/answer": self.engine.answer, "/api/index": None}
        path = urlsplit(self.path).path
        if path not in job:
            self._json({"error": "Bulunamadı"}, 404)
            return
        try:
            data = json.loads(raw)
            method, doc_id = data["method"], data.get("doc") or None
            question = str(data.get("question") or "").strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            self._json({"error": "Geçersiz istek"}, 400)
            return
        if method not in METHODS or (doc_id and doc_id not in self.engine.docs):
            self._json({"error": "Bilinmeyen yöntem ya da belge"}, 400)
            return
        if path != "/api/index" and not 0 < len(question) <= MAX_QUESTION:
            self._json({"error": f"Soru boş olamaz, en fazla {MAX_QUESTION} karakter"}, 400)
            return
        try:
            if path == "/api/index":
                self._json({"chunks": len(self.engine.worker.submit(self.engine._index, method).result())})
            else:
                self._json(self.engine.worker.submit(job[path], method, question, doc_id).result())
        except Exception as error:
            traceback.print_exc()
            self._json({"error": f"{type(error).__name__}: {error}"}, 500)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # Windows'ta açık kalırsa iki sunucu aynı portu sessizce paylaşıyor


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT") or 8790))
    parser.add_argument("--method", choices=METHODS, default="C3", help="Açılışta seçili yöntem")
    parser.add_argument("--hepsini-indeksle", action="store_true", help="Altı yöntemin indeksini kurup çıkar")
    args = parser.parse_args()
    engine = Engine()
    if args.hepsini_indeksle:
        for method in METHODS:
            t0 = time.perf_counter()
            print(method, len(engine._index(method)), "parça", f"{time.perf_counter() - t0:.0f} sn", flush=True)
        return
    Handler.engine, Handler.default_method = engine, args.method
    try:
        server = Server(("127.0.0.1", args.port), Handler)
    except OSError:
        raise SystemExit(f"{args.port} portu dolu; arayüz zaten açık olabilir: http://127.0.0.1:{args.port}") from None
    threading.Thread(target=lambda: engine.worker.submit(engine.warm_up, args.method), daemon=True).start()
    print(f"http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
