import re

import pytest

from trchunk.chunking import check_chunks, get_chunker
from trchunk.chunking.sentence import SentenceChunker
from trchunk.core import Document
from trchunk.text.sentences import split_sentences


def word_count(text):
    """Sahte sayaç: her boşluksuz kelime bir token."""
    return len(re.findall(r"\S+", text))


def c3(chunk_size=10, overlap=0.0, **kw):
    kw.setdefault("count_tokens", word_count)
    return get_chunker("C3", chunk_size=chunk_size, overlap=overlap, **kw)


def doc(text):
    return Document(doc_id="d1", text=text, category="duz")


def sentence(n, tag):
    """n kelimelik cümle; büyük harfle başlar ki cümle bölücü önceki cümleyi bitmiş saysın."""
    words = [f"{tag}{i}" for i in range(n - 1)] + [f"{tag}son."]
    return " ".join([words[0].capitalize(), *words[1:]])


def sentence_bounds(text):
    return {s for s, _ in split_sentences(text)} | {len(text)}


def test_kayitli():
    chunker = c3(chunk_size=512, overlap=0.2)
    assert isinstance(chunker, SentenceChunker)
    assert chunker.name == "C3"
    assert chunker.overlap_tokens == 102


@pytest.mark.parametrize("text", ["", " \n "])
def test_bos_belge_bos_liste(text):
    assert c3().chunk(doc(text)) == []


def test_tek_cumlelik_belge():
    d = doc("Öğrenci kayıtları Ekim ayında yapılır.")
    chunks = c3(chunk_size=512).chunk(d)
    assert [c.text for c in chunks] == [d.text]
    assert chunks[0].metadata["sentence_fragment"] is False


def test_sigan_cok_cumleli_belgede_gercek_cumle_sayisi():
    # #129: belge tek parçaya sığınca paketleyici tek "document" birimi döndürüyor; sayı yine de gerçek olmalı
    d = doc("Öğrenci bugün geldi. Başvuru yarın yapılacak. Sonuç sonra açıklanacak.")
    chunks = c3(chunk_size=512).chunk(d)
    assert len(chunks) == 1
    assert chunks[0].metadata["sentence_count"] == len(split_sentences(d.text)) == 3


@pytest.mark.parametrize("overlap", [0.0, 0.4])
def test_cumle_sayilari_toplami_belgedeki_cumle_sayisi(overlap):
    # Overlap'le tekrar edilen cümleler ikinci kez sayılmıyor, uzun cümle parçaları 0 sayılıyor
    d = doc(" ".join([sentence(3, "a"), sentence(4, "b"), sentence(25, "u"), sentence(2, "c"), sentence(5, "d")]))
    chunks = c3(chunk_size=10, overlap=overlap).chunk(d)
    check_chunks(d, chunks)
    assert sum(c.metadata["sentence_count"] for c in chunks) == len(split_sentences(d.text)) - 1
    assert all(c.metadata["sentence_count"] == 0 for c in chunks if c.metadata["sentence_fragment"])


def test_cumleler_biriktirilir_sinirlar_cumle_basinda():
    d = doc(" ".join(sentence(n, f"s{i}") for i, n in enumerate([3, 4, 2, 5, 3, 6, 2, 4])))
    chunks = c3(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    bounds = sentence_bounds(d.text)
    assert all(c.start_char in bounds and c.end_char in bounds for c in chunks)
    assert [word_count(c.text) for c in chunks] == [9, 8, 8, 4]  # 3+4+2 | 5+3 | 6+2 | 4
    assert [c.metadata["sentence_count"] for c in chunks] == [3, 2, 2, 1]
    assert "".join(c.text for c in chunks) == d.text


def test_paragraf_sinirini_gecerek_biriktirir():
    # C3 paragraf yapısına bakmaz (C2'den farkı): kısa cümleler paragraflar arası birleşir
    d = doc(sentence(3, "a") + "\n\n" + sentence(3, "b") + "\n\n" + sentence(3, "c"))
    assert len(c3(chunk_size=10).chunk(d)) == 1


def test_uzun_cumle_tek_basina_kelimeden_bolunur_ve_isaretlenir():
    long = sentence(23, "u")
    d = doc(sentence(4, "a") + " " + long + " " + sentence(4, "b"))
    chunks = c3(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    texts = [c.text.strip() for c in chunks]
    assert texts[0] == sentence(4, "a")
    assert texts[-1] == sentence(4, "b")
    assert " ".join(texts[1:-1]) == long
    assert [c.metadata["sentence_fragment"] for c in chunks] == [False, True, True, True, False]
    assert all(word_count(c.text) <= 10 for c in chunks)


@pytest.mark.parametrize("size", [8, 32, 128])
@pytest.mark.parametrize("overlap", [0.0, 0.1, 0.2])
def test_sinir_asilmaz_ve_parca_basi_hep_cumle_basi(size, overlap):
    d = doc(" ".join(sentence(2 + (i * 7) % 13, f"s{i}") for i in range(120)))
    chunker = c3(chunk_size=size, overlap=overlap)
    chunks = chunker.chunk(d)
    check_chunks(d, chunks)
    bounds = sentence_bounds(d.text)
    for c in chunks:
        assert word_count(c.text) <= size
        assert c.metadata["overlap_token_count"] <= chunker.overlap_tokens
        if not c.metadata["sentence_fragment"]:
            assert c.start_char in bounds and c.end_char in bounds
        # overlap'li başlangıç da hep cümle başında
        if c.metadata["overlap_token_count"]:
            assert c.start_char in bounds
    if overlap == 0.0:
        assert "".join(c.text for c in chunks) == d.text
    elif size >= 32:
        assert any(c.metadata["overlap_token_count"] > 0 for c in chunks)


def test_overlap_son_cumleleri_tekrarlar():
    d = doc(" ".join(sentence(2, f"s{i}") for i in range(20)))
    chunks = c3(chunk_size=10, overlap=0.4).chunk(d)  # bütçe 4 kelime = 2 cümle
    check_chunks(d, chunks)
    for a, b in zip(chunks, chunks[1:]):
        repeated = d.text[b.start_char:b.metadata["base_start_char"]]
        assert a.text.rstrip().endswith(repeated.rstrip())
        assert b.metadata["overlap_token_count"] == 4


def test_cumle_parcasi_overlap_olarak_tekrarlanmaz():
    d = doc(sentence(30, "u") + " " + sentence(3, "a") + " " + sentence(3, "b"))
    chunks = c3(chunk_size=10, overlap=0.3).chunk(d)
    check_chunks(d, chunks)
    after = [c for c in chunks if not c.metadata["sentence_fragment"]]
    assert after[0].metadata["overlap_token_count"] == 0  # önceki parça cümle parçası
    assert after[0].text.startswith("A0")


def test_turkce_kisaltmalar_cumleyi_bolmez():
    d = doc("Prof. Dr. Ayşe Yılmaz 15. maddeye göre başvurdu. Kayıt Md. 7 ile yapılır. Sonuç olumlu.")
    chunks = c3(chunk_size=9).chunk(d)
    check_chunks(d, chunks)
    assert chunks[0].text.strip() == "Prof. Dr. Ayşe Yılmaz 15. maddeye göre başvurdu."
