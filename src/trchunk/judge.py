"""Bir koşunun yanıtlarını LLM-as-a-Judge ile puanlar (#35).

    python -m trchunk.judge results/<koşu klasörü>                 # llm.enabled=true ile koşulmuş olmalı
    python -m trchunk.judge results/<a> results/<b> --set judge.max_retries=3
    python -m trchunk.run --selected C2 --split val --set llm.enabled=true --set judge.enabled=true   # tek adımda

Koşu klasörüne yazılanlar:
    judgments.jsonl    soru x ölçüt başına puan, gerekçe, ham çıktılar, deneme sayısı (insan karşılaştırması #44 okur)
    judge.yaml         puanlayan modelin ayarları, prompt özeti, commit
    per_question.csv   judge_correctness / judge_completeness / judge_faithfulness sütunları (0-2, boş: atlandı/alınamadı)
    summary.csv/json   ortalamalar: doğruluk cevaplı ve cevapsız sorularda ayrı; puan alınamayan sayısı

Aynı klasör yeniden puanlanırsa sütunlar ve dosyalar üzerine yazılır. Ölçütler ve kararlar:
trchunk/evaluation/judge.py.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from trchunk.config import add_config_args, config_from_args
from trchunk.evaluation.judge import CRITERIA, PROMPT_SHA, Judge, Judgment
from trchunk.run import _git_commit, write_csv


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _mean(values: list[int | None]) -> float | None:
    present = [v for v in values if v is not None]
    return sum(present) / len(present) if present else None


def summarize(records: list[dict[str, Any]], judgments: list[dict[str, Judgment]]) -> dict[str, Any]:
    answerable = [j for r, j in zip(records, judgments) if r["question_type"] != "cevapsiz"]
    unanswerable = [j for r, j in zip(records, judgments) if r["question_type"] == "cevapsiz"]
    flat = [j for item in judgments for j in item.values()]
    return {
        "mean_judge_correctness": _mean([j["correctness"].score for j in answerable]),
        "mean_judge_correctness_unanswerable": _mean([j["correctness"].score for j in unanswerable]),
        "mean_judge_completeness": _mean([j["completeness"].score for j in answerable]),
        "mean_judge_faithfulness": _mean([j["faithfulness"].score for j in judgments]),
        "judge_scored": sum(j.score is not None for j in flat),
        "judge_skipped": sum(j.skipped for j in flat),
        "judge_failed": sum(not j.skipped and j.score is None for j in flat),
        "judge_retried": sum(len(j.raw) > 1 for j in flat),
        "judge_seconds": sum(j.seconds for j in flat),
    }


def check_folder(folder: Path, judge_model: str) -> None:
    """Puanlanabilir mi: yanıtlar var ve klasörün kendi config.yaml'ındaki üreteç puanlayandan farklı."""
    folder = Path(folder)
    if not (folder / "answers.jsonl").exists():
        raise FileNotFoundError(f"{folder}: answers.jsonl yok; koşu llm.enabled=true ile yapılmalı")
    generator = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))["llm"]["model"]
    if generator == judge_model:
        raise ValueError(f"{folder}: yanıtlar {judge_model} ile üretilmiş; puanlayan model farklı olmalı")


def score_run(folder: Path, judge: Judge, *, judge_cfg: dict[str, Any] | None = None,
              log: Callable[[str], None] = print) -> dict[str, Any]:
    """Klasördeki answers.jsonl'ı puanlar, sonuç dosyalarını günceller; özete eklenen değerleri döndürür."""
    folder = Path(folder)
    check_folder(folder, judge.model_name)
    answers_path = folder / "answers.jsonl"
    records = [json.loads(line) for line in answers_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = _read_csv(folder / "per_question.csv")
    if [r["qid"] for r in records] != [r["qid"] for r in rows]:
        raise ValueError(f"{folder}: answers.jsonl ile per_question.csv aynı soruları aynı sırada içermiyor")

    started = datetime.now()
    judgments = []
    for i, record in enumerate(records, start=1):
        item = judge.score_item(record)
        judgments.append(item)
        shown = " ".join(f"{c[:4]}={'-' if j.score is None else j.score}" for c, j in item.items())
        log(f"[{i}/{len(records)}] {record['qid']} {shown}")
    judge.llm.unload()

    with open(folder / "judgments.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for record, item in zip(records, judgments):
            for j in item.values():
                f.write(json.dumps({"qid": record["qid"], "criterion": j.criterion, "score": j.score, "reason": j.reason,
                                    "skipped": j.skipped, "error": j.error, "attempts": len(j.raw), "raw": list(j.raw),
                                    "input_tokens": j.input_tokens, "output_tokens": j.output_tokens,
                                    "seconds": round(j.seconds, 3)}, ensure_ascii=False) + "\n")
    for row, item in zip(rows, judgments):
        row.update({f"judge_{c}": item[c].score for c in CRITERIA})
    write_csv(folder / "per_question.csv", rows)

    added = {"judge_model": judge.model_name, "judge_revision": judge.llm.revision, "judge_prompt_sha": PROMPT_SHA,
             **summarize(records, judgments)}
    summary_csv = _read_csv(folder / "summary.csv")[0]
    write_csv(folder / "summary.csv", [{**summary_csv, **added}])
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    (folder / "summary.json").write_text(json.dumps({**summary, **added}, ensure_ascii=False, indent=2), encoding="utf-8")
    info = {"judge": judge_cfg, "model": judge.model_name, "revision": judge.llm.revision, "prompt_sha": PROMPT_SHA,
            "max_retries": judge.max_retries, "started_at": started.isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"), **_git_commit()}
    with open(folder / "judge.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(info, f, allow_unicode=True, sort_keys=False)
    return added


def main(argv: list[str] | None = None) -> None:
    parser = add_config_args(argparse.ArgumentParser(prog="python -m trchunk.judge", description=__doc__,
                                                     formatter_class=argparse.RawDescriptionHelpFormatter))
    parser.add_argument("folders", nargs="+", type=Path, help="koşu klasörleri (answers.jsonl içeren)")
    args = parser.parse_args(argv)
    cfg = config_from_args(args)
    # Üreteç güncel ayardan değil, her klasörün kendi config.yaml'ından denetlenir (#148); hepsi model
    # yüklenmeden, puanlamaya başlamadan önce: ikinci klasör hatalıysa birincinin saati boşa gitmesin.
    judge = Judge.from_config(cfg, generator_model=None)
    for folder in args.folders:
        check_folder(folder, judge.model_name)
    for folder in args.folders:
        added = score_run(folder, judge, judge_cfg=cfg["judge"], log=lambda message: print(message, flush=True))
        means = {k: v for k, v in added.items() if k.startswith("mean_") and v is not None}
        print(f"{folder.name}: " + ", ".join(f"{k.removeprefix('mean_judge_')}={v:.3f}" for k, v in means.items())
              + f"; alınamayan {added['judge_failed']}, tekrar sorulan {added['judge_retried']}", flush=True)


if __name__ == "__main__":
    main()
