"""Mac wheel'lerindeki ayrı OpenMP kopyalarını Torch sürecinden uzak tutar.

macOS'ta FAISS işlemleri kısa ömürlü bir Python sürecinde yürür. İndeksin ikili
biçimi ve arama algoritması değişmez. Diğer platformlarda doğrudan FAISS kullanılır.
"""

from __future__ import annotations

import io
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

import numpy as np


def _call(operation: str, **arrays: np.ndarray) -> dict[str, np.ndarray]:
    payload = io.BytesIO()
    np.savez(payload, **arrays)
    result = subprocess.run(
        [sys.executable, "-m", "trchunk.retrieval._faiss_worker", operation],
        input=payload.getvalue(), capture_output=True, check=False,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"FAISS işlemi başarısız ({result.returncode}): {detail}")
    with np.load(io.BytesIO(result.stdout), allow_pickle=False) as response:
        return {key: response[key] for key in response.files}


@dataclass
class IsolatedIndex:
    raw: np.ndarray
    d: int
    ntotal: int


def build(vectors: np.ndarray) -> Any:
    if sys.platform == "darwin":
        raw = _call("build", vectors=vectors)["raw"]
        return IsolatedIndex(raw, vectors.shape[1], len(vectors))
    import faiss

    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return index


def search(index: Any, vectors: np.ndarray, limit: int, ids: np.ndarray | None = None):
    if isinstance(index, IsolatedIndex):
        arrays = {"raw": index.raw, "vectors": vectors, "limit": np.array(limit)}
        if ids is not None:
            arrays["ids"] = ids
        result = _call("search", **arrays)
        return result["scores"], result["indices"]
    import faiss

    params = None if ids is None else faiss.SearchParameters(sel=faiss.IDSelectorBatch(ids))
    return index.search(vectors, limit, params=params)


def serialize(index: Any) -> np.ndarray:
    if isinstance(index, IsolatedIndex):
        return index.raw
    import faiss

    return faiss.serialize_index(index)


def read_vectors(raw: np.ndarray) -> np.ndarray:
    if sys.platform == "darwin":
        return _call("reconstruct", raw=raw)["vectors"]
    import faiss

    index = faiss.deserialize_index(raw)
    return index.reconstruct_n(0, index.ntotal)
