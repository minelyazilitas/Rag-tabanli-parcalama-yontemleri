import argparse
import csv
from pathlib import Path
from statistics import mean

from trchunk.data.dataset import load_documents
from trchunk.text.statistics import document_statistics as analyze_document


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
        "word_count",
        "block_count",
        "average_paragraph_length",
        "numbered_list_count",
        "heading_density",
        "article_density",
        "numbered_list_density",
        "structural_density",
        "table_ratio",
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

    parser.add_argument("--input", default="data/documents.jsonl")
    parser.add_argument("--output-dir", default="results")

    args = parser.parse_args()

    documents = load_documents(args.input)

    rows = [
        analyze_document(doc)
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
