import csv
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / "scripts" / "export_tables.py"))

format_interval = module["format_interval"]
format_value = module["format_value"]
latex_escape = module["latex_escape"]
prepare_table = module["prepare_table"]
write_csv = module["write_csv"]
write_latex = module["write_latex"]


def test_format_value():
    assert format_value("0.90476") == "0,905"
    assert format_value("66", "questions") == "66"
    assert format_value("") == ""
    assert format_value(None) == ""


def test_decimal_precision():
    assert format_value("0.8123", digits=2) == "0,81"


def test_format_interval():
    assert format_interval(
        "0.81", "0.77", "0.85", 2
    ) == "0,81 [0,77–0,85]"


def test_missing_interval():
    assert format_interval("0.81", "", "0.85") == ""


def test_latex_escape():
    assert latex_escape("recall_at_k") == r"recall\_at\_k"
    assert latex_escape("50%") == r"50\%"
    assert latex_escape("A&B") == r"A\&B"


def test_prepare_table():
    fields = ["mean", "ci_low", "ci_high"]
    rows = [
        {"mean": "0.81", "ci_low": "0.77", "ci_high": "0.85"}
    ]
    columns, result = prepare_table(fields, rows, 2)
    assert "estimate_ci" in columns
    assert result[0]["estimate_ci"] == "0,81 [0,77–0,85]"


def test_write_csv(tmp_path):
    path = tmp_path / "table.csv"
    write_csv(path, ["method", "mean"], [
        {"method": "C1", "mean": "0,905"}
    ])
    with path.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    assert rows == [{"method": "C1", "mean": "0,905"}]


def test_write_latex(tmp_path):
    path = tmp_path / "table.tex"
    write_latex(path, ["method", "mean"], [
        {"method": "C1", "mean": "0,905"}
    ])
    content = path.read_text(encoding="utf-8")
    assert r"\begin{tabular}" in content
    assert "C1 & 0,905" in content
    assert r"\end{tabular}" in content


def test_p_value_precision():
    assert format_value("0.001953125", "p_value") == "0,0020"
    assert format_value("0.029296875", "p_holm") == "0,0293"


def test_read_ablation_table(tmp_path):
    path = tmp_path / "ablations.md"
    path.write_text(
        "# Ablasyon\n\n"
        "| Kosu | Recall | Fark |\n"
        "|---|---:|---:|\n"
        "| C6 | 0.9286 | — |\n"
        "| A1 | 0.9286 | +0.00 |\n"
        "| A2 | 0.9226 | -0.60 |\n"
        "| A4 | 0.9107 | -1.79 |\n",
        encoding="utf-8",
    )

    fields, rows = module["read_ablation_table"](path)

    assert fields == ["Kosu", "Recall", "Fark"]
    assert rows[0]["Recall"] == "0,9286"
    assert rows[0]["Fark"] == ""
    assert rows[1]["Fark"] == "+0,00"
    assert rows[2]["Fark"] == "-0,60"
    assert rows[3]["Fark"] == "-1,79"

    latex_path = tmp_path / "ablations.tex"
    write_latex(latex_path, fields, rows)
    assert "C6 & 0,9286 & –" in latex_path.read_text(
        encoding="utf-8"
    )


def test_build_summary_short():
    summary = [{
        "method": "C1",
        "recall_at_k": "0.90476",
        "mrr_at_10": "0.80347",
        "mean_context_tokens": "2041.727",
        "mean_judge_correctness": "1.392857",
        "mean_judge_completeness": "1.142857",
        "mean_judge_faithfulness": "1.918367",
    }]

    bootstrap = [
        {
            "method": "C1",
            "category": "all",
            "metric": "recall_at_k",
            "ci_low": "0.823",
            "ci_high": "0.972",
        },
        {
            "method": "C1",
            "category": "all",
            "metric": "judge_correctness",
            "ci_low": "1.145",
            "ci_high": "1.646",
        },
    ]

    fields, rows = module["build_summary_short"](
        summary, bootstrap, 3
    )

    assert len(fields) == 7
    assert list(rows[0].values()) == [
        "C1",
        "0,905 [0,823–0,972]",
        "0,803",
        "2042",
        "1,393 [1,145–1,646]",
        "1,143",
        "1,918",
    ]


def test_final_ablation_exports_match_all_source_cells(tmp_path):
    source = ROOT / "docs" / "final"
    module["main"](["--input-dir", str(source), "--output-dir", str(tmp_path)])
    lines = (source / "ablations.md").read_text(encoding="utf-8").splitlines()
    expected = []
    for line in lines:
        if line.startswith(("| Tam C6 ", "| A")):
            label, *metrics = [cell.strip() for cell in line.strip("|").split("|")]
            expected.append([label, *[v.replace(".", ",") if v != "—" else "" for v in metrics]])
    assert [row[0].split(" · ")[0] for row in expected] == ["Tam C6", "A1", "A2", "A3", "A4", "A5"]

    with (tmp_path / "ablations.csv").open(encoding="utf-8-sig", newline="") as stream:
        assert list(csv.reader(stream, delimiter=";"))[1:] == expected
    tex = (tmp_path / "ablations.tex").read_text(encoding="utf-8")
    data_lines = [line for line in tex.splitlines() if " & " in line][1:]
    assert data_lines == [" & ".join(cell or "–" for cell in row) + r" \\" for row in expected]
