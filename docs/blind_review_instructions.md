# Kör insan değerlendirmesi puanlama talimatı

Puanlama sırasında yalnızca `form.csv` içindeki soru, numaralı bağlam parçaları
ve yanıtı kullanın. Depodaki yanıt ve sonuç tablolarına bakmayın ve yanıtı hangi
yöntemin ürettiğini araştırmayın.

Her satırda ilgili `insan_` sütunlarına 0, 1 veya 2 yazın.

| Sütun | 0 | 1 | 2 |
|---|---|---|---|
| `insan_correctness` | Yanlış | Kısmen doğru | Doğru |
| `insan_completeness` | Beklenen bilgiler eksik | Beklenen bilgilerin bir kısmı var | Beklenen bilgiler tam |
| `insan_faithfulness` | Yanıt bağlamla desteklenmiyor | Yanıt kısmen destekleniyor | Yanıt bağlamla destekleniyor |

`review_id` değerlerini koruyun ve doldurduğunuz formu koordinatöre iletin.
