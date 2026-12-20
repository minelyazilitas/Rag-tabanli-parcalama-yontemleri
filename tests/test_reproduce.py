import csv
import json
import runpy
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "reproduce.py"
script = runpy.run_path(str(SCRIPT))
same_value, compare_rows, check = script["same_value"], script["compare_rows"], script["check"]
Mismatch = script["Mismatch"]
# Fonksiyonların gördüğü asıl değişkenler burada. run'ı değiştirmek için bunu kullanıyoruz.
script_globals = script["check"].__globals__


@pytest.fixture(autouse=True)
def empty_checks():
    script["checks"].clear()
    yield
    script["checks"].clear()


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_run(folder, top_k=20, recall="1.0", judge=False):
    folder.mkdir(parents=True)
    (folder / "summary.json").write_text(json.dumps({"top_k": top_k}), encoding="utf-8")
    if judge:
        (folder / "judge.yaml").write_text("model: x\n", encoding="utf-8")
    row = {"qid": "q1", f"evidence_recall_at_{top_k}": recall, f"evidence_coverage_at_{top_k}": "1.0",
           f"context_precision_at_{top_k}": "0.05", "mrr_at_10": "0.5", "ndcg_at_10": "0.6",
           "boundary_fragmentation": "2.0", "context_chunks": "16", "context_tokens": "2048"}
    write_csv(folder / "per_question.csv", [row])
    return folder


def test_same_value_allows_only_last_digit_changes():
    # Windows ve Mac'te son basamak farklı çıkabiliyor, bu aynı sayılmalı
    assert same_value("0.9047619047619049", "0.9047619047619048")
    assert same_value("", "") and same_value("Belgede bu bilgi yok.", "Belgede bu bilgi yok.")
    assert not same_value("0.904", "0.905")
    assert not same_value("", "0.0")
    assert not same_value("True", "False")


def test_compare_rows_finds_changed_and_missing_rows():
    reference = [{"method": "C1", "qid": "q1", "recall_at_k": "1.0"},
                 {"method": "C1", "qid": "q2", "recall_at_k": "0.5"}]
    ours = [{"method": "C1", "qid": "q1", "recall_at_k": "0.0"}]
    differences = compare_rows(ours, reference, ("method", "qid"), ["recall_at_k"])
    assert len(differences) == 2
    assert "('C1', 'q2')" in differences[0]
    assert differences[1] == "C1/q1 recall_at_k: '0.0', depoda '1.0'"
    assert compare_rows(reference, reference, ("method", "qid"), ["recall_at_k"]) == []


def test_check_stops_only_for_retrieval_differences():
    check("aynı", [])
    check("yanıtlar", ["q1 farklı"], warn_only=True)
    with pytest.raises(Mismatch, match="erişim"):
        check("erişim", ["q1 farklı"])
    assert [status for status, _, _ in script["checks"]] == ["AYNI", "UYARI", "FARKLI"]


def test_check_retrieval_reads_columns_of_run_k(tmp_path):
    folder = make_run(tmp_path / "C1" / "run")
    reference = tmp_path / "reference.csv"
    write_csv(reference, [{"method": "C1", "qid": "q1", "recall_at_k": "1.0", "coverage_at_k": "1.0",
                           "precision_at_k": "0.05", "mrr_at_10": "0.5", "ndcg_at_10": "0.6",
                           "boundary_fragmentation": "2.0", "context_chunks": "16", "context_tokens": "2048"}])
    script["check_retrieval"]("aynı koşu", {"C1": folder}, reference)
    # k=20 sütunu değişince fark bulunmalı
    changed = make_run(tmp_path / "C1" / "changed", recall="0.0")
    with pytest.raises(Mismatch):
        script["check_retrieval"]("değişen koşu", {"C1": changed}, reference)
    assert [status for status, _, _ in script["checks"]] == ["AYNI", "FARKLI"]


def test_run_once_skips_finished_runs(tmp_path, monkeypatch):
    calls = []

    def fake_run(args):
        calls.append([str(a) for a in args])
        make_run(Path(args[-1]) / "new_run", judge=True)

    monkeypatch.setitem(script_globals, "run", fake_run)
    folder = tmp_path / "C1"
    old = make_run(folder / "old_run")
    # Biten koşu varsa tekrar çalıştırılmıyor
    assert script["run_once"](folder, ["--selected", "C1"], llm=False) == old
    assert calls == []
    # Yanıtlı koşu isteniyorsa judge'sız koşu yetmiyor
    assert script["run_once"](folder, ["--selected", "C1"], llm=True) == folder / "new_run"
    assert calls[0][:3] == ["-m", "trchunk.run", "--selected"]
    assert "llm.enabled=true" in calls[0] and "judge.enabled=true" in calls[0]


def test_compare_tables_and_text(tmp_path):
    first, second = tmp_path / "a.csv", tmp_path / "b.csv"
    write_csv(first, [{"method": "C1", "mean": "0.30000000000000004"}])
    write_csv(second, [{"method": "C1", "mean": "0.3"}])
    assert script["compare_tables"](first, second) == []
    write_csv(second, [{"method": "C1", "mean": "0.4"}])
    assert script["compare_tables"](first, second) == ["a.csv satır 2 mean: '0.30000000000000004', depoda '0.4'"]
    (tmp_path / "a.md").write_text("# Tablo\n| 1 |\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("# Tablo\n| 2 |\n", encoding="utf-8")
    assert script["compare_text"](tmp_path / "a.md", tmp_path / "a.md") == []
    assert script["compare_text"](tmp_path / "a.md", tmp_path / "b.md") != []


def test_splits_in_repo_are_reproduced(monkeypatch):
    # Veri kontrolünü burada atlıyoruz, bölmeyi depodaki data/splits.json ile karşılaştırıyoruz
    monkeypatch.setitem(script_globals, "run", lambda args: None)
    monkeypatch.chdir(SCRIPT.parent.parent)
    script["step_data"](None)
    assert script["checks"] == [("AYNI", "Bölme (data/splits.json)", 0)]


@pytest.mark.parametrize("side", [0, 1])
def test_compare_rows_detects_duplicate_keys(side):
    row = {"qid": "q1", "answer": "aynı"}
    tables = [[row], [row]]
    tables[side].insert(0, dict(row, answer="farklı"))
    differences = compare_rows(*tables, ("qid",), ["answer"])
    assert any("yinelenen anahtar" in d for d in differences)


@pytest.mark.parametrize("row", [{"qid": "q1"}, {"answer": "a"}, {"qid": "q1", "answer": None}])
def test_compare_rows_detects_missing_fields_on_both_sides(row):
    assert compare_rows([row], [row], ("qid",), ["answer"])


def test_compare_rows_accepts_blank_score():
    rows = [{"qid": "q1", "score": ""}]
    assert not compare_rows(rows, rows, ("qid",), ["score"])
