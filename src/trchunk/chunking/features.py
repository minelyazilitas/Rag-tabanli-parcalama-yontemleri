"""C6'nın indekslemeden önce kullanacağı belge ve konu geçişi özellikleri."""

from __future__ import annotations

import math
from collections.abc import Callable
from functools import lru_cache

from trchunk.config import load_config
from trchunk.core import Document
from trchunk.text.sentences import split_sentences
from trchunk.text.similarity import PassageEmbedder, sentence_similarities
from trchunk.text.statistics import document_statistics
from trchunk.text.tokens import count_tokens as shared_count_tokens


@lru_cache(maxsize=1)
def _default_embedder() -> PassageEmbedder:
    # İçe aktarma tembeldir: chunking modülü yüklenirken retrieval bağımlılığı
    # oluşmaz. Aynı süreçte model ve ortak disk önbelleği belgeler arasında paylaşılır.
    from trchunk.retrieval import Embedder

    return Embedder.from_config(load_config())


def extract_features(
    doc: Document,
    *,
    embedder: PassageEmbedder | None = None,
    count_tokens: Callable[[str], int] = shared_count_tokens,
    similarity_threshold: float | None = None,
    window_size: int | None = None,
    include_semantic: bool = True,
) -> dict[str, str | int | float | bool | None]:
    """Yapı, uzunluk, tablo ve konu geçişi özellikleri; strateji seçmez.

    Geçiş, komşu cümle kosinüsünün eşikten küçük olmasıdır (eşitlik dahil
    değildir); yoğunluk geçiş sayısı / aday cümle sınırı sayısıdır. Boş ve
    tek cümleli belgede yoğunluk 0, ortalama benzerlik 0 ve model çağrısı
    yoktur. Ortalama benzerlik bu belgelerde tanımsızlığı temsil eden bir
    dolgu değeridir; sentence_boundary_count ile birlikte kullanılmalıdır.
    Modeli ve önbelleğini kontrol etmek isteyen çağıran ortak Embedder'ını
    verir. Verilmezse süreç boyunca aynı varsayılan Embedder paylaşılır.
    include_semantic=False ise model çağrılmaz; ölçülmeyen geçiş sayısı,
    yoğunluğu ve ortalama benzerlik None döner. Sınır sayısı yine n-1'dir.
    """
    if not isinstance(include_semantic, bool):
        raise ValueError("include_semantic bir boolean olmalı")
    if similarity_threshold is None or window_size is None:
        cfg = load_config()["features"]
        if similarity_threshold is None:
            similarity_threshold = cfg["similarity_threshold"]
        if window_size is None:
            window_size = cfg["window_size"]
    if (
        isinstance(similarity_threshold, bool) or not isinstance(similarity_threshold, (int, float))
        or not math.isfinite(similarity_threshold) or not -1 <= similarity_threshold <= 1
    ):
        raise ValueError("similarity_threshold [-1, 1] aralığında sonlu bir sayı olmalı")
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 1:
        raise ValueError("window_size pozitif bir tam sayı olmalı")

    spans = split_sentences(doc.text) if doc.text.strip() else []
    features = document_statistics(doc, count_tokens=count_tokens, sentence_spans=spans)
    scores: tuple[float, ...] = ()
    if include_semantic and len(spans) > 1:
        profile = sentence_similarities(
            doc, embedder if embedder is not None else _default_embedder(),
            window_size=window_size, sentence_splitter=lambda _: spans,
        )
        scores = profile.similarities
    transitions = sum(score < similarity_threshold for score in scores)
    features.update({
        "sentence_boundary_count": max(0, len(spans) - 1),
        "topic_transition_count": transitions if include_semantic else None,
        "topic_transition_density": (transitions / len(scores) if scores else 0.0) if include_semantic else None,
        "mean_sentence_similarity": (sum(scores) / len(scores) if scores else 0.0) if include_semantic else None,
        "similarity_threshold": float(similarity_threshold),
        "similarity_window_size": window_size,
    })
    return features
