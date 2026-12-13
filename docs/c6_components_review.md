# 30 — C6 bileşenlerini tek tek kapatma

Aşağıdaki sayılar başlangıç politikasının tarihsel kabul kaydıdır. 31. görevde
politika kalibre edilmiştir; [güncel seçim kaydı](c6_tuning.md). 38. görevin
kalite ablasyonları yeni politikayla yapılacaktır.

Bu görev 29 ile aynı PR'dadır. 30'un tek ön koşulu 29 olduğundan iki
görevin kodu birlikte incelenebilir. Dış ön koşulu olan 31/38 ve sonraki
deney görevleri bu PR'a dahil değildir; burada kalite düşüşü ölçülmez.

## Bileşenlerin anlamı

| Ablasyon | `components` anahtarı | Kapalıyken davranış |
|---|---|---|
| A1 | `structural_boundaries` | C5 madde/fıkra/başlık paketlemesi kullanılmaz; aday C5 ise C2 çalışır. |
| A2 | `semantic_transitions` | Konu geçişi için embedding çağrılmaz; C4 çalışmaz. Ölçülmeyen semantik alanlar `null` olur. |
| A3 | `adaptive_size` | Boyut kuralları değerlendirilmez; `default_chunk_size` dış üst sınıra kırpılarak kullanılır. |
| A4 | `overlap` | Politikada veya constructor'da istenen oran ne olursa olsun etkin overlap sıfırdır. |
| A5 | `strategy_selection` | Belge özelliklerine göre yöntem seçilmez; `fixed_method` kullanılır. |

Varsayılanlar beş bileşeni de açıktır. `fixed_method` başlangıçta C2'dir;
politikada C4 veya C5 de seçilebilir. Bu sabit yöntem A1/A2 ile kapatılmış
bir bileşen gerektiriyorsa yine C2'ye düşer; böylece bir anahtar başka bir
anahtarı sessizce yeniden açmaz.

A1 yalnız C5'in yapısal paketleme davranışını kaldırır: kaynak başlıkları
silinmez, temel yapısallık ölçümü korunur. C2 paragraf/cümle ayırıcılarını
kullanabilir; madde/fıkra bütünlüğünü C5 gibi zorlamaz. A1'de ilk strateji
kuralı aday C5'i seçmişse bir sonraki kural aranmaz; aday korunup etkin
yöntem C2 yapılır. Böylece A1 ve belgeye göre yöntem seçimini kaldıran A5
aynı işlem değildir.

A2'de `topic_transition_count`, `topic_transition_density` ve
`mean_sentence_similarity` ölçülmediği için `null` kaydedilir. Kaynaktan
bilinen `sentence_boundary_count` yine n-1'dir. `null` alan kullanan
koşullar eşleşmez. Özellikle "ölçülmedi" durumu yoğunluk 0 kabul edilip
`long_stable_document` boyut kuralını tetiklemez. Bu anahtar C6'nın konu
geçişi hesaplamasını kaldırır; daha sonra retrieval indeksinin gerektirdiği
embedding hesabını kapattığını iddia etmez.

### A2 ile boyut seçimi arasındaki etkileşim

**A2'yi tek başına kapatmak, mevcut politikada yalnız yöntem/geçiş
tespitini değiştirmez; boyut seçimini de etkiler.** Tam C6'da 256 alan
42 belge ve 1024 alan 1 belge, A2 kapalıyken 512 alır. Diğer 17 belge
512'de kalır. Böylece 60 belgenin **43'ünde bütçe değişir**; ayrıca
37 belgenin yöntemi C4'ten C2'ye döner, 23 belge C5'te kalır.

Sebep, hem `frequent_transitions` hem `long_stable_document` boyut
kurallarının semantik yoğunluğu kullanmasıdır. A2 bu ölçümü kaldırdığında
iki kural da eşleşmez ve varsayılan 512 seçilir. Ölçülmeyen skorlar `null`
olarak korunur; standart A2 koşusunda boyut kuralları semantik veri kullanmaz.

38. görevde tam C6 ile yalnız A2 kapalı sürüm karşılaştırılırsa sonuç,
**geçiş tespitini kaldırmanın yöntem ve boyut üzerindeki toplam etkisidir**;
boyuttan bağımsız bir anlamsal bileşen katkısı olarak raporlanmamalıdır.
Boyut etkisini kontrol eden ek karşılaştırma için iki tarafta da A3
kapatılır; yalnız A2 durumu değiştirilir. Aynı politika, dış üst sınır,
overlap, model ve veri bölümü korunur:

```sh
python scripts/inspect_adaptive_chunks.py --disable-component adaptive_size --chunk-size-cap 512 --output-dir results/c6_a2_reference_fixed
python scripts/inspect_adaptive_chunks.py --disable-component adaptive_size --disable-component semantic_transitions --chunk-size-cap 512 --output-dir results/c6_a2_without_semantic_fixed
```

Her iki tarafta istenen ve etkin bütçe 512, boyut kuralı `fixed_size`
olmalıdır. Yalnız `--chunk-size-cap 512` vermek yeterli değildir; bu üst
sınır 256 seçen kuralları kapatmaz. Bu eşleştirilmiş deney sabit boyut
koşulundaki A2 etkisini ölçer; tam uyarlanabilir C6 karşılaştırmasının
yerine geçmez. İki karşılaştırma 38'de ayrı etiketlerle raporlanmalıdır.
Burada retrieval/yanıt kalitesi sonucu veya bileşen katkısı hesaplanmadı.

A5 sadece otomatik yöntem seçimini kaldırır. A3 açık kaldığı sürece boyut
seçimi devam eder; bu nedenle A5 kapalıyken konu geçişi özelliği boyut
seçimi için hesaplanabilir. Sabit yöntem ve sabit boyut istenirse A5 ve
A3 birlikte kapatılır. A2 de kapalıysa semantik alanlar boyut seçiminde
kullanılmaz. Bütün kombinasyonlarda kaynak metin, token üst sınırı ve
ilerleyen kaynak aralıkları korunur.

## Ayarlama ve kayıt

`configs/c6.yaml:c6.components` bütün anahtarları içerir. API'de yalnız
değiştirilecek bileşenleri veren `components={...}` sözlüğü politikayı ezer.
Eski politikalarda alan yoksa beşi de açık kabul edilir. Bilinmeyen adlar,
`"false"` gibi metinler ve 0/1 gibi sayılar boolean yerine kabul edilmez.

```python
chunker = get_chunker("C6", components={"overlap": False, "adaptive_size": False})
chunks, decision = chunker.chunk_with_decision(doc)
```

```sh
python scripts/inspect_adaptive_chunks.py --disable-component structural_boundaries --output-dir results/c6_a1
python scripts/inspect_adaptive_chunks.py --disable-component semantic_transitions --output-dir results/c6_a2
python scripts/inspect_adaptive_chunks.py --disable-component adaptive_size --output-dir results/c6_a3
python scripts/inspect_adaptive_chunks.py --disable-component overlap --output-dir results/c6_a4
python scripts/inspect_adaptive_chunks.py --disable-component strategy_selection --output-dir results/c6_a5
```

`--disable-component` birden çok kez kullanılabilir. Aynı çıktı klasörünün
üzerine yazılmaz. CLI'ın CSV çıktısında her bileşen için ayrı boolean
sütunu, JSON kararlarında ve chunk metadata'sında `components` sözlüğü
bulunur. Etkin bayraklar politika hash'ine dahildir. `candidate_method`,
`method_override`, `requested_overlap` ve etkin `overlap`, değişen kararın
nedenini korur. A3/A5 kapalıysa kural adı `fixed_size`/`fixed_strategy` olur.

## Kontrol

516 otomatik test ve Ruff başarılıdır. Yeni kontroller her anahtarın
gerçek etkisini, 32 kombinasyonun üç kaynak üzerindeki kapsam/bütçesini,
ölçülmeyen semantiğin yanlış boyut kuralı tetiklememesini ve CLI'daki
bileşen seçiminin JSON/CSV'ye yansımasını doğrular. Açıkça bütün anahtarları
açmak ve eski politikalara varsayılanları eklemek aynı sonucu verir.

Bağımsız incelemede özellik/C6/bileşen testlerinden 114 kontrol ve Ruff
geçti; üç sabit yöntemle 192 ek bayrak/belge kombinasyonunda hata bulunmadı.
Bu küçük kontrollü testlerin embedding'leri sahtedir. 60 gerçek belgenin
BGE-M3 vektörleriyle yapılan karşılaştırma aşağıdaki kabul kaydında tutulur.

## 60 belgede tam C6 ve beş kapatma koşusu

30 Kasım 2026. 29. görevde gerçek BGE-M3 ile üretilmiş ortak önbellek
(`cache/c6_review`, sabit model/revizyon ve max_seq_length=1536) kullanıldı.
Bu karşılaştırmada vektörler sahte değildir; her senaryoda `computed=0`
olması önceden hesaplanmış gerçek vektörlerin tekrar kullanıldığını gösterir.
Tam C6 ve tek bir bileşeni kapalı A1-A5 ile toplam **360 belge-senaryo**,
**17.872 parça** doğrulandı.

| Senaryo | C2 belge | C4 belge | C5 belge | Parça | Embedding çağrısı |
|---|---:|---:|---:|---:|---:|
| Tam C6 | 0 | 37 | 23 | 3598 | 97 |
| A1 kapalı | 23 | 37 | 0 | 3347 | 97 |
| A2 kapalı | 37 | 0 | 23 | 2040 | 0 |
| A3 kapalı | 0 | 37 | 23 | 2348 | 97 |
| A4 kapalı | 0 | 37 | 23 | 3562 | 97 |
| A5 kapalı | 60 | 0 | 0 | 2977 | 60 |

Her parçada gerçek tokenizer sayımı, kaynak dilimi, ilerleyen ve tam kaynak
kapsamı, C6 kimliği, seçili üst sınır, C5 embedding metni bütçesi ve bileşen
metadata'sı denetlendi. A4'te kaynak ayrıca birleştirilip birebir eşitlendi.
A3'te 60 belgenin tamamında 512 token bütçesi seçildi. A2'de semantik
ölçümler `null` kaldı; bu koşuda hiçbir embedding çağrısı gerçekleşmedi.

Tam C6'nın özellik değerleri, yöntem/boyut kararları ve kaynak parça
aralıkları, 29. görevin ilk 60 belgeli gerçek koşusuyla birebir eşleşti.
Yeni bileşen alanları ve bunları kapsayan politika hash'i eklenmiştir;
eski hash ile yeni kayıtların hash'i aynı olmak zorunda değildir.
Tam açık güncel politika SHA-256:
`6b7349f62c7e582b10b260ff50238726462f4eac2e9167f047ad1f72cc23ef90`.

Kabul kayıtları `results/c6_components_20261130/validation.json` ve
`decisions.jsonl` içindedir; Git'e eklenmez. Önceki CLI komutlarıyla yeni
çıktı klasörleri ve `--set paths.cache_dir=cache/c6_review` kullanılarak
gerçek vektörler yeniden kullanılabilir.

Bu sayılar parça ve kontrol sayılarıdır; yöntem kalitesi, retrieval metriği
veya bileşen kaldırılınca kalite kaybı ölçümü değildir. 38. görevin
doğrulama deneyleri için gerekli anahtarlar ve izlenebilirlik sağlanmıştır.
