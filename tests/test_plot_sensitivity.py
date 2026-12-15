import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "plot_sensitivity.py"


def test_uses_only_top_five_rows(tmp_path):
    table = tmp_path / "sweep.csv"
    table.write_text(
        "method,top_k,chunk_size,overlap,recall_at_k,mean_context_tokens\n"
        "C1,3,256,0.1,0.3,100\n"
        "C1,5,256,0.1,0.6,200\n"
        "C1,10,256,0.1,0.9,300\n",
        encoding="utf-8-sig",
    )
    read_sweep = runpy.run_path(str(SCRIPT))["read_sweep"]
    assert read_sweep(table) == {"C1": {(256, 0.1): {"recall_at_k": 0.6, "mean_context_tokens": 200.0}}}


def test_single_command_exports_all_figures(tmp_path):
    subprocess.run([sys.executable, str(SCRIPT), "--output-dir", str(tmp_path)], cwd=ROOT, check=True, capture_output=True)
    expected = {
        f"sensitivity_{dimension}_{metric}.{extension}"
        for dimension in ("chunk_size", "overlap")
        for metric in ("evidence_recall_at_5", "mean_context_tokens")
        for extension in ("png", "pdf")
    }
    assert {path.name for path in tmp_path.iterdir()} == expected
    for path in tmp_path.iterdir():
        signature = b"\x89PNG\r\n\x1a\n" if path.suffix == ".png" else b"%PDF-"
        assert path.read_bytes().startswith(signature)


@pytest.mark.parametrize("x_index", [0, 1], ids=["chunk_size", "overlap"])
def test_shared_token_axis_includes_later_methods(tmp_path, monkeypatch, x_index):
    table = tmp_path / "sweep.csv"
    table.write_text(
        "method,top_k,chunk_size,overlap,recall_at_k,mean_context_tokens\n"
        "C1,5,256,0.1,0.5,500\n"
        "C2,5,256,0.1,0.6,1000\n",
        encoding="utf-8",
    )
    plot = runpy.run_path(str(SCRIPT))
    figures = []
    monkeypatch.setattr(Figure, "savefig", lambda figure, *args, **kwargs: figures.append(figure))

    plot["draw_plot"](plot["read_sweep"](table), x_index, "mean_context_tokens", tmp_path)

    first, second = figures[0].axes
    assert first.get_ylim() == second.get_ylim()
    for axis, expected_tokens in zip((first, second), (500, 1000)):
        lower, upper = axis.get_ylim()
        assert list(axis.lines[0].get_ydata()) == [expected_tokens]
        assert lower == 0
        assert lower <= expected_tokens <= upper
