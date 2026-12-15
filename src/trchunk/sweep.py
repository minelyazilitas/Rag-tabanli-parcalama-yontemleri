"""Ayar taraması: bir dosyada listelenen konfigürasyonları sırayla koşar, yöntem başına birini seçer (#77).

    python -m trchunk.sweep --config configs/sweep.yaml --list     # ne koşulacak, ne tamam
    python -m trchunk.sweep --config configs/sweep.yaml            # kaldığı yerden devam eder

Çıktı results/sweeps/<name>/:
    runs/<koşu klasörü>/   koşucunun (trchunk.run) normal çıktısı
    manifest.jsonl         tamamlanan konfigürasyonlar (anahtar -> koşu klasörü)
    results.csv            bütün koşuların özeti tek tabloda; recall_at_k gibi k'dan bağımsız adlarla
Tarama eksiksizse seçilen ayarlar configs/selected.yaml'a yazılır ve koşucuda şöyle kullanılır:
    python -m trchunk.run --selected C3 --split val

Kaldığı yerden devam: bir koşu ancak bittikten sonra manifest'e yazılır; yarıda kesilen koşu baştan
yapılır. Anahtar, sonucu etkileyen ayarların ve bölümdeki belge/soru içeriğinin özetidir; veri ya da
ortak ayar değişirse eski sonuç sayılmaz, yeniden koşulur. Kod değişikliği anahtara girmez: tabloda
commit sütunu vardır, birden çok commit varsa uyarılır (--restart hepsini yeniden koşar).

Seçim kuralı sonuçlardan önce ayar dosyasında yazılıdır (selection). Yalnız train/validation.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from trchunk.chunking.adaptive import DEFAULT_POLICY
from trchunk.config import PROJECT_ROOT, SELECTED_CONFIG, load_config
from trchunk.evaluation.judge import judge_enabled
from trchunk.run import SPLITS, load_split, run, write_csv

SPEC_KEYS = {"name", "base", "split", "runs", "selection"}
IGNORED_SECTIONS = ("paths", "llm", "judge", "cost")  # retrieval sonucunu etkilemeyen ayarlar (açıksa: config_key)
AT_K = {"recall_at_k": "evidence_recall_at_{k}", "coverage_at_k": "evidence_coverage_at_{k}",
        "precision_at_k": "context_precision_at_{k}", "unbudgeted_recall_at_k": "unbudgeted_evidence_recall_at_{k}",
        "unbudgeted_coverage_at_k": "unbudgeted_evidence_coverage_at_{k}",
        "unbudgeted_precision_at_k": "unbudgeted_context_precision_at_{k}"}

CACHED_TIMINGS = {"chunk_seconds", "embed_seconds", "index_seconds", "indexing_seconds",
                  "search_seconds", "mean_query_ms", "embedded_computed", "embedded_from_cache"}


def load_spec(path: Path) -> dict[str, Any]:
    spec = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or not {"name", "runs"} <= set(spec) or set(spec) - SPEC_KEYS:
        raise ValueError(f"{path}: name ve runs zorunlu; izin verilen anahtarlar: {', '.join(sorted(SPEC_KEYS))}")
    spec.setdefault("split", "validation")
    if SPLITS.get(spec["split"]) not in ("train", "validation"):
        raise ValueError("Tarama yalnız train/validation bölümünde yapılır; test #47'ye ayrılmış")
    spec["split"] = SPLITS[spec["split"]]
    spec["base"] = Path(path).parent / spec.get("base", "base.yaml")
    tolerance = (spec.setdefault("selection", {}) or {}).get("tolerance_questions", 0)
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or tolerance < 0:
        raise ValueError("selection.tolerance_questions negatif olmayan bir sayı olmalı")
    spec["selection"] = {"tolerance_questions": tolerance}
    return spec


def expand(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """runs bloklarını tek tek ayarlara açar: [{"method.name": "C1", "chunking.chunk_size": 256, ...}, ...]."""
    out, seen = [], set()
    for block in spec["runs"]:
        if not isinstance(block, dict) or not block:
            raise ValueError("runs içindeki her blok 'bolum.anahtar: deger' sözlüğü olmalı")
        values = [v if isinstance(v, list) else [v] for v in block.values()]
        for combo in itertools.product(*values):
            settings = dict(zip(block, combo))
            ident = json.dumps(settings, sort_keys=True, ensure_ascii=False)
            if ident in seen:
                raise ValueError(f"Aynı konfigürasyon iki kez listelenmiş: {ident}")
            seen.add(ident)
            out.append(settings)
    if not out:
        raise ValueError("Taramada hiç konfigürasyon yok")
    return out


def data_hash(data_dir: Path, split: str) -> str:
    docs, questions = load_split(data_dir, split)
    raw = json.dumps([[d.doc_id, d.category, d.text] for d in docs.values()] + questions, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def config_key(cfg: dict[str, Any], split: str, data: str) -> str:
    relevant = {k: v for k, v in cfg.items() if k not in IGNORED_SECTIONS}
    # Maliyet ölçümü ya da yanıt üretimi istendiyse bunlarsız tamamlanmış koşu yerine geçmez
    if cfg["cost"]["measure_timings"]:
        relevant["cost"] = cfg["cost"]
    if cfg["llm"]["enabled"]:
        relevant["llm"] = cfg["llm"]
    if judge_enabled(cfg):  # bölümü olmayan eski ayarlar kapalı sayılır
        relevant["judge"] = cfg["judge"]
    # Açık politika zaten relevant içindedir; kullanılmayan varsayılan dosyanın
    # değişmesi (ör. kalibrasyon sonunda seçimi uygulamak) bu koşuyu geçersiz kılmaz.
    params = cfg["method"].get("params") or {}
    uses_default = cfg["method"]["name"].upper() == "C6" and params.get("policy") is None
    policy = hashlib.sha256(DEFAULT_POLICY.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if uses_default else None
    raw = json.dumps([relevant, split, data, policy], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def read_manifest(root: Path) -> dict[str, Path]:
    """Anahtar -> tamamlanmış koşu klasörü. Yarım satır (kesinti) ve silinmiş klasör yok sayılır."""
    path, done = root / "manifest.jsonl", {}
    if not path.exists():
        return done
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        folder = root / "runs" / row["folder"]
        if (folder / "summary.json").exists():
            done[row["key"]] = folder
    return done


def table_row(folder: Path, settings: dict[str, Any]) -> dict[str, Any]:
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    info = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))["run_info"]
    k = summary["top_k"]
    at_k = {name: summary[pattern.format(k=k)] for name, pattern in AT_K.items()}
    skip = {p.format(k=k) for p in AT_K.values()} | {"exclusions", "metric_counts", "source_incomplete_questions"}
    if not summary.get("timings_measured"):  # önbellekli süreler yöntemin maliyeti değil, önbelleğin doluluğu
        skip |= CACHED_TIMINGS
    return {"folder": folder.name, **{key: v for key, v in summary.items() if key not in skip}, **at_k,
            "commit": info["commit"], "dirty": info["dirty"], "settings": json.dumps(settings, ensure_ascii=False)}


def select(rows: list[dict[str, Any]], tolerance_questions: float) -> dict[str, dict[str, Any]]:
    """Yöntem başına: en iyi bütçeli Recall'a tolerans içinde yakın ayarlardan en az token'lı olan."""
    chosen = {}
    for method in sorted({r["method"] for r in rows}):
        own = [r for r in rows if r["method"] == method and r["recall_at_k"] is not None]
        if not own:
            raise ValueError(f"{method}: ölçülebilen soru yok, ayar seçilemez")
        best = max(r["recall_at_k"] for r in own)
        # Kayan nokta payı: ortalamaların farkı tam sınırda yanlış tarafa düşmesin
        close = [r for r in own if best - r["recall_at_k"] < tolerance_questions / r["evaluated_questions"] - 1e-12
                 or r["recall_at_k"] == best]
        chosen[method] = min(close, key=lambda r: (r["mean_context_tokens"], -(r["mrr_at_10"] or 0), r["n_chunks"], r["run"]))
        chosen[method] = {**chosen[method], "best_recall_at_k": best, "equivalent_configs": len(close)}
    return chosen


def write_selected(path: Path, spec: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    tolerance = spec["selection"]["tolerance_questions"]
    chosen = select(rows, tolerance)
    scores = ("recall_at_k", "best_recall_at_k", "coverage_at_k", "mrr_at_10", "ndcg_at_10", "mean_context_tokens",
              "mean_context_chunks", "n_chunks", "equivalent_configs")
    body = {
        "sweep": {"name": spec["name"], "split": spec["split"], "configs": len(rows), "tolerance_questions": tolerance,
                  "evaluated_questions": rows[0]["evaluated_questions"], "commits": sorted({str(r["commit"]) for r in rows})},
        "methods": {m: {"settings": json.loads(r["settings"]),
                        "scores": {s: round(r[s], 4) if isinstance(r[s], float) else r[s] for s in scores}}
                    for m, r in chosen.items()},
    }
    header = ("# python -m trchunk.sweep tarafından yazılır, elle düzenlemeyin (#77).\n"
              "# Kullanım: python -m trchunk.run --selected C1 --split val\n"
              "# Kural: en iyi bütçeli Recall'a tolerance_questions sorudan az uzak ayarlardan LLM'e en az token gönderen.\n")
    path.write_text(header + yaml.safe_dump(body, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return chosen


def sweep(spec: dict[str, Any], *, data_dir: Path, output_root: Path, selected_output: Path | None = None,
          restart: bool = False, list_only: bool = False, log: Callable[[str], None] = print) -> list[dict[str, Any]]:
    """Eksik konfigürasyonları koşar, tabloyu yazar; hepsi tamamsa seçimi yazar. Tablo satırlarını döndürür."""
    root = output_root / "sweeps" / spec["name"]
    data = data_hash(data_dir, spec["split"])
    plan = []
    for settings in expand(spec):
        cfg = load_config(spec["base"], [f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in settings.items()])
        plan.append((config_key(cfg, spec["split"], data), settings, cfg))
    done = {} if restart else read_manifest(root)
    log(f"{spec['name']}: {len(plan)} konfigürasyon, {sum(key in done for key, _, _ in plan)} tamam")
    if list_only:
        for key, settings, _ in plan:
            log(f"  [{'x' if key in done else ' '}] {' '.join(f'{k}={v}' for k, v in settings.items())}")
        return []

    root.mkdir(parents=True, exist_ok=True)
    failed = []
    for i, (key, settings, cfg) in enumerate(plan, start=1):
        if key in done:
            continue
        label = " ".join(f"{k.split('.')[-1]}={v}" for k, v in settings.items())
        try:
            folder = run(cfg, spec["split"], data_dir=data_dir, output_root=root / "runs", argv=["sweep", spec["name"]])
        except Exception as error:  # bir ayarın hatası gece boyu süren taramayı durdurmasın; sonda raporlanır
            failed.append((label, error))
            log(f"[{i}/{len(plan)}] {label}: HATA {type(error).__name__}: {error}")
            continue
        with open(root / "manifest.jsonl", "a", encoding="utf-8", newline="\n") as f:
            # Satır sonu başta: önceki yazım yarıda kesildiyse bu kayıt o yarım satıra yapışmasın
            f.write("\n" + json.dumps({"key": key, "folder": folder.name, "settings": settings}, ensure_ascii=False))
        done[key] = folder
        row = table_row(folder, settings)
        log(f"[{i}/{len(plan)}] {datetime.now():%H:%M:%S} {label}: recall={row['recall_at_k']:.4f} "
            f"token={row['mean_context_tokens']:.0f}" if row["recall_at_k"] is not None else f"[{i}/{len(plan)}] {label}")

    rows = [table_row(done[key], settings) for key, settings, _ in plan if key in done]
    if rows:
        write_csv(root / "results.csv", rows)
        log(f"Tablo: {root / 'results.csv'} ({len(rows)} satır)")
    if len({r["commit"] for r in rows}) > 1:
        log("UYARI: sonuçlar birden çok commit'ten; kod değiştiyse --restart ile yeniden koşun")
    if failed:
        raise RuntimeError(f"{len(failed)} konfigürasyon hata verdi, ayar seçilmedi: " + "; ".join(f"{n} ({e})" for n, e in failed))
    if selected_output is not None:
        for method, r in write_selected(selected_output, spec, rows).items():
            log(f"  {method}: {r['chunk_size']} token, overlap {r['overlap']}, k={r['top_k']} -> recall {r['recall_at_k']:.4f} "
                f"(en iyi {r['best_recall_at_k']:.4f}), {r['mean_context_tokens']:.0f} token")
        log(f"Seçilen ayarlar: {selected_output}")
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m trchunk.sweep", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "configs" / "sweep.yaml")
    parser.add_argument("--list", action="store_true", help="koşmadan konfigürasyonları ve durumlarını göster")
    parser.add_argument("--restart", action="store_true", help="tamamlananları da yeniden koş")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "results", help="sonuç kökü (varsayılan: results)")
    parser.add_argument("--selected-output", type=Path, default=SELECTED_CONFIG)
    args = parser.parse_args(argv)
    sweep(load_spec(args.config), data_dir=args.data_dir, output_root=args.output_dir, selected_output=args.selected_output,
          restart=args.restart, list_only=args.list, log=lambda message: print(message, flush=True))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(f"Hata: {error}")
