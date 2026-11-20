import pytest

from trchunk.chunking import BaseChunker, available_chunkers, check_chunks, get_chunker, register
from trchunk.core import Chunk, Document

TEXT = "Madde 1 - Bu yönetmeliğin amacı öğrencilerin haklarını düzenlemektir.\n\nMadde 2 - Kapsam."


def make_doc(text=TEXT):
    return Document(doc_id="doc1", text=text, category="yapisal")


def test_dummy_tum_belgeyi_tek_parca_yapar():
    doc = make_doc()
    chunks = get_chunker("dummy").chunk(doc)
    assert len(chunks) == 1
    c = chunks[0]
    assert doc.text[c.start_char:c.end_char] == c.text
    assert c.text == doc.text
    assert c.metadata["method"] == "dummy"
    check_chunks(doc, chunks)


def test_bos_belge_bos_liste_doner():
    assert get_chunker("dummy").chunk(make_doc("")) == []


def test_turkce_karakterlerde_konum_dogru():
    # İ, ş, ğ gibi harfler konumları kaydırmamalı
    doc = make_doc("İşçi ğüşıöç İSTANBUL")
    c = get_chunker("dummy").chunk(doc)[0]
    assert doc.text[c.start_char:c.end_char] == c.text


def test_isim_buyuk_kucuk_harfe_duyarsiz_ve_ayarlar_geciyor():
    chunker = get_chunker("DUMMY", chunk_size=256, overlap=0.2)
    assert chunker.chunk_size == 256
    assert chunker.overlap == 0.2


def test_bilinmeyen_yontem_hata_verir():
    with pytest.raises(ValueError, match="Kayıtlı yöntemler"):
        get_chunker("C99")


def test_gecersiz_ayarlar_hata_verir():
    with pytest.raises(ValueError):
        get_chunker("dummy", chunk_size=0)
    with pytest.raises(ValueError):
        get_chunker("dummy", overlap=1.5)


def test_chunk_konumlari_dogrulanir():
    with pytest.raises(ValueError):
        Chunk(doc_id="d", chunk_id="d_0", text="abc", start_char=5, end_char=2)
    with pytest.raises(ValueError):
        Chunk(doc_id="d", chunk_id="d_0", text="abc", start_char=0, end_char=10)


def test_check_chunks_uyusmayan_metni_yakalar():
    doc = make_doc()
    bad = Chunk(doc_id="doc1", chunk_id="x", text="Madde 9", start_char=0, end_char=7)
    with pytest.raises(AssertionError):
        check_chunks(doc, [bad])


def test_yeni_yontem_kaydedilebilir():
    @register("test_yarim")
    class HalfChunker(BaseChunker):
        def chunk(self, doc):
            mid = len(doc.text) // 2
            return [self.make_chunk(doc, 0, 0, mid), self.make_chunk(doc, 1, mid, len(doc.text))]

    assert "test_yarim" in available_chunkers()
    doc = make_doc()
    chunks = get_chunker("test_yarim").chunk(doc)
    check_chunks(doc, chunks)
    assert "".join(c.text for c in chunks) == doc.text

    with pytest.raises(ValueError):
        register("test_yarim")(HalfChunker)


def test_core_baska_modul_import_etmez():
    import ast
    from pathlib import Path

    import trchunk.core

    core_dir = Path(trchunk.core.__file__).parent
    for path in core_dir.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("trchunk"):
                assert node.module.startswith("trchunk.core"), f"{path.name}: {node.module}"
