# Bu dosya documents.jsonl ve questions.jsonl dosyalarındaki hataları bulur.
# Kanıtın konumu kayarsa o sorunun bütün sonuçları yanlış çıkar o yüzden her soru eklendikten sonra çalıştırılmalı.
# Kullanmak için: python scripts/validate_dataset.py

import json
import sys

from trchunk.data.dataset import QUESTION_TYPES, load_documents

FIELDS = ["qid", "doc_id", "question", "question_type", "answer", "evidence", "group_id"]


def find_errors(documents_path, questions_path):
    """Soru ve kanıt kayıtlarını belge metinleriyle karşılaştırıp hataları döndürür."""
    texts = {}
    for doc in load_documents(documents_path):
        texts[doc.doc_id] = doc.text

    errors = []
    seen = set()
    with open(questions_path, encoding="utf-8") as f:
        lines = f.readlines()

    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            q = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"{line_no}. satır: JSON okunamadı")
            continue

        where = f"{line_no}. satır ({q.get('qid')})"

        for field in FIELDS:
            if field not in q:
                errors.append(f"{where}: '{field}' alanı yok")

        if q.get("qid") in seen:
            errors.append(f"{where}: bu qid daha önce kullanılmış")
        seen.add(q.get("qid"))

        if q.get("question_type") not in QUESTION_TYPES:
            errors.append(f"{where}: bilinmeyen soru tipi '{q.get('question_type')}'")

        text = texts.get(q.get("doc_id"))
        if text is None:
            errors.append(f"{where}: '{q.get('doc_id')}' diye bir belge yok")

        evidence = q.get("evidence", [])
        if q.get("question_type") == "cevapsiz" and evidence:
            errors.append(f"{where}: cevapsız soruda kanıt olmamalı")
        if q.get("question_type") != "cevapsiz" and not evidence:
            errors.append(f"{where}: kanıt yok")

        for span in evidence:
            start = span.get("start")
            end = span.get("end")
            if not isinstance(start, int) or not isinstance(end, int):
                errors.append(f"{where}: start ve end sayı olmalı")
            elif start >= end:
                errors.append(f"{where}: kanıtın başlangıcı ({start}) bitişinden ({end}) küçük olmalı")
            elif text is None:
                continue
            elif start < 0 or end > len(text):
                errors.append(f"{where}: kanıt ({start}-{end}) metnin dışına taşıyor, metin {len(text)} karakter")
            elif not text[start:end].strip():
                errors.append(f"{where}: kanıt ({start}-{end}) boş ya da sadece boşluk")

    return errors


def main():
    documents_path = sys.argv[1] if len(sys.argv) > 1 else "data/documents.jsonl"
    questions_path = sys.argv[2] if len(sys.argv) > 2 else "data/questions.jsonl"

    errors = find_errors(documents_path, questions_path)
    for error in errors:
        print("HATA  ", error)

    if errors:
        print(f"{len(errors)} hata bulundu.")
        sys.exit(1)
    print("Hata yok.")


if __name__ == "__main__":
    main()
