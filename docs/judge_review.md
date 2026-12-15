# #85 — LLM-as-a-Judge kabul kaydı

Tarih: 15 Aralık 2026. Görev 35. İstemler yalnız **train** bölümünün yanıtlarında denendi ve
düzeltildi. Validation ve test sorularına bakılmadı.

## Modeller

| Rol | Model | Revizyon | Ayar |
|---|---|---|---|
| Yanıt üreten | `Qwen/Qwen3-4B-Instruct-2507` | `cdbee75f17c01a7cc42f958dc650907174af0554` | 4-bit NF4, greedy, `max_new_tokens` 256 |
| Puanlayan (judge) | `Qwen/Qwen3-8B` | `b968826d9c46dd6066d109eabc6255188de91218` | 4-bit NF4, greedy, düşünme kipi kapalı, `max_new_tokens` 256 |
| Embedding | `BAAI/bge-m3` | `5617a9f61b028005a4858fdac845db406aefb181` | `max_seq_length` 1536 |

Judge'ın kaynak kullanımı: yükleme 45 sn, yüklü haliyle 6,1 GB VRAM, en yüksek 7,0 GB. RTX 4060 Laptop'ın 8 GB belleğine sığıyor.

**Neden `Qwen/Qwen3-8B`:**

- Gemma, Llama ve Aya erişim onayı istiyor ve deneme makinesinde HF girişi yok.
- `Qwen/Qwen3-8B` onay istemiyor ve 8 GB'a sığıyor.
- Düşünme kipi her istekte yüzlerce token üretir. 37'deki yaklaşık 1100 istek için bu süre kabul edilemez.

**Sınırlılık: judge, yanıt üreten modelle aynı aileden (Qwen3).**

- Aile yanlılığının etkisi ölçülmedi.
- Yanlılık her yöntemde aynı yönde olabilir. Ama bu bir varsayım: yöntem sıralamasını etkilemediği gösterilmiş değil, mutlak puanların yanlı olup olmadığı da bilinmiyor.
- Başka aileden bir judge ile karşılaştırma (ör. HF girişi olan bir makinede Gemma) açık bir iş.
- Model `--set judge.model=... --set judge.revision=...` ile değiştirilir. Değişirse bütün koşular yeniden puanlanmalı.

## Ne yapıldı

- Üç ölçüt var ve her biri ayrı bir istekle puanlanır. Ölçek 0–2'dir; insan formu (#43) da aynı ölçeği kullanacak. Üç ölçütte de **2 en iyi** puandır.
  - **Doğruluk** (`correctness`): Yanıtın verdiği bilgi referansla uyuşuyor mu? Bu ölçütte bağlam gösterilmez.
  - **Bilgi tamlığı** (`completeness`): Sorunun istediği bilgilerin (referansa göre) ne kadarı yanıtta var? 2 = eksik yok.
  - **Kaynağa bağlılık** (`faithfulness`): Yanıttaki her bilgi modele verilen parçalarda yazıyor mu? Bu ölçütte referans gösterilmez.
- Bilgi tamlığı ölçütünün eski adı "eksik bilgi"ydi. İnsan kontrolünde bu ad "0 = eksik yok" diye yanlış okundu, bu yüzden belgelerde adı değiştirildi. Judge isteminde ölçüt hâlâ "EKSİK BİLGİ" başlığıyla geçiyor ve puanların anlamı orada açıkça tanımlı. İstem değişirse bütün koşuların yeniden puanlanması gerekeceği için başlığa dokunulmadı.
- Atlama kuralları:
  - `cevapsiz` sorularda bilgi tamlığı puanlanmaz.
  - Yanıt tam olarak "Belgede bu bilgi yok." ise kaynağa bağlılık puanlanmaz, çünkü denetlenecek iddia yoktur.
  - Cevapsız sorularda doğruluk puanlanır: "bilgi yok" diyen yanıt 2, bilgi uyduran yanıt 0 alır.
- Çıktı biçimi:
  - Çıktının tamamı tek bir `{"gerekce": "...", "puan": 0|1|2}` nesnesi olmalı; isteğe bağlı olarak `` ```json `` çiti içinde gelebilir.
  - Şu durumlar geçersiz sayılır ve puan seçilmez (#148):
    - Nesnenin önünde ya da arkasında metin.
    - İkinci ya da yarım kalmış nesne.
    - Kapanmamış dış nesne.
    - Tekrar eden anahtar.
  - Geçersiz çıktıda hata mesajı aynı sohbete eklenir ve en fazla `judge.max_retries` (varsayılan 2) kez yeniden sorulur. Aynı istemi tekrarlamak işe yaramaz, çünkü greedy kod çözmede aynı çıktı gelir.
  - Bütün denemeler geçersiz çıkarsa puan boş kalır ve hata `judgments.jsonl` dosyasına yazılır.
- Puanlayan model yanıt üreten modelle aynı olamaz:
  - Koşucu (`trchunk.run`) bunu kendi üreteciyle denetler.
  - Sonradan puanlama (`python -m trchunk.judge`) her klasörü kendi `config.yaml` dosyasındaki üreteçle denetler; güncel temel ayara bakmaz.
  - Birden fazla klasör verilirse hepsi, model yüklenmeden ve puanlamaya başlamadan önce denetlenir (#148).
- `judge` bölümü olmayan eski ayarlarda judge kapalı sayılır; #35 öncesi koşu ve protokol kayıtları değiştirilmeden çalışır. Bölüm açıkça etkinleştirilmiş ama eksik ya da geçersizse, model yüklenmeden hata verilir (#148).
- Çıktılar:
  - `per_question.csv` dosyasına `judge_*` sütunları eklenir.
  - Ortalamalar ve sayaçlar `summary.csv`/`summary.json` dosyalarına yazılır.
  - Gerekçeler ve ham çıktılar `judgments.jsonl` dosyasında tutulur.
  - Model, revizyon, istem özeti (`judge_prompt_sha`) ve commit bilgisi `judge.yaml` dosyasına yazılır.
- Doğruluk ortalaması iki ayrı değer olarak verilir:
  - `mean_judge_correctness`: yalnız cevaplanabilir sorular.
  - `mean_judge_correctness_unanswerable`: cevapsız sorular.
- Model yükleme ve üretim, `AnswerGenerator` ile ortak `LocalLLM` sınıfına alındı. Yanıt üretimi değişmedi.
- Sweep anahtarı `judge` bölümünü yalnız judge etkin olduğunda hesaba katar. Böylece eski tarama manifestleri geçerli kalır.

## Train denemesi

Kullanılan koşu: seçilmiş C2 ayarı (256 token, %0 overlap, k=10), corpus indeksi, train bölümü.

- Toplam 191 yanıt: çok cümle 71, bölümler arası 49, tek parça 40, cevapsız 31.
- Bunların 47'si tam kaçınma ("Belgede bu bilgi yok.").
- Recall@10 = 0,843.

| | İlk istem (`3348cb1d7c68`) | Son istem (`7590fa3ec79f`) |
|---|---:|---:|
| Doğruluk, cevaplanabilir (n=160) | 1,519 | 1,519 |
| Doğruluk, cevapsız (n=31) | 1,677 | 1,677 |
| Bilgi tamlığı (n=160) | 1,038 (0/1/2: 21/112/27) | 1,125 (0/1/2: 22/96/42) |
| Kaynağa bağlılık (n=144) | 1,882 | 1,882 |
| Puanlanan / atlanan / alınamayan | 495 / 78 / 0 | 495 / 78 / 0 |
| Yeniden sorulan | 0 | 2 (ikisinde de puan alındı) |

İki istem arasındaki tek fark bilgi tamlığı istemi. İlk istem, sorunun sormadığı ek bağlamın
eksikliğine de puan kırıyordu. Son istem önce sorunun istediği bilgileri çıkarmayı ve eksik saymadan
önce yanıtta aramayı istiyor.

Son istemle soru türlerine göre ortalamalar:

| | Çok cümle | Tek parça | Bölümler arası | Cevapsız |
|---|---:|---:|---:|---:|
| Doğruluk | 1,54 | 1,57 | 1,45 | 1,68 |
| Bilgi tamlığı | 1,20 | 1,25 | 0,92 | — |
| Kaynağa bağlılık | 1,98 | 1,74 | 1,82 | 2,00 (n=5) |

**Belirlenimcilik:** Doğruluk ve kaynağa bağlılık istemleri iki koşu arasında değişmedi. Bu iki ölçütün 382 ham çıktısı iki koşuda birebir aynı geldi.

**Ayrıştırıcı değişikliği (#148) puanları değiştirmedi.** İki koşunun 990 puanlı kararı yeni, katı ayrıştırıcıdan geçirildi ve hepsi aynı puanı verdi. Bu yüzden yeniden puanlama gerekmedi.

## 20 soruluk insan kontrolü

Örneklem `scripts/judge_sample.py` ile çıkarıldı: seed 491, her soru türünden 5 soru. Dosya:
[judge_sample_train.csv](judge_sample_train.csv). Dosyada şunlar var:

- Soru, referans, yanıt.
- Judge puanları ve gerekçeleri (`judge_*`, `reason_*`).
- İnsan puanları (`insan_*`, `insan_not`).
- Claude'un daha önce yaptığı ön kontrolün puanları (`claude_*`).

**İnsan kontrolünü Selim yaptı** (Minel'in PR #147'deki isteği üzerine). Nasıl yapıldı:

- Kör bir form dolduruldu. Formda yalnız soru, referans, yanıt ve modele verilen parçalar vardı; judge'ın ve Claude'un puanları gösterilmedi.
- q204 satırında Claude'a danışıldı.
- Selim, judge geliştirilirken bazı örnek sorular hakkında Claude'un yorumlarını görmüştü. Bu yüzden bu puanlar tamamen bağımsız sayılmamalı.
- Ölçütlerin tanımı formun başında verildi.

| Ölçüt | İnsan = judge | Uyuşmayanlar (insan / judge) |
|---|---:|---|
| Doğruluk | 20/20 | — |
| Bilgi tamlığı | 8/15 | q196, q238, q307, q250, q155, q227, q205: hepsinde 2 / 1 |
| Kaynağa bağlılık | 13/16 | q204: 0 / 2 · q069: 0 / 2 · q155: 2 / 1 |

Bu sayılar insan–judge uyumunun bir ölçüsü değil, yalnız bir ön bakış. 20 soru kappa için yeterli değil; asıl karşılaştırma #44'te yapılacak.

**Ne gösteriyor:**

- **Doğruluk güvenilir görünüyor.** Doğru kaçınmalar 2, uydurulmuş yanıtlar 0 aldı.
- **Bilgi tamlığında judge insandan katı.** Uyuşmayan 7 sorunun hepsinde insan 2, judge 1 verdi; ters yönde hiç fark yok. Judge'ın bilgi tamlığı puanları gerçek durumdan düşük okunmalı.
- **Kaynağa bağlılıkta judge, cevapsız sorulardaki uydurmaları kaçırdı.** q204 ve q069'da sistem, parçadaki bir bilgiyi başka bir gruba ya da kapsama aktarıp genellemiş. İnsan 0 verdi, judge 2. Kaynağa bağlılık puanları iyimser okunmalı.
- q155'te tersi oldu: judge 1, insan 2. Yanıt parçadaki "4,00 üzerinden 3,00" ifadesini "en az 4,00" diye bozmuştu.

**Claude'un ön kontrolü** insan kontrolünden önce yapıldı. Otomatik bir değerlendirmedir, insan uyumu yerine geçmez.

| Ölçüt | Claude = judge | Claude = insan |
|---|---:|---:|
| Doğruluk | 19/20 | 19/20 |
| Bilgi tamlığı | 11/15 | 12/15 |
| Kaynağa bağlılık | 14/16 | 14/16 |

**İstem denemeleri** de bu ön kontrolle yönlendirildi:

- Kaynağa bağlılık için kapsam aktarmayı açıkça yasaklayan bir cümle denendi. Puanları düzeltmediği için alınmadı.
- Bilgi tamlığı için her bilgiyi "var/yok" diye işaretleten bir kontrol listesi istemi denendi. O da alınmadı.

**Gerekçeler** bazen puanla ya da yanıtla çelişiyor. Örneğin q205'te yanıtta olan bilgi "belirtilmemiş" deniyor. Puan esas alınmalı; gerekçe yalnız ipucu.

## Süre ve maliyet (37 için)

| | İlk koşu | Son koşu |
|---|---:|---:|
| Toplam süre | 3606 sn (60 dk) | 6816 sn (114 dk) |
| Soru başına süre | 19 sn | 36 sn |
| Kaynağa bağlılık isteği, medyan | 7,7 sn | 18,8 sn |

Kaynağa bağlılık istemi yaklaşık 3500 token. İki koşuda bu ölçütün çıktıları birebir aynıydı. Buna
rağmen son koşuda yavaşladığı için farkı makinenin o anki durumuna bağlıyoruz; istem farkından
kaynaklanmıyor. Bu farkın nedeni ölçülmedi.

37 için hesap: 69 validation sorusu × 6 yöntem = 414 yanıt. Bu yanıtların puanlanması, yanıt üretimine
ek olarak yaklaşık **2,2–4,1 saat** sürer.

Koşucu önce bütün yanıtları üretir ve üreteci bellekten boşaltır, sonra judge'ı yükler. İki model
aynı anda bellekte durmaz.

## Testler

- `pytest -q`: 673 geçti, 1 atlandı. Bunların 36'sı judge testi.
  - JSON ayrıştırma, yeniden deneme, atlama kuralları, istem içeriği ve ayar hataları.
  - Aynı model reddi.
  - Uçtan uca koşu ve klasörü yeniden puanlama.
- #148 için regresyon testleri:
  - Yarım ek nesne ve kapanmamış dış nesne puan sayılmıyor, yeniden soruluyor; hepsi bozuksa puan boş kalıyor.
  - CLI üreteci arşivin kendi ayarından okuyor. Birden fazla klasör verildiğinde hepsi puanlamadan önce denetleniyor.
  - Dondurulmuş `docs/c6_tuning_protocol.json` ayarı değiştirilmeden tarama anahtarında çalışıyor.
  - `judge` bölümü olmayan ayarla koşu, yanıt üretimi kapalıyken de açıkken de çalışıyor.
- `ruff check .`: temiz.

## Açık sorular

- Judge'ın üreteçle aynı aileden olması kabul edilebilir mi, yoksa başka aileden bir judge ile karşılaştırma yapılsın mı? Bunun için HF girişi gerekir.
- 0–2 ölçeği ve "bilgi tamlığı" adı #43 formu ile #44 kappa hesabı için uygun mu?
