"""scripts/retrieval_check.py CLI testi: model/revizyon override'ı tokenizer'a ve embedder'a birlikte gitmeli (#136)."""

import json
import re
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

from trchunk.retrieval import Embedder
from trchunk.text import tokens

TEXT = (
    "Kayıt işlemleri eylülde yapılır. Staj yirmi iş günüdür. "
    "Mezuniyet için 240 AKTS gerekir. Ücret iadesi yapılmaz."
)


def cli_module():
    spec = spec_from_file_location("retrieval_check_cli", Path(__file__).parents[1] / "scripts" / "retrieval_check.py")
    script = module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


class WordTokenizer:
    """Sahte tokenizer: her boşluksuz kelime bir token; kaç kez çağrıldığını sayar."""

    is_fast = True

    def __init__(self):
        self.calls = 0

    def __call__(self, text, **kwargs):
        self.calls += 1
        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}


class KeywordModel:
    def encode(self, texts, **kwargs):
        vocab = ["kayıt", "staj", "mezuniyet", "ücret"]
        out = [np.array([t.lower().count(w) for w in vocab], dtype=np.float64) + 0.01 for t in texts]
        return np.array([v / np.linalg.norm(v) for v in out], dtype=np.float32)


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "doc.txt").write_text(TEXT, encoding="utf-8")
    (tmp_path / "documents.jsonl").write_text(json.dumps(
        {"doc_id": "D1", "category": "duz", "source": "fixture", "text_path": "doc.txt"}) + "\n", encoding="utf-8")
    start = TEXT.index("Mezuniyet")
    questions = [
        {"qid": "q1", "doc_id": "D1", "question": "Mezuniyet için kaç AKTS?", "question_type": "tek_parca",
         "evidence": [{"start": start, "end": start + len("Mezuniyet için 240 AKTS gerekir.")}]},
        {"qid": "q2", "doc_id": "D1", "question": "Yurt var mı?", "question_type": "cevapsiz", "evidence": []},
    ]
    (tmp_path / "questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions),
                                              encoding="utf-8")
    (tmp_path / "splits.json").write_text(json.dumps({"seed": 0, "train": [], "validation": ["D1"], "test": []}),
                                          encoding="utf-8")
    return tmp_path


def run(script, monkeypatch, data_dir, *extra):
    monkeypatch.setattr(sys, "argv", ["retrieval_check.py", "--data-dir", str(data_dir), "--split", "validation", *extra])
    script.main()


def test_model_override_tokenizer_ve_embeddera_birlikte_gider(data_dir, monkeypatch, capsys):
    script = cli_module()
    tokenizer = WordTokenizer()
    loaded, embedder_models = [], []
    monkeypatch.setattr(tokens, "_tokenizer", None)  # test sonunda ortak tokenizer eski haline döner
    monkeypatch.setattr(script, "load_tokenizer", lambda model, rev: loaded.append((model, rev)) or tokenizer)

    def fake_from_config(cfg):
        emb = cfg["embedding"]
        embedder_models.append((emb["model"], emb.get("revision")))
        return Embedder(emb["model"], emb.get("revision"), device="cpu", model=KeywordModel())

    monkeypatch.setattr(script.Embedder, "from_config", fake_from_config)
    run(script, monkeypatch, data_dir, "--methods", "C1", "C3", "--chunk-size", "6", "--overlap", "0",
        "--set", "embedding.model=other/model", "--set", "embedding.revision=other-revision")

    # Aynı override iki bileşene de gitti
    assert loaded == [("other/model", "other-revision")]
    assert embedder_models == [("other/model", "other-revision")]
    # Parçalayıcıların ortak sayacı gerçekten bu tokenizer'ı kullandı (base.yaml'daki BGE-M3 yüklenmedi)
    assert tokens.get_tokenizer() is tokenizer
    assert tokenizer.calls > 0
    out = capsys.readouterr().out
    assert "model=other/model revizyon=other-revision" in out
    # 4 cümle, her biri 4-6 kelime: kelime sayacıyla 6 token sınırında C1 ve C3 parça sayıları
    words = len(TEXT.split())
    assert re.search(rf"C1: {-(-words // 6)} parça", out)
    assert re.search(r"C3: 4 parça", out)
    assert "ölçülen soru 1, dışlanan {'cevapsiz': 1}" in out


def test_test_bolumu_bayraksiz_reddedilir(data_dir, monkeypatch):
    script = cli_module()
    monkeypatch.setattr(script, "load_tokenizer", lambda *a: pytest.fail("test bölümünde hiçbir şey yüklenmemeli"))
    monkeypatch.setattr(sys, "argv", ["retrieval_check.py", "--data-dir", str(data_dir), "--split", "test"])
    with pytest.raises(SystemExit) as exc:
        script.main()
    assert exc.value.code == 2
