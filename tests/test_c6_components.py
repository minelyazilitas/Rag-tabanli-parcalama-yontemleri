import itertools

import pytest
from test_c6_adaptive import TopicEmbedder, c6, law_doc, policy, topic_doc, words

from trchunk.chunking import check_chunks
from trchunk.chunking.adaptive import DEFAULT_COMPONENTS, AdaptiveChunker
from trchunk.chunking.features import extract_features
from trchunk.core import Document


def test_a1_disables_article_packing_and_records_original_choice():
    chunks, decision = c6(components={"structural_boundaries": False}).chunk_with_decision(law_doc())
    assert decision.strategy_rule == "structural_document"
    assert decision.candidate_method == "C5" and decision.method == "C2"
    assert decision.method_override == "structural_boundaries_disabled"
    assert all(c.metadata["selected_method"] == "C2" for c in chunks)
    assert all("article_spans" not in c.metadata and "heading_path" not in c.metadata for c in chunks)


class ForbiddenEmbedder:
    def embed_passages(self, texts):
        pytest.fail("A2 kapalıyken cümle embedding'i hesaplanmamalı")


def test_a2_does_not_forge_zero_density_or_match_stable_topic_rule():
    doc = Document("long", "Ali bugün geldi. " * 2800)
    chunker = AdaptiveChunker(components={"semantic_transitions": False}, embedder=ForbiddenEmbedder(), count_tokens=words)
    chunks, d = chunker.chunk_with_decision(doc)
    assert d.features["sentence_boundary_count"] == 2799
    assert d.features["topic_transition_count"] is None
    assert d.features["topic_transition_density"] is None
    assert d.features["mean_sentence_similarity"] is None
    assert d.method == "C2"
    # 8400 token olması yetmez: ölçülmeyen yoğunluk < 0.2 sayılıp 1024 seçilmemeli.
    assert d.size_rule == "default" and d.requested_chunk_size == chunker.policy["default_chunk_size"]
    assert "".join(c.text[c.metadata["base_start_char"] - c.start_char:] for c in chunks) == doc.text


def test_a2_blocks_c4_even_when_custom_fixed_policy_requests_it():
    cfg = policy()
    cfg["fixed_method"] = "C4"
    chunker = AdaptiveChunker(
        policy=cfg, components={"semantic_transitions": False, "strategy_selection": False},
        embedder=ForbiddenEmbedder(), count_tokens=words,
    )
    chunks, d = chunker.chunk_with_decision(topic_doc())
    assert d.candidate_method == "C4" and d.method == "C2"
    assert d.method_override == "semantic_transitions_disabled"
    assert chunks


def test_a3_uses_one_fixed_budget_with_external_cap():
    chunker = c6(components={"adaptive_size": False}, chunk_size=400)
    for doc in [topic_doc(), law_doc(), Document("long", "Ali bugün geldi. " * 2800)]:
        d = chunker.select(doc)
        assert d.requested_chunk_size == 512 and d.chunk_size == 400
        assert d.size_rule == "fixed_size" and d.size_capped


def test_a4_overrides_policy_and_constructor_overlap_and_covers_source_once():
    doc = Document("overlap", " ".join(["Kelime"] * 50) + ".")
    enabled = c6(chunk_size=10, overlap=0.2).chunk(doc)
    assert any(c.metadata["overlap_token_count"] > 0 for c in enabled)
    chunks, d = c6(chunk_size=10, overlap=0.2, components={"overlap": False}).chunk_with_decision(doc)
    assert d.requested_overlap == 0.2 and d.overlap == 0
    assert "".join(c.text for c in chunks) == doc.text
    assert all(c.metadata["overlap_token_count"] == 0 for c in chunks)


def test_a5_uses_configured_fixed_method_but_keeps_size_selection_independent():
    cfg = policy()
    cfg["fixed_method"] = "C2"
    chunker = c6(policy=cfg, components={"strategy_selection": False})
    for doc in [law_doc(), topic_doc()]:
        d = chunker.select(doc)
        assert d.method == d.candidate_method == "C2"
        assert d.strategy_rule == "fixed_strategy"
    d = chunker.select(Document("switch", "Veritabanı kayıt tutar. Ekmek fırında pişer. " * 3))
    assert d.method == "C2" and d.chunk_size == 256 and d.size_rule == "frequent_transitions"


def test_explicit_all_enabled_and_legacy_policy_keep_same_behavior():
    cfg = policy()
    del cfg["components"]
    del cfg["fixed_method"]
    a = c6(policy=cfg)
    b = c6(components=DEFAULT_COMPONENTS.copy())
    for doc in [topic_doc(), law_doc()]:
        assert a.chunk_with_decision(doc) == b.chunk_with_decision(doc)


def test_component_override_hash_and_getter_are_isolated():
    override = {"overlap": False}
    chunker = c6(components=override)
    old_hash = chunker.policy_sha256
    override["overlap"] = True
    returned = chunker.components
    returned["overlap"] = True
    assert not chunker.components["overlap"]
    assert chunker.policy_sha256 == old_hash
    assert old_hash != c6().policy_sha256


@pytest.mark.parametrize("flags", list(itertools.product([False, True], repeat=5)))
def test_all_component_combinations_preserve_budget_coverage_and_metadata(flags):
    components = dict(zip(DEFAULT_COMPONENTS, flags))
    emb = TopicEmbedder() if components["semantic_transitions"] else ForbiddenEmbedder()
    chunker = AdaptiveChunker(chunk_size=10, overlap=0.2, components=components, embedder=emb, count_tokens=words)
    for doc in [law_doc(), topic_doc(), Document("crlf", "İlk cümle burada.\r\n\r\nİkinci cümle burada. " * 5),
                Document("alternating", "Veritabanı kayıt tutar. Ekmek fırında pişer. " * 4)]:
        chunks, d = chunker.chunk_with_decision(doc)
        check_chunks(doc, chunks)
        assert chunks
        cursor = 0
        for c in chunks:
            assert c.start_char <= cursor < c.end_char
            cursor = c.end_char
            assert words(c.text) <= 10
            assert c.metadata["components"] == components == d.components
            assert c.metadata["policy_sha256"] == d.policy_sha256
            assert c.metadata["overlap"] == d.overlap
            assert c.metadata["candidate_method"] == d.candidate_method
            assert c.metadata["method_override"] == d.method_override
        assert cursor == len(doc.text)
        if not components["structural_boundaries"]:
            assert d.method != "C5"
        if not components["semantic_transitions"]:
            assert d.method != "C4" and d.features["topic_transition_density"] is None
        if not components["adaptive_size"]:
            assert d.size_rule == "fixed_size"
        if not components["overlap"]:
            assert d.overlap == 0 and "".join(c.text for c in chunks) == doc.text
        if not components["strategy_selection"]:
            assert d.strategy_rule == "fixed_strategy"


@pytest.mark.parametrize("components", [{"overlap": "false"}, {"overlap": 0}, {"typo": False}, []])
def test_invalid_component_config_is_not_silently_ignored(components):
    with pytest.raises(ValueError, match="components"):
        c6(components=components)


def test_shared_features_can_disable_semantics_without_loading_default_model(monkeypatch):
    from trchunk.chunking import features

    monkeypatch.setattr(features, "_default_embedder", lambda: pytest.fail("Model yüklenmemeli"))
    f = extract_features(topic_doc(), include_semantic=False, count_tokens=words)
    assert f["sentence_boundary_count"] == 5
    assert f["topic_transition_density"] is None
    with pytest.raises(ValueError, match="include_semantic"):
        extract_features(topic_doc(), include_semantic="false", count_tokens=words)
