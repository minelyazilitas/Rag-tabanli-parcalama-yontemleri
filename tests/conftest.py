"""Koşucu ve tarama testlerinin ortak küçük veri seti ve sahte modelleri."""

import csv
import json
import re

import numpy as np
import pytest

from trchunk import run as runner
from trchunk.config import load_config
from trchunk.retrieval import Embedder
from trchunk.text import tokens

VOCAB = ["kayıt", "staj", "mezuniyet", "ücret", "sınav", "yurt", "burs", "ders"]

DOCS = {
    "V1": "Kayıt işlemleri eylülde yapılır. Kayıt için kimlik gerekir.\n\nStaj yirmi iş günüdür. Staj defteri teslim edilir.",
    "V2": "Mezuniyet için 240 AKTS gerekir. Mezuniyet ortalaması 2.00 olmalıdır.\n\nÜcret iadesi yapılmaz.",
    "T1": "Sınav itirazı beş gün içinde yapılır. Sınav sonuçları ilan edilir.",
    "R1": "Yurt başvurusu haziranda yapılır. Burs başvurusu ekimde yapılır. Ders kaydı danışman onayı ister.",
}
SPLITS = {"seed": 0, "train": ["R1"], "validation": ["V1", "V2"], "test": ["T1"]}


def evidence(doc_id, phrase):
    start = DOCS[doc_id].index(phrase)
    return [{"start": start, "end": start + len(phrase)}]


QUESTIONS = [
    {"qid": "v1", "doc_id": "V1", "question": "Kayıt ne zaman?", "question_type": "tek_parca",
     "evidence": evidence("V1", "Kayıt işlemleri eylülde yapılır.")},
    {"qid": "v2", "doc_id": "V1", "question": "Staj kaç gün?", "question_type": "tek_parca",
     "evidence": evidence("V1", "Staj yirmi iş günüdür.")},
    {"qid": "v3", "doc_id": "V2", "question": "Mezuniyet şartı?", "question_type": "cok_cumle",
     "evidence": evidence("V2", "Mezuniyet için 240 AKTS gerekir.") + evidence("V2", "Mezuniyet ortalaması 2.00 olmalıdır.")},
    {"qid": "v4", "doc_id": "V2", "question": "Yurt var mı?", "question_type": "cevapsiz", "evidence": []},
    {"qid": "t1", "doc_id": "T1", "question": "Sınav itirazı?", "question_type": "tek_parca",
     "evidence": evidence("T1", "Sınav itirazı beş gün içinde yapılır.")},
    {"qid": "r1", "doc_id": "R1", "question": "Burs ne zaman?", "question_type": "tek_parca",
     "evidence": evidence("R1", "Burs başvurusu ekimde yapılır.")},
]


class WordTokenizer:
    is_fast = True

    def __call__(self, text, **kwargs):
        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}


class KeywordModel:
    def encode(self, texts, **kwargs):
        out = [np.array([t.lower().count(w) for w in VOCAB], dtype=np.float64) + 0.01 for t in texts]
        return np.array([v / np.linalg.norm(v) for v in out], dtype=np.float32)


@pytest.fixture
def data_dir(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    rows = []
    for doc_id, text in DOCS.items():
        (root / f"{doc_id}.txt").write_text(text, encoding="utf-8")
        rows.append({"doc_id": doc_id, "category": "duz", "source": "fixture", "text_path": f"{doc_id}.txt"})
    (root / "documents.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (root / "questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in QUESTIONS),
                                          encoding="utf-8")
    (root / "splits.json").write_text(json.dumps(SPLITS), encoding="utf-8")
    return root


@pytest.fixture
def fakes(monkeypatch):
    """Model yükleme yok: kelime tokenizer'ı ve anahtar kelime embedding'i. Yüklenen modeli kaydeder."""
    loaded = {"tokenizer": [], "embedder": []}
    monkeypatch.setattr(tokens, "_tokenizer", None)
    monkeypatch.setattr(runner, "load_tokenizer", lambda model, rev: loaded["tokenizer"].append((model, rev)) or WordTokenizer())

    def from_config(cfg, **kw):
        emb = cfg["embedding"]
        loaded["embedder"].append((emb["model"], emb.get("revision")))
        return Embedder(emb["model"], emb.get("revision"), device="cpu", model=KeywordModel())

    monkeypatch.setattr(runner.Embedder, "from_config", from_config)
    # C4/C6'nın kendi varsayılan embedder'ı da model yüklemesin
    import trchunk.chunking.features as features
    monkeypatch.setattr(features, "_default_embedder", lambda: Embedder("fake", None, device="cpu", model=KeywordModel()))
    return loaded


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cfg_for(method="C1", **overrides):
    items = [f"method.name={method}", "chunking.chunk_size=8", "chunking.overlap=0.0"]
    items += [f"{k}={v}" for k, v in overrides.items()]
    return load_config(overrides=items)
