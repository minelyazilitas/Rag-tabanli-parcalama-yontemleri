# #74 — Gerçek belge yapı incelemesi

Tarih: 21 Kasım 2026. Bu kayıt, kaynak satırları ve üretilen ağacın ajan tarafından incelenmesini belgeler; bir ekip üyesinin onayı veya hakem değerlendirmesi değildir.

## Kullanılan veri ve yöntem

- Kullanıcının yeniden kullanımını istediği ragson1 projesindeki `data/raw/excel-pilot/processed/documents.jsonl` kullanıldı. Metin alanları aynen okundu; tekrar temizlenmedi veya yeniden normalize edilmedi.
- Üç yönetmelik: MTSK, DOGUS-LIS ve YOK-LISANSUSTU. Teknik içerik örnekleri: GAZIMMFD-MAYIN ve GMBD-DRONE. Son ikisi mühendislik araştırma makalesidir; yayın türleri teknik rapor olarak değiştirilmedi. Issue’daki iki teknik rapor örneği için mevcut pilotun bu iki teknik metni incelendi; yayın türü şartının nihai kabulü ekip incelemesindedir.
- Her belgenin bölüm geçişleri ve temsilî alt ağaçları özgün metindeki başlık/madde/fıkra işaretleriyle karşılaştırıldı. Bütün karakter aralıkları, kardeş sırası, kapsama, kayıpsız yeniden kurma ve deterministik çıktı ayrıca otomatik doğrulandı.
- Bu inceleme PDF sayfa yerleşiminin, OCR çıktısının veya kaynak çıkarma doğruluğunun tam denetimi değildir. Aşağıdaki hash’ler parse_structure fonksiyonuna verilen UTF-8 metne aittir. Ham metinler repoya eklenmedi.

## Belge envanteri

| Belge | Karakter | Başlık | Madde | Fıkra | Bent | Liste | Tablo bloğu |
|---|---:|---:|---:|---:|---:|---:|---:|
| MTSK | 149341 | 13 | 70 | 204 | 203 | 58 | 0 |
| DOGUS-LIS | 45645 | 6 | 46 | 143 | 35 | 2 | 0 |
| YOK-LISANSUSTU | 56205 | 6 | 40 | 141 | 21 | 3 | 12 |
| GAZIMMFD-MAYIN | 34964 | 20 | 0 | 0 | 10 | 16 | 0 |
| GMBD-DRONE | 41728 | 8 | 0 | 0 | 0 | 27 | 0 |

Sayılar tanınan düğüm sayısıdır; kaynakta benzersiz madde sayısı veya tanıma doğruluğu yüzdesi değildir. HTML’den gelen boş satırlarla ayrılmış tablo satırları ayrı tablo blokları olabilir.

## Kaynak kimlikleri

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

## Sonuç ve sınırlar

- 5 belgenin tamamında kaynak yeniden kurma, tüm düğümlerin karakter sınırları, çocukların ebeveyn içinde kalması, kardeş sırası ve tekrarlanabilirlik kontrolleri geçti.
- `PYTHONPATH=src .venv/bin/python -m pytest -q`: 41 test geçti. `.venv/bin/ruff check .`: başarılı.
- Yeni bulunan değişiklik-notu ve sekmeli-denklem durumları bağımsız regresyon testleriyle korundu.
- Bu kurallar sezgiseldir. PDF’ten metne aktarılmış gövde içi `(a)` işaretleri, dipnotlar ve tablo yerleşimi her belgede anlamsal olarak kusursuz ayrıştırılacağı anlamına gelmez. Özellikle son maddenin ardından gelen numaralı dipnotlar, metinde ayrı bir sınır yoksa aynı madde bağlamında kalabilir.
- Pilotun hazır metnine tekrar `clean_text` uygulamak bazı madde/satır sınırlarını birleştirir; bu incelemede kullanılan hash’lerle aynı girdi değildir. Yeni ekip çıkarımıyla üretilen metin değişirse ağaç ve konumlar yeniden kontrol edilmelidir. #55’in temizleme kodu bu PR’da değiştirilmedi.
- #74 PR’ı ekip incelemesi ve kabulü içindir; issue’yu kapatmak ve #75’e geçmek için PR’ın main’e alınması beklenir.

## Yeniden inceleme

Aynı hash’e sahip belgeyi metin dosyası olarak dışa aktararak `python scripts/inspect_structure.py belge.txt` çalıştırın. JSON’daki `start_char:content_end_char` kendi bloğunu, `start_char:end_char` alt ağacı gösterir. CRLF dahil satır sonlarını dönüştürmeyin. Sadece yaprakları birleştirmek yerine `root.iter_blocks()` kullanın.
