import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / "scripts" / "human_judge_agreement.py"))

agreement = module["agreement"]
parse_score = module["parse_score"]
build_agreement = module["build_agreement"]


def test_perfect_agreement():
    result = agreement([(0, 0), (1, 1), (2, 2)])
    assert result["weighted_kappa"] == pytest.approx(1.0)
    assert result["exact_agreement"] == 1.0


def test_complete_disagreement():
    result = agreement([(0, 2), (2, 0)])
    assert result["weighted_kappa"] == pytest.approx(-1.0)
    assert result["exact_agreement"] == 0.0


def test_missing_scores():
    result = agreement([(0, 0), (None, 1), (2, None)])
    assert result["n"] == 1
    assert result["missing_pairs"] == 2


def test_empty_scores():
    result = agreement([])
    assert result["n"] == 0
    assert result["weighted_kappa"] is None


def test_constant_scores():
    result = agreement([(2, 2), (2, 2)])
    assert result["weighted_kappa"] is None
    assert result["exact_agreement"] == 1.0


def test_valid_scores():
    assert parse_score("0") == 0
    assert parse_score("1") == 1
    assert parse_score("2") == 2
    assert parse_score("") is None


def test_invalid_score():
    with pytest.raises(ValueError):
        parse_score("3")


def test_matching_scores():
    forms = {
        "reviewer1": [{
            "review_id": "R001",
            "answer": "Test answer",
            "insan_correctness": "2",
            "insan_completeness": "1",
            "insan_faithfulness": "2",
        }]
    }

    keys = [{
        "review_id": "R001",
        "method": "C1",
        "qid": "q001",
    }]

    judges = [{
        "method": "C1",
        "qid": "q001",
        "answer": "Test answer",
        "judge_correctness": "2",
        "judge_completeness": "1",
        "judge_faithfulness": "2",
    }]

    results = build_agreement(forms, keys, judges)

    assert len(results) == 3
    assert all(r["exact_agreement"] == 1.0 for r in results)


def test_unknown_review_id():
    forms = {"reviewer1": [{"review_id": "R999"}]}

    with pytest.raises(ValueError):
        build_agreement(forms, [], [])


def test_multiple_reviewers():
    forms = {
        "reviewer1": [{
            "review_id": "R001",
            "answer": "Test answer",
            "insan_correctness": "2",
            "insan_completeness": "1",
            "insan_faithfulness": "2",
        }],
        "reviewer2": [{
            "review_id": "R001",
            "answer": "Test answer",
            "insan_correctness": "2",
            "insan_completeness": "0",
            "insan_faithfulness": "2",
        }],
    }

    keys = [{
        "review_id": "R001",
        "method": "C1",
        "qid": "q001",
    }]

    judges = [{
        "method": "C1",
        "qid": "q001",
        "answer": "Test answer",
        "judge_correctness": "2",
        "judge_completeness": "1",
        "judge_faithfulness": "2",
    }]

    results = build_agreement(forms, keys, judges)

    assert len(results) == 9

    human_results = {
        r["metric"]: r
        for r in results
        if r["comparison"] == "human_human"
    }

    assert len(human_results) == 3
    assert human_results["correctness"]["exact_agreement"] == 1.0
    assert human_results["completeness"]["exact_agreement"] == 0.0
    assert human_results["faithfulness"]["exact_agreement"] == 1.0
