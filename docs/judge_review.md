# #85 — LLM-as-a-Judge kabul kaydı

Tarih: 15 Aralık 2026. Görev 35. İstemler yalnız **train** bölümünün yanıtlarında denendi ve
düzeltildi. Validation ve test sorularına bakılmadı.

## Ne yapıldı

- Üç ölçüt var ve her biri ayrı bir istekle puanlanır. Ölçek 0–2'dir; insan formu (#43) da aynı ölçeği kullanacak.
  - **Doğruluk:** Yanıtın verdiği bilgi referansla uyuşuyor mu? Bu ölçütte bağlam gösterilmez.
  - **Eksik bilgi:** Sorunun istediği bilgilerin (referansa göre) ne kadarı yanıtta var?
  - **Kaynağa bağlılık:** Yanıttaki her bilgi modele verilen parçalarda yazıyor mu? Bu ölçütte referans gösterilmez.
- Atlama kuralları:
  - `cevapsiz` sorularda eksik bilgi puanlanmaz.
  - Yanıt tam olarak "Belgede bu bilgi yok." ise kaynağa bağlılık puanlanmaz, çünkü denetlenecek iddia yoktur.
  - Cevapsız sorularda doğruluk puanlanır: "bilgi yok" diyen yanıt 2, bilgi uyduran yanıt 0 alır.
- Çıktı biçimi `{"gerekce": "...", "puan": 0|1|2}` şeklindedir.
  - Bozuk ya da eksik çıktı gelirse hata mesajı aynı sohbete eklenir ve en fazla `judge.max_retries` (varsayılan 2) kez yeniden sorulur.
  - Aynı istemi tekrarlamak işe yaramaz, çünkü greedy kod çözmede aynı çıktı gelir.
  - Bütün denemeler bozuk çıkarsa puan boş kalır ve hata `judgments.jsonl` dosyasına yazılır.
- Puanlayan model yanıt üreten modelle aynıysa koşu başlamaz. Bu kontrol hem `trchunk.run` hem `trchunk.judge` için geçerlidir.
- Çıktılar:
  - `per_question.csv` dosyasına `judge_*` sütunları eklenir.
  - Ortalamalar ve sayaçlar `summary.csv`/`summary.json` dosyalarına yazılır.
  - Gerekçeler ve ham çıktılar `judgments.jsonl` dosyasında tutulur.
  - Model, revizyon, istem özeti (`judge_prompt_sha`) ve commit bilgisi `judge.yaml` dosyasına yazılır.
- Doğruluk ortalaması iki ayrı değer olarak verilir:
  - `mean_judge_correctness`: yalnız cevaplanabilir sorular.
  - `mean_judge_correctness_unanswerable`: cevapsız sorular.
  - Ayrılmalarının nedeni, kaçınma davranışı ile yanıt kalitesinin tek bir sayıda karışmamasıdır.
- Model yükleme ve üretim, `AnswerGenerator` ile ortak `LocalLLM` sınıfına alındı. Yanıt üretimi değişmedi.
- Sweep anahtarı `judge` bölümünü yalnız `judge.enabled=true` olduğunda hesaba katar. Böylece eski tarama manifestleri geçerli kalır.

## Model seçimi

**Qwen/Qwen3-8B**, revizyon `b968826d9c46dd6066d109eabc6255188de91218`, Apache 2.0. Ayarlar:

- 4-bit NF4 nicemleme (üreteçle aynı ayar).
- Düşünme kipi kapalı.
- Greedy kod çözme.

Ölçülen kaynak kullanımı: yükleme 45 sn, yüklü haliyle 6,1 GB VRAM, en yüksek 7,0 GB. RTX 4060 Laptop'ın 8 GB belleğine sığıyor.

Neden bu model:

- Gemma, Llama ve Aya erişim onayı istiyor ve makinede HF girişi yok.
- Qwen3-8B onay istemiyor ve 8 GB'a sığıyor.
- Düşünme kipi her istekte yüzlerce token üretir. 37'deki yaklaşık 1100 istek için bu süre kabul edilemez.

**Risk: üreteçle aynı aileden** (Qwen3-4B-Instruct-2507).

- Bütün yöntemler aynı üreteçle karşılaştırıldığı için aile yanlılığı her yönteme eşit biner. Yöntemlerin sıralaması bundan etkilenmemeli.
- Mutlak puanlar ise iyimser olabilir.
- Ekip başka bir model isterse ayar `--set judge.model=... --set judge.revision=...` ile değiştirilir. Bu durumda bütün koşular yeniden puanlanmalı.

## Train denemesi

Kullanılan koşu: seçilmiş C2 ayarı (256 token, %0 overlap, k=10), corpus indeksi, train bölümü.

- Toplam 191 yanıt: çok cümle 71, bölümler arası 49, tek parça 40, cevapsız 31.
- Bunların 47'si tam kaçınma ("Belgede bu bilgi yok.").
- Recall@10 = 0,843.

| | İlk istem (`3348cb1d7c68`) | Son istem (`7590fa3ec79f`) |
|---|---:|---:|
| Doğruluk, cevaplanabilir (n=160) | 1,519 | 1,519 |
| Doğruluk, cevapsız (n=31) | 1,677 | 1,677 |
| Eksik bilgi (n=160) | 1,038 (0/1/2: 21/112/27) | 1,125 (0/1/2: 22/96/42) |
| Kaynağa bağlılık (n=144) | 1,882 | 1,882 |
| Puanlanan / atlanan / alınamayan | 495 / 78 / 0 | 495 / 78 / 0 |
| Yeniden sorulan | 0 | 2 (ikisinde de puan alındı) |

Son istemle soru türlerine göre ortalamalar:

| | Çok cümle | Tek parça | Bölümler arası | Cevapsız |
|---|---:|---:|---:|---:|
| Doğruluk | 1,54 | 1,57 | 1,45 | 1,68 |
| Eksik bilgi | 1,20 | 1,25 | 0,92 | — |
| Kaynağa bağlılık | 1,98 | 1,74 | 1,82 | 2,00 (n=5) |

Bölümler arası sorularda eksik bilgi puanı en düşük. Bu beklenen bir sonuç, çünkü cevap birden fazla parçaya dağılıyor.

**Belirlenimcilik:** İki koşu arasında doğruluk ve kaynağa bağlılık istemleri değişmedi. Bu iki ölçütün 382 ham çıktısı iki koşuda birebir aynı geldi.

**Yeniden deneme gerçek veride iki kez çalıştı:**

- q003'te gerekçeden sonra fazladan bir `}` vardı ve JSON bozuldu.
- q198'de çıktı `max_new_tokens` sınırında kesildi.
- İkisinde de ikinci denemede geçerli puan alındı.

## 20 soruluk elle kontrol

Örneklem `scripts/judge_sample.py` ile çıkarıldı: seed 491, her soru türünden 5 soru. Dosya:
[judge_sample_train.csv](judge_sample_train.csv). Dosyada soru, referans, yanıt, judge puanları,
gerekçeler ve `elle_*` sütunları var.

Elle kontrolü Claude, Selim'in oturumunda yaptı. Kaynağa bağlılık için yanıttaki sayılar, adlar
ve ayırt edici ifadeler modele verilen parçalarda arandı. Bu kontrol kappa hesabı için yeterli değil;
asıl insan–judge karşılaştırması #44'te yapılacak.

| Ölçüt | Uyuşan | Uyuşmayanlar |
|---|---:|---|
| Doğruluk | 19/20 | q155: judge 2, elle 1 (yanıt bir koşulu bozmuş, aşağıya bakın) |
| Eksik bilgi | 11/15 | q238, q307, q227, q205: hepsinde judge 1, elle 2 |
| Kaynağa bağlılık | 14/16 | q204: judge 2, elle 0 · q069: judge 2, elle 1 |

Doğruluk güvenilir görünüyor:

- Doğru kaçınmalar 2, uydurulmuş yanıtlar 0 aldı. Bunlar q204 ve q069: cevapsız soruya bilgi uydurulmuştu.
- Cevaplanabilir soruda "bilgi yok" diyen yanıt 0 aldı (q024).

**Eksik bilgi** en zayıf ölçüt. İlk istemde iki tür hata vardı:

- Yanıtta bulunan bilgiyi eksik saydı (q211, q227).
- Referanstaki ek bağlamın eksikliğine puan kırdı. Örneğin q170'te referanstaki parantez içi "prion hastalığıdır" notu yanıtta yoktu ve soru bunu sormuyordu.

İstem artık önce sorunun istediği bilgileri çıkarmayı, eksik saymadan önce yanıtta aramayı ve
eksikleri gerekçede adıyla saymayı istiyor. 15 soruda elle puanla uyuşma 10'dan 11'e çıktı ve
ortalama 1,04'ten 1,13'e yükseldi.

Bir de "her bilgiyi var/yok diye işaretle" kontrol listesi istemi denendi.

- Uyuşma yine 11/15'te kaldı.
- Hatalar bu kez iki yönde de çıktı: q332'de model eksik olan bilgiyi "var" saydı.
- Bu yüzden alınmadı.

Kalan hatalar hep aynı yönde: judge gereğinden katı. Örneğin q238'de soru yalnız dönem sayısını
soruyor, ama judge referanstaki diğer mezuniyet koşullarının eksikliğine puan kırıyor. Bu yüzden
mutlak eksik bilgi puanları düşük okunmalı. Yöntemler arasındaki karşılaştırma için sorun daha küçük.

**Kaynağa bağlılık** ince genellemeleri kaçırıyor:

- q069: Parça OKB'nin genel olarak 20-30'lu yaşlarda başladığını söylüyor. Yanıt bunu "erkeklerde" diye daraltmış.
- q204: Parçalar yalnız şehit/gazi yakınları için ücret muafiyeti tanımlıyor. Yanıt bunu "muafiyet başvurusu için ücret ödenmez" diye genellemiş.

İsteme bu tür aktarmayı açıkça yasaklayan bir cümle eklenip denendi; iki soru da değişmedi, q155
ise yanlış yöne (1'den 2'ye) kaydı. Bu yüzden o değişiklik geri alındı. Judge açık uydurmaları ve
bozulmuş sayıları yakalıyor: q155'te yanıt "4,00 üzerinden 3,00" ifadesini "en az 4,00" diye
bozmuştu ve judge 1 verdi. Kapsam kaydırmayı ise yakalamıyor; kaynağa bağlılık puanları iyimser okunmalı.

**Gerekçeler** bazen puanla ya da yanıtla çelişiyor. Örneğin q205'te yanıtta olan bilgi "belirtilmemiş" deniyor.
Puan esas alınmalı; gerekçe yalnız ipucu.

## Süre ve maliyet (37 için)

| | İlk koşu | Son koşu |
|---|---:|---:|
| Toplam süre | 3606 sn (60 dk) | 6816 sn (114 dk) |
| Soru başına süre | 19 sn | 36 sn |
| Kaynağa bağlılık isteği, medyan | 7,7 sn | 18,8 sn |

Kaynağa bağlılık istemi yaklaşık 3500 token. İki koşuda bu ölçütün çıktıları birebir aynıydı. Buna
rağmen son koşuda yavaşladığı için farkı makinenin o anki durumuna bağlıyoruz (ısınma, güç modu);
istem farkından kaynaklanmıyor.

37 için hesap: 69 validation sorusu × 6 yöntem = 414 yanıt. Bu yanıtların puanlanması, yanıt üretimine
ek olarak yaklaşık **2,2–4,1 saat** sürer.

Koşucu (`trchunk.run`) önce bütün yanıtları üretir ve üreteci bellekten boşaltır, sonra judge'ı
yükler. İki model aynı anda bellekte durmaz.

## Testler

- `pytest -q`: 656 geçti, 1 atlandı. Bunların 23'ü judge için yeni yazıldı.
  - JSON ayrıştırma ve yeniden deneme.
  - Atlama kuralları.
  - İstem içeriği.
  - Ayar hataları.
  - Aynı model reddi.
  - Uçtan uca koşu ve klasörü yeniden puanlama.
- `ruff check .`: temiz.

## Açık sorular

- Judge'ın üreteçle aynı aileden olması kabul edilebilir mi? Gated bir model için ekipte HF girişi olan biri koşabilir.
- 0–2 ölçeği #43 formu ve #44 kappa hesabı için uygun mu?
