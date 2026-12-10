"""Deney koşucusu (#70): sahte tokenizer ve embedding modeliyle uçtan uca."""

import csv
import json
import re

import numpy as np
import pytest
import yaml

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


def test_c1_dogrulamada_bastan_sona_sonuc_klasoru(data_dir, tmp_path, fakes, capsys):
    out = runner.main(["--config", str(runner.PROJECT_ROOT / "configs" / "c1.yaml"), "--split", "val",
                       "--data-dir", str(data_dir), "--output-dir", str(tmp_path / "results"),
                       "--set", "chunking.chunk_size=8", "--set", "chunking.overlap=0.0"])
    assert out.parent == tmp_path / "results"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{6}_C1_8-ov0.0_k5_corpus_validation", out.name)
    assert {p.name for p in out.iterdir()} == {"config.yaml", "per_question.csv", "summary.csv", "summary.json"}

    cfg = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["method"]["name"] == "C1" and cfg["chunking"]["chunk_size"] == 8
    assert cfg["run_info"]["split"] == "validation" and cfg["run_info"]["final"] is False
    assert "commit" in cfg["run_info"] and cfg["run_info"]["argv"][:2] == ["--config", cfg["run_info"]["argv"][1]]

    rows = read_csv(out / "per_question.csv")
    assert [r["qid"] for r in rows] == ["v1", "v2", "v3", "v4"]  # yalnız doğrulama soruları
    retrieved = {cid for r in rows for cid in r["retrieved_chunk_ids"].split("|")}
    assert {cid.split("_")[0] for cid in retrieved} <= {"V1", "V2"}  # korpusta test/train belgesi yok
    assert rows[3]["excluded"] == "True" and rows[3]["evidence_recall_at_5"] == ""
    assert float(rows[0]["evidence_recall_at_5"]) == 1.0

    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert (summary["documents"], summary["questions"], summary["evaluated_questions"]) == (2, 4, 3)
    assert summary["exclusions"] == {"cevapsiz": 1}
    assert summary["n_chunks"] > 2 and summary["index_bytes"] > 0
    assert 0 <= summary["evidence_recall_at_5"] <= 1
    assert summary["budget_cut_rate"] == 0.0 and summary["mean_context_tokens"] <= 2048  # küçük parçalar sığar
    assert read_csv(out / "summary.csv")[0]["run"] == summary["run"]
    # Tokenizer ve embedder aynı modelden (#136)
    assert fakes["tokenizer"] == fakes["embedder"] == [("BAAI/bge-m3", cfg["embedding"]["revision"])]
    assert "evidence_recall_at_5" in capsys.readouterr().out


def test_test_bolumu_yalniz_final_ile(data_dir, tmp_path, fakes):
    base = ["--data-dir", str(data_dir), "--output-dir", str(tmp_path / "r")]
    with pytest.raises(SystemExit):
        runner.main(["--split", "test", *base])
    with pytest.raises(SystemExit):
        runner.main(["--split", "val", "--final", *base])
    assert not (tmp_path / "r").exists() and fakes["tokenizer"] == []
    with pytest.raises(ValueError, match="final"):
        runner.run(cfg_for(), "test", data_dir=data_dir, output_root=tmp_path / "r")
    out = runner.run(cfg_for(), "test", data_dir=data_dir, output_root=tmp_path / "r", final=True)
    assert [r["qid"] for r in read_csv(out / "per_question.csv")] == ["t1"]


def test_belge_kapsami_yalniz_sorunun_belgesinden_getirir(data_dir, tmp_path, fakes):
    out = runner.run(cfg_for(**{"retrieval.scope": "document"}), "val", data_dir=data_dir, output_root=tmp_path)
    for r in read_csv(out / "per_question.csv"):
        assert {cid.split("_")[0] for cid in r["retrieved_chunk_ids"].split("|")} == {r["doc_id"]}
        assert r["top_hit_same_doc"] == "True"


class Hit:
    def __init__(self, chunk_id):
        self.chunk = type("C", (), {"chunk_id": chunk_id})()


def test_baglam_secimi_sirali_onek_sigmayan_ilkte_durur():
    hits = [Hit(c) for c in "abcde"]
    sizes = {"a": 300, "b": 500, "c": 900, "d": 100, "e": 100}
    pick = lambda k, budget: [h.chunk.chunk_id for h in runner.select_context(hits, k, budget, sizes)]  # noqa: E731
    assert pick(5, 1000) == ["a", "b"]  # c sığmıyor; d ve e küçük olsa da atlanıp eklenmez
    assert pick(5, 1700) == ["a", "b", "c"]
    assert pick(2, 10_000) == ["a", "b"]  # top_k üst sınır
    assert pick(5, None) == list("abcde")  # bütçe kapalı
    assert pick(5, 200) == []  # ilk parça bile sığmıyor


def test_butce_kesilirse_at_k_dusebilir_mrr_degismez(data_dir, tmp_path, fakes):
    common = {"retrieval.top_k": 3, "chunking.chunk_size": 4}
    tight = runner.run(cfg_for(**common, **{"retrieval.context_budget": 4}), "val", data_dir=data_dir, output_root=tmp_path)
    loose = runner.run(cfg_for(**common, **{"retrieval.context_budget": "null"}), "val", data_dir=data_dir,
                       output_root=tmp_path / "b")
    t = {r["qid"]: r for r in read_csv(tight / "per_question.csv")}
    lo = {r["qid"]: r for r in read_csv(loose / "per_question.csv")}
    for qid, r in t.items():
        assert int(r["context_tokens"]) <= 4 and int(r["context_chunks"]) <= 1
        assert r["mrr_at_10"] == lo[qid]["mrr_at_10"] and r["ndcg_at_10"] == lo[qid]["ndcg_at_10"]
        # Bütçesiz @k sütunu bütçeli koşuda da bütçesiz koşunun @k'sına eşit
        assert r["unbudgeted_evidence_recall_at_3"] == lo[qid]["evidence_recall_at_3"]
        assert lo[qid]["budget_cut"] == "False" and int(lo[qid]["context_chunks"]) == 3
    # v3'ün iki kanıtı ayrı parçalarda: tek parçalık bağlamda Recall düşer, bütçesizde düşmez
    assert float(t["v3"]["evidence_recall_at_3"]) < float(t["v3"]["unbudgeted_evidence_recall_at_3"])
    assert t["v3"]["budget_cut"] == "True"
    ts, ls = (json.loads((d / "summary.json").read_text(encoding="utf-8")) for d in (tight, loose))
    assert ts["budget_cut_rate"] > 0 and ls["budget_cut_rate"] == 0 and ls["context_budget"] is None
    assert ts["unbudgeted_evidence_recall_at_3"] == ls["evidence_recall_at_3"]
    assert ts["evidence_recall_at_3"] < ls["evidence_recall_at_3"]


@pytest.mark.parametrize("method", ["C1", "C2", "C3", "C4", "C5", "C6"])
def test_butun_yontemler_ayni_yoldan_kosar(method, data_dir, tmp_path, fakes):
    out = runner.run(cfg_for(method), "val", data_dir=data_dir, output_root=tmp_path)
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["method"] == method and summary["evaluated_questions"] == 3
    assert isinstance(summary["chunk_size"], int) and summary["run"].startswith(method + "_")
    assert ("policy-cap" in summary["run"]) == (method == "C6")


def test_method_params_kurucuya_gecer(fakes):
    cfg = cfg_for("C5")
    cfg["method"]["params"] = {"include_heading_in_embedding": True}
    chunker = runner.build_chunker(cfg, Embedder("fake", None, device="cpu", model=KeywordModel()))
    assert chunker.include_heading_in_embedding is True and chunker.chunk_size == 8
    with pytest.raises(TypeError):
        cfg["method"]["params"] = {"olmayan_ayar": 1}
        runner.build_chunker(cfg, None)


def test_gecersiz_ayarlar(data_dir, tmp_path, fakes):
    with pytest.raises(ValueError, match="scope"):
        runner.run(cfg_for(**{"retrieval.scope": "web"}), "val", data_dir=data_dir, output_root=tmp_path)
    with pytest.raises(ValueError, match="context_budget"):
        runner.run(cfg_for(**{"retrieval.context_budget": 0}), "val", data_dir=data_dir, output_root=tmp_path)
    with pytest.raises(ValueError, match="top_k"):
        runner.run(cfg_for(**{"retrieval.top_k": 0}), "val", data_dir=data_dir, output_root=tmp_path)
    with pytest.raises(ValueError, match="Bilinmeyen yöntem"):
        runner.run(cfg_for("C9"), "val", data_dir=data_dir, output_root=tmp_path)


def test_ayni_saniyede_iki_kosu_ayri_klasor(data_dir, tmp_path, fakes, monkeypatch):
    class Frozen(runner.datetime):
        @classmethod
        def now(cls, tz=None):
            return runner.datetime(2026, 12, 10, 12, 0, 0)

    monkeypatch.setattr(runner, "datetime", Frozen)
    a = runner.run(cfg_for(), "val", data_dir=data_dir, output_root=tmp_path)
    b = runner.run(cfg_for(), "val", data_dir=data_dir, output_root=tmp_path)
    assert a != b and b.name == a.name + "_2"


# --- #138: kaydedilen ayar = uygulanan ayar ---------------------------------------------

def test_c1_c5_params_ta_boyut_overlap_reddedilir(fakes):
    for key, value in (("chunk_size", 2), ("overlap", 0.2)):
        cfg = cfg_for("C1")
        cfg["method"]["params"] = {key: value}
        with pytest.raises(ValueError, match="chunking"):
            runner.build_chunker(cfg, None)


def test_ozet_ad_ve_config_etkin_ayarla_tutarli(data_dir, tmp_path, fakes):
    cfg = cfg_for("C6")
    cfg["method"]["params"] = {"chunk_size": 6, "overlap": 0.2}  # C6'da üst sınır/overlap params'tan
    out = runner.run(cfg, "val", data_dir=data_dir, output_root=tmp_path)
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    effective = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))["run_info"]["effective"]
    assert (summary["chunk_size"], summary["overlap"]) == (effective["chunk_size"], effective["overlap"]) == (6, 0.2)
    assert "_policy-cap6-ov0.2_" in out.name and summary["run"] in out.name
    c1 = runner.run(cfg_for("C1", **{"chunking.chunk_size": 7}), "val", data_dir=data_dir, output_root=tmp_path)
    s1 = json.loads((c1 / "summary.json").read_text(encoding="utf-8"))
    assert s1["chunk_size"] == 7 and "_7-ov0.0_" in c1.name


def test_c6_ortak_features_ayarlarini_gercekten_kullanir(data_dir, tmp_path, fakes):
    cfg = cfg_for("C6", **{"features.similarity_threshold": -1.0, "features.window_size": 3})
    chunker = runner.build_chunker(cfg, Embedder("fake", None, device="cpu", model=KeywordModel()))
    from trchunk.core import Document

    decision = chunker.select(Document("V1", DOCS["V1"], category="duz"))
    # Varsayılan 0.5 / 1 değil, ayardaki değerlerle hesaplandı
    assert decision.features["similarity_threshold"] == -1.0
    assert decision.features["similarity_window_size"] == 3
    # method.params yönteme özel olarak ortak değeri ezer
    cfg["method"]["params"] = {"window_size": 2}
    assert runner.build_chunker(cfg, None).window_size == 2
    out = runner.run(cfg_for("C6", **{"features.similarity_threshold": -1.0, "features.window_size": 3}), "val",
                     data_dir=data_dir, output_root=tmp_path)
    effective = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))["run_info"]["effective"]
    assert (effective["similarity_threshold"], effective["window_size"]) == (-1.0, 3)
    assert effective["policy_sha256"]


def test_c4_window_size_features_tan_etkilenmez(fakes):
    cfg = cfg_for("C4", **{"features.window_size": 3})
    chunker = runner.build_chunker(cfg, Embedder("fake", None, device="cpu", model=KeywordModel()))
    assert chunker.window_size == 1  # C4'ün kendi varsayılanı; C6'nın özellik penceresi sızmadı
