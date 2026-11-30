import json
import math
import re
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

from trchunk.chunking import features as feature_module
from trchunk.chunking.features import extract_features
from trchunk.core import Document
from trchunk.text import statistics
from trchunk.text.sentences import split_sentences
from trchunk.text.statistics import document_statistics, paragraph_spans


class FakeEmbedder:
    def __init__(self, vectors):
        self.vectors = np.array(vectors, dtype=float)
        self.calls = []

    def embed_passages(self, texts):
        self.calls.append(list(texts))
        return self.vectors


def word_count(text):
    return len(text.split())


def test_shared_statistics_and_exact_transition_density():
    doc = Document("topics", "Ali geldi. Ayşe geldi. Can gitti. Deniz gitti.", "duz")
    emb = FakeEmbedder([[1, 0], [1, 0], [0, 1], [0, 1]])
    result = extract_features(doc, embedder=emb, count_tokens=word_count, similarity_threshold=0.5, window_size=1)
    base = document_statistics(doc, count_tokens=word_count)
    assert all(result[key] == value for key, value in base.items())
    assert result["sentence_count"] == 4
    assert result["average_sentence_length"] == 2
    assert result["average_paragraph_length"] == 8
    assert result["sentence_boundary_count"] == 3
    assert result["topic_transition_count"] == 1
    assert result["topic_transition_density"] == pytest.approx(1 / 3)
    assert result["mean_sentence_similarity"] == pytest.approx(2 / 3)
    assert len(emb.calls) == 1
    assert emb.calls[0] == [doc.text[s:e].strip() for s, e in split_sentences(doc.text)]


def test_threshold_equality_is_not_a_transition_and_window_is_recorded():
    emb = FakeEmbedder([[1, 0], [0, 1]])
    result = extract_features(
        Document("d", "Ali geldi. Can gitti."), embedder=emb, count_tokens=word_count,
        similarity_threshold=0, window_size=2,
    )
    assert result["topic_transition_count"] == 0
    assert result["similarity_window_size"] == 2


@pytest.mark.parametrize("text", ["", " \n\t ", "Tek cümle burada."])
def test_zero_boundaries_never_loads_model(text, monkeypatch):
    def forbidden():
        pytest.fail("Sıfır sınırda model yüklenmemeli")

    monkeypatch.setattr(feature_module, "_default_embedder", forbidden)
    result = extract_features(Document("empty", text), count_tokens=word_count)
    assert result["sentence_boundary_count"] == 0
    assert result["topic_transition_count"] == result["topic_transition_density"] == 0
    assert all(math.isfinite(v) for v in result.values() if isinstance(v, (int, float)))
    if not text.strip():
        assert result["paragraph_count"] == result["token_count"] == result["sentence_count"] == 0
        assert result["structural_density"] == result["table_ratio"] == 0


def test_structure_densities_count_numbered_and_unnumbered_lists_separately():
    doc = Document("law", "BİRİNCİ BÖLÜM\nMADDE 1- Amaç\n(1) İlk kural.\na) Ayrıntı.\n1. Sıralı öğe\n- Sırasız öğe\n")
    result = document_statistics(doc, count_tokens=word_count)
    assert result["block_count"] == 6
    assert result["numbered_list_count"] == 2  # (1) ve 1.; a) ile - dahil değil
    assert result["heading_density"] == result["article_density"] == pytest.approx(1 / 6)
    assert result["numbered_list_density"] == pytest.approx(2 / 6)
    assert result["structural_density"] == 1


def test_parenthesized_numbered_list_outside_regulation():
    doc = Document("survey", "3. BULGULAR\n(1) Katılmıyorum\n(2) Katılıyorum\na) Diğer seçenek\n")
    result = document_statistics(doc, count_tokens=word_count)
    assert result["clause"] == 0
    assert result["numbered_list_count"] == 2


def test_table_ratio_uses_own_blocks_without_subtree_or_whitespace_double_counting():
    text = "# Rapor\n\nAçıklama burada.\n\nAd\tDeğer\nBir\t10\nİki\t20\n"
    doc = Document("table", text)
    result = document_statistics(doc, count_tokens=word_count)
    root = statistics.parse_structure(doc)
    table_text = "".join(text[b.start_char:b.content_end_char] for b in root.iter_blocks() if b.kind == "table")
    assert table_text
    assert result["has_table"]
    assert not result["has_table_caption"]
    assert result["table_ratio"] == pytest.approx(
        sum(not c.isspace() for c in table_text) / sum(not c.isspace() for c in text)
    )
    assert 0 < result["table_ratio"] < 1


def test_caption_is_presence_hint_not_measured_table_area():
    result = document_statistics(Document("caption", "Tablo 1: Sonuçlar\n"), count_tokens=word_count)
    assert result["table"] == 0
    assert result["has_table"] and result["has_table_caption"]
    assert result["table_ratio"] == 0


def test_crlf_paragraphs_preserve_source_and_word_averages():
    text = "  İlk paragraf burada.\r\n \r\nİkinci paragraf.\r\n\r\n  "
    spans = paragraph_spans(text)
    assert len(spans) == 2
    assert [text[s:e].strip() for s, e in spans] == ["İlk paragraf burada.", "İkinci paragraf."]
    result = document_statistics(Document("crlf", text), count_tokens=word_count)
    assert result["paragraph_count"] == 2
    assert result["average_paragraph_length"] == 2.5


def test_shared_work_is_done_once_per_document(monkeypatch):
    calls = {"structure": 0, "sentences": 0, "tokens": 0}
    parse = statistics.parse_structure
    split = feature_module.split_sentences

    def parse_once(doc):
        calls["structure"] += 1
        return parse(doc)

    def split_once(text):
        calls["sentences"] += 1
        return split(text)

    def count_once(text):
        calls["tokens"] += 1
        return word_count(text)

    monkeypatch.setattr(statistics, "parse_structure", parse_once)
    monkeypatch.setattr(feature_module, "split_sentences", split_once)
    extract_features(Document("d", "Ali geldi. Can gitti."), embedder=FakeEmbedder([[1, 0], [0, 1]]), count_tokens=count_once)
    assert calls == {"structure": 1, "sentences": 1, "tokens": 1}


@pytest.mark.parametrize("threshold", [True, float("nan"), float("inf"), -1.01, 1.01, "0.5"])
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError, match="similarity_threshold"):
        extract_features(Document("d", ""), similarity_threshold=threshold, window_size=1)


@pytest.mark.parametrize("window", [True, 0, -1, 1.5])
def test_invalid_window(window):
    with pytest.raises(ValueError, match="window_size"):
        extract_features(Document("d", ""), similarity_threshold=0.5, window_size=window)


def test_default_embedder_is_reused_across_documents(monkeypatch):
    from trchunk import retrieval

    calls = []
    emb = FakeEmbedder([[1, 0], [0, 1]])
    monkeypatch.setattr(retrieval.Embedder, "from_config", lambda cfg: calls.append(cfg) or emb)
    feature_module._default_embedder.cache_clear()
    try:
        for doc_id in ("a", "b"):
            extract_features(Document(doc_id, "Ali geldi. Can gitti."), count_tokens=word_count)
        assert len(calls) == 1
        assert len(emb.calls) == 2
    finally:
        feature_module._default_embedder.cache_clear()


def test_stats_script_uses_same_measurements_and_summaries():
    spec = spec_from_file_location("doc_stats_script", Path(__file__).parents[1] / "scripts" / "doc_stats.py")
    script = module_from_spec(spec)
    spec.loader.exec_module(script)
    assert script.analyze_document is document_statistics
    rows = [document_statistics(Document("a", "İlk cümle.", "duz"), count_tokens=word_count)]
    summary = script.summarize_by_category(rows)[0]
    assert summary["average_structural_density"] == rows[0]["structural_density"]
    assert summary["average_table_ratio"] == rows[0]["table_ratio"]


def test_feature_cli_writes_shared_schema_and_closes_cache(tmp_path, monkeypatch):
    import csv

    spec = spec_from_file_location("feature_cli", Path(__file__).parents[1] / "scripts" / "extract_document_features.py")
    script = module_from_spec(spec)
    spec.loader.exec_module(script)
    text_path = tmp_path / "text.txt"
    text_path.write_text("Ali geldi. Can gitti.", encoding="utf-8")
    manifest = tmp_path / "documents.jsonl"
    manifest.write_text(json.dumps({
        "doc_id": "cli", "category": "duz", "source": "fixture", "text_path": "text.txt",
    }), encoding="utf-8")
    output = tmp_path / "nested" / "features.csv"
    emb = FakeEmbedder([[1, 0], [0, 1]])
    closed = []
    loaded = []
    configs = []

    class Tokenizer:
        def __call__(self, text, **kwargs):
            return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}

    class Cache:
        def close(self):
            closed.append(True)

    emb.cache = Cache()
    from trchunk.text import tokens

    monkeypatch.setattr(tokens, "_tokenizer", None)
    monkeypatch.setattr(script, "load_tokenizer", lambda model, revision: loaded.append((model, revision)) or Tokenizer())
    monkeypatch.setattr(script.Embedder, "from_config", lambda cfg: configs.append(cfg) or emb)
    monkeypatch.setattr(sys, "argv", [
        "extract_document_features.py", "--input", str(manifest), "--output", str(output),
        "--set", "embedding.model=fixture-model", "--set", "embedding.revision=fixture-revision",
    ])
    script.main()
    with output.open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["doc_id"] == "cli"
    assert rows[0]["topic_transition_density"] == "1.0"
    assert rows[0]["token_count"] == "4"
    assert closed == [True]
    assert loaded == [("fixture-model", "fixture-revision")]
    assert configs[0]["embedding"]["model"] == "fixture-model"
    assert configs[0]["embedding"]["revision"] == "fixture-revision"
