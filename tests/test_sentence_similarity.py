"""Komşu cümleler: elle hesaplanan kosinüs, kaynak konumları ve ortak önbellek."""

from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from trchunk.core import Document
from trchunk.retrieval import Embedder, EmbeddingCache
from trchunk.text.sentences import split_sentences
from trchunk.text.similarity import sentence_similarities

TEXT = "Veri depolanır. Sorgu hızlanır.\n\nHamur kabarır. Ekmek pişer.\n"
VECTORS = [[3, 0], [1, 0], [0, 2], [0, 5]]


class MatrixEmbedder:
    def __init__(self, vectors=VECTORS):
        self.vectors = np.array(vectors)
        self.calls = []

    def embed_passages(self, texts):
        self.calls.append(list(texts))
        return self.vectors


def test_konu_gecisinde_kosinus_duser_ve_vektor_olceklerinden_bagimsizdir():
    emb = MatrixEmbedder()
    original = emb.vectors.copy()
    doc = Document("konu", TEXT)
    result = sentence_similarities(doc, emb)
    np.testing.assert_allclose(result.similarities, [1, 0, 1], atol=1e-12)
    assert result.doc_id == "konu" and result.window_size == 1
    assert result.sentence_spans == tuple(split_sentences(TEXT))
    assert len(emb.calls) == 1 and len(emb.calls[0]) == 4
    assert emb.calls[0] == ["Veri depolanır.", "Sorgu hızlanır.", "Hamur kabarır.", "Ekmek pişer."]
    np.testing.assert_array_equal(emb.vectors, original)
    with pytest.raises(FrozenInstanceError):
        result.doc_id = "başka"


@pytest.mark.parametrize("window, expected", [
    (2, [1 / np.sqrt(2), 0, 1 / np.sqrt(2)]),
    (10, [1 / np.sqrt(5), 0, 1 / np.sqrt(5)]),
])
def test_pencereler_siniri_gecmez_ve_kenarlarda_kisalir(window, expected):
    emb = MatrixEmbedder()
    result = sentence_similarities(Document("d", TEXT), emb, window_size=window)
    np.testing.assert_allclose(result.similarities, expected, atol=1e-12)
    spans = result.sentence_spans
    middle = result.boundaries[1]
    assert middle.left_window_span == (spans[0][0], spans[1][1])
    assert middle.right_window_span == (spans[2][0], spans[3][1])
    for i, boundary in enumerate(result.boundaries):
        assert boundary.left_index == i
        assert boundary.left_span == spans[i] and boundary.right_span == spans[i + 1]
        assert boundary.left_window_span[1] == boundary.boundary_char == boundary.right_window_span[0]
    assert len(emb.calls) == 1 and len(emb.calls[0]) == 4


def test_gercek_kosinus_negatif_skoru_korur():
    result = sentence_similarities(Document("d", "İlk cümle. Son cümle."), MatrixEmbedder([[2, 0], [-5, 0]]))
    assert result.similarities == (-1.0,)


def test_asiri_buyuk_ve_kucuk_sonlu_vektorlerde_tasma_olmaz():
    result = sentence_similarities(Document("d", "İlk cümle. Son cümle."), MatrixEmbedder([[1e300, 0], [0, 1e-300]]))
    assert result.similarities == (0.0,)


@pytest.mark.parametrize("text", ["", " \t\r\n ", "Tek cümle burada.  "])
def test_bos_ve_tek_cumlede_embedding_cagrilmaz(text):
    emb = MatrixEmbedder()
    result = sentence_similarities(Document("d", text), emb)
    assert result.boundaries == () and result.similarities == ()
    assert len(result.sentence_spans) == int(bool(text.strip()))
    assert emb.calls == []


def test_turkce_crlf_ve_bas_son_bosluklar_kaynakta_kalir():
    text = "  Öğrenci başvurdu.\r\n\r\nİşçi çalıştı.  \r\n"
    result = sentence_similarities(Document("d", text), MatrixEmbedder([[1, 0], [0, 1]]))
    assert "".join(text[s:e] for s, e in result.sentence_spans) == text
    assert result.boundaries[0].boundary_char == result.sentence_spans[1][0]
    assert text[result.boundaries[0].boundary_char:].startswith("İşçi")


@pytest.mark.parametrize("window", [0, -1, 1.5, True, "2", None])
def test_gecersiz_pencere_modelden_once_reddedilir(window):
    emb = MatrixEmbedder()
    with pytest.raises(ValueError, match="window_size"):
        sentence_similarities(Document("d", TEXT), emb, window_size=window)
    assert emb.calls == []


@pytest.mark.parametrize("spans", [[], [(1, 5)], [(0, 3), (2, 5)], [(0, 3), (4, 5)], [(0, 6)], [(0, 0)], [(0.0, 5)], [(False, 5)]])
def test_eksik_ortusen_sirasiz_ve_gecersiz_konumlar_reddedilir(spans):
    emb = MatrixEmbedder()
    with pytest.raises(ValueError, match="sentence_splitter"):
        sentence_similarities(Document("d", "Metin"), emb, sentence_splitter=lambda _: spans)
    assert emb.calls == []


@pytest.mark.parametrize("vectors", [
    [], [1, 2], [[1, 0]], [[1, 0]] * 3, [[], []],
    [[0, 0], [1, 0]], [[np.nan, 1], [1, 0]], [[np.inf, 1], [1, 0]],
    [[1j, 0], [1, 0]], [["a", "b"], ["c", "d"]],
])
def test_bozuk_embedding_sessiz_skor_uretmez(vectors):
    with pytest.raises(ValueError):
        sentence_similarities(Document("d", "İlk cümle. Son cümle."), MatrixEmbedder(vectors))


def test_birbirini_yok_eden_pencere_vektorlerine_acik_hata():
    emb = MatrixEmbedder([[1, 0], [-1, 0], [0, 1]])
    with pytest.raises(ValueError, match="pencere.*sıfır"):
        sentence_similarities(Document("d", "Birinci cümle. İkinci cümle. Üçüncü cümle."), emb, window_size=2)


class RecordingModel:
    def __init__(self):
        self.encoded = []

    def encode(self, texts, **kwargs):
        self.encoded.extend(texts)
        assert kwargs["normalize_embeddings"]
        return np.array([[0, 1] if any(w in t for w in ("Hamur", "Ekmek")) else [1, 0] for t in texts], dtype=np.float32)


def test_ortak_pasaj_oneki_ve_disk_onbellegi_pencereler_ve_yeni_nesne_arasinda_paylasilir(tmp_path):
    path = tmp_path / "shared.sqlite"
    model = RecordingModel()
    cache = EmbeddingCache(path)
    try:
        emb = Embedder("test-model", "rev1", device="cpu", passage_prefix="passage: ", cache=cache, model=model)
        doc = Document("d", TEXT)
        first = sentence_similarities(doc, emb)
        assert emb.last_stats.computed == 4 and emb.last_stats.from_cache == 0
        assert all(t.startswith("passage: ") for t in model.encoded)
        sentence_similarities(doc, emb, window_size=2)
        assert emb.last_stats.computed == 0 and emb.last_stats.from_cache == 4
        assert len(model.encoded) == 4
    finally:
        cache.close()
    new_model = RecordingModel()
    cache = EmbeddingCache(path)
    try:
        emb = Embedder("test-model", "rev1", device="cpu", passage_prefix="passage: ", cache=cache, model=new_model)
        again = sentence_similarities(doc, emb)
        assert again == first
        assert emb.last_stats.computed == 0 and new_model.encoded == []
    finally:
        cache.close()
