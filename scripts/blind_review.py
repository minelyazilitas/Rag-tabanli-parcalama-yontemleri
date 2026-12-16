"""Yöntem ve soru türüne göre dengeli bir kör değerlendirme formu üretir."""

import argparse
import csv
import json
import random
import secrets
import sys
from collections import defaultdict
from pathlib import Path

FORM_FIELDS = ("review_id", "question", "context", "answer", "insan_correctness", "insan_completeness", "insan_faithfulness")
KEY_FIELDS = ("review_id", "method", "qid", "question_type", "doc_id")


def read_answers(folders):
    groups = defaultdict(list)
    methods = set()
    for folder in folders:
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        method = summary["method"]
        if not method or method in methods:
            raise ValueError(f"{folder}: her yöntem için bir koşu verin ({method!r}).")
        methods.add(method)
        questions = set()
        with (folder / "answers.jsonl").open(encoding="utf-8-sig") as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                qid = row["qid"]
                if not qid or qid in questions or not row["question_type"]:
                    raise ValueError(f"{folder}: eksik veya tekrarlanan soru bilgisi ({qid!r}).")
                questions.add(qid)
                groups[method, row["question_type"]].append({**row, "method": method})
        if not questions:
            raise ValueError(f"{folder}: answers.jsonl içinde yanıt yok.")
    return groups


def balanced_sample(groups, size, seed):
    """Fill each nonempty stratum once per round and redistribute exhausted quotas."""
    rng = random.Random(seed)
    pools = {key: sorted(groups[key], key=lambda row: row["qid"]) for key in sorted(groups)}
    if size > sum(map(len, pools.values())):
        raise ValueError(f"{size} yanıt için yeterli örnek yok. --size değerini azaltın.")
    for rows in pools.values():
        rng.shuffle(rows)
    sample = []
    while len(sample) < size:
        available = [key for key, rows in pools.items() if rows]
        rng.shuffle(available)
        sample.extend(pools[key].pop() for key in available[:size - len(sample)])
    rng.shuffle(sample)
    return sample


def spreadsheet_text(text):
    # CSV hücresi olarak açıldığında model ve belge metni formül çalıştırmasın.
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def review_rows(sample):
    form, key = [], []
    for index, row in enumerate(sample, start=1):
        review_id = f"R{index:03d}"
        context = "\n\n".join(f"[{n}]\n{chunk['text'].strip()}" for n, chunk in enumerate(row["context"], start=1))
        form.append({
            "review_id": review_id,
            "question": spreadsheet_text(row["question"]),
            "context": context or "(Parça bulunamadı.)",
            "answer": spreadsheet_text(row["answer"]),
        })
        key.append({"review_id": review_id, **{field: row[field] for field in KEY_FIELDS[1:]}})
    return form, key


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, help="summary.json ve answers.jsonl içeren koşu klasörleri")
    parser.add_argument("--size", type=int, default=100, help="Seçilecek yanıt sayısı")
    parser.add_argument("--seed", type=int, help="Özel tohumu kullanarak bir formu yeniden üretir")
    parser.add_argument("--output-dir", type=Path, default=Path("results/blind_review"))
    args = parser.parse_args()
    if args.size < 1:
        parser.error("--size pozitif olmalı.")
    seed = args.seed if args.seed is not None else secrets.randbits(256)
    try:
        form, key = review_rows(balanced_sample(read_answers(args.runs), args.size, seed))
        args.output_dir.mkdir(parents=True, exist_ok=True)
        write_csv(args.output_dir / "form.csv", FORM_FIELDS, form)
        write_csv(args.output_dir / "key.csv", KEY_FIELDS, key)
        (args.output_dir / "seed.txt").write_text(f"{seed}\n", encoding="ascii")
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(f"{len(form)} değerlendirme satırı: {args.output_dir / 'form.csv'}")
    print("Koordinatör dosyaları: key.csv ve seed.txt")


if __name__ == "__main__":
    main()
