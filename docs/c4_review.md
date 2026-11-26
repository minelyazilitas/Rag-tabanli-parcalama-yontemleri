# 23 — C4 Semantic parçalayıcı kabul kaydı

26 Kasım 2026. Taban: `cae1014`. C4, 22. görevdeki benzerlik profilini,
ortak cümle bölücüyü ve çağıranın verdiği `Embedder`/token sayacını kullanır.

## Davranış

- Sabit kosinüs eşiği veya belge skorlarının yüzdelik eşiği desteklenir.
  Varsayılanlar fixed için 0.5, percentile için 20'dir; skor eşikten küçükse
  aday kesme noktasıdır. Eşitlik kesilmez. `window_size` 22. görevdeki iki
  taraflı, örtüşmeyen cümle penceresini kullanır.
- `chunk_size` sert token üst sınırıdır. `min_chunk_size` varsayılanı bunun
  dörtte biridir. Küçük parçalar daha benzer komşuyla birleştirilir; sığmazsa
  cümle sınırları kaydırılır. Eksiklik komşulara taşınarak boyutlar dengelenir.
  Tam cümle birimleriyle alt hedef yine sağlanamıyorsa `min_target_unmet`,
  belgenin tamamı kısa ise `short_document` metadata'ya yazılır. Bu bir global
  en iyi bölme garantisi değildir; sert üst sınır ve kaynak kapsamı korunur.
- Bir cümle üst sınırdan uzunsa kelime birimleri kullanılır; tek kelime de
  uzunsa karakterlere inilir. Hiçbir metin atılmaz. Fallback parçaları
  `has_sentence_fragment` ile işaretlenir. Tek karakter bile bütçeyi aşıyorsa
  sessiz kırpma yerine hata verilir.
- Overlap, önceki ana parçanın tam birimlerinden bir suffix alır. Hem
  `floor(chunk_size × overlap)` bütçesi hem gerçek birleşik parça token
  sayısı kontrol edilir; sığmazsa azaltılır veya atlanır. Aynı aralıkta
  dönüp duran/ilerlemeyen parça üretilmez.

## Gerçek modelle anlam ve tekrar kontrolü

Kaynak: `tests/fixtures/semantic_topic_shift.txt`, SHA-256
`288feab0263055adf81fc3d53ec7e6e40986a412110b23f448e2873c8bc36e5d`.
Altı cümlede ilk üçü veritabanı, son üçü ekmek yapımı hakkındadır.

BAAI/bge-m3, revizyon `5617a9f61b028005a4858fdac845db406aefb181`,
CPU, batch_size=8, max_seq_length=1536 ve boş pasaj öneki kullanıldı.
Model/tokenizer yerel önbellekten, ağ kapalı yüklendi. Ortak token sayacıyla
`chunk_size=128`, `min_chunk_size=16`, `overlap=0` koşullarında:

| Mod | İstenen eşik | Etkin eşik | Kaynak aralıkları | Tokenlar |
|---|---:|---:|---|---|
| fixed | 0.5 | 0.5 | [0, 190), [190, 361) | 48, 45 |
| percentile | 20 | 0.554881 | [0, 190), [190, 361) | 48, 45 |

İki mod da gerçek konu geçişinde böldü. Ayrı süreçte aynı sabit ayar tekrar
çalıştırıldığında parçalar ve metadata birebir aynıydı. İlk çağrı 6 embedding
hesapladı; tekrar ve yüzdelik çağrıda 0 hesaplama, 6 önbellek isabeti görüldü.
Bu örnek genel kalite ölçümü değildir; eşik optimizasyonu yapılmadı.

Kurulumdan sonra tekrar çalıştırma:

```sh
python scripts/inspect_semantic_chunks.py tests/fixtures/semantic_topic_shift.txt --chunk-size 128 --min-chunk-size 16 --overlap 0 --threshold-mode fixed --threshold 0.5 --set embedding.device=cpu --set paths.cache_dir=cache/c4_review --output results/c4_review/topic_fixed.json
python scripts/inspect_semantic_chunks.py tests/fixtures/semantic_topic_shift.txt --chunk-size 128 --min-chunk-size 16 --overlap 0 --threshold-mode percentile --threshold 20 --set embedding.device=cpu --set paths.cache_dir=cache/c4_review --output results/c4_review/topic_percentile.json
```

## Token/kaynak kontrolü

60 belgenin her biri fixed=0.5 ve percentile=20 ile çalıştırıldı:
512 token üst sınır, 128 token alt hedef, %10 overlap. Burada **gerçek BGE-M3
tokenizer'ı ve deterministik SHA-256 tabanlı sahte embedding'ler** kullanıldı.
Bu kontrol semantik kaliteyi ölçmez; eşik seçimi, retrieval veya LLM deneyi
değildir. Veri bölümlerinden performans ölçümü/ayar seçimi yapılmadı.

120 koşulda 3981 parça üretildi. Kaynak aralıkları, tam kapsam, ilerleyen
overlap, token metadata'sı ve overlap bütçesi kontrol edildi. Bütün parçalar
128–512 token aralığındaydı; alt hedef istisnası veya cümle fallback'i yoktu.
Ek olarak CRLF ve Türkçe uzun tek kelime üzerinde gerçek tokenizer ile
256/512/1024 üst sınırları ve %0/%20 overlap'tan oluşan 6 fallback koşulu
geçti; kaynak kaybı, bütçe aşımı veya alt hedef istisnası görülmedi.

Yerel kayıtlar `results/c4_review/corpus.json`, `fallback.json`,
`topic_fixed.json`, `topic_percentile.json`, `topic_repeat.json` içindedir.
Sonuçlar ve önbellek depo kuralı gereği Git'e eklenmez.

## Otomatik kontroller ve sınırlar

306 test ve Ruff başarılı. 47 yeni kontrol eşik modlarını, eşit skorları,
deterministik tekrarı, pencereyi, daha benzer komşuya birleştirmeyi, sınır
dengelemesini, boyut istisnalarını, uzun cümle/kelime fallback'ini,
CRLF/Türkçe kaynak konumlarını, overlap'ı, hatalı ayar/sayacı ve ortak
embedding önbelleğinin tekrar kullanımını kapsar. Üretilen 200 boyut
örneğinde bağımsız bir bölünebilirlik oracle'ı ile uygun cümle bölmesi
varsa alt hedefin sağlandığı da kontrol edilir; bu örnekler genel ispat değildir.

Eşikler sadece doğrulama kümesinde ayarlanmalıdır. Uzun cümlelerin benzerliği
ortak modelin `max_seq_length` sınırına tabidir; çıktı parçaları ise kaynak
metni tam olarak korur. Alt hedef onarımı anlam sınırını kaldırabilir ve
istenen overlap oranı bütçe nedeniyle gerçekleşmeyebilir; gerçek değerler
metadata'da bulunur.

## İnceleme sonrası kesme nedeni ayrımı

Selim'in PR #126 incelemesindeki analiz notuna göre metadata ayrıştırıldı.
`is_semantic_boundary`, son sınırın orijinal benzerlik/eşik koşulunu sağlayıp
sağlamadığını gösterir. `boundary_rebalanced`, bu kaynak konumuna boyut
dengelemesi sırasında bir sınır eklenmiş olduğunu kaydeder. Önceden kaldırılan
anlamsal bir aday aynı konumda yeniden eklense de dengeleme bilgisi korunur.
İki alan birlikte doğruysa `split_reason` artık `min_size_rebalance` olur;
anlamsal nitelik ayrı alandan okunur. Sıradan anlamsal, üst boyut ve belge sonu
nedenleri aynı kalır. Bu alanlar parçanın bitiş sınırını açıklar; overlap
başlangıcını değil.

Parça aralıkları, metin, token hesabı, model çağrıları ve 4096 öğelik sayaç
önbelleği değiştirilmedi. Geriye dönük tüketiciler için tek davranış farkı,
dengelemeyle yeniden eklenen anlamsal adayın `split_reason` değeridir.
Yeni regresyon bu çakışmayı gerçekten üreten bir bölme akışını kapsar;
307 test ve Ruff geçti.
`2e52da2` sürümüyle 250 üretilmiş durumda karşılaştırmada parça sayısı,
aralık, metin, kimlik ve token/overlap/eşik metadata'sı aynı kaldı. 11 kesme
nedeni dengeleme geçmişini gösterecek şekilde düzeldi; iki yeni alan dışında
diğer metadata değişmedi.
