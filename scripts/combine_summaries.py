# Bu dosya koşucunun (python -m trchunk.run) ürettiği özet tablolarını tek bir CSV dosyasında birleştirir.
# Her sonuç klasöründeki summary.csv okunuyor, hangi koşudan geldiği belli olsun diye ilk sütuna klasör adı yazılıyor.
# Klasör yerine doğrudan summary.csv dosyası da verilebilir.
# Kullanmak için: python scripts/combine_summaries.py results/<c1> results/<c2> results/<c3> --output results/c1_c3_val.csv

import argparse
import csv
from pathlib import Path


def find_summary(path):
    path = Path(path)
    summary = path if path.is_file() else path / "summary.csv"
    # Yanlışlıkla per_question.csv gibi başka bir dosya verilirse onu özet sanmasın
    if summary.name != "summary.csv":
        raise ValueError(f"{path}: yalnız summary.csv birleştirilebilir")
    if not summary.exists():
        raise FileNotFoundError(f"{path}: summary.csv yok")
    return summary


def combine(paths):
    rows, seen = [], set()
    for path in paths:
        summary = find_summary(path)
        folder = summary.parent.name
        # Aynı koşu iki kez verilirse tabloda iki kez görünmesin
        if summary.resolve() in seen:
            raise ValueError(f"{folder} iki kez verilmiş")
        seen.add(summary.resolve())
        # Koşucu dosyayı Excel'de Türkçe karakterler bozulmasın diye utf-8-sig ile yazıyor
        with open(summary, encoding="utf-8-sig", newline="") as f:
            found = list(csv.DictReader(f))
        if not found:
            raise ValueError(f"{summary}: özet tablosu boş")
        # Başlıktan fazla değer olan satırda csv fazlalığı None anahtarına koyuyor, eksikte de None yazıyor
        for row in found:
            if None in row or None in row.values():
                raise ValueError(f"{summary}: başlıkla değer sayısı tutmayan satır var")
        rows += [{"folder": folder, **row} for row in found]
    return rows


def write_csv(rows, output):
    # Farklı yöntemlerin sütunları farklı olabiliyor, hepsini ilk görüldükleri sırayla alıyoruz
    columns = []
    for row in rows:
        columns += [key for key in row if key not in columns]
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    return columns


def main():
    parser = argparse.ArgumentParser(description="Koşu özetlerini tek CSV'de birleştirir")
    parser.add_argument("runs", nargs="+", type=Path, help="Sonuç klasörleri veya summary.csv dosyaları")
    parser.add_argument("--output", type=Path, default=Path("results/c1_c3_val.csv"))
    args = parser.parse_args()
    rows = combine(args.runs)
    columns = write_csv(rows, args.output)
    print(f"{len(rows)} satır, {len(columns)} sütun -> {args.output}")


if __name__ == "__main__":
    main()
