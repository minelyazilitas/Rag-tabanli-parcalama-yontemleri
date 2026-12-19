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
