import csv
import runpy
from pathlib import Path

import pytest

from trchunk.chunking.registry import available_chunkers
from trchunk.config import DEFAULT_CONFIG, PROJECT_ROOT, load_config

SCRIPT = Path(__file__).parent.parent / "scripts" / "combine_summaries.py"
script = runpy.run_path(str(SCRIPT))
combine, write_csv = script["combine"], script["write_csv"]


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
def test_method_config_uses_base_settings(method):
    cfg = load_config(PROJECT_ROOT / "configs" / f"{method.lower()}.yaml")
    assert cfg["method"]["name"] == method
    assert method in available_chunkers()
    assert cfg["chunking"] == {"chunk_size": 512, "overlap": 0.1}
    assert cfg["retrieval"]["top_k"] == 5
    # Yöntem adı dışında her şey base.yaml ile aynı olmalı
    base = load_config(DEFAULT_CONFIG)
    base["method"]["name"] = method
    assert cfg == base


def make_run(root, name, text):
    run = root / name
    run.mkdir()
    (run / "summary.csv").write_text(text, encoding="utf-8-sig")
    return run


def test_combine_keeps_all_columns(tmp_path):
    # İkinci koşuda fazladan bir sütun var, birincide boş kalmalı
    runs = [
        make_run(tmp_path, "2026-12-10_c1","run,method,evidence_recall_at_5\nc1,C1,0.5\n"),
        make_run(tmp_path, "2026-12-10_c2", "run,method,evidence_recall_at_5,extra\nc2,C2,0.75,x\n"),
    ]
    output = tmp_path / "out" / "all.csv"
    columns = write_csv(combine(runs), output)

    with open(output, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert columns == ["folder", "run", "method", "evidence_recall_at_5", "extra"]
    assert [r["method"] for r in rows] == ["C1", "C2"]
    assert rows[0]["folder"] == "2026-12-10_c1"
    assert rows[0]["extra"] == ""
    assert rows[1]["evidence_recall_at_5"] == "0.75"


def test_combine_accepts_file_path_and_turkish_text(tmp_path):
    run = make_run(tmp_path, "c3_doğrulama", "method,not\nC3,çok düşük\n")
    assert combine([run / "summary.csv"]) == [{"folder": "c3_doğrulama", "method": "C3", "not": "çok düşük"}]


def test_combine_errors(tmp_path):
    with pytest.raises(FileNotFoundError):
        combine([tmp_path])
    run = make_run(tmp_path, "empty", "method\n")
    with pytest.raises(ValueError, match="boş"):
        combine([run])
    run = make_run(tmp_path, "twice", "method\nC1\n")
    with pytest.raises(ValueError, match="iki kez"):
        combine([run, run / "summary.csv"])


def test_combine_rejects_other_files(tmp_path):
    run = make_run(tmp_path, "run", "method\nC1\n")
    (run / "per_question.csv").write_text("qid,method\nq1,C1\n", encoding="utf-8-sig")
    with pytest.raises(ValueError, match="yalnız summary.csv"):
        combine([run / "per_question.csv"])


@pytest.mark.parametrize("text", ["method,a\nC1,1,2\n", "method,a\nC1\n"])
def test_combine_rejects_broken_rows(tmp_path, text):
    run = make_run(tmp_path, "broken", text)
    with pytest.raises(ValueError, match="tutmayan"):
        combine([run])
