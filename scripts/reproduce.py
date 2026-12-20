# Bu dosya projedeki bütün deneyleri sırayla yeniden çalıştırır ve sonuçları depodaki tablolarla karşılaştırır (#49).
# Sıra: veri doğrulama ve bölme, tarama, C6 eşikleri, doğrulama koşuları, ablasyonlar, istatistik, nihai test, grafikler.
# Mac ve Windows'ta aynı çalışsın diye shell betiği değil Python. Her komut bu Python ile ayrı bir süreçte çalışıyor.
# Sonuçlar results/reproduce altına yazılır, depodaki dosyalara dokunulmaz.
# Yarıda kalırsa aynı komut biten koşuları atlar ve kaldığı yerden devam eder.
# Yanıt üretimi ve judge NVIDIA ekran kartı istiyor. Kart yoksa --no-llm ile yalnız erişim kısmı çalışır.
# Kullanmak için: python scripts/reproduce.py   (adımlar için --list, tek adım için --only sweep, --from final)

import argparse
import csv
import json
import math
import os
import runpy
import subprocess
import sys
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS = PROJECT_ROOT / "docs"
METHODS = ["C1", "C2", "C3", "C4", "C5", "C6"]
VARIANTS = ["full", "a1", "a2", "a3", "a4", "a5"]
LLM_ARGS = ["--set", "llm.enabled=true", "--set", "judge.enabled=true"]

# Koşunun per_question.csv'sindeki erişim sütunları. {k} koşunun top_k değeri.
RETRIEVAL_COLUMNS = {
    "recall_at_k": "evidence_recall_at_{k}",
    "coverage_at_k": "evidence_coverage_at_{k}",
    "precision_at_k": "context_precision_at_{k}",
    "mrr_at_10": "mrr_at_10",
    "ndcg_at_10": "ndcg_at_10",
    "boundary_fragmentation": "boundary_fragmentation",
    "context_chunks": "context_chunks",
    "context_tokens": "context_tokens",
}
ANSWER_COLUMNS = ["abstained", "judge_correctness", "judge_completeness", "judge_faithfulness", "answer"]
SWEEP_COLUMNS = ["recall_at_k", "coverage_at_k", "precision_at_k", "mrr_at_10", "ndcg_at_10",
                 "boundary_fragmentation", "n_chunks", "mean_context_tokens"]
C6_COLUMNS = ["recall_at_k", "coverage_at_k", "mrr_at_10", "ndcg_at_10", "mean_context_tokens", "n_chunks"]
ANALYSIS_FILES = ["bootstrap.csv", "paired.csv", "correlations.csv", "discordance_counts.csv", "discordance_questions.csv"]

# Her kontrolün sonucu buraya ekleniyor, en sonda hepsi birlikte yazılıyor.
checks = []


class Mismatch(Exception):
    pass


class MissingInput(Exception):
    pass


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(path, step):
    # Sonraki adımlar öncekilerin çıktısını okuyor. Dosya yoksa hangi adımın eksik olduğunu söylüyoruz.
    if not Path(path).exists():
        raise MissingInput(f"{path} yok. Önce '{step}' adımını çalıştırın.")
    return Path(path)


def run(args):
    command = [sys.executable, *[str(a) for a in args]]
    print("\n> python " + " ".join(command[1:]), flush=True)
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def finished_run(folder, llm):
    # Koşucu summary.json'ı en son yazıyor, yani summary.json olan klasör bitmiş bir koşu.
    runs = [p.parent for p in sorted(Path(folder).glob("*/summary.json"))]
    if llm:
        runs = [r for r in runs if (r / "judge.yaml").exists()]
    return runs[-1] if runs else None


def run_once(folder, args, llm):
    # Klasörde bitmiş koşu varsa tekrar çalıştırmıyoruz. Böylece yarıda kalan iş kaldığı yerden devam ediyor.
    done = finished_run(folder, llm)
    if done is not None:
        print(f"\nAtlandı, zaten var: {done}", flush=True)
        return done
    run(["-m", "trchunk.run", *args, *(LLM_ARGS if llm else []), "--output-dir", folder])
    return finished_run(folder, llm)


def method_args(method):
    # C6, #37'deki politikayla k=20 koşuyor. Bu ayar ablasyonlardaki tam C6 ile aynı.
    if method == "C6":
        return ["--config", "configs/ablations/full.yaml"]
    return ["--selected", method]


def same_value(ours, reference):
    if ours == reference:
        return True
    # Sayıların son basamağı Mac ve Windows'ta farklı çıkabiliyor, bu kadar küçük farkı aynı sayıyoruz.
    try:
        return math.isclose(float(ours), float(reference), rel_tol=1e-9, abs_tol=1e-12)
    except (TypeError, ValueError):
        return False


def compare_rows(ours, reference, key, columns):
    """Eksik sütun ve yinelenen anahtarları da karşılaştırma farkı olarak bildir."""
    differences = []

    def index(rows, label):
        result = {}
        for number, row in enumerate(rows, start=2):
            absent = [c for c in (*key, *columns) if row.get(c) is None]
            if absent:
                differences.append(f"{label} satır {number}, eksik alanlar {absent}")
                continue
            row_key = tuple(row[k] for k in key)
            if row_key in result:
                differences.append(f"{label} satır {number}, yinelenen anahtar {row_key}")
                continue
            result[row_key] = row
        return result

    ours_by_key = index(ours, "Koşu")
    reference_by_key = index(reference, "Referans")
    missing = set(reference_by_key) ^ set(ours_by_key)
    if missing:
        differences.append(f"{len(missing)} satır yalnız bir tarafta var, ör. {sorted(missing)[0]}")
    for row_key in sorted(set(ours_by_key) & set(reference_by_key)):
        for column in columns:
            value = ours_by_key[row_key].get(column)
            expected = reference_by_key[row_key].get(column)
            if not same_value(value, expected):
                differences.append(f"{'/'.join(row_key)} {column}: {value!r}, depoda {expected!r}")
    return differences


def compare_tables(ours_path, reference_path):
    # Analiz tabloları her seferinde aynı sırayla yazılıyor, satır satır karşılaştırıyoruz.
    ours, reference = read_csv(ours_path), read_csv(reference_path)
    if len(ours) != len(reference) or (ours and list(ours[0]) != list(reference[0])):
        return [f"{Path(ours_path).name}: satır veya sütunlar farklı ({len(ours)} / {len(reference)} satır)"]
    differences = []
    for number, (row, expected) in enumerate(zip(ours, reference), start=2):
        for column in expected:
            if not same_value(row[column], expected[column]):
                differences.append(f"{Path(ours_path).name} satır {number} {column}: {row[column]!r}, depoda {expected[column]!r}")
    return differences


def compare_text(ours_path, reference_path):
    ours = Path(ours_path).read_text(encoding="utf-8").strip()
    reference = Path(reference_path).read_text(encoding="utf-8").strip()
    return [] if ours == reference else [f"{Path(ours_path).name} depodaki {reference_path.name} ile aynı değil"]


def check(name, differences, warn_only=False):
    # Erişim sonuçları birebir aynı olmalı, farklıysa sonraki adımların anlamı kalmıyor ve duruyoruz.
    # Yanıt ve judge sonuçları ekran kartına göre biraz değişebildiği için orada yalnız uyarı veriyoruz.
    if not differences:
        status = "AYNI"
    elif warn_only:
        status = "UYARI"
    else:
        status = "FARKLI"
    checks.append((status, name, len(differences)))
    print(f"\n[{status}] {name}" + (f": {len(differences)} fark" if differences else ""), flush=True)
    for line in differences[:10]:
        print("    " + line)
    if status == "FARKLI":
        raise Mismatch(f"'{name}' depodaki sonuçla tutmuyor, devam edilmedi.")


def check_retrieval(name, folders, reference_path):
    # Koşuların erişim sütunlarını depodaki soru başına tabloyla soru soru karşılaştırıyoruz.
    rows = []
    for method, folder in folders.items():
        k = json.loads((folder / "summary.json").read_text(encoding="utf-8"))["top_k"]
        for row in read_csv(folder / "per_question.csv"):
            values = {name: row[column.format(k=k)] for name, column in RETRIEVAL_COLUMNS.items()}
            rows.append({"method": method, "qid": row["qid"], **values})
    check(name, compare_rows(rows, read_csv(reference_path), ("method", "qid"), list(RETRIEVAL_COLUMNS)))


def check_answers(name, tables_dir, reference_path):
    ours = read_csv(tables_dir / "per_question.csv")
    check(name, compare_rows(ours, read_csv(reference_path), ("method", "qid"), ANSWER_COLUMNS), warn_only=True)


def check_analysis(name, ours_dir, reference_dir, warn_only):
    differences = []
    for file_name in ANALYSIS_FILES:
        differences += compare_tables(ours_dir / file_name, reference_dir / file_name)
    check(name, differences, warn_only=warn_only)


def step_data(options):
    run(["scripts/validate_dataset.py"])
    # make_splits.py data/splits.json'ın üzerine yazıyor. Onun yerine fonksiyonlarını çağırıp sonucu dosyayla karşılaştırıyoruz.
    splitter = runpy.run_path(str(PROJECT_ROOT / "scripts" / "make_splits.py"))
    documents, questions = splitter["load_documents"](), splitter["load_questions"]()
    splits = splitter["split_units"](splitter["make_units"](documents, questions))
    errors = splitter["check_splits"](splits, documents, questions)
    expected = json.loads((PROJECT_ROOT / "data" / "splits.json").read_text(encoding="utf-8"))
    ours = {"seed": splitter["SEED"], **splits}
    check("Bölme (data/splits.json)", errors + ([] if ours == expected else ["kümelerdeki belgeler farklı"]))


def step_sweep(options):
    root = options.output / "sweep"
    run(["-m", "trchunk.sweep", "--output-dir", root, "--selected-output", root / "selected.yaml"])
    table = read_csv(root / "sweeps" / "c1_c5" / "results.csv")
    reference = read_csv(DOCS / "sweep_c1_c5_val.csv")
    check("Tarama tablosu (docs/sweep_c1_c5_val.csv)",
          compare_rows(table, reference, ("method", "chunk_size", "overlap", "top_k"), SWEEP_COLUMNS))
    # Sonraki adımlar configs/selected.yaml'ı kullanıyor, o yüzden seçimin aynı çıkması gerekiyor.
    ours = yaml.safe_load((root / "selected.yaml").read_text(encoding="utf-8"))["methods"]
    expected = yaml.safe_load((PROJECT_ROOT / "configs" / "selected.yaml").read_text(encoding="utf-8"))["methods"]
    check("Seçilen ayarlar (configs/selected.yaml)",
          [f"{m}: {ours[m]['settings']}, depoda {expected[m]['settings']}" for m in expected
           if ours.get(m, {}).get("settings") != expected[m]["settings"]])


def step_c6(options):
    root = options.output / "c6"
    run(["-m", "trchunk.tune_c6", "--output-dir", root])
    # Klasör adında kodun özeti var. Birden fazla varsa en son yazılanı alıyoruz.
    folders = sorted((root / "sweeps").glob("c6_thresholds_v1_*/selection.json"), key=lambda p: p.stat().st_mtime)
    if not folders:
        raise MissingInput(f"{root / 'sweeps'} altında C6 araması sonucu yok.")
    folder = folders[-1].parent
    check("C6 eşik araması (docs/c6_threshold_search.csv)",
          compare_rows(read_csv(folder / "candidates.csv"), read_csv(DOCS / "c6_threshold_search.csv"),
                       ("policy_sha256",), C6_COLUMNS))
    ours = yaml.safe_load((folder / "selected_policy.yaml").read_text(encoding="utf-8"))["c6"]
    expected = yaml.safe_load((PROJECT_ROOT / "configs" / "c6.yaml").read_text(encoding="utf-8"))["c6"]
    check("Seçilen C6 politikası (configs/c6.yaml)", [] if ours == expected else ["politika farklı"])


def c6_top5_summary(options):
    root = options.output / "validation"
    if options.llm:
        return require(root / "c6_top5_summary.json", "validation")
    # k=5 koşusunun summary.json'ında grafiğin istediği bütün alanlar var
    folder = finished_run(root / "C6_k5", llm=False)
    if folder is None:
        raise MissingInput("C6'nın k=5 koşusu yok. Önce 'validation' adımını çalıştırın.")
    return folder / "summary.json"


def step_validation(options):
    root = options.output / "validation"
    folders = {m: run_once(root / m, [*method_args(m), "--split", "val"], options.llm) for m in METHODS}
    check_retrieval("Doğrulama koşuları, erişim (docs/e2e_val)", folders, DOCS / "e2e_val" / "per_question.csv")
    if options.llm:
        run(["scripts/e2e_tables.py", *folders.values(), "--output-dir", root / "tables"])
        check_answers("Doğrulama koşuları, yanıt ve judge", root / "tables", DOCS / "e2e_val" / "per_question.csv")
    if options.llm:
        run(["scripts/replay_c6_top5.py", folders["C6"], "--output", root / "c6_top5_summary.json"])
    else:
        # replay_c6_top5.py answers.jsonl istiyor, o da yalnız yanıt üretilince yazılıyor.
        # Koşucu bağlamı aynı sıralamadan doldurduğu için k=5 koşusu da aynı ilk beş parçayı veriyor.
        run_once(root / "C6_k5", [*method_args("C6"), "--split", "val", "--set", "retrieval.top_k=5"], llm=False)
    ours = json.loads(c6_top5_summary(options).read_text(encoding="utf-8"))
    expected = json.loads((DOCS / "validation_analysis" / "c6_top5_summary.json").read_text(encoding="utf-8"))
    check("C6 ilk beş parça (c6_top5_summary.json)",
          [f"{key}: {ours.get(key)}, depoda {expected[key]}" for key in ("evidence_recall_at_5", "mean_context_tokens")
           if not same_value(ours.get(key), expected[key])])


def step_ablations(options):
    root = options.output / "ablations"
    for variant in VARIANTS:
        run_once(root / variant, ["--config", f"configs/ablations/{variant}.yaml", "--split", "val"], llm=False)
    run(["scripts/ablation_table.py", root, "--output", root / "ablations.md"])
    check("Ablasyonlar (docs/validation_analysis/ablations.md)",
          compare_text(root / "ablations.md", DOCS / "validation_analysis" / "ablations.md"))


def step_analysis(options):
    # --no-llm'de judge puanı olmadığı için istatistikler depodaki soru başına tablodan hesaplanıyor.
    # Bu tablonun erişim sütunlarını doğrulama adımında zaten karşılaştırdık.
    if options.llm:
        per_question = require(options.output / "validation" / "tables" / "per_question.csv", "validation")
    else:
        per_question = DOCS / "e2e_val" / "per_question.csv"
    out = options.output / "analysis"
    run(["scripts/validation_analysis.py", per_question, "--output-dir", out])
    check_analysis("İstatistik, doğrulama (docs/validation_analysis)", out, DOCS / "validation_analysis", options.llm)


def step_final(options):
    root = options.output / "final"
    folders = {m: run_once(root / "methods" / m, [*method_args(m), "--split", "test", "--final"], options.llm)
               for m in METHODS}
    check_retrieval("Nihai test koşuları, erişim (docs/final)", folders, DOCS / "final" / "per_question.csv")
    for variant in VARIANTS:
        run_once(root / "ablations" / variant,
                 ["--config", f"configs/ablations/{variant}.yaml", "--split", "test", "--final"], llm=False)
    run(["scripts/ablation_table.py", root / "ablations", "--final", "--output", root / "ablations.md"])
    check("Nihai ablasyonlar (docs/final/ablations.md)", compare_text(root / "ablations.md", DOCS / "final" / "ablations.md"))
    if options.llm:
        run(["scripts/e2e_tables.py", *folders.values(), "--final", "--output-dir", root / "tables"])
        check_answers("Nihai test koşuları, yanıt ve judge", root / "tables", DOCS / "final" / "per_question.csv")
        per_question = root / "tables" / "per_question.csv"
    else:
        per_question = DOCS / "final" / "per_question.csv"
    run(["scripts/validation_analysis.py", per_question, "--output-dir", root / "analysis"])
    check_analysis("İstatistik, test (docs/final/analysis)", root / "analysis", DOCS / "final" / "analysis", options.llm)


def step_figures(options):
    out = options.output / "figures"
    sweep_table = require(options.output / "sweep" / "sweeps" / "c1_c5" / "results.csv", "sweep")
    if options.llm:
        summary = require(options.output / "validation" / "tables" / "summary.csv", "validation")
    else:
        summary = DOCS / "e2e_val" / "summary.csv"
    run(["scripts/plot_sensitivity.py", sweep_table, "--output-dir", out])
    run(["scripts/plot_results.py", "--summary", summary,
         "--intervals", require(options.output / "analysis" / "bootstrap.csv", "analysis"),
         "--sweep", sweep_table,
         "--ablations", require(options.output / "ablations" / "ablations.md", "ablations"),
         "--c6-top5-summary", c6_top5_summary(options),
         "--output-dir", out])


STEPS = {
    "data": (step_data, "veri setini doğrula, bölmeyi tekrar yap ve data/splits.json ile karşılaştır"),
    "sweep": (step_sweep, "C1-C5 ayar taraması (240 koşu) ve seçilen ayarlar"),
    "c6": (step_c6, "C6 eşik araması (#31) ve seçilen politika"),
    "validation": (step_validation, "C1-C6 doğrulama koşuları (#37) ve C6'nın ilk beş parçası"),
    "ablations": (step_ablations, "tam C6 ve A1-A5, doğrulama (#38)"),
    "analysis": (step_analysis, "bootstrap, eşleştirilmiş testler ve ilişkiler, doğrulama (#39-#41)"),
    "final": (step_final, "C1-C6 ve A1-A5 test kümesinde, tablolar ve istatistik (#47)"),
    "figures": (step_figures, "duyarlılık ve karşılaştırma grafikleri (#45, #46)"),
}


def write_report(output):
    lines = [f"[{status}] {name}" + (f" ({count} fark)" if count else "") for status, name, count in checks]
    if lines:
        output.mkdir(parents=True, exist_ok=True)
        (output / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\nKontroller:\n" + "\n".join("  " + line for line in lines))


def check_gpu():
    # 4-bit yanıt modeli ve judge yalnız NVIDIA kartta çalışıyor. Saatler sonra hata almamak için baştan bakıyoruz.
    import torch
    if not torch.cuda.is_available():
        sys.exit("Hata: NVIDIA ekran kartı bulunamadı. Yanıt üretimi olmadan çalıştırmak için --no-llm ekleyin.")


def main():
    # Windows terminalinde Türkçe karakterler bozulmasın diye
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Bütün deneyleri sırayla yeniden çalıştırır (#49).")
    parser.add_argument("--list", action="store_true", help="adımları göster, çalıştırma")
    parser.add_argument("--only", choices=list(STEPS), help="yalnız bu adımı çalıştır")
    parser.add_argument("--from", dest="start", choices=list(STEPS), help="bu adımdan başlayıp sona kadar çalıştır")
    parser.add_argument("--no-llm", dest="llm", action="store_false", help="yanıt üretimi ve judge olmadan, yalnız erişim")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "results" / "reproduce")
    options = parser.parse_args()
    options.output = options.output.resolve()

    names = list(STEPS)
    if options.only:
        names = [options.only]
    elif options.start:
        names = names[names.index(options.start):]
    if options.list:
        for name in STEPS:
            print(f"{name:11} {STEPS[name][1]}")
        return

    # Betikler göreli yollarla (data/, configs/) çalışıyor, o yüzden her şeyi depo kökünden çalıştırıyoruz.
    os.chdir(PROJECT_ROOT)
    if options.llm and {"validation", "final"} & set(names):
        check_gpu()
    try:
        for name in names:
            print(f"\n===== {name}: {STEPS[name][1]} =====", flush=True)
            STEPS[name][0](options)
    except (Mismatch, MissingInput) as error:
        write_report(options.output)
        sys.exit(f"Hata: {error}")
    except subprocess.CalledProcessError as error:
        write_report(options.output)
        sys.exit(f"Hata: komut {error.returncode} koduyla durdu. Aynı komutla tekrar çalıştırınca bitenler atlanır.")
    write_report(options.output)


if __name__ == "__main__":
    main()
