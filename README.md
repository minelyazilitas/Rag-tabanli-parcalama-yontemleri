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
