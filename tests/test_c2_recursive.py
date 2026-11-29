import re

import pytest

from trchunk.chunking import check_chunks, get_chunker
from trchunk.chunking.recursive import RecursiveChunker
from trchunk.core import Document


def word_count(text):
    """Sahte sayaç: her boşluksuz kelime bir token."""
    return len(re.findall(r"\S+", text))


def c2(chunk_size=10, overlap=0.0, **kw):
    kw.setdefault("count_tokens", word_count)
    return get_chunker("C2", chunk_size=chunk_size, overlap=overlap, **kw)


def doc(text):
    return Document(doc_id="d1", text=text, category="duz")


def sentence(n, tag):
    """n kelimelik cümle; büyük harfle başlar ki cümle bölücü önceki cümleyi bitmiş saysın."""
    words = [f"{tag}{i}" for i in range(n - 1)] + [f"{tag}son."]
    return " ".join([words[0].capitalize(), *words[1:]])


def test_kayitli_ve_ortak_overlap_hesabi():
    chunker = c2(chunk_size=512, overlap=0.1)
    assert isinstance(chunker, RecursiveChunker)
    assert chunker.name == "C2"
    assert chunker.overlap_tokens == 51


@pytest.mark.parametrize("text", ["", "  \n\n\t "])
def test_bos_belge_bos_liste(text):
    assert c2().chunk(doc(text)) == []


def test_kisa_belge_tek_parca():
    d = doc("Madde 1 - Amaç.\n\nBu yönetmelik kayıt esaslarını düzenler.\n")
    chunks = c2(chunk_size=512).chunk(d)
    assert [c.text for c in chunks] == [d.text]
    assert chunks[0].metadata["split_level"] == "document"


def test_kucuk_paragraflar_birlesir_sigan_paragraf_bolunmez():
    paras = [sentence(4, "a"), sentence(4, "b"), sentence(6, "c"), sentence(3, "d")]
    d = doc("\n\n".join(paras))
    chunks = c2(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    # 4+4 sığar, +6 sığmaz; 6+3 sığar
    assert [c.text.strip() for c in chunks] == ["\n\n".join(paras[:2]), "\n\n".join(paras[2:])]
    assert "".join(c.text for c in chunks) == d.text


def test_uzun_paragraf_cumlelerden_bolunur_komsu_paragrafla_karismaz():
    long_para = " ".join(sentence(4, t) for t in "xyzw")  # 16 kelime, 4 cümle
    d = doc(sentence(3, "a") + "\n\n" + long_para + "\n\n" + sentence(3, "b"))
    chunks = c2(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    texts = [c.text.strip() for c in chunks]
    # Kısa paragraflar uzun paragrafın cümleleriyle aynı parçaya girmiyor
    assert texts[0] == sentence(3, "a")
    assert texts[-1] == sentence(3, "b")
    assert texts[1:-1] == [sentence(4, "x") + " " + sentence(4, "y"), sentence(4, "z") + " " + sentence(4, "w")]
    assert [c.metadata["split_level"] for c in chunks] == ["paragraph", "sentence", "sentence", "paragraph"]


def test_uzun_cumle_kelimeden_bolunur_hicbir_parca_sinira_asmaz():
    d = doc(sentence(25, "k"))
    chunks = c2(chunk_size=10).chunk(d)
    check_chunks(d, chunks)
    assert [word_count(c.text) for c in chunks] == [10, 10, 5]
    assert {c.metadata["split_level"] for c in chunks} == {"word"}
    assert "".join(c.text for c in chunks) == d.text


def test_bosluksuz_dizgi_karakterden_bolunur():
    def every_5_chars(text):  # URL gibi boşluksuz dizgide 5 karakter = 1 token
        return (len(text.strip()) + 4) // 5

    d = doc("a" * 120)
    chunks = c2(chunk_size=10, count_tokens=every_5_chars).chunk(d)
    check_chunks(d, chunks)
    assert [len(c.text) for c in chunks] == [50, 50, 20]
    assert {c.metadata["split_level"] for c in chunks} == {"char"}


def test_karakter_bile_sigmazsa_acik_hata():
    with pytest.raises(ValueError, match="chunk_size artırılmalı"):
        c2(chunk_size=1, count_tokens=lambda t: 2 * len(t.strip())).chunk(doc("ab"))


@pytest.mark.parametrize("size", [8, 32, 128])
@pytest.mark.parametrize("overlap", [0.0, 0.1, 0.2])
def test_sinir_asilmaz_overlap_butceyi_gecmez(size, overlap):
    paras = [" ".join(sentence(3 + (i * j) % 9, f"p{i}s{j}") for j in range(1 + i % 5)) for i in range(40)]
    d = doc("\n\n".join(paras))
    chunker = c2(chunk_size=size, overlap=overlap)
    chunks = chunker.chunk(d)
    check_chunks(d, chunks)
    assert all(word_count(c.text) <= size for c in chunks)
    assert all(c.metadata["token_count"] == word_count(c.text) for c in chunks)
    assert all(c.metadata["overlap_token_count"] <= chunker.overlap_tokens for c in chunks)
    assert chunks[0].start_char == 0 and chunks[-1].end_char == len(d.text)
    # Yeni metin (overlap hariç) belgeyi boşluksuz örter
    bases = [(c.metadata["base_start_char"], c.end_char) for c in chunks]
    assert bases[0][0] == 0
    assert all(a[1] == b[0] for a, b in zip(bases, bases[1:]))
    if overlap == 0.0:
        assert "".join(c.text for c in chunks) == d.text
    elif size >= 32:  # chunk_size=8, overlap=0.1 -> bütçe int(0.8) = 0 token
        assert any(c.metadata["overlap_token_count"] > 0 for c in chunks)


def test_overlap_onceki_parcanin_son_birimlerini_tekrarlar():
    d = doc("\n\n".join(sentence(2, f"p{i}") for i in range(12)))
    chunks = c2(chunk_size=10, overlap=0.2).chunk(d)  # bütçe 2 kelime = 1 paragraf
    check_chunks(d, chunks)
    for a, b in zip(chunks, chunks[1:]):
        repeated = d.text[b.start_char:b.metadata["base_start_char"]]
        assert repeated.strip() and a.text.endswith(repeated)
        assert b.metadata["overlap_token_count"] == 2
        assert b.start_char > a.start_char


def test_turkce_karakterlerde_konum_dogru():
    d = doc("İşçi ğüşıöç İSTANBUL. Çağrı Öğrenci şube ılık.\n\n" * 6)
    chunks = c2(chunk_size=7, overlap=0.2).chunk(d)
    check_chunks(d, chunks)
    assert all(c.text.strip() for c in chunks)
