# C6 ablasyonları

12 belge, 58 cevaplı soru, tüm doğrulama belgelerinde arama, k=20, bağlam bütçesi 2048 token.

Her satırda aynı C6 politikasının bir bileşeni kapatıldı. Recall farkı, varyant eksi tam C6 olarak yüzde puan cinsinden verildi. Bağlam token ortalaması cevaplı ve cevapsız bütün soruları kapsar.

| Koşu | Recall@20 | Recall farkı (yp) | Coverage@20 | Precision@20 | MRR@10 | nDCG@10 | Ort. parçalanma | Parça | Ort. bağlam token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tam C6 | 0.8600 | — | 0.8534 | 0.0372 | 0.6483 | 0.6291 | 1.1371 | 2495 | 1920 |
| A1 · Yapısal sınırlar | 0.8543 | -0.57 | 0.8678 | 0.0380 | 0.6872 | 0.6620 | 1.1457 | 2568 | 1906 |
| A2 · Anlamsal geçiş | 0.7759 | -8.42 | 0.7784 | 0.0333 | 0.5977 | 0.6073 | 1.0489 | 1398 | 1942 |
| A3 · Uyarlanabilir boyut | 0.7759 | -8.42 | 0.7784 | 0.0334 | 0.5891 | 0.5960 | 1.0532 | 1403 | 1941 |
| A4 · Örtüşme | 0.8686 | +0.86 | 0.8627 | 0.0379 | 0.6727 | 0.6374 | 1.1457 | 2469 | 1903 |
| A5 · Belgeye göre yöntem | 0.8543 | -0.57 | 0.8678 | 0.0375 | 0.7045 | 0.6766 | 1.1379 | 2565 | 1919 |

A2 kapatıldığında anlamsal geçişe dayalı yöntem ve boyut kuralları birlikte etkilenir. A3 sabit 256 token hedefi kullanır. A5, yöntem seçimini C2’ye sabitler ve uyarlanabilir boyutu korur.

Bu altı koşuda erişim ölçüldü. Yanıt üretimi ve judge puanlaması #37’nin karşılaştırmasında yer alır.
