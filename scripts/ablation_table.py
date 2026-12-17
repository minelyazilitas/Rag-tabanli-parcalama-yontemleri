"""Altı C6 doğrulama koşusundan ortak ablasyon tablosu üretir (#88)."""

import argparse
import csv
import json
from pathlib import Path

import yaml

VARIANTS = {
    "full": (None, "Tam C6"),
    "a1": ("structural_boundaries", "A1 · Yapısal sınırlar"),
    "a2": ("semantic_transitions", "A2 · Anlamsal geçiş"),
    "a3": ("adaptive_size", "A3 · Uyarlanabilir boyut"),
    "a4": ("overlap", "A4 · Örtüşme"),
    "a5": ("strategy_selection", "A5 · Belgeye göre yöntem"),
}


def read_runs(root: Path, final: bool = False) -> list[dict]:
    """final=True: test bölümünün nihai koşuları (#47); yoksa doğrulama koşuları (#88)."""
    split = "test" if final else "validation"
    runs = []
    for variant, (component, label) in VARIANTS.items():
        summaries = sorted((root / variant).glob("*/summary.json"))
        if len(summaries) != 1:
            raise ValueError(f"{root / variant}: tam olarak bir tamamlanmış koşu bekleniyor, bulunan {len(summaries)}")
        path = summaries[0]
        summary = json.loads(path.read_text(encoding="utf-8"))
        cfg = yaml.safe_load(path.with_name("config.yaml").read_text(encoding="utf-8"))
        info = cfg.pop("run_info")
        flags = cfg["method"]["params"].pop("components", {})
        expected = {component: False} if component else {}
        if (flags != expected or summary["method"] != "C6" or summary["split"] != split
                or bool(info.get("final")) != final):
            raise ValueError(f"{path.parent}: C6 {split} koşusu ve {expected} bileşen ayarı bekleniyor")
        if any(summary[key] != cfg["retrieval"][key] for key in ("top_k", "scope", "context_budget")):
            raise ValueError(f"{path.parent}: koşu özeti ve erişim ayarları eşleşmiyor")
        with path.with_name("per_question.csv").open(encoding="utf-8-sig", newline="") as stream:
            cohort = sorted((r["qid"], r["doc_id"], r["excluded"]) for r in csv.DictReader(stream))
        if not cohort or len(cohort) != summary["questions"]:
            raise ValueError(f"{path.parent}: koşu özeti ve soru sayısı eşleşmiyor")
        if runs and (cfg != runs[0]["cfg"] or cohort != runs[0]["cohort"]):
            raise ValueError(f"{path.parent}: ortak ayarlar veya sorular tam C6 koşusuyla eşleşmiyor")
        runs.append(dict(label=label, summary=summary, cfg=cfg, cohort=cohort, final=final))
    return runs


def markdown(runs: list[dict]) -> str:
    baseline = runs[0]["summary"]
    k = baseline["top_k"]
    recall = f"evidence_recall_at_{k}"
    coverage = f"evidence_coverage_at_{k}"
    precision = f"context_precision_at_{k}"
    final = runs[0].get("final", False)
    scope = f"tüm {'test' if final else 'doğrulama'} belgelerinde" if baseline["scope"] == "corpus" else "sorunun kendi belgesinde"
    settings = (f"{baseline['documents']} belge, {baseline['evaluated_questions']} cevaplı soru, "
                f"{scope} arama, k={k}, bağlam bütçesi {baseline['context_budget']} token.")
    lines = [
        "# C6 ablasyonları (test kümesi, nihai)" if final else "# C6 ablasyonları", "", settings, "",
        "Her satırda aynı C6 politikasının bir bileşeni kapatıldı. "
        "Recall farkı, varyant eksi tam C6 olarak yüzde puan cinsinden verildi. "
        "Bağlam token ortalaması cevaplı ve cevapsız bütün soruları kapsar.", "",
        f"| Koşu | Recall@{k} | Recall farkı (yp) | Coverage@{k} | Precision@{k} | MRR@10 | nDCG@10 | "
        "Ort. parçalanma | Parça | Ort. bağlam token |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for run in runs:
        row = run["summary"]
        delta = "—" if row is baseline else f"{100 * (row[recall] - baseline[recall]):+.2f}"
        cells = [run["label"], f"{row[recall]:.4f}", delta]
        cells += [f"{row[key]:.4f}" if row[key] is not None else "—"
                  for key in (coverage, precision, "mrr_at_10", "ndcg_at_10", "boundary_fragmentation")]
        cells += [str(row["n_chunks"]), f"{row['mean_context_tokens']:.0f}"]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "", "A2 kapatıldığında anlamsal geçişe dayalı yöntem ve boyut kuralları birlikte etkilenir. "
        "A3 sabit 256 token hedefi kullanır. A5, yöntem seçimini C2’ye sabitler ve uyarlanabilir boyutu korur.",
        "", "Bu altı koşuda erişim ölçüldü. Yanıt üretimi ve judge puanlaması "
        + ("C1–C6 nihai karşılaştırmasında yer alır." if final else "#37’nin karşılaştırmasında yer alır."), "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="full ve a1–a5 sonuç dizinlerini içeren klasör")
    parser.add_argument("--output", type=Path, default=Path("results/ablations/table.md"))
    parser.add_argument("--final", action="store_true", help="test bölümünün nihai koşuları (#47, --split test --final)")
    args = parser.parse_args()
    try:
        report = markdown(read_runs(args.root, final=args.final))
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"Ablasyon tablosu: {args.output}")


if __name__ == "__main__":
    main()
