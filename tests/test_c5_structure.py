"""C5 sözleşmesi: madde bütünlüğü, gerçek sayaç bütçesi ve kaynak aralıkları."""

import re

import pytest

from trchunk.chunking import available_chunkers, check_chunks, get_chunker
from trchunk.chunking.structure import get_embedding_text
from trchunk.core import Document
from trchunk.text.structure import parse_structure


def word_count(text):
    return len(re.findall(r"\S+", text))


def make_chunker(**kwargs):
    return get_chunker("C5", count_tokens=kwargs.pop("count_tokens", word_count), **kwargs)


def assert_chunks(doc, chunks, size, counter, overlap=0):
    check_chunks(doc, chunks)
    assert all(0 < c.end_char - c.start_char for c in chunks)
    assert all(counter(c.text) <= size and counter(get_embedding_text(c)) <= size for c in chunks)
    assert all(c.metadata["token_count"] == counter(c.text) for c in chunks)
    assert all(c.metadata["embedding_token_count"] == counter(get_embedding_text(c)) for c in chunks)
    coverage = set()
    for chunk in chunks:
        coverage.update(range(chunk.start_char, chunk.end_char))
    assert len(coverage) == len(doc.text)
    if not overlap:
        assert "".join(c.text for c in chunks) == doc.text


@pytest.mark.parametrize("overlap", [0, 0.1, 0.8])
def test_sigan_maddeler_overlap_icin_bile_bolunmez(overlap):
    text = "BİRİNCİ BÖLÜM\n\n" + "".join(
        f"MADDE {i}- Amaç\n(1) İlk fıkra burada açıklanır.\n(2) İkinci fıkra burada açıklanır.\n\n"
        for i in range(1, 7)
    )
    doc = Document("yonetmelik", text)
    articles = [n for n in parse_structure(doc).iter_nodes() if n.kind == "article"]
    size = max(word_count(text[n.start_char:n.end_char]) for n in articles) + 2
    chunks = make_chunker(chunk_size=size, overlap=overlap).chunk(doc)
    assert "C5" in available_chunkers()
    for article in articles:
        assert any(c.start_char <= article.start_char and article.end_char <= c.end_char for c in chunks)
        assert all(not article.start_char < c.start_char < article.end_char for c in chunks)
        assert all(not article.start_char < c.end_char < article.end_char for c in chunks)
    assert_chunks(doc, chunks, size, word_count, overlap)


def test_maddeler_ayni_baslik_altinda_hedefe_kadar_birlestirilir():
    doc = Document("d", "MADDE 1- İlk hüküm.\nMADDE 2- İkinci hüküm.\nMADDE 3- Üçüncü hüküm.")
    chunks = make_chunker(chunk_size=8, overlap=0).chunk(doc)
    assert len(chunks) == 2
    assert "MADDE 1" in chunks[0].text and "MADDE 2" in chunks[0].text
    assert len(chunks[0].metadata["article_spans"]) == 2
    assert all(a["is_complete"] for c in chunks for a in c.metadata["article_spans"])
    assert_chunks(doc, chunks, 8, word_count)


def test_uzun_madde_fikra_sinirlarindan_bolunur():
    doc = Document("uzun", "MADDE 1-\n(1) Bir iki üç dört.\n(2) Beş altı yedi sekiz.\n(3) Dokuz on onbir oniki.")
    chunks = make_chunker(chunk_size=7, overlap=0).chunk(doc)
    assert len(chunks) == 3
    assert "(1)" in chunks[0].text and "(2)" not in chunks[0].text
    assert "(2)" in chunks[1].text and "(3)" in chunks[2].text
    assert any(not a["is_complete"] for c in chunks for a in c.metadata["article_spans"])
    assert_chunks(doc, chunks, 7, word_count)


@pytest.mark.parametrize("size", [7, 20, 256, 512, 1024])
def test_uzun_duz_metin_ve_tek_kelime_kaynagi_kaybetmez(size):
    doc = Document("düz", "  İlk cümle burada. İkinci cümle burada.\n\n" + "ğİşçö" * 230 + "\n  ")
    chunks = make_chunker(chunk_size=size, overlap=0, count_tokens=len).chunk(doc)
    assert_chunks(doc, chunks, size, len)
    assert all(not c.metadata["heading_path"] for c in chunks)


def test_sadece_baslik_metadatada_ise_embedding_girdisi_degismez():
    doc = Document("baslik", "# GENEL\n\n" + "Bir iki üç.\n\n" * 6)
    chunks = make_chunker(chunk_size=8, overlap=0).chunk(doc)
    assert all(c.metadata["heading_path"] == ["# GENEL"] for c in chunks)
    assert all(get_embedding_text(c) == c.text for c in chunks)
    assert_chunks(doc, chunks, 8, word_count)


def test_baslik_embeddinge_eklenir_ama_chunk_text_kaynaktan_kalir():
    doc = Document("baslik", "# GENEL\n\n" + "Bir iki üç.\n\n" * 6)
    chunks = make_chunker(chunk_size=8, overlap=0, include_heading_in_embedding=True).chunk(doc)
    assert len(chunks) > 1
    assert get_embedding_text(chunks[0]).count("# GENEL") == 1
    assert all(get_embedding_text(c).startswith("# GENEL") for c in chunks)
    assert any(get_embedding_text(c) != c.text for c in chunks)
    assert_chunks(doc, chunks, 8, word_count)


def test_ic_ice_basliklar_metadata_yolunda_ve_embedding_butcesinde():
    doc = Document("rapor", "1. GENEL\n\n1.1.Amaç\n\n" + "Kısa açıklama burada.\n\n" * 6)
    chunks = make_chunker(chunk_size=9, overlap=0, include_heading_in_embedding=True).chunk(doc)
    assert any(c.metadata["heading_path"] == ["1. GENEL", "1.1.Amaç"] for c in chunks)
    assert_chunks(doc, chunks, 9, word_count)


def test_overlap_tam_birimler_ile_ve_ilerleyerek_uygulanir():
    doc = Document("duz", "Bir iki.\n\nÜç dört.\n\nBeş altı.\n\nYedi sekiz.\n\nDokuz on.\n\nOnbir oniki.")
    chunks = make_chunker(chunk_size=6, overlap=0.5).chunk(doc)
    assert any(left.end_char > right.start_char for left, right in zip(chunks, chunks[1:]))
    assert all(left.end_char < right.end_char for left, right in zip(chunks, chunks[1:]))
    assert_chunks(doc, chunks, 6, word_count, overlap=0.5)


def test_overlap_baslik_degisimini_gecmez():
    doc = Document("d", "# BİRİNCİ\nBir iki.\n\nÜç dört.\n\n# İKİNCİ\nBeş altı.\n\nYedi sekiz.")
    chunks = make_chunker(chunk_size=6, overlap=0.8).chunk(doc)
    for left, right in zip(chunks, chunks[1:]):
        if left.metadata["heading_path"] != right.metadata["heading_path"]:
            assert left.end_char <= right.start_char
    assert_chunks(doc, chunks, 6, word_count, overlap=0.8)


def test_tablo_ve_crlf_turkce_konumlari_korunur():
    doc = Document("tablo", "BİRİNCİ BÖLÜM\r\nMADDE 1- Tablo\r\nDers | Kredi\r\nTürkçe | 3\r\nİşçi | 2\r\n")
    chunks = make_chunker(chunk_size=7, overlap=0).chunk(doc)
    assert_chunks(doc, chunks, 7, word_count)


@pytest.mark.parametrize("include_heading", [False, True])
def test_pdf_hucreleri_c5_baslik_baglamina_sizmaz(include_heading):
    text = (
        "1. GİRİŞ\nAçıklama.\n\nTablo 1. Puanlar\nPuan Türü\nDeğer\nTYT\n0.836\nSAY\n0.912\n\n"
        "2. SONUÇ\nSon metin."
    )
    doc = Document("pdf-tablo", text)
    chunks = make_chunker(chunk_size=12, overlap=0, include_heading_in_embedding=include_heading).chunk(doc)
    assert_chunks(doc, chunks, 12, word_count)
    assert all(set(c.metadata["heading_path"]) <= {"1. GİRİŞ", "2. SONUÇ"} for c in chunks)


def test_pdf_filigrani_embedding_baslik_butcesini_tuketmez():
    doc = Document("filigran", ("ÖSYM" * 12 + "\n") * 20 + "\n1. GİRİŞ\nAçıklama.")
    chunks = make_chunker(chunk_size=100, overlap=0, include_heading_in_embedding=True, count_tokens=len).chunk(doc)
    assert_chunks(doc, chunks, 100, len)
    assert all(set(c.metadata["heading_path"]) <= {"1. GİRİŞ"} for c in chunks)


@pytest.mark.parametrize("include_heading", [False, True])
def test_sayi_birim_hucreleri_c5_baslik_baglamina_sizmaz(include_heading):
    doc = Document("birimli-hucre", "# GARANTİ\nÜrün A\n2 YIL\n1 SERVİS\n\nÜrün B\n10 YIL\n30 SERVİS\n")
    chunks = make_chunker(chunk_size=8, overlap=0, include_heading_in_embedding=include_heading).chunk(doc)
    assert_chunks(doc, chunks, 8, word_count)
    assert all(c.metadata["heading_path"] == ["# GARANTİ"] for c in chunks)


def test_disaridan_cumle_bolucu_kullanilir_ve_hatasi_reddedilir():
    seen = []

    def splitter(text):
        seen.append(text)
        return [(0, len(text))]

    doc = Document("d", "Bir iki üç dört beş altı yedi sekiz dokuz on.")
    chunks = make_chunker(chunk_size=4, overlap=0, sentence_splitter=splitter).chunk(doc)
    assert seen
    assert_chunks(doc, chunks, 4, word_count)
    with pytest.raises(ValueError, match="sentence_splitter"):
        make_chunker(chunk_size=4, sentence_splitter=lambda text: [(1, len(text))]).chunk(doc)


def test_cok_uzun_baslik_baglaminda_acik_hata_verilir():
    doc = Document("d", "# BU BAŞLIK BÜTÇEYE SIĞMIYOR\n\nİçerik burada.")
    with pytest.raises(ValueError, match="başlık bağlamı"):
        make_chunker(chunk_size=3, include_heading_in_embedding=True).chunk(doc)


@pytest.mark.parametrize("text", ["", " \t\r\n "])
def test_bos_belge_bos_liste_doner(text):
    assert make_chunker().chunk(Document("bos", text)) == []


@pytest.mark.parametrize("bad", [-1, 0.5, True, "5"])
def test_sayacin_gecersiz_sonucu_reddedilir(bad):
    with pytest.raises(ValueError, match="count_tokens"):
        make_chunker(count_tokens=lambda text: bad).chunk(Document("d", "Metin."))


def test_token_sayaci_zorunludur_ve_ayarlar_dogrulanir():
    with pytest.raises(TypeError):
        get_chunker("C5")
    with pytest.raises(TypeError):
        get_chunker("C5", count_tokens=None)
    with pytest.raises(ValueError):
        make_chunker(chunk_size=1.5)


def test_ayni_belge_ve_ayarlarda_ayni_sonuc():
    doc = Document("d", "# GENEL\n\n" + "MADDE 1-\n(1) Açıklama burada.\n" * 5)
    chunker = make_chunker(chunk_size=9, overlap=0.3, include_heading_in_embedding=True)
    assert chunker.chunk(doc) == chunker.chunk(doc)
