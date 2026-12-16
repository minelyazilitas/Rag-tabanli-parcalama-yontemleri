import csv
import json
import runpy
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
tables = runpy.run_path(str(ROOT / "scripts" / "e2e_tables.py"))

# qid, kategori, tür, dışlandı, recall, mrr, bağlam token, kaçınma, doğruluk, tamlık, bağlılık, yanıt
QUESTIONS = [
    ("q1", "duz", "tek_parca", False, 1.0, 1.0, 100, False, 2, 2, 2, "2023"),
    ("q2", "yapisal", "cok_cumle", False, 0.5, 0.5, 200, False, 1, 0, 2, "Kısmen."),
    ("q3", "karma", "cevapsiz", True, None, None, 300, True, 2, None, None, "Belgede bu bilgi yok."),
    ("q4", "duz", "bolumler_arasi", False, 0.0, 0.0, 400, None, 0, 0, 1, "Uzun ve belirsiz."),
]
# Elle: recall (1+0.5+0)/3, mrr aynı; token 250; doğruluk cevaplı (2+1+0)/3=1, tamlık 2/3,
# bağlılık (2+2+1)/3, cevapsız doğruluk 2; doğru kaçınma 1/1, yanlış kaçınma 0/2 (q4 belirsiz)
SUMMARY = {"recall": 0.5, "mrr_at_10": 0.5, "ndcg_at_10": 0.5, "mean_context_tokens": 250.0,
           "mean_judge_correctness": 1.0, "mean_judge_completeness": 2 / 3, "mean_judge_faithfulness": 5 / 3,
           "mean_judge_correctness_unanswerable": 2.0, "correct_abstention_rate": 1.0, "false_abstention_rate": 0.0,
           "undecided_answers": 1}


def write_run(root: Path, method: str, k: int, *, overrides=None, summary_overrides=None, split="validation") -> Path:
    folder = root / f"{method}_k{k}"
    folder.mkdir()
    cfg = {"retrieval": {"scope": "corpus", "context_budget": 2048, "top_k": k},
           "embedding": {"model": "e", "revision": "1"},
           "llm": {"model": "g", "revision": "1", "quantization": "4bit", "temperature": 0, "max_new_tokens": 256},
           "judge": {"model": "j", "revision": "1", "quantization": "4bit"},
           "run_info": {"commit": "abc", "dirty": False}}
    for (section, key), value in (overrides or {}).items():
        cfg[section][key] = value
    (folder / "config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    summary = {"run": folder.name, "method": method, "split": split, "chunk_size": 128, "overlap": 0.0, "top_k": k,
               f"evidence_recall_at_{k}": SUMMARY["recall"], f"evidence_coverage_at_{k}": SUMMARY["recall"],
               "n_chunks": 10, "mean_chunk_tokens": 120.0, "mean_generation_seconds": 3.0,
               "answer_truncated_rate": 0.0, "judge_failed": 0,
               **{key: v for key, v in SUMMARY.items() if key != "recall"}, **(summary_overrides or {})}
    (folder / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    with open(folder / "per_question.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["qid", "doc_id", "category", "question_type", "k", "excluded", "exclusion_reason",
                         f"evidence_recall_at_{k}", f"evidence_coverage_at_{k}", f"context_precision_at_{k}",
                         "mrr_at_10", "ndcg_at_10", "boundary_fragmentation", f"unbudgeted_evidence_recall_at_{k}",
                         "context_chunks", "context_tokens", "budget_cut", "abstained", "answer_truncated",
                         "judge_correctness", "judge_completeness", "judge_faithfulness",
                         "input_tokens", "output_tokens", "generation_seconds", "answer"])
        for qid, cat, qtype, excl, recall, mrr, tokens, abst, corr, comp, faith, answer in QUESTIONS:
            empty = lambda v: "" if v is None else v  # noqa: E731
            writer.writerow([qid, f"d_{cat}", cat, qtype, k, excl, "cevapsiz" if excl else "", empty(recall),
                             empty(recall), empty(recall), empty(mrr), empty(mrr), "", empty(recall), 2, tokens, False,
                             empty(abst), False, corr, empty(comp), empty(faith), 900, 20, 3.0, answer])
    (folder / "answers.jsonl").write_text("", encoding="utf-8")
    (folder / "judge.yaml").write_text("model: j\n", encoding="utf-8")
    return folder


def test_tablolar_k_dan_bagimsiz_ve_ozetle_tutarli(tmp_path):
    runs = [write_run(tmp_path, "C6", 20), write_run(tmp_path, "C1", 10)]
    out = tmp_path / "out"
    tables["main"]([*map(str, runs), "--output-dir", str(out)])
    with open(out / "summary.csv", encoding="utf-8-sig") as f:
        summary = list(csv.DictReader(f))
    assert [r["method"] for r in summary] == ["C1", "C6"]  # yöntem sırasına dizilir
    assert [r["top_k"] for r in summary] == ["10", "20"]
    with open(out / "per_question.csv", encoding="utf-8-sig") as f:
        per_question = list(csv.DictReader(f))
    assert len(per_question) == 8 and "recall_at_k" in per_question[0]
    assert not any("_at_20" in c or "evidence_" in c for c in per_question[0])
    assert per_question[0]["answer"] == "2023"  # sayı gibi görünen yanıt metin kalır
    with open(out / "by_question_type.csv", encoding="utf-8-sig") as f:
        by_type = {(r["method"], r["question_type"]): r for r in csv.DictReader(f)}
    cevapsiz = by_type[("C1", "cevapsiz")]
    assert cevapsiz["recall_at_k"] == "" and cevapsiz["mean_judge_correctness"] == ""
    assert float(cevapsiz["mean_judge_correctness_unanswerable"]) == 2.0 and float(cevapsiz["correct_abstention_rate"]) == 1
    with open(out / "by_category.csv", encoding="utf-8-sig") as f:
        duz = next(r for r in csv.DictReader(f) if r["method"] == "C1" and r["category"] == "duz")
    assert duz["questions"] == "2" and float(duz["recall_at_k"]) == 0.5 and duz["undecided_answers"] == "1"
    md = (out / "tables.md").read_text(encoding="utf-8")
    assert "C6 (uyarlamalı, %0, k=20)" in md and "C1 (128 token, %0, k=10)" in md and "C1 · yapisal" in md and "C6 · cevapsiz" in md


def test_ozetle_tutmayan_tablo_yazilmaz(tmp_path):
    run = write_run(tmp_path, "C1", 10, summary_overrides={"mean_judge_faithfulness": 1.9})
    with pytest.raises(ValueError, match="mean_judge_faithfulness"):
        tables["main"]([str(run), "--output-dir", str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("kwargs, match", [
    ({"overrides": {("retrieval", "context_budget"): 4096}}, "context_budget"),
    ({"overrides": {("llm", "quantization"): None}}, "llm.quantization"),
    ({"split": "train"}, "bölüm"),
])
def test_karsilastirilamayan_kosular_reddedilir(tmp_path, kwargs, match):
    runs = [tables["load_run"](write_run(tmp_path, "C1", 10)), tables["load_run"](write_run(tmp_path, "C2", 10, **kwargs))]
    with pytest.raises(ValueError, match=match):
        tables["check_runs"](runs)


def test_ayni_yontem_iki_kez_ve_eksik_judge(tmp_path):
    first = tables["load_run"](write_run(tmp_path, "C1", 10))
    second = tables["load_run"](write_run(tmp_path, "C1", 20))
    with pytest.raises(ValueError, match="birden çok"):
        tables["check_runs"]([first, second])
    (first["folder"] / "judge.yaml").unlink()
    with pytest.raises(FileNotFoundError, match="judge.yaml"):
        tables["load_run"](first["folder"])


def test_test_bolumu_yalniz_final_ile(tmp_path):
    final = {("run_info", "final"): True}
    test_runs = [tables["load_run"](write_run(tmp_path, m, 20, split="test", overrides=final)) for m in ("C1", "C2")]
    with pytest.raises(ValueError, match="--final"):
        tables["check_runs"](test_runs)
    assert tables["check_runs"](test_runs, final=True) == []
    val = tables["load_run"](write_run(tmp_path, "C3", 20))
    with pytest.raises(ValueError, match="--final"):  # doğrulama koşusu nihai tabloya karışmaz
        tables["check_runs"]([val], final=True)
    unflagged = tables["load_run"](write_run(tmp_path, "C4", 20, split="test"))
    with pytest.raises(ValueError, match="--final"):
        tables["check_runs"]([unflagged], final=True)


def test_farkli_commit_uyari(tmp_path):
    runs = [tables["load_run"](write_run(tmp_path, "C1", 10)),
            tables["load_run"](write_run(tmp_path, "C2", 10, overrides={("run_info", "commit"): "def"}))]
    assert any("commit" in w for w in tables["check_runs"](runs))
