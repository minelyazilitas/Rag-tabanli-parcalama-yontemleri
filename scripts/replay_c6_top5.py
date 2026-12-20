"""#37'nin kayıtlı C6 bağlamından bütçeli Recall@5 ve ortalama tokenı hesaplar."""

import argparse
import csv
import json
import sys
from functools import cache
from itertools import product
from math import fsum, isclose
from pathlib import Path

import yaml

from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation.retrieval import merge_intervals, overlap_length
from trchunk.text import tokens


def source_spans(document, text):
    spans = []
    start = document.find(text)
    while start != -1:
        spans.append((start, start + len(text)))
        start = document.find(text, start + 1)
    return spans


def recall_and_coverage(gold, candidates):
    merged_gold = merge_intervals(gold)
    gold_length = sum(end - start for start, end in merged_gold)
    for spans in product(*candidates):
        recall = sum(overlap_length([span], spans) == span[1] - span[0] for span in gold) / len(gold)
        yield recall, overlap_length(merged_gold, spans) / gold_length


def replay(folder, reference, tokenizer_dir):
    """C6 doğrulama koşusunun ilk beş parçasını kayıtlı sıralamadan yeniden değerlendirir."""
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8-sig"))
    settings = tuple(summary[key] for key in ("method", "split", "scope", "top_k", "context_budget"))
    if settings != ("C6", "validation", "corpus", 20, 2048):
        raise ValueError("#37 için C6, validation, corpus, k=20 ve 2048 token bütçeli koşu gerekli.")
    config = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8-sig"))
    embedding = config["embedding"]
    model, revision = embedding["model"], embedding["revision"]
    tokens.set_tokenizer(tokens.load_tokenizer(str(tokenizer_dir) if tokenizer_dir else model, None if tokenizer_dir else revision))
    documents = {doc.doc_id: doc.text for doc in load_documents("data/documents.jsonl")}
    questions = {row["qid"]: row for row in load_questions("data/questions.jsonl")}
    with reference.open(encoding="utf-8-sig", newline="") as stream:
        expected = {row["qid"]: row for row in csv.DictReader(stream) if row["method"] == "C6" and row["top_k"] == "20"}

    @cache
    def chunk_info(chunk_id, text):
        doc_id, method, _ = chunk_id.rsplit("_", 2)
        spans = source_spans(documents[doc_id], text) if text else []
        if method != "C6" or not spans:
            raise ValueError(f"{chunk_id}: kaynak belgeyle eşleşen C6 parçası bulunamadı.")
        return doc_id, spans, tokens.count_tokens(text)

    recalls, costs, seen = [], [], set()
    with (folder / "answers.jsonl").open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            qid = row["qid"]
            question, original = questions[qid], expected[qid]
            if qid in seen or row["doc_id"] != question["doc_id"] or row["doc_id"] != original["doc_id"]:
                raise ValueError(f"{qid}: koşu ve doğrulama tablosundaki soru bilgileri eşleşmiyor.")
            seen.add(qid)
            chunks = [chunk_info(chunk["chunk_id"], chunk["text"]) for chunk in row["context"]]
            if len(chunks) != int(original["context_chunks"]) or sum(chunk[2] for chunk in chunks) != int(original["context_tokens"]):
                raise ValueError(f"{qid}: kayıtlı bağlam, k=20 parça veya token sayısıyla eşleşmiyor.")

            # Koşucu bütçeye sığmayan ilk parçada durur. Bu yüzden k=5 de aynı sıralamanın önekidir.
            prefix = chunks[:5]
            costs.append(sum(chunk[2] for chunk in prefix))
            if question["question_type"] == "cevapsiz":
                continue
            gold = sorted({(span["start"], span["end"]) for span in question["evidence"]})
            full_candidates = [spans for doc_id, spans, _ in chunks if doc_id == question["doc_id"]]
            reference_scores = (float(original["recall_at_k"]), float(original["coverage_at_k"]))
            if any(not all(isclose(actual, wanted, abs_tol=1e-12) for actual, wanted in zip(pair, reference_scores))
                   for pair in recall_and_coverage(gold, full_candidates)):
                raise ValueError(f"{qid}: kaynak konumlarından hesaplanan k=20 metrikleri doğrulanamadı.")
            prefix_candidates = [spans for doc_id, spans, _ in prefix if doc_id == question["doc_id"]]
            possible_recalls = {recall for recall, _ in recall_and_coverage(gold, prefix_candidates)}
            if len(possible_recalls) != 1:
                raise ValueError(f"{qid}: birden çok kaynak konumu Recall@5'i değiştiriyor.")
            recalls.append(possible_recalls.pop())

    if seen != expected.keys() or len(seen) != summary["questions"] or len(recalls) != summary["evaluated_questions"]:
        raise ValueError("Kayıtlı yanıtlar ve #37 soru kümesi eşleşmiyor.")
    return {
        "method": "C6", "split": "validation", "scope": "corpus", "top_k": 5, "context_budget": 2048,
        "questions": len(costs), "evaluated_questions": len(recalls),
        "evidence_recall_at_5": fsum(recalls) / len(recalls), "mean_context_tokens": fsum(costs) / len(costs),
        "source_run": summary["run"], "source_commit": config["run_info"]["commit"],
        "tokenizer_model": model, "tokenizer_revision": revision,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="#37 C6 koşu klasörü")
    parser.add_argument("--reference", type=Path, default=Path("docs/e2e_val/per_question.csv"))
    parser.add_argument("--tokenizer-dir", type=Path, help="Koşudaki tokenizer'ın çevrimdışı yerel kopyası")
    parser.add_argument("--output", type=Path, default=Path("results/c6_top5_summary.json"))
    args = parser.parse_args()
    try:
        result = replay(args.run, args.reference, args.tokenizer_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(f"C6 k=5 özeti: {args.output}")


if __name__ == "__main__":
    main()
