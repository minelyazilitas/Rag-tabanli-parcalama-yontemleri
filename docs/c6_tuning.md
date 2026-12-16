# 31 — C6 eşik araması

## Sonuçlardan önce belirlenen protokol

`configs/c6_search.yaml` üç kural eşiğinde ikişer değer ve üç boyut/semantik
profilini birleştirir: 24 benzersiz politika. Başlangıç politikası
`configs/c6_initial.yaml` içinde sabittir ve adaylara dahildir. Kural sırası,
bileşen anahtarları, overlap, özellik çıkarımındaki kosinüs eşiği/pencere ve
uzun belge koşulu değiştirilmez. Profillerin semantik eşikleri, C4 alt yönteminin
parçalama eşiğidir; belge özelliğindeki kosinüs eşiğinden ayrıdır.

Yalnız doğrulama bölümü kullanılır. C1–C5'in `configs/selected.yaml` içindeki
(37'de ızgara 128 ile genişleyince bu seçim `configs/selected_31.yaml` olarak
donduruldu; protokol onu okur) seçilmiş ayarları aynı makinede, aynı embedding modeli/tokenizer/revizyonuyla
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

İnceleme sonrası v2 kimliğinde kaynak yolları `/`, kaynak satır sonları LF
olarak normalize edilir. `paths` bölümü kimliğe girmez; yalnız önbellek taşınması
tamamlanmış deneyleri yeniden çalıştırmaz. Çalışma zamanı yolları eklemeli
`invocations.jsonl` kaydında ve koşu başına `config.yaml` içinde korunur.

`results/sweeps/c6_thresholds_v1_<hash>/` altında:

- `protocol.json`: dondurulmuş bilimsel deney tanımı.
- `base.yaml`: son çağrının çalışma ayarları; `invocations.jsonl`: yol geçmişi.
- `runs/`, `manifest.jsonl`, `results.csv`: 5 referans ve 24 adayın tam çıktıları.
- `comparison.csv`: C1–C5, başlangıç C6 ve seçilmiş C6 karşılaştırması.
- `candidates.csv`: eşikler, profiller ve kalite/maliyet sonuçları.
- `selection.json`, `selected_policy.yaml`: seçimin gerekçesi ve tam politika.
- `decisions.jsonl`: başlangıç ve seçilmiş politika için belge kararları.

`--apply` yalnız bütün deneyler ve çıktı kontrolleri tamamlandıktan sonra
seçimi `configs/c6.yaml` dosyasına yazar. Varsayılan çıktı kayıtları Git'e
eklenmez; PR'da küçük aday/karşılaştırma tabloları ayrıca yayımlanır.

## 12 Aralık 2026 doğrulama sonucu

Uygulama `fd8d3f7` commit'inde sabitlendi; 29 koşunun tamamı aynı commit ve
temiz çalışma ağacıyla tamamlandı. Gerçek BGE-M3 modeli, sabit
`5617a9f61b028005a4858fdac845db406aefb181` revizyonu, Mac arm64/MPS,
batch_size=8 ve ortak disk önbelleği kullanıldı. Korpus yalnız 12 doğrulama
belgesidir: 69 soru, 58 ölçülebilen cevaplı ve 11 cevapsız soru. Test bölümünde
retrieval/yanıt deneyi yapılmadı. Önceki görevlerdeki test erişimleriyle ilgili
18. görev kaydı bundan bağımsızdır; testin daha önce hiç görülmediği iddia edilmez.

| Yöntem | Bütçeli Recall@10 | Coverage@10 | MRR@10 | nDCG@10 | Token/soru | Parça |
|---|---:|---:|---:|---:|---:|---:|
| C1 seçilmiş | 0,7921 | 0,7886 | 0,6947 | 0,6351 | 2035,0 | 1185 |
| C2 seçilmiş | 0,8190 | 0,8247 | 0,6660 | 0,6587 | 1913,5 | 1299 |
| C3 seçilmiş | 0,8046 | 0,8045 | 0,6725 | 0,6660 | 1924,3 | 1028 |
| C4 seçilmiş | 0,8428 | 0,8416 | 0,6759 | 0,6583 | 1938,1 | 1402 |
| C5 seçilmiş | 0,7921 | 0,8022 | 0,6489 | 0,6517 | 1888,0 | 1371 |
| C6 başlangıç | 0,7933 | 0,7936 | 0,6440 | 0,6384 | 1757,8 | 1428 |
| C6 seçilmiş | 0,8190 | 0,8139 | 0,6483 | 0,6291 | 1137,2 | 2495 |

Seçilen politika `db1a5bd4b27b…`: yapısallık 0,4, tablo oranı 0,08,
konu geçişi yoğunluğu 0,6; varsayılan/sık geçişli/uzun-stabil boyutları
256/128/512. Diğer koşullar başlangıç politikasıyla aynıdır. 24 adaydan 11'i
başlangıç Recall tabanını geçti veya korudu; en iyiye tolerans içinde kalan
4 adaydan bağlam token'ı en az olan seçildi.

Başlangıca göre Recall +0,0257, bağlam token'ı **%35,3 daha azdır**. Bununla
birlikte nDCG@10 düşmüş, parça sayısı **%74,7 artmıştır**. Bütün metriklerde
iyileşme veya toplam işlem maliyetinde azalma iddiası yoktur. C4'ün seçilmiş
ayarının Recall'ı daha yüksektir; seçilmiş C6 onun yaklaşık %41,3 altında bağlam
token'ı kullanır. Bu farkların istatistiksel anlamlılığı burada hesaplanmadı.

### En yüksek Recall ve kuralın seçimi arasındaki fark

En yüksek Recall adayı `1f4b7fc57852…`, eşikleri 0,7 / 0,16 / 0,6 olan small
profilidir: Recall **0,8349**, Coverage 0,8483, MRR 0,6795, nDCG 0,6581 ve
**1141,5 token/soru**. Seçilen aday bunun 0,0158 Recall altında, 4,28 token/soru
(*yaklaşık %0,37*) daha ucuzdur. Bu küçük maliyet farkının pratik olarak önemli
olduğu iddia edilmez. Önceden belirlenen `1/58 ≈ 0,01724` toleransı bu tercihe
izin verdiği için seçim kuralı sonuçlara bakılarak değiştirilmedi. Öncelik en
yüksek Recall ise CSV'deki bu alternatif ayrıca görülebilir; seçilen politika
"en yüksek kalite" olarak adlandırılmaz.

### Belge kararları ve arama aralığı sınırı

| Politika | C2 belge | C4 belge | C5 belge | 128 token | 256 token | 512 token |
|---|---:|---:|---:|---:|---:|---:|
| Başlangıç | 0 | 7 | 5 | 0 | 10 | 2 |
| Seçilmiş | 6 | 1 | 5 | 10 | 2 | 0 |

Seçilmiş profildeki 512 token uzun-stabil kuralı bu 12 belgede tetiklenmedi.
Small profil 128 token içerirken 27. görevin C1–C5 ızgarası 256/512/1024
ile sınırlıydı. Bu nedenle farkı yalnız adaptif yöntem seçimine veya yalnız
kural eşiklerine bağlayamayız; boyut profili de değişti. Geçerli karşılaştırma,
tanımlı C6 politika uzayındaki seçim ile 27'de seçilmiş C1–C5 ayarlarıdır.
Adaptivitenin tek başına üstünlüğü için eşlenmiş boyut aralığında ayrı kontrol
gerekir. Bu koşuya sonuçlar görüldükten sonra yeni aday eklenmedi.

### Yayımlanan kanıtlar

- [Karşılaştırma tablosu](c6_validation_comparison.csv)
- [24 adayın tamamı](c6_threshold_search.csv)
- [Seçim ve tam politika](c6_tuning_selection.json)
- [Sonuçlardan önce sabitlenen protokol ve kaynak/veri hash'leri](c6_tuning_protocol.json)
- [Çalışma ortamı](c6_tuning_environment.json)

Yerel tam kayıt klasörü `results/sweeps/c6_thresholds_v1_b33b65d3aca9/`.
Sabit modelin daha önce hesaplanmış vektörleri yeniden kullanıldı; bu nedenle
önbellekli sürelerden yöntem hızı sonucu çıkarılmaz. Paket sürümlerini değiştiren
yeniden üretimlerde ayrı bir önbellek/çıktı klasörü kullanın; bağımlılık kilitleme
49. görev kapsamındadır.

Yayımlanan `b33b65d3aca9` protokolü tarihsel v1 kaydıdır: o koşunun gerçek
önbellek yolu ve Mac kaynak özetleri korunmuştur. v2 bakım düzeltmesi bu kaydı,
24 adayın sonuçlarını veya seçilmiş politikayı yeniden yazmaz. Kaynak kodu
değiştiği için v2 ile yeni deney farklı kimlik alır; eski kayıtlar silinmez.

## 13 Aralık incelemesi: eşlenmiş 128 token kontrolü

[Selim'in bağımsız Windows incelemesi](https://github.com/minelyazilitas/Rag-tabanli-parcalama-yontemleri/pull/143#pullrequestreview-6319669448)
24 adayın ve karşılaştırma tablosunun bütün metriklerini ve seçilen politikayı
birebir yeniden üretti. Ardından, sonuçlar görüldükten sonra yaptığı ayrı ve dar
128 token/k=10 kontrolünde C2/%0 için yaklaşık **0,839 Recall** bildirdi;
C2'nin üç overlap ayarında bağlam maliyeti **999–1021 token/soru** aralığındaydı.
Bu kontrol seçilmiş C6'nın hem daha yüksek Recall hem daha düşük token kullanan
sabit bir referansla karşılaşabildiğini gösterir. Farkın anlamlı olduğu veya
nedensel olarak yalnız boyuttan kaynaklandığı iddia edilemez.

Bu ek sayılar burada yeniden ölçülmüş veri olarak yayımlanmıyor; kaynağı
inceleme yorumudur. Asıl protokolün adayları/seçim kuralı/sonucu korunuyor.
27. görevin referans ızgarası 128'i içerecek biçimde ayrı bir takip çalışmasında
genişletilmeli, `selected.yaml` ve C6 karşılaştırması **37. görevden önce**
yenilenmelidir. Mevcut tablo, eşlenmiş boyut aralığında C1–C5'e karşı C6 token
üstünlüğü kanıtı olarak kullanılamaz.
