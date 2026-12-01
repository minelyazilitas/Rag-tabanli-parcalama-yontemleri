# 28 — C6 belge özellikleri

Temel ölçümler `text/statistics.py` içindedir; hem `scripts/doc_stats.py` hem
`chunking/features.py` bu hesapları kullanır. Belge başına yapı bir kez
ayrıştırılır, cümle bölücü bir kez çalışır ve belge token sayısı bir kez alınır.
Anlamsal profil ortak `sentence_similarities` üzerinden hesaplanır; model
ve disk önbelleği çağıranın verdiği ortak `Embedder` üzerinden paylaşılır.
`extract_features(doc)` çağrısında varsayılan model süreç boyunca tembel
olarak paylaşılır. Boş/tek cümleli belgede embedding gerekmez.
Komut satırı betiği, `--config`/`--set` ile seçilen embedding model/revizyonunu
ortak tokenizer'a da bağlar. API'de farklı bir model verildiğinde çağıran
o modele uygun `count_tokens` işlevini de verebilir.

## Ölçümlerin tanımı

- `heading`, `article`, `clause`, `subclause`, `list_item`, `paragraph`, `table`
  ortak yapı ağacının kendi kaynak bloklarının sayılarıdır. Alt ağaçlar
  yeniden sayılmaz. `block_count` bunların toplamıdır.
- `heading_density`, `article_density` ilgili blok sayısının `block_count`'a
  oranıdır. `numbered_list_count` yasal fıkralarla `(1)`, `1.`, `1)` biçimli
  liste öğelerini sayar; alfabetik bentler ve işaretli listeler dahil değildir.
  `numbered_list_density` bu sayının `block_count`'a oranıdır.
- `structural_density`: başlık + madde + fıkra + bent + tüm liste öğelerinin
  blok sayısına oranı. Sayısal liste yoğunluğu ile toplanmamalıdır; alanlar
  aynı blokların farklı görünümleridir.
- `paragraph_count`, boş satırlarla ayrılan boş olmayan paragraf sayısıdır.
  `average_paragraph_length` ve `average_sentence_length` kelime cinsindendir:
  belgenin boşlukla ayrılan kelime sayısı / ilgili birim sayısı. Ortak
  tokenizer'ın saydığı `token_count` ayrı tutulur.
- `table_ratio`: yapı ayrıştırıcısının tablo olarak tanıdığı kendi bloklarında
  bulunan boşluk dışı karakterlerin, belgedeki bütün boşluk dışı karakterlere
  oranı. `has_table`, tanınan tablo bloğu veya tablo başlığı varsa doğrudur;
  yalnız bir başlık, ölçülebilir tablo alanı sayılmaz. PDF tablo sayısı ya da
  OCR/yerleşim ölçümü değildir. Ayrıştırıcının sezgisel sınırları geçerlidir.
- `topic_transition_count`: komşu cümle kosinüsü `similarity_threshold`'dan
  küçük olan sınır sayısı. `topic_transition_density`, bunun
  `sentence_boundary_count`'a (n-1) oranıdır. Eşit skor geçiş sayılmaz.
  Eşik/pencere `configs/base.yaml:features` altında, çıktıda da kayıtlıdır.
  Varsayılan 0.5 yalnız başlangıç değeridir; kalite için doğrulanmış eşik
  değildir ve yalnız eğitim/doğrulama verisinde ayarlanmalıdır.
- Boş paydalar 0 döndürür. Sıfır sınırda `mean_sentence_similarity=0` dolgu
  değeridir; bu alan `sentence_boundary_count` ile birlikte okunmalıdır.

30. görevde eklenen `include_semantic=False` seçeneği varsayılan hesabı
değiştirmez; bu seçenekle semantik ölçümler hiç hesaplanmaz ve `None`
döner. Bunun sıfır benzerlik/geçişten farkı ve bileşen kuralları
[30. görev kaydında](c6_components_review.md) açıklanır.

## Kontrol

426 test ve Ruff kontrolü geçer. Bağımsız incelemede CLI model/revizyon
değişiminde tokenizer'ın varsayılan modelde kalması bulundu, düzeltildi ve
regresyon testiyle kapsandı. Ayrı kontrolde 19.531 boşluk/sekme/CR/LF/metin
kombinasyonunun paragraf sayımı önceki betikle eşleşti.

Otomatik testler, gerçek kaynak aralıklarıyla tablo alanını; numaralı ve
işaretli listelerin ayrımını; CRLF paragrafları; bilinen vektörlerle geçiş
sayısını, eşitlik koşulunu ve pencereyi; sıfır sınırda modelin yüklenmemesini;
belgeler arası varsayılan model paylaşımını ve ortak hesapların yalnız bir
kez çalışmasını doğrular. Belge/kategori istatistikleri aynı modüle bağlıdır.

60 belgede gerçek BGE-M3 tokenizer ve deterministik SHA-256 tabanlı **sahte
embedding** ile temel özellikler, oran sınırları ve eski istatistik alanlarının
değerlerinin korunması kontrol edilir. Bu aşama anlamsal kalite ölçmez.
Kategoriler veri manifestindeki gruplardır; test soru/kanıt sonuçlarına
bakılmaz ve bu ölçümlerden eşik seçilmez.

| Kategori | Belge | Ortalama yapısallık | Ortalama paragraf (kelime) | Ortalama tablo oranı |
|---|---:|---:|---:|---:|
| yapısal | 20 | 0.6221 | 30.9154 | 0.0018 |
| karma | 20 | 0.1688 | 26.7957 | 0.0406 |
| düz | 20 | 0.1928 | 31.2985 | 0 |

Yapısallık ayrımı beklenen yöndedir. Ancak **28. görevin ansiklopedik
metinlerde paragraf uzunluğunun yüksek çıkması kontrolü sağlanmadı**.
Ansiklopedik alt grup olan dokuz `WIKI-` belgesinde ortalama paragraf
uzunluğu **28.8253 kelime**, yirmi yapısal belgede **30.9154 kelime**.
Yukarıdaki `duz` satırı WIKI belgeleri dışındaki düz metinleri de kapsar;
bu bütün grup ortalaması ansiklopedik alt grubun yerine kullanılmamalıdır.

Ölçüm, işlenmiş metindeki boş satırları paragraf sınırı kabul eder; PDF/HTML
kaynağının gerçek paragraf düzenini yeniden kurmaz. Bu sayım önceki belge
istatistikleriyle tutarlıdır, fakat belge türlerini beklenen yönde ayırdığı
doğrulanmış değildir. Sonuç bir hesap hatası kanıtı değildir; bu veri ve
paragraf tanımıyla kabul beklentisinin karşılanmadığı anlamına gelir.
Bu özelliği 29. görevde tek başına strateji seçme kuralına dayanak yapmak
için yeterli kanıt yoktur. Paragraf tanımının değişmesi gerekiyorsa ayrıca
kaynak düzeniyle doğrulanmalı ve ortak istatistiklere birlikte uygulanmalıdır.

Gerçek model kontrolü, önceki C4 kabulünde kullanılan
`tests/fixtures/semantic_topic_shift.txt` metnidir. Altı cümle, beş aday sınır
ve 0.5 eşikte bir konu geçişi verir: yoğunluk 0.2. BGE-M3 revizyonu
`5617a9f61b028005a4858fdac845db406aefb181`, CPU, max_seq_length=1536,
boş pasaj öneki kullanılır. Aynı çıkarım tekrarında sözlük birebir eşit
olmalı ve altı embedding ortak önbellekten gelmelidir. Bu tek örnek genel
kalite kanıtı değildir. Uzun cümle embedding'leri modelin giriş uzunluğu
sınırına tabidir; bütün metin temel uzunluk/yapı ölçümlerinde korunur.

## İlk çalıştırma maliyeti

30 Kasım 2026 tarihli PR #132 incelemesinde Minel, gerçek modelle ilk
çalıştırmada yalnız `WIKI-TITANIC` belgesinin yaklaşık **42 saniye** sürdüğünü
bildirdi. Bu inceleyicinin ölçümüdür; burada aynı cihaz/önbellek koşullarıyla
yeniden ölçülmedi ve bütün cihazlar için süre garantisi değildir.

Anlamsal özellik, cümle embedding'leri henüz önbellekte değilken modelin
yüklenmesini ve her cümlenin kodlanmasını gerektirir. Bu nedenle ilk
indeksleme ucuz yapı/uzunluk istatistiklerinden belirgin biçimde yavaştır.
Ortak disk önbelleği tekrar kodlamayı azaltır; yeni süreçte modelin
yüklenmesi, token sayımı, cümle bölme ve yapı ayrıştırma maliyetleri ayrıca
kalabilir. Altı cümlelik metindeki önbellek isabeti, 60 belgenin ilk gerçek
model çalıştırmasının hızlı olduğunu göstermez.

**Görevdeki hızlı özellik çıkarımı beklentisi ilk çalıştırma için
doğrulanmış değildir.** 60 belgelik sayısal kabul kontrolü sahte embedding
kullandığından gerçek modelin ilk çalıştırma performansına kanıt olamaz.
Bu sınırlama 29. görevde indeksleme bütçesi değerlendirilirken dikkate
alınmalıdır. Tekrar kullanım için aynı model/revizyon/önek/uzunluk ayarları
ve ortak önbellek korunmalıdır.

Yerel kabul kayıtları `results/c6_features_review/corpus.json` ve
`topic_real.json` altındadır. Çıktılar ve önbellek `.gitignore` gereği
depoya eklenmez. Bütün belgelerde gerçek anlamsal tabloyu üretmek için:

```sh
python scripts/extract_document_features.py --set embedding.device=cpu --output results/document_features.csv
```

Bu görev strateji seçimi, C6 chunk üretimi veya retrieval/yanıt deneyi
çalıştırmaz. Bunlar 29 ve sonraki görevlerdedir.
