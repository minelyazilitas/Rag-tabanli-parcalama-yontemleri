# RAG Tabanlı Türkçe Soru-Cevap Sistemlerinde Metin Parçalama

Bu projede Türkçe belgeler üzerinde farklı chunking yöntemlerini (C1-C6) karşılaştırıyoruz. Amaç, parçalama yönteminin RAG sisteminde doğru bilgiyi bulmayı ve cevap kalitesini nasıl etkilediğini görmek.

## Kurulum

Mac / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

## Klasörler

- `src/trchunk/core` : Document ve Chunk sınıfları
- `src/trchunk/data` : belgeleri okuma, temizleme, veri seti
- `src/trchunk/text` : cümle bölme, token sayma
- `src/trchunk/chunking` : C1-C6 parçalama yöntemleri
- `src/trchunk/retrieval` : embedding ve FAISS
- `src/trchunk/generation` : LLM ile cevap üretme
- `src/trchunk/evaluation` : metrikler ve istatistik
- `src/trchunk/experiments` : deneyleri çalıştıran kodlar
- `configs` : deney ayarları
- `data/raw` : ham PDF/DOCX dosyaları (githuba yüklenmiyor)
- `data/processed` : temizlenmiş metinler
- `scripts`, `tests`, `figures`

`core` klasörü başka hiçbir modülü import etmemeli. Parçalama yöntemleri de FAISS veya LLM kısmına bağlı olmamalı, hepsini `experiments` içinde birleştiriyoruz.

## Nasıl çalışıyoruz

Herkes kendi branch'inde çalışıyor, main'e direkt push yok. İş bitince PR açıp açıklamaya `Closes #issue_no` yazıyoruz.

## Belge yapısını inceleme (#74)

`trchunk.text.structure.parse_structure(doc)`, temizlenmiş `Document` nesnesinden
başlık, madde, fıkra, bent, liste, paragraf ve tablo ağacı oluşturur. Kaynak metni
değiştirmez; tüm konumlar verilen `doc.text` üzerinde, bitiş hariç karakter indeksidir.

```python
from trchunk.core import Document
from trchunk.text.structure import parse_structure

doc = Document(doc_id="ornek", text="BİRİNCİ BÖLÜM\nMADDE 1- Amaç\n(1) Hüküm.")
root = parse_structure(doc)
for block in root.iter_blocks():
    print(block.kind, doc.text[block.start_char:block.content_end_char])
```

`start_char:end_char` düğümün alt ağacıyla birlikte aralığıdır;
`start_char:content_end_char` yalnız kendi bloğudur. `iter_blocks()` bu kendi
bloklarını kaynak sırasıyla verir: birleştirildiğinde boşluklar dahil metnin tamamı
elde edilir. Yalnız yaprakları almak başlık ve madde metnini kaybettirir.

Kurallar `MADDE 12-`, `(1)`, `a)`, `BİRİNCİ BÖLÜM`, `1. GİRİŞ`, `1.2 Başlık`,
Markdown başlıkları ve ragson1 projesindeki `== Başlık ==` işaretlerini tanır.
Tek numaralı satırlar büyük harfli veya bilinen bir rapor başlığı (ör. `Giriş`)
değilse liste kabul edilir; bu bir sezgisel ayrımdır. Tablo tanıma `|` veya sekme ile ayrılmış metin satırlarına
dayanır; PDF görüntülerinden tablo/OCR çıkarmaz.

Kurulumdan sonra bir belgeyi elle kontrol etmek için:

```sh
python scripts/inspect_structure.py data/processed/belge.txt
```

#74 için ragson1 pilotundaki 3 yönetmelik ve 6 araştırma makalesine ek olarak
2 resmî teknik rapor incelendi. Kabul maddeleri, kaynak hash'leri ve gerçek belge
kontrolleri [inceleme kaydında](docs/structure_review.md) bulunur. Tüm 11 metni
manifestle yeniden doğrulamak için:

```sh
python scripts/check_structure_review.py tests/fixtures/structure_review/manifest.json data/raw/structure-review --output results/structure_review/verified.json
```

Bu komut kaynakları indirmez; manifestteki hash'lerle eşleşen yerel metinleri kullanır.
PDF'te üstbilgi olduğu doğrulanmış başlıklar için `parse_structure(doc,
repeated_headers=("RAPOR BAŞLIĞI",))` veya inceleme komutunda
`--repeated-header "RAPOR BAŞLIĞI"` kullanılabilir. İlk başlık korunur,
tekrarları metin silinmeden paragraf sayılır. Yeni kaynak sürümleri için inceleme
tekrarlanmalıdır.
