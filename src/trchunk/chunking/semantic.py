"""C4: komşu cümle benzerliği, token sınırları ve kayıpsız kaynak aralıkları."""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from numbers import Integral, Real

import numpy as np

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document
from trchunk.text.sentences import split_sentences
from trchunk.text.similarity import PassageEmbedder, sentence_similarities


@dataclass(frozen=True)
class _Unit:
    start: int
    end: int
    fragmented: bool = False


@dataclass(frozen=True)
class _Range:
    lo: int
    hi: int


class _Builder:
    def __init__(self, chunker: SemanticChunker, doc: Document):
        self.chunker, self.doc, self.text = chunker, doc, doc.text

        @lru_cache(maxsize=4096)
        def count(start: int, end: int) -> int:
            value = chunker.count_tokens(self.text[start:end])
            if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
                raise ValueError("count_tokens negatif olmayan bir tam sayı döndürmeli")
            return int(value)

        self.count = count
        self.units: list[_Unit] = []
        self.rebalanced_cuts: set[int] = set()

    def size(self, item: _Range) -> int:
        return self.count(self.units[item.lo].start, self.units[item.hi - 1].end)

    def split_word(self, start: int, end: int):
        for position in range(start, end):
            if self.count(position, position + 1) > self.chunker.chunk_size:
                raise ValueError("C4: tek karakter token sınırına sığmıyor; chunk_size artırılmalı")
            yield _Unit(position, position + 1, True)

    def split_sentence(self, start: int, end: int):
        if self.count(start, end) <= self.chunker.chunk_size:
            yield _Unit(start, end)
            return
        cursor = start
        # Ayırıcı boşluklar soldaki birimde kalır; hiçbir karakter atılmaz.
        word_ends = [start + m.end() for m in re.finditer(r"\s+", self.text[start:end])]
        for word_end in sorted(set([*word_ends, end])):
            if self.count(cursor, word_end) <= self.chunker.chunk_size:
                yield _Unit(cursor, word_end, True)
            else:
                yield from self.split_word(cursor, word_end)
            cursor = word_end

    def initial_ranges(self, semantic_cuts: set[int]) -> list[_Range]:
        ranges = []
        lo = 0
        for i, unit in enumerate(self.units):
            if i > lo and (unit.start in semantic_cuts or self.size(_Range(lo, i + 1)) > self.chunker.chunk_size):
                ranges.append(_Range(lo, i))
                lo = i
        ranges.append(_Range(lo, len(self.units)))
        return ranges

    def repair_small(self, ranges: list[_Range], strengths: dict[int, float]) -> list[_Range]:
        """Küçük parçayı benzer komşuya kat; sığmıyorsa iki komşuyu yeniden dengele."""
        minimum, maximum = self.chunker.min_chunk_size, self.chunker.chunk_size
        i = 0
        while i < len(ranges):
            if self.size(ranges[i]) >= minimum:
                i += 1
                continue
            neighbours = [j for j in (i - 1, i + 1) if 0 <= j < len(ranges)]
            merged = []
            balanced = []
            for j in neighbours:
                a, b = sorted((i, j))
                pair = _Range(ranges[a].lo, ranges[b].hi)
                old_cut = ranges[b].lo
                strength = strengths.get(self.units[old_cut].start, 1.0)
                if self.size(pair) <= maximum:
                    merged.append((-strength, a, b, pair))
                    continue
                # En zayıf benzerlikten başlayarak iki tarafı da boyuta sığan
                # cümle sınırı ara. Eşitlikler kaynak sırasıyla deterministiktir.
                cuts = sorted(range(pair.lo + 1, pair.hi), key=lambda k: (
                    strengths.get(self.units[k].start, 1.0), abs(k - old_cut), k,
                ))
                for cut in cuts:
                    left, right = _Range(pair.lo, cut), _Range(cut, pair.hi)
                    if minimum <= self.size(left) <= maximum and minimum <= self.size(right) <= maximum:
                        balanced.append((strengths.get(self.units[cut].start, 1.0), a, b, left, right))
                        break
            if merged:
                _, a, b, pair = min(merged, key=lambda item: item[:3])
                ranges[a:b + 1] = [pair]
                i = max(0, a - 1)
            elif balanced:
                _, a, b, left, right = min(balanced, key=lambda item: item[:3])
                self.rebalanced_cuts.add(self.units[right.lo].start)
                ranges[a:b + 1] = [left, right]
                i = max(0, a - 1)
            else:
                # Cümle bütünlüğü ve sert üst sınır korunur. Sağlanamayan alt
                # sınır çıktı metadata'sında görünür; sessiz metin kaybı yoktur.
                i += 1
        # Bir küçük parçayı doldururken komşuyu geçici olarak küçültmek
        # gerekebilir. Eksikliği önce sağa, sonra sola taşı; her geçiş sonludur.
        for direction in (1, -1):
            order = range(len(ranges)) if direction == 1 else range(len(ranges) - 1, -1, -1)
            for i in order:
                j = i + direction
                if self.size(ranges[i]) >= minimum or not 0 <= j < len(ranges):
                    continue
                a, b = sorted((i, j))
                pair = _Range(ranges[a].lo, ranges[b].hi)
                options = []
                for cut in range(pair.lo + 1, pair.hi):
                    left, right = _Range(pair.lo, cut), _Range(cut, pair.hi)
                    recipient, donor = (left, right) if i == a else (right, left)
                    received, donated = self.size(recipient), self.size(donor)
                    if minimum <= received <= maximum and donated <= maximum:
                        options.append((received, -donated, cut, left, right))
                if options:
                    _, _, _, left, right = min(options, key=lambda item: item[:3])
                    self.rebalanced_cuts.add(self.units[right.lo].start)
                    ranges[a:b + 1] = [left, right]
        return ranges

    def chunk(self) -> list[Chunk]:
        c = self.chunker
        profile = sentence_similarities(
            self.doc, c.embedder, window_size=c.window_size, sentence_splitter=c.sentence_splitter,
        )
        strengths = {boundary.boundary_char: boundary.similarity for boundary in profile.boundaries}
        cutoff = None
        if profile.similarities:
            cutoff = float(np.percentile(profile.similarities, c.threshold)) if c.threshold_mode == "percentile" else c.threshold
        semantic_cuts = {position for position, score in strengths.items() if score < cutoff} if cutoff is not None else set()
        for start, end in profile.sentence_spans:
            self.units.extend(self.split_sentence(start, end))
        ranges = self.initial_ranges(semantic_cuts)
        ranges = self.repair_small(ranges, strengths)
        chunks = []
        overlap_budget = int(c.chunk_size * c.overlap)
        for i, item in enumerate(ranges):
            base_start, end = self.units[item.lo].start, self.units[item.hi - 1].end
            lo = item.lo
            if i and overlap_budget:
                for candidate in range(item.lo - 1, ranges[i - 1].lo - 1, -1):
                    start = self.units[candidate].start
                    if self.count(start, base_start) <= overlap_budget and self.count(start, end) <= c.chunk_size:
                        lo = candidate
                    else:
                        break
            start = self.units[lo].start
            tokens = self.count(start, end)
            is_semantic = end in semantic_cuts
            rebalanced = end in self.rebalanced_cuts
            reason = "document_end" if end == len(self.text) else (
                "min_size_rebalance" if rebalanced else "semantic" if is_semantic else "max_size"
            )
            exception = None
            if tokens < c.min_chunk_size:
                exception = "short_document" if self.count(0, len(self.text)) < c.min_chunk_size else "min_target_unmet"
            chunks.append(c.make_chunk(
                self.doc, i, start, end, token_count=tokens,
                base_start_char=base_start, base_token_count=self.count(base_start, end),
                overlap_token_count=self.count(start, base_start),
                min_chunk_size=c.min_chunk_size, max_chunk_size=c.chunk_size,
                min_size_exception=exception,
                has_sentence_fragment=any(unit.fragmented for unit in self.units[lo:item.hi]),
                threshold_mode=c.threshold_mode, threshold=c.threshold, selected_threshold=cutoff,
                window_size=c.window_size, split_reason=reason, boundary_similarity=strengths.get(end),
                is_semantic_boundary=is_semantic, boundary_rebalanced=rebalanced,
            ))
        return chunks


@register("C4")
class SemanticChunker(BaseChunker):
    """Düşük benzerlikten böl, küçük parçaları birleştir, sert token üst sınırını koru.

    chunk_size üst sınırdır. Alt hedef min_chunk_size varsayılanı bunun dörtte
    biridir. Sabit eşik [-1, 1], yüzdelik eşik [0, 100] aralığındadır; yalnız
    skoru eşikten küçük sınırlar seçilir. Eşit skorlar rastgele bölünmez.
    Cümle sınırlarında alt hedef sağlanamıyorsa metadata'da istisna belirtilir.
    Overlap tam birimlerledir; üst sınır nedeniyle azaltılabilir veya atlanabilir.
    """

    def __init__(
        self, chunk_size=512, overlap=0.1, *, embedder: PassageEmbedder,
        count_tokens: Callable[[str], int], min_chunk_size: int | None = None,
        threshold_mode="percentile", threshold=None, window_size=1,
        sentence_splitter=split_sentences,
    ):
        if isinstance(chunk_size, bool) or not isinstance(chunk_size, Integral) or chunk_size < 1:
            raise ValueError("chunk_size pozitif bir tam sayı olmalı")
        if isinstance(overlap, bool) or not isinstance(overlap, Real) or not math.isfinite(overlap) or not 0 <= overlap < 1:
            raise ValueError("overlap [0, 1) aralığında olmalı")
        super().__init__(int(chunk_size), float(overlap))
        minimum = max(1, self.chunk_size // 4) if min_chunk_size is None else min_chunk_size
        if isinstance(minimum, bool) or not isinstance(minimum, Integral) or not 1 <= minimum <= self.chunk_size:
            raise ValueError("min_chunk_size [1, chunk_size] aralığında bir tam sayı olmalı")
        if threshold_mode not in ("fixed", "percentile"):
            raise ValueError("threshold_mode fixed veya percentile olmalı")
        if threshold is None:
            threshold = 0.5 if threshold_mode == "fixed" else 20.0
        low, high = (-1, 1) if threshold_mode == "fixed" else (0, 100)
        if (
            isinstance(threshold, bool) or not isinstance(threshold, Real)
            or not math.isfinite(threshold) or not low <= threshold <= high
        ):
            raise ValueError(f"threshold [{low}, {high}] aralığında olmalı")
        if isinstance(window_size, bool) or not isinstance(window_size, Integral) or window_size < 1:
            raise ValueError("window_size pozitif bir tam sayı olmalı")
        if not callable(count_tokens) or not callable(sentence_splitter) or not callable(getattr(embedder, "embed_passages", None)):
            raise TypeError("Ortak count_tokens, sentence_splitter ve embedder.embed_passages çağrılabilir olmalı")
        self.min_chunk_size = int(minimum)
        self.embedder, self.count_tokens = embedder, count_tokens
        self.threshold_mode, self.threshold = threshold_mode, float(threshold)
        self.window_size, self.sentence_splitter = int(window_size), sentence_splitter

    def chunk(self, doc: Document) -> list[Chunk]:
        if not doc.text.strip():
            return []
        return _Builder(self, doc).chunk()
