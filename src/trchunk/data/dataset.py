# Belgeleri ve soruları jsonl dosyalarından okuyan fonksiyonlar.
# jsonl dosyasında her satır ayrı bir belge ya da ayrı bir soru.

import json
from pathlib import Path

from trchunk.core import Document

CATEGORIES = ["yapisal", "duz", "karma"]
QUESTION_TYPES = ["tek_parca", "cok_cumle", "bolumler_arasi", "cevapsiz"]


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            # Boş satırları atlıyoruz
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_documents(path="data/documents.jsonl"):
    path = Path(path)
    documents = []
    for row in read_jsonl(path):
        if row["category"] not in CATEGORIES:
            raise ValueError(f"{row['doc_id']}: bilinmeyen kategori '{row['category']}'")
        # text_path, documents.jsonl dosyasının bulunduğu klasöre göre yazılıyor
        text = (path.parent / row["text_path"]).read_text(encoding="utf-8")
        metadata = {"source": row["source"], "text_path": row["text_path"]}
        documents.append(Document(doc_id=row["doc_id"], text=text, category=row["category"], metadata=metadata))
    return documents


def load_questions(path="data/questions.jsonl"):
    questions = read_jsonl(path)
    for q in questions:
        if q["question_type"] not in QUESTION_TYPES:
            raise ValueError(f"{q['qid']}: bilinmeyen soru tipi '{q['question_type']}'")
    return questions
