"""Chunk ve sorgu embedding'leri; sonuçlar diskte önbelleğe alınır.

Önbellek anahtarı = model adı + model sürümü + max_seq_length + modele giren metin (önek dahil).
Aynı chunk metni farklı yöntem/konfigürasyonlarda tekrar gelirse yeniden hesaplanmaz.
Vektörler normalize edilir (kosinüs benzerliği = iç çarpım).

Örnek:
    emb = Embedder.from_config(load_config())
    vecs = emb.embed_chunks(chunks)      # (n, dim) float32
    q = emb.embed_queries(["soru?"])
    emb.last_stats                       # EmbedStats(computed=..., from_cache=...)
"""

from __future__ import annotations

import gc
import hashlib
import json
import sqlite3
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from trchunk.chunking.structure import get_embedding_text
from trchunk.config import PROJECT_ROOT
from trchunk.core import Chunk
from trchunk.retrieval.device import pick_device

CACHE_FILE = "embeddings.sqlite"


class EmbeddingCache:
    """Anahtar -> float32 vektör. Tek bir SQLite dosyası; binlerce küçük dosya oluşturmaz."""

    _BATCH = 500  # SQLite'ın sorgu başına değişken sınırının altında kalmak için

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector BLOB NOT NULL)")
        self._conn.commit()

    def get_many(self, keys: Iterable[str]) -> dict[str, np.ndarray]:
        keys = list(keys)
        found: dict[str, np.ndarray] = {}
        for i in range(0, len(keys), self._BATCH):
            part = keys[i:i + self._BATCH]
            marks = ",".join("?" * len(part))
            for key, blob in self._conn.execute(f"SELECT key, vector FROM embeddings WHERE key IN ({marks})", part):
                found[key] = np.frombuffer(blob, dtype=np.float32).copy()
        return found

    def put_many(self, items: Iterable[tuple[str, np.ndarray]]) -> None:
        rows = [(key, np.asarray(vec, dtype=np.float32).tobytes()) for key, vec in items]
        self._conn.executemany("INSERT OR REPLACE INTO embeddings (key, vector) VALUES (?, ?)", rows)
        self._conn.commit()

    def __len__(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]

    def close(self) -> None:
        self._conn.close()


@dataclass
class EmbedStats:
    """Son çağrıda kaç farklı metin modelle hesaplandı, kaçı önbellekten geldi."""

    computed: int = 0
    from_cache: int = 0


class Embedder:
    def __init__(
        self,
        model_name: str,
        revision: str | None = None,
        *,
        device: str | None = "auto",
        batch_size: int = 8,
        max_seq_length: int | None = None,
        query_prefix: str = "",
        passage_prefix: str = "",
        cache: EmbeddingCache | None = None,
        model: Any = None,
    ):
        if batch_size < 1:
            raise ValueError("batch_size en az 1 olmalı")
        self.model_name = model_name
        self.revision = revision
        self.device = pick_device(device)
        self.batch_size = batch_size
        self.max_seq_length = max_seq_length
        self.query_prefix = query_prefix or ""
        self.passage_prefix = passage_prefix or ""
        self.cache = cache
        self._model = model  # testlerde sahte model verilir; yoksa ilk ihtiyaçta yüklenir
        self.last_stats = EmbedStats()

    @classmethod
    def from_config(cls, cfg: dict, *, cache: EmbeddingCache | None = None, model: Any = None) -> Embedder:
        emb = cfg["embedding"]
        if cache is None:
            cache_dir = Path(cfg["paths"]["cache_dir"])
            if not cache_dir.is_absolute():
                cache_dir = PROJECT_ROOT / cache_dir
            cache = EmbeddingCache(cache_dir / CACHE_FILE)
        return cls(
            emb["model"], emb.get("revision"),
            device=emb.get("device", "auto"), batch_size=emb.get("batch_size", 8),
            max_seq_length=emb.get("max_seq_length"),
            query_prefix=emb.get("query_prefix", ""), passage_prefix=emb.get("passage_prefix", ""),
            cache=cache, model=model,
        )

    @property
    def model(self) -> Any:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name, revision=self.revision, device=self.device)
            if self.max_seq_length:
                self._model.max_seq_length = self.max_seq_length
        return self._model

    def warm_up(self) -> None:
        """Modeli yükler ve bir kez çalıştırır; süre ölçümüne yükleme ve ilk çağrı maliyeti karışmasın."""
        self.model.encode(["ısınma"], batch_size=1, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)

    def unload(self) -> None:
        """Modeli bellekten atar (gerekirse yeniden yüklenir); ekran kartında LLM'e yer açmak için."""
        if self._model is None:
            return
        self._model = None
        if self.device.startswith("cuda"):
            import torch

            gc.collect()
            torch.cuda.empty_cache()

    def cache_key(self, model_input: str) -> str:
        ident = json.dumps([self.model_name, self.revision, self.max_seq_length, model_input], ensure_ascii=False)
        return hashlib.sha256(ident.encode("utf-8")).hexdigest()

    def _embed(self, texts: Sequence[str], prefix: str) -> np.ndarray:
        inputs = [prefix + t for t in texts]
        keys = [self.cache_key(x) for x in inputs]
        unique = dict(zip(keys, inputs))  # aynı metin bir çağrıda iki kez gelirse bir kez hesaplanır

        vectors = self.cache.get_many(unique) if self.cache is not None else {}
        missing = [k for k in unique if k not in vectors]
        if missing:
            encoded = self.model.encode(
                [unique[k] for k in missing], batch_size=self.batch_size, normalize_embeddings=True,
                convert_to_numpy=True, show_progress_bar=False,
            )
            encoded = np.asarray(encoded, dtype=np.float32)
            new = dict(zip(missing, encoded))
            if self.cache is not None:
                self.cache.put_many(new.items())
            vectors.update(new)
        self.last_stats = EmbedStats(computed=len(missing), from_cache=len(unique) - len(missing))

        if not keys:
            return np.zeros((0, 0), dtype=np.float32)
        return np.stack([vectors[k] for k in keys])

    def embed_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed(texts, self.passage_prefix)

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed(texts, self.query_prefix)

    def embed_chunks(self, chunks: Sequence[Chunk]) -> np.ndarray:
        """C5'in başlıklı embedding metni varsa onu, yoksa chunk.text'i kullanır."""
        return self.embed_passages([get_embedding_text(c) for c in chunks])
