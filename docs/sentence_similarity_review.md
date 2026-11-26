# 22 — Komşu cümle benzerlikleri kabul kontrolü

25 Kasım 2026. Altyapı tabanı `01f6c36`. Ortak cümle bölücü ve embedding
modülü kullanılarak C4/C6 için benzerlik profili eklendi.

## Çıktı ve hesaplama

`trchunk.text.similarity.sentence_similarities` dışarıdan ortak `Embedder`
nesnesi alır. `SentenceSimilarityProfile`, belge kimliğini, tam kaynak
cümle aralıklarını, pencere boyutunu ve `n-1` adet `SentenceBoundary` döndürür.
Her sınırda sol cümle indeksi (sıfırdan), sol/sağ cümle aralıkları,
sol/sağ pencere aralıkları ve kosinüs benzerliği vardır. `boundary_char`
sağ cümlenin kaynak başlangıcıdır; soldaki ayırıcı boşluklar solda kalır.

Vektörler önce birim uzunluğa getirilir. Varsayılan pencere bir cümledir.
Daha büyük pencere sınırın iki tarafında ayrı ayrı ortalama birim vektör alır;
kenarlarda pencere kısalır. Ortalama yerine toplam kullanmak kosinüsü
değiştirmez. Kümülatif toplamlarla hesaplama pencere genişliğinden bağımsız
O(n × embedding boyutu) çalışır. Cümleler bir kez embed edilir; pencere metinleri
yeniden modele gönderilmez. Skorlar [-1, 1] aralığındadır; negatif değerler
korunur. Sıfır vektör veya birbirini tam yok eden pencere için kosinüs
tanımsız olduğundan hata verilir.

Kaynak metin değiştirilmez. Yalnız embedding girdisinin baş/son boşlukları
atılır. Konumlar, bölücünün tüm metni kayıpsız ve bitişik kapsadığı
doğrulandıktan sonra kullanılır. Boş/beyaz alanlı veya tek cümleli belgelerde
model çağrılmaz. Fonksiyon karar eşiği seçmez, parçalama yapmaz.

## Gerçek model kontrolü

Kaynak: `tests/fixtures/semantic_topic_shift.txt`; ilk üç cümle veritabanı,
son üç cümle ekmek yapımı konusundadır. Kaynak SHA-256:
`288feab0263055adf81fc3d53ec7e6e40986a412110b23f448e2873c8bc36e5d`.

- Model: BAAI/bge-m3, sürüm `5617a9f61b028005a4858fdac845db406aefb181`.
- Ortak `Embedder`, CPU, batch_size=8, max_seq_length=1536, boş pasaj öneki.
- Yerel model önbelleğiyle, ağ kapalı (`HF_HUB_OFFLINE=1`) çalıştırıldı.
- Ortak SQLite embedding önbelleği kullanıldı; tokenizer/model kodu çoğaltılmadı.

| Cümle sınırı | Kaynak konumu | Pencere 1 | Pencere 2 |
|---|---:|---:|---:|
| 1 → 2 | 64 | 0.715467 | 0.796058 |
| 2 → 3 | 128 | 0.592602 | 0.648356 |
| **3 → 4, konu değişimi** | **190** | **0.403995** | **0.438644** |
| 4 → 5 | 247 | 0.674832 | 0.672303 |
| 5 → 6 | 302 | 0.597735 | 0.669195 |

Her iki pencerede en düşük skor gerçek konu geçişinde oluştu. Pencere 1 ile
ilk çağrıda 6 embedding hesaplandı. Ayrı süreçte pencere 2 çağrısında ve
ayrı süreçte pencere 1 tekrarında 0 hesaplama, 6 önbellek isabeti görüldü.
Tekrarın sınırları ve skorları ilk çıktıyla birebir aynıydı.

Yerel JSON çıktıları `results/sentence_similarity_review/window1.json`,
`window2.json` ve `repeat.json` içindedir. `results/` ve `cache/` depo kuralları
gereği Git'e eklenmez. Kurulumdan sonra tekrar çalıştırma:

```sh
python scripts/inspect_sentence_similarity.py tests/fixtures/semantic_topic_shift.txt --window-size 1 --set embedding.device=cpu --set paths.cache_dir=cache/sentence_similarity_review --output results/sentence_similarity_review/window1.json
python scripts/inspect_sentence_similarity.py tests/fixtures/semantic_topic_shift.txt --window-size 2 --set embedding.device=cpu --set paths.cache_dir=cache/sentence_similarity_review --output results/sentence_similarity_review/window2.json
```

## Otomatik kontroller ve sınırlar

259 test ve Ruff başarılı. Yeni 35 kontrol elle hesaplanan kosinüsü, konu
geçişini, negatif skorları, iki pencere boyutunu, kenarları, CRLF/Türkçe kaynak
konumlarını, boş/tek cümleyi, hatalı aralık/vektörleri, sonlu aşırı büyük/küçük
vektörleri ve ortak model öneki/disk önbelleğinin tekrar kullanımını kapsıyor.
CI gerçek model indirmeden sahte vektörlerle matematik ve entegrasyonu doğrular;
yukarıdaki semantik kabul sonucu gerçek BGE-M3 modeliyle ayrıca ölçüldü.

Bu altı cümlelik kontrol genel bir doğruluk ölçümü veya seçilmiş eşik değildir.
Cümle sınırlarının doğruluğu ortak bölücüye, embedding içeriği ortak modelin
`max_seq_length` ayarına bağlıdır. Uzun cümlelerde modelin kırpma ayarı geçerlidir;
kaynak konumları ve sınır metinleri tam kaynak üzerinde kalır.
