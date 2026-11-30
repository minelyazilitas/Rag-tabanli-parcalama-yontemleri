import argparse
import csv
import re
from pathlib import Path
from statistics import mean

from transformers import AutoTokenizer

from trchunk.core import Document
from trchunk.data.dataset import load_documents
from trchunk.text.structure import parse_structure


def count_tokens(text, tokenizer):
    return len(
        tokenizer(
            text,
            add_special_tokens=False,
            truncation=False,
            verbose=False
        )["input_ids"]
    )


def count_paragraphs(text):
    paragraphs = re.split(r"\n\s*\n", text.strip())
    return len([p for p in paragraphs if p.strip()])


def count_sentences(text):
    sentences = re.split(r"[.!?]+\s+(?=[A-ZÇĞİÖŞÜ])", text)
    return len([s for s in sentences if s.strip()])


def average_sentence_length(text):
    sentences = count_sentences(text)
    if sentences == 0:
        return 0
    return len(text.split()) / sentences


def count_structure_blocks(text):
    doc = Document("stats", text)
    root = parse_structure(doc)

    kinds = [
        "heading",
        "article",
        "clause",
        "subclause",
        "list_item",
        "paragraph",
        "table"
    ]

    blocks = list(root.iter_blocks())

    return {
        kind: sum(1 for block in blocks if block.kind == kind)
        for kind in kinds
    }


def analyze_document(doc, tokenizer):
    text = doc.text
    structure_stats = count_structure_blocks(text)

    stats = {
        "doc_id": doc.doc_id,
        "category": doc.category,
        "char_count": len(text),
        "token_count": count_tokens(text, tokenizer),
        "paragraph_count": count_paragraphs(text),
        "sentence_count": count_sentences(text),
        "average_sentence_length": average_sentence_length(text),
        "has_table": structure_stats["table"] > 0,
    }

    headings = [
        node.label
        for node in parse_structure(doc).iter_blocks()
        if node.kind == "heading"
    ]

    numeric_headings = [
        h for h in headings
        if re.fullmatch(r"\d+(?:[.,]\d+)+\.?", h.strip())
    ]

    table_captions = re.findall(
        r"(?im)^[ \t]*(?:tablo|çizelge|table)[ \t]+\d+[A-Z]?(?:[.:][ \t]*|[ \t]+|$)[^\n]*",
        text
    )

    stats["numeric_heading_count"] = len(numeric_headings)
    stats["table_caption_count"] = len(table_captions)
    stats["has_table_caption"] = bool(table_captions)
    stats["has_table"] = stats["table_caption_count"] > 0

    stats.update(structure_stats)
    return stats


def summarize_by_category(rows):
    categories = {}

    for row in rows:
        category = row["category"]
        categories.setdefault(category, []).append(row)

    summary = []

    numeric_fields = [
        "char_count",
        "token_count",
        "paragraph_count",
        "sentence_count",
        "average_sentence_length",
        "numeric_heading_count",
        "table_caption_count",
        "heading",
        "article",
        "clause",
        "subclause",
        "list_item",
        "paragraph",
        "table",
    ]

    for category, documents in categories.items():
        result = {
            "category": category,
            "document_count": len(documents),
        }

        for field in numeric_fields:
            result[f"average_{field}"] = mean(
                doc[field] for doc in documents
            )

        result["table_document_ratio"] = mean(
            int(doc["has_table"]) for doc in documents
        )

        summary.append(result)

    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Belge istatistiklerini hesaplar."
    )

    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--input", default="data/documents.jsonl")
    parser.add_argument("--output-dir", default="results")

    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(
        args.tokenizer,
        local_files_only=False
    )

    documents = load_documents(args.input)

    rows = [
        analyze_document(doc, tokenizer)
        for doc in documents
    ]

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if rows:
        with open(
            output_dir / "doc_stats.csv",
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    summary = summarize_by_category(rows)

    if summary:
        with open(
            output_dir / "doc_stats_by_category.csv",
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.DictWriter(file, fieldnames=summary[0].keys())
            writer.writeheader()
            writer.writerows(summary)

    print("Belge istatistikleri oluşturuldu.")
    print(f"Toplam belge: {len(rows)}")
    print(f"Çıktı klasörü: {output_dir}")


if __name__ == "__main__":
    main()
