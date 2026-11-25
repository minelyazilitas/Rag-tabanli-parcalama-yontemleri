# Bu dosya belgeleri eğitim, doğrulama ve test kümelerine ayırır.
# Bölme belge düzeyinde: bir belgenin bütün soruları aynı kümede kalıyor.
# Aynı kurumun belgeleri ve aynı group_id'ye sahip sorular da aynı kümeye gidiyor.
# Kullanmak için: python scripts/make_splits.py

import json
import random
import sys
from pathlib import Path

from trchunk.data.dataset import CATEGORIES, load_documents, load_questions

SEED = 42
SPLITS = ["train", "validation", "test"]
RATIOS = {"train": 0.6, "validation": 0.2, "test": 0.2}
# Aynı kurumdan gelen belgeler (belge adının başına göre). MTSK da Millî Eğitim Bakanlığı yönetmeliği.
SAME_SOURCE = {
    "DOGUS-": "Doğuş Üniversitesi",
    "SB-": "Sağlık Bakanlığı",
    "YOK-": "YÖK",
    "ADALET-": "Adalet Bakanlığı",
    "WEB-TPD-": "Türkiye Psikiyatri Derneği",
    "MEB-": "Millî Eğitim Bakanlığı",
    "MTSK": "Millî Eğitim Bakanlığı",
}


def source_of(doc_id):
    for prefix, source in SAME_SOURCE.items():
        if doc_id.startswith(prefix):
            return source
    return doc_id


def make_units(documents, questions):
    unit_of = {}
    for doc in documents:
        unit_of[doc.doc_id] = source_of(doc.doc_id)

    # Aynı group_id farklı belgelerde geçiyorsa o belgelerin birimlerini birleştiriyoruz
    docs_of_group = {}
    for q in questions:
        docs_of_group.setdefault(q["group_id"], set()).add(q["doc_id"])
    for doc_ids in docs_of_group.values():
        units = {unit_of[doc_id] for doc_id in doc_ids}
        if len(units) > 1:
            first = min(units)
            for doc_id in unit_of:
                if unit_of[doc_id] in units:
                    unit_of[doc_id] = first

    units = {}
    for doc in documents:
        units.setdefault(unit_of[doc.doc_id], []).append(doc)
    return list(units.values())


def split_units(units, seed=SEED):
    # Her kümede her kategoriden kaç belge olması gerektiğini hesapla
    targets = {name: {} for name in SPLITS}
    for category in CATEGORIES:
        total = sum(1 for unit in units for doc in unit if doc.category == category)
        targets["validation"][category] = round(total * RATIOS["validation"])
        targets["test"][category] = round(total * RATIOS["test"])
        targets["train"][category] = total - targets["validation"][category] - targets["test"][category]

    units = list(units)
    random.Random(seed).shuffle(units)
    units.sort(key=len, reverse=True)

    counts = {name: {category: 0 for category in CATEGORIES} for name in SPLITS}
    splits = {name: [] for name in SPLITS}
    for unit in units:
        # Bu birimin kategorilerinde en çok eksiği olan kümeyi seçiyoruz
        best = None
        best_need = None
        for name in SPLITS:
            need = 0
            for doc in unit:
                need += targets[name][doc.category] - counts[name][doc.category]
            if best is None or need > best_need:
                best = name
                best_need = need
        for doc in unit:
            splits[best].append(doc.doc_id)
            counts[best][doc.category] += 1

    for name in SPLITS:
        splits[name].sort()
    return splits


def check_splits(splits, documents, questions):
    errors = []
    split_of = {}
    for name in SPLITS:
        for doc_id in splits[name]:
            if doc_id in split_of:
                errors.append(f"{doc_id} hem {split_of[doc_id]} hem {name} kümesinde")
            split_of[doc_id] = name

    for doc in documents:
        if doc.doc_id not in split_of:
            errors.append(f"{doc.doc_id} hiçbir kümede değil")

    split_of_group = {}
    for q in questions:
        name = split_of.get(q["doc_id"])
        group = q["group_id"]
        if group in split_of_group and split_of_group[group] != name:
            errors.append(f"{group} grubunun soruları farklı kümelerde")
        split_of_group[group] = name

    # Aynı kurumun belgeleri de aynı kümede olmalı
    split_of_source = {}
    for doc_id, name in split_of.items():
        source = source_of(doc_id)
        if source in split_of_source and split_of_source[source] != name:
            errors.append(f"{source} belgeleri farklı kümelerde")
        split_of_source[source] = name

    category_of = {doc.doc_id: doc.category for doc in documents}
    for name in SPLITS:
        for category in CATEGORIES:
            if not any(category_of.get(doc_id) == category for doc_id in splits[name]):
                errors.append(f"{name} kümesinde hiç {category} belge yok")
    return errors


def main():
    documents = load_documents()
    questions = load_questions()

    splits = split_units(make_units(documents, questions))
    errors = check_splits(splits, documents, questions)
    for error in errors:
        print("HATA  ", error)
    if errors:
        sys.exit(1)

    output = {"seed": SEED}
    output.update(splits)
    with open(Path("data/splits.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(output, ensure_ascii=False, indent=2) + "\n")

    category_of = {doc.doc_id: doc.category for doc in documents}
    for name in SPLITS:
        doc_ids = set(splits[name])
        question_count = sum(1 for q in questions if q["doc_id"] in doc_ids)
        per_category = {category: sum(1 for d in doc_ids if category_of[d] == category) for category in CATEGORIES}
        print(f"{name:10} {len(doc_ids):2} belge {question_count:3} soru  {per_category}")
    print("data/splits.json yazıldı.")


if __name__ == "__main__":
    main()
