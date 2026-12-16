"""Belge bootstrap'i, eşleştirilmiş yöntem testleri ve erişim-yanıt ilişkisi (#89–91)."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations, product
from math import isfinite
from pathlib import Path

from scipy.stats import spearmanr

from trchunk.evaluation.inference import document_interval, document_totals, holm, paired_pvalue

RETRIEVAL = {
    "recall_at_k": "evidence_recall_at_{k}",
    "coverage_at_k": "evidence_coverage_at_{k}",
    "precision_at_k": "context_precision_at_{k}",
    "mrr_at_10": "mrr_at_10",
    "ndcg_at_10": "ndcg_at_10",
    "boundary_fragmentation": "boundary_fragmentation",
    "uncovered_evidence_count": "uncovered_evidence_count",
    "unbudgeted_recall_at_k": "unbudgeted_evidence_recall_at_{k}",
    "unbudgeted_coverage_at_k": "unbudgeted_evidence_coverage_at_{k}",
    "unbudgeted_precision_at_k": "unbudgeted_context_precision_at_{k}",
}
OUTCOMES = ("judge_correctness", "judge_completeness", "judge_faithfulness")
RESPONSE = (*OUTCOMES, "judge_correctness_unanswerable", "correct_abstention_rate",
            "false_abstention_rate", "false_abstention_rate_with_evidence", "answer_truncated_rate")
IDENTITY = ("qid", "doc_id", "category", "question_type")
CASE_KINDS = ("full_evidence_incorrect", "partial_evidence_incorrect", "no_evidence_correct")
TABLE_FIELDS = {
    "bootstrap": ("method", "category", "metric", "questions", "documents", "mean", "ci_low", "ci_high"),
    "paired": ("method_a", "method_b", "metric", "questions", "documents", "mean_difference", "ci_low", "ci_high",
               "win_loss_effect", "p_value", "p_holm"),
    "correlations": ("method", "category", "retrieval_metric", "answer_metric", "questions", "documents", "spearman_rho"),
    "discordance_counts": ("method", "category", "scored_questions", *CASE_KINDS),
    "discordance_questions": ("method", "case", *IDENTITY, "recall_at_k", "coverage_at_k", "judge_correctness", "answer"),
}


def number(value: str | None) -> float | None:
    if value in ("", None):
        return None
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"Sonlu ölçüm bekleniyor: {value!r}")
    return result


def flag(value: str | None) -> bool | None:
    if value in ("", None):
        return None
    if value not in ("True", "False"):
        raise ValueError(f"True veya False bekleniyor: {value!r}")
    return value == "True"


def normalize(row: dict, k: int | None) -> dict:
    answerable = row["question_type"] != "cevapsiz"
    excluded = flag(row.get("excluded"))
    if excluded is not None and excluded == answerable:
        raise ValueError(f"{row['qid']}: excluded ve question_type uyuşmuyor")
    retrieval = {
        metric: number(row.get(metric if k is None else field.format(k=k))) if answerable else None
        for metric, field in RETRIEVAL.items()
    }
    judge = {metric: number(row.get(metric)) for metric in OUTCOMES}
    if any(value not in (None, 0, 1, 2) for value in judge.values()):
        raise ValueError(f"{row['qid']}: judge puanı 0, 1 veya 2 olmalı")
    abstained = flag(row.get("abstained"))
    return {
        **{key: row[key] for key in IDENTITY}, **retrieval,
        "judge_correctness": judge["judge_correctness"] if answerable else None,
        "judge_correctness_unanswerable": judge["judge_correctness"] if not answerable else None,
        "judge_completeness": judge["judge_completeness"] if answerable else None,
        "judge_faithfulness": judge["judge_faithfulness"],
        "correct_abstention_rate": abstained if not answerable else None,
        "false_abstention_rate": abstained if answerable else None,
        "false_abstention_rate_with_evidence": abstained if retrieval["recall_at_k"] == 1 else None,
        "answer_truncated_rate": flag(row.get("answer_truncated")),
        "answer": "\n".join(line.rstrip() for line in (row.get("answer") or "").splitlines()),
    }


def load_questions(inputs: list[Path]) -> tuple[dict[str, dict[str, dict]], int]:
    """#37 birleştirilmiş CSV'sini veya doğrudan koşucu klasörlerini okur."""
    methods: dict[str, dict[str, dict]] = defaultdict(dict)
    combined = len(inputs) == 1 and inputs[0].is_file()
    if not combined and not all(path.is_dir() for path in inputs):
        raise ValueError("Bir birleştirilmiş CSV veya koşu klasörleri verilmeli")
    settings = set()
    top_ks = set()
    method_folders = set()
    for path in inputs:
        if not combined:
            summary = json.loads((path / "summary.json").read_text(encoding="utf-8"))
            method, k = summary["method"], summary["top_k"]
            if method in method_folders:
                raise ValueError(f"Aynı yöntem için birden fazla koşu: {method}")
            method_folders.add(method)
            settings.add((summary["split"], summary["scope"], summary["context_budget"]))
        csv_path = path if combined else path / "per_question.csv"
        with csv_path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            columns = {"recall_at_k", "coverage_at_k", "method", "top_k"} if combined else {
                RETRIEVAL[metric].format(k=k) for metric in ("recall_at_k", "coverage_at_k")
            }
            missing = set(IDENTITY).union(columns) - set(reader.fieldnames or ())
            if missing:
                raise ValueError(f"{csv_path}: eksik sütunlar: {', '.join(sorted(missing))}")
            source_rows = list(reader)
            if not source_rows:
                raise ValueError(f"{csv_path}: soru satırı yok")
            for raw in source_rows:
                if combined:
                    method, k = raw["method"], int(raw["top_k"])
                top_ks.add(k)
                row = normalize(raw, None if combined else k)
                if not method or not all(row[key] for key in IDENTITY):
                    raise ValueError(f"{csv_path}: boş yöntem, soru veya belge bilgisi")
                if row["qid"] in methods[method]:
                    raise ValueError(f"{method}: yinelenen soru {row['qid']}")
                methods[method][row["qid"]] = row
    if len(settings) > 1 or len(top_ks) != 1:
        raise ValueError("Koşular boş veya bölüm, kapsam, bağlam bütçesi ya da k değerleri farklı")
    identities = [{qid: tuple(row[key] for key in IDENTITY[1:]) for qid, row in rows.items()} for rows in methods.values()]
    if any(items != identities[0] for items in identities):
        raise ValueError("Yöntemlerin soru listeleri veya belge bilgileri eşleşmiyor")
    return dict(sorted(methods.items())), top_ks.pop()


def grouped(rows: list[dict]):
    yield "all", rows
    categories = defaultdict(list)
    for row in rows:
        categories[row["category"]].append(row)
    yield from sorted(categories.items())


def bootstrap(method: str, category: str, rows: list[dict], samples: int, seed: int) -> list[dict]:
    results = []
    for metric in (*RETRIEVAL, *RESPONSE):
        totals, counts = document_totals((row["doc_id"], row[metric]) for row in rows if row[metric] is not None)
        if not len(counts):
            continue
        low, high = document_interval(totals, counts, samples, seed)
        results.append(dict(method=method, category=category, metric=metric, questions=int(counts.sum()), documents=len(counts),
                            mean=float(totals.sum() / counts.sum()), ci_low=low, ci_high=high))
    return results


def paired(methods: dict[str, dict[str, dict]], samples: int, seed: int) -> list[dict]:
    results = []
    for (method_a, first), (method_b, second) in combinations(methods.items(), 2):
        for metric in (*RETRIEVAL, *RESPONSE):
            differences = [
                (first[qid]["doc_id"], float(first[qid][metric]) - float(second[qid][metric]))
                for qid in sorted(first) if first[qid][metric] is not None and second[qid][metric] is not None
            ]
            if not differences:
                continue
            totals, counts = document_totals(differences)
            low, high = document_interval(totals, counts, samples, seed)
            direction = sum((value > 0) - (value < 0) for _, value in differences) / len(differences)
            results.append(dict(method_a=method_a, method_b=method_b, metric=metric,
                                questions=len(differences), documents=len(counts),
                                mean_difference=float(totals.sum() / counts.sum()), ci_low=low, ci_high=high,
                                win_loss_effect=direction, p_value=paired_pvalue(totals, samples, seed), p_holm=None))
    families = defaultdict(list)
    for row in results:
        if row["p_value"] is not None:
            families[row["metric"]].append(row)
    for family in families.values():
        for row, adjusted in zip(family, holm([row["p_value"] for row in family])):
            row["p_holm"] = adjusted
    return results


def correlations(method: str, category: str, rows: list[dict]) -> list[dict]:
    results = []
    for x, y in product(("recall_at_k", "coverage_at_k"), ("judge_correctness", "judge_faithfulness")):
        observations = [(r[x], r[y], r["doc_id"]) for r in rows if r[x] is not None and r[y] is not None]
        left, right, docs = zip(*observations) if observations else ((), (), ())
        rho = float(spearmanr(left, right).statistic) if len(set(left)) > 1 and len(set(right)) > 1 else None
        results.append(dict(method=method, category=category, retrieval_metric=x, answer_metric=y,
                            questions=len(observations), documents=len(set(docs)), spearman_rho=rho))
    return results


def discordance(row: dict) -> str | None:
    recall, coverage, correctness = row["recall_at_k"], row["coverage_at_k"], row["judge_correctness"]
    if recall is None or coverage is None:
        return None
    if correctness == 0:
        if recall == 1:
            return "full_evidence_incorrect"
        if coverage > 0 and recall < 1:
            return "partial_evidence_incorrect"
    if coverage == 0 and correctness == 2:
        return "no_evidence_correct"
    return None


def build_tables(methods: dict[str, dict[str, dict]], samples: int, seed: int) -> dict[str, list[dict]]:
    tables = {name: [] for name in TABLE_FIELDS}
    tables["paired"] = paired(methods, samples, seed)
    for method, values in methods.items():
        rows = [values[qid] for qid in sorted(values)]
        cases = {row["qid"]: discordance(row) for row in rows}
        for category, group in grouped(rows):
            tables["bootstrap"].extend(bootstrap(method, category, group, samples, seed))
            tables["correlations"].extend(correlations(method, category, group))
            counts = Counter(cases[row["qid"]] for row in group)
            scored = sum(row["judge_correctness"] is not None and row["recall_at_k"] is not None
                         and row["coverage_at_k"] is not None for row in group)
            tables["discordance_counts"].append(dict(method=method, category=category, scored_questions=scored,
                                                     **{key: counts[key] for key in CASE_KINDS}))
        for row in rows:
            if case := cases[row["qid"]]:
                tables["discordance_questions"].append({
                    "method": method, "case": case,
                    **{key: row[key] for key in TABLE_FIELDS["discordance_questions"][2:]},
                })
    return tables


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Birleştirilmiş CSV veya koşu klasörleri")
    parser.add_argument("--output-dir", type=Path, default=Path("results/validation_analysis"))
    parser.add_argument("--samples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=491)
    args = parser.parse_args()
    if args.samples < 1 or args.seed < 0:
        parser.error("--samples pozitif ve --seed negatif olmayan bir tamsayı olmalı")
    try:
        methods, k = load_questions(args.inputs)
        tables = build_tables(methods, args.samples, args.seed)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, fields in TABLE_FIELDS.items():
        with (args.output_dir / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(tables[name])
    print(f"k={k}, {len(methods)} yöntem. Çıktı dizini {args.output_dir}")


if __name__ == "__main__":
    main()
