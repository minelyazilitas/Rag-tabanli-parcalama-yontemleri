"""Soru ortalamaları için belge düzeyinde yeniden örnekleme ve eşleştirilmiş çıkarım."""

from collections import defaultdict
from collections.abc import Iterable
from itertools import product

import numpy as np


def document_totals(observations: Iterable[tuple[str, float]]) -> tuple[np.ndarray, np.ndarray]:
    """Her belgenin toplamını ve ölçülebilen soru sayısını döndürür."""
    groups = defaultdict(list)
    for document, value in observations:
        groups[document].append(value)
    values = [groups[doc] for doc in sorted(groups)]
    return np.array([sum(items) for items in values]), np.array([len(items) for items in values])


def document_interval(totals: np.ndarray, counts: np.ndarray, samples: int, seed: int) -> tuple[float | None, float | None]:
    """Belgeleri iadeli çeker, her çekimde soru ağırlıklı ortalama hesaplar."""
    n = len(counts)
    if n < 2:
        return None, None
    draws = np.random.default_rng(seed).integers(0, n, size=(samples, n))
    means = totals[draws].sum(axis=1) / counts[draws].sum(axis=1)
    low, high = np.quantile(means, (0.025, 0.975))
    return float(low), float(high)


def paired_pvalue(totals: np.ndarray, samples: int, seed: int) -> float | None:
    """Bir belgedeki bütün eşleşmeler birlikte yer değiştirir (çift yönlü test)."""
    n = len(totals)
    if n < 2:
        return None
    observed = abs(totals.sum())
    if n <= 16:
        signs = np.array(list(product((-1, 1), repeat=n)), dtype=np.int8)
        adjustment = 0
    else:
        signs = 2 * np.random.default_rng(seed).integers(0, 2, size=(samples, n), dtype=np.int8) - 1
        adjustment = 1
    # İşaret dönüşümünde toplam soru sayısı değişmediğinden toplam fark yeterlidir.
    permuted = np.abs((signs * totals).sum(axis=1))
    extreme = np.count_nonzero((permuted >= observed) | np.isclose(permuted, observed, rtol=1e-12, atol=1e-12))
    return (int(extreme) + adjustment) / (len(signs) + adjustment)


def holm(pvalues: list[float]) -> list[float]:
    """Holm düzeltmesini gelen sırada döndürür."""
    adjusted = [0.0] * len(pvalues)
    previous = 0.0
    for rank, index in enumerate(sorted(range(len(pvalues)), key=pvalues.__getitem__)):
        previous = min(1.0, max(previous, (len(pvalues) - rank) * pvalues[index]))
        adjusted[index] = previous
    return adjusted
