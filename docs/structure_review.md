# #74 — Gerçek belge yapı incelemesi

Tarih: 21 Kasım 2026. Kaynak metinler, raporların PDF sayfaları ve temsilî yapı ağaçları ajan tarafından karşılaştırıldı. Bu belge #74 kabul kontrollerinin kaydıdır.

## Kullanılan veri ve yöntem

- Kullanıcının yeniden kullanımını istediği ragson1 projesindeki `data/raw/excel-pilot/processed/documents.jsonl` kullanıldı. Metin alanları aynen okundu; tekrar temizlenmedi veya yeniden normalize edilmedi.
- Üç yönetmelik: MTSK, DOGUS-LIS ve YOK-LISANSUSTU. Altı teknik/uygulamalı araştırma metni: GAZIMMFD-MAYIN, GMBD-DRONE, IJMSIT-IOT, DEUMFD-DVM, ITBAD-YSABEYIN ve SDUSBED-YZSAGLIK. Bu altı metin ek araştırma makalesi kontrolleridir. Kabul koşulundaki iki teknik rapor için ayrıca TUCBS-BLOKZINCIR ve BKM-MAHREMIYET eklendi; makaleler rapor sayılmadı.
- Toplam 11 belgenin bölüm geçişleri ve temsilî alt ağaçları özgün metindeki başlık/madde/fıkra işaretleriyle karşılaştırıldı. Bütün karakter aralıkları, kardeş sırası, kapsama, kayıpsız yeniden kurma ve deterministik çıktı ayrıca otomatik doğrulandı.
- İki ek rapor resmî yayıncı PDF’lerinden scripts/extract_texts.py içindeki pdf_to_pages + clean_pages akışıyla işlendi. Kapak ve seçilen bölüm sayfaları görüntülenerek başlık sırası ile metindeki aralıklar karşılaştırıldı. OCR yapılmadı. Kaynak PDF ve ayrıştırıcıya verilen UTF-8 metin hash’leri manifestte tutulur; ham PDF’ler ve tam metinler repoya yüklenmedi.

## Belge envanteri

| Belge | Karakter | Başlık | Madde | Fıkra | Bent | Liste | Tablo bloğu |
|---|---:|---:|---:|---:|---:|---:|---:|
| MTSK | 149341 | 13 | 70 | 204 | 203 | 58 | 0 |
| DOGUS-LIS | 45645 | 6 | 46 | 143 | 35 | 2 | 0 |
| YOK-LISANSUSTU | 56205 | 6 | 40 | 141 | 21 | 3 | 12 |
| GAZIMMFD-MAYIN | 34964 | 20 | 0 | 0 | 0 | 26 | 0 |
| GMBD-DRONE | 41728 | 10 | 0 | 0 | 0 | 27 | 0 |
| IJMSIT-IOT | 27635 | 5 | 0 | 0 | 0 | 5 | 0 |
| DEUMFD-DVM | 17470 | 10 | 0 | 0 | 0 | 0 | 0 |
| ITBAD-YSABEYIN | 35466 | 6 | 0 | 0 | 0 | 0 | 18 |
| SDUSBED-YZSAGLIK | 39300 | 9 | 0 | 0 | 0 | 125 | 0 |
| TUCBS-BLOKZINCIR | 233926 | 106 | 0 | 0 | 0 | 33 | 0 |
| BKM-MAHREMIYET | 209958 | 142 | 0 | 0 | 0 | 14 | 0 |

Sayılar tanınan düğüm sayısıdır; kaynakta benzersiz madde sayısı veya tanıma doğruluğu yüzdesi değildir. HTML’den gelen boş satırlarla ayrılmış tablo satırları ayrı tablo blokları olabilir.

## Kaynak kimlikleri

Tam kaynak listesi ve kontrol yolları: [manifest](../tests/fixtures/structure_review/manifest.json).

- **MTSK** — [Özel Motorlu Taşıt Sürücüleri Kursu Yönetmeliği](https://ookgm.meb.gov.tr/meb_iys_dosyalar/2025_01/13144439_mtsk.pdf)
  - Metin SHA-256: `a7ce7b6c66176d7a5186eb3e08694f233f6af155fe9d487daacf2bb17a7ccad3`.
- **DOGUS-LIS** — [Doğuş Üniversitesi Önlisans ve Lisans Eğitim-Öğretim ve Sınav Yönetmeliği](https://www.dogus.edu.tr/docs/default-source/douyonetmelikler/onlisans-ve-lisans-egitim-ogretim-ve-sinav-yonetmeligi.pdf)
  - Metin SHA-256: `df5fb472c68e6c62332b44bf5fd1e11033700d388d5a4496400d74d2e363032a`.
- **YOK-LISANSUSTU** — [Lisansüstü Eğitim ve Öğretim Yönetmeliği](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=21510&MevzuatTur=7&MevzuatTertip=5)
  - Metin SHA-256: `d6da5074bd56f184e65dd6d8a31277ca26a2ba32b1ed8a4f7bf2f756bb0ac480`.
- **GAZIMMFD-MAYIN** — [Kılınç M., Gözde H. Termal görüntülerdeki gömülü plastik anti-personel mayınlarının dairesel Hough dönüşümü destekli aktif termografi yöntemi ile tespiti. Gazi Üniv. Müh. Mim. Fak. Dergisi 2020;35(2):697-707](https://doi.org/10.17341/gazimmfd.507225)
  - Metin SHA-256: `87800888ed35e3bf1a540e8bfc546271909e7d66fb862ec0d9d54272b6b47578`.
- **GMBD-DRONE** — [Tan F.G. Derin Öğrenme ve Öğrenme Aktarımı Algoritmalarının Drone Algılama Performansı Üzerine Etkisi. Gazi Mühendislik Bilimleri Dergisi 2023;9(4):1-13](https://doi.org/10.30855/gmbd.0705S01)
  - Metin SHA-256: `0e52c7b6422e286eb541fbd26a8ec5a7fee65753183fbb355f4675bf228ec14d`.
- **IJMSIT-IOT** — [Ergün A. E., Can Ö. Nesnelerin İnterneti Cihazlarına Karşı Yapılan Makine Öğrenmesi Saldırıları. International Journal of Multidisciplinary Studies and Innovative Technologies 2022;6(1):23-28](https://doi.org/10.36287/ijmsit.6.1.23)
  - Metin SHA-256: `9ef2cc2b329a522f67cee60dad4a470050753beeaf80247c2529a8910b97871f`.
- **DEUMFD-DVM** — [Güran A., Uysal M., Doğrusöz Ö. Destek Vektör Makineleri Parametre Optimizasyonunun Duygu Analizi Üzerindeki Etkisi. DEÜ Mühendislik Fakültesi Mühendislik Bilimleri Dergisi 2014;16(48):86-93](https://dergipark.org.tr/tr/download/article-file/588384)
  - Metin SHA-256: `8e3faa2ca5c5ce3a4676ab252184016048e81af9a8e56b89b574878106881c8f`.
- **ITBAD-YSABEYIN** — [Ersoy E., Karal Ö. Yapay Sinir Ağları ve İnsan Beyni. İnsan ve Toplum Bilimleri Araştırmaları Dergisi 2012;1(2):188-205](https://dergipark.org.tr/tr/download/article-file/92756)
  - Metin SHA-256: `29ada34737e2551f14af5a7656d7a67b6326debd9905bfd7a4dd13649a26efc3`.
- **SDUSBED-YZSAGLIK** — [Yılmaz Y., Uzelli Yılmaz D., Yıldırım D., Akın E., Özer Kaya D. Yapay Zeka ve Sağlıkta Yapay Zekanın Kullanımına Yönelik Sağlık Bilimleri Fakültesi Öğrencilerinin Görüşleri. SDÜ Sağlık Bilimleri Dergisi 2021;12(3):297-308](https://doi.org/10.22312/sdusbed.950372)
  - Metin SHA-256: `f94ae6c3399b1eff6c7fd62ba52f227200ac3b99499d6d967f8d793f91b623af`.
- **TUCBS-BLOKZINCIR** — [Blok Zincir ve Metaverse Teknolojisi Çalışma Heyeti Sonuç Raporu](https://tucbs.gov.tr/wp-content/uploads/2025/01/Blok-Zincir-Ve-Metaverse-Teknolojisi-CH.pdf)
  - Metin SHA-256: `c856056d73a9f750b9905f1e01bd26cc696623cef47e528dd25bf9b54e2c8cbc`.
  - PDF SHA-256: `2798eadc82ec048faffce4690eacddd503ce98bf87428e867cf7f2c63f9c7edc`. 119 PDF sayfası; PyMuPDF 2.1.
- **BKM-MAHREMIYET** — [Blokzincirlerde Güvenlik ve Mahremiyet](https://bkm.com.tr/wp-content/uploads/2015/06/blokzincirlerde_guvenlik_ve_mahremiyet.pdf)
  - Metin SHA-256: `3fc3daf28f011c5c444ed2310ea8162fb47bb9a4f9a46e760178f1abb56f42db`.
  - PDF SHA-256: `ed2ed3e1d537c92b0204e2daaecf3d9fea9c7ef720c45a59f6e039695bd56ffd`. 88 PDF sayfası; PyMuPDF 2.1.

## Kaynakla karşılaştırılan alt ağaçlar

### MTSK

- `BİRİNCİ BÖLÜM` → `== MADDE 4 == –  (Değişik:RG-5/12/2015-29553)3` → `(1) Bu Yönetmelikte geçen;` → `a) Bakanlık: Millî Eğitim Bakanlığını,`; alt ağaç aralığı `[909, 948)`.
- `BİRİNCİ BÖLÜM` → `== MADDE 4 == –  (Değişik:RG-5/12/2015-29553)3` → `(1) Bu Yönetmelikte geçen;` → `b) Diğer personel: Kursta eğitim ve öğretim hizmetleri sınıfı dışındaki görevli personeli,`; alt ağaç aralığı `[948, 1039)`.
- Madde 1 ve 2’nin aynı satırdaki ilk fıkraları ayrı çocuk düğüm olarak tanındı. BİRİNCİ BÖLÜM, İKİNCİ BÖLÜM başladığında 8991 konumunda kapandı.
- Değişiklik notu ve dipnot numarasından sonra başlayan ilk fıkra için kural ve regresyon testleri eklendi.

### DOGUS-LIS

- `BİRİNCİ BÖLÜM` → `== MADDE 4 == –` → `(1) Bu Yönetmelikte geçen;` → `a) AGNO: Ağırlıklı genel not ortalamasını,`; alt ağaç aralığı `[931, 974)`.
- `BİRİNCİ BÖLÜM` → `== MADDE 4 == –` → `(1) Bu Yönetmelikte geçen;` → `b) ANO: İlgili dönemin ağırlıklı not ortalamasını,`; alt ağaç aralığı `[974, 1025)`.
- İki satırlı ana belge başlığı bir blok olarak korundu. Madde 4 içindeki AGNO/ANO tanımları ilk fıkranın altında bent olarak kaldı.
- Madde 1 alt ağacı 416’da, Madde 2 alt ağacı 719’da sonraki madde başlangıcında kapanıyor.

### YOK-LISANSUSTU

- `BİRİNCİ BÖLÜM` → `== MADDE 3 == –` → `(1) Bu Yönetmelikte geçen;` → `a) ALES: Akademik Personel ve Lisansüstü Eğitimi Giriş Sınavını,`; alt ağaç aralığı `[502, 568)`.
- `BİRİNCİ BÖLÜM` → `== MADDE 3 == –` → `(1) Bu Yönetmelikte geçen;` → `b) AKTS: Avrupa Kredi Transfer Sistemini,`; alt ağaç aralığı `[568, 611)`.
- Madde 3’te ALES/AKTS bentleri ilk fıkranın altında. İKİNCİ BÖLÜM 1049’da başlıyor; önceki bölüm aynı konumda kapanıyor.
- Metnin sonundaki Tarihi/Sayısı ve değişiklik tarihleri `|` ayırıcılı tablo blokları olarak tanınıyor.

### GAZIMMFD-MAYIN

- `4. DENEYSEL ÇALIŞMA (EXPERIMENTAL STUDY)` → `4.1. Görüntü Setinin Elde Edilmesi (Obtaining an Image Set)`; alt ağaç aralığı `[15856, 20210)`.
- `4. DENEYSEL ÇALIŞMA (EXPERIMENTAL STUDY)` → `4.1. Görüntü Setinin Elde Edilmesi (Obtaining an Image Set)` → `4.1.1. Aktif termografi yöntemi ile ısıtma`; alt ağaç aralığı `[16587, 18312)`.
- `4. DENEYSEL ÇALIŞMA (EXPERIMENTAL STUDY)` → `4.1. Görüntü Setinin Elde Edilmesi (Obtaining an Image Set)` → `4.1.2. Zaman serisi görüntü setinin elde edilmesi`; alt ağaç aralığı `[18312, 20210)`.
- 4 → 4.1 → 4.1.1/4.1.2 hiyerarşisi; 4.2 ve 4.3’ün aynı düzeyde kardeş kalması kontrol edildi.
- 2 ve 3 numaralı başlıkların satıra sığmayan büyük harfli devamları aynı başlık bloğunda tutuluyor. Kaynakçadaki tek numaralı girdiler liste olarak kalıyor.

### GMBD-DRONE

- `3. Materyal ve Yöntem (Material and Method)` → `3.1. Derin öğrenme ile drone tespiti (Drone detection with deep learning)`; alt ağaç aralığı `[18980, 25494)`.
- `3. Materyal ve Yöntem (Material and Method)` → `3.2. Öğrenme aktarımı ile drone tespiti  (Drone detection with learning transfer)`; alt ağaç aralığı `[25494, 29930)`.
- Giriş ve İlgili Çalışmalar gibi karma harfli başlıklar, parantez içindeki İngilizce karşılıklarıyla tanınıyor. 3.1/3.2 başlıkları 3 numaralı başlığın çocukları.
- Kaynakta sekme içeren beş matematik formülünün tablo sanıldığı görüldü. TSV sezgisi düzeltildi; formüller artık paragraf olarak kalıyor. Gerçek sekme/pipe tablolarının testleri geçiyor.

### IJMSIT-IOT

- `I. GİRİŞ`; alt ağaç aralığı `[4094, 6474)`.
- `II. MATERYAL VE METOTLAR`; alt ağaç aralığı `[6474, 18939)`.
- `III. BULGULAR`; alt ağaç aralığı `[18939, 21217)`.
- Roma rakamlı I. GİRİŞ → II. MATERYAL VE METOTLAR → III. BULGULAR → IV. SONUÇ sırası kaynakla karşılaştırıldı; tümü aynı düzeyde kardeş.
- Yazar ORCID numaralarının başlık sanıldığı görüldü ve düzeltildi. Güvenlik önlemlerindeki numaralı seçenekler liste olarak kaldı.

### DEUMFD-DVM

- `1. GİRİŞ`; alt ağaç aralığı `[1857, 4886)`.
- `2. DESTEK VEKTÖR MAKİNELERİ`; alt ağaç aralığı `[4886, 9947)`.
- `3. KULLANILAN VERİ SETLERİ VE SİSTEM ÖZELLİKLERİ`; alt ağaç aralığı `[9947, 11957)`.
- 1. GİRİŞ, 2. DESTEK VEKTÖR MAKİNELERİ, 3. KULLANILAN VERİ SETLERİ VE SİSTEM ÖZELLİKLERİ ve 4. SONUÇLAR VE GELECEK ÇALIŞMALAR sınırları kontrol edildi.
- Vektör normundaki ||w|| ifadesinin tablo, C:104 C:103 gibi parametre satırlarının başlık sanılması düzeltildi. PDF’ten hücre ayırıcıları korunmadan çıkan sayısal tabloların yerleşimi yeniden icat edilmedi.

### ITBAD-YSABEYIN

- `YAPAY SĠNĠR AĞLARI VE ĠNSAN BEYNĠ`; alt ağaç aralığı `[58, 116)`.
- `Öz`; alt ağaç aralığı `[116, 2039)`.
- `ARTIFICIAL NEURAL NETWORKS AND HUMAN BRAIN`; alt ağaç aralığı `[2039, 2083)`.
- Öz, Abstract, Sonuç ve Kaynaklar bölümleri kaynak konumlarıyla kontrol edildi. Türkçe harflerin eski PDF’teki bozuk Ġ biçimi metni normalize etmeden korundu.
- Kaynakta tekrarlanan dergi alt bilgileri | ile ayrılmıştır; bunlar tablo biçimli blok olarak kalır. Bu sayım gerçek içerik tablosu sayısı değildir. Alt bilgi temizliği veri çıkarma/temizleme aşamasının sorumluluğudur.
- Numarasız, karma harfli ara başlıkların tamamı tipografisi kaybolmuş düz metinden güvenilir biçimde ayrılamaz; bu örnekte bazıları paragraf içinde kalır.

### SDUSBED-YZSAGLIK

- `1. Giriş`; alt ağaç aralığı `[3233, 5334)`.
- `2. Materyal ve Metot`; alt ağaç aralığı `[9550, 13284)`.
- `3. Bulgular`; alt ağaç aralığı `[13284, 23259)`.
- 1. Giriş, 2. Materyal ve Metot, 3. Bulgular ve 4. Tartışma ve Sonuç bölümleri ile Sonuç/Kaynakça sınırları karşılaştırıldı.
- Anketin (1), (2) gibi seçeneklerinin yasal fıkra sanıldığı görüldü. Madde bağlamı olmayan metinde bunlar artık liste öğesi; 125 liste öğesi fıkra olarak raporlanmıyor.
- PDF akışında araya giren İngilizce özet ayrı başlık olarak kalıyor; çok sütunlu sayfa düzeni bu metin tanıyıcısıyla yeniden kurulmaz.

### TUCBS-BLOKZINCIR — teknik rapor

- Yayıncı: Çevre, Şehircilik ve İklim Değişikliği Bakanlığı Coğrafi Bilgi Sistemleri Genel Müdürlüğü; çalışma heyeti sonuç raporu, Ağustos 2022. Kaynak kurum PDF’i ve kapak başlığı yayın türünü doğruluyor.
- PDF s.11–12’deki ana bölüm ile üç alt başlığın sırası ve sonraki ana bölüme geçiş görüntüyle karşılaştırıldı; PDF s.14’te boşluksuz 2.1 başlığının ikinci ana bölüm altında kaldığı kontrol edildi.
- 1.1.Amaç, 1.2.Önem ve 1.3.Sınırlılıklar biçimleri için kompakt numaralı başlık kuralı ve regresyon testi eklendi. Kaynak metin değiştirilmedi.

### BKM-MAHREMIYET — teknik rapor

- Yayıncılar: TÜBİTAK BİLGEM ve Bankalararası Kart Merkezi; teknik güvenlik/mahremiyet raporu, Nisan 2020. [TÜBİTAK yayın kaydı](https://blokzincir.bilgem.tubitak.gov.tr/yayinlar/) rapor olarak listeliyor; resmî PDF kapak ve içerik sayfaları ayrıca incelendi.
- PDF s.18–19’da ikinci bölümün ikinci ve üçüncü düzey başlıkları kaynak sayfalarla karşılaştırıldı. 2.1 → 2.1.1 ve sonraki sayfadaki 2.1 → 2.1.2 yolları korunuyor.
- PDF üstbilgilerinin tekrarları hiyerarşiyi kesiyordu. Manifestte üstbilgi olduğu doğrulanan adlar repeated_headers ile veriliyor; ilk görünüm başlık, sonraki görünümler paragraf oluyor. Metin silinmiyor ve kaynak konumları değişmiyor.

## Sonuç ve sınırlar

- 11 belgenin tamamında (toplam 891.638 karakter) kaynak yeniden kurma, tüm düğümlerin karakter sınırları, çocukların ebeveyn içinde kalması, kardeş sırası ve tekrarlanabilirlik kontrolleri geçti.
- `PYTHONPATH=src .venv/bin/python -m pytest -q`: 51 test geçti. `.venv/bin/ruff check .`: başarılı.
- Değişiklik notları, sekmeli denklemler, vektör normu, ORCID/parametre satırları, madde bağlamı dışındaki numaralı seçenekler, kompakt başlıklar ve PDF üstbilgileri regresyon testleriyle korundu. İnceleme komutunun yanlış hash ve yanlış yol hatalarını reddetmesi de test edildi.
- Bu kurallar sezgiseldir. PDF’ten metne aktarılmış gövde içi `(a)` işaretleri, dipnotlar ve tablo yerleşimi her belgede anlamsal olarak kusursuz ayrıştırılacağı anlamına gelmez. Özellikle son maddenin ardından gelen numaralı dipnotlar, metinde ayrı bir sınır yoksa aynı madde bağlamında kalabilir.
- Pilotun hazır metnine tekrar `clean_text` uygulamak bazı madde/satır sınırlarını birleştirir; bu incelemede kullanılan hash’lerle aynı girdi değildir. Yeni ekip çıkarımıyla üretilen metin değişirse ağaç ve konumlar yeniden kontrol edilmelidir. #55’in temizleme kodu bu PR’da değiştirilmedi.
- #74 PR’ı ekip incelemesi ve kabulü içindir; issue’yu kapatmak ve #75’e geçmek için PR’ın main’e alınması beklenir.

## Kabul maddeleri

| #74 koşulu | Doğrulama | Sonuç |
|---|---|---|
| Başlık, madde, fıkra, bent, numaralı liste, paragraf ve tablo blokları | Otomatik testler ve üç yönetmeliğin ağaçları; YOK-LISANSUSTU tablo satırları | Tamamlandı |
| Başlık → madde → fıkra → bent ağacı | Üç yönetmelikte kaynakla karşılaştırılan yollar ve manifest kontrolü | Tamamlandı |
| Her düğümde özgün metin konumu | 11 tam metinde sınır/kapsama/kardeş sırası ve kayıpsız yeniden kurma | Tamamlandı |
| Teknik raporlarda çok seviyeli numaralı başlıklar | İki gerçek raporun sayfaları ve beklenen alt bölüm yolları | Tamamlandı |
| Veri setinden 3 yönetmelik + 2 teknik raporda kaynak–ağaç incelemesi | Üç eski pilot yönetmeliği ve doğrulama korpusuna eklenen iki resmî teknik rapor; altı makale ayrıca korundu | Tamamlandı |
| Kendi branch’inden main’e PR ve Closes #74 | PR #110; branch codex/yigit-74-yapi-tanima | Hazır; ekip birleştirmesi bekleniyor |

Bu 11 belgeli korpus #74’ün yapı doğrulama veri setidir; deneylerde kullanılacak ana belge/soru veri setinin (#59) tamamlandığı anlamına gelmez. Teknik raporlar soru/kanıt üretmek veya C6 ayarı seçmek için kullanılmadı.

## Yeniden inceleme

Aynı hash’e sahip belgeyi metin dosyası olarak dışa aktararak `python scripts/inspect_structure.py belge.txt` çalıştırın. JSON’daki `start_char:content_end_char` kendi bloğunu, `start_char:end_char` alt ağacı gösterir. CRLF dahil satır sonlarını dönüştürmeyin. Sadece yaprakları birleştirmek yerine `root.iter_blocks()` kullanın.

### Tüm korpusu yeniden doğrulama

Manifestteki doc_id.txt dosyalarını data/raw/structure-review altında hazırlayın. İlk dokuz metin ragson1 pilotunun text alanından aynen gelir. Son iki rapor manifestteki resmî PDF bağlantılarından alınır ve mevcut pdf_to_pages + clean_pages fonksiyonlarıyla çıkarılır. Metinlere sonradan satır sonu veya normalizasyon dönüşümü uygulamayın; hash uyuşmazlığı komut tarafından reddedilir. Hash’i farklı bir kaynak sürümü kullanılacaksa manifest ve kaynak–ağaç incelemesi birlikte yenilenmelidir.

```sh
PYTHONPATH=src python scripts/check_structure_review.py tests/fixtures/structure_review/manifest.json data/raw/structure-review --output results/structure_review/verified.json
```

Komut ağ erişimi kullanmaz; tüm 11 metni okur, hash ve kaynak konumlarını doğrular, manifestteki ağaç yollarını sınar. Ham belgeler lisans/izin durumu ayrıca değerlendirilmeden Git’e eklenmemelidir.
