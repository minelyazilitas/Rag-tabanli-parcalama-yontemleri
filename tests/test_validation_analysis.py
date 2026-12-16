import csv
import json
import runpy
from pathlib import Path

import numpy as np
import pytest

from trchunk.evaluation.inference import document_interval, document_totals, holm, paired_pvalue

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validation_analysis.py"
analysis = runpy.run_path(str(SCRIPT))


def test_document_interval_resamples_whole_clusters():
    totals, counts = document_totals([("A", 0), ("A", 1), ("B", 1), ("B", 1)])
    np.testing.assert_array_equal(totals, [1, 2])
    np.testing.assert_array_equal(counts, [2, 2])
    # A+A => 0.5, A+B => 0.75, B+B => 1. Soru düzeyinde çekim 0 da verebilir.
    assert document_interval(totals, counts, 10000, 491) == (0.5, 1.0)
    assert document_interval(totals[:1], counts[:1], 10000, 491) == (None, None)


def test_document_sign_test_and_holm():
    # Üç belgenin de aynı yönde olması iki uç işaret düzenine karşılık gelir.
    assert paired_pvalue(np.array([2, 3, 1]), 100, 491) == 2 / 8
    assert paired_pvalue(np.array([3]), 100, 491) is None
    assert holm([0.04, 0.01, 0.03]) == pytest.approx([0.06, 0.03, 0.06])


def test_paired_differences_use_only_matched_scores_and_keep_direction():
    def rows(values):
        return {f"q{i}": {"doc_id": f"d{i}", **dict.fromkeys((*analysis["RETRIEVAL"], *analysis["RESPONSE"])),
                          "recall_at_k": value} for i, value in enumerate(values)}
    result, = analysis["paired"]({"C4": rows([0.2, 0.5, 0.1]), "C6": rows([0.0, 0.1, None])}, 10000, 491)
    assert result["questions"] == result["documents"] == 2
    assert result["mean_difference"] == pytest.approx(0.3)
    assert (result["ci_low"], result["ci_high"]) == pytest.approx((0.2, 0.4))
    assert result["win_loss_effect"] == 1.0
    assert result["p_value"] == result["p_holm"] == 0.5


def test_discordance_distinguishes_zero_coverage_from_partial_evidence():
    def issue(recall, coverage, correctness):
        return analysis["discordance"](dict(recall_at_k=recall, coverage_at_k=coverage, judge_correctness=correctness))
    assert issue(1.0, 1.0, 0) == "full_evidence_incorrect"
    assert issue(0.0, 0.25, 0) == "partial_evidence_incorrect"
    assert issue(0.0, 0.0, 2) == "no_evidence_correct"
    assert issue(0.0, 0.0, 0) is None
    assert issue(0.0, 0.25, 2) is None
    assert issue(1.0, 1.0, 1) is None
    assert issue(0.0, 0.0, None) is None


def test_partial_evidence_incorrect_appears_in_counts_and_question_list():
    row = analysis["normalize"]({
        "qid": "q038", "doc_id": "d1", "category": "karma", "question_type": "tek_parca",
        "recall_at_k": "0.3333333333333333", "coverage_at_k": "0.2256", "judge_correctness": "0",
    }, None)
    tables = analysis["build_tables"]({"C1": {"q038": row}}, 20, 491)
    assert {(item["method"], item["category"]): item["partial_evidence_incorrect"]
            for item in tables["discordance_counts"]} == {("C1", "all"): 1, ("C1", "karma"): 1}
    case, = tables["discordance_questions"]
    assert (case["method"], case["qid"], case["case"]) == ("C1", "q038", "partial_evidence_incorrect")


def test_combined_input_rejects_nonmatching_cohorts(tmp_path):
    path = tmp_path / "combined.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["method", "top_k", "qid", "doc_id", "category", "question_type", "recall_at_k", "coverage_at_k"])
        writer.writerow(["C4", 20, "q1", "d1", "duz", "tek_parca", 1, 1])
        writer.writerow(["C6", 20, "q1", "d2", "duz", "tek_parca", 1, 1])
    with pytest.raises(ValueError, match="eşleşmiyor"):
        analysis["load_questions"]([path])


def test_runner_input_retains_measured_zero_and_excludes_unanswered(tmp_path):
    (tmp_path / "summary.json").write_text(json.dumps({
        "method": "C6", "top_k": 20, "split": "validation", "scope": "corpus", "context_budget": 2048,
    }), encoding="utf-8")
    (tmp_path / "per_question.csv").write_text(
        "qid,doc_id,category,question_type,excluded,evidence_recall_at_20,evidence_coverage_at_20,"
        "unbudgeted_evidence_coverage_at_20,judge_correctness,abstained\n"
        "q1,d1,duz,tek_parca,False,0,0.25,0.5,0,False\n"
        "q2,d1,duz,cevapsiz,True,,,,2,True\n",
        encoding="utf-8",
    )
    methods, k = analysis["load_questions"]([tmp_path])
    answerable, unanswerable = methods["C6"].values()
    assert k == 20
    assert answerable["recall_at_k"] == answerable["judge_correctness"] == 0
    assert answerable["unbudgeted_coverage_at_k"] == 0.5
    assert unanswerable["recall_at_k"] is unanswerable["judge_correctness"] is None
    assert unanswerable["judge_correctness_unanswerable"] == 2
    assert unanswerable["correct_abstention_rate"] is True
