# PDF başlık ve tablo düzeltmesi

25 Kasım 2026. #61 belge istatistikleri çalışmasında bildirilen sorunun kontrolü.
Karşılaştırma tabanı `592f87e`; veri kaynağı bu commit'teki
`data/documents.jsonl` ve `data/processed` içindeki 60 metindir. Önceki
[11 belge incelemesi](structure_review.md) farklı kaynak sürümlerine aittir;
buradaki sayılar onun yerine geçmez.

## Sorun ve düzeltme

ÖSYM belgesinde eski ayrıştırıcı 4431 başlık, sıfır tablo üretiyordu.
Başlık etiketleri içinde `TYT` 1519, `SAY` 407 defa geçiyordu. PDF çıkarımı
hücreleri ayrı satırlara döktüğü için yalnız sekme/pipe kuralı tabloyu
göremiyor, büyük harf kuralı hücreleri bölüm başlığına çeviriyordu.

- Ondalık/sayısal değerler ve tarihler tek başlarına bölüm başlığı değildir.
  Metinsiz çok seviyeli numara yalnız eşleşen üst bölüm bağlamında kabul edilir.
- Beş harften kısa, tek kelimelik büyük harfli hücreler açık biçim işareti
  olmadan başlık değildir. Bilinen `Öz`, `Amaç` gibi bölüm adları korunur.
  Markdown, mevzuat ve numaralı metin başlıklarının mevcut kuralları korunur.
- Art arda tekrarlanan büyük harfli filigranlar kaynakta kalır, ancak başlık
  olmaz. ÖSYM metnindeki böyle bir blok eski kuralla 1176 BGE-M3 token'lık
  başlık bağlamı oluşturuyor ve C5'in 512 token bütçesine sığmıyordu.
- Düzleşmiş PDF tablosu için `Tablo`/`Çizelge`/`Table` başlığı ve en az dört
  hücre/satır içinde iki sayısal değer gerekir. Aradaki boş satırlar aynı tablo
  bloğunu parçalamaz. Yeni tablo başlığı, açık bölüm/madde veya gövde cümlesi
  bölgeyi sonlandırır. Tablo başlamadan önceki açıklama paragrafları hücre
  sayılmaz; en fazla dört böyle satır geçildikten sonra aday bırakılır.

## Kontroller

| Ölçüm | Önce | Sonra |
|---|---:|---:|
| OSYM-YKS başlık | 4431 | 215 |
| OSYM-YKS tablo bloğu | 0 | 78 |
| 60 belge içinde tablo bloğu bulunan belge | 0 | 14 |
| 60 belgede toplam tablo bloğu | 0 | 112 |

`TYT`, `SAY`, `SÖZ`, `GÜNÜ` artık ÖSYM'nin başlık etiketleri arasında yok.
Gerçek `3.10.1.` gibi metinli alt başlıklar korunuyor. 60 belgenin tümünde
bloklar kaynak metni boşluklar dahil birebir yeniden kuruyor; ofsetlerin,
ebeveyn/çocuk kapsamasının ve kardeş sırasının kontrolleri geçiyor.

170 test ve Ruff kontrolü başarılı. Regresyon örnekleri tarih/ondalık ayrımını,
bağlamlı metinsiz alt başlığı, kısa büyük harfli hücreleri, gerçek ÖSYM metnini,
LF/CRLF ofsetlerini, tablo atfını, bitişik tabloları ve C5 başlık metadata'sına
hücrelerin sızmamasını ve filigranın başlık bütçesini tüketmemesini kapsıyor.

Önbellekteki gerçek BAAI/bge-m3 tokenizer'ıyla 60 belgede C5 ayrıca kontrol
edildi: 512 token, %10 overlap, başlığı embedding'e ekleme kapalı/açık olmak
üzere 120 koşulun tamamı geçti. Kaynak kapsamı, ilerleyen overlap, kaynak ve
embedding token sınırları, token metadata'sı ve bütçeye sığan maddelerin
bütünlüğü `scripts/check_c5_review.py` içindeki `check_corpus` ile doğrulandı.
Yerel ayrıntılı kayıt `results/structure_fix/c5_verification.json` dosyasındadır.

Sıla'nın `28d6461` sürümündeki `scripts/doc_stats.py` fonksiyonları değiştirilmeden,
yeni ortak ayrıştırıcı ve önbellekteki BAAI/bge-m3 tokenizer'ı ile 60 belge
yeniden hesaplandı. Yerel çıktılar `results/structure_fix/doc_stats.csv`,
`doc_stats_by_category.csv` ve `structure_comparison.csv` dosyalarındadır.
`results/` depo kuralı gereği Git'e eklenmez.

## Sınırlar

215 sayısı doğrulanmış gerçek bölüm sayısı değildir; bu değişiklik tüm
başlıkların doğruluğunu iddia etmez. 78 ve 112 sayıları da benzersiz tablo
sayısı değil, tanınan kaynak bloklarının sayısıdır. Metin çıkarımında sütun
koordinatları kaybolmuştur. Tam tablo yapısını geri kurmak için PDF yerleşimi
gerekir. Sayısal kanıt içermeyen tablolar kaçabilir; uzun metin hücreleri bir
tabloyu bölebilir. Metinler yeniden çıkarılmadı veya temizlenmedi, belge ve
soru kanıt konumları değiştirilmedi.

## PR #120 sonrası birimli hücre kontrolü

25 Kasım 2026, karşılaştırma tabanı `2a3d3a3`. PR #120 incelemesinde TKHK-6502
belgesindeki `2 YIL`, `1 SERVİS` gibi sayı/birim hücrelerinin hâlâ başlık
olduğu bildirildi. Tam satır sayı ve süre/servis/adet biriminden oluşuyorsa
başlık olarak alınmıyor; açık başlık işaretleri ve sayıyla başlayan kanun
adları korunuyor. Birimli hücreler tablo için sayısal kanıt da sayılıyor.

Belgedeki iki ürün listesi `Tablo` etiketi içermiyor. Ürün sütunu ile yakınındaki
garanti/servis sütun başlıklarının birlikte bulunması tablo adayı oluşturuyor;
en az dört satır ve iki sayısal/birimli değer koşulu yine zorunlu. Gövde
cümlesinde garanti süresine atıf bu koşulu sağlamıyor. Ürünlerin hiyerarşik
kodları bu bağlamda bölüm başlığına dönüşmüyor. Yeni bir yönetmelik/tebliğ
başlığı tabloyu kapatırken aynı yönetmeliğin tekrarlanan sayfa altbilgileri
metinden silinmiyor.

| Ölçüm | PR #120 sonrası | Ek düzeltme sonrası |
|---|---:|---:|
| TKHK-6502 başlık | 1414 | 323 |
| TKHK-6502 tablo bloğu | 0 | 2 |
| OSYM-YKS başlık | 215 | 215 |
| OSYM-YKS tablo bloğu | 78 | 78 |
| 60 belgede toplam tablo bloğu | 112 | 114 |

185 test ve Ruff geçti. C5, önbellekteki BAAI/bge-m3 tokenizer'ı ile aynı
60 belge ve 120 koşulda yeniden doğrulandı (512 token, %10 overlap, başlık
ekleme kapalı/açık). Kaynak konumları ve madde bütünlüğü kontrolleri başarılı.
Yerel güncel istatistikler, önce/sonra karşılaştırması ve C5 kontrol kaydı
`results/structure_quantity_fix/` klasöründedir. Bu sayılar tanınan blok
sayılarıdır; bütün başlıkların doğruluğu veya genel tablo tespit başarısı
olarak yorumlanmamalıdır.
