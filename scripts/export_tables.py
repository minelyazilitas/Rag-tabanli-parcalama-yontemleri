"""Nihai deney tablolarini CSV ve LaTeX olarak disa aktarir (#98)."""

import argparse
import csv
import math
from pathlib import Path

TABLES = {
    "summary": "summary.csv",
    "by_category": "by_category.csv",
    "by_question_type": "by_question_type.csv",
    "bootstrap": "analysis/bootstrap.csv",
    "paired": "analysis/paired.csv",
    "correlations": "analysis/correlations.csv",
}

INTEGER_COLUMNS = {
    "questions", "documents", "evaluated_questions",
    "answerable_questions", "unanswerable_questions",
    "n_chunks", "top_k", "chunk_size", "judge_failed",
    "undecided_answers",
}


def format_value(value, column="", digits=3):
    if value is None or value == "":
        return ""

    try:
        number = float(value)
    except (ValueError, TypeError):
        return str(value)

    if not math.isfinite(number):
        return ""

    if column in INTEGER_COLUMNS:
        return str(int(number))

    return f"{number:.{digits}f}".replace(".", ",")


def format_interval(mean, low, high, digits=3):
    values = [format_value(v, digits=digits) for v in (mean, low, high)]
    if not all(values):
        return ""

    return f"{values[0]} [{values[1]}–{values[2]}]"


def latex_escape(value):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }

    return "".join(replacements.get(c, c) for c in str(value))


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        rows = list(reader)

    if not fields or not rows:
        raise ValueError(f"Bos tablo: {path}")

    return fields, rows


def prepare_table(fields, rows, digits):
    fields = list(fields)
    mean_column = None

    for column in ("mean", "mean_difference"):
        if {column, "ci_low", "ci_high"}.issubset(fields):
            mean_column = column
            break

    if mean_column:
        fields.append("estimate_ci")

    output = []

    for row in rows:
        formatted = {
            key: format_value(value, key, digits)
            for key, value in row.items()
        }

        if mean_column:
            formatted["estimate_ci"] = format_interval(
                row[mean_column],
                row["ci_low"],
                row["ci_high"],
                digits,
            )

        output.append(formatted)

    return fields, output


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, delimiter=";"
        )
        writer.writeheader()
        writer.writerows(rows)


def write_latex(path, fields, rows):
    alignment = "l" * len(fields)

    lines = [
        r"\begin{tabular}{" + alignment + "}",
        r"\hline",
        " & ".join(latex_escape(f) for f in fields) + r" \\",
        r"\hline",
    ]

    for row in rows:
        cells = [
            latex_escape(row.get(f) or "–")
            for f in fields
        ]
        lines.append(" & ".join(cells) + r" \\")

    lines.extend([r"\hline", r"\end{tabular}"])

    path.write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("results/final"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("docs/exported_tables"),
    )
    parser.add_argument("--digits", type=int, default=3)

    args = parser.parse_args(argv)

    if not 0 <= args.digits <= 10:
        parser.error("--digits 0 ile 10 arasinda olmali")

    tables = {}

    for name, relative_path in TABLES.items():
        fields, rows = read_table(args.input_dir / relative_path)
        tables[name] = prepare_table(fields, rows, args.digits)

    fields, rows = read_table(args.input_dir / "summary.csv")
    cost_fields = [
        "method",
        "n_chunks",
        "mean_chunk_tokens",
        "mean_context_tokens",
        "mean_generation_seconds",
    ]
    cost_rows = [
        {key: row[key] for key in cost_fields}
        for row in rows
    ]
    tables["cost"] = prepare_table(
        cost_fields, cost_rows, args.digits
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)

    for name, (fields, rows) in tables.items():
        write_csv(args.output_dir / f"{name}.csv", fields, rows)
        write_latex(args.output_dir / f"{name}.tex", fields, rows)
        print(f"{name}: {len(rows)} satir aktarildi")

    print(f"Tablolar hazir: {args.output_dir}")


if __name__ == "__main__":
    main()
