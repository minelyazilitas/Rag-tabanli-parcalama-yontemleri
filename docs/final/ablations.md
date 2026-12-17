# C6 ablasyonları (test kümesi, nihai)

12 belge, 56 cevaplı soru, tüm test belgelerinde arama, k=20, bağlam bütçesi 2048 token.

Her satırda aynı C6 politikasının bir bileşeni kapatıldı. Recall farkı, varyant eksi tam C6 olarak yüzde puan cinsinden verildi. Bağlam token ortalaması cevaplı ve cevapsız bütün soruları kapsar.

| Koşu | Recall@20 | Recall farkı (yp) | Coverage@20 | Precision@20 | MRR@10 | nDCG@10 | Ort. parçalanma | Parça | Ort. bağlam token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tam C6 | 0.9286 | — | 0.9319 | 0.0402 | 0.7993 | 0.7491 | 1.0685 | 700 | 1964 |
| A1 · Yapısal sınırlar | 0.9286 | +0.00 | 0.9319 | 0.0401 | 0.7972 | 0.7346 | 1.0893 | 690 | 1964 |
| A2 · Anlamsal geçiş | 0.9226 | -0.60 | 0.9471 | 0.0414 | 0.7208 | 0.7476 | 1.0179 | 434 | 1931 |
| A3 · Uyarlanabilir boyut | 0.9226 | -0.60 | 0.9471 | 0.0414 | 0.7208 | 0.7476 | 1.0179 | 434 | 1931 |
| A4 · Örtüşme | 0.9107 | -1.79 | 0.9299 | 0.0405 | 0.7789 | 0.7467 | 1.0923 | 696 | 1958 |
| A5 · Belgeye göre yöntem | 0.9286 | +0.00 | 0.9319 | 0.0401 | 0.7972 | 0.7346 | 1.0893 | 690 | 1964 |

A2 kapatıldığında anlamsal geçişe dayalı yöntem ve boyut kuralları birlikte etkilenir. A3 sabit 256 token hedefi kullanır. A5, yöntem seçimini C2’ye sabitler ve uyarlanabilir boyutu korur.

Bu altı koşuda erişim ölçüldü. Yanıt üretimi ve judge puanlaması C1–C6 nihai karşılaştırmasında yer alır.
