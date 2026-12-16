# Bu dosya bir koşuda kanıtı birden fazla parçaya bölünen ve hiç bulunamayan soruları Markdown raporu olarak yazar (#42).
# Sonuç klasörü parçaları saklamıyor, bu yüzden belgeleri klasördeki config.yaml ile aynı yöntemle yeniden parçalıyoruz.
# Getirilen parçalar per_question.csv'den okunuyor. Bulduğumuz Recall ve bölünme koşudakiyle aynı değilse rapor yazılmıyor.
# Birden fazla klasör verilirse sayılar tek tabloda yan yana, sorular her yöntem için ayrı bölümde yazılıyor.
# Kullanmak için: python scripts/evidence_report.py results/<c1> results/<c2> --output docs/evidence_report_val.md

import argparse
import csv
import inspect
import json
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from trchunk import run as runner
from trchunk.chunking import chunker_class
from trchunk.config import PROJECT_ROOT
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation.retrieval import minimum_cover_count, overlap_length

# Kanıtın önüne ve arkasına bu kadar karakter de yazıyoruz, sınırın kanıta ne kadar yakın olduğu görülsün
PAD = 60
# Belge kategorisi ve soru türü tablolarında satırların sırası
QUESTION_TYPES = ["tek_parca", "cok_cumle", "bolumler_arasi"]
CATEGORIES = ["yapisal", "duz", "karma"]


def read_run(folder: Path) -> dict[str, Any]:
    for name in ("config.yaml", "per_question.csv", "summary.json"):
        if not (folder / name).exists():
            raise FileNotFoundError(f"{folder}: {name} yok, bu bir koşu klasörü değil")
    cfg = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))
    with open(folder / "per_question.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if rows and "retrieved_chunk_ids" not in rows[0]:
        raise ValueError(f"{folder}: per_question.csv'de retrieved_chunk_ids yok, koşucunun ürettiği dosya verilmeli")
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    return {"folder": folder, "cfg": cfg, "rows": rows, "summary": summary,
            "method": cfg["method"]["name"], "top_k": cfg["retrieval"]["top_k"]}


def make_chunks(cfg: dict[str, Any], docs: list) -> dict[str, list]:
    # Parça boyutu token ile ölçüldüğü için koşudaki tokenizer'ı yüklüyoruz
    model = cfg["embedding"]
    runner.set_tokenizer(runner.load_tokenizer(model["model"], model.get("revision")))
    embedder = None
    # C4 ve C6 cümle benzerliğine bakıyor, embedding modelini yalnız onlar için yüklüyoruz
    if "embedder" in inspect.signature(chunker_class(cfg["method"]["name"]).__init__).parameters:
        embedder = runner.Embedder.from_config(cfg)
    try:
        chunker = runner.build_chunker(cfg, embedder)
        return {doc.doc_id: chunker.chunk(doc) for doc in docs}
    finally:
        if getattr(embedder, "cache", None) is not None:
            embedder.cache.close()


def as_float(value: str) -> float | None:
    return float(value) if value not in ("", None) else None


def check_question(question: dict[str, Any], row: dict[str, str], chunks: list, top_k: int) -> dict[str, Any]:
    spans = sorted({(e["start"], e["end"]) for e in question["evidence"]})
    chunk_spans = [(c.start_char, c.end_char) for c in chunks]
    # Modele giden parçalar getirilen listenin ilk context_chunks tanesi
    context_ids = row["retrieved_chunk_ids"].split("|")[:int(row["context_chunks"])]
    by_id = {c.chunk_id: c for c in chunks}
    context_spans = [(by_id[i].start_char, by_id[i].end_char) for i in context_ids if i in by_id]
    evidence = []
    for start, end in spans:
        evidence.append({
            "start": start, "end": end,
            "pieces": minimum_cover_count((start, end), chunk_spans),
            "in_context": overlap_length([(start, end)], context_spans) == end - start,
        })
    recall = sum(e["in_context"] for e in evidence) / len(evidence)
    pieces = [e["pieces"] for e in evidence]
    fragmentation = sum(pieces) / len(pieces) if None not in pieces else None
    # Parçalar koşudakiyle aynı mı diye koşunun kendi değerleriyle karşılaştırıyoruz
    expected_recall = as_float(row[f"evidence_recall_at_{top_k}"])
    expected_fragmentation = as_float(row["boundary_fragmentation"])
    if expected_recall is None or abs(recall - expected_recall) > 1e-9 or (
            (fragmentation is None) != (expected_fragmentation is None)
            or (fragmentation is not None and abs(fragmentation - expected_fragmentation) > 1e-9)):
        raise ValueError(f"{question['qid']}: yeniden parçalama koşuyla tutmuyor (Recall {recall} / {expected_recall}, "
                         f"bölünme {fragmentation} / {expected_fragmentation})")
    return {
        "qid": question["qid"], "doc_id": question["doc_id"], "question": question["question"],
        "question_type": question["question_type"], "category": row["category"],
        "split": any(p is not None and p > 1 for p in pieces),
        "missed": recall == 0,
        "recall": recall, "coverage": as_float(row[f"evidence_coverage_at_{top_k}"]),
        "evidence": evidence, "context_ids": set(context_ids),
    }


def label(chunk) -> str:
    # Parça kimliği MTSK_C1_0012 gibi, raporda kısa olsun diye yalnız sıra numarasını yazıyoruz
    return "#" + str(int(chunk.chunk_id.rsplit("_", 1)[-1]))


def analyze(run: dict[str, Any], docs: dict[str, Any], questions: dict[str, dict]) -> tuple[list, dict[str, list]]:
    # Cevapsız soruların kanıtı yok, koşucu onları excluded olarak işaretliyor
    rows = [r for r in run["rows"] if r["excluded"] != "True"]
    missing = sorted({r["qid"] for r in rows} - set(questions))
    if missing:
        raise ValueError(f"{run['folder'].name}: soru dosyasında olmayan sorular var: {', '.join(missing[:5])}")
    used_docs = [docs[d] for d in sorted({r["doc_id"] for r in rows})]
    chunks = make_chunks(run["cfg"], used_docs)
    return [check_question(questions[r["qid"]], r, chunks[r["doc_id"]], run["top_k"]) for r in rows], chunks


def escape(text: str) -> str:
    # Belgedeki *, #, | gibi işaretler Markdown'da biçim olarak okunmasın
    for mark in "\\`*_[]<>#|":
        text = text.replace(mark, "\\" + mark)
    return " ".join(text.split())


def mark_boundaries(text: str, start: int, end: int, chunks: list, context_ids: set[str]) -> tuple[str, list[str]]:
    # Kanıta değen parçalar ve kanıtın içine düşen başlangıç / bitiş noktaları
    touching = [c for c in chunks if c.start_char < end and c.end_char > start]
    marks: dict[int, list[str]] = {}
    for c in touching:
        if start < c.start_char < end:
            marks.setdefault(c.start_char, []).append(f"⟦{label(c)}")
        if start < c.end_char < end:
            marks.setdefault(c.end_char, []).append(f"{label(c)}⟧")
    left, right = max(0, start - PAD), min(len(text), end + PAD)
    pieces, cursor = ["…" if left > 0 else "", escape(text[left:start]), " **«** "], start
    for pos in sorted(marks):
        # Aynı yerde biten parça önce yazılıyor. ** içinde boşluk olursa Markdown kalın yazmıyor.
        pieces += [escape(text[cursor:pos]), " **" + " ".join(sorted(marks[pos], key=lambda m: "⟧" not in m)) + "** "]
        cursor = pos
    pieces += [escape(text[cursor:end]), " **»** ", escape(text[end:right]), "…" if right < len(text) else ""]
    labels = [label(c) + (" (bağlamda)" if c.chunk_id in context_ids else " (bağlamda değil)") for c in touching]
    return "".join(pieces), labels


def count_table(results: dict[str, list[dict[str, Any]]], key: str, order: list[str]) -> list[str]:
    methods = list(results)
    lines = [f"| {'Soru türü' if key == 'question_type' else 'Kategori'} | Soru | "
             + " | ".join(f"{m} bölünen | {m} bulunamayan" for m in methods) + " |",
             "|---|---:|" + "---:|---:|" * len(methods)]
    found = Counter(q[key] for q in next(iter(results.values())))
    for group in order + sorted(set(found) - set(order)):
        if not found[group]:
            continue
        cells = []
        for m in methods:
            items = [q for q in results[m] if q[key] == group]
            cells += [str(sum(q["split"] for q in items)), str(sum(q["missed"] for q in items))]
        lines.append(f"| {group} | {found[group]} | " + " | ".join(cells) + " |")
    return lines


def settings(run: dict[str, Any]) -> str:
    cfg = run["cfg"]
    if run["method"] == "C6":
        size = "uyarlamalı"
    else:
        size = f"{cfg['chunking']['chunk_size']} token, %{round(cfg['chunking']['overlap'] * 100)} overlap"
    return f"{size}, k={run['top_k']}, bütçe {cfg['retrieval']['context_budget']}"


def write_report(runs: list[dict[str, Any]], results: dict[str, list[dict[str, Any]]], docs: dict[str, Any],
                 chunks_by_method: dict[str, dict[str, list]]) -> str:
    lines = ["# Kanıtı bölünen ve bulunamayan sorular (#42)", "",
             "- **Bölünen:** kanıt aralıklarından en az biri tek bir parçaya sığmıyor, en az iki parça gerekiyor.",
             "- **Bulunamayan:** kanıt aralıklarının hiçbiri modele giden bağlama tam olarak girmemiş (Recall@k = 0).",
             "- Yalnız cevaplı sorular sayılıyor; cevapsız soruların kanıtı yok.",
             "- Kanıt metninde `«` `»` kanıtın sınırları, `⟦#n` n numaralı parçanın başladığı, `#n⟧` bittiği yer.", "",
             "## Koşular", "",
             "| Yöntem | Ayar | Cevaplı soru | Bölünen | Bulunamayan | İkisi birden | Klasör |",
             "|---|---|---:|---:|---:|---:|---|"]
    for run in runs:
        items = results[run["method"]]
        lines.append(f"| {run['method']} | {settings(run)} | {len(items)} | {sum(q['split'] for q in items)} | "
                     f"{sum(q['missed'] for q in items)} | {sum(q['split'] and q['missed'] for q in items)} | "
                     f"`{run['folder'].name}` |")
    lines += ["", "## Soru türüne göre", "", *count_table(results, "question_type", QUESTION_TYPES),
              "", "## Belge kategorisine göre", "", *count_table(results, "category", CATEGORIES)]
    for run in runs:
        method = run["method"]
        flagged = [q for q in results[method] if q["split"] or q["missed"]]
        lines += ["", f"## {method}: {settings(run)}", ""]
        if not flagged:
            lines.append("Bölünen ya da bulunamayan soru yok.")
            continue
        lines += ["| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |",
                  "|---|---|---|---|---|---:|---:|"]
        for q in flagged:
            coverage = "" if q["coverage"] is None else f"{q['coverage']:.2f}"
            lines.append(f"| {q['qid']} | {q['question_type']} | {q['category']} | {'evet' if q['split'] else ''} | "
                         f"{'evet' if q['missed'] else ''} | {q['recall']:.2f} | {coverage} |")
        for q in flagged:
            status = ", ".join(s for s, on in (("bölünen", q["split"]), ("bulunamayan", q["missed"])) if on)
            lines += ["", f"### {method} · {q['qid']} ({status})", "",
                      f"{q['question_type']}, {q['category']}, {q['doc_id']}. Soru: {escape(q['question'])}"]
            text = docs[q["doc_id"]].text
            for i, e in enumerate(q["evidence"], start=1):
                marked, labels = mark_boundaries(text, e["start"], e["end"], chunks_by_method[method][q["doc_id"]],
                                                 q["context_ids"])
                pieces = "kaynakta örtülemiyor" if e["pieces"] is None else f"{e['pieces']} parça"
                context = "bağlamda" if e["in_context"] else "bağlamda değil"
                lines += ["", f"Kanıt {i} ({e['start']}–{e['end']}, {pieces}, {context}). Değen parçalar: "
                          + ", ".join(labels), "", "> " + marked]
    return "\n".join(lines) + "\n"


def build_report(folders: list[Path], data_dir: Path) -> str:
    runs = [read_run(Path(f)) for f in folders]
    methods = [r["method"] for r in runs]
    # Aynı yöntem iki kez verilirse bölümler birbirine karışır
    if len(set(methods)) != len(methods):
        raise ValueError(f"Aynı yöntem birden fazla kez verilmiş: {methods}")
    splits = {r["summary"].get("split") for r in runs}
    if len(splits) > 1:
        raise ValueError(f"Koşular farklı bölümlerden: {sorted(map(str, splits))}")
    docs = {d.doc_id: d for d in load_documents(data_dir / "documents.jsonl")}
    questions = {q["qid"]: q for q in load_questions(data_dir / "questions.jsonl")}
    results, chunks_by_method = {}, {}
    for run in runs:
        results[run["method"]], chunks_by_method[run["method"]] = analyze(run, docs, questions)
    return write_report(runs, results, docs, chunks_by_method)


def main() -> None:
    parser = argparse.ArgumentParser(description="Kanıtı bölünen ve bulunamayan soruların raporu")
    parser.add_argument("runs", nargs="+", type=Path, help="koşucunun ürettiği sonuç klasörleri")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data",
                        help="documents.jsonl ve questions.jsonl klasörü")
    parser.add_argument("--output", type=Path, default=Path("results/evidence_report.md"))
    args = parser.parse_args()
    report = build_report(args.runs, args.data_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"Rapor yazıldı: {args.output}")


if __name__ == "__main__":
    main()
