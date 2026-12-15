"""Tarama tablosundan chunk boyutu ve overlap duyarlılık grafiklerini üretir."""

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

METRICS = {
    "recall_at_k": ("evidence_recall_at_5", "Evidence Recall@5"),
    "mean_context_tokens": ("mean_context_tokens", "Sorgu başına ortalama bağlam tokenı"),
}
SWEEP_COLUMNS = {"method", "top_k", "chunk_size", "overlap", *METRICS}


def read_sweep(path):
    """Read comparable top-5 rows keyed by method, chunk size and overlap."""
    methods = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = SWEEP_COLUMNS.difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Eksik CSV sütunları: {', '.join(sorted(missing))}")

        for row in reader:
            try:
                if int(row["top_k"]) != 5:
                    continue
                method = row["method"].strip()
                size = int(row["chunk_size"])
                overlap = float(row["overlap"])
                recall = float(row["recall_at_k"])
                tokens = float(row["mean_context_tokens"])
                if not method or size <= 0 or not 0 <= overlap <= 1 or not 0 <= recall <= 1 or not math.isfinite(tokens) or tokens < 0:
                    raise ValueError("Yöntem, boyut, overlap, recall veya token değeri geçersiz.")
                if (size, overlap) in methods[method]:
                    raise ValueError(f"Yinelenen ayar: {method}, boyut={size}, overlap={overlap:.1%}, top_k=5.")
            except (ValueError, AttributeError, TypeError) as exc:
                raise ValueError(f"CSV satırı {reader.line_num}: {exc}") from exc
            methods[method][size, overlap] = {"recall_at_k": recall, "mean_context_tokens": tokens}

    if not methods:
        raise ValueError("Tabloda top_k=5 için sonuç bulunamadı.")
    return methods


def draw_plot(methods, x_index, metric, output_dir):
    name, ylabel = METRICS[metric]
    dimensions = ("chunk_size", "overlap")
    axis_labels = ("Chunk boyutu (token)", "Overlap oranı")
    keys = {key for rows in methods.values() for key in rows}
    x_values = sorted({key[x_index] for key in keys})
    series = sorted({key[1 - x_index] for key in keys})
    columns = min(3, len(methods))
    rows = math.ceil(len(methods) / columns)
    fig, axes = plt.subplots(rows, columns, sharex=True, sharey=True, squeeze=False, figsize=(4 * columns, 2.7 * rows + 1))
    try:
        for axis, (method, values) in zip(axes.flat, sorted(methods.items())):
            for fixed in series:
                points = [(x, fixed) if x_index == 0 else (fixed, x) for x in x_values]
                y_values = [values.get(point, {}).get(metric, math.nan) for point in points]
                label = f"{fixed * 100:g}%" if x_index == 0 else f"{fixed} token"
                axis.plot(x_values, y_values, marker="o", label=label)
            axis.set_title(method)
            axis.set_xticks(x_values)
            axis.tick_params(axis="x", labelbottom=True)
            axis.grid(axis="y", alpha=0.25)
            if x_index == 1:
                axis.xaxis.set_major_formatter(PercentFormatter(xmax=1))

        # Setting a limit disables autoscaling for every panel sharing this axis.
        if metric == "recall_at_k":
            axes[0, 0].set_ylim(0, 1)
        else:
            axes[0, 0].set_ylim(bottom=0)

        for axis in list(axes.flat)[len(methods):]:
            axis.set_axis_off()
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncols=len(series), title=axis_labels[1 - x_index])
        fig.suptitle(f"{axis_labels[x_index]} · {ylabel} (top-k = 5)")
        fig.supxlabel(axis_labels[x_index])
        fig.supylabel(ylabel)
        fig.tight_layout(rect=(0, 0.03, 1, 0.82))
        for extension in ("png", "pdf"):
            fig.savefig(output_dir / f"sensitivity_{dimensions[x_index]}_{name}.{extension}", dpi=180)
    finally:
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", nargs="?", type=Path, default=Path("docs/sweep_c1_c5_val.csv"), help="Tarama sonuç CSV dosyası")
    parser.add_argument("--output-dir", type=Path, default=Path("figures"), help="PNG ve PDF çıktı dizini")
    args = parser.parse_args()
    try:
        methods = read_sweep(args.table)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for x_index in (0, 1):
            for metric in METRICS:
                draw_plot(methods, x_index, metric, args.output_dir)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
