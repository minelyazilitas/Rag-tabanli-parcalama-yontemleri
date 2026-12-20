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
    mixed = build_agreement(forms, keys, judges, source="mixed")
    assert mixed == [
        {**row, "comparison": row["comparison"].replace("human", "mixed")}
        for row in results
    ]

    human_results = {
        r["metric"]: r
        for r in results
        if r["comparison"] == "human_human"
    }

    assert len(human_results) == 3
    assert human_results["correctness"]["exact_agreement"] == 1.0
    assert human_results["completeness"]["exact_agreement"] == 0.0
    assert human_results["faithfulness"]["exact_agreement"] == 1.0


@pytest.mark.parametrize("prefix", ["", "insan_"])
def test_form_column_names(tmp_path, prefix):
    path = tmp_path / "form.csv"
    path.write_text(
        f"review_id,answer,{prefix}correctness,"
        f"{prefix}completeness,{prefix}faithfulness\n"
        "R001,Test answer,2,1,2\n",
        encoding="utf-8",
    )
    rows = module["read_form"](path)
    assert module["get_human_score"](rows[0], "correctness") == 2
    assert module["get_human_score"](rows[0], "completeness") == 1
    assert module["get_human_score"](rows[0], "faithfulness") == 2


def test_prefixed_column_priority():
    row = {"insan_correctness": "2", "correctness": "0"}
    assert module["get_human_score"](row, "correctness") == 2


def test_missing_form_columns(tmp_path):
    path = tmp_path / "form.csv"
    path.write_text(
        "review_id,answer,correctness\nR001,Test answer,2\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="eksik sutunlar"):
        module["read_form"](path)
