# Nihai Sonuç Tablolarının Dışa Aktarılması (#98)

Nihai deney sonuçları CSV ve LaTeX formatlarında
dışa aktarılır. Mevcut deney sonuçları değiştirilmez.

## Kullanım

Proje ana dizininden:

    python scripts/export_tables.py

Varsayılan kaynak dizini docs/final,
çıktı dizini docs/exported_tables klasörüdür.

## Oluşturulan tablolar

- summary: Ana yöntem karşılaştırması
- summary_short: Güven aralıklarıyla kısa yöntem karşılaştırması
- by_category: Belge kategorilerine göre sonuçlar
- by_question_type: Soru türlerine göre sonuçlar
- cost: Maliyet ve kaynak kullanımı
- ablations: C6 ablasyon sonuçları
- bootstrap: Güven aralıkları
- paired: Eşleştirilmiş testler ve etki büyüklükleri
- correlations: Spearman korelasyonları

Her tablo CSV ve LaTeX formatında oluşturulur.

## Biçimlendirme

- Varsayılan ondalık hassasiyeti: 3 basamak
- p_value ve p_holm: 4 basamak
- Ondalık ayırıcı: virgül
- CSV sütun ayırıcı: noktalı virgül
- Güven aralığı: 0,905 [0,823–0,972]
- Ablasyon tablosunda kaynak hassasiyeti ve işaretler korunur.
- Eksik ölçümler CSV'de boş, LaTeX'te tire olarak gösterilir.

## Testler

    python -m pytest tests/test_export_tables.py
    python -m ruff check .
    python -m pytest

LaTeX dosyalarının biçimi birim testleriyle kontrol edilir.
Gerçek LaTeX derlemesi yerel ortamda doğrulanmamıştır.
