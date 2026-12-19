# Nihai Sonuç Tablolarının Dışa Aktarılması (#98)

Nihai deney sonuçları CSV ve LaTeX formatlarında
dışa aktarılır. Mevcut deney sonuçları değiştirilmez.

## Kullanım

Kaynak tabloları hazırlamak için:

    mkdir -p results/final
    cp -R docs/final/. results/final/

Tüm tabloları oluşturmak için:

    python3 scripts/export_tables.py

Alternatif olarak doğrudan yayımlanmış verilerden:

    python3 scripts/export_tables.py --input-dir docs/final

## Oluşturulan tablolar

- summary: Ana yöntem karşılaştırması
- by_category: Belge kategorilerine göre sonuçlar
- by_question_type: Soru türlerine göre sonuçlar
- cost: Maliyet ve kaynak kullanımı
- bootstrap: Güven aralıkları
- paired: Eşleştirilmiş testler ve etki büyüklükleri
- correlations: Spearman korelasyonları

Her tablo CSV ve LaTeX formatında oluşturulur.

## Biçimlendirme

- Varsayılan ondalık hassasiyeti: 3 basamak
- Ondalık ayırıcı: virgül
- CSV sütun ayırıcı: noktalı virgül
- Güven aralığı: 0,905 [0,823–0,972]
- Eksik ölçümler sıfıra dönüştürülmez.

## Testler

    PYTHONPATH=.:src python3 -m pytest tests/test_export_tables.py -v
    python3 -m ruff check scripts/export_tables.py tests/test_export_tables.py

8 birim testi başarıyla tamamlanmıştır.

LaTeX dosyalarının biçimi birim testleriyle kontrol edilmiştir.
Gerçek LaTeX derlemesi yerel ortamda doğrulanmamıştır.
