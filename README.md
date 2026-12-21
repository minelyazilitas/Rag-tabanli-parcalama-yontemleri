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

## Teslim kontrolleri

Sanal ortamı etkinleştirdikten sonra depo kökünde çalıştırın.

```sh
python -m pip install -e ".[dev]"
ruff check .
pytest -q
python scripts/reproduce.py --no-llm --only data
python scripts/reproduce.py --no-llm --only analysis
```

Son iki komut veri bölmelerini ve doğrulama istatistiklerini kayıtlı sonuçlarla
karşılaştırır. Model yanıtlarını yeniden üretmez.

- [Nihai deneyler](docs/final/README.md)
- [CSV ve LaTeX tabloları](docs/exported_tables/README.md)
- [Karma puanların judge ile karşılaştırılması](docs/human_judge_agreement/README.md)

## Deneyleri tekrar çalıştırma (#49)

Aynı paket sürümleriyle kurmak için (Python 3.11):

```
pip install -r requirements.lock
pip install -e . --no-deps
```

NVIDIA kartta yanıt üretimi yapılacaksa önce `pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu126` çalıştırın.

Bütün deneyleri sırayla çalıştırmak için:

```
python scripts/reproduce.py            # yanıt üretimi ve judge dahil, NVIDIA kart gerekir
python scripts/reproduce.py --no-llm   # yalnız erişim, Mac'te de çalışır
python scripts/reproduce.py --list     # adımlar
python scripts/reproduce.py --only sweep
```

Sıra: veri kontrolü ve bölme, C1-C5 taraması, C6 eşik araması, doğrulama koşuları,
ablasyonlar, istatistik, test kümesindeki nihai koşular ve grafikler. Sonuçlar
`results/reproduce/` altına yazılır, depodaki dosyalar değişmez. Her adımdan sonra
sonuçlar `docs/` altındaki tablolarla karşılaştırılır. Erişim sonuçları farklıysa betik
durur. Yanıt ve judge puanları ekran kartına göre biraz değişebildiği için onlarda yalnız
uyarı verir. Bütün kontroller `results/reproduce/checks.txt` dosyasına yazılır. Yarıda
kalırsa aynı komut biten koşuları atlayıp devam eder. Tarama 240 koşu olduğu için en uzun
adım odur.

## Deney koşucusu

Kurulumdan sonra doğrulama kümesinde C1 çalıştırmak için:

```sh
python -m trchunk.run --config configs/c1.yaml --split val
```

Sonuç klasörüne `config.yaml`, `per_question.csv`, `summary.csv` ve
`summary.json` yazılır. Başka bir yöntem için `--set method.name=C5`,
CPU kullanmak için `--set embedding.device=cpu` ekleyebilirsiniz.
İlk çalıştırmada model dosyaları indirilir; embedding'ler sonraki koşular için
önbelleğe alınır.

### Ayar taraması (#77)

```sh
python -m trchunk.sweep --list   # denenecek ayarlar ve hangilerinin tamamlandığı
python -m trchunk.sweep          # koşar; yarıda kesilirse aynı komut kaldığı yerden devam eder
python -m trchunk.run --selected C3 --split val   # seçilen ayarla tek koşu
```

Denenecek kombinasyonlar ve seçim kuralı `configs/sweep.yaml` içindedir. Bütün
sonuçlar `results/sweeps/<ad>/results.csv` tablosunda toplanır; `recall_at_k` gibi
sütunlar o satırın kendi `top_k` değeriyle hesaplanır. Seçilen ayarlar
`configs/selected.yaml` dosyasına yazılır. Tarama yalnız train/validation
bölümünde çalışır.

C1–C5 taramasının 135 satırlık tablosu: [docs/sweep_c1_c5_val.csv](docs/sweep_c1_c5_val.csv).

C6 eşik araması ve seçimin uygulanması:

```sh
python -m trchunk.tune_c6 --list
python -m trchunk.tune_c6 --set paths.cache_dir=cache/c6_review --apply
python -m trchunk.run --config configs/c6_eval.yaml --split val
```

Kalite/maliyet kuralı, doğrulama kapsamı ve kayıtlar [31. görev protokolünde](docs/c6_tuning.md).

### Maliyet ölçümü (#84)

```sh
python -m trchunk.run --selected C5 --set cost.measure_timings=true
```

Özet tablosunda parça sayısı (`n_chunks`), indeks boyutu (`index_bytes`) ve soru
başına LLM'e giden token (`mean_context_tokens`) her koşuda doludur.
`indexing_seconds` (parçalama + embedding + FAISS) ve `mean_query_ms` (tek soru:
embedding + arama) yalnız bu modda ölçülür. Normal koşuda embedding'ler
önbellekten geldiği için süreler yöntemin maliyetini göstermez ve boş bırakılır.
Süreleri yalnız aynı makinede, başka yük yokken alınmış koşular arasında karşılaştırın.

### Yanıt üretimi (#83)

```sh
pip install -e ".[llm]"   # 4-bit için accelerate ve bitsandbytes (NVIDIA)
python -m trchunk.run --selected C3 --set llm.enabled=true
```

Ayarlardaki sabit LLM, bütçeli bağlamla her soruya yanıt üretir. Bilgi bağlamda
yoksa "Belgede bu bilgi yok." yazması istenir; dayandığı parçalar son satırdaki
`Kaynak: [1], [3]` ifadesinden okunur. Yanıtlar, kaynaklar ve giriş/çıkış token
sayıları `per_question.csv` içindedir; `answers.jsonl` ayrıca beklenen yanıtı ve
modele verilen parçaları taşır. Sıcaklık 0 ve seed sabittir.

4-bit kullanılamayan makinede (ör. Mac) `--set llm.quantization=null` verin.
Nicemleme yanıtı değiştirebileceğinden karşılaştırılacak bütün koşular aynı
ayarla ve aynı tür makinede yapılmalıdır.

Mac'te Torch ve FAISS wheel'leri farklı OpenMP kopyaları taşıyabildiğinden,
FAISS otomatik olarak ayrı bir süreçte ve tek iş parçacığıyla çalışır.
Ek ortam değişkeni gerekmez. Aynı FAISS indeksi, skorlar ve dosya biçimi
kullanılır; indeksleme ve arama sürelerine süreç başlatma/aktarım maliyeti de
dahildir. Windows ve Linux'ta FAISS aynı süreçte çalışmaya devam eder.

### Yanıt puanlama: LLM-as-a-Judge (#85)

```sh
python -m trchunk.run --selected C3 --set llm.enabled=true --set judge.enabled=true
python -m trchunk.judge results/<koşu klasörü>   # yanıtları önceden üretilmiş koşuyu puanlamak için
```

Yanıtlar, yanıtı üreten modelden farklı bir modelle (`judge.model`, varsayılan
Qwen3-8B, 4-bit) üç ölçütte 0–2 arası puanlanır. **Doğruluk:** yanıt referans
yanıtla uyuşuyor mu? **Bilgi tamlığı:** sorunun istediği bilgilerin (referansa
göre) ne kadarı yanıtta var? **Kaynağa bağlılık:** yanıttaki her bilgi modele
verilen parçalarda yazıyor mu? Puanlar `per_question.csv` dosyasındaki `judge_*` sütunlarına, ortalamalar
özet dosyalarına yazılır. Gerekçeler ve ham çıktılar `judgments.jsonl`
dosyasındadır. Üç ölçütte de 2 en iyi puandır. Bozuk JSON gelirse aynı soru tekrar sorulur. Ayrıntılar ve elle
kontrol: [docs/judge_review.md](docs/judge_review.md).

## Arayüz

Sistemi elle denemek ve sunmak için yerel bir web arayüzü var. Soru sorulur,
yanıtın dayandığı parçalar belgede renkli işaretlenir. Veri setindeki sorularda
doğru yanıt, kanıtın yeri ve erişim metrikleri de gösterilir. Altı yöntem aynı
soruda yan yana karşılaştırılabilir. Sonuçlar sayfası `docs/final` tablolarını
ve C6'nın belge başına kararlarını gösterir.

Mac / Linux:

```
python arayuz/sunucu.py
```

Windows:

```
.venv\Scripts\python.exe -X utf8 arayuz\sunucu.py
```

Sonra tarayıcıda `http://127.0.0.1:8790` açılır. Yalnız bu bilgisayardan
erişilir. Ayarlar deneylerle aynıdır; tek fark, arayüz bölüm ayırmadan 60
belgenin hepsinde arar. Bu yüzden tek sorudaki metrikler `docs/final`
tablolarıyla birebir tutmayabilir. Yanıt modeli (Qwen3-4B, 4-bit) için NVIDIA
ekran kartı gerekir; 8 GB'ta denendi. İlk açılışta indeksler `indexes/arayuz`
altına kurulur, yeni embedding'ler `cache/arayuz.sqlite`'a yazılır; deney
önbelleği yalnız okunur. Hakem puanları canlı hesaplanmaz, nihai koşunun
kayıtlı puanlarıdır.

## Klasörler

- `src/trchunk/core` : Document ve Chunk sınıfları
- `src/trchunk/data` : belgeleri okuma, temizleme, veri seti
- `src/trchunk/text` : cümle bölme, token sayma
- `src/trchunk/chunking` : C1-C6 parçalama yöntemleri
- `src/trchunk/retrieval` : embedding ve FAISS
- `src/trchunk/generation` : LLM ile cevap üretme
- `src/trchunk/evaluation` : metrikler ve istatistik
- `src/trchunk/run.py`, `sweep.py`, `tune_c6.py` ve `scripts/reproduce.py` deneyleri çalıştırır.
- `configs` : deney ayarları
- `data/raw` : ham PDF/DOCX dosyaları (githuba yüklenmiyor)
- `data/processed` : temizlenmiş metinler
- `scripts`, `tests`, `figures`

`core` klasörü başka hiçbir modülü import etmemeli. Parçalama yöntemleri de FAISS veya LLM kısmına bağlı olmamalı, bileşenleri `src/trchunk/run.py` içinde birleştiriyoruz.

## Chunk boyutu ve overlap duyarlılık grafikleri (#95)

Depo kökünden tek komutla dört grafiği PNG ve PDF olarak `figures/` altına yazın.

```sh
python scripts/plot_sensitivity.py
```

Komut varsayılan olarak `docs/sweep_c1_c5_val.csv` tablosunu kullanır. Başka bir
tarama tablosu için CSV yolunu ilk argüman olarak verin veya çıktı dizinini
`--output-dir` ile belirtin. Grafikler `top_k=5` satırlarındaki `recall_at_k` ve
`mean_context_tokens` değerlerini gösterir. Chunk boyutu grafiğinde her çizgi
sabit bir overlap oranını, overlap grafiğinde ise sabit bir chunk boyutunu
temsil eder. Her yöntem kendi panelinde aynı ölçekle gösterilir.

## Kör insan değerlendirmesi (#93)

#37'deki C1–C6 koşu klasörlerini kullanarak 100 yanıtlık formu üretin.
Her klasörde koşucunun yazdığı `summary.json` ve `answers.jsonl` bulunmalı.

```sh
python scripts/blind_review.py <C1-koşusu> <C2-koşusu> <C3-koşusu> <C4-koşusu> <C5-koşusu> <C6-koşusu>
```

Örneklem yöntem ve soru türü çiftlerine turlar halinde dağıtılır. Bir grup
tükenirse kalan satırlar diğer gruplardan alınır. `--size` örneklem büyüklüğünü
belirler. Betik varsayılan olarak işletim sisteminden rastgele bir tohum alır ve
`results/blind_review/seed.txt` dosyasına kaydeder. Aynı girdiler ve örneklem
büyüklüğüyle formu yeniden üretmek için bu değeri `--seed` ile verin.

Puanlama verisi olarak değerlendiricilere yalnız `results/blind_review/form.csv`
dosyasını verin. Puanlama sırasında depodaki yanıt ve sonuç tablolarına bakmadan
yalnız formu kullanın. [Puanlama talimatı](docs/blind_review_instructions.md)
doğruluk, tamlık ve kaynağa bağlılık alanlarını açıklar. `key.csv` ve `seed.txt`
yalnız koordinatörde kalır. Form ve anahtar `review_id` ile birleştirilir.
`docs/e2e_val/per_question.csv` modele verilen bağlam metnini içermediği için form
girdisi olarak ham koşu klasörleri kullanılır.

## Doğrulama sonuçlarının karşılaştırma grafikleri (#96)

```sh
python scripts/plot_results.py
```

Komut `figures/` altında yöntem karşılaştırması, belge kategorisi, kalite–maliyet
ve ablasyon için birer PNG ve PDF üretir. İlk iki grafik #89'un %95 belge
bootstrap aralıklarını kullanır. Ablasyon grafiği #88'deki Recall@20 değerlerini
ve tam C6'ya göre yüzde puan farkını gösterir.

Kalite–maliyet grafiği C1–C5 için #37'de seçilen chunk boyutu ve overlap ile
#77'nin `k=5` koşularındaki Evidence Recall@5 ve ortalama bağlam tokenını kullanır.
C6 noktası, #37'de kaydedilen bütçeli bağlamın ilk beş parçasından hesaplanır.
Betik, önce her sorunun kaynak konumlarını ve token sayısını özgün `k=20`
sonuçlarına karşı doğrular. Cevapsız sorular Recall ortalamasına katılmaz,
bağlam tokenı ortalamasına katılır. [C6 özeti](docs/validation_analysis/c6_top5_summary.json)
ham koşu klasörüyle yeniden üretilebilir.

```sh
python scripts/replay_c6_top5.py <C6-koşusu>
python scripts/plot_results.py --c6-top5-summary results/c6_top5_summary.json
```

## Nasıl çalışıyoruz

Herkes kendi branch'inde çalışıyor, main'e direkt push yok. İş bitince PR açıp açıklamaya `Closes #issue_no` yazıyoruz.

## C6 belge özellikleri

`trchunk.chunking.features.extract_features(doc)` başlık/madde/numaralı liste
yoğunluklarını, paragraf ve cümle uzunluklarını, tablo oranını ve komşu cümlelerin
konu geçişi yoğunluğunu döndürür. Strateji veya chunk boyutu seçmez. Token sayımı,
cümle bölme, yapı tanıma ve embedding önbelleği ortak modüllerden gelir.

```python
from trchunk.chunking.features import extract_features

features = extract_features(doc, embedder=embedder)
```

Birden çok belgede aynı `Embedder` nesnesini kullanın. Verilmezse süreç içinde
varsayılan model paylaşılır; boş ve tek cümleli belgelerde model çağrılmaz.

```sh
python scripts/extract_document_features.py --output results/document_features.csv
python scripts/doc_stats.py --output-dir results/doc_stats
```

İlk komut anlamsal özellikleri de çıkarır; ikinci komut aynı temel ölçümlerle
belge/kategori istatistiklerini üretir ve embedding modeli çağırmaz.
Ölçümlerin tanımı ve doğrulama sınırları [özellik inceleme kaydında](docs/c6_features_review.md).

## C6 strateji ve boyut seçimi

```python
from trchunk.chunking import get_chunker

chunker = get_chunker("C6", embedder=embedder)
chunks, decision = chunker.chunk_with_decision(doc)
```

İlk eşleşen kural `configs/c6.yaml` üzerinden C2/C4/C5 ile token bütçesini
seçer. `get_chunker("C6", chunk_size=512)` seçilen bütün boyutlara 512 üst
sınırı koyar. Her parça C6 kimliğiyle yöntemi, boyutu ve kural adlarını taşır;
kaynak aralıkları ve C5'in başlık bağlamı korunur.

```sh
python scripts/inspect_adaptive_chunks.py --output-dir results/c6_run
```

Komut belge başına seçim tablosunu, karar günlüğünü ve kaynak parçalarını
üretir. Kurallar, ayarlar ve sınırlar [C6 seçim kaydında](docs/c6_selection_review.md).

C6'nın beş bileşeni `configs/c6.yaml` içindeki `components` alanından,
API'deki kısmi `components` sözlüğünden veya komut satırından kapatılabilir:

```python
chunker = get_chunker("C6", embedder=embedder, components={"semantic_transitions": False})
```

```sh
python scripts/inspect_adaptive_chunks.py --disable-component semantic_transitions --output-dir results/c6_without_semantic
```

Kapatma davranışları ve kabul kontrolleri [30. görev kaydında](docs/c6_components_review.md).

Başlangıç eşikleriyle 60 belgede C2 hiç seçilmemiştir; seçim ağırlıkla
yapısal/tablosal belgelerde C5, diğerlerinde C4'tür. A2 kapatma, semantik
özelliklere bağlı boyut kurallarını da devreden çıkarır. Boyuttan bağımsız
A2 karşılaştırmasında iki tarafta da A3 kapatılmalıdır; ayrıntılar ve
eşleştirilmiş komutlar aynı inceleme kaydındadır.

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
değilse liste kabul edilir; bu bir sezgisel ayrımdır. Ondalık değerler ve tarihler
tek başlarına başlık sayılmaz. Metinsiz `1.1.1` gibi bir alt bölüm numarası ancak
eşleşen `1.1` üst başlığı varsa tanınır. `TYT`, `SAY`, `GÜNÜ` gibi kısa, tek
kelimelik büyük harfli hücreler açık başlık işareti olmadan başlık sayılmaz;
`Öz` ve `Amaç` gibi bilinen bölüm adları korunur.
`2 YIL`, `1 SERVİS`, `20 İŞ GÜNÜ` gibi sayı ve birimden oluşan hücreler de
başlık değildir; açık `# 2 YIL` başlığı veya `6502 SAYILI ... KANUN` adı korunur.

Tablo tanıma `|` veya sekmeyle ayrılmış satırları destekler. Ayrıca PDF'ten
hücreleri ayrı satırlara dökülmüş metinde `Tablo`, `Çizelge` veya `Table` başlığı
ardından en az dört hücre/satır ve iki sayısal değer görülürse tablo bloğu
oluşturur. Tablo atfı veya yalnız tablo başlığı yeterli değildir. Bu sezgi
`Tablo` etiketi taşımayan mevzuat eklerinde de ürün ve garanti/servis sütun
başlıkları birlikte bulunduğunda, aynı sayısal kanıt koşuluyla çalışır. Yeni
yönetmelik başlangıcı tabloyu sonlandırır; aynı yönetmeliğin tekrarlanan PDF
altbilgisi kaynakta kalır.
Bu sezgi
sütunları yeniden kurmaz, sayısal kanıtı olmayan tabloları kaçırabilir ve uzun
gövde hücreleri nedeniyle bir tabloyu birden çok bloğa ayırabilir. Dolayısıyla
`table` sayısı benzersiz PDF tablo sayısı değildir; PDF görüntülerinden tablo/OCR
çıkarmaz. [60 belge üzerindeki düzeltme kontrolü](docs/structure_pdf_review.md).

Kurulumdan sonra bir belgeyi elle kontrol etmek için:

```sh
python scripts/inspect_structure.py data/processed/WIKI-KIZKULESI.txt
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

## C5 yapısal parçalayıcı (#75)

`get_chunker("C5", count_tokens=ortak_sayac)` #74 ağacını kullanır. Boyuta sığan
bir maddenin bütün fıkraları birlikte kalır; uzun maddeler önce alt birimlerinden,
sonra paragraf/cümle sınırlarından bölünür. Tek cümle veya kelime de bütçeyi aşıyorsa
kelime ve en son kaynak karakter sınırlarına inilir; metin sessizce kırpılmaz.
Başlığı olmayan düz metinler aynı paragraf/cümle/kelime sırasıyla paketlenir.

```python
from trchunk.chunking import get_chunker
from trchunk.chunking.structure import get_embedding_text

# count_tokens, ortak embedding tokenizer'ıyla çalışan fonksiyondur.
chunker = get_chunker(
    "C5", count_tokens=count_tokens, chunk_size=512, overlap=0.1,
    include_heading_in_embedding=True,
)
chunks = chunker.chunk(doc)
embedding_inputs = [get_embedding_text(chunk) for chunk in chunks]
```

`count_tokens` dışarıdan verilir; C5 model yüklemez veya kelime sayısına düşmez.
Selim'in #53 ortak sayaç fonksiyonu hazır olduğunda doğrudan bu parametreye
bağlanabilir. Aynı anda tokenizer'ı ayrı ayrı yüklemeyin. #62'nin kaynak konumları
döndüren cümle bölücüsü `sentence_splitter=split_sentences` ile verilebilir;
verilmezse eski projenin sezgisel cümle sınırları kullanılır.

Her chunk'ın `heading_path` ve `heading_spans` metadata'sı vardır.
`include_heading_in_embedding=False` varsayılandır ve embedding girdisi kaynak
metnidir. Açıldığında kaynakta zaten yer almayan başlık bağlamı yalnız
`metadata["embedding_text"]` içine eklenir. Retrieval/embedding tarafı bu seçeneği
kullanmak için `get_embedding_text(chunk)` okumalıdır; `chunk.text` her zaman
`doc.text[start_char:end_char]` ile aynıdır. Hem kaynak hem embedding girdisi
`chunk_size` token sınırına tabidir; başlık eklemek gövde için kalan bütçeyi azaltır.
Başlık bağlamının kendisi bütçeye sığmıyorsa açık hata verilir.

Overlap, aynı başlık içinde tam yapısal birimlerle uygulanır. İstenen oran,
maddenin bölünmesini veya token sınırının aşılmasını gerektiriyorsa azaltılır ya
da atlanır; yeni başlık sınırını geçmez. `article_spans` içindeki `is_complete`
alanı, madde aralığının ilgili chunk içinde tam bulunup bulunmadığını gösterir.

[C5 kabul kaydı](docs/c5_review.md), gerçek BGE-M3 tokenizer'ıyla 11 belge ve
66 koşuldaki kontrolleri içerir. Yerel tokenizer ve kaynak dosyalarıyla tekrar:

```sh
python scripts/check_c5_review.py tests/fixtures/structure_review/manifest.json data/raw/structure-review --tokenizer BAAI/bge-m3 --chunk-size 512 --overlap 0.1 --output results/c5_review/512_overlap10.json
```

Kontrol komutu tokenizer'ı yalnız yerel önbellekten okur; model indirmez,
embedding/LLM veya retrieval deneyi çalıştırmaz.

## Belgedeki kanıt konumlarını bulma (#58)

Kurulumdan sonra depo kökünde belge kimliğini ve kanıt metnini verin.

```bash
python scripts/find_span.py WIKI-KIZKULESI "Tür: Gözlem kulesi Yayın kulesi"
```

Araç varsayılan olarak `data/documents.jsonl` dosyasını kullanır. Başka bir
manifest için `--documents PATH` ekleyin. Tek eşleşmede `{"start": 57, "end": 88}`
gibi bir JSON nesnesi, birden çok eşleşmede kaynak sırasına göre sıralanmış bir
JSON listesi döner. Örtüşen eşleşmeler de listelenir.

`[start, end)` aralığında başlangıç dahil, bitiş hariçtir. Konumlar
`load_documents` tarafından okunan `Document.text` üzerindeki Python karakter
indeksleridir. Boşluk, sekme ve satır sonu dizileri eşleştirmede tek boşluk
sayılır. `text[start:end]` özgün boşlukları korur. Boşlukları aynı şekilde
sadeleştirince dilim ve aranan kanıt eşittir. Harfler ve noktalama bire bir eşleşir.

Kanıt bulunamazsa stdout'a `[]`, stderr'e hata mesajı yazılır ve komut başarısız
çıkış kodu döndürür. Boş kanıt, geçersiz veya yinelenen belge kimliği ve manifest
okuma hataları da stderr'e yazılır ve başarısız çıkış kodu döndürür.

## Kanıt konumuna dayalı retrieval metrikleri (#69)

`trchunk.evaluation.retrieval_metrics(question, ranked_chunks, document=doc,
corpus_chunks=all_chunks, k=5)` Recall, Coverage, Context Precision, MRR@10,
nDCG@10 ve Boundary Fragmentation döndürür. Kanıtlar #56 soru formatından,
parçalar ortak `Chunk` modelinden okunur. Cevapsız sorular puan ortalamalarından
çıkarılır ve `summarize_retrieval(rows)` ile ayrı sayılır. Tüm indeksin verilmesi
nDCG'nin ideal sıralaması ve gerçek parça sayısı için zorunludur.

[Tanımlar, elle hesaplanan kabul örneği ve #70 entegrasyonu](docs/retrieval_metrics.md).

## 22 — Komşu cümle benzerlikleri

`sentence_similarities(doc, embedder, window_size=1)` ortak Türkçe cümle
bölücüyü ve dışarıdan verilen ortak `Embedder` nesnesini kullanır. Cümle başına
embedding, `embed_passages` üzerinden mevcut pasaj öneki ve disk önbelleğiyle
hesaplanır; fonksiyon yeni model veya tokenizer yüklemez.

```python
from trchunk.text.similarity import sentence_similarities

# embedder, bütün belgeler için bir kez oluşturulmuş ortak Embedder nesnesidir.
profile = sentence_similarities(doc, embedder, window_size=2)
for boundary in profile.boundaries:
    print(boundary.boundary_char, boundary.similarity)
    left_sentence = doc.text[slice(*boundary.left_span)]
    right_sentence = doc.text[slice(*boundary.right_span)]
```

`sentence_spans` kaynak metni boşluklar dahil kapsar; yalnız embedding girdisinin
kenar boşlukları atılır. `n` cümle için `n-1` sınır vardır. `window_size=1`
bitişik cümleleri karşılaştırır. Daha büyük pencerede sınırın solundaki ve
sağındaki en fazla o kadar cümlenin birim vektörleri ortalanıp kosinüsleri alınır;
pencereler birbirinin üzerine geçmez ve belge kenarında kısalır. Pencereyi
değiştirmek yeni embedding gerektirmez. Düşük benzerlik olası konu geçişidir;
eşik seçimi ve chunk üretimi sonraki görevlerdedir.

Boş veya tek cümleli belgede embedding çağrılmaz. Sıfır/sonlu olmayan vektör
ve hatalı cümle konumları açık hata verir. Uzun cümleler ortak modelin
`max_seq_length` ayarına tabidir; kaynak konumları değişmez.

Gerçek modelle kontrol etmek için:

```sh
python scripts/inspect_sentence_similarity.py tests/fixtures/semantic_topic_shift.txt --window-size 1 --output results/sentence_similarity/window1.json
```

`--config` ve ortak `--set` seçenekleri desteklenir. Çıktıda cümle/sınır/pencere
konumları, kosinüs skorları, model sürümü ve önbellek sayıları bulunur.
[Gerçek BGE-M3 kabul kontrolü](docs/sentence_similarity_review.md).

## 23 — C4 Semantic parçalayıcı

`get_chunker("C4", embedder=ortak_embedder, count_tokens=count_tokens)` komşu
cümle benzerlikleri düşük olan yerleri aday sınır seçer. `threshold_mode="fixed"`
ve `threshold=0.5` sabit kosinüs eşiğidir; `threshold_mode="percentile"` ve
`threshold=20` belgedeki skorların 20. yüzdeliğini kullanır. Varsayılan mod
yüzdeliktir; eşik verilmezse sabit modda 0.5, yüzdelikte 20 kullanılır. Yalnız
eşikten küçük skorlar kesilir; eşit skorlar rastgele bölünmez. Bunlar başlangıç
parametreleridir, deneyler için seçilmiş eşikler değildir. Eşik ayarı yalnız
doğrulama kümesinde yapılmalıdır.

```python
from trchunk.chunking import get_chunker
from trchunk.text import count_tokens

chunker = get_chunker(
    "C4", embedder=ortak_embedder, count_tokens=count_tokens,
    chunk_size=512, min_chunk_size=128, overlap=0.1,
    threshold_mode="percentile", threshold=20, window_size=1,
)
chunks = chunker.chunk(doc)
```

`chunk_size` kesin token üst sınırıdır. Küçük parçalar daha benzer komşuya
katılır; birleştirme sığmıyorsa komşu sınırları yeniden dengelenir. Alt hedefin
varsayılanı üst sınırın dörtte biridir. Kısa belge veya cümle sınırı kısıtlarıyla
alt hedef karşılanamadığında `metadata["min_size_exception"]` bunu açıkça
belirtir. Küçük parçaların onarımı bir anlam sınırını kaldırabilir; boyut
sınırları önceliklidir.

Boyutu aşan gruplar cümle sınırından bölünür. Tek cümle de bütçeyi aşarsa
kelime, tek kelime de aşarsa kaynak karakter sınırlarına inilir; metin kırpılmaz.
Bu parçalar `has_sentence_fragment=True` taşır. Overlap önceki parçanın tam
birimlerini kullanır; token bütçesi doluysa azaltılır veya atlanır.
`token_count`, `base_start_char`, `overlap_token_count`, seçilen eşik ve kesme
nedeni metadata'dadır. `is_semantic_boundary` sınırın anlamsal eşik koşulunu
sağladığını, `boundary_rebalanced` o sınırın boyut dengelemesi sırasında
eklendiğini ayrı ayrı belirtir. İkisi de doğru olabilir; bu durumda
`split_reason="min_size_rebalance"` üretim nedenini korur. Belge sonunda iki
alan da yanlıştır ve neden `document_end` olur.
`chunk.text` daima özgün kaynak aralığıdır; `overlap=0`
iken parçalar birleştirildiğinde kaynak birebir elde edilir. Ortak model ve
tokenizer çağırandan gelir; C4 ayrı model/tokenizer oluşturmaz.

Bir metni elle kontrol etmek için:

```sh
python scripts/inspect_semantic_chunks.py tests/fixtures/semantic_topic_shift.txt --chunk-size 128 --min-chunk-size 16 --overlap 0 --threshold-mode fixed --threshold 0.5 --output results/c4_review/topic.json
```

[C4 kabul kaydı ve kontrol sınırları](docs/c4_review.md).
