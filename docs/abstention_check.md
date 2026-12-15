# 36 - Kaçınma fonksiyonunun elle kontrolü

`is_abstention` fonksiyonunun kararlarını elle etiketlediğim yanıtlarla karşılaştırdım.

## Veri

- Eğitim bölümünden 20 yanıt (C2, 256 token, %0 overlap, k=10 koşusu, Qwen3-4B). Doğrulama ve test bölümüne bakılmadı.
- 5 cevapsız, 15 cevaplı soru. Soru tipleri: 5 bolumler_arasi, 5 cok_cumle, 5 tek_parca, 5 cevapsiz.
- Her yanıta fonksiyonun sonucunu görmeden 1 (model "bilgi yok" demiş) ya da 0 (model bir cevap vermiş) yazdım.
  Cevabın doğru olup olmadığına bakmadım, uydurma cevap da 0 sayıldı.
- Etiketler ve fonksiyonun sonuçları: `docs/abstention_check_train.csv`

## Sonuç

Fonksiyon 20 yanıtın 20'sinde benim etiketimle aynı karara vardı. Belirsiz (None) kalan yanıt olmadı.

| | Elle 1 | Elle 0 |
|---|---|---|
| Fonksiyon 1 | 4 | 0 |
| Fonksiyon 0 | 0 | 16 |

Bu örnekte:
- Cevapsız 5 sorunun 3'ünde model doğru şekilde kaçındı (q216, q208, q136). q204 ve q069'da cevap uydurdu.
- Cevaplı 15 sorunun 1'inde gereksiz yere kaçındı (q024).

## Sınırlar

- Örnek kolay: kaçınan 4 yanıtın hepsi prompt'taki cümlenin aynısı ("Belgede bu bilgi yok."). Kalıp listesi ve
  "bilgi yok ama ..." diye devam eden belirsiz yanıtlar bu örnekte hiç denenmedi.
- Kendi yazdığım örnek cümlelerde üç hata gördüm:
  - "Belgede belirtilen şartlar dışında ek bir şart yoktur." gerçek bir yanıt ama kaçınma sayılıyor.
  - "Yönetmelikte bu durumla ilgili bir hüküm yer almıyor." ve "Bu soruya yanıt verilemez." kaçınma ama yakalanmıyor.
  Gerçek yanıtlarda bu kalıpların ne kadar çıktığı 37'deki koşularda `abstained` sütunundan kontrol edilmeli.
- 20 yanıt az; oranlar için değil, fonksiyonun çalıştığını görmek için.
