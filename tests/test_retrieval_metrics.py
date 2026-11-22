"""#69: elle hesaplanan kaynak aralığı örnekleri; model gerektirmez."""

import copy
import json
from math import log2

import pytest

from trchunk.chunking import get_chunker
from trchunk.core import Chunk, Document
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation import (
    merge_intervals,
    minimum_cover_count,
    overlap_length,
    retrieval_metrics,
    summarize_retrieval,
)

DOC = Document("d", "0123456789abcdefghijABCDEFGHIJ")


def question(spans=((10, 20),), **kwargs):
    return {
        "qid": "q", "doc_id": "d", "question": "Kanıt nedir?", "question_type": "tek_parca",
        "answer": "abcdefghij", "evidence": [{"start": s, "end": e} for s, e in spans],
        "group_id": "g", **kwargs,
    }


def chunk(start, end, cid="c", doc=DOC):
    return Chunk(doc.doc_id, cid, doc.text[start:end], start, end)


def evaluate(ranked, corpus=None, q=None, k=5):
    return retrieval_metrics(question() if q is None else q, ranked, document=DOC,
                             corpus_chunks=ranked if corpus is None else corpus, k=k)


def test_partial_then_full_hand_calculation():
    wrong = chunk(0, 10, doc=Document("wrong", "xxxxxxxxxx"))
    left, right = chunk(10, 15, "left"), chunk(15, 20, "right")
    ranked = [wrong, left, right]
    partial = evaluate(ranked, k=2)
    assert partial["evidence_recall_at_2"] == 0
    assert partial["evidence_coverage_at_2"] == 0.5
    assert partial["context_precision_at_2"] == pytest.approx(1 / 3)
    assert partial["mrr_at_10"] == 0.5
    assert partial["ndcg_at_10"] == pytest.approx(
        (0.5 / log2(3) + 0.5 / log2(4)) / (0.5 + 0.5 / log2(3)))
    assert partial["boundary_fragmentation"] == 2
    full = evaluate(ranked, k=3)
    assert full["evidence_recall_at_3"] == full["evidence_coverage_at_3"] == 1
    assert full["context_precision_at_3"] == 0.5
    assert full["boundary_fragmentation"] == 2
    ideal = evaluate(ranked, corpus=[*ranked, chunk(10, 20, "unreturned")], k=3)
    assert ideal["ndcg_at_10"] == pytest.approx(
        (0.5 / log2(3) + 0.5 / log2(4)) / (1 + 0.5 / log2(3) + 0.5 / log2(4)))
    assert ideal["ndcg_at_10"] < full["ndcg_at_10"]
    assert ideal["boundary_fragmentation"] == 1


def test_perfect_and_empty_rankings():
    corpus = [chunk(10, 20)]
    perfect = evaluate(corpus)
    for key in ("evidence_recall_at_5", "evidence_coverage_at_5", "context_precision_at_5",
                "mrr_at_10", "ndcg_at_10", "boundary_fragmentation"):
        assert perfect[key] == 1
    empty = evaluate([], corpus=corpus)
    assert empty["boundary_fragmentation"] == 1
    assert empty["ndcg_at_10"] == empty["mrr_at_10"] == empty["evidence_coverage_at_5"] == 0
    absent = evaluate([])
    assert absent["boundary_fragmentation"] is None
    assert absent["uncovered_evidence_count"] == 1
    assert absent["context_precision_at_5"] == absent["ndcg_at_10"] == 0


def test_overlapping_distinct_evidence_and_duplicate_evidence():
    q = question(((0, 4), (2, 6), (0, 4)))
    left, right = chunk(0, 4, "left"), chunk(4, 6, "right")
    result = evaluate([left], [left, right], q)
    assert result["evidence_recall_at_5"] == 0.5
    assert result["evidence_coverage_at_5"] == pytest.approx(4 / 6)
    assert result["context_precision_at_5"] == 1
    assert result["boundary_fragmentation"] == 1.5


def test_context_union_per_document_and_heading_metadata():
    first, second = chunk(10, 17, "a"), chunk(13, 20, "b")
    first.metadata["embedding_text"] = "Çok uzun başlık " * 30 + first.text
    wrong = chunk(10, 20, "wrong", Document("wrong", DOC.text))
    result = evaluate([first, second, wrong])
    assert result["evidence_coverage_at_5"] == result["evidence_recall_at_5"] == 1
    assert result["context_precision_at_5"] == 0.5  # 10 / (10 doğru + 10 yanlış)
    only_wrong = evaluate([wrong])
    assert only_wrong["evidence_coverage_at_5"] == only_wrong["ndcg_at_10"] == only_wrong["mrr_at_10"] == 0
    assert only_wrong["boundary_fragmentation"] is None


@pytest.mark.parametrize("spans,expected", [
    ([(0, 15), (12, 18), (15, 20)], 2),
    ([(10, 15), (15, 20)], 2),
    ([(10, 15), (16, 20)], None),
    ([(0, 30), (10, 15), (15, 20)], 1),
    ([], None),
])
def test_minimum_fragmentation(spans, expected):
    assert minimum_cover_count((10, 20), spans) == expected


def test_interval_operations_do_not_double_count_or_mutate():
    spans = [(4, 8), (0, 4), (2, 6), (0, 4)]
    original = spans.copy()
    assert merge_intervals(spans) == [(0, 8)]
    assert overlap_length(spans, [(3, 7), (5, 10)]) == 5
    assert spans == original


def test_fixed_ten_cutoff_independent_of_k():
    wrong_doc = Document("wrong", DOC.text)
    ranked = [chunk(0, 1, str(i), wrong_doc) for i in range(10)] + [chunk(10, 20)]
    result = evaluate(ranked, k=11)
    assert result["evidence_recall_at_11"] == 1
    assert result["mrr_at_10"] == result["ndcg_at_10"] == 0


def test_unanswerable_exclusion_and_summary_denominators():
    corpus = [chunk(10, 20)]
    full = evaluate(corpus)
    empty = evaluate([], corpus)
    excluded = evaluate(corpus, q=question((), question_type="cevapsiz", answer=""))
    assert excluded["excluded"] and excluded["exclusion_reason"] == "cevapsiz"
    for key in ("evidence_recall_at_5", "evidence_coverage_at_5", "context_precision_at_5",
                "mrr_at_10", "ndcg_at_10", "boundary_fragmentation"):
        assert excluded[key] is None
    summary = summarize_retrieval([full, empty, excluded])
    assert summary["total_questions"] == 3
    assert summary["evaluated_questions"] == 2
    assert summary["exclusions"] == {"cevapsiz": 1}
    assert summary["means"]["evidence_recall_at_5"] == 0.5
    assert summary["metric_counts"]["evidence_recall_at_5"] == 2
    assert summarize_retrieval([excluded])["means"]["mrr_at_10"] is None
    assert summarize_retrieval([])["total_questions"] == 0
    incomplete = summarize_retrieval([evaluate([chunk(10, 15)]), full])
    assert incomplete["source_incomplete_questions"] == 1
    assert incomplete["metric_counts"]["boundary_fragmentation"] == 1
    with pytest.raises(ValueError, match="k"):
        summarize_retrieval([full, evaluate(corpus, k=3)])


@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_invalid_k(k):
    with pytest.raises(ValueError):
        evaluate([], k=k)


@pytest.mark.parametrize("patch", [
    {"qid": ""}, {"doc_id": "wrong"}, {"question_type": "unknown"}, {"evidence": None},
    {"evidence": []}, {"evidence": [{}]}, {"evidence": ["bad"]},
    {"evidence": [{"start": -1, "end": 2}]}, {"evidence": [{"start": 2, "end": 2}]},
    {"evidence": [{"start": 2, "end": 1}]}, {"evidence": [{"start": True, "end": 2}]},
    {"evidence": [{"start": 1.5, "end": 2}]}, {"evidence": [{"start": 0, "end": 31}]},
    {"question_type": "cevapsiz"},
])
def test_invalid_questions(patch):
    with pytest.raises(ValueError):
        evaluate([], q=question(**patch))


def test_invalid_chunk_identity_and_source():
    c = chunk(10, 20)
    for ranked, corpus in [([c, c], [c]), ([c], [c, c]), ([c], []),
                           ([chunk(11, 21)], [c]), ([Chunk("d", "c", "x" * 10, 10, 20)], [c])]:
        with pytest.raises(ValueError):
            evaluate(ranked, corpus)
    with pytest.raises(TypeError):
        evaluate([{}])


def test_unicode_crlf_and_determinism():
    doc = Document("d", "Başlık\r\nİşık, ölçü ve öğüt.")
    start, end = doc.text.index("İşık"), len(doc.text)
    q = question(((start, end),))
    chunks = [chunk(start, end, doc=doc)]
    before = copy.deepcopy((q, doc, chunks))
    first = retrieval_metrics(q, chunks, document=doc, corpus_chunks=chunks)
    assert first["context_precision_at_5"] == first["evidence_recall_at_5"] == 1
    assert first == retrieval_metrics(q, chunks, document=doc, corpus_chunks=chunks)
    assert (q, doc, chunks) == before
    with pytest.raises(ValueError, match="boşluk"):
        retrieval_metrics(question(((6, 8),)), [], document=doc, corpus_chunks=[])


def test_dataset_reader_and_c5_integration(tmp_path):
    text = "MADDE 1- İlk hüküm burada açıklanır.\nMADDE 2- İkinci hüküm burada açıklanır."
    (tmp_path / "source.txt").write_text(text, encoding="utf-8")
    (tmp_path / "documents.jsonl").write_text(json.dumps({
        "doc_id": "d", "category": "yapisal", "source": "sentetik", "text_path": "source.txt",
    }) + "\n", encoding="utf-8")
    q = question(((text.index("İlk"), text.index("\n")),))
    (tmp_path / "questions.jsonl").write_text(json.dumps(q) + "\n", encoding="utf-8")
    doc = load_documents(tmp_path / "documents.jsonl")[0]
    q = load_questions(tmp_path / "questions.jsonl")[0]
    chunks = get_chunker("C5", count_tokens=lambda t: len(t.split()), chunk_size=9, overlap=0).chunk(doc)
    result = retrieval_metrics(q, chunks, document=doc, corpus_chunks=chunks)
    assert result["evidence_recall_at_5"] == result["evidence_coverage_at_5"] == 1
    assert result["boundary_fragmentation"] == 1
    assert result["context_precision_at_5"] == pytest.approx(len(text[q["evidence"][0]["start"]:q["evidence"][0]["end"]]) / len(text))
