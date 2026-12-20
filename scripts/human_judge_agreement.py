"""Form ve judge puanları arasındaki uyumu hesaplar (#94)."""

import argparse
import csv
from itertools import combinations
from pathlib import Path

METRICS = ("correctness", "completeness", "faithfulness")


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: eksik sutunlar: {sorted(missing)}")
        return list(reader)


def read_form(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = set(reader.fieldnames or [])
        missing = {"review_id", "answer"} - fields

        for metric in METRICS:
            if f"insan_{metric}" not in fields and metric not in fields:
                missing.add(metric)

        if missing:
            raise ValueError(f"{path}: eksik sutunlar: {sorted(missing)}")

        return list(reader)


def get_human_score(row, metric):
    preferred = f"insan_{metric}"
    if preferred in row:
        return parse_score(row[preferred])
    if metric in row:
        return parse_score(row[metric])
    raise ValueError(f"Eksik sutun: {metric}")


def make_index(rows, fields):
    index = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if not all(key) or key in index:
            raise ValueError(f"Eksik veya tekrarlanan anahtar: {key}")
        index[key] = row
    return index


def parse_score(value):
    if value is None or not value.strip():
        return None
    score = float(value)
    if score not in (0, 1, 2):
        raise ValueError(f"Gecersiz puan: {value}")
    return int(score)


def agreement(pairs):
    valid = [(a, b) for a, b in pairs if a is not None and b is not None]
    n = len(valid)

    if not n:
        return {
            "n": 0,
            "missing_pairs": len(pairs),
            "exact_agreement": None,
            "weighted_kappa": None,
            "mean_first": None,
            "mean_second": None,
        }

    first = [a for a, _ in valid]
    second = [b for _, b in valid]

    observed = sum((a - b) ** 2 for a, b in valid) / n

    expected = sum(
        first.count(i) * second.count(j) * (i - j) ** 2
        for i in range(3)
        for j in range(3)
    ) / (n * n)

    kappa = 1 - observed / expected if expected else None

    return {
        "n": n,
        "missing_pairs": len(pairs) - n,
        "exact_agreement": sum(a == b for a, b in valid) / n,
        "weighted_kappa": kappa,
        "mean_first": sum(first) / n,
        "mean_second": sum(second) / n,
    }


def build_agreement(forms, key_rows, judge_rows, *, source="human"):
    """Aynı kaynaktan gelen formları judge ile ve ortak kayıtlar üzerinden birbirleriyle karşılaştırır."""
    if source not in ("human", "mixed"):
        raise ValueError("Geçersiz form kaynağı")
    key_index = make_index(key_rows, ("review_id",))
    judge_index = make_index(judge_rows, ("method", "qid"))
    results = []
    reviewers = {}

    for name, rows in forms.items():
        human_index = make_index(rows, ("review_id",))
        reviewers[name] = {}

        for review_key, row in human_index.items():
            if review_key not in key_index:
                raise ValueError(f"Anahtarda bulunamadi: {review_key}")

            key = key_index[review_key]
            judge_key = (key["method"], key["qid"])

            if judge_key not in judge_index:
                raise ValueError(f"Judge sonucu bulunamadi: {judge_key}")

            judge = judge_index[judge_key]

            if row.get("answer") != judge.get("answer"):
                # Kor degerlendirme formundaki Excel guvenlik oneki.
                answer = row.get("answer", "")
                if not (
                    answer.startswith("'")
                    and answer[1:] == judge.get("answer")
                ):
                    raise ValueError(f"Yanit uyusmazligi: {review_key}")

            reviewers[name][review_key] = {
                metric: get_human_score(row, metric)
                for metric in METRICS
            }

        for metric in METRICS:
            pairs = []

            for review_key, scores in reviewers[name].items():
                key = key_index[review_key]
                judge = judge_index[(key["method"], key["qid"])]
                pairs.append((
                    scores[metric],
                    parse_score(judge[f"judge_{metric}"]),
                ))

            results.append({
                "comparison": f"{source}_judge",
                "first": name,
                "second": "judge",
                "metric": metric,
                **agreement(pairs),
            })

    for first, second in combinations(reviewers, 2):
        common = reviewers[first].keys() & reviewers[second].keys()

        for metric in METRICS:
            pairs = [
                (
                    reviewers[first][key][metric],
                    reviewers[second][key][metric],
                )
                for key in sorted(common)
            ]

            results.append({
                "comparison": f"{source}_{source}",
                "first": first,
                "second": second,
                "metric": metric,
                **agreement(pairs),
            })

    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forms", nargs="+", type=Path, required=True)
    parser.add_argument("--source", choices=("human", "mixed"), default="human",
                        help="Tüm formların puan kaynağı. İnsan ve model kararları birleştirildiyse mixed seçin.")
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--judge", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/human_judge_agreement.csv"),
    )
    args = parser.parse_args()

    try:
        forms = {}

        for path in args.forms:
            if path.stem in forms:
                raise ValueError(f"Tekrarlanan form adi: {path.stem}")
            forms[path.stem] = read_form(path)

        keys = read_csv(args.key, ["review_id", "method", "qid"])
        judges = read_csv(
            args.judge,
            ["method", "qid", "answer", *[f"judge_{m}" for m in METRICS]],
        )

        rows = build_agreement(forms, keys, judges, source=args.source)

        args.output.parent.mkdir(parents=True, exist_ok=True)

        with args.output.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))

    print(f"Uyum tablosu olusturuldu: {args.output}")


if __name__ == "__main__":
    main()
