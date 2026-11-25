# Bu dosya Excel'de hazırladığımız belge ve soru tablolarını documents.jsonl ve questions.jsonl dosyalarına çevirir.
# Kanıtların başlangıç ve bitiş konumlarını data/processed altındaki temiz metinlerden kendisi buluyor.
# Önce extract_texts.py çalıştırılmalı.
# Kullanmak için: python scripts/excel_to_jsonl.py Kitap1.xlsx

import json
import sys
from pathlib import Path

import openpyxl

CATEGORIES = {"Yapısal": "yapisal", "Düz": "duz", "Karma": "karma"}
QUESTION_TYPES = {
    "Tek cümle": "tek_parca",
    "Çok cümleli": "cok_cumle",
    "Bölümler arası": "bolumler_arasi",
    "Cevapsız": "cevapsiz",
}


def read_sheet(workbook, name):
    sheet = workbook[name]
    header = [cell.value for cell in sheet[1]]
    rows = []
    for values in sheet.iter_rows(min_row=2, values_only=True):
        # Tamamen boş satırları atla
        if any(v is not None for v in values):
            rows.append(dict(zip(header, values)))
    return rows


def remove_spaces(text):
    # Boşlukları at ama her harfin asıl metindeki yerini de sakla.
    chars = []
    places = []
    for i, c in enumerate(text):
        if not c.isspace():
            chars.append(c)
            places.append(i)
    return "".join(chars), places


def find_span(squeezed, places, part, begin):
    part, _ = remove_spaces(part)
    if not part:
        return None, begin
    # Aynı cümle belgede birkaç kez geçebiliyor (kanun ve yönetmelikte aynı cümle gibi).
    # Bir sorunun kanıtları genelde sırayla geldiği için önce bir önceki kanıttan sonrasına bakıyoruz.
    i = squeezed.find(part, begin)
    if i == -1:
        i = squeezed.find(part)
    if i == -1:
        return None, begin
    span = {"start": places[i], "end": places[i + len(part) - 1] + 1}
    return span, i + len(part)


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    if len(sys.argv) < 2:
        print("Kullanım: python scripts/excel_to_jsonl.py Kitap1.xlsx")
        return
    workbook = openpyxl.load_workbook(sys.argv[1], data_only=True)
    data_dir = Path("data")

    documents = []
    texts = {}
    for row in read_sheet(workbook, "Belgeler"):
        doc_id = row["BELGE"]
        # "Yapısal (yönetmelik)" gibi yazılmış, ilk kelimeye bakıyoruz
        category = CATEGORIES[row["TÜR"].split()[0]]
        text_path = f"processed/{doc_id}.txt"
        if not (data_dir / text_path).exists():
            print(f"UYARI  {doc_id}: {text_path} bulunamadı, önce extract_texts.py çalıştırın.")
            continue
        text = (data_dir / text_path).read_text(encoding="utf-8")
        texts[doc_id] = remove_spaces(text)
        documents.append({"doc_id": doc_id, "category": category, "source": row["KAYNAK LİNK"], "text_path": text_path})

    questions = []
    skipped = 0
    for row in read_sheet(workbook, "Sorular"):
        qid = f"q{int(row['NO']):03d}"
        doc_id = row["BELGE"]
        if doc_id not in texts:
            print(f"UYARI  {qid}: {doc_id} belgesi yok, soru eklenmedi.")
            skipped += 1
            continue

        # Birden fazla kanıt varsa
        evidence = []
        missing = []
        begin = 0
        if row["KANIT (PDF'ten birebir)"]:
            for part in str(row["KANIT (PDF'ten birebir)"]).split("||"):
                if not part.strip():
                    continue
                if texts[doc_id][0].count(remove_spaces(part)[0]) > 1:
                    print(f"UYARI  {qid} ({doc_id}): kanıt belgede birden fazla geçiyor, kontrol et -> {part.strip()[:40]}...")
                span, begin = find_span(texts[doc_id][0], texts[doc_id][1], part, begin)
                if span is None:
                    missing.append(part.strip())
                else:
                    evidence.append(span)
        if missing:
            print(f"UYARI  {qid} ({doc_id}): kanıt metinde bulunamadı, soru eklenmedi -> {missing[0][:70]}...")
            skipped += 1
            continue

        questions.append({
            "qid": qid,
            "doc_id": doc_id,
            "question": str(row["SORU"]).strip(),
            "question_type": QUESTION_TYPES[row["SORU TÜRÜ"]],
            "answer": str(row["CEVAP"]).strip(),
            "evidence": evidence,
            # Her soru kendi grubunda
            "group_id": qid,
        })

    write_jsonl(data_dir / "documents.jsonl", documents)
    write_jsonl(data_dir / "questions.jsonl", questions)
    print(f"{len(documents)} belge, {len(questions)} soru yazıldı. Eklenmeyen soru: {skipped}")


if __name__ == "__main__":
    main()
