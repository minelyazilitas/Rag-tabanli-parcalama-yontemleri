import json
import re

import numpy as np
import pytest

from trchunk.chunking import get_chunker
from trchunk.core import Chunk, Document
from trchunk.retrieval import ChunkIndex, Embedder, EmbeddingCache

VOCAB = ["kayıt", "mezuniyet", "staj", "ücret", "sınav"]


class KeywordModel:
    """Sahte model: vektör = metindeki anahtar kelime sayıları (+ küçük sabit), normalize."""

    def __init__(self):
        self.calls = 0

    def encode(self, texts, **kwargs):
        self.calls += 1
        out = []
        for t in texts:
            v = np.array([t.lower().count(w) for w in VOCAB], dtype=np.float64) + 0.01
            out.append(v / np.linalg.norm(v))
        return np.array(out, dtype=np.float32)


def embedder(tmp_path=None, model=None, **kw):
    cache = EmbeddingCache(tmp_path / "emb.sqlite") if tmp_path is not None else None
    return Embedder("BAAI/bge-m3", "rev1", device="cpu", cache=cache, model=model or KeywordModel(), **kw)


def chunk(doc_id, i, text):
    return Chunk(doc_id=doc_id, chunk_id=f"{doc_id}_{i}", text=text, start_char=i * 100, end_char=i * 100 + len(text),
                 metadata={"method": "test"})


CHUNKS = [
    chunk("a", 0, "Kayıt işlemleri ve kayıt yenileme."),
    chunk("a", 1, "Mezuniyet şartları: mezuniyet için 240 AKTS."),
    chunk("a", 2, "Staj süresi yirmi iş günüdür."),
    chunk("b", 0, "Ücret iadesi ve ücret muafiyeti."),
    chunk("b", 1, "Mezuniyet töreni haziranda."),
    chunk("b", 2, "Sınav sonuçları ve sınav itirazı."),
]


def test_tek_cagriyla_indekslenir_ve_konumlu_sonuc_doner():
    index = ChunkIndex.build(CHUNKS, embedder())
    hits = index.search("mezuniyet şartı", k=3)
    assert [h.rank for h in hits] == [1, 2, 3]
    assert {h.chunk.chunk_id for h in hits[:2]} == {"a_1", "b_1"}
    assert hits[0].score >= hits[1].score >= hits[2].score
    assert hits[0].score == pytest.approx(1.0, abs=1e-3)  # kosinüs
    assert (hits[0].chunk.start_char, hits[0].chunk.end_char) in {(100, 100 + len(CHUNKS[1].text)), (100, 100 + len(CHUNKS[4].text))}


@pytest.mark.parametrize("k", [3, 5, 10])
def test_k_degerleri_ve_k_adaydan_fazlaysa_kisa_liste(k):
    hits = ChunkIndex.build(CHUNKS, embedder()).search("staj", k=k)
    assert len(hits) == min(k, len(CHUNKS))
    assert hits[0].chunk.chunk_id == "a_2"
    assert len({h.chunk.chunk_id for h in hits}) == len(hits)


def test_belge_kapsamli_arama_yalniz_o_belgeden_doner():
    index = ChunkIndex.build(CHUNKS, embedder())
    hits = index.search("mezuniyet", k=10, doc_id="b")
    assert [h.chunk.doc_id for h in hits] == ["b", "b", "b"]
    assert hits[0].chunk.chunk_id == "b_1"
    with pytest.raises(KeyError):
        index.search("mezuniyet", doc_id="yok")


def test_toplu_arama_tekli_aramayla_ayni():
    index = ChunkIndex.build(CHUNKS, embedder())
    queries = ["kayıt", "ücret iadesi", "sınav itirazı"]
    many = index.search_many(queries, k=2)
    for q, hits in zip(queries, many):
        assert [(h.chunk.chunk_id, h.score) for h in hits] == [(h.chunk.chunk_id, h.score) for h in index.search(q, k=2)]


def test_istatistikler_maliyet_tablosu_icin(tmp_path):
    emb = embedder(tmp_path)
    index = ChunkIndex.build(CHUNKS, emb)
    s = index.stats
    assert (s.n_chunks, s.dim) == (6, len(VOCAB))
    assert s.index_bytes >= 6 * len(VOCAB) * 4  # en az ham float32 vektörler
    assert s.embed_seconds >= 0 and s.index_seconds >= 0 and s.build_seconds == s.embed_seconds + s.index_seconds
    assert (s.embedded_computed, s.embedded_from_cache) == (6, 0)
    # Aynı parçalar ikinci kez: embedding önbellekten gelir
    again = ChunkIndex.build(CHUNKS, emb).stats
    assert (again.embedded_computed, again.embedded_from_cache) == (0, 6)
    emb.cache.close()


def test_kaydet_yukle_ayni_sonuc(tmp_path):
    emb = embedder()
    index = ChunkIndex.build(CHUNKS, emb)
    size = index.save(tmp_path / "idx")
    assert size == sum(p.stat().st_size for p in (tmp_path / "idx").iterdir())
    meta = json.loads((tmp_path / "idx" / "meta.json").read_text(encoding="utf-8"))
    assert meta["model"]["name"] == "BAAI/bge-m3" and meta["stats"]["n_chunks"] == 6

    loaded = ChunkIndex.load(tmp_path / "idx", emb)
    assert loaded.chunks == CHUNKS  # metin, konum ve metadata korunur
    assert loaded.stats == index.stats  # oluşturma ölçümleri, yükleme süresi değil
    for q in ["kayıt", "mezuniyet", "staj"]:
        assert [(h.chunk.chunk_id, round(h.score, 6)) for h in loaded.search(q, k=6)] == \
               [(h.chunk.chunk_id, round(h.score, 6)) for h in index.search(q, k=6)]


def test_turkce_karakterli_klasore_kaydedilir(tmp_path):
    index = ChunkIndex.build(CHUNKS, embedder())
    index.save(tmp_path / "İndeks_ğüşıöç")
    assert len(ChunkIndex.load(tmp_path / "İndeks_ğüşıöç", embedder())) == 6


def test_farkli_modelin_indeksi_yuklenmez(tmp_path):
    ChunkIndex.build(CHUNKS, embedder()).save(tmp_path / "idx")
    with pytest.raises(ValueError, match="embedding uzay"):
        ChunkIndex.load(tmp_path / "idx", Embedder("baska/model", "r", device="cpu", model=KeywordModel()))
    # Embedder'sız yüklenen indeks sorgu metniyle aranamaz ama vektörle aranabilir
    bare = ChunkIndex.load(tmp_path / "idx")
    with pytest.raises(ValueError, match="Embedder"):
        bare.search("kayıt")
    vec = KeywordModel().encode(["kayıt"])
    assert bare.search_vectors(vec, k=1)[0][0].chunk.chunk_id == "a_0"


def test_gecersiz_girdiler():
    with pytest.raises(ValueError):
        ChunkIndex.build([], embedder())
    with pytest.raises(ValueError, match="benzersiz"):
        ChunkIndex.build([CHUNKS[0], CHUNKS[0]], embedder())
    index = ChunkIndex.build(CHUNKS, embedder())
    for k in (0, -1, 2.5, True):
        with pytest.raises(ValueError):
            index.search("kayıt", k=k)


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
def test_parcalayici_ciktisi_dogrudan_indekslenir(method):
    def words(t):
        return len(t.split())

    def word_offsets(t):
        return [(m.start(), m.end()) for m in re.finditer(r"\S+", t)]

    kw = {"token_offsets": word_offsets} if method == "C1" else {}
    text = "Kayıt işlemleri eylülde yapılır. Staj zorunludur.\n\nMezuniyet için 240 AKTS gerekir. Ücret iadesi yapılmaz."
    doc = Document("d1", text)
    chunks = get_chunker(method, chunk_size=6, overlap=0.0, count_tokens=words, **kw).chunk(doc)
    hits = ChunkIndex.build(chunks, embedder()).search("mezuniyet", k=3)
    assert "Mezuniyet" in hits[0].chunk.text
    assert text[hits[0].chunk.start_char:hits[0].chunk.end_char] == hits[0].chunk.text


# --- #135: eşit skor sıralaması ve sonlu değer doğrulaması ---------------------------------

def tied_index(n=6, docs=("a", "b")):
    """Bütün vektörleri aynı: her sorguda bütün skorlar eşit."""
    chunks = [chunk(docs[i % len(docs)], i, f"aynı metin {i}") for i in range(n)]
    vectors = np.tile(np.array([[1.0, 0.0]], dtype=np.float32), (n, 1))
    return ChunkIndex(chunks, vectors), chunks


QUERY = np.array([[1.0, 0.0]], dtype=np.float32)


def ids(hits):
    return [h.chunk.chunk_id for h in hits]


def test_esit_skorlarda_eklenme_sirasi_ve_k_dan_bagimsiz_onek():
    index, chunks = tied_index()
    full = ids(index.search_vectors(QUERY, k=6)[0])
    assert full == [c.chunk_id for c in chunks]  # önce eklenen önce
    for k in (1, 3, 5, 10):
        assert ids(index.search_vectors(QUERY, k=k)[0]) == full[:k]


def test_esit_skorlarda_belge_filtresi_ayni_kural():
    index, chunks = tied_index()
    in_b = [c.chunk_id for c in chunks if c.doc_id == "b"]
    for k in (1, 2, 3, 10):
        assert ids(index.search_vectors(QUERY, k=k, doc_id="b")[0]) == in_b[:k]


def test_esit_skorlarda_kaydet_yukle_ayni_sira(tmp_path):
    index, _ = tied_index()
    index.save(tmp_path / "idx")
    loaded = ChunkIndex.load(tmp_path / "idx")
    for k in (3, 5, 10):
        assert ids(loaded.search_vectors(QUERY, k=k)[0]) == ids(index.search_vectors(QUERY, k=k)[0])
        assert ids(loaded.search_vectors(QUERY, k=k, doc_id="a")[0]) == ids(index.search_vectors(QUERY, k=k, doc_id="a")[0])


def test_k_3_5_10_ortak_onek_gercek_skorlarla():
    index = ChunkIndex.build(CHUNKS, embedder())
    for q in ["kayıt", "mezuniyet şartı", "staj", "ücret sınav"]:
        top10 = [(h.chunk.chunk_id, h.score) for h in index.search(q, k=10)]
        for k in (3, 5):
            assert [(h.chunk.chunk_id, h.score) for h in index.search(q, k=k)] == top10[:k]


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_sonlu_olmayan_indeks_vektoru_reddedilir(bad):
    vectors = np.ones((3, 2), dtype=np.float32)
    vectors[1, 0] = bad
    with pytest.raises(ValueError, match="NaN/Inf"):
        ChunkIndex(CHUNKS[:3], vectors)


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_build_bozuk_embeddingi_reddeder(bad):
    class BrokenModel(KeywordModel):
        def encode(self, texts, **kwargs):
            out = super().encode(texts, **kwargs)
            out[0, 0] = bad
            return out

    with pytest.raises(ValueError, match="NaN/Inf"):
        ChunkIndex.build(CHUNKS, embedder(model=BrokenModel()))


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_sonlu_olmayan_sorgu_reddedilir(bad):
    index = ChunkIndex.build(CHUNKS, embedder())
    q = KeywordModel().encode(["kayıt"])
    q[0, 2] = bad
    with pytest.raises(ValueError, match="NaN/Inf"):
        index.search_vectors(q, k=3)
    with pytest.raises(ValueError, match="NaN/Inf"):
        index.search_vectors(q, k=3, doc_id="a")
