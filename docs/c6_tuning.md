# 31 — C6 eşik araması

## Sonuçlardan önce belirlenen protokol

`configs/c6_search.yaml` üç kural eşiğinde ikişer değer ve üç boyut/semantik
profilini birleştirir: 24 benzersiz politika. Başlangıç politikası
`configs/c6_initial.yaml` içinde sabittir ve adaylara dahildir. Kural sırası,
bileşen anahtarları, overlap, özellik çıkarımındaki kosinüs eşiği/pencere ve
uzun belge koşulu değiştirilmez. Profillerin semantik eşikleri, C4 alt yönteminin
parçalama eşiğidir; belge özelliğindeki kosinüs eşiğinden ayrıdır.

Yalnız doğrulama bölümü kullanılır. C1–C5'in `configs/selected.yaml` içindeki
seçilmiş ayarları aynı makinede, aynı embedding modeli/tokenizer/revizyonuyla
yeniden çalıştırılır. Referansların hepsinde k=10 olduğu için C6 da k=10 ve
2048 **embedding token'ı** bağlam bütçesiyle değerlendirilir. Recall@5 ile
Recall@10 aynı sütunda karşılaştırılmaz. LLM üretilmez; LLM tokenizer'ı bütçeyi
belirlemez. Bu karar 27. görevin taramasıyla aynıdır.

Seçim kuralı:

1. Bütçeli Evidence Recall@10'u başlangıç C6'dan düşük adayları ele.
2. Kalanların en iyi Recall'ına `1 / ölçülen_soru_sayısı` değerinden **az** uzak
   adayları tut. Recall kısmi kanıt kazanımları içerdiğinden bu, bir soruluk
   ikili başarı garantisi değil, ortalama metrik ölçeğinde bir toleranstır.
3. Bunlardan soru başına en az bağlam token'ı gönderene öncelik ver.
4. Eşitlikte yüksek MRR@10, az parça ve politika hash'i kullan.

Kalite ortalaması cevaplı/ölçülebilen sorulardadır. Bağlam token maliyeti,
cevapsızlar dahil bütün sorularda hesaplanır. Bu maliyet bir token ölçüsüdür;
özellik çıkarımı ve indeksleme gecikmesini optimize ettiğimiz iddia edilmez.
Aynı doğrulama kümesi seçim ve raporlama için kullanıldığından sonuçlar iyimser
olabilir. Güven aralıkları ve eşleştirilmiş testler 39/40. görevlerdedir.

```sh
python -m trchunk.tune_c6 --list
python -m trchunk.tune_c6 --set paths.cache_dir=cache/c6_review --apply
python -m trchunk.run --config configs/c6_eval.yaml --split val
```

`--set` yalnız önbellek yolu, cihaz ve batch boyutunu değiştirebilir. Bilimsel
ortak ayarlar değiştirilirse ayrı protokol gerekir. Böylece uygulanan politika,
ortak base.yaml ve c6_eval.yaml ile aynı koşullarda tekrar çalışır.

## Kayıtlar ve devam etme

Protokol; bütün adayları, ortak ayarları, referans seçimini, doğrulama verisinin
özetini ve kaynak dosyaların SHA-256'larını içerir. Protokol hash'i çıktı
klasörünü belirler. Veri/kod/ızgara değişirse farklı deney oluşur. Tamamlanan
koşular mevcut koşucunun manifest'iyle tekrar kullanılabilir; yarım koşu yeniden
çalışır. Açık aday politikası kullanıldığı için sonuç seçiminin c6.yaml'a
uygulanması eski adayları gereksiz yere geçersiz kılmaz.

`results/sweeps/c6_thresholds_v1_<hash>/` altında:

- `protocol.json`, `base.yaml`: dondurulmuş deney tanımı.
- `runs/`, `manifest.jsonl`, `results.csv`: 5 referans ve 24 adayın tam çıktıları.
- `comparison.csv`: C1–C5, başlangıç C6 ve seçilmiş C6 karşılaştırması.
- `candidates.csv`: eşikler, profiller ve kalite/maliyet sonuçları.
- `selection.json`, `selected_policy.yaml`: seçimin gerekçesi ve tam politika.
- `decisions.jsonl`: başlangıç ve seçilmiş politika için belge kararları.

`--apply` yalnız bütün deneyler ve çıktı kontrolleri tamamlandıktan sonra
seçimi `configs/c6.yaml` dosyasına yazar. Varsayılan çıktı kayıtları Git'e
eklenmez; PR'da küçük aday/karşılaştırma tabloları ayrıca yayımlanır.
