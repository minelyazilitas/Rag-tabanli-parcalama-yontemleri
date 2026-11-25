"""C4/C6 için kaynak konumlarını koruyan komşu cümle benzerlikleri.

Model bu modülde yüklenmez. Çağıran, ortak Embedder nesnesini verir; cümleler
embed_passages üzerinden aynı model, pasaj öneki ve disk önbelleğini kullanır.
window_size=1 bitişik cümleleri, daha büyük değerler sınırın iki tarafındaki
örtüşmeyen cümle gruplarının ortalama birim vektörlerini karşılaştırır.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from trchunk.core import Document
from trchunk.text.sentences import split_sentences

Span = tuple[int, int]


class PassageEmbedder(Protocol):
    def embed_passages(self, texts: Sequence[str]) -> np.ndarray: ...


@dataclass(frozen=True)
class SentenceBoundary:
    """left_index ile left_index+1 arasındaki aday sınır (indeksler sıfırdan)."""

    left_index: int
    left_span: Span
    right_span: Span
    left_window_span: Span
    right_window_span: Span
    similarity: float

    @property
    def boundary_char(self) -> int:
        """Soldaki ayırıcı boşluklardan sonra yeni cümlenin kaynak başlangıcı."""
        return self.right_span[0]


@dataclass(frozen=True)
class SentenceSimilarityProfile:
    doc_id: str
    sentence_spans: tuple[Span, ...]
    boundaries: tuple[SentenceBoundary, ...]
    window_size: int

    @property
    def similarities(self) -> tuple[float, ...]:
        return tuple(boundary.similarity for boundary in self.boundaries)


def _sentence_spans(text: str, splitter: Callable[[str], Sequence[Span]]) -> tuple[Span, ...]:
    spans = []
    cursor = 0
    for span in splitter(text):
        try:
            start, end = span
        except (TypeError, ValueError) as exc:
            raise ValueError("sentence_splitter (start, end) çiftleri döndürmeli") from exc
        if (
            isinstance(start, bool) or isinstance(end, bool)
            or not isinstance(start, int) or not isinstance(end, int)
            or start != cursor or not start < end <= len(text) or not text[start:end].strip()
        ):
            raise ValueError("sentence_splitter boş olmayan, bitişik ve sıralı kaynak aralıkları döndürmeli")
        spans.append((start, end))
        cursor = end
    if cursor != len(text):
        raise ValueError("sentence_splitter kaynak metnin tamamını kapsamalı")
    return tuple(spans)


def _unit_vectors(vectors: np.ndarray, *, name: str) -> np.ndarray:
    if not np.isfinite(vectors).all():
        raise ValueError(f"{name}: embedding vektörleri sonlu olmalı")
    # Önce ölçeklemek çok büyük/küçük sonlu vektörlerde norm taşmasını önler.
    scales = np.max(np.abs(vectors), axis=1, keepdims=True)
    if (scales == 0).any():
        raise ValueError(f"{name}: sıfır vektörün kosinüs benzerliği tanımsız")
    scaled = vectors / scales
    return scaled / np.linalg.norm(scaled, axis=1, keepdims=True)


def sentence_similarities(
    doc: Document,
    embedder: PassageEmbedder,
    *,
    window_size: int = 1,
    sentence_splitter: Callable[[str], Sequence[Span]] = split_sentences,
) -> SentenceSimilarityProfile:
    """n cümle için n-1 sınırın kosinüs benzerliğini ve kaynak aralıklarını ver.

    Düşük benzerlik olası konu geçişidir; burada eşik seçilmez, chunk üretilmez.
    Her cümle yalnız bir kez embed_passages girdisine girer. Embedding girdisinin
    kenar boşlukları atılır; sentence_spans verilen doc.text üzerinde aynen kalır.
    Pencereler belge kenarlarında kısalır ve sınırın üzerinden karşıya geçmez.
    Boş/beyaz alanlı ve tek cümleli belgelerde model çağrılmaz. Hatalı/sonlu
    olmayan veya sıfır vektörlerde NaN/skor uydurmak yerine açık hata verilir.
    """
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 1:
        raise ValueError("window_size pozitif bir tam sayı olmalı")
    if not doc.text.strip():
        return SentenceSimilarityProfile(doc.doc_id, (), (), window_size)
    spans = _sentence_spans(doc.text, sentence_splitter)
    n = len(spans)
    if n < 2:
        return SentenceSimilarityProfile(doc.doc_id, spans, (), window_size)

    raw = np.asarray(embedder.embed_passages([doc.text[start:end].strip() for start, end in spans]))
    if raw.ndim != 2 or raw.shape[0] != n or raw.shape[1] == 0 or raw.dtype.kind not in "fiu":
        raise ValueError("embed_passages her cümle için aynı boyutlu, sayısal bir vektör döndürmeli: (n, dim)")
    vectors = _unit_vectors(raw.astype(np.float64), name="cümle")
    indices = np.arange(n - 1)
    left_starts = np.maximum(0, indices - min(window_size, n) + 1)
    right_ends = np.minimum(n, indices + 1 + min(window_size, n))
    if window_size == 1:
        left, right = vectors[:-1], vectors[1:]
    else:
        # Kümülatif toplamla pencere başına yeniden embedding veya O(window_size)
        # toplama yapılmaz. Toplamlar ortalamalarla aynı kosinüsü verir.
        prefix = np.vstack((np.zeros((1, vectors.shape[1])), np.cumsum(vectors, axis=0)))
        left = _unit_vectors(prefix[indices + 1] - prefix[left_starts], name="sol pencere")
        right = _unit_vectors(prefix[right_ends] - prefix[indices + 1], name="sağ pencere")
    scores = np.clip(np.einsum("ij,ij->i", left, right), -1.0, 1.0)
    boundaries = tuple(
        SentenceBoundary(
            left_index=i, left_span=spans[i], right_span=spans[i + 1],
            left_window_span=(spans[int(left_starts[i])][0], spans[i][1]),
            right_window_span=(spans[i + 1][0], spans[int(right_ends[i]) - 1][1]),
            similarity=float(score),
        )
        for i, score in enumerate(scores)
    )
    return SentenceSimilarityProfile(doc.doc_id, spans, boundaries, window_size)
