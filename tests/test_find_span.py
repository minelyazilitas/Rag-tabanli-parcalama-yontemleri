import json
import subprocess
import sys
from pathlib import Path

import pytest

from trchunk.data.dataset import load_documents
from trchunk.data.spans import find_spans

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("text", "evidence", "expected"),
    [
        ("Ön bilgi. Kanıt burada. Son.", "Kanıt burada.", [(10, 23)]),
        ("A! A? A", "A", [(0, 1), (3, 4), (6, 7)]),
        ("aaaa", "aa", [(0, 2), (1, 3), (2, 4)]),
        ("A\n\nB\t C", "A B C", [(0, 7)]),
        ("!A\r\n\t B?", "  A\nB\t ", [(1, 7)]),
        ("🙂 İğışöü!", "İğışöü", [(2, 8)]),
        ("X" + " " * 100 + "son", "son", [(101, 104)]),
        ("Kanıt.", "kanıt.", []),
        ("Kanıt.", "Kanıt!", []),
        ("", "Kanıt", []),
    ],
)
def test_find_spans(text, evidence, expected):
    spans = [{"start": start, "end": end} for start, end in expected]
    original = text
    assert find_spans(text, evidence) == spans
    assert find_spans(text, evidence) == spans
    assert text == original
    for start, end in expected:
        assert text[start:end].split() == evidence.split()


@pytest.mark.parametrize("evidence", ["", " \t\r\n"])
def test_blank_evidence(evidence):
    with pytest.raises(ValueError, match="boş"):
        find_spans("Kanıt", evidence)


@pytest.fixture
def manifest(tmp_path):
    (tmp_path / "belge.txt").write_bytes("🙂 Kanıt\r\n  burada. Kanıt burada.".encode())
    path = tmp_path / "documents.jsonl"
    path.write_text(
        json.dumps({"doc_id": "belge_01", "category": "duz", "source": "sentetik", "text_path": "belge.txt"}) + "\n",
        encoding="utf-8",
    )
    return path


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "find_span.py"), *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.parametrize(
    ("evidence", "expected", "slices"),
    [
        ("🙂 Kanıt burada.", {"start": 0, "end": 17}, ["🙂 Kanıt\n  burada."]),
        ("Kanıt burada.", [{"start": 2, "end": 17}, {"start": 18, "end": 31}], ["Kanıt\n  burada.", "Kanıt burada."]),
    ],
)
def test_cli_matches(manifest, evidence, expected, slices):
    result = run_cli("belge_01", evidence, "--documents", str(manifest))
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert json.loads(result.stdout) == expected
    document, = load_documents(manifest)
    spans = expected if isinstance(expected, list) else [expected]
    assert [document.text[span["start"]:span["end"]] for span in spans] == slices


@pytest.mark.parametrize(
    ("doc_id", "evidence", "stdout", "message"),
    [
        ("belge_01", "yok", "[]", "bulunamadı"),
        ("bilinmeyen", "Kanıt", "", "Belge kimliği bulunamadı"),
        ("belge_01", " ", "", "boş olamaz"),
    ],
)
def test_cli_search_errors(manifest, doc_id, evidence, stdout, message):
    result = run_cli(doc_id, evidence, "--documents", str(manifest))
    assert result.returncode != 0
    assert result.stdout.strip() == stdout
    assert message in result.stderr


@pytest.mark.parametrize("problem", ["duplicate", "invalid_json", "missing_file"])
def test_cli_manifest_errors(manifest, problem):
    if problem == "duplicate":
        line = manifest.read_text(encoding="utf-8")
        manifest.write_text(line * 2, encoding="utf-8")
    elif problem == "invalid_json":
        manifest.write_text("{", encoding="utf-8")
    else:
        manifest.unlink()
    result = run_cli("belge_01", "Kanıt", "--documents", str(manifest))
    assert result.returncode != 0
    assert result.stdout == ""
    assert ("Yinelenen belge kimliği" if problem == "duplicate" else "Belge manifesti okunamadı") in result.stderr


def test_cli_help():
    result = run_cli("--help")
    assert result.returncode == 0
    assert "--documents" in result.stdout
    assert "data/documents.jsonl" in result.stdout.replace("\\", "/")
