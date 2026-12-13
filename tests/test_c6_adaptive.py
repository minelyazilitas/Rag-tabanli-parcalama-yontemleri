import csv
import json
import logging
import re
import sys
from dataclasses import asdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

from trchunk.chunking import adaptive as adaptive_module
from trchunk.chunking import available_chunkers, check_chunks, get_chunker
from trchunk.chunking import features as feature_module
from trchunk.chunking.adaptive import DEFAULT_POLICY, AdaptiveChunker
from trchunk.config import load_config
from trchunk.core import Document
from trchunk.text import tokens


class TopicEmbedder:
    def __init__(self):
        self.calls = []

    def embed_passages(self, texts):
        self.calls.append(list(texts))
        return np.array([[0.0, 1.0] if "ekmek" in text.lower() else [1.0, 0.0] for text in texts])


def words(text):
    return len(text.split())


def policy():
    # Mekanizma örnekleri 29/30'un sabit başlangıç politikasını kullanır.
    # Kalibre edilmiş varsayılanın sözleşmesi ayrıca test edilir.
    return load_config(DEFAULT_POLICY.with_name("c6_initial.yaml"))["c6"]


def c6(**kwargs):
    kwargs.setdefault("policy", policy())
    return get_chunker("C6", embedder=TopicEmbedder(), count_tokens=words, **kwargs)


def topic_doc():
    return Document("topics", " ".join([
        "Veritabanı kayıtları tutar.", "Veritabanı sorguları çalışır.", "Veritabanı bilgileri saklar.",
        "Ekmek hamuru hazırlanır.", "Ekmek fırında pişer.", "Ekmek sonra soğutulur.",
    ]))


def law_doc():
    return Document("law", "BİRİNCİ BÖLÜM\nMADDE 1- Amaç\n(1) İlk kural.\n(2) İkinci kural.\n")


@pytest.mark.parametrize("doc,expected,rule", [
    (law_doc(), "C5", "structural_document"),
    (Document("table", "Açıklama burada.\n\nAd\tDeğer\nBir\t10\nİki\t20\n"), "C5", "table_document"),
    (topic_doc(), "C4", "topic_transitions"),
    (Document("plain", "Ali bugün geldi. Can yarın gelir. Deniz sonra döner."), "C2", "fallback"),
])
def test_registry_and_real_feature_routing(doc, expected, rule):
    chunker = c6()
    assert isinstance(chunker, AdaptiveChunker)
    assert "C6" in available_chunkers()
    decision = chunker.select(doc)
    assert decision.method == expected
    assert decision.strategy_rule == rule
    assert decision.source_sha256
    assert len(decision.policy_sha256) == 64


def test_size_rule_uses_transition_density_and_all_conditions():
    doc = Document("alternating", "Veritabanı kayıt tutar. Ekmek fırında pişer. " * 4)
    d = c6().select(doc)
    assert d.features["topic_transition_density"] == 1
    assert d.chunk_size == d.requested_chunk_size == 256
    assert d.size_rule == "frequent_transitions"
    assert not d.size_capped
    # Yalnız bir sınır var: yoğunluk 1 olsa da kuralın ikinci koşulu sağlanmaz.
    short = c6().select(Document("short", "Veritabanı kayıt tutar. Ekmek fırında pişer."))
    assert short.method == "C2"
    assert short.chunk_size == 512


def test_long_stable_document_size_and_explicit_cap():
    doc = Document("long", "Ali bugün geldi. " * 2800)
    decision = c6().select(doc)
    assert decision.method == "C2"
    assert decision.features["token_count"] == 8400
    assert decision.size_rule == "long_stable_document"
    assert decision.chunk_size == decision.requested_chunk_size == 1024
    capped = c6(chunk_size=400).select(doc)
    assert capped.requested_chunk_size == 1024
    assert capped.chunk_size == 400
    assert capped.size_capped


def test_first_matching_rule_wins_and_config_is_effective():
    cfg = policy()
    cfg["strategy_rules"].insert(0, {"name": "first", "when": {"structural_density": {"gte": 1}}, "method": "C2"})
    decision = c6(policy=cfg).select(law_doc())
    assert decision.features["structural_density"] == 1
    assert decision.method == "C2"
    assert decision.strategy_rule == "first"
    cfg["strategy_rules"][0]["when"] = {"structural_density": {"gt": 1}}
    assert c6(policy=cfg).select(law_doc()).method == "C5"


def test_policy_copy_and_hash_are_stable_and_input_category_is_not_a_rule():
    cfg = policy()
    chunker = c6(policy=cfg)
    doc = topic_doc()
    before = chunker.select(doc)
    cfg["default_chunk_size"] = 7
    exported = chunker.policy
    exported["strategy_rules"].clear()
    doc.doc_id, doc.category = "renamed", "yapisal"
    after = chunker.select(doc)
    assert (before.method, before.chunk_size, before.policy_sha256) == (after.method, after.chunk_size, after.policy_sha256)
    assert before.source_sha256 == after.source_sha256
    assert chunker.policy["strategy_rules"]


@pytest.mark.parametrize("doc", [law_doc(), topic_doc(), Document("plain", "Ali geldi. " * 20)])
@pytest.mark.parametrize("overlap", [0, 0.2])
def test_chunks_preserve_delegate_semantics_source_budget_and_identity(doc, overlap):
    emb = TopicEmbedder()
    chunker = AdaptiveChunker(chunk_size=10, overlap=overlap, embedder=emb, count_tokens=words)
    chunks, decision = chunker.chunk_with_decision(doc)
    check_chunks(doc, chunks)
    assert chunks
    assert chunks[0].start_char == 0 and chunks[-1].end_char == len(doc.text)
    assert all(c.metadata["method"] == "C6" and c.chunk_id == f"{doc.doc_id}_C6_{i:04d}" for i, c in enumerate(chunks))
    assert all(c.metadata["selected_method"] == decision.method for c in chunks)
    assert all(c.metadata["selected_chunk_size"] == c.metadata["chunk_size"] == 10 for c in chunks)
    assert all(words(c.text) <= 10 and c.text.strip() for c in chunks)
    assert all(words(c.metadata.get("embedding_text", c.text)) <= 10 for c in chunks)
    assert all(c.metadata["policy_sha256"] == decision.policy_sha256 for c in chunks)
    if not overlap:
        assert "".join(c.text for c in chunks) == doc.text
    options = {"count_tokens": words, "chunk_size": 10, "overlap": overlap}
    if decision.method == "C4":
        semantic = chunker.policy["semantic"]
        options.update(embedder=emb, threshold_mode=semantic["threshold_mode"], threshold=semantic["threshold"],
                       min_chunk_size=max(1, int(decision.chunk_size * semantic["min_chunk_ratio"])),
                       window_size=decision.features["similarity_window_size"])
    elif decision.method == "C5":
        from trchunk.text.sentences import split_sentences

        options.update(chunker.policy["structure"], sentence_splitter=split_sentences)
    reference = get_chunker(decision.method, **options).chunk(doc)
    assert [(c.start_char, c.end_char, c.text) for c in chunks] == [(c.start_char, c.end_char, c.text) for c in reference]
    for c, original in zip(chunks, reference):
        for key, value in original.metadata.items():
            if key != "method":
                assert c.metadata[key] == value


def test_heading_embedding_text_survives_c6_wrapper():
    cfg = policy()
    cfg["structure"]["include_heading_in_embedding"] = True
    doc = Document("heads", "# Üst Başlık\nMADDE 1- İlk hüküm.\nMADDE 2- İkinci hüküm.\nMADDE 3- Üçüncü hüküm.\n")
    chunks, d = c6(policy=cfg, chunk_size=10, overlap=0).chunk_with_decision(doc)
    assert d.method == "C5"
    assert any(c.metadata["embedding_text"] != c.text for c in chunks)
    assert all(words(c.metadata["embedding_text"]) <= 10 for c in chunks)
    assert "".join(c.text for c in chunks) == doc.text


@pytest.mark.parametrize("method", ["C2", "C4", "C5"])
@pytest.mark.parametrize("text", ["", " \r\n\t "])
def test_empty_doc_never_initializes_embedder_or_produces_chunks(method, text, monkeypatch):
    def forbidden():
        pytest.fail("Boş belgede varsayılan embedding yüklenmemeli")

    monkeypatch.setattr(adaptive_module, "_default_embedder", forbidden)
    monkeypatch.setattr(feature_module, "_default_embedder", forbidden)
    cfg = policy()
    cfg["fallback_method"] = method
    chunks, decision = AdaptiveChunker(policy=cfg, count_tokens=words).chunk_with_decision(Document("empty", text))
    assert chunks == []
    assert decision.features["sentence_boundary_count"] == 0


def test_log_has_actual_rule_size_and_source_hash(caplog):
    with caplog.at_level(logging.INFO, logger="trchunk.chunking.adaptive"):
        decision = c6(chunk_size=100).select(topic_doc())
    record = json.loads(caplog.records[-1].message.removeprefix("C6 "))
    assert record == asdict(decision)
    assert record["chunk_size"] == 100
    assert record["strategy_rule"] == "topic_transitions"


@pytest.mark.parametrize("edit", [
    lambda p: p.update(fallback_method="C6"),
    lambda p: p.update(default_chunk_size=0),
    lambda p: p.update(unknown=1),
    lambda p: p.update(overlap=True),
    lambda p: p["strategy_rules"][0].update(method="C1"),
    lambda p: p["strategy_rules"][0].update(when={}),
    lambda p: p["strategy_rules"][0].update(when={"category": {"gte": 0}}),
    lambda p: p["strategy_rules"][0].update(when={"token_count": {">=": 0}}),
    lambda p: p["strategy_rules"][0].update(when={"token_count": {"gte": float("nan")}}),
    lambda p: p["strategy_rules"].append(p["strategy_rules"][0].copy()),
    lambda p: p["size_rules"][0].update(chunk_size=True),
    lambda p: p["semantic"].update(min_chunk_ratio=0),
    lambda p: p["semantic"].update(threshold=2),
    lambda p: p["structure"].update(include_heading_in_embedding="false"),
])
def test_invalid_policy_rejected_before_inference(edit):
    cfg = policy()
    edit(cfg)
    with pytest.raises(ValueError):
        c6(policy=cfg)


@pytest.mark.parametrize("cap", [0, -1, True, 1.5])
def test_invalid_cap(cap):
    with pytest.raises(ValueError, match="chunk_size"):
        c6(chunk_size=cap)


def cli_module():
    spec = spec_from_file_location("c6_cli", Path(__file__).parents[1] / "scripts" / "inspect_adaptive_chunks.py")
    script = module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


@pytest.mark.parametrize("only_decisions", [False, True])
@pytest.mark.parametrize("disable", [None, "semantic_transitions"])
def test_cli_exports_table_logs_model_binding_and_closes_cache(tmp_path, monkeypatch, only_decisions, disable):
    script = cli_module()
    doc = topic_doc()
    (tmp_path / "doc.txt").write_text(doc.text, encoding="utf-8")
    manifest = tmp_path / "documents.jsonl"
    manifest.write_text(json.dumps({
        "doc_id": doc.doc_id, "category": "duz", "source": "fixture", "text_path": "doc.txt",
    }) + "\n", encoding="utf-8")
    out = tmp_path / "output"
    emb = TopicEmbedder()
    closed, loaded, model_configs = [], [], []

    class Cache:
        def close(self):
            closed.append(True)

    class Tokenizer:
        def __call__(self, text, **kwargs):
            return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}

    emb.cache = Cache()
    monkeypatch.setattr(tokens, "_tokenizer", None)
    monkeypatch.setattr(script, "load_tokenizer", lambda model, rev: loaded.append((model, rev)) or Tokenizer())
    monkeypatch.setattr(script.Embedder, "from_config", lambda cfg: model_configs.append(cfg) or emb)
    args = ["inspect_adaptive_chunks.py", "--input", str(manifest), "--output-dir", str(out), "--chunk-size-cap", "10",
            "--policy-config", str(DEFAULT_POLICY.with_name("c6_initial.yaml")),
            "--set", "embedding.model=other-model", "--set", "embedding.revision=other-revision"]
    if disable:
        args += ["--disable-component", disable]
    monkeypatch.setattr(sys, "argv", args + (["--selections-only"] if only_decisions else []))
    script.main()
    with (out / "selections.csv").open(encoding="utf-8-sig") as handle:
        row = next(csv.DictReader(handle))
    assert row["method"] == ("C2" if disable else "C4") and row["chunk_size"] == "10"
    decision = json.loads((out / "decisions.jsonl").read_text(encoding="utf-8"))
    assert decision["features"]["token_count"] == 18
    assert decision["strategy_rule"] == ("fallback" if disable else "topic_transitions")
    assert decision["components"]["semantic_transitions"] is (disable is None)
    if disable:
        assert emb.calls == []
        assert decision["features"]["topic_transition_density"] is None
        assert row["component_semantic_transitions"] == "False"
    assert loaded == [("other-model", "other-revision")]
    assert model_configs[0]["embedding"]["model"] == "other-model"
    assert closed == [True]
    if only_decisions:
        assert not (out / "chunks.jsonl").exists()
    else:
        chunks = [json.loads(line) for line in (out / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
        assert "".join(c["text"] for c in chunks) == doc.text
        assert all(c["metadata"]["method"] == "C6" for c in chunks)
    run = json.loads((out / "run.json").read_text(encoding="utf-8"))
    assert run["policy_sha256"] == decision["policy_sha256"]


def test_cli_preserves_existing_output_before_loading_model(tmp_path, monkeypatch):
    script = cli_module()
    marker = tmp_path / "previous.jsonl"
    marker.write_text("keep", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["inspect_adaptive_chunks.py", "--output-dir", str(tmp_path)])
    monkeypatch.setattr(script, "load_tokenizer", lambda *args: pytest.fail("Çıktı çakışması önce yakalanmalı"))
    with pytest.raises(ValueError, match="zaten var"):
        script.main()
    assert marker.read_text(encoding="utf-8") == "keep"
