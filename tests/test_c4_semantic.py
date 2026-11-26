"""C4: konu sınırları, token bütçesi, boyut onarımı ve kaynak kapsamı."""

import random

import numpy as np
import pytest

from trchunk.chunking import available_chunkers, check_chunks, get_chunker
from trchunk.core import Document
from trchunk.retrieval import Embedder, EmbeddingCache


def words(text):
    return len(text.split())


class TopicEmbedder:
    def __init__(self, vectors=None):
        self.vectors, self.calls = vectors, []

    def embed_passages(self, texts):
        self.calls.append(list(texts))
        if self.vectors is not None:
            return np.array(self.vectors, dtype=float)
        return np.array([[0, 1] if t.startswith("Hamur") else [1, 0] for t in texts], dtype=float)


def chunker(**kw):
    return get_chunker(
        "C4", embedder=kw.pop("embedder", TopicEmbedder()), count_tokens=kw.pop("count_tokens", words),
        chunk_size=kw.pop("chunk_size", 32), min_chunk_size=kw.pop("min_chunk_size", 1),
        overlap=kw.pop("overlap", 0), **kw,
    )


def check(doc, chunks, maximum, counter=words, overlap=0):
    check_chunks(doc, chunks)
    cursor = 0
    for c in chunks:
        assert c.start_char <= cursor < c.end_char
        cursor = c.end_char
        assert c.metadata["method"] == "C4"
        assert c.metadata["token_count"] == counter(c.text) <= maximum
        assert c.metadata["overlap_token_count"] <= int(maximum * overlap)
        if counter(c.text) < c.metadata["min_chunk_size"]:
            assert c.metadata["min_size_exception"] is not None
        else:
            assert c.metadata["min_size_exception"] is None
    assert cursor == len(doc.text)
    if overlap == 0:
        assert "".join(c.text for c in chunks) == doc.text


TEXT = "Veri bir. Veri iki. Hamur üç. Hamur dört."


@pytest.mark.parametrize("mode, threshold", [("fixed", 0.5), ("percentile", 20)])
def test_konu_degisiminden_boler_ve_tekrar_deterministiktir(mode, threshold):
    doc = Document("topic", TEXT)
    c = chunker(threshold_mode=mode, threshold=threshold)
    result = c.chunk(doc)
    assert "C4" in available_chunkers()
    assert len(result) == 2 and result[1].text.startswith("Hamur")
    assert result[0].metadata["split_reason"] == "semantic"
    assert result[0].metadata["is_semantic_boundary"] is True
    assert result[0].metadata["boundary_rebalanced"] is False
    assert result[-1].metadata["split_reason"] == "document_end"
    assert result[-1].metadata["is_semantic_boundary"] is False
    assert result[-1].metadata["boundary_rebalanced"] is False
    assert result[0].metadata["boundary_similarity"] == 0
    assert c.chunk(doc) == result
    check(doc, result, 32)


def test_esit_skorlar_yuzdelikle_rastgele_bolunmez():
    doc = Document("flat", "Veri bir. Veri iki. Veri üç.")
    result = chunker(threshold_mode="percentile", threshold=50).chunk(doc)
    assert len(result) == 1
    assert result[0].metadata["selected_threshold"] == 1.0


def test_yuzdelik_sifir_en_dusuk_skora_esitken_kesmez():
    assert len(chunker(threshold_mode="percentile", threshold=0).chunk(Document("d", TEXT))) == 1


def test_sabit_mod_icin_varsayilan_esik_gecerlidir():
    assert chunker(threshold_mode="fixed").threshold == 0.5


def test_iki_cumlelik_pencere_desteklenir():
    doc = Document("window", TEXT)
    result = chunker(window_size=2, threshold_mode="fixed", threshold=0.5).chunk(doc)
    assert len(result) == 2 and result[1].text.startswith("Hamur")
    assert all(c.metadata["window_size"] == 2 for c in result)
    check(doc, result, 32)


def make_parts(sizes):
    parts = [f"S{i} " * n for i, n in enumerate(sizes)]
    text = "".join(parts)
    spans, cursor = [], 0
    for part in parts:
        spans.append((cursor, cursor + len(part)))
        cursor += len(part)
    return Document("sizes", text), lambda _: spans


def test_kucuk_parca_daha_benzer_komsuya_katilir():
    doc, splitter = make_parts([5, 1, 5])
    emb = TopicEmbedder([[1, 0, 0], [0, 1, 0], [0, 0.8, 0.6]])
    result = chunker(
        chunk_size=8, min_chunk_size=3, threshold_mode="fixed", threshold=0.9,
        embedder=emb, sentence_splitter=splitter,
    ).chunk(doc)
    assert [words(c.text) for c in result] == [5, 6]
    check(doc, result, 8)


def test_buyuk_parca_cumle_sinirindan_bolunur():
    doc, splitter = make_parts([3, 3, 3, 3])
    result = chunker(chunk_size=6, min_chunk_size=2, sentence_splitter=splitter).chunk(doc)
    assert [words(c.text) for c in result] == [6, 6]
    assert not any(c.metadata["has_sentence_fragment"] for c in result)
    assert result[0].metadata["split_reason"] == "max_size"
    assert result[0].metadata["is_semantic_boundary"] is False
    assert result[0].metadata["boundary_rebalanced"] is False
    check(doc, result, 6)


def test_kucuk_parca_birlestirilemiyorsa_komsu_siniri_dengelenir():
    doc, splitter = make_parts([2, 2, 6])
    result = chunker(
        chunk_size=8, min_chunk_size=4, threshold_mode="fixed", threshold=0.5,
        embedder=TopicEmbedder([[1, 0], [0, 1], [0, 1]]), sentence_splitter=splitter,
    ).chunk(doc)
    assert [words(c.text) for c in result] == [4, 6]
    assert result[0].metadata["split_reason"] == "min_size_rebalance"
    assert result[0].metadata["is_semantic_boundary"] is False
    assert result[0].metadata["boundary_rebalanced"] is True
    check(doc, result, 8)


def test_dengeleme_anlamsal_adaya_donunce_kesme_nedeni_kaybolmaz():
    doc, splitter = make_parts([2, 2, 2])
    result = chunker(
        chunk_size=4, min_chunk_size=3, threshold_mode="fixed", threshold=0.5,
        embedder=TopicEmbedder([[1, 0], [0, 1], [1, 0]]), sentence_splitter=splitter,
    ).chunk(doc)
    # İlk iki parça birleştirilir, sonra sondaki küçük parça için sınır tekrar
    # ilk anlamsal adaya taşınır. Eşik niteliği ve üretim nedeni ayrıdır.
    assert [words(c.text) for c in result] == [2, 4]
    assert result[0].metadata["is_semantic_boundary"] is True
    assert result[0].metadata["boundary_rebalanced"] is True
    assert result[0].metadata["split_reason"] == "min_size_rebalance"
    assert result[0].metadata["boundary_similarity"] == 0
    check(doc, result, 4)


def test_cumle_sinirinda_saglanamayan_alt_hedef_acik_isaretlenir():
    doc, splitter = make_parts([7, 2, 7])
    result = chunker(chunk_size=8, min_chunk_size=4, sentence_splitter=splitter).chunk(doc)
    assert [words(c.text) for c in result] == [7, 2, 7]
    assert result[1].metadata["min_size_exception"] == "min_target_unmet"
    check(doc, result, 8)


def test_kisa_belge_alt_hedef_istisnasidir():
    doc = Document("short", "Kısa belge.")
    result = chunker(chunk_size=8, min_chunk_size=4).chunk(doc)
    assert result[0].metadata["min_size_exception"] == "short_document"
    check(doc, result, 8)


@pytest.mark.parametrize("size, minimum, length", [(8, 6, 19), (8, 6, 27), (8, 7, 27), (20, 4, 83)])
def test_uzun_tek_kelime_kaybolmaz_ve_dengelenir(size, minimum, length):
    doc = Document("word", "ğ" * length)
    result = chunker(chunk_size=size, min_chunk_size=minimum, count_tokens=len).chunk(doc)
    check(doc, result, size, len)
    assert all(c.metadata["has_sentence_fragment"] for c in result)
    if minimum * int(np.ceil(length / size)) <= length:
        assert all(len(c.text) >= minimum for c in result)


def test_uzun_tek_cumle_kelime_sinirlarini_once_korur():
    doc = Document("sentence", "Bir iki üç dört beş altı yedi sekiz dokuz on onbir oniki.")
    result = chunker(chunk_size=5, min_chunk_size=3).chunk(doc)
    assert all(words(c.text) >= 3 for c in result)
    assert all(c.text.endswith(" ") for c in result[:-1])
    check(doc, result, 5)


@pytest.mark.parametrize("overlap", [0, 0.25, 0.5, 0.9])
def test_overlap_ust_siniri_asmaz_ilerler_ve_kaynagi_kapsar(overlap):
    doc = Document("overlap", TEXT + " Veri beş. Veri altı.")
    result = chunker(chunk_size=8, overlap=overlap, threshold_mode="fixed", threshold=0.5).chunk(doc)
    check(doc, result, 8, overlap=overlap)
    if overlap >= 0.25:
        assert result[1].metadata["overlap_token_count"] > 0
    assert result[1].metadata["base_start_char"] == TEXT.index("Hamur")


def test_dolu_parcalarda_overlap_butce_icin_atlanir():
    doc, splitter = make_parts([4, 4])
    result = chunker(chunk_size=4, overlap=0.5, sentence_splitter=splitter).chunk(doc)
    assert all(c.metadata["overlap_token_count"] == 0 for c in result)
    check(doc, result, 4, overlap=0.5)


def test_crlf_bas_son_bosluklar_aynen_kalir():
    doc = Document("crlf", "  Veri bir.\r\nVeri iki.\r\n\r\nHamur üç. Hamur dört.  \r\n")
    result = chunker(threshold_mode="fixed", threshold=0.5).chunk(doc)
    check(doc, result, 32)


@pytest.mark.parametrize("text", ["", " \t\r\n "])
def test_bos_belgede_embedding_yok(text):
    emb = TopicEmbedder()
    assert chunker(embedder=emb).chunk(Document("empty", text)) == []
    assert emb.calls == []


@pytest.mark.parametrize("kwargs", [
    {"chunk_size": 0}, {"chunk_size": True}, {"chunk_size": 1.5},
    {"min_chunk_size": 0}, {"min_chunk_size": 33}, {"min_chunk_size": True},
    {"overlap": -0.1}, {"overlap": 1}, {"overlap": float("nan")},
    {"threshold_mode": "unknown"}, {"threshold": -1}, {"threshold": 101},
    {"threshold_mode": "fixed", "threshold": 1.1}, {"threshold": float("nan")}, {"threshold": True},
    {"window_size": 0}, {"window_size": True},
])
def test_gecersiz_ayarlar(kwargs):
    with pytest.raises(ValueError):
        chunker(**kwargs)


@pytest.mark.parametrize("counter", [lambda _: -1, lambda _: 1.5, lambda _: True])
def test_gecersiz_sayac(counter):
    with pytest.raises(ValueError, match="count_tokens"):
        chunker(count_tokens=counter).chunk(Document("d", "Tek cümle."))


def test_tek_karakter_bile_sigmazsa_acik_hata():
    with pytest.raises(ValueError, match="tek karakter"):
        chunker(chunk_size=1, count_tokens=lambda t: len(t) * 2).chunk(Document("d", "ğ"))


def test_uretilen_boyutlarda_uygun_bolme_varsa_alt_sinir_saglanir():
    rng = random.Random(491)
    for _ in range(200):
        maximum = rng.randint(3, 20)
        minimum = rng.randint(1, maximum)
        sizes = [rng.randint(1, maximum) for _ in range(rng.randint(2, 10))]
        doc, splitter = make_parts(sizes)
        # Bağımsız oracle: bütün cümle sınırlarında bir bölme mümkün mü?
        feasible = [True] + [False] * len(sizes)
        for end in range(1, len(feasible)):
            feasible[end] = any(feasible[start] and minimum <= sum(sizes[start:end]) <= maximum for start in range(end))
        result = chunker(chunk_size=maximum, min_chunk_size=minimum, sentence_splitter=splitter).chunk(doc)
        check(doc, result, maximum)
        if feasible[-1]:
            assert all(words(c.text) >= minimum for c in result), (sizes, minimum, maximum)


def test_ortak_embedding_onbellegi_ayar_degisince_yeniden_kullanilir(tmp_path):
    class Model:
        def __init__(self):
            self.calls = 0

        def encode(self, texts, **kwargs):
            self.calls += 1
            return TopicEmbedder().embed_passages(texts)

    model = Model()
    cache = EmbeddingCache(tmp_path / "emb.sqlite")
    try:
        emb = Embedder("test", model=model, device="cpu", cache=cache)
        first = chunker(embedder=emb, threshold_mode="fixed", threshold=0.5).chunk(Document("d", TEXT))
        assert emb.last_stats.computed == 4
        again = chunker(embedder=emb, threshold_mode="fixed", threshold=0.5).chunk(Document("d", TEXT))
        assert again == first and emb.last_stats.computed == 0
        chunker(embedder=emb, threshold_mode="percentile", threshold=30, window_size=2).chunk(Document("d", TEXT))
        assert emb.last_stats.from_cache == 4 and model.calls == 1
    finally:
        cache.close()
