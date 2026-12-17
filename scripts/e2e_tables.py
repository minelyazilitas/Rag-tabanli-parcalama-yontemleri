"""C1-C6 uçtan uca koşularını tek yerde toplar, yöntem / kategori / soru türü tablolarını yazar (#37).

    python scripts/e2e_tables.py results/<C1 koşusu> ... results/<C6 koşusu> --output-dir docs/e2e_val
    python scripts/e2e_tables.py results/final/methods/* --final --output-dir docs/final   # test (#47)

Koşular python -m trchunk.run ile llm.enabled=true ve judge.enabled=true açıkken yapılmış olmalı.
Yazılanlar (--output-dir):
    per_question.csv     yöntem x soru, k'dan bağımsız sütun adlarıyla (recall_at_k ...); #39 bootstrap,
                         #41 ilişki, #42 hata analizi ve #46 grafikleri bunu okur
    summary.csv          yöntem başına bir satır (koşunun summary.json'ından)
    by_category.csv      yöntem x belge kategorisi (yapisal / duz / karma)
    by_question_type.csv yöntem x soru türü (tek_parca / cok_cumle / bolumler_arasi / cevapsiz)
    tables.md            aynı tabloların okunur hali (PR açıklaması için)

Grup ortalamaları koşucuyla aynı kurallarla hesaplanır: retrieval metrikleri yalnız ölçülen (dışlanmamış)
sorularda; doğruluk ve bilgi tamlığı cevaplı sorularda, cevapsızlarda doğruluk ayrı sütunda; kaçınma
oranları trchunk.evaluation.abstention ile, belirsiz yanıtlar oranlara katılmadan. Bütün soruları
kapsayan grup koşunun kendi özetiyle karşılaştırılır; tutmazsa tablo yazılmaz.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import yaml

from trchunk.evaluation.abstention import abstention_metrics

METHODS = ("C1", "C2", "C3", "C4", "C5", "C6")
CATEGORIES = ("yapisal", "duz", "karma")
QUESTION_TYPES = ("tek_parca", "cok_cumle", "bolumler_arasi", "cevapsiz")
JUDGE = ("judge_correctness", "judge_completeness", "judge_faithfulness")
# Koşular bu ayarlarda aynı olmalı; yoksa yöntem farkı ayar farkıyla karışır
SHARED = (("retrieval", "scope"), ("retrieval", "context_budget"), ("embedding", "model"), ("embedding", "revision"),
          ("llm", "model"), ("llm", "revision"), ("llm", "quantization"), ("llm", "temperature"),
          ("llm", "max_new_tokens"), ("judge", "model"), ("judge", "revision"), ("judge", "quantization"))
# Soru başına tabloda kalan sütunlar; {k} koşunun top_k'sı
PER_QUESTION = {
    "qid": "qid", "doc_id": "doc_id", "category": "category", "question_type": "question_type",
    "excluded": "excluded", "exclusion_reason": "exclusion_reason",
    "recall_at_k": "evidence_recall_at_{k}", "coverage_at_k": "evidence_coverage_at_{k}",
    "precision_at_k": "context_precision_at_{k}", "mrr_at_10": "mrr_at_10", "ndcg_at_10": "ndcg_at_10",
    "boundary_fragmentation": "boundary_fragmentation",
    "unbudgeted_recall_at_k": "unbudgeted_evidence_recall_at_{k}",
    "context_chunks": "context_chunks", "context_tokens": "context_tokens", "budget_cut": "budget_cut",
    "abstained": "abstained", "answer_truncated": "answer_truncated",
    **{c: c for c in JUDGE},
    "input_tokens": "input_tokens", "output_tokens": "output_tokens", "generation_seconds": "generation_seconds",
    "answer": "answer",
}
RETRIEVAL = ("recall_at_k", "coverage_at_k", "precision_at_k", "mrr_at_10", "ndcg_at_10")
TEXT = {"qid", "doc_id", "category", "question_type", "exclusion_reason", "answer"}
BOOLEAN = {"excluded", "budget_cut", "abstained", "answer_truncated"}
INTEGER = {"context_chunks", "context_tokens", "input_tokens", "output_tokens", *JUDGE}


def _value(column: str, raw: str) -> Any:
    """CSV metnini koşucunun yazdığı türe geri çevirir; boş hücre None (ölçülmedi / belirsiz)."""
    if column in TEXT:
        return raw
    if raw is None or raw == "":
        return None
    if column in BOOLEAN:
        if raw not in ("True", "False"):
            raise ValueError(f"{column}: True/False beklenirken {raw!r}")
        return raw == "True"
    if column in INTEGER:
        return int(float(raw))
    number = float(raw)
    if not math.isfinite(number):
        raise ValueError(f"{column}: sonlu olmayan değer {raw!r}")
    return number


def load_run(folder: Path) -> dict[str, Any]:
    """Bir koşu klasörünü okur: ayarlar, özet ve k'dan bağımsız adlarla soru satırları."""
    folder = Path(folder)
    for name in ("config.yaml", "summary.json", "per_question.csv", "answers.jsonl", "judge.yaml"):
        if not (folder / name).exists():
            raise FileNotFoundError(f"{folder}: {name} yok; koşu llm.enabled=true ve judge.enabled=true ile yapılmalı")
    cfg = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    k = summary["top_k"]
    with open(folder / "per_question.csv", encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))
    missing = {pattern.format(k=k) for pattern in PER_QUESTION.values()} - set(raw_rows[0] if raw_rows else ())
    if missing:
        raise ValueError(f"{folder}: per_question.csv'de eksik sütunlar: {', '.join(sorted(missing))}")
    rows = [{name: _value(name, r[pattern.format(k=k)]) for name, pattern in PER_QUESTION.items()} for r in raw_rows]
    return {"folder": folder, "cfg": cfg, "summary": summary, "method": summary["method"], "rows": rows}


def check_runs(runs: list[dict[str, Any]], final: bool = False) -> list[str]:
    """Koşular karşılaştırılabilir mi; değilse ValueError. Uyarıları (ör. farklı commit) döndürür.

    final=True yalnız test bölümünün nihai koşularını (#47, --split test --final) kabul eder.
    """
    methods = [r["method"] for r in runs]
    if len(set(methods)) != len(methods):
        raise ValueError(f"Aynı yöntem birden çok kez verilmiş: {methods}")
    first = runs[0]
    for run in runs:
        if run["summary"]["split"] != first["summary"]["split"]:
            raise ValueError(f"{run['folder'].name}: bölüm {run['summary']['split']}, diğerleri {first['summary']['split']}")
        if final and (run["summary"]["split"] != "test" or not run["cfg"]["run_info"].get("final")):
            raise ValueError(f"{run['folder'].name}: --final yalnız --split test --final koşularıyla kullanılır")
        if not final and run["summary"]["split"] == "test":
            raise ValueError("Test bölümü #47'ye ayrılmış; nihai tablolar için --final verin")
        for section, key in SHARED:
            if run["cfg"][section][key] != first["cfg"][section][key]:
                raise ValueError(f"{run['folder'].name}: {section}.{key} = {run['cfg'][section][key]!r}, "
                                 f"{first['folder'].name} ile farklı ({first['cfg'][section][key]!r})")
        if [r["qid"] for r in run["rows"]] != [r["qid"] for r in first["rows"]]:
            raise ValueError(f"{run['folder'].name}: soru listesi {first['folder'].name} ile aynı değil")
    warnings = []
    commits = {r["cfg"]["run_info"].get("commit") for r in runs}
    if len(commits) > 1:
        warnings.append(f"koşular farklı commit'lerden: {', '.join(sorted(str(c) for c in commits))}")
    dirty = [r["folder"].name for r in runs if r["cfg"]["run_info"].get("dirty")]
    if dirty:
        warnings.append(f"kaydedilmemiş değişiklikle koşulmuş: {', '.join(dirty)}")
    return warnings


def _mean(values: list[Any]) -> float | None:
    present = [float(v) for v in values if v is not None]
    return sum(present) / len(present) if present else None


def group_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Bir soru grubunun ortalamaları; koşucunun ve judge'ın özetiyle aynı tanımlar."""
    measured = [r for r in rows if not r["excluded"]]
    answerable = [r for r in rows if r["question_type"] != "cevapsiz"]
    unanswerable = [r for r in rows if r["question_type"] == "cevapsiz"]
    abstention = abstention_metrics([{**r, "evidence_in_context": r["recall_at_k"] == 1} for r in rows])
    return {
        "questions": len(rows), "evaluated_questions": len(measured),
        **{m: _mean([r[m] for r in measured]) for m in RETRIEVAL},
        "mean_context_tokens": _mean([r["context_tokens"] for r in rows]),
        "answerable_questions": len(answerable), "unanswerable_questions": len(unanswerable),
        "mean_judge_correctness": _mean([r["judge_correctness"] for r in answerable]),
        "mean_judge_completeness": _mean([r["judge_completeness"] for r in answerable]),
        "mean_judge_faithfulness": _mean([r["judge_faithfulness"] for r in rows]),
        "mean_judge_correctness_unanswerable": _mean([r["judge_correctness"] for r in unanswerable]),
        "correct_abstention_rate": abstention["correct_abstention_rate"],
        "false_abstention_rate": abstention["false_abstention_rate"],
        "false_abstention_rate_with_evidence": abstention["false_abstention_rate_with_evidence"],
        "undecided_answers": abstention["undecided_answers"],
    }


# Bütün soruları kapsayan grup, koşunun kendi özetindeki bu değerleri vermeli
CHECKED = {"recall_at_k": "evidence_recall_at_{k}", "coverage_at_k": "evidence_coverage_at_{k}",
           "mrr_at_10": "mrr_at_10", "ndcg_at_10": "ndcg_at_10", "mean_context_tokens": "mean_context_tokens",
           "mean_judge_correctness": "mean_judge_correctness", "mean_judge_completeness": "mean_judge_completeness",
           "mean_judge_faithfulness": "mean_judge_faithfulness",
           "mean_judge_correctness_unanswerable": "mean_judge_correctness_unanswerable",
           "correct_abstention_rate": "correct_abstention_rate", "false_abstention_rate": "false_abstention_rate",
           "undecided_answers": "undecided_answers"}


def verify_against_summary(run: dict[str, Any], overall: dict[str, Any]) -> None:
    k = run["summary"]["top_k"]
    for ours, theirs in CHECKED.items():
        expected = run["summary"].get(theirs.format(k=k))
        got = overall[ours]
        same = (expected is None and got is None) or (
            expected is not None and got is not None and math.isclose(got, expected, rel_tol=1e-9, abs_tol=1e-9))
        if not same:
            raise ValueError(f"{run['folder'].name}: {ours} soru tablosundan {got}, summary.json'da {expected}")


def build_tables(runs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    order = {m: i for i, m in enumerate(METHODS)}
    runs = sorted(runs, key=lambda r: order.get(r["method"], len(order)))
    per_question, summary, by_category, by_type = [], [], [], []
    for run in runs:
        s = run["summary"]
        settings = {"method": run["method"], "chunk_size": s["chunk_size"], "overlap": s["overlap"], "top_k": s["top_k"]}
        overall = group_metrics(run["rows"])
        verify_against_summary(run, overall)
        summary.append({**settings, **overall, "n_chunks": s["n_chunks"], "mean_chunk_tokens": s["mean_chunk_tokens"],
                        "mean_generation_seconds": s["mean_generation_seconds"],
                        "answer_truncated_rate": s["answer_truncated_rate"], "judge_failed": s.get("judge_failed"),
                        "run": run["folder"].name})
        per_question += [{"method": run["method"], "top_k": s["top_k"], **r} for r in run["rows"]]
        for category in CATEGORIES:
            rows = [r for r in run["rows"] if r["category"] == category]
            if rows:
                by_category.append({"method": run["method"], "category": category, **group_metrics(rows)})
        for question_type in QUESTION_TYPES:
            rows = [r for r in run["rows"] if r["question_type"] == question_type]
            if rows:
                by_type.append({"method": run["method"], "question_type": question_type, **group_metrics(rows)})
    return {"per_question": per_question, "summary": summary, "by_category": by_category, "by_question_type": by_type}


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    # utf-8-sig: Excel Türkçe karakterleri doğru açsın (koşucuyla aynı)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)


def _fmt(value: Any, percent: bool = False) -> str:
    if value is None:
        return "–"
    if isinstance(value, bool) or isinstance(value, int):
        return str(value)
    return f"{value:.0%}" if percent else f"{value:.3f}".replace(".", ",")


MD_COLUMNS = (("questions", "Soru"), ("recall_at_k", "Recall@k"), ("mrr_at_10", "MRR@10"),
              ("mean_context_tokens", "Bağlam token"), ("mean_judge_correctness", "Doğruluk"),
              ("mean_judge_completeness", "Tamlık"), ("mean_judge_faithfulness", "Bağlılık"),
              ("mean_judge_correctness_unanswerable", "Doğruluk (cevapsız)"),
              ("correct_abstention_rate", "Doğru kaçınma"), ("false_abstention_rate", "Yanlış kaçınma"),
              ("undecided_answers", "Belirsiz"))


def markdown(tables: dict[str, list[dict[str, Any]]]) -> str:
    def table(rows, first, title):
        head = [title, *(label for _, label in MD_COLUMNS)]
        lines = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] + ["---:"] * len(MD_COLUMNS)) + "|"]
        for r in rows:
            cells = [first(r)]
            for key, _ in MD_COLUMNS:
                value = r[key]
                if key == "mean_context_tokens" and value is not None:
                    cells.append(f"{value:.0f}")
                else:
                    cells.append(_fmt(value, percent=key.endswith("_rate")))
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)

    def setting(r):
        # C6'nın chunk_size'ı politikanın üst sınırı; boyut belgeye göre seçiliyor
        size = "uyarlamalı" if r["method"] == "C6" else f"{r['chunk_size']} token"
        return f"{r['method']} ({size}, %{r['overlap'] * 100:.0f}, k={r['top_k']})"
    parts = [
        "Doğruluk, tamlık: cevaplı sorular; bağlılık: hepsi (0-2). Recall@k bütçeli bağlamla, MRR tam sıralamayla.",
        "Kaçınma oranlarına kalıpla karar verilemeyen (belirsiz) yanıtlar katılmaz; sayısı son sütunda.",
        "## Yöntemler", table(tables["summary"], setting, "Yöntem (boyut, overlap, k)"),
        "## Belge kategorisine göre",
        table(tables["by_category"], lambda r: f"{r['method']} · {r['category']}", "Yöntem · kategori"),
        "## Soru türüne göre",
        table(tables["by_question_type"], lambda r: f"{r['method']} · {r['question_type']}", "Yöntem · soru türü"),
    ]
    return "\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="koşu klasörleri (her yöntemden bir tane)")
    parser.add_argument("--output-dir", type=Path, default=Path("docs/e2e_val"))
    parser.add_argument("--final", action="store_true", help="test bölümünün nihai koşuları (#47)")
    args = parser.parse_args(argv)
    runs = [load_run(folder) for folder in args.runs]
    for warning in check_runs(runs, final=args.final):
        print(f"UYARI: {warning}")
    tables = build_tables(runs)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_csv(args.output_dir / f"{name}.csv", rows)
    (args.output_dir / "tables.md").write_text(markdown(tables), encoding="utf-8")
    print(f"{len(runs)} koşu, {len(tables['per_question'])} soru satırı -> {args.output_dir}")


if __name__ == "__main__":
    main()
