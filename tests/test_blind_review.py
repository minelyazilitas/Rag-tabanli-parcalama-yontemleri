import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "blind_review.py"


def test_blind_form_balances_strata_and_keeps_method_only_in_key(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    folders = []
    for method in ("C1", "C2"):
        folder = tmp_path / method
        folder.mkdir()
        folders.append(folder)
        (folder / "summary.json").write_text(json.dumps({"method": method}), encoding="utf-8")
        rows = [
            {"qid": f"{kind}-{index}", "doc_id": "d1", "question_type": kind, "question": "Soru?", "answer": "=1+1",
             "context": [{"chunk_id": f"{method}_private", "text": "Bağlam"}], "reference_answer": "Gizli cevap"}
            for kind in ("tek_parca", "cevapsiz") for index in range(4)
        ]
        (folder / "answers.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")

    first, second = tmp_path / "first", tmp_path / "second"
    for output, runs in ((first, folders), (second, folders[::-1])):
        result = subprocess.run([sys.executable, str(SCRIPT), *map(str, runs), "--size", "8", "--output-dir", str(output)],
                                cwd=ROOT, capture_output=True, encoding="utf-8")
        assert result.returncode == 0, result.stderr
        assert "Eşleştirme anahtarı" in result.stdout

    for name in ("form.csv", "key.csv"):
        assert (first / name).read_bytes() == (second / name).read_bytes()
    with (first / "form.csv").open(encoding="utf-8-sig", newline="") as stream:
        form = list(csv.DictReader(stream))
    with (first / "key.csv").open(encoding="utf-8-sig", newline="") as stream:
        key = list(csv.DictReader(stream))
    assert len(form) == len(key) == 8
    assert [row["review_id"] for row in form] == [row["review_id"] for row in key]
    assert set(Counter((row["method"], row["question_type"]) for row in key).values()) == {2}
    for row in form:
        assert set(row) == {"review_id", "question", "context", "answer", "insan_correctness", "insan_completeness", "insan_faithfulness"}
        assert row["context"] == "[1]\nBağlam"
        assert row["answer"] == "'=1+1"
        assert all(row[field] == "" for field in row if field.startswith("insan_"))
