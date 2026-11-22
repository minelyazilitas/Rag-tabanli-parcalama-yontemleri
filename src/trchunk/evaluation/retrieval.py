"""Kaynak kanıt aralıklarıyla yöntemden bağımsız retrieval metrikleri.

ragson1/trrag.evaluation içindeki aralık birleştirme ve örtüşme algoritmaları
mevcut Document/Chunk ve #56 soru formatına uyarlandı. Recall tam kanıt oranı,
Coverage karakter kapsamasıdır; Fragmentation kaynak indeksindeki en az parça
sayısıdır. Hiçbiri embedding başlıklarını veya token konumlarını kullanmaz.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from math import fsum, log2
from numbers import Integral
from typing import Any

from trchunk.core import Chunk, Document
from trchunk.data.dataset import QUESTION_TYPES

Span = tuple[int, int]


def _span(start, end) -> Span:
    if (
        isinstance(start, bool) or isinstance(end, bool)
        or not isinstance(start, Integral) or not isinstance(end, Integral)
        or not 0 <= start < end
    ):
        raise ValueError("Aralık 0 <= start < end olacak şekilde tam sayı olmalı")
    return int(start), int(end)


def merge_intervals(spans: Iterable[Span]) -> list[Span]:
    """Örtüşen/bitişik yarı açık aralıkları birleştirir; girdiyi değiştirmez."""
    merged: list[Span] = []
    for start, end in sorted(_span(s, e) for s, e in spans):
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
    return merged


def overlap_length(left: Iterable[Span], right: Iterable[Span]) -> int:
    """İki aralık birleşiminin ortak karakter sayısı; overlap çift sayılmaz."""
    left, right = merge_intervals(left), merge_intervals(right)
    i = j = total = 0
    while i < len(left) and j < len(right):
        total += max(0, min(left[i][1], right[j][1]) - max(left[i][0], right[j][0]))
        if left[i][1] < right[j][1]:
            i += 1
        else:
            j += 1
    return total


def minimum_cover_count(evidence: Span, chunk_spans: Iterable[Span]) -> int | None:
    """Tek kanıtı boşluksuz örten en az chunk sayısı; kapsanamıyorsa None.

    Her adımda mevcut karaktere ulaşan en sağa uzanan chunk seçilir. Kaynak
    aralıkları birleştirilmez: asıl parçalanma sayısını korumamız gerekir.
    """
    cursor, end = _span(*evidence)
    spans = sorted(_span(s, e) for s, e in chunk_spans)
    index = count = 0
    while cursor < end:
        farthest = cursor
        while index < len(spans) and spans[index][0] <= cursor:
            farthest = max(farthest, spans[index][1])
            index += 1
        if farthest == cursor:
            return None
        count += 1
        cursor = farthest
    return count


def _question_spans(question: Mapping, document: Document) -> tuple[list[Span], bool]:
    if not isinstance(question.get("qid"), str) or not question["qid"]:
        raise ValueError("Soruda boş olmayan qid bulunmalı")
    if question.get("doc_id") != document.doc_id:
        raise ValueError(f"{question['qid']}: soru ve kaynak document.doc_id uyuşmuyor")
    question_type = question.get("question_type")
    if question_type not in QUESTION_TYPES:
        raise ValueError(f"{question['qid']}: bilinmeyen question_type")
    evidence = question.get("evidence")
    if not isinstance(evidence, list):
        raise ValueError(f"{question['qid']}: evidence bir liste olmalı")
    spans = []
    for item in evidence:
        if not isinstance(item, Mapping) or "start" not in item or "end" not in item:
            raise ValueError(f"{question['qid']}: kanıtta start/end bulunmalı")
        start, end = _span(item["start"], item["end"])
        if end > len(document.text) or not document.text[start:end].strip():
            raise ValueError(f"{question['qid']}: kanıt metnin dışında veya yalnız boşluk")
        spans.append((start, end))
    unanswerable = question_type == "cevapsiz"
    if unanswerable and spans:
        raise ValueError(f"{question['qid']}: cevapsız sorunun kanıtı olmamalı")
    if not unanswerable and not spans:
        raise ValueError(f"{question['qid']}: cevaplı sorunun kanıtı olmalı")
    # Recall farklı kanıt aralıklarını sayar; birebir tekrarlar ağırlık yaratmaz.
    return sorted(set(spans)), unanswerable


def _validate_chunks(chunks: Sequence[Chunk], document: Document) -> dict[tuple[str, str], Chunk]:
    by_id = {}
    for chunk in chunks:
        if not isinstance(chunk, Chunk):
            raise TypeError("Arama ve indeks sonuçları Chunk nesneleri olmalı")
        if not all(isinstance(value, str) and value for value in (chunk.doc_id, chunk.chunk_id)):
            raise ValueError("Chunk doc_id ve chunk_id boş olmayan metin olmalı")
        start, end = _span(chunk.start_char, chunk.end_char)
        if len(chunk.text) != end - start:
            raise ValueError(f"{chunk.chunk_id}: metin ve kaynak aralığı uzunluğu uyuşmuyor")
        if chunk.doc_id == document.doc_id and (end > len(document.text) or document.text[start:end] != chunk.text):
            raise ValueError(f"{chunk.chunk_id}: chunk kaynak belgeyle uyuşmuyor")
        key = (chunk.doc_id, chunk.chunk_id)
        if key in by_id:
            raise ValueError(f"Yinelenen chunk kimliği: {key}")
        by_id[key] = chunk
    return by_id


def _metric_keys(k: int) -> tuple[str, ...]:
    return (
        f"evidence_recall_at_{k}", f"evidence_coverage_at_{k}", f"context_precision_at_{k}",
        "mrr_at_10", "ndcg_at_10", "boundary_fragmentation",
    )


def retrieval_metrics(
    question: Mapping, ranked_chunks: Sequence[Chunk], *, document: Document,
    corpus_chunks: Sequence[Chunk], k: int = 5,
) -> dict[str, Any]:
    """Bir sorunun metriklerini hesaplar; sıralamayı değiştirmez.

    corpus_chunks yöntemin indekslediği bütün adaylardır. @10 metrikleri ilk 10
    sonucu, @k metrikleri ilk k sonucu kullanır. Daha kısa sıralamada eksik
    sıralar sıfır kazanımdır. Cevapsız sorularda metrikler None, excluded=True
    olur. Diğer sorularda sıfır paydalar sıfır puandır; eksik kaynak kapsaması
    Fragmentation için None ve uncovered_evidence_count ile görünür kalır.
    """
    if isinstance(k, bool) or not isinstance(k, Integral) or k <= 0:
        raise ValueError("k pozitif bir tam sayı olmalı")
    k = int(k)
    evidence, unanswerable = _question_spans(question, document)
    ranked, corpus = list(ranked_chunks), list(corpus_chunks)
    index = _validate_chunks(corpus, document)
    ranked_by_id = _validate_chunks(ranked, document)
    for key, chunk in ranked_by_id.items():
        candidate = index.get(key)
        if candidate is None or (chunk.start_char, chunk.end_char, chunk.text) != (
            candidate.start_char, candidate.end_char, candidate.text
        ):
            raise ValueError(f"{chunk.chunk_id}: sıralanan chunk kaynak indekste aynı biçimde bulunmalı")
    result = {
        "qid": question["qid"], "doc_id": document.doc_id, "k": k,
        "excluded": unanswerable, "exclusion_reason": "cevapsiz" if unanswerable else None,
        "uncovered_evidence_count": 0,
        **dict.fromkeys(_metric_keys(k)),
    }
    if unanswerable:
        return result
    gold = merge_intervals(evidence)
    gold_length = sum(end - start for start, end in gold)
    selected = ranked[:k]
    selected_spans = [(c.start_char, c.end_char) for c in selected if c.doc_id == document.doc_id]
    covered = overlap_length(gold, selected_spans)
    context_by_doc = defaultdict(list)
    for chunk in selected:
        context_by_doc[chunk.doc_id].append((chunk.start_char, chunk.end_char))
    context_length = sum(
        end - start for spans in context_by_doc.values() for start, end in merge_intervals(spans)
    )

    def relevance(chunk: Chunk) -> float:
        if chunk.doc_id != document.doc_id:
            return 0.0
        return overlap_length(gold, [(chunk.start_char, chunk.end_char)]) / gold_length

    grades = [relevance(chunk) for chunk in ranked[:10]]
    # Eski koddaki doğru IDCG yaklaşımı: bütün indeks, yalnız getirilenler değil.
    ideal = sorted((relevance(chunk) for chunk in corpus), reverse=True)[:10]
    dcg = fsum(grade / log2(rank + 1) for rank, grade in enumerate(grades, 1))
    idcg = fsum(grade / log2(rank + 1) for rank, grade in enumerate(ideal, 1))
    first_relevant = next((rank for rank, grade in enumerate(grades, 1) if grade > 0), None)
    source_spans = [(c.start_char, c.end_char) for c in corpus if c.doc_id == document.doc_id]
    fragments = [minimum_cover_count(span, source_spans) for span in evidence]
    uncovered = sum(value is None for value in fragments)
    result.update({
        f"evidence_recall_at_{k}": sum(overlap_length([span], selected_spans) == span[1] - span[0] for span in evidence) / len(evidence),
        f"evidence_coverage_at_{k}": covered / gold_length,
        f"context_precision_at_{k}": covered / context_length if context_length else 0.0,
        "mrr_at_10": 1.0 / first_relevant if first_relevant else 0.0,
        "ndcg_at_10": dcg / idcg if idcg else 0.0,
        "boundary_fragmentation": fsum(fragments) / len(fragments) if not uncovered else None,
        "uncovered_evidence_count": uncovered,
    })
    return result


def summarize_retrieval(results: Iterable[Mapping]) -> dict:
    """Tek yöntem/ayar grubunu özetler; cevapsız sorular sıfır puan sayılmaz."""
    rows = list(results)
    if len({row["k"] for row in rows}) > 1:
        raise ValueError("Farklı k değerleri ayrı özetlenmeli")
    keys = _metric_keys(rows[0]["k"]) if rows else ()
    evaluated = [row for row in rows if not row["excluded"]]
    values = {key: [row[key] for row in evaluated if row[key] is not None] for key in keys}
    return {
        "total_questions": len(rows), "evaluated_questions": len(evaluated),
        "excluded_questions": len(rows) - len(evaluated),
        "exclusions": dict(Counter(row["exclusion_reason"] for row in rows if row["excluded"])),
        "source_incomplete_questions": sum(row["uncovered_evidence_count"] > 0 for row in evaluated),
        "means": {key: fsum(items) / len(items) if items else None for key, items in values.items()},
        "metric_counts": {key: len(items) for key, items in values.items()},
    }
