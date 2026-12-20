# Karma form puanları ile judge puanlarının uyumu (#94)

## Örneklem ve yöntem

Doğrulama kümesindeki 414 yanıttan yöntem ve soru türüne göre dengeli
100 yanıt seçildi. Altı yöntem ve dört soru türünün oluşturduğu 24 grubun
her birinde dört veya beş yanıt var. Kör formdaki kayıtlar `review_id`
üzerinden anahtarla, ardından yöntem ve soru kimliğiyle judge tablosuyla
eşleştirildi. Betik yanıt metnini de kontrol eder.

Üç ölçütteki 300 kararın 242'sinde mevcut model değerlendirmeleri aynıydı.
38 kararda 4–1 veya 3–1 çoğunluğu kullanıldı. Kalan 20 kararı üç kişi
aralarında paylaşarak inceledi. Bu nedenle tablodaki `mixed_judge` sonuçları
karma form ile judge arasındaki uyumu ölçer. Bağımsız insan değerlendirmesini
veya kişiler arası uyumu ölçmez. İnsanların incelediği alt küme,
anlaşmazlık olan kayıtlardan seçildiği için örneklemin tamamını temsil etmez.

Puanlar 0, 1 veya 2 olarak okunur. Hem `insan_` ön ekli hem de ön eksiz
sütunlar varsa ön ekli olan kullanılır. Boş hücreler sıfır sayılmaz.
Formdaki 53 boş hücre ve judge tarafında karşılığı eksik bir tamlık puanı
çıkarılınca 246 geçerli çift kalır. Her ölçüt için birebir uyum oranı ve
karesel ağırlıklı Cohen kappa katsayısı bu çiftlerden hesaplanır.

## Sonuçlar

| Ölçüt | n | Eksik çift | Birebir uyum | Weighted Kappa |
|---|---:|---:|---:|---:|
| Doğruluk | 100 | 0 | %84,00 | 0,8232 |
| Bilgi tamlığı | 73 | 27 | %61,64 | 0,6543 |
| Kaynağa bağlılık | 73 | 27 | %53,42 | 0,0530 |

Doğrulukta birebir uyum en yüksek, kaynağa bağlılıkta ise kappa en düşüktür.
Bu değerler yalnızca seçilen doğrulama örneklemini tanımlar.

## Yeniden hesaplama

Özgün formu ve ona ait eşleştirme anahtarını yerel olarak kullanın.
Aşağıdaki örnekte formun dosya adı CSV çıktısındaki `first` alanını belirler.

```sh
python scripts/human_judge_agreement.py --source mixed --forms form_normalized.csv --key issue-93-eslestirme-anahtari.csv --judge docs/e2e_val/per_question.csv --output results/human_judge_agreement.csv
```

Bağımsız insan formları için varsayılan `--source human` seçeneğini kullanın.
Farklı kaynak türlerini ayrı çalıştırın. Ham formları ve anahtarı depoya eklemeyin.

## Testler

```bash
python -m pytest tests/test_human_judge_agreement.py
python -m ruff check .
```
