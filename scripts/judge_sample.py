"""Puanlanmış bir koşudan elle kontrol için soru türüne göre dengeli örneklem çıkarır (#35).

    python scripts/judge_sample.py results/<koşu klasörü> --per-type 5 --out results/judge_sample.csv

Her satırda soru, referans yanıt, sistemin yanıtı, üç puan ve judge'ın gerekçeleri bulunur.
Kontrol eden insan "insan_*" sütunlarına kendi puanını yazar; puanları görmeden yazması için judge_* ve
reason_* sütunlarını gizleyerek doldurması önerilir. Örneklem seed ile sabittir.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from trchunk.evaluation.judge import CRITERIA
from trchunk.run import write_csv


def sample(folder: Path, per_type: int, seed: int) -> list[dict]:
    answers = [json.loads(line) for line in (folder / "answers.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    judged = defaultdict(dict)
    for line in (folder / "judgments.jsonl").read_text(encoding="utf-8").splitlines():
        j = json.loads(line)
        judged[j["qid"]][j["criterion"]] = j
    by_type = defaultdict(list)
    for a in answers:
        by_type[a["question_type"]].append(a)
    rng, rows = random.Random(seed), []
    for question_type in sorted(by_type):
        for a in rng.sample(by_type[question_type], min(per_type, len(by_type[question_type]))):
            row = {"qid": a["qid"], "question_type": question_type, "question": a["question"],
                   "reference_answer": a["reference_answer"], "answer": a["answer"]}
            for c in CRITERIA:
                j = judged[a["qid"]][c]
                row[f"judge_{c}"] = j["score"]
                row[f"reason_{c}"] = j["reason"] if j["score"] is not None or j["skipped"] else f"HATA: {j['error']}"
            row.update({f"insan_{c}": "" for c in CRITERIA})
            rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--per-type", type=int, default=5)
    parser.add_argument("--seed", type=int, default=491)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = sample(args.folder, args.per_type, args.seed)
    write_csv(args.out, rows)
    print(f"{len(rows)} satır: {args.out}")


if __name__ == "__main__":
    main()
