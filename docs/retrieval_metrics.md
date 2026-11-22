# Kanıt konumuna dayalı retrieval metrikleri (#69)

Eski ragson1 projesinin `src/trrag/evaluation.py` dosyasındaki aralık birleştirme,
iki işaretçili örtüşme ve tüm indeks üzerinden ideal sıralama hesapları mevcut
`Document`/`Chunk` modeline uyarlandı. Eski projedeki Recall alanı karakter
kapsamasını hesaplıyordu; burada Recall ve Coverage ayrı tanımlıdır. Eski
parçalanma yaklaşımı yerine kanıtı örten asgari parça sayısı kullanılır.
Bootstrap ve diğer istatistikler #89 kapsamında kalır.

## Kullanım ve #70 entegrasyonu

```python
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation import retrieval_metrics, summarize_retrieval

documents = {doc.doc_id: doc for doc in load_documents()}
questions = load_questions()
# corpus_chunks: değerlendirilen yöntemin indekslediği tüm Chunk nesneleri.
# ranked_by_qid: arama motorunun soru başına sıraladığı Chunk nesneleri.
rows = [
    retrieval_metrics(
        question, ranked_by_qid[question["qid"]],
        document=documents[question["doc_id"]],
        corpus_chunks=corpus_chunks, k=5,
    )
    for question in questions
]
summary = summarize_retrieval(rows)
```

`corpus_chunks` zorunludur; yalnız getirilen parçalarla IDCG hesaplanmaz. #70
sıralamasında karşılaştırılabilir @10 sonuçları için en az `max(k, 10)` sonuç
istenmelidir. Daha az aday varsa kısa sıralama geçerlidir; eksik sıralar sıfır
kazanımdır. @k ilk k parçayı, MRR/nDCG her zaman ilk 10 parçayı kullanır.
Bu modül token bütçesi uygulamaz; bütçe deneyleri ayrı koşucu ayarıdır.

Soru biçimi #56 okuyucusundaki `qid`, `doc_id`, `question_type` ve
`evidence: [{"start": 10, "end": 20}]` alanlarını kullanır. Kaynak konumları
Python karakter indeksleridir, bitiş hariçtir; UTF-8 bayt veya token indeksi
değildir. Metin normalize edilmez. `chunk.text`, hedef belgenin belirtilen
aralığıyla birebir eşleşmelidir. C5'in `embedding_text` başlık bağlamı ölçümlere
eklenmez. Farklı belgeler aynı konumları taşısa da kanıt kazanımı sağlamaz.

## Kesin tanımlar

Her soruda birebir yinelenen kanıt aralıkları tek sayılır. Farklı, örtüşen
kanıtlar Recall/Fragmentation için ayrı kanıttır; karakter hesaplarında
birleşimleri kullanılır. `G` kanıt karakterleri birleşimi, `R_k` doğru belgedeki
ilk k parçanın birleşimi olsun.

| Çıktı | Tanım |
|---|---|
| `evidence_recall_at_k` | Tamamı `R_k` içinde kalan kanıt aralığı sayısı / farklı kanıt aralığı sayısı. Birden çok bitişik parça birlikte kanıtı tamamlayabilir. |
| `evidence_coverage_at_k` | `G` ile `R_k` ortak karakter sayısı / `G` uzunluğu. |
| `context_precision_at_k` | Kapsanan kanıt karakteri / ilk k parçanın belge başına birleştirilmiş toplam uzunluğu. Yanlış belge yalnız paydayı büyütür. |
| `mrr_at_10` | İlk 10 içinde pozitif kanıt örtüşmesi olan ilk parçanın sırasının tersi; yoksa 0. |
| `ndcg_at_10` | Parça kazanımı = o parçanın kanıtla ortak karakteri / `G` uzunluğu. DCG = ilk 10 için kazanım / `log2(sıra+1)` toplamı. IDCG aynı hesabın tüm indeks adayları kazanıma göre sıralanınca elde edilen değeridir. IDCG sıfırsa sonuç 0. |
| `boundary_fragmentation` | Her kanıtı boşluksuz örten asgari indeks parçası sayısının kanıtlar üzerinde ortalaması. 1 bütün, 2 iki parçalı kanıttır; düşük değer daha iyidir. Retrieval sıralamasından bağımsızdır. |

Parçalanma hesabı aralıkları birleştirmeden, her adımda erişilebilir en sağa
uzanan parçayı seçer. Herhangi bir kanıt indeks tarafından tam kapsanmıyorsa
`boundary_fragmentation=None`, `uncovered_evidence_count>0` döner; eksik kaynak
kapsaması sahte bir parçalanma puanına dönüştürülmez. Boş retrieval sıralamasının
Recall, Coverage, Precision, MRR ve nDCG değerleri sıfırdır; parçalanması yine
indeksin durumuna bağlıdır.

`cevapsiz` sorularda altı metrik de `None`, `excluded=True`,
`exclusion_reason="cevapsiz"` olur. Özet, bu soruları ortalamaya katmaz;
`total_questions`, `evaluated_questions`, `excluded_questions` ve `exclusions`
ile ayrı raporlar. `source_incomplete_questions` eksik kapsanan soruları,
`metric_counts` her ortalamanın gerçek paydasını gösterir. Geçerli değeri
olmayan ortalama `None` olur. Farklı k değerleri aynı özet içinde kabul edilmez;
yöntem ve diğer deney ayarlarını da koşucu ayrı gruplamalıdır.

Boş/yanlış kanıt, cevapsız soruda kanıt, geçersiz k, kaynak metniyle uyuşmayan
parça, indekste bulunmayan sıralama öğesi veya yinelenen `(doc_id, chunk_id)`
açık hata üretir. Farklı kimliklere sahip örtüşen parçalar geçerlidir.

## Elle hesaplanan kabul örneği

30 karakterli kaynakta tek kanıt `[10,20)` olsun. Sıralama:
yanlış belgeden 10 karakter, doğru belgeden `[10,15)`, sonra `[15,20)`.
İndeks başlangıçta yalnız bu üç parçadan oluşur.

| Ölçüm | k=2 | k=3 |
|---|---|---|
| Recall | 0 | 1 |
| Coverage | 5/10 = 0.5 | 10/10 = 1 |
| Context Precision | 5/15 = 1/3 | 10/20 = 0.5 |
| MRR@10 | 1/2 | 1/2 |
| Boundary Fragmentation | 2 | 2 |

İki durumda da nDCG@10:
`(0.5/log2(3) + 0.5/log2(4)) / (0.5 + 0.5/log2(3))`.
İndekse getirilmeyen tam `[10,20)` parçası eklenince aynı sıralamanın DCG'si
değişmez; IDCG `1 + 0.5/log2(3) + 0.5/log2(4)` olur ve nDCG düşer.
Parçalanma da 1 olur. Böylece IDCG'nin yalnız retrieval sonuçlarından
hesaplanması ve parçalanmanın arama başarısıyla karıştırılması engellenir.

## Doğrulama

Kurulumdan sonra:

```sh
python -m pytest tests/test_retrieval_metrics.py -q
python -m pytest -q
ruff check .
```

Paket henüz editable kurulmadıysa Mac/Linux'ta test komutuna `PYTHONPATH=src`
eklenebilir. Testler model indirmez ve ağ bağlantısı kullanmaz.

33 yeni test; yukarıdaki kesirleri kayan nokta toleransıyla, tam/kısmi/boş
kapsamayı, yanlış belgeyi, kanıt ve parça overlap'ini, duplicate kimlikleri,
eksik indeksi, minimum parça sayısını, @10 kesimini, cevapsız raporlamayı,
Unicode/CRLF konumlarını ve girdilerin değişmemesini doğrular. #56 JSONL
okuyucuları → C5 → metrikler hattı sentetik bir Türkçe yönetmelikle sınanır.
Yerel toplam: 114 test başarılı. Bunlar metrik doğrulamasıdır; yeni retrieval
veya nihai araştırma deneyi sonucu değildir.
