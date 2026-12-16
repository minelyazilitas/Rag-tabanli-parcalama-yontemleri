import csv
import runpy
from pathlib import Path

import pytest
import yaml
from conftest import cfg_for, read_csv

from trchunk import run as runner
from trchunk.core.models import Chunk

SCRIPT = Path(__file__).parent.parent / "scripts" / "evidence_report.py"
script = runpy.run_path(str(SCRIPT))
build_report, mark_boundaries = script["build_report"], script["mark_boundaries"]


def make_run(data_dir, tmp_path, method="C1", **overrides):
    # Kelime tokenizer'ıyla 3 kelimelik parçalar: 4 kelimelik kanıtlar ikiye bölünüyor
    settings = {"chunking.chunk_size": 3, **overrides}
    return runner.run(cfg_for(method, **settings), "val", data_dir=data_dir, output_root=tmp_path / "results")


def rewrite_csv(path, change):
    rows = read_csv(path)
    change(rows)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_report_matches_runner_counts(data_dir, tmp_path, fakes):
    out = make_run(data_dir, tmp_path, **{"retrieval.top_k": 1})
    report = build_report([out], data_dir)
    rows = [r for r in read_csv(out / "per_question.csv") if r["excluded"] == "False"]
    split = [r["qid"] for r in rows if float(r["boundary_fragmentation"]) > 1]
    missed = [r["qid"] for r in rows if float(r["evidence_recall_at_1"]) == 0]
    # Örnekte ikisi de olmalı, yoksa test bir şey denemiyor
    assert split and missed
    line = next(x for x in report.splitlines() if x.startswith("| C1 |"))
    assert f"| {len(rows)} | {len(split)} | {len(missed)} |" in line
    for qid in set(split) | set(missed):
        assert f"### C1 · {qid}" in report
    # Cevapsız soru raporda yok
    assert "v4" not in report


def test_boundaries_are_marked_inside_evidence(data_dir, tmp_path, fakes):
    out = make_run(data_dir, tmp_path)
    report = build_report([out], data_dir)
    # v1'in kanıtı "Kayıt işlemleri eylülde yapılır." ilk parçanın sonunda bölünüyor
    section = report.split("### C1 · v1")[1].split("###")[0]
    assert "**«** Kayıt işlemleri eylülde **#0⟧ ⟦#1** yapılır. **»**" in section
    assert "2 parça" in section


def test_two_methods_side_by_side(data_dir, tmp_path, fakes):
    runs = [make_run(data_dir, tmp_path, m) for m in ("C1", "C2")]
    report = build_report(runs, data_dir)
    assert "C1 bölünen | C1 bulunamayan | C2 bölünen | C2 bulunamayan" in report
    assert "## C1:" in report and "## C2:" in report


def test_changed_run_is_rejected(data_dir, tmp_path, fakes):
    out = make_run(data_dir, tmp_path)
    # Koşudan sonra parça boyutu değişirse yeniden parçalama koşuyla tutmaz
    cfg = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))
    cfg["chunking"]["chunk_size"] = 50
    (out / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="tutmuyor"):
        build_report([out], data_dir)


def test_changed_recall_is_rejected(data_dir, tmp_path, fakes):
    out = make_run(data_dir, tmp_path)

    def change(rows):
        rows[0]["evidence_recall_at_5"] = "0.5"

    rewrite_csv(out / "per_question.csv", change)
    with pytest.raises(ValueError, match="tutmuyor"):
        build_report([out], data_dir)


def test_bad_inputs(data_dir, tmp_path, fakes):
    out = make_run(data_dir, tmp_path)
    with pytest.raises(ValueError, match="birden fazla"):
        build_report([out, out], data_dir)
    with pytest.raises(FileNotFoundError, match="koşu klasörü değil"):
        build_report([tmp_path], data_dir)


def test_mark_boundaries_with_overlap_and_markdown():
    text = "aa *bb* cc | dd ee"
    chunks = [Chunk("D", "D_C1_0000", text[0:10], 0, 10), Chunk("D", "D_C1_0001", text[8:18], 8, 18)]
    marked, labels = mark_boundaries(text, 3, 15, chunks, {"D_C1_0001"})
    # Overlap'te ikinci parça birincinin bitişinden önce başlıyor
    assert marked.index("⟦#1") < marked.index("#0⟧")
    # Belgedeki * ve | Markdown olarak okunmasın
    assert "\\*bb\\*" in marked and "\\|" in marked
    assert labels == ["#0 (bağlamda değil)", "#1 (bağlamda)"]
