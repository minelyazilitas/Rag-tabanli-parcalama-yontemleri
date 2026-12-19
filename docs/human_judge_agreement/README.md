# #94 - İnsan ve Judge Puanlarının Karşılaştırılması

## Yöntem

Kör insan değerlendirme formundaki 100 yanıt,
orijinal eşleştirme anahtarı kullanılarak validation
Judge sonuçlarıyla karşılaştırılmıştır.

Değerlendirme ölçeği 0, 1 ve 2'dir.
Her ölçüt için birebir uyum oranı ve karesel
ağırlıklı Cohen's Kappa hesaplanmıştır.
Eksik puan çiftleri hesaplama dışında tutulmuştur.

## Sonuçlar

| Ölçüt | n | Eksik çift | Birebir uyum | Weighted Kappa |
|---|---:|---:|---:|---:|
| Doğruluk | 100 | 0 | %84,00 | 0,8232 |
| Bilgi tamlığı | 73 | 27 | %61,64 | 0,6543 |
| Kaynağa bağlılık | 73 | 27 | %53,42 | 0,0530 |

## Değerlendirme

- Doğruluk ölçütünde çok güçlü uyum gözlenmiştir.
- Bilgi tamlığında Judge, insana göre daha düşük
  puanlar vermiştir.
- Kaynağa bağlılıkta Judge, insana göre daha yüksek
  puanlar vermiştir. Kappa değeri çok düşük uyuma
  işaret etmektedir.

## Sınırlılıklar

Sonuçlar tek bir insan değerlendiricinin formuna
dayanmaktadır. İnsan-insan uyumu henüz ölçülmemiştir.
Bulgular mevcut validation örneklemiyle sınırlıdır.

## Dosyalar

- scripts/human_judge_agreement.py
- tests/test_human_judge_agreement.py
- docs/human_judge_agreement/human_judge_agreement.csv

## Testler

10 birim testi başarıyla tamamlanmıştır.
Ruff kontrolü başarılıdır.
