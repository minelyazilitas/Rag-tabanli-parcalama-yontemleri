# Doğrulama kümesinde ablasyon ve istatistiksel analiz

Ablasyonlar, tam C6 ile A1–A5 varyantlarını karşılaştırır. Diğer tablolar #37’nin [soru başına C1–C6 sonuçlarından](../e2e_val/per_question.csv) üretildi. Doğrulama kümesi 12 belge ve 69 soru içeriyor. Erişim metriklerinde 58 cevaplı soru kullanıldı.

## C6 ablasyonları

[Sonuç tablosu](ablations.md), 20 parçaya ve 2048 token bağlam bütçesine kadar yapılan erişim koşularını karşılaştırıyor. Bayraklar [A1–A5 ayar dosyalarında](../../configs/ablations) tanımlı.

```sh
for variant in full a1 a2 a3 a4 a5; do
  python -m trchunk.run --config "configs/ablations/$variant.yaml" --split val --output-dir "results/ablations/$variant"
done
python scripts/ablation_table.py results/ablations
```

## Belge bootstrap’i ve yöntem karşılaştırmaları

[Bootstrap tablosu](bootstrap.csv) yöntem geneli ve belge kategorisi için soru ağırlıklı ortalama, soru ve belge sayısı ve %95 yüzdelik güven aralığı verir. Her ölçüm için veri bulunan belgelerden 10.000 kez iadeli örnek alındı (seed 491). Çekilen belgenin ölçülen bütün soruları birlikte kullanıldı. Boş puanlar ölçümden çıkarıldı. Bir metrik tek bir belgede ölçülmüşse güven aralığı boş.

| Yöntem | Recall@20 | %95 güven aralığı |
|---|---:|---:|
| C1 | 0,849 | [0,735, 0,951] |
| C2 | 0,860 | [0,783, 0,939] |
| C3 | 0,874 | [0,779, 0,956] |
| C4 | 0,864 | [0,791, 0,936] |
| C5 | 0,854 | [0,772, 0,940] |
| C6 | 0,860 | [0,783, 0,939] |

[Eşleştirilmiş test tablosu](paired.csv) 15 yöntem çiftini kapsar. Her metrik için iki yöntemde de puanı olan sorular eşleştirildi. Etki, özgün ölçekte `A − B` ortalama farkı ve `(A > B sayısı − A < B sayısı) / eşleşme sayısı` olarak verildi. İkinci ölçü, eşit puanları paydada tutar. Yüksek değerin tercih edildiği yön metriğe göre değişir.

Farkın %95 güven aralığı eşleştirilmiş belge bootstrap’iyle hesaplandı. İki yönlü p-değeri için her belgenin bütün soru farklarının işaretleri birlikte çevrildi. Doğrulama kümesinde olası tüm işaret düzenleri değerlendirildi. Daha büyük kümelerde betik Monte Carlo örneklemesi yapar. Holm düzeltmesi her metrikteki yöntem çiftlerine ayrı uygulandı.

| Karşılaştırma | Recall@20 farkı (yüzde puan) | %95 güven aralığı (yüzde puan) | p | Holm p |
|---|---:|---:|---:|---:|
| C4 − C6 | +0,38 | [−3,51, +3,14] | 0,906 | 1,000 |
| C5 − C6 | −0,61 | [−3,24, +1,73] | 0,625 | 1,000 |

Doğrulama verisinde Holm sonrası hiçbir karşılaştırmada p < 0,05 çıkmadı. Güven aralıkları tek tek tahminlere ait. Küme ayar seçiminde de kullanıldığı için bulgular doğrulama kümesi kapsamında yorumlanmalı.

## Erişim ve yanıt doğruluğu

[Spearman tablosu](correlations.csv), Recall ve Coverage ile judge doğruluk ve kaynağa bağlılık puanlarının ilişkisini yöntem ve belge kategorisi bazında verir. Katsayılar betimseldir. İki değişkenden biri sabitse katsayı boş. Yöntem genelinde Recall ile doğruluk arasındaki ρ değerleri 0,249 (C3) ile 0,501 (C4) arasında. C1’in kaynağa bağlılık puanı bu karşılaştırmada sabit.

[Sayım tablosu](discordance_counts.csv) ve [soru listesi](discordance_questions.csv) 28 tam kanıtlı yanlış yanıt (`Recall = 1`, doğruluk puanı 0), 15 kısmi kanıtlı yanlış yanıt (`Coverage > 0`, `Recall < 1`, doğruluk puanı 0) ve 6 kanıtsız doğru yanıt (`Coverage = 0`, doğruluk puanı 2) içeriyor. Sayılar yöntem-soru eşleşmelerini gösterir.

```sh
python scripts/validation_analysis.py docs/e2e_val/per_question.csv
python scripts/validation_analysis.py results/<C1-koşusu> results/<C2-koşusu>
```

Betik beş CSV’yi varsayılan olarak `results/validation_analysis/` altında yazar. Birleştirilmiş CSV’de bulunmayan bütçe kesintisi öncesi Coverage ve Precision ile kaynakta örtülemeyen kanıt sayısı, ham koşu klasörleri verildiğinde işlenir.
