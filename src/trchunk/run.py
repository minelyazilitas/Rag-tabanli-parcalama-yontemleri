"""Deney koşucusu: bir yöntemi ve ayarlarını verip tek komutla sonuç almak (#70).

    python -m trchunk.run --config configs/c1.yaml --split val
    python -m trchunk.run --config configs/c1.yaml --split val --set chunking.chunk_size=256
    python -m trchunk.run --selected C1 --split val                         # taramada seçilen ayarlar (#77)
    python -m trchunk.run --config configs/c1.yaml --split test --final     # yalnız nihai değerlendirme (#47)

Akış: bölümün belgelerini parçala -> FAISS'e indeksle -> soruları sor -> metrikleri hesapla.

Çıktı klasörü results/<tarih_saat>_<isim>/:
    config.yaml        kullanılan ayarlar (inherit ve --set uygulanmış) + çalıştırma bilgisi (commit, komut)
    per_question.csv   soru başına metrikler ve getirilen parçalar (bootstrap #89 bunu okur)
    summary.csv        tek satırlık özet: metrik ortalamaları, parça/indeks/süre bilgisi
    summary.json       aynı özet + dışlama ayrıntıları
    answers.jsonl      yalnız llm.enabled=true: soru, beklenen yanıt, üretilen yanıt, modele verilen parçalar
                       (puanlama #35 ve kaçınma #36 bunu okur)
    judgments.jsonl    yalnız judge.enabled=true: LLM-as-a-Judge puanları (#35, ayrıntı: trchunk.judge);
    judge.yaml         per_question/summary dosyalarına judge_* sütunları eklenir

Kararlar:
- Bölümler belge bazlıdır (data/splits.json). Korpusa yalnız seçilen bölümün belgeleri girer;
  test belgeleri doğrulama koşusunda dikkat dağıtıcı parça olarak bile kullanılmaz.
- Test bölümü yalnız --split test --final ile çalışır.
- Arama kapsamı retrieval.scope: corpus (varsayılan, belge bilinmiyor) ya da document.
- Sıralama en az 10 sonuç derinliğinde alınır; @k metrikleri ilk k'yı, MRR/nDCG ilk 10'u kullanır.
- Bağlam bütçesi (retrieval.context_budget) keserek uygulanır: LLM'e gidecek bağlam, sıralamadaki
  parçalar sırayla alınarak en fazla top_k parça ve toplam <= bütçe olacak şekilde seçilir. Sığmayan
  ilk parçada durulur; sonraki daha küçük parçalarla boşluk doldurulmaz (bağlam sıralamanın öneki
  kalır). @k metrikleri (Recall/Coverage/Precision) bu bütçeli bağlamla hesaplanır; MRR@10 ve
  nDCG@10 sıralamanın kalitesini ölçtüğü için kesilmemiş ilk 10 sonuçla. Karşılaştırma için
  bütçesiz @k değerleri unbudgeted_* sütunlarında durur. context_budget: null bütçeyi kapatır.
  Token'lar şimdilik embedding tokenizer'ıyla sayılır; LLM tokenizer'ı (#33/#34) farklı sayabilir.
- Maliyet (#34): indexing_seconds (parçalama + embedding + FAISS) ve mean_query_ms (soru tek tek
  sorulur: embedding + arama) yalnız cost.measure_timings=true iken dolar. O modda önbellek
  okunmaz ve model önceden ısıtılır; süreler yalnız aynı makinedeki koşular arasında karşılaştırılır.
- Yanıt üretimi (llm.enabled, #33) bütçeli bağlamı kullanır. input_tokens / output_tokens LLM'in kendi
  tokenizer'ıyla sayılır; context_tokens embedding tokenizer'ıyla sayıldığı için ikisi birebir tutmaz.
- Puanlama (judge.enabled, #35) yanıt üretiminden sonra, üreteç bellekten çıkarılıp ayrı modelle yapılır.
- Parça boyutunu sayan ortak tokenizer embedding modeliyle aynı model/revizyondan yüklenir (#136).
"""

from __future__ import annotations

import argparse
import csv
import inspect
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import yaml

from trchunk.chunking import BaseChunker, chunker_class
from trchunk.config import DEFAULT_CONFIG, PROJECT_ROOT, add_config_args, config_from_args, load_config, selected_overrides
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation.abstention import abstention_metrics, is_abstention
from trchunk.evaluation.judge import Judge, judge_enabled
from trchunk.evaluation.retrieval import retrieval_metrics, summarize_retrieval
from trchunk.generation import AnswerGenerator
from trchunk.retrieval import ChunkIndex, Embedder
from trchunk.text import tokens
from trchunk.text.tokens import load_tokenizer, set_tokenizer

SPLITS = {"train": "train", "val": "validation", "validation": "validation", "test": "test"}
SCOPES = ("corpus", "document")
RANK_DEPTH = 10  # MRR@10 / nDCG@10 için gereken en az sonuç


def load_split(data_dir: Path, split: str):
    """Bölümün belgeleri (doc_id -> Document) ve yalnız o belgelere ait sorular."""
    names = json.loads((data_dir / "splits.json").read_text(encoding="utf-8"))[split]
    wanted = set(names)
    docs = {d.doc_id: d for d in load_documents(data_dir / "documents.jsonl") if d.doc_id in wanted}
    missing = wanted - set(docs)
    if missing:
        raise ValueError(f"splits.json'daki belgeler documents.jsonl'da yok: {sorted(missing)}")
    docs = {name: docs[name] for name in names}  # splits.json sırası: çıktı deterministik
    questions = [q for q in load_questions(data_dir / "questions.jsonl") if q["doc_id"] in docs]
    return docs, questions


def build_chunker(cfg: dict, embedder: Embedder) -> BaseChunker:
    """Ayarlardaki yöntemi kurar. Kurucu embedder / count_tokens istiyorsa ortak olanlar verilir.

    Her ayarın tek kaynağı vardır, kaydedilen ayar uygulanan ayardır (#138):
    - C1-C5'te boyut ve overlap yalnız chunking.* bölümünden gelir; method.params içinde
      chunk_size/overlap verilirse hata. C6 boyutu kendi politikasından (configs/c6.yaml) seçer,
      chunking.* ona uygulanmaz; C6'nın üst sınırı/overlap'i method.params ile verilebilir.
    - C6'nın belge özellikleri features.* (similarity_threshold, window_size) ile hesaplanır.
      Yalnız similarity_threshold kabul eden kurucuya verilir: C4'ün window_size'ı başka anlamdadır.
    - method.params diğer yönteme özel ayarları taşır ve ortak değerleri ezebilir.
    """
    name = cfg["method"]["name"]
    cls = chunker_class(name)
    accepted = inspect.signature(cls.__init__).parameters
    params = dict(cfg["method"].get("params") or {})
    kwargs: dict[str, Any] = {}
    if cls.name != "C6":
        duplicated = sorted({"chunk_size", "overlap"} & set(params))
        if duplicated:
            raise ValueError(f"{name}: {duplicated} method.params'ta değil chunking.* bölümünde verilmeli (tek kaynak)")
        kwargs.update(chunk_size=cfg["chunking"]["chunk_size"], overlap=cfg["chunking"]["overlap"])
    if "embedder" in accepted:
        kwargs["embedder"] = embedder
    if "count_tokens" in accepted:
        kwargs["count_tokens"] = tokens.count_tokens
    if "similarity_threshold" in accepted:
        features = cfg["features"]
        kwargs.update(similarity_threshold=features["similarity_threshold"], window_size=features["window_size"])
    kwargs.update(params)
    return cls(**kwargs)


def effective_settings(chunker: BaseChunker) -> dict[str, Any]:
    """Kurulan yöntemin gerçekte kullandığı ayarlar; özet ve koşu adı bunlardan üretilir."""
    out: dict[str, Any] = {"chunk_size": chunker.chunk_size, "overlap": chunker.overlap}
    if chunker.name == "C6":  # C4'ün window_size'ı başka anlamda; yalnız C6'nın özellik ayarları
        out.update({attr: getattr(chunker, attr) for attr in ("similarity_threshold", "window_size", "policy_sha256")})
    return out


def select_context(hits: list, top_k: int, budget: int | None, chunk_tokens: dict[str, int]) -> list:
    """LLM bağlamı: sıralamadan sırayla en fazla top_k parça, toplam token <= budget (None: sınırsız).

    Sığmayan ilk parçada durur; atlayıp sonrakilerle doldurmaz. Böylece bağlam her zaman
    sıralamanın önekidir ve "ilk n sonuç" olarak yorumlanabilir.
    """
    context, used = [], 0
    for hit in hits[:top_k]:
        size = chunk_tokens[hit.chunk.chunk_id]
        if budget is not None and used + size > budget:
            break
        context.append(hit)
        used += size
    return context


def run_name(method: str, effective: dict, retrieval: dict, split: str) -> str:
    """Koşu adı etkin ayarlardan: C1_512-ov0.1_k5_corpus_validation, C6_policy-cap1024-ov0.1_..."""
    size = f"{effective['chunk_size']}-ov{effective['overlap']}"
    if method.upper() == "C6":
        size = f"policy-cap{size}"
    name = f"{method}_{size}_k{retrieval['top_k']}_{retrieval['scope']}_{split}"
    return re.sub(r"[^\w.-]+", "-", name)


@cache
def _git_commit() -> dict:
    """Süreç başına bir kez: uzun taramada arada atılan commit, yüklü kodun commit'i değildir."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=PROJECT_ROOT, capture_output=True, text=True, check=True).stdout.strip()

    try:
        return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}


ENVIRONMENT_PACKAGES = ("torch", "transformers", "sentence-transformers", "faiss-cpu", "bitsandbytes", "accelerate",
                        "numpy", "tokenizers")


def _environment() -> dict:
    """Sonucu etkileyebilecek ortam (#47): Python, kütüphane sürümleri, ekran kartı. Kurulu olmayan None."""
    def installed(name):
        try:
            return version(name)
        except PackageNotFoundError:
            return None

    gpu = None
    torch = sys.modules.get("torch")  # yalnız zaten yüklüyse: sahte modelli testlerde torch yüklenmez
    if torch is not None and torch.cuda.is_available():
        gpu = torch.cuda.get_device_name(0)
    return {"python": platform.python_version(), "platform": platform.platform(),
            "packages": {name: installed(name) for name in ENVIRONMENT_PACKAGES}, "gpu": gpu}


def run(cfg: dict, split: str, *, data_dir: Path, output_root: Path, final: bool = False, argv: list[str] | None = None) -> Path:
    """Bir deneyi baştan sona çalıştırır; sonuç klasörünü döndürür."""
    if split not in SPLITS:
        raise ValueError(f"Bilinmeyen bölüm: {split}. Seçenekler: {', '.join(SPLITS)}")
    split = SPLITS[split]
    if split == "test" and not final:
        raise ValueError("Test bölümü nihai değerlendirmeye (#47) ayrılmış; yalnız --split test --final ile çalışır")
    if final and split != "test":
        raise ValueError("--final yalnız test bölümüyle kullanılır")
    retrieval = cfg["retrieval"]
    top_k, scope, budget = retrieval["top_k"], retrieval["scope"], retrieval["context_budget"]
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("retrieval.top_k pozitif bir tam sayı olmalı")
    if budget is not None and (isinstance(budget, bool) or not isinstance(budget, int) or budget < 1):
        raise ValueError("retrieval.context_budget pozitif bir tam sayı ya da null olmalı")
    if scope not in SCOPES:
        raise ValueError(f"retrieval.scope {SCOPES} değerlerinden biri olmalı")

    measure = cfg["cost"]["measure_timings"]
    if not isinstance(measure, bool):
        raise ValueError("cost.measure_timings true ya da false olmalı")
    if not isinstance(cfg["llm"]["enabled"], bool):
        raise ValueError("llm.enabled true ya da false olmalı")
    use_judge = judge_enabled(cfg)  # bölüm yoksa (eski ayarlar) kapalı
    if use_judge and not cfg["llm"]["enabled"]:
        raise ValueError("judge.enabled yanıt ister: llm.enabled=true olmalı")
    # Ayar hataları model yüklenmeden, baştan çıksın
    generator = AnswerGenerator.from_config(cfg) if cfg["llm"]["enabled"] else None
    judge = Judge.from_config(cfg, generator_model=cfg["llm"]["model"]) if use_judge else None

    started = datetime.now()
    docs, questions = load_split(data_dir, split)
    model = cfg["embedding"]
    set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
    embedder = Embedder.from_config(cfg)
    if measure:
        if embedder.cache is not None:
            embedder.cache.close()
            embedder.cache = None
        embedder.warm_up()
    try:
        chunker = build_chunker(cfg, embedder)
        effective = effective_settings(chunker)
        t0 = time.perf_counter()
        chunks = [c for d in docs.values() for c in chunker.chunk(d)]
        chunk_seconds = time.perf_counter() - t0
        index = ChunkIndex.build(chunks, embedder)

        depth = max(RANK_DEPTH, top_k)
        texts = [q["question"] for q in questions]
        t0 = time.perf_counter()
        if scope == "corpus":
            ranked = index.search_many(texts, depth)
        else:
            ranked = [index.search(t, depth, doc_id=q["doc_id"]) for t, q in zip(texts, questions)]
        search_seconds = time.perf_counter() - t0
        query_seconds = None
        if measure and questions:
            # Kullanıcı soruları tek tek sorar: gecikme toplu aramadan değil, ayrı ayrı sorgulardan
            t0 = time.perf_counter()
            for t, q in zip(texts, questions):
                index.search(t, depth, doc_id=None if scope == "corpus" else q["doc_id"])
            query_seconds = time.perf_counter() - t0
    finally:
        if getattr(embedder, "cache", None) is not None:
            embedder.cache.close()

    chunk_tokens = {c.chunk_id: tokens.count_tokens(c.text) for c in chunks}
    at_k = (f"evidence_recall_at_{top_k}", f"evidence_coverage_at_{top_k}", f"context_precision_at_{top_k}")
    metric_rows, unbudgeted_rows, rows, contexts = [], [], [], []
    for q, hits in zip(questions, ranked):
        doc = docs[q["doc_id"]]
        context = select_context(hits, top_k, budget, chunk_tokens)
        contexts.append([h.chunk for h in context])
        full = retrieval_metrics(q, [h.chunk for h in hits], document=doc, corpus_chunks=chunks, k=top_k)
        cut = retrieval_metrics(q, [h.chunk for h in context], document=doc, corpus_chunks=chunks, k=top_k)
        m = {**full, **{key: cut[key] for key in at_k}}  # @k bütçeli bağlamdan, MRR/nDCG tam sıralamadan
        metric_rows.append(m)
        unbudgeted_rows.append(full)
        context_tokens = sum(chunk_tokens[h.chunk.chunk_id] for h in context)
        rows.append({
            "qid": q["qid"], "doc_id": doc.doc_id, "category": doc.category, "question_type": q["question_type"],
            **{key: value for key, value in m.items() if key not in ("qid", "doc_id")},
            **{f"unbudgeted_{key}": full[key] for key in at_k},
            "context_chunks": len(context), "context_tokens": context_tokens,
            "unbudgeted_context_tokens": sum(chunk_tokens[h.chunk.chunk_id] for h in hits[:top_k]),
            "budget_cut": len(context) < min(top_k, len(hits)),
            "top_hit_same_doc": bool(hits) and hits[0].chunk.doc_id == doc.doc_id,
            "retrieved_chunk_ids": "|".join(h.chunk.chunk_id for h in hits),
            "retrieved_scores": "|".join(f"{h.score:.6f}" for h in hits),
        })

    answers = []
    if generator is not None:
        embedder.unload()
        generator.load()
        for q, row, context in zip(questions, rows, contexts):
            a = generator.answer(q["question"], context)
            # Kaçınma (#36): kalıpla karar verilemeyen yanıtlar None (belirsiz) kalıyor
            abstained = is_abstention(a.text)
            row.update({
                "answer": a.text, "cited_chunk_ids": "|".join(a.cited_chunk_ids), "input_tokens": a.input_tokens,
                "output_tokens": a.output_tokens, "generation_seconds": a.seconds, "answer_truncated": a.truncated,
                "abstained": abstained,
            })
            answers.append({
                "qid": q["qid"], "doc_id": q["doc_id"], "question_type": q["question_type"], "question": q["question"],
                "reference_answer": q.get("answer"), "answer": a.text, "raw_answer": a.raw_text,
                "abstained": abstained, "cited_chunk_ids": list(a.cited_chunk_ids),
                "context": [{"chunk_id": c.chunk_id, "text": c.text} for c in context],
            })
        generator.unload()  # puanlayan model aynı karta sığsın

    # Kanıtın tamamı modele verilen bağlamdaysa, bu soruda kaçınmak gerçekten yanlış
    abstention = dict.fromkeys(abstention_metrics([]))  # LLM kapalıyken sütunlar boş
    if generator is not None:
        abstention = abstention_metrics(
            [{**row, "evidence_in_context": row[f"evidence_recall_at_{top_k}"] == 1} for row in rows])
    summary = summarize_retrieval(metric_rows)
    unbudgeted = summarize_retrieval(unbudgeted_rows)["means"]
    stats = index.stats
    name = run_name(cfg["method"]["name"], effective, retrieval, split)
    flat = {
        "run": name, "method": cfg["method"]["name"], "split": split,
        "chunk_size": effective["chunk_size"], "overlap": effective["overlap"],
        "top_k": top_k, "scope": scope, "documents": len(docs), "questions": summary["total_questions"],
        "evaluated_questions": summary["evaluated_questions"], "excluded_questions": summary["excluded_questions"],
        **summary["means"],
        **{f"unbudgeted_{key}": unbudgeted[key] for key in at_k},
        "n_chunks": stats.n_chunks, "mean_chunk_tokens": sum(chunk_tokens.values()) / len(chunk_tokens),
        "chunk_seconds": chunk_seconds, "embed_seconds": stats.embed_seconds, "index_seconds": stats.index_seconds,
        "index_bytes": stats.index_bytes, "embedded_computed": stats.embedded_computed,
        "embedded_from_cache": stats.embedded_from_cache, "search_seconds": search_seconds,
        "timings_measured": measure,
        "indexing_seconds": chunk_seconds + stats.build_seconds if measure else None,
        "mean_query_ms": 1000 * query_seconds / len(questions) if query_seconds is not None else None,
        "context_budget": budget,
        "mean_context_chunks": _mean(rows, "context_chunks"),
        "mean_context_tokens": _mean(rows, "context_tokens"),
        "mean_unbudgeted_context_tokens": _mean(rows, "unbudgeted_context_tokens"),
        "budget_cut_rate": _mean(rows, "budget_cut"),
        "llm": cfg["llm"]["model"] if generator is not None else None,
        "mean_input_tokens": _mean(rows, "input_tokens"), "mean_output_tokens": _mean(rows, "output_tokens"),
        "mean_generation_seconds": _mean(rows, "generation_seconds"),
        "answer_truncated_rate": _mean(rows, "answer_truncated"),
        **abstention,
    }

    out = output_root / f"{started:%Y-%m-%d_%H%M%S}_{name}"
    suffix = 2
    while out.exists():
        out = output_root / f"{started:%Y-%m-%d_%H%M%S}_{name}_{suffix}"
        suffix += 1
    out.mkdir(parents=True)
    info = {
        "effective": effective, "split": split, "final": final, "started_at": started.isoformat(timespec="seconds"),
        "finished_at": datetime.now().isoformat(timespec="seconds"), "argv": argv, **_git_commit(),
        "environment": _environment(),
    }
    with open(out / "config.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump({**cfg, "run_info": info}, f, allow_unicode=True, sort_keys=False)
    write_csv(out / "per_question.csv", rows)
    write_csv(out / "summary.csv", [flat])
    (out / "summary.json").write_text(
        json.dumps({**flat, "exclusions": summary["exclusions"], "metric_counts": summary["metric_counts"],
                    "source_incomplete_questions": summary["source_incomplete_questions"]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if answers:
        with open(out / "answers.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(a, ensure_ascii=False) + "\n" for a in answers)
    if judge is not None:
        from trchunk.judge import score_run  # trchunk.judge bu modülü içe aktarıyor

        score_run(out, judge, judge_cfg=cfg["judge"], log=lambda message: print(message, flush=True))
    return out


def _mean(rows: list[dict], key: str) -> float | None:
    """Sütun ortalaması; satır yoksa ya da sütun üretilmediyse (ör. LLM kapalı) None."""
    return sum(r[key] for r in rows) / len(rows) if rows and key in rows[0] else None


def write_csv(path: Path, rows: list[dict]) -> None:
    """Sütunlar bütün satırların birleşimi (ilk görülme sırasıyla); satırda olmayan değer boş kalır."""
    # utf-8-sig: Excel Türkçe karakterleri doğru açsın
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> Path:
    argv = sys.argv[1:] if argv is None else argv
    parser = add_config_args(argparse.ArgumentParser(prog="python -m trchunk.run", description=__doc__,
                                                     formatter_class=argparse.RawDescriptionHelpFormatter))
    parser.add_argument("--split", choices=sorted(SPLITS), default="val")
    parser.add_argument("--selected", metavar="YONTEM", help="configs/selected.yaml'daki taranmış ayarlarla koş, ör: --selected C3")
    parser.add_argument("--final", action="store_true", help="test bölümünde nihai değerlendirme (#47)")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data",
                        help="documents.jsonl, questions.jsonl ve splits.json klasörü")
    parser.add_argument("--output-dir", type=Path, help="sonuç klasörlerinin kökü (varsayılan: paths.results_dir)")
    args = parser.parse_args(argv)
    if SPLITS[args.split] == "test" and not args.final:
        parser.error("test bölümü nihai değerlendirmeye (#47) ayrılmış; yalnız --split test --final ile çalışır")
    if args.final and SPLITS[args.split] != "test":
        parser.error("--final yalnız test bölümüyle kullanılır")
    if args.selected:
        if args.config != DEFAULT_CONFIG:
            parser.error("--selected ile --config birlikte verilemez; seçilen ayarlar base.yaml üzerine uygulanır")
        try:
            cfg = load_config(overrides=[*selected_overrides(args.selected), *args.overrides])
        except (OSError, KeyError) as error:
            parser.error(str(error))
    else:
        cfg = config_from_args(args)
    output_root = args.output_dir
    if output_root is None:
        output_root = Path(cfg["paths"]["results_dir"])
        if not output_root.is_absolute():
            output_root = PROJECT_ROOT / output_root
    out = run(cfg, args.split, data_dir=args.data_dir, output_root=output_root, final=args.final, argv=argv)
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    k = summary["top_k"]
    print(f"{summary['run']}: {summary['n_chunks']} parça, {summary['evaluated_questions']}/{summary['questions']} soru ölçüldü")
    for key in (f"evidence_recall_at_{k}", f"evidence_coverage_at_{k}", "mrr_at_10", "ndcg_at_10"):
        value = summary[key]
        print(f"  {key}: {value:.4f}" if value is not None else f"  {key}: -")
    print(f"Sonuçlar: {out}")
    return out


if __name__ == "__main__":
    main()
