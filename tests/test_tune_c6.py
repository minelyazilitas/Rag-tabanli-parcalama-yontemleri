import copy
import json
from pathlib import Path

import pytest
import yaml
from conftest import WordTokenizer, read_csv

from trchunk import sweep, tune_c6
from trchunk.config import PROJECT_ROOT, load_config


def test_declared_grid_contains_initial_and_preserves_components():
    spec, cfg, references, plan = tune_c6.prepare(tune_c6.DEFAULT_SEARCH, [])
    assert len(plan) == len({c["policy_sha256"] for c in plan}) == 24
    initial = load_config(PROJECT_ROOT / "configs" / "c6_initial.yaml")["c6"]
    assert plan[0]["policy"] == initial
    assert {p["policy"]["semantic"]["threshold_mode"] for p in plan} == {"fixed", "percentile"}
    assert all(p["policy"]["components"] == initial["components"] for p in plan)
    assert initial == load_config(PROJECT_ROOT / "configs" / "c6_initial.yaml")["c6"]
    assert spec["split"] == "validation" and cfg["retrieval"]["top_k"] == 10
    assert set(references["methods"]) == {"C1", "C2", "C3", "C4", "C5"}


def row(key, recall, tokens, mrr=0.5):
    return {"policy_sha256": key, "recall_at_k": recall, "evaluated_questions": 50,
            "mean_context_tokens": tokens, "mrr_at_10": mrr, "n_chunks": 10}


def test_quality_floor_and_strict_one_question_tolerance():
    baseline = row("initial", 0.80, 2000)
    rows = [baseline, row("cheap_but_worse", 0.79, 500), row("best", 0.83, 1900),
            row("near", 0.82, 1500), row("exact_boundary", 0.81, 1000)]
    chosen = tune_c6.choose(rows, baseline, 1)
    assert chosen["policy_sha256"] == "near" and chosen["best_recall_at_k"] == 0.83
    assert chosen["feasible_candidates"] == 4 and chosen["equivalent_candidates"] == 2
    assert tune_c6.choose(rows, baseline, 0)["policy_sha256"] == "best"
    # En iyi başlangıçsa daha ucuz ama daha kötü bir politika seçilmez.
    assert tune_c6.choose(rows[:2], baseline, 1)["policy_sha256"] == "initial"


def test_ties_are_order_independent_and_invalid_comparisons_fail():
    a, b = row("a", 0.8, 1000), row("b", 0.8, 1000)
    assert tune_c6.choose([b, a], a, 0)["policy_sha256"] == "a"
    with pytest.raises(ValueError, match="aynı soru"):
        tune_c6.choose([a, {**b, "evaluated_questions": 49}], a, 1)
    with pytest.raises(ValueError, match="ölçülebilen"):
        tune_c6.choose([], {**a, "evaluated_questions": 0}, 1)


def tiny_spec(tmp_path):
    spec = yaml.safe_load(tune_c6.DEFAULT_SEARCH.read_text(encoding="utf-8"))
    spec.update(base=str(PROJECT_ROOT / "configs" / "base.yaml"),
                initial_policy=str(PROJECT_ROOT / "configs" / "c6_initial.yaml"),
                selected_configs=str(tmp_path / "references.yaml"), top_k=5, context_budget=12)
    spec["grid"] = {k: [v[0]] for k, v in spec["grid"].items()}
    spec["grid"]["structural_density"] = [0.4, 0.7]
    references = {"methods": {m: {"settings": {"method.name": m, "chunking.chunk_size": 8,
                                              "chunking.overlap": 0.0, "retrieval.top_k": 5}}
                              for m in ("C1", "C2", "C3", "C4", "C5")}}
    (tmp_path / "references.yaml").write_text(yaml.safe_dump(references), encoding="utf-8")
    p = tmp_path / "search.yaml"
    p.write_text(yaml.safe_dump(spec), encoding="utf-8")
    return p, spec


def test_end_to_end_resume_outputs_and_explicit_apply(tmp_path, data_dir, fakes, monkeypatch):
    path, _ = tiny_spec(tmp_path)
    monkeypatch.setattr(tune_c6, "load_tokenizer", lambda *args: WordTokenizer())
    policy_output = tmp_path / "chosen.yaml"
    root = tune_c6.tune(path, data_dir=data_dir, output_root=tmp_path / "results", overrides=[],
                        apply=True, policy_output=policy_output)
    comparison = read_csv(root / "comparison.csv")
    assert len(comparison) == 7 and {r["method"] for r in comparison} == {"C1", "C2", "C3", "C4", "C5", "C6"}
    assert all(r["top_k"] == "5" and r["evaluated_questions"] == "3" for r in comparison)
    assert len(read_csv(root / "candidates.csv")) == 2
    selection = json.loads((root / "selection.json").read_text(encoding="utf-8"))
    assert yaml.safe_load(policy_output.read_text(encoding="utf-8"))["c6"] == selection["chosen"]["policy"]
    records = [json.loads(line) for line in (root / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["doc_id"] for r in records} == {"V1", "V2"}  # train/test deneyde yer alamaz
    assert len(records) == 4
    protocol = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    assert tune_c6.digest(protocol) == selection["protocol_sha256"]
    monkeypatch.setattr(sweep, "run", lambda *args, **kwargs: pytest.fail("Tamamlanmış deney yeniden koşuldu"))
    again = tune_c6.tune(path, data_dir=data_dir, output_root=tmp_path / "results", overrides=[])
    assert again == root


def test_list_does_not_touch_data_or_write_files(tmp_path):
    path, _ = tiny_spec(tmp_path)
    assert tune_c6.tune(path, data_dir=Path("does_not_exist"), output_root=tmp_path / "out", overrides=[],
                        list_only=True, apply=True) is None
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("split", ["train", "test"])
def test_other_splits_rejected_before_model_loading(tmp_path, split):
    path, spec = tiny_spec(tmp_path)
    spec["split"] = split
    path.write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="validation"):
        tune_c6.prepare(path, [])


def test_reference_k_and_nonretrieval_modes_rejected(tmp_path):
    path, spec = tiny_spec(tmp_path)
    for setting in ("llm.enabled=true", "cost.measure_timings=true"):
        with pytest.raises(ValueError, match="retrieval"):
            tune_c6.prepare(path, [setting])
    for setting in ("features.similarity_threshold=0.2", "embedding.model=other/model", "retrieval.scope=document"):
        with pytest.raises(ValueError, match="--set yalnız"):
            tune_c6.prepare(path, [setting])
    spec["top_k"] = 3
    path.write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="aynı k"):
        tune_c6.prepare(path, [])


def test_explicit_policy_resume_does_not_depend_on_unused_default(tmp_path, monkeypatch):
    cfg = load_config(overrides=["method.name=C6"])
    path = tmp_path / "default.yaml"
    path.write_text("before", encoding="utf-8")
    monkeypatch.setattr(sweep, "DEFAULT_POLICY", path)
    default_before = sweep.config_key(cfg, "validation", "data")
    explicit = copy.deepcopy(cfg)
    explicit["method"]["params"] = {"policy": load_config(PROJECT_ROOT / "configs" / "c6_initial.yaml")["c6"]}
    explicit_before = sweep.config_key(explicit, "validation", "data")
    path.write_text("after", encoding="utf-8")
    assert sweep.config_key(cfg, "validation", "data") != default_before
    assert sweep.config_key(explicit, "validation", "data") == explicit_before
    explicit["method"]["params"]["policy"]["overlap"] = 0.2
    assert sweep.config_key(explicit, "validation", "data") != explicit_before


@pytest.mark.parametrize("params", [None, {"policy": None}])
def test_null_params_and_null_policy_track_default_policy(tmp_path, monkeypatch, params):
    cfg = load_config(overrides=["method.name=C6"])
    cfg["method"]["params"] = params
    default = tmp_path / "policy.yaml"
    default.write_bytes(b"first\n")
    monkeypatch.setattr(sweep, "DEFAULT_POLICY", default)
    first = sweep.config_key(cfg, "validation", "data")
    default.write_bytes(b"first\r\n")
    assert sweep.config_key(cfg, "validation", "data") == first
    default.write_text("second", encoding="utf-8")
    assert sweep.config_key(cfg, "validation", "data") != first


def test_source_identity_normalizes_platform_paths_and_newlines(tmp_path):
    source = tmp_path / "src" / "trchunk" / "nested" / "module.py"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"x = 1\ny = 2\n")
    linux = tune_c6.source_hashes(tmp_path)
    source.write_bytes(b"x = 1\r\ny = 2\r\n")
    assert tune_c6.source_hashes(tmp_path) == linux
    assert list(linux) == ["src/trchunk/nested/module.py"]
    source.write_bytes(b"x = 3\r\ny = 2\r\n")
    assert tune_c6.source_hashes(tmp_path) != linux


def test_cache_move_reuses_runs_and_preserves_protocol_and_path_history(tmp_path, data_dir, fakes, monkeypatch):
    path, _ = tiny_spec(tmp_path)
    monkeypatch.setattr(tune_c6, "load_tokenizer", lambda *args: WordTokenizer())
    first_cache, second_cache = tmp_path / "first_cache", tmp_path / "second_cache"
    root = tune_c6.tune(path, data_dir=data_dir, output_root=tmp_path / "out",
                        overrides=[f"paths.cache_dir={first_cache}"])
    before = (root / "protocol.json").read_bytes()
    protocol = json.loads(before)
    assert protocol["schema_version"] == 2 and "paths" not in protocol["base"]
    monkeypatch.setattr(sweep, "run", lambda *a, **kw: pytest.fail("Önbellek yolu değişince koşu tekrarlandı"))
    again = tune_c6.tune(path, data_dir=data_dir, output_root=tmp_path / "out",
                         overrides=[f"paths.cache_dir={second_cache}"])
    assert again == root and (root / "protocol.json").read_bytes() == before
    history = [json.loads(line) for line in (root / "invocations.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["paths"]["cache_dir"] for r in history] == [str(first_cache), str(second_cache)]


def test_published_choice_replays_and_matches_live_evaluation_config():
    docs = PROJECT_ROOT / "docs"
    selection = json.loads((docs / "c6_tuning_selection.json").read_text(encoding="utf-8"))
    protocol = json.loads((docs / "c6_tuning_protocol.json").read_text(encoding="utf-8"))
    assert tune_c6.digest(protocol) == selection["protocol_sha256"]
    rows = read_csv(docs / "c6_threshold_search.csv")
    numeric = (*tune_c6.METRICS,)
    rows = [{**r, **{k: float(r[k]) for k in numeric}} for r in rows]
    baseline_hash = tune_c6.digest(load_config(PROJECT_ROOT / "configs/c6_initial.yaml")["c6"])
    baseline = next(r for r in rows if r["policy_sha256"] == baseline_hash)
    replayed = tune_c6.choose(rows, baseline, protocol["spec"]["tolerance_questions"])
    current = load_config(tune_c6.DEFAULT_POLICY)["c6"]
    assert replayed["policy_sha256"] == selection["chosen"]["policy_sha256"] == tune_c6.digest(current)
    assert len(rows) == len(protocol["candidates"]) == 24
    evaluation = load_config(PROJECT_ROOT / "configs/c6_eval.yaml")
    assert evaluation["method"]["name"] == "C6" and evaluation["method"]["params"] == {}
    assert evaluation["retrieval"] == protocol["base"]["retrieval"]
    assert evaluation["features"] == protocol["base"]["features"]
    assert evaluation["seed"] == protocol["base"]["seed"]
    def scientific(c):
        return {k: v for k, v in c["embedding"].items() if k not in ("device", "batch_size")}

    assert scientific(evaluation) == scientific(protocol["base"])


@pytest.mark.parametrize("text", ["Ali bugün geldi. Can yarın gelir.",
                                    "Veritabanı kayıt tutar. Ekmek fırında pişer. " * 4,
                                    "BİRİNCİ BÖLÜM\nMADDE 1- Amaç\n(1) İlk kural.\n(2) İkinci kural.\n"])
def test_calibrated_default_matches_explicit_policy(text):
    from test_c6_adaptive import TopicEmbedder, words

    from trchunk.chunking.adaptive import AdaptiveChunker
    from trchunk.core import Document

    common = {"embedder": TopicEmbedder(), "count_tokens": words, "chunk_size": 10}
    implicit = AdaptiveChunker(**common)
    explicit = AdaptiveChunker(policy=load_config(tune_c6.DEFAULT_POLICY)["c6"], **common)
    doc = Document("d", text)
    assert implicit.chunk_with_decision(doc) == explicit.chunk_with_decision(doc)
