"""Chunk listesinden FAISS indeksi ve top-k arama.

Herhangi bir parçalayıcının çıktısı tek çağrıyla indekslenir ve sorgulanır:

    index = ChunkIndex.build(chunks, embedder)
    hits = index.search("Mezuniyet için kaç kredi gerekir?", k=10)
    hits[0].chunk, hits[0].score, hits[0].rank      # konum: hits[0].chunk.start_char / end_char
    index.stats                                     # maliyet tablosu: süre, boyut, embedding sayısı
    index.save("results/index/C1-512")              # -> diske yazılan bayt
    index = ChunkIndex.load("results/index/C1-512", embedder)

İndeks türü IndexFlatIP: tam (yaklaşıksız) arama. Embedder vektörleri normalize ettiği için iç
çarpım = kosinüs benzerliği. Korpus birkaç bin parça olduğundan yaklaşık indekse (IVF, HNSW)
gerek yok; yaklaşıklık yöntemler arası farkı gürültüyle karıştırırdı.

Arama kapsamı koşucunun kararıdır (#20): doc_id verilmezse bütün indekste, verilirse yalnız o
belgenin parçalarında aranır. Metrikler (evaluation/retrieval.py) başka belgeden gelen parçaya
kazanım vermez, bu yüzden iki kapsam da doğrudan ölçülebilir.

Eşit skorlar: ikinci sıralama anahtarı parçanın indekse eklenme sırasıdır (önce eklenen önce).
FAISS eşitlerin sırasını k'ya göre değiştirebildiği için adaylar her zaman tam listeden seçilip
(-skor, eklenme sırası) ile sıralanır; böylece top-3, top-10'un ilk üçüyle aynıdır. Aynı metni
taşıyan farklı parçalar önbellekten aynı embedding'i alabildiği için eşitlik gerçek veride de olur.
Korpus birkaç bin parça olduğundan tam aday listesi ucuzdur.

Vektörlerde NaN/Inf kabul edilmez (indeks de sorgu da): sayısal bir model/önbellek arızası sessizce
"bulunamadı" ya da sonsuz skor olarak ölçülmesin diye açık ValueError verilir.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from trchunk.core import Chunk
from trchunk.retrieval.embedding import Embedder

INDEX_FILE = "index.faiss"
CHUNKS_FILE = "chunks.jsonl"
META_FILE = "meta.json"


@dataclass(frozen=True)
class SearchHit:
    chunk: Chunk
    score: float  # kosinüs benzerliği
    rank: int  # 1'den başlar


@dataclass
class IndexStats:
    """Maliyet tablosu (#34) için indeksleme ölçümleri."""

    n_chunks: int
    dim: int
    embed_seconds: float  # chunk embedding süresi (önbellekten gelenler hızlıdır, bkz. embedded_*)
    index_seconds: float  # FAISS'e ekleme süresi
    index_bytes: int  # serileştirilmiş FAISS indeksinin boyutu (vektörler)
    embedded_computed: int  # modelle hesaplanan farklı metin sayısı
    embedded_from_cache: int  # önbellekten gelen farklı metin sayısı

    @property
    def build_seconds(self) -> float:
        return self.embed_seconds + self.index_seconds


class ChunkIndex:
    def __init__(self, chunks: Sequence[Chunk], vectors: np.ndarray, embedder: Embedder | None = None,
                 *, model_info: dict | None = None):
        """Hazır vektörlerden indeks. Embedding'lemek de isteniyorsa ChunkIndex.build kullanılır."""
        import faiss

        chunks = list(chunks)
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        if not chunks:
            raise ValueError("İndekslenecek parça yok")
        if vectors.ndim != 2 or vectors.shape[0] != len(chunks):
            raise ValueError(f"Vektör sayısı ({vectors.shape}) parça sayısıyla ({len(chunks)}) uyuşmuyor")
        _check_finite(vectors, "İndeks")
        ids = [c.chunk_id for c in chunks]
        if len(set(ids)) != len(ids):
            raise ValueError("chunk_id'ler benzersiz olmalı")

        self.chunks = chunks
        self.embedder = embedder
        self.model_info = model_info if model_info is not None else _model_info(embedder)
        start = time.perf_counter()
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        index_seconds = time.perf_counter() - start
        self.stats = IndexStats(
            n_chunks=len(chunks), dim=int(vectors.shape[1]), embed_seconds=0.0, index_seconds=index_seconds,
            index_bytes=int(faiss.serialize_index(self.index).nbytes), embedded_computed=0, embedded_from_cache=0,
        )
        positions: dict[str, list[int]] = {}
        for i, c in enumerate(chunks):
            positions.setdefault(c.doc_id, []).append(i)
        self._by_doc = {d: np.array(ix, dtype=np.int64) for d, ix in positions.items()}

    # Oluşturma ------------------------------------------------------------
    @classmethod
    def build(cls, chunks: Sequence[Chunk], embedder: Embedder) -> ChunkIndex:
        """Parçaları embedding'leyip indeksler. Süre ve boyut index.stats'ta."""
        chunks = list(chunks)
        if not chunks:
            raise ValueError("İndekslenecek parça yok")
        start = time.perf_counter()
        vectors = embedder.embed_chunks(chunks)
        embed_seconds = time.perf_counter() - start
        index = cls(chunks, vectors, embedder)
        index.stats.embed_seconds = embed_seconds
        index.stats.embedded_computed = embedder.last_stats.computed
        index.stats.embedded_from_cache = embedder.last_stats.from_cache
        return index

    def __len__(self) -> int:
        return len(self.chunks)

    # Arama ----------------------------------------------------------------
    def search(self, query: str, k: int = 10, *, doc_id: str | None = None) -> list[SearchHit]:
        return self.search_many([query], k, doc_id=doc_id)[0]

    def search_many(self, queries: Sequence[str], k: int = 10, *, doc_id: str | None = None) -> list[list[SearchHit]]:
        """Sorguları toplu embedding'leyip tek FAISS çağrısıyla arar. k'dan az aday varsa kısa liste döner."""
        if self.embedder is None:
            raise ValueError("Sorgu embedding'i için indeks bir Embedder ile oluşturulmalı ya da yüklenmeli")
        if not queries:
            return []
        return self.search_vectors(self.embedder.embed_queries(list(queries)), k, doc_id=doc_id)

    def search_vectors(self, vectors: np.ndarray, k: int = 10, *, doc_id: str | None = None) -> list[list[SearchHit]]:
        import faiss

        if isinstance(k, bool) or not isinstance(k, int) or k < 1:
            raise ValueError("k pozitif bir tam sayı olmalı")
        vectors = np.ascontiguousarray(np.atleast_2d(vectors), dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != self.index.d:
            raise ValueError(f"Sorgu boyutu {vectors.shape}, indeks boyutu {self.index.d}")
        _check_finite(vectors, "Sorgu")
        params = None
        limit = len(self.chunks)
        if doc_id is not None:
            if doc_id not in self._by_doc:
                raise KeyError(f"İndekste {doc_id} belgesine ait parça yok")
            ids = self._by_doc[doc_id]
            params = faiss.SearchParameters(sel=faiss.IDSelectorBatch(ids))
            limit = len(ids)
        # Tüm adaylar alınır, sonra (-skor, eklenme sırası) ile sıralanıp ilk k seçilir (modül notu)
        scores, idx = self.index.search(vectors, limit, params=params)
        results = []
        for row_s, row_i in zip(scores, idx):
            valid = row_i >= 0
            row_s, row_i = row_s[valid], row_i[valid]
            order = np.lexsort((row_i, -row_s))[:k]
            results.append([
                SearchHit(self.chunks[int(row_i[j])], float(row_s[j]), rank) for rank, j in enumerate(order, start=1)
            ])
        return results

    # Disk -----------------------------------------------------------------
    def save(self, directory: str | Path) -> int:
        """İndeksi, parçaları ve ayarları klasöre yazar; yazılan toplam baytı döndürür.

        FAISS indeksi Python üzerinden yazılır (serialize_index): faiss'in kendi dosya fonksiyonu
        Windows'ta ASCII olmayan yollarda sorun çıkarabiliyor.
        """
        import faiss

        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / INDEX_FILE).write_bytes(faiss.serialize_index(self.index).tobytes())
        with open(directory / CHUNKS_FILE, "w", encoding="utf-8", newline="\n") as f:
            for c in self.chunks:
                f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
        meta = {"model": self.model_info, "stats": asdict(self.stats)}
        (directory / META_FILE).write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        return sum((directory / name).stat().st_size for name in (INDEX_FILE, CHUNKS_FILE, META_FILE))

    @classmethod
    def load(cls, directory: str | Path, embedder: Embedder | None = None) -> ChunkIndex:
        """Kaydedilmiş indeksi yükler. Embedder verilirse indeksi oluşturan modelle aynı olmalı."""
        import faiss

        directory = Path(directory)
        meta = json.loads((directory / META_FILE).read_text(encoding="utf-8"))
        if embedder is not None and _model_info(embedder) != meta["model"]:
            raise ValueError(
                f"İndeks {meta['model']} ile oluşturulmuş, verilen embedder {_model_info(embedder)}; "
                "farklı embedding uzaylarındaki vektörler karşılaştırılamaz"
            )
        with open(directory / CHUNKS_FILE, encoding="utf-8") as f:
            chunks = [Chunk(**json.loads(line)) for line in f if line.strip()]
        raw = np.frombuffer((directory / INDEX_FILE).read_bytes(), dtype=np.uint8)
        stored = faiss.deserialize_index(raw)
        if stored.ntotal != len(chunks):
            raise ValueError(f"İndeksteki vektör sayısı ({stored.ntotal}) parça sayısıyla ({len(chunks)}) uyuşmuyor")
        index = cls(chunks, stored.reconstruct_n(0, stored.ntotal), embedder, model_info=meta["model"])
        index.stats = IndexStats(**meta["stats"])  # ölçümler oluşturulduğu andaki değerler; yükleme süresi değil
        return index


def _check_finite(vectors: np.ndarray, what: str) -> None:
    bad = ~np.isfinite(vectors).all(axis=1)
    if bad.any():
        rows = np.flatnonzero(bad)[:5].tolist()
        raise ValueError(f"{what} vektörlerinde NaN/Inf var (satırlar: {rows}); embedding veya önbellek bozuk olabilir")


def _model_info(embedder: Embedder | None) -> dict:
    if embedder is None:
        return {}
    return {
        "name": embedder.model_name, "revision": embedder.revision, "max_seq_length": embedder.max_seq_length,
        "passage_prefix": embedder.passage_prefix, "query_prefix": embedder.query_prefix,
    }
