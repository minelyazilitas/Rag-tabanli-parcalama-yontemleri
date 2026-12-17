# Test kümesinde nihai deneyler (#47)

Test kümesine yalnız burada, bir kez bakıldı. Ayarlar doğrulama kümesinde seçildi ve değiştirilmedi:
C1–C5 için `configs/selected.yaml` (128 token, k=20), C6 için #37'deki politika ve k=20
(`configs/ablations/full.yaml`), A1–A5 için `configs/ablations/a1–a5.yaml`. Test kümesi 12 belge ve
66 soru içeriyor (56 cevaplı, 10 cevapsız). Bölümler `data/splits.json` (seed 42).

Bir istisna: koşucudan önceki ilk FAISS duman testi bölüm ayrımı yapmadan 66 test sorusunu da içerdi
(PR #134). O testte yalnız bütün soruların toplu Recall@5 değerine bakıldı, ona göre ayar seçilmedi.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [tables.md](tables.md) | Yöntem, belge kategorisi ve soru türü tabloları |
| [summary.csv](summary.csv), [by_category.csv](by_category.csv), [by_question_type.csv](by_question_type.csv) | Aynı tabloların CSV'si |
| [per_question.csv](per_question.csv) | Yöntem × soru, k'dan bağımsız sütunlar (#48–#50 bunu okur) |
| [ablations.md](ablations.md) | Tam C6 ve A1–A5, yalnız erişim (#38'in doğrulamadaki protokolüyle aynı) |
| [analysis/](analysis) | Belge bootstrap'i, eşleştirilmiş testler (Holm), Spearman ilişkileri, uyumsuz sorular |

Ham koşu klasörleri (`answers.jsonl`, `judgments.jsonl` dahil) `results/final/` altında; belge metni içerdikleri
için depoya konmadı.

## Kaynak bilgisi

Her koşunun `config.yaml` dosyasındaki `run_info` alanı commit'i, `dirty` bayrağını, komutu ve ortamı tutar.
On iki koşunun hepsi aynı commit'ten (e883679), kaydedilmemiş değişiklik olmadan, `--split test --final` ile yapıldı.
Judge puanlamasında başarısız soru yok.

| | Model | Revizyon | Nicemleme |
|---|---|---|---|
| Embedding | BAAI/bge-m3 | 5617a9f61b028005a4858fdac845db406aefb181 | – |
| Yanıt | Qwen/Qwen3-4B-Instruct-2507 | cdbee75f17c01a7cc42f958dc650907174af0554 | 4-bit, greedy |
| Judge | Qwen/Qwen3-8B | b968826d9c46dd6066d109eabc6255188de91218 | 4-bit, greedy |

Seed 491 (ayarlar ve bootstrap). Ortam: Python 3.11.8, torch 2.14.1+cu126, transformers 5.23.0,
sentence-transformers 6.3.0, faiss-cpu 1.16.0, bitsandbytes 0.51.0, accelerate 1.16.0, numpy 2.4.6,
tokenizers 0.23.3, NVIDIA GeForce RTX 4060 Laptop GPU, Windows.

## Komutlar

```sh
for m in C1 C2 C3 C4 C5; do
  python -m trchunk.run --selected $m --split test --final --set llm.enabled=true --set judge.enabled=true --output-dir results/final/methods
done
python -m trchunk.run --config configs/ablations/full.yaml --split test --final --set llm.enabled=true --set judge.enabled=true --output-dir results/final/methods
for v in full a1 a2 a3 a4 a5; do
  python -m trchunk.run --config "configs/ablations/$v.yaml" --split test --final --output-dir "results/final/ablations/$v"
done
python scripts/e2e_tables.py results/final/methods/* --final --output-dir docs/final
python scripts/ablation_table.py results/final/ablations --final --output docs/final/ablations.md
python scripts/validation_analysis.py docs/final/per_question.csv --output-dir docs/final/analysis
```

## Özet

| Yöntem | Recall@20 [%95 GA] | MRR@10 | Bağlam token | Doğruluk [%95 GA] | Tamlık | Bağlılık |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 0,905 [0,823, 0,972] | 0,803 | 2042 | 1,393 [1,145, 1,646] | 1,143 | 1,918 |
| C2 | 0,923 [0,865, 0,975] | 0,786 | 1947 | 1,536 [1,286, 1,780] | 1,143 | 1,961 |
| C3 | 0,940 [0,875, 0,985] | 0,833 | 1987 | 1,482 [1,236, 1,736] | 1,000 | 1,904 |
| C4 | 0,940 [0,878, 0,991] | 0,812 | 1979 | 1,536 [1,321, 1,750] | 1,071 | 1,961 |
| C5 | 0,935 [0,880, 0,978] | 0,791 | 1983 | 1,482 [1,238, 1,712] | 1,161 | 1,900 |
| C6 | 0,929 [0,876, 0,974] | 0,799 | 1964 | 1,554 [1,281, 1,800] | 1,143 | 1,800 |

Güven aralıkları 10.000 tekrarlı belge bootstrap'iyle. 15 yöntem çiftinde, Holm düzeltmesinden sonra
yalnız bir fark p < 0,05: C1 kanıtı C3'ten daha çok parçaya bölüyor (sınır parçalanması farkı +0,20, Holm p = 0,029).
Recall ve judge puanlarında anlamlı fark yok; 12 belgeyle güven aralıkları geniş.
