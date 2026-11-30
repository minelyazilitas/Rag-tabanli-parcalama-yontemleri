import hashlib

import numpy as np
import pytest

from trchunk.config import apply_overrides, load_config
from trchunk.core import Chunk
from trchunk.retrieval import Embedder, EmbeddingCache

DIM = 4


class FakeModel:
    """Metnin hash'inden deterministik, normalize vektör üretir; kaç metin kodlandığını sayar."""

    def __init__(self):
        self.encoded: list[str] = []
        self.kwargs: list[dict] = []

    def encode(self, texts, **kwargs):
        self.encoded.extend(texts)
        self.kwargs.append(kwargs)
        out = []
        for t in texts:
            raw = np.frombuffer(hashlib.sha256(t.encode("utf-8")).digest()[: DIM * 4], dtype=np.uint32)
            v = raw.astype(np.float64) + 1.0
            out.append(v / np.linalg.norm(v))
        return np.array(out, dtype=np.float32)


@pytest.fixture
def cache(tmp_path):
    c = EmbeddingCache(tmp_path / "emb.sqlite")
    yield c
    c.close()


def make_embedder(cache, model=None, **kw):
    kw.setdefault("device", "cpu")
    return Embedder("BAAI/bge-m3", "rev1", cache=cache, model=model or FakeModel(), **kw)


def chunk(text, i=0, **meta):
    return Chunk(doc_id="d", chunk_id=f"d_{i}", text=text, start_char=0, end_char=len(text), metadata=meta)


TEXTS = ["Madde 1 - Amaç.", "Öğrenci işleri daire başkanlığı.", "İkinci paragraf."]


def test_ikinci_calistirmada_hicbir_sey_yeniden_hesaplanmaz(tmp_path):
    path = tmp_path / "emb.sqlite"
    first = make_embedder(EmbeddingCache(path))
    v1 = first.embed_passages(TEXTS)
    assert first.last_stats.computed == 3 and first.last_stats.from_cache == 0
    first.cache.close()

    # Yeni süreç gibi: yeni önbellek bağlantısı, yeni model
    model = FakeModel()
    second = make_embedder(EmbeddingCache(path), model=model)
    v2 = second.embed_passages(TEXTS)
    assert model.encoded == []
    assert second.last_stats.computed == 0 and second.last_stats.from_cache == 3
    np.testing.assert_array_equal(v1, v2)
    second.cache.close()


def test_sadece_yeni_metinler_hesaplanir_ve_sira_korunur(cache):
    model = FakeModel()
    emb = make_embedder(cache, model=model)
    emb.embed_passages(TEXTS[:2])
    model.encoded.clear()

    vecs = emb.embed_passages([TEXTS[2], TEXTS[0], TEXTS[2]])
    assert model.encoded == [TEXTS[2]]  # tekrar eden metin de bir kez
    assert emb.last_stats.computed == 1 and emb.last_stats.from_cache == 1
    np.testing.assert_array_equal(vecs[0], vecs[2])
    np.testing.assert_array_equal(vecs[1], FakeModel().encode([TEXTS[0]])[0])


def test_vektorler_normalize_ve_float32(cache):
    model = FakeModel()
    vecs = make_embedder(cache, model=model, batch_size=16).embed_passages(TEXTS)
    assert vecs.shape == (3, DIM) and vecs.dtype == np.float32
    np.testing.assert_allclose(np.linalg.norm(vecs, axis=1), 1.0, rtol=1e-6)
    assert model.kwargs[0]["normalize_embeddings"] is True
    assert model.kwargs[0]["batch_size"] == 16


def test_anahtar_model_ve_surume_bagli(cache):
    a = make_embedder(cache)
    b = Embedder("baska/model", "rev1", cache=cache, model=FakeModel(), device="cpu")
    c = Embedder("BAAI/bge-m3", "rev2", cache=cache, model=FakeModel(), device="cpu")
    d = make_embedder(cache, max_seq_length=512)
    keys = {e.cache_key("aynı metin") for e in (a, b, c, d)}
    assert len(keys) == 4

    a.embed_passages(["aynı metin"])
    b.embed_passages(["aynı metin"])
    assert b.last_stats.computed == 1  # başka model önbellekteki vektörü kullanmaz


def test_sorgu_ve_pasaj_onekleri(cache):
    model = FakeModel()
    emb = make_embedder(cache, model=model, query_prefix="query: ", passage_prefix="passage: ")
    emb.embed_queries(["soru"])
    emb.embed_passages(["soru"])
    assert model.encoded == ["query: soru", "passage: soru"]
    assert emb.last_stats.computed == 1  # önek farklıysa anahtar da farklı


def test_oneksiz_sorgu_ile_ayni_metinli_pasaj_ayni_vektor(cache):
    # BGE-M3 önek istemez; sorgu ve pasaj aynı fonksiyondan geçer
    emb = make_embedder(cache)
    q = emb.embed_queries(["Kapsam nedir?"])
    p = emb.embed_passages(["Kapsam nedir?"])
    assert emb.last_stats.from_cache == 1
    np.testing.assert_array_equal(q, p)


def test_chunklarda_embedding_text_kullanilir(cache):
    model = FakeModel()
    emb = make_embedder(cache, model=model)
    emb.embed_chunks([chunk("Amaç."), chunk("Kapsam.", 1, embedding_text="MADDE 2 Kapsam.")])
    assert model.encoded == ["Amaç.", "MADDE 2 Kapsam."]


def test_bos_liste(cache):
    model = FakeModel()
    emb = make_embedder(cache, model=model)
    assert emb.embed_passages([]).shape[0] == 0
    assert model.encoded == []


def test_onbelleksiz_de_calisir():
    emb = Embedder("m", model=FakeModel(), device="cpu")
    assert emb.embed_passages(TEXTS).shape == (3, DIM)


def test_onbellek_cok_sayida_anahtari_okur(cache):
    items = [(f"k{i}", np.full(DIM, i, dtype=np.float32)) for i in range(1200)]
    cache.put_many(items)
    got = cache.get_many(k for k, _ in items)
    assert len(got) == 1200 == len(cache)
    np.testing.assert_array_equal(got["k1199"], items[1199][1])


def test_ayarlardan_kurulum(tmp_path):
    cfg = apply_overrides(load_config(), [f"paths.cache_dir={tmp_path.as_posix()}", "embedding.device=cpu", "embedding.batch_size=4"])
    emb = Embedder.from_config(cfg, model=FakeModel())
    assert emb.model_name == "BAAI/bge-m3" and emb.revision
    assert emb.device == "cpu" and emb.batch_size == 4 and emb.max_seq_length == 1536
    assert emb.cache.path == tmp_path / "embeddings.sqlite"
    emb.embed_passages(["x"])
    assert len(emb.cache) == 1
    emb.cache.close()


def test_gecersiz_batch_size():
    with pytest.raises(ValueError):
        Embedder("m", batch_size=0, device="cpu")
