"""Gerçek kaynakları gerektirmeden inceleme komutunun hata kontrolleri."""

import hashlib
import json
import runpy
from pathlib import Path

import pytest

CHECK_REVIEW = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "check_structure_review.py"))["check_review"]


@pytest.mark.parametrize("problem", [None, "hash", "path"])
def test_inceleme_hash_ve_yol_kontrolleri(tmp_path, problem):
    text = "BİRİNCİ BÖLÜM\r\nMADDE 1- (1) Hüküm.\r\na) Bent.\r\n"
    (tmp_path / "ornek.txt").write_bytes(text.encode("utf-8"))
    entry = {
        "doc_id": "ornek",
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "expected_paths": [["BİRİNCİ BÖLÜM", "MADDE 1", "(1)", "a)"]],
    }
    if problem == "hash":
        entry["sha256"] = "yanlış"
    if problem == "path":
        entry["expected_paths"] = [["MADDE 9"]]
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"documents": [entry]}), encoding="utf-8")
    if problem:
        with pytest.raises(ValueError):
            CHECK_REVIEW(manifest, tmp_path)
    else:
        result = CHECK_REVIEW(manifest, tmp_path)
        assert result[0]["status"] == "passed"
        assert result[0]["counts"]["clause"] == 1
