import json
import runpy
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
table = runpy.run_path(str(ROOT / "scripts" / "ablation_table.py"))


def write_runs(root: Path, split: str, final: bool) -> Path:
    for variant, (component, _) in table["VARIANTS"].items():
        folder = root / variant / f"run_{variant}"
        folder.mkdir(parents=True)
        cfg = {"method": {"name": "C6", "params": {"components": {component: False}} if component else {}},
               "retrieval": {"top_k": 20, "scope": "corpus", "context_budget": 2048},
               "run_info": {"final": final, "commit": variant}}
        (folder / "config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
        summary = {"method": "C6", "split": split, "top_k": 20, "scope": "corpus", "context_budget": 2048,
                   "questions": 2, "documents": 1, "evaluated_questions": 1, "n_chunks": 5, "mean_context_tokens": 100.0,
                   "evidence_recall_at_20": 0.5, "evidence_coverage_at_20": 0.5, "context_precision_at_20": 0.1,
                   "mrr_at_10": 0.5, "ndcg_at_10": 0.5, "boundary_fragmentation": 1.0}
        (folder / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        (folder / "per_question.csv").write_text("qid,doc_id,excluded\nq1,D1,False\nq2,D1,True\n", encoding="utf-8")
    return root


def test_test_bolumu_yalniz_final_ile(tmp_path):
    root = write_runs(tmp_path / "test", "test", final=True)
    with pytest.raises(ValueError, match="validation"):
        table["read_runs"](root)
    report = table["markdown"](table["read_runs"](root, final=True))
    assert "test kümesi" in report and "tüm test belgelerinde" in report and "#37" not in report


def test_dogrulama_kosusu_nihai_tabloya_karismaz(tmp_path):
    root = write_runs(tmp_path / "val", "validation", final=False)
    assert "tüm doğrulama belgelerinde" in table["markdown"](table["read_runs"](root))
    with pytest.raises(ValueError, match="test"):
        table["read_runs"](root, final=True)
