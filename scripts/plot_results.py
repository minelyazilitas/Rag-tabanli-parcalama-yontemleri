"""Doğrulama sonuçlarından yöntem, kategori, kalite–maliyet ve ablasyon grafikleri çizer."""

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

METRICS = (
    ("recall_at_k", "Evidence Recall@20", 1),
    ("coverage_at_k", "Evidence Coverage@20", 1),
    ("precision_at_k", "Context Precision@20", 1),
    ("mrr_at_10", "MRR@10", 1),
    ("ndcg_at_10", "nDCG@10", 1),
    ("judge_correctness", "Yanıt doğruluğu", 2),
    ("judge_completeness", "Yanıt tamlığı", 2),
    ("judge_faithfulness", "Kaynağa bağlılık", 2),
)
CATEGORIES = {"yapisal": "Yapısal", "duz": "Düz", "karma": "Karma"}
METHODS = ("C1", "C2", "C3", "C4", "C5", "C6")
COLORS = dict(zip(METHODS, ("#2867a0", "#009377", "#d47900", "#694ab1", "#a64d79", "#0d646d")))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_intervals(path):
    results = {}
    for row in read_csv(path):
        key = (row["category"], row["metric"], row["method"])
        if key in results:
            raise ValueError(f"{path}: yinelenen güven aralığı {key}.")
        results[key] = tuple(float(row[field]) if row[field] else None for field in ("mean", "ci_low", "ci_high"))
    return results


def plot_estimates(axis, intervals, category, metric, label, upper):
    for position, method in enumerate(METHODS):
        mean, low, high = intervals[category, metric, method]
        color = COLORS[method]
        if low is not None and high is not None:
            axis.vlines(position, low, high, color=color, linewidth=1.5)
            axis.scatter([position, position], [low, high], color=color, marker="_", s=55)
        axis.scatter(position, mean, color=color, s=30, zorder=3)
    axis.set_title(label)
    axis.set_xticks(range(len(METHODS)), METHODS)
    axis.set_ylim(0, upper * 1.05)
    if upper == 1:
        axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.grid(axis="y", alpha=0.25)


def plot_overall(intervals):
    figure, axes = plt.subplots(2, 4, figsize=(15.2, 6.8), layout="constrained")
    for axis, (metric, label, upper) in zip(axes.flat, METRICS):
        plot_estimates(axis, intervals, "all", metric, label, upper)
    figure.suptitle("Doğrulama kümesinde yöntem karşılaştırması · %95 belge bootstrap aralığı")
    return figure


def plot_categories(intervals):
    figure, axes = plt.subplots(2, 3, figsize=(12, 6.8), layout="constrained")
    for column, (category, name) in enumerate(CATEGORIES.items()):
        for row, (metric, label, upper) in enumerate(item for item in METRICS if item[0] in {"recall_at_k", "judge_correctness"}):
            plot_estimates(axes[row, column], intervals, category, metric, f"{name} · {label}", upper)
    figure.suptitle("Belge kategorisine göre yöntem performansı · %95 belge bootstrap aralığı")
    return figure


def read_quality_cost(summary, sweep, c6_summary=None):
    selected = {row["method"]: row for row in read_csv(summary)}
    sweep_rows = read_csv(sweep)
    points = {}
    for method in METHODS[:-1]:
        config = selected[method]
        matches = [row for row in sweep_rows if row["method"] == method and int(row["top_k"]) == 5
                   and row["split"] == "validation" and row["scope"] == "corpus" and int(row["context_budget"]) == 2048
                   and int(row["chunk_size"]) == int(config["chunk_size"]) and float(row["overlap"]) == float(config["overlap"])
                   and int(row["questions"]) == int(config["questions"])
                   and int(row["evaluated_questions"]) == int(config["evaluated_questions"])]
        if len(matches) != 1:
            raise ValueError(f"{sweep}: {method} için seçilen boyut ve overlap ile bir doğrulama k=5 satırı bekleniyor.")
        points[method] = (float(matches[0]["mean_context_tokens"]), float(matches[0]["recall_at_k"]))
    if c6_summary is not None:
        row = json.loads(c6_summary.read_text(encoding="utf-8"))
        reference = selected["C6"]
        if (row["method"], row["split"], row["scope"], row["top_k"], row["context_budget"]) != ("C6", "validation", "corpus", 5, 2048):
            raise ValueError(f"{c6_summary}: doğrulama kümesi için C6, corpus, k=5 ve 2048 token bütçesi gerekli.")
        if any(int(row[key]) != int(reference[key]) for key in ("questions", "evaluated_questions")):
            raise ValueError(f"{c6_summary}: soru sayıları karşılaştırma kümesiyle eşleşmiyor.")
        points["C6"] = (float(row["mean_context_tokens"]), float(row["evidence_recall_at_5"]))
    return points


def plot_quality_cost(points):
    figure, axis = plt.subplots(figsize=(8.5, 5.4), layout="constrained")
    for method, (tokens, recall) in points.items():
        axis.scatter(tokens, recall, color=COLORS[method], s=60, label=method)
    axis.set_title("Kalite–maliyet · Doğrulama, k=5")
    axis.set_xlabel("Sorgu başına ortalama bağlam tokenı")
    axis.set_ylabel("Evidence Recall@5")
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.set_ylim(0, 1.05)
    axis.margins(x=0.12)
    axis.grid(alpha=0.25)
    axis.legend(loc="lower right", ncols=3)
    if "C6" not in points:
        axis.text(0.02, 0.03, "C6 için k=5 ölçümü bulunmuyor.", transform=axis.transAxes, color="#4a4a4a")
    return figure


def read_ablations(path):
    rows = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith(("| Tam C6 |", *(f"| A{i} ·" for i in range(1, 6)))):
            continue
        label, recall, delta, *_ = [cell.strip() for cell in line.strip("|").split("|")]
        name = label.split(" · ", 1)[0]
        if name in rows:
            raise ValueError(f"{path}: yinelenen ablasyon {name}.")
        rows[name] = (label, float(recall), None if name == "Tam C6" else float(delta))
    names = ("Tam C6", "A1", "A2", "A3", "A4", "A5")
    if any(name not in rows for name in names):
        raise ValueError(f"{path}: tam C6 ve A1–A5 sonuçları gerekli.")
    return [rows[name] for name in names]


def plot_ablations(rows):
    figure, axis = plt.subplots(figsize=(9, 5.2), layout="constrained")
    labels, values, deltas = zip(*rows)
    bars = axis.barh(labels, values, color=[COLORS["C6"], *(["#6093b4"] * 5)])
    axis.bar_label(bars, labels=[f"{value:.1%}" if delta is None else f"{value:.1%} ({delta:+.2f} yp)"
                                for value, delta in zip(values, deltas)], padding=5)
    axis.axvline(values[0], color=COLORS["C6"], linestyle="--", linewidth=1, zorder=0)
    axis.set(xlim=(0, 1.13), xlabel="Evidence Recall@20", title="C6 ablasyonları · Tam C6’ya göre fark")
    axis.set_xticks([0, 0.25, 0.5, 0.75, 1])
    axis.xaxis.set_major_formatter(PercentFormatter(1))
    axis.invert_yaxis()
    return figure


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=Path("docs/e2e_val/summary.csv"))
    parser.add_argument("--intervals", type=Path, default=Path("docs/validation_analysis/bootstrap.csv"))
    parser.add_argument("--sweep", type=Path, default=Path("docs/sweep_c1_c5_val.csv"))
    parser.add_argument("--ablations", type=Path, default=Path("docs/validation_analysis/ablations.md"))
    parser.add_argument("--c6-top5-summary", type=Path, default=Path("docs/validation_analysis/c6_top5_summary.json"),
                        help="C6 k=5 ölçümünü içeren JSON özeti")
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args()
    try:
        intervals = read_intervals(args.intervals)
        quality_cost = read_quality_cost(args.summary, args.sweep, args.c6_top5_summary)
        ablations = read_ablations(args.ablations)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, plot, data in (
            ("results_overall", plot_overall, intervals),
            ("results_by_category", plot_categories, intervals),
            ("results_quality_cost", plot_quality_cost, quality_cost),
            ("results_ablations", plot_ablations, ablations),
        ):
            figure = plot(data)
            try:
                for extension in ("png", "pdf"):
                    figure.savefig(args.output_dir / f"{name}.{extension}", dpi=180)
            finally:
                plt.close(figure)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Dört grafik (PNG ve PDF): {args.output_dir}")


if __name__ == "__main__":
    main()
