import re

import pytest

from trchunk.chunking import check_chunks, get_chunker
from trchunk.chunking.fixed import FixedChunker
from trchunk.core import Document
from trchunk.text import set_tokenizer


def word_offsets(text):
    """Sahte tokenizer: her boşluksuz kelime bir token."""
    return [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def word_count(text):
    return len(word_offsets(text))


def c1(chunk_size=10, overlap=0.0, **kw):
    kw.setdefault("token_offsets", word_offsets)
    kw.setdefault("count_tokens", word_count)
    return get_chunker("C1", chunk_size=chunk_size, overlap=overlap, **kw)


def doc(text, doc_id="d1"):
    return Document(doc_id=doc_id, text=text, category="duz")


def words(n, prefix="kelime"):
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_kayitli_ve_ortak_overlap_hesabi():
    chunker = c1(chunk_size=512, overlap=0.1)
    assert isinstance(chunker, FixedChunker)
    assert chunker.name == "C1"
    assert chunker.overlap_tokens == 51
    assert get_chunker("c1", chunk_size=100, overlap=0.25, token_offsets=word_offsets, count_tokens=word_count).overlap_tokens == 25


def test_overlapsiz_parcalar_belgeyi_bosluksuz_orter():
    text = "  " + words(25) + "\n\n"
    d = doc(text)
    chunks = c1(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    assert [len(word_offsets(c.text)) for c in chunks] == [10, 10, 5]
    assert "".join(c.text for c in chunks) == text  # baştaki/sondaki boşluk dahil hiçbir karakter kaybolmuyor
    assert chunks[0].start_char == 0 and chunks[-1].end_char == len(text)
    for a, b in zip(chunks, chunks[1:]):
        assert a.end_char == b.start_char
    assert [(c.metadata["token_start"], c.metadata["token_end"]) for c in chunks] == [(0, 10), (10, 20), (20, 25)]


def test_overlap_adimi_ve_tekrar_eden_tokenlar():
    d = doc(words(30))
    chunks = c1(chunk_size=10, overlap=0.2).chunk(d)
    check_chunks(d, chunks)
    # adım = 10 - 2 = 8
    assert [c.metadata["token_start"] for c in chunks] == [0, 8, 16, 24]
    assert [c.metadata["overlap_token_count"] for c in chunks] == [0, 2, 2, 2]
    for a, b in zip(chunks, chunks[1:]):
        shared = d.text[b.start_char:a.end_char].split()
        assert shared == a.text.split()[-2:]


@pytest.mark.parametrize("size", [256, 512, 1024])
@pytest.mark.parametrize("overlap", [0.0, 0.1, 0.2])
def test_hicbir_parca_hedef_boyutu_asmiyor(size, overlap):
    d = doc(words(3000))
    chunks = c1(chunk_size=size, overlap=overlap).chunk(d)
    check_chunks(d, chunks)
    assert all(word_count(c.text) <= size for c in chunks)
    assert all(c.metadata["token_count"] == word_count(c.text) for c in chunks)
    assert chunks[-1].metadata["token_end"] == 3000


def test_kisa_belge_tek_parca():
    d = doc("Madde 1 - Amaç.\n")
    chunks = c1(chunk_size=512).chunk(d)
    assert len(chunks) == 1 and chunks[0].text == d.text


@pytest.mark.parametrize("text", ["", "   \n\t "])
def test_bos_belge_bos_liste(text):
    assert c1().chunk(doc(text)) == []


def test_turkce_karakterlerde_konum_dogru():
    d = doc("İşçi ğüşıöç İSTANBUL Çağrı Öğrenci şube ılık " * 5)
    chunks = c1(chunk_size=7, overlap=0.1).chunk(d)
    check_chunks(d, chunks)


def test_sayac_parcada_fazla_sayarsa_parca_kisaltilir():
    # Gerçek tokenizer'da kelime ortasından kesilen parça tek başına daha çok token sayılabiliyor.
    # Burada "X" ile başlayan kelimeler parçanın içinde bir token fazla sayılıyor.
    def strict_count(text):
        return word_count(text) + len(re.findall(r"(?<!\S)X", text))

    d = doc(" ".join("Xa" if i % 7 == 3 else f"w{i}" for i in range(60)))
    chunks = c1(chunk_size=10, overlap=0.2, count_tokens=strict_count).chunk(d)
    check_chunks(d, chunks)
    assert all(strict_count(c.text) <= 10 for c in chunks)
    assert any(c.metadata["token_end"] - c.metadata["token_start"] < 10 for c in chunks[:-1])
    assert chunks[-1].end_char == len(d.text)
    # Kısaltılan parçadan sonra da overlap, kısaltılmış sonun gerisinden başlıyor
    for a, b in zip(chunks, chunks[1:]):
        assert b.metadata["token_start"] == a.metadata["token_end"] - 2


def test_hic_sigmayan_tokenda_bile_ilerler():
    # Sayaç her şeyi sınırdan büyük sayarsa sonsuz döngüye girmeden tek token'lık parçalar üretir
    d = doc(words(5))
    chunks = c1(chunk_size=1, count_tokens=lambda t: 2).chunk(d)
    assert len(chunks) == 5
    check_chunks(d, chunks)


def test_varsayilan_olarak_ortak_tokenizeri_kullanir():
    class FakeTokenizer:
        is_fast = True

        def __call__(self, text, **kwargs):
            return {"offset_mapping": word_offsets(text)}

    set_tokenizer(FakeTokenizer())
    try:
        d = doc(words(25))
        chunks = get_chunker("C1", chunk_size=10, overlap=0.0).chunk(d)
        assert len(chunks) == 3
        check_chunks(d, chunks)
    finally:
        set_tokenizer(None)


def test_gecersiz_ayarlar_hata_verir():
    with pytest.raises(ValueError):
        c1(chunk_size=0)
    with pytest.raises(ValueError):
        c1(overlap=1.0)
