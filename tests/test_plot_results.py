import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "plot_results.py"


def test_quality_cost_uses_top_five_and_keeps_unmeasured_method_out(tmp_path):
    read_quality_cost = runpy.run_path(str(SCRIPT))["read_quality_cost"]
    summary = ROOT / "docs/e2e_val/summary.csv"
    sweep = ROOT / "docs/sweep_c1_c5_val.csv"
    points = read_quality_cost(summary, sweep)
    assert list(points) == ["C1", "C2", "C3", "C4", "C5"]
    assert all(tokens < 2048 and 0 < recall < 1 for tokens, recall in points.values())
    replayed_c6 = ROOT / "docs/validation_analysis/c6_top5_summary.json"
    assert read_quality_cost(summary, sweep, replayed_c6)["C6"] == pytest.approx((587.536231884058, 0.6817733990147784))
    c6 = tmp_path / "summary.json"
    record = {"method": "C6", "split": "validation", "scope": "corpus", "top_k": 20, "context_budget": 2048,
              "questions": 69, "evaluated_questions": 58, "mean_context_tokens": 750, "evidence_recall_at_5": 0.62}
    c6.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="k=5"):
        read_quality_cost(summary, sweep, c6)
    c6.write_text(json.dumps({**record, "top_k": 5}), encoding="utf-8")
    assert read_quality_cost(summary, sweep, c6) == {**points, "C6": (750.0, 0.62)}


def test_plot_results_exports_expected_png_and_pdf_files(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    output = tmp_path / "çıktı"
    result = subprocess.run([sys.executable, str(SCRIPT), "--output-dir", str(output)], cwd=ROOT, capture_output=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert "çıktı" in result.stdout
    names = ("overall", "by_category", "quality_cost", "ablations")
    assert {p.name for p in output.iterdir()} == {f"results_{name}.{ext}" for name in names for ext in ("png", "pdf")}
    for name in names:
        assert (output / f"results_{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert (output / f"results_{name}.pdf").read_bytes().startswith(b"%PDF-")
