"""C6 kural eşiklerini doğrulamada ara, seçilmiş C1–C5 ile karşılaştır (#31).

python -m trchunk.tune_c6 --list
python -m trchunk.tune_c6 --set paths.cache_dir=cache/c6_review --apply

Kalite: ortak k ve bağlam bütçesinde bütçeli Evidence Recall. Başlangıç C6'nın
Recall'ı korunur; en iyiye tolerance_questions sorudan az uzak adaylardan en az
bağlam token'ı kullanan seçilir. Eşitlik: MRR, parça sayısı, politika hash'i.
LLM üretimi/maliyet zamanlaması yapılmaz. Maliyet ölçütü gerçek bağlam token'ıdır.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import math
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import yaml

from trchunk import sweep as sweeper
from trchunk.chunking.adaptive import DEFAULT_POLICY, AdaptiveChunker
from trchunk.config import PROJECT_ROOT, load_config
from trchunk.retrieval import Embedder
from trchunk.run import load_split, write_csv
from trchunk.text.tokens import load_tokenizer, set_tokenizer

DEFAULT_SEARCH = PROJECT_ROOT / "configs" / "c6_search.yaml"
RUNTIME_OVERRIDES = {"paths.cache_dir", "embedding.device", "embedding.batch_size"}
AXES = ("structural_density", "table_ratio", "topic_transition_density")
METRICS = ("top_k", "context_budget", "evaluated_questions", "recall_at_k", "coverage_at_k", "mrr_at_10",
           "ndcg_at_10", "mean_context_tokens", "mean_context_chunks", "n_chunks")


def digest(value) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def source_hashes(project_root: Path) -> dict[str, str]:
    """Aynı Python kaynakları Windows CRLF ve POSIX LF ile aynı özeti verir."""
    return {p.relative_to(project_root).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in sorted((project_root / "src" / "trchunk").rglob("*.py"))}


def candidates(initial: dict, grid: dict) -> list[dict]:
    """Kural sırasını/bileşenleri koruyan, benzersiz politika listesi; başlangıç her zaman ilk."""
    if set(grid) != {*AXES, "profiles"} or any(not isinstance(v, list) or not v for v in grid.values()):
        raise ValueError("Izgara üç eşik ve boş olmayan profiles listesi içermeli")

    def item(policy, **parameters):
        AdaptiveChunker(policy=policy)  # geçersiz ızgara model yüklenmeden reddedilir
        return {"policy": policy, "policy_sha256": digest(policy), "parameters": parameters}

    out = [item(copy.deepcopy(initial), profile="initial_policy")]
    seen = {out[0]["policy_sha256"]}
    for values in itertools.product(*(grid[k] for k in AXES), grid["profiles"]):
        structural, table, topic, profile = values
        policy = copy.deepcopy(initial)
        by_name = {r["name"]: r for r in policy["strategy_rules"]}
        for name, feature, value in zip(("structural_document", "table_document", "topic_transitions"), AXES,
                                        (structural, table, topic)):
            by_name[name]["when"][feature]["gte"] = value
        policy["default_chunk_size"] = profile["default_size"]
        sizes = {r["name"]: r for r in policy["size_rules"]}
        sizes["frequent_transitions"]["chunk_size"] = profile["frequent_size"]
        sizes["long_stable_document"]["chunk_size"] = profile["stable_size"]
        policy["semantic"].update(threshold_mode=profile["threshold_mode"], threshold=profile["threshold"])
        candidate = item(policy, **dict(zip(AXES, (structural, table, topic))), profile=profile["name"])
        if candidate["policy_sha256"] not in seen:
            out.append(candidate)
            seen.add(candidate["policy_sha256"])
    return out


def choose(rows: list[dict], baseline: dict, tolerance: float) -> dict:
    """Başlangıç kalitesini koru, en iyiye yakın adaylarda bağlam maliyetini azalt."""
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance_questions sonlu ve negatif olmayan bir sayı olmalı")
    n = baseline["evaluated_questions"]
    if n < 1 or baseline["recall_at_k"] is None:
        raise ValueError("Kalite seçimi için ölçülebilen soru gerekli")
    if any(r["evaluated_questions"] != n for r in rows):
        raise ValueError("Adaylar aynı soru kümesinde karşılaştırılmalı")
    feasible = [r for r in rows if r["recall_at_k"] is not None
                and r["recall_at_k"] >= baseline["recall_at_k"] - 1e-12]
    if not feasible:
        raise ValueError("Başlangıç kalitesini koruyan aday yok")
    best = max(r["recall_at_k"] for r in feasible)
    close = [r for r in feasible if r["recall_at_k"] == best or best - r["recall_at_k"] < tolerance / n - 1e-12]
    selected = min(close, key=lambda r: (r["mean_context_tokens"], -r["mrr_at_10"], r["n_chunks"], r["policy_sha256"]))
    return {**selected, "best_recall_at_k": best, "feasible_candidates": len(feasible), "equivalent_candidates": len(close)}


def prepare(path: Path, overrides: list[str]) -> tuple[dict, dict, dict, list[dict]]:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    if spec["split"] != "validation":
        raise ValueError("Bu protokol yalnız validation kullanır; test kümesi kabul edilmez")
    cfg = load_config(path.parent / spec["base"], overrides)
    if cfg["llm"]["enabled"] or cfg["cost"]["measure_timings"]:
        raise ValueError("Eşik araması yalnız retrieval içindir; llm.enabled/cost.measure_timings false olmalı")
    if any(item.partition("=")[0].strip() not in RUNTIME_OVERRIDES for item in overrides):
        raise ValueError("Bu protokolde --set yalnız paths.cache_dir, embedding.device ve embedding.batch_size kabul eder")
    tolerance = spec["tolerance_questions"]
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance_questions sonlu ve negatif olmayan bir sayı olmalı")
    cfg["retrieval"].update(top_k=spec["top_k"], context_budget=spec["context_budget"])
    selected = yaml.safe_load((path.parent / spec["selected_configs"]).read_text(encoding="utf-8"))
    if set(selected["methods"]) != {"C1", "C2", "C3", "C4", "C5"}:
        raise ValueError("Seçilmiş C1–C5 ayarları gerekli")
    if any(m["settings"]["retrieval.top_k"] != spec["top_k"] for m in selected["methods"].values()):
        raise ValueError("Ortak Recall karşılaştırması için C1–C5 ve C6 aynı k'yı kullanmalı")
    initial = load_config(path.parent / spec["initial_policy"])["c6"]
    return spec, cfg, selected, candidates(initial, spec["grid"])


def decision_records(cfg: dict, data_dir: Path, policies: dict[str, dict]) -> list[dict]:
    docs, _ = load_split(data_dir, "validation")
    emb = cfg["embedding"]
    set_tokenizer(load_tokenizer(emb["model"], emb.get("revision")))
    embedder = Embedder.from_config(cfg)
    records = []
    try:
        for variant, policy in policies.items():
            chunker = AdaptiveChunker(policy=policy, embedder=embedder, **cfg["features"])
            for doc in docs.values():
                records.append({"variant": variant, **asdict(chunker.select(doc))})
    finally:
        if embedder.cache is not None:
            embedder.cache.close()
        embedder.unload()
    return records


def tune(path: Path, *, data_dir: Path, output_root: Path, overrides: list[str], apply: bool = False,
         policy_output: Path = DEFAULT_POLICY, list_only: bool = False) -> Path | None:
    """C6 adaylarını doğrulama kümesinde karşılaştırır ve istenirse seçilen politikayı uygular."""
    spec, cfg, references, plan = prepare(path, overrides)
    if apply and policy_output == DEFAULT_POLICY and (path.parent / spec["base"]).resolve() != PROJECT_ROOT / "configs/base.yaml":
        raise ValueError("Varsayılan politikayı uygulamak için ortak configs/base.yaml kullanılmalı")
    print(f"{len(plan)} C6 politikası + 5 seçilmiş referans; yalnız validation", flush=True)
    if list_only:
        for candidate in plan:
            print(candidate["policy_sha256"][:12], candidate["parameters"])
        return None
    # Kaynak kodu değiştiğinde eski deneyler sessizce kullanılmaz. C6'nın seçilmiş
    # varsayılan dosyası kaynak özetine girmez; açık politika her koşuda kayıtlıdır.
    sources = source_hashes(PROJECT_ROOT)
    # Yollar bilimsel ayar değildir. Çalışma zamanı yolları ayrı, eklemeli
    # kayıtta tutulur; önbellek taşınınca eski protokol/sonuçlar değiştirilmez.
    scientific_base = {k: v for k, v in cfg.items() if k != "paths"}
    protocol = {"schema_version": 2, "spec": spec, "base": scientific_base, "references": references, "candidates": plan,
                "data_sha256": sweeper.data_hash(data_dir, "validation"), "sources": sources}
    protocol_sha = digest(protocol)
    name = spec["name"] + "_" + protocol_sha[:12]
    root = output_root / "sweeps" / name
    root.mkdir(parents=True, exist_ok=True)
    (root / "protocol.json").write_text(json.dumps(protocol, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (root / "invocations.jsonl").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"started_at": datetime.now().isoformat(), "paths": cfg.get("paths", {})},
                                ensure_ascii=False) + "\n")
    base_path = root / "base.yaml"
    base_path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    blocks = [m["settings"] for m in references["methods"].values()]
    blocks += [{"method.name": "C6", "method.params": {"policy": c["policy"]}} for c in plan]
    sweep_spec = {"name": name, "base": base_path, "split": "validation", "runs": blocks,
                  "selection": {"tolerance_questions": spec["tolerance_questions"]}}
    rows = sweeper.sweep(sweep_spec, data_dir=data_dir, output_root=output_root)
    c6_rows = []
    for row in rows:
        if row["method"] == "C6":
            policy = json.loads(row["settings"])["method.params"]["policy"]
            candidate = next(c for c in plan if c["policy_sha256"] == digest(policy))
            c6_rows.append({**row, **candidate})
    baseline = next(r for r in c6_rows if r["policy_sha256"] == plan[0]["policy_sha256"])
    chosen = choose(c6_rows, baseline, spec["tolerance_questions"])
    summary_rows = [{"method": r["method"], "variant": "selected_C1_C5", **{k: r[k] for k in METRICS},
                     "folder": r["folder"]} for r in rows if r["method"] != "C6"]
    summary_rows += [{"method": "C6", "variant": variant, **{k: row[k] for k in METRICS}, "folder": row["folder"]}
                     for variant, row in (("initial", baseline), ("tuned", chosen))]
    write_csv(root / "comparison.csv", summary_rows)
    write_csv(root / "candidates.csv", [{"policy_sha256": r["policy_sha256"], **r["parameters"],
                                       **{k: r[k] for k in METRICS}, "folder": r["folder"]} for r in c6_rows])
    records = decision_records(cfg, data_dir, {"initial": baseline["policy"], "tuned": chosen["policy"]})
    (root / "decisions.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    selection = {"protocol_sha256": protocol_sha, "baseline": {k: baseline[k] for k in METRICS},
                 "chosen": {k: chosen[k] for k in (*METRICS, "policy_sha256", "best_recall_at_k", "feasible_candidates",
                                                  "equivalent_candidates", "parameters", "policy", "folder")},
                 "distributions": {v: dict(Counter(r["method"] for r in records if r["variant"] == v))
                                   for v in ("initial", "tuned")}}
    (root / "selection.json").write_text(json.dumps(selection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    policy_text = "# 31. görevde doğrulama kümesinde seçildi; protokol: configs/c6_search.yaml\n" + yaml.safe_dump(
        {"c6": chosen["policy"]}, allow_unicode=True, sort_keys=False)
    (root / "selected_policy.yaml").write_text(policy_text, encoding="utf-8")
    if apply:
        policy_output.write_text(policy_text, encoding="utf-8")
    print(f"Seçim: {chosen['policy_sha256'][:12]}, Recall={chosen['recall_at_k']:.4f}, "
          f"token={chosen['mean_context_tokens']:.1f}; kayıtlar: {root}", flush=True)
    return root


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=DEFAULT_SEARCH)
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "results")
    parser.add_argument("--set", action="append", default=[], metavar="ANAHTAR=DEGER")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--apply", action="store_true", help="Tamamlanmış seçimi configs/c6.yaml'a uygula")
    args = parser.parse_args(argv)
    tune(args.config, data_dir=args.data_dir, output_root=args.output_dir, overrides=args.set,
         list_only=args.list, apply=args.apply)


if __name__ == "__main__":
    main()
