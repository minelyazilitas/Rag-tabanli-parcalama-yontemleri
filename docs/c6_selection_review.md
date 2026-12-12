# 29 — C6 strateji ve boyut seçimi

Bu sayfa başlangıç politikasının tarihsel kabul kaydıdır. 31. görevde seçilen
güncel politika ve kalite/maliyet sonuçları [kalibrasyon kaydındadır](c6_tuning.md).

`get_chunker("C6")`, sorgu gelmeden önce her belgeden 28. görevdeki ortak
özellikleri çıkarır. `configs/c6.yaml` içindeki sıralı kurallardan ilk eşleşen
strateji ve ilk eşleşen boyut kuralı ayrı ayrı seçilir. Bu dosya yalnız C6
politikasını içerir; model/önbellek/özellik ayarları `configs/base.yaml`'dadır.

## Başlangıç politikası

| Öncelik | Strateji koşulu | Yöntem |
|---|---|---|
| 1 | Yapısallık >= 0.4 | C5 |
| 2 | Tablo alan oranı >= 0.08 | C5 |
| 3 | En az iki cümle sınırı ve konu geçişi yoğunluğu >= 0.2 | C4 |
| Diğer | Hiçbir strateji kuralı eşleşmiyor | C2 |

Boyut için önce en az iki sınır ve geçiş yoğunluğu >= 0.35 varsa 256 token;
sonra belge >= 8192 token ve geçiş yoğunluğu < 0.2 ise 1024 token seçilir.
Diğer belgeler 512 token kullanır. Aynı anda birden fazla koşul doğruysa
dosyadaki sıra önceliktir. Bunlar başlangıç kurallarıdır, kalite/maliyet
bakımından doğrulanmış veya en iyi eşikler değildir. Eşik optimizasyonu
31. görevde eğitim/doğrulama verisiyle yapılacaktır.

Kurallar sayısal kaynak özelliklerini kullanır; kategori, belge adı, sorgu,
kanıt ve yanıt bilgisi koşul olarak kabul edilmez. Önceki incelemede WIKI
paragraf uzunluğunun beklenen ayrımı sağlamadığı görüldüğünden varsayılan
politika bu özelliğe bağlı değildir. Yapı ve tablo tanımanın sezgisel
sınırları ve ilk gerçek model çalıştırmasının maliyeti
[28. görev incelemesinde](c6_features_review.md) geçerliliğini korur.

## Kaynak ve kimlik

Seçilen C2/C4/C5 uygulaması aynı token sayacı, seçilmiş boyut ve overlap
ile çalışır. C4 mevcut ortak Embedder'ı kullanır; özelliği çıkarırken kodlanan
cümleler disk önbelleğinden tekrar alınabilir. C5'in başlık bağlamı seçeneği
politikadan gelir; kaynak metin ve embedding metni bütçeleri korunur.
Yapı/cümle ayrıştırması alt yöntemde yeniden çalışabilir; bu bir ilk
indeksleme hız garantisi değildir.

`chunk_size` constructor'a verilirse bütün seçilen boyutlar için üst sınırdır.
Örneğin kural 1024 seçip çağıran 512 sınırı koyarsa çıktı 512'dir;
`requested_chunk_size=1024`, `size_capped=True` kaydedilir. Verilmezse
yapılandırılmış boyutların en büyüğü üst sınırdır. Overlap, seçilmiş boyut
üzerinden alt yöntemde hesaplanır; cümle/madde bütünlüğü yüzünden daha az
gerçekleşebilir. C4'ün alt hedefi seçilen boyutun `min_chunk_ratio` katıdır;
sağlanamayan alt hedefler mevcut C4 metadata'sında açıklanır.

Parçalar `method=C6`, `doc_id_C6_0000` biçiminde kimlik alır.
`selected_method`, `chunk_size`, `requested_chunk_size`, `size_capped`,
`strategy_rule`, `size_rule`, `policy_sha256` her parçada bulunur. Alt
yöntemin kaynak/başlık/embedding metni, gerçek token sayısı ve sınır nedeni
metadata'sı korunur. C6, C5'in `embedding_text` alanını değiştirmez.

`select(doc)` yalnız kararı verir. `chunk_with_decision(doc)` özellikleri
bir kez çıkarıp hem parçaları hem kararı döndürür; `chunk(doc)` ortak
parçalayıcı arayüzüdür. Karar, kaynak metnin SHA-256'sını, ölçülmüş
özellikleri, etkin overlap'i ve politika hash'ini de içerir. Python logging
INFO düzeyine JSON karar kaydı yazılır. Boş belgede karar kaydı üretilir,
parça veya embedding çağrısı üretilmez.

## Çalıştırma

```sh
python scripts/inspect_adaptive_chunks.py --output-dir results/c6_run
python scripts/inspect_adaptive_chunks.py --selections-only --output-dir results/c6_decisions
python scripts/inspect_adaptive_chunks.py --chunk-size-cap 512 --policy-config configs/c6.yaml --output-dir results/c6_cap512
```

Betikte ortak `--config`/`--set` model, cihaz, önbellek ve özellik ayarlarını
belirler. Seçim/boyut/overlap politikası `--policy-config` ile, dış üst sınır
`--chunk-size-cap` ile verilir. Ortak `chunking.chunk_size`/`chunking.overlap`
alanları bu betikte seçim politikasını ezmez. API'de `overlap` ayrıca verilip
politikadaki değer ezilebilir. Farklı model/revizyon seçildiğinde ortak
tokenizer da aynı ayarlara bağlanır.
API'de farklı model kullanan çağıran, o modelin tokenizer'ını kullanan
`count_tokens` işlevini de vermelidir.

Çıktılar `selections.csv`, `decisions.jsonl`, `run.json` ve parça üretimi
istendiyse `chunks.jsonl` dosyalarıdır. CSV'de belge başına yöntem, boyut,
kurallar, temel ölçümler, süre ve parça sayısı vardır. JSON günlüğü bütün
özellikleri; run kaydı model, politika, üst sınır ve toplam süreyi korur.
Mevcut çıktı klasörü üzerine yazılmaz; tekrar için yeni bir klasör seçilir.
Çıktılar/embedding önbelleği Git'e eklenmez.

## Doğrulama

43 yeni otomatik kontrol; üç stratejinin gerçek özelliklerden seçilmesini,
kural sırası/eşitlik/çoklu koşulları, boyut seçimi ve sert üst sınırı,
alt yöntemle kaynak/metadata eşleşmesini, C5 başlıklı embedding metnini,
boş belgeleri, kategori/isimden bağımsız kararı, politika kopyası/hash'ini,
karar günlüğünü ve model/revizyon override'ının tokenizer'a bağlanmasını
kapsar. CLI'ın yalnız seçim modu ve eski çıktıları koruması da denetlenir.
Yanlış yöntem, bilinmeyen özellik/karşılaştırma, boş koşul, tekrarlı kural
adı, sonlu olmayan eşik ve geçersiz boyutlar ilk model çağrısından önce
reddedilir. Kaynak sınırı veya model hatası gizlenmez; çağırana iletilir.

29. görevin ilk kabulünde **469 test ve Ruff** başarılıydı. Bağımsız incelemede ek hata
bulunmadı: üç alt yöntemi ayrı ayrı zorlayan 135 boyut/overlap/metin
koşulu ve gerçek BGE-M3 tokenizer'ıyla Türkçe/emoji/CRLF içeren 36 koşul
geçti. Bu ek koşullarda embedding'ler sahtedir. Windows CI'da CLI testinin
UTF-8 çıktıyı varsayılan sistem kodlamasıyla okuduğu görüldü; testte dosya
okumaları açıkça UTF-8 yapıldı. Üretim dosya yazımı zaten UTF-8'dir.

## 60 belgede gerçek model kontrolü

30 Kasım 2026. BGE-M3 revizyonu
`5617a9f61b028005a4858fdac845db406aefb181`, MPS, batch_size=16,
max_seq_length=1536 ve boş pasaj önekiyle bütün veri setinde gerçek
özellik çıkarımı ve C6 parça üretimi çalıştırıldı. Cümle embedding
önbelleği için yeni `cache/c6_review` klasörü kullanıldı. Politika koşu
başında sabitlendi; sonuçları gördükten sonra eşik değiştirilmedi.

| Ölçüm | Sonuç |
|---|---:|
| Belge | 60 |
| C6 parçası | 3598 |
| C5 seçilen belge | 23 |
| C4 seçilen belge | 37 |
| 256 token seçilen belge | 42 |
| 512 token seçilen belge | 17 |
| 1024 token seçilen belge | 1 |

Bu koşuda C2 fallback'i seçilmedi; C2 yolu yukarıdaki otomatik ve bağımsız
kontrollerde ayrıca zorlanarak test edildi. Bu dağılım C4/C5'in en iyi
stratejiler olduğunu göstermez; kalite/maliyet karşılaştırması yapılmadı.
Soru, kanıt veya yanıt sonuçları okunmadı.

### Başlangıç eşiklerinin seçim dağılımı sınırı

Mevcut 0.5 kosinüs eşiğiyle hesaplanan konu geçişi yoğunluğu, 60 belgenin
59'unda yöntem kuralındaki 0.2 sınırına ulaşıyor. Öncelikli kurallar
20 belgeyi yapısallık, 3 belgeyi tablo oranı nedeniyle C5'e yönlendiriyor;
kalan 37 belge C4'e gidiyor. **Bu veri setinde seçim pratikte
"yapısal/tablosal belgede C5, diğerinde C4" ayrımına daralmıştır.**
C2 fallback'i hiç seçilmedi ve sık geçiş boyut kuralı 42 belgeye 256 token
verdi. Bu nedenle burada dengeli bir üç yöntem seçimi veya belgeler için
en uygun boyutun bulunduğu iddia edilemez.

Bu gözlem başlangıç eşiklerinin henüz kalibre edilmediğini gösterir;
eşik duyarlılığı ve kalite/maliyet başarısı bu PR'da ölçülmedi. Yalnız
C2'nin de seçilmesini sağlamak amacıyla bütün veri setine bakıp eşik
değiştirilmez. 31. görevde eğitim/doğrulama verisinde yöntem ve boyut
dağılımlarıyla birlikte retrieval kalitesi ve maliyet değerlendirilmelidir.

3598 parçanın tamamı ayrıca kaydedilen JSON'dan geri okunarak doğrulandı:
kaynak metinle birebir dilim eşleşmesi, boş olmayan/ilerleyen parçalar,
boşluksuz tam kaynak kapsamı, gerçek token sayımı ve seçilmiş üst sınır,
C5 embedding metni bütçesi, C6 kimliği ve karar/metadata eşleşmesi geçti.
WIKI-ZWEIG yeniden çalıştırıldığında ilk koşuyla karar ve parçalar birebir
aynıydı; son embedding çağrısında 311 önbellek isabeti ve sıfır hesaplama
görüldü, önbellek büyümedi.

29. görevin ilk gerçek koşusundaki politika SHA-256 (bileşen anahtarları
eklenmeden önceki kayıt):
`ad37132649ef06e6b3d9399c8f41ad9e01d4996935467955900ae119f20d37d9`.
Kayıtlar `results/c6_actual_20261130` altında `run.json`, `selections.csv`,
`decisions.jsonl`, `chunks.jsonl` ve `validation.json` içindedir; Git'e
eklenmez. Tekrar için aynı CLI komutuyla yeni bir çıktı klasörü seçilebilir:

```sh
python scripts/inspect_adaptive_chunks.py --output-dir results/c6_actual_repeat --set embedding.device=mps --set embedding.batch_size=16 --set paths.cache_dir=cache/c6_review
```

Kaydedilen koşu süresi yaklaşık **411 saniyedir**. Belge başına süre özellik
çıkarımı ve parça üretimini içerir; ilk belgede tembel model yüklemesi de
dahildir. Tokenizer/başlangıç kurulumu bu sayacın öncesindedir; bu değer
komutun başından sonuna tüm duvar saati değildir. MTSK 29.14, ÖSYM 63.27,
TKHK-6502 91.28 ve WIKI-TITANIC 10.36 saniye sürdü. Model ilk belgeden
sonra paylaşılır, cümle önbelleği belgeler arasında da kullanılır. Bunlar
bu cihaz/batch/önbellek koşulunun ölçümleridir; önceki 42 saniyelik Titanic
incelemesiyle doğrudan karşılaştırma veya hız garantisi değildir.

30. görevin bileşen anahtarları aynı PR'a eklenmiştir; bütün bileşenler
açıkken önceki kaynak parçaları ve yöntem/boyut seçimleri korunur. Yeni
karar kayıtları bileşen durumunu içerdiğinden politika hash'i de bu
alanları kapsar. [Bileşen kapatma tanımları ve kabul kaydı](c6_components_review.md).
Retrieval/yanıt deneyleri sonraki görevlerdedir.
