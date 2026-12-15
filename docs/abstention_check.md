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

## Train'in tamamı

Selim fonksiyonu aynı koşunun 191 train yanıtının hepsinde çalıştırdı (#150 yorumu):

| Sonuç | Sayı |
|---|---:|
| Kaçınma (hepsi birebir "Belgede bu bilgi yok.") | 47 |
| Cevap verdi (arada gizli kaçınma görülmedi) | 139 |
| Belirsiz (None) | 5 (q121, q123, q125, q191, q210) |

Kaçınma sayılan 47 yanıtın hepsi doğru.

## Sınırlar

- Belirsiz yanıtlar için judge koşucuya bağlanmadı, sonraya bırakıldı. Koşucu `is_abstention`'ı judge'sız çağırıyor,
  bu yüzden belirsiz yanıtlar oranlara katılmıyor, sayıları `undecided_answers` sütununda. Train'de bu 5/191 (%2,6).
  Bunlardan q123 aslında kaçınma: uzun bir açıklamadan sonra "Belgede bu bilgi yok." diye bitiyor.
- 20'lik örnek kolay: kaçınan 4 yanıtın hepsi prompt'taki cümlenin aynısı ("Belgede bu bilgi yok.").
- Kendi yazdığım örnek cümlelerde kalan hatalar:
  - "Belgede belirtilen şartlar dışında ek bir şart yoktur." gerçek bir yanıt ama kaçınma sayılıyor.
  - "Yönetmelikte bu durumla ilgili bir hüküm yer almıyor." kaçınma ama yakalanmıyor.
- Selim'in yorumundan sonra düzeltilenler:
  - "yanıt veremiyorum", "yanıt verilemez" gibi cümleler artık kaçınma sayılıyor.
  - Tek başına "belirtilmemiş" virgülle başka bir bilginin yanındaysa ("Staj 20 gündür, ücreti belirtilmemiştir.")
    artık kaçınma değil, belirsiz sayılıyor.
- Gerçek yanıtlarda bu kalıpların ne kadar çıktığı 37'deki koşularda `abstained` sütunundan kontrol edilmeli.
