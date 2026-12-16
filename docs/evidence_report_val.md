# Kanıtı bölünen ve bulunamayan sorular (#42)

- **Bölünen:** kanıt aralıklarından en az biri tek bir parçaya sığmıyor, en az iki parça gerekiyor.
- **Bulunamayan:** kanıt aralıklarının hiçbiri modele giden bağlama tam olarak girmemiş (Recall@k = 0).
- Yalnız cevaplı sorular sayılıyor; cevapsız soruların kanıtı yok.
- Kanıt metninde `«` `»` kanıtın sınırları, `⟦#n` n numaralı parçanın başladığı, `#n⟧` bittiği yer.

## Koşular

| Yöntem | Ayar | Cevaplı soru | Bölünen | Bulunamayan | İkisi birden | Klasör |
|---|---|---:|---:|---:|---:|---|
| C1 | 128 token, %20 overlap, k=20, bütçe 2048 | 58 | 14 | 5 | 2 | `2026-12-16_155801_C1_128-ov0.2_k20_corpus_validation` |
| C2 | 128 token, %0 overlap, k=20, bütçe 2048 | 58 | 8 | 4 | 1 | `2026-12-16_160038_C2_128-ov0.0_k20_corpus_validation` |
| C3 | 128 token, %10 overlap, k=20, bütçe 2048 | 58 | 8 | 2 | 0 | `2026-12-16_160234_C3_128-ov0.1_k20_corpus_validation` |
| C4 | 128 token, %10 overlap, k=20, bütçe 2048 | 58 | 8 | 3 | 0 | `2026-12-16_160406_C4_128-ov0.1_k20_corpus_validation` |
| C5 | 128 token, %10 overlap, k=20, bütçe 2048 | 58 | 11 | 5 | 1 | `2026-12-16_160521_C5_128-ov0.1_k20_corpus_validation` |
| C6 | uyarlamalı, k=20, bütçe 2048 | 58 | 11 | 4 | 0 | `2026-12-16_160630_C6_policy-cap512-ov0.1_k20_corpus_validation` |

## Soru türüne göre

| Soru türü | Soru | C1 bölünen | C1 bulunamayan | C2 bölünen | C2 bulunamayan | C3 bölünen | C3 bulunamayan | C4 bölünen | C4 bulunamayan | C5 bölünen | C5 bulunamayan | C6 bölünen | C6 bulunamayan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tek_parca | 20 | 1 | 1 | 1 | 2 | 0 | 1 | 0 | 2 | 1 | 3 | 0 | 2 |
| cok_cumle | 23 | 5 | 3 | 3 | 2 | 2 | 1 | 3 | 1 | 4 | 2 | 4 | 2 |
| bolumler_arasi | 15 | 8 | 1 | 4 | 0 | 6 | 0 | 5 | 0 | 6 | 0 | 7 | 0 |

## Belge kategorisine göre

| Kategori | Soru | C1 bölünen | C1 bulunamayan | C2 bölünen | C2 bulunamayan | C3 bölünen | C3 bulunamayan | C4 bölünen | C4 bulunamayan | C5 bölünen | C5 bulunamayan | C6 bölünen | C6 bulunamayan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| yapisal | 17 | 6 | 2 | 2 | 1 | 4 | 1 | 4 | 1 | 4 | 1 | 4 | 1 |
| duz | 17 | 4 | 0 | 0 | 0 | 2 | 0 | 2 | 0 | 1 | 0 | 2 | 0 |
| karma | 24 | 4 | 3 | 6 | 3 | 2 | 1 | 2 | 2 | 6 | 4 | 5 | 3 |

## C1: 128 token, %20 overlap, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q032 | cok_cumle | yapisal | evet |  | 1.00 | 1.00 |
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q037 | bolumler_arasi | yapisal | evet | evet | 0.00 | 0.26 |
| q038 | bolumler_arasi | yapisal | evet |  | 0.33 | 0.23 |
| q053 | cok_cumle | duz | evet |  | 0.50 | 0.98 |
| q055 | cok_cumle | duz | evet |  | 1.00 | 1.00 |
| q102 | bolumler_arasi | karma | evet |  | 1.00 | 1.00 |
| q109 | bolumler_arasi | karma | evet |  | 0.50 | 0.91 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q183 | cok_cumle | karma | evet | evet | 0.00 | 0.00 |
| q186 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q220 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q255 | tek_parca | yapisal | evet |  | 1.00 | 1.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.08 |
| q260 | bolumler_arasi | yapisal | evet |  | 1.00 | 1.00 |
| q270 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |

### C1 · q032 (bölünen)

cok_cumle, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir malın ayıplı olması durumunda o ürüne ne yapılacağına dair karar hakkı tüketicinin mi satıcının mıdır?

Kanıt 1 (13264–13699, 2 parça, bağlamda). Değen parçalar: #29 (bağlamda), #30 (bağlamda)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup **⟦#30** ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün mas **#29⟧** raf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (13700–13773, 1 parça, bağlamda). Değen parçalar: #30 (bağlamda)

> …rilmesini isteme, seçimlik haklarından birini kullanabilir. **«** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmekle yükümlüdür. **»** (2) Ücretsiz onarım veya malın ayıpsız misli ile değiştiril…

### C1 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #14 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C1 · q037 (bölünen, bulunamayan)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre garanti kapsamında telefonum arızalanmıştı. Onarıma gönderdim ama garanti süresi dolmadan tekrar bir arıza problemi yaşadım. Şu an bunun için ne yapabilirim?

Kanıt 1 (13264–13699, 2 parça, bağlamda değil). Değen parçalar: #29 (bağlamda değil), #30 (bağlamda değil)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup **⟦#30** ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün mas **#29⟧** raf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (67002–67320, 2 parça, bağlamda değil). Değen parçalar: #145 (bağlamda), #146 (bağlamda değil)

> …arı Bakanlıkça başka bir ölçü birimi ilebelirlenebilir. (3) **«** Tüketici bu Kanunun 11 inci maddesinde belirtilen seçimlik haklarından onarım hakkını kullanmışsa **⟦#146** , malın garanti süresi içinde tekrar arızalanması veya tamiri için gereken azami sürenin aşılması veya tamir **#145⟧** inin mümkün bulunmadığının anlaşılması hâllerinde 11 inci maddede yer alan diğer seçimlik haklarını kullanabilir. **»** Satıcı tüketicinin talebini reddedemez. Bu talebin yerine g…

Kanıt 3 (67321–67360, 1 parça, bağlamda değil). Değen parçalar: #146 (bağlamda değil)

> …nci maddede yer alan diğer seçimlik haklarını kullanabilir. **«** Satıcı tüketicinin talebini reddedemez. **»** Bu talebin yerine getirilmemesi durumunda satıcı, üretici v…

### C1 · q038 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir ürünü taksitle, başka bir ürünü de internetten satın aldım. İkisinden de vazgeçmek istersem cayma süreleri aynı mıdır?

Kanıt 1 (20010–20151, 1 parça, bağlamda). Değen parçalar: #44 (bağlamda)

> …ticinin Korunması Hakkında Kanun Cayma hakkı MADDE 18- (1) **«** Tüketici, yedi gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin taksitle satış sözleşmesinden cayma hakkına sahiptir. **»** (2) Cayma hakkının kullanıldığına dair bildirimin bu süre i…

Kanıt 2 (46447–46805, 2 parça, bağlamda değil). Değen parçalar: #102 (bağlamda değil), #103 (bağlamda değil)

> …orunması Hakkında Kanun Mesafeli sözleşmeler MADDE 48- (1) **«** Mesafeli sözleşme, satıcı veya sağlayıcı ile tüketicinin eş zamanlı fiziksel varlığı olmaksızın, mal veya hizmetlerin uzaktan pazarlanmasına yönelik olarak oluşturulmuş bir sistem çerçevesinde, tara flar arasında sözleşmenin kur **⟦#103** ulduğu ana kadar ve kurulduğu an da dâhil olmak üzere uzaktan iletişim araçlarının kullanılması suretiyle kurulan sözleşmelerdir **#102⟧** . **»** (2) Tüketici, mesafeli sözleşmeyi ya da buna karşılık gelen…

Kanıt 3 (47499–47625, 1 parça, bağlamda değil). Değen parçalar: #104 (bağlamda değil), #105 (bağlamda değil)

> …getirmemesi durumunda tüketici sözleşmeyi feshedebilir. (4) **«** Tüketici, on dört gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin **⟦#105** sözleşmeden cayma hakkına sahiptir. **»** Cayma hakkının kullanıldığına dair bildirimin bu süre içind…

### C1 · q053 (bölünen)

cok_cumle, duz, WIKI-TITANIC. Soru: Titanic'teki filikalar toplam kaç kişi taşıyabiliyordu ve gemide kaç kişi vardı?

Kanıt 1 (1239–1406, 2 parça, bağlamda değil). Değen parçalar: #3 (bağlamda değil), #4 (bağlamda)

> …dağına çarpması sonucu batan bir İngiliz okyanus gemisiydi. **«** Gemideki **⟦#4** tahmini 2.224 yolcu ve mürettebattan yaklaşık 1.500 kişi hayatını kaybetti ve bu olay barış zamanında tek bir geminin bat **#3⟧** tığı en ölümcül olaylardan biri oldu. **»** \[1\] White Star Line tarafından işletilen Titanic, dünyanın e…

Kanıt 2 (3475–3646, 1 parça, bağlamda). Değen parçalar: #8 (bağlamda), #9 (bağlamda)

> …katlanabilirdi ve gemi batarken denize indirilmeleri zordu. **«** Bu 20 filika, birlikte 1.178 **#8⟧** kişiyi taşıyabiliyordu ve bu, gemideki yolcu sayısının yaklaşık yarısı ve geminin tam kapasiteyle taşıyabileceği yolcu sayısının üçte biriydi. **»** Ancak bu sayı, dönemin İngiliz Ticaret Kurulunun yönetmelik…

### C1 · q055 (bölünen)

cok_cumle, duz, WIKI-TITANIC. Soru: Titanic batarken orkestranın çaldığı son şarkı neydi?

Kanıt 1 (38962–39054, 1 parça, bağlamda). Değen parçalar: #92 (bağlamda)

> …ıktan sonra tüm orkestra üyeleri hayatlarını kaybetmiştir. **«** Orkestranın son çaldığı şarkının ne olduğu hususunda çok fazla spekülasyon ortaya çıkmıştır. **»** Kanadalı Bayan Vera \*\*\*, orkestra tarafından çalınan son şa…

Kanıt 2 (39055–39171, 2 parça, bağlamda). Değen parçalar: #92 (bağlamda), #93 (bağlamda)

> …ne olduğu hususunda çok fazla spekülasyon ortaya çıkmıştır. **«** Kanadalı Bayan **⟦#93** Vera \*\*\*, orkestra tarafından çalınan son şarkının "Nearer, my God, to thee" olduğunu **#92⟧** iddia etmiştir. **»** Ancak; Walter Lord'un "A Night to Remember" isimli kitabınd…

Kanıt 3 (39172–39357, 1 parça, bağlamda). Değen parçalar: #93 (bağlamda)

> …şarkının "Nearer, my God, to thee" olduğunu iddia etmiştir. **«** Ancak; Walter Lord'un "A Night to Remember" isimli kitabında yazdığına göre ise, Harold Bride gemi batmadan önce çalan şarkının "Autumn" veya "Songe d'Automne," olduğunu iddia etmiştir. **»** Bride aynı zamanda geminin batışı esnasında orkestraya en…

Kanıt 4 (39456–39625, 2 parça, bağlamda). Değen parçalar: #93 (bağlamda), #94 (bağlamda)

> …asında orkestraya en yakın kişi olduğunu da iddia etmiştir. **«** Güven **⟦#94** ilir bir takım kaynaklara göre Bayan \*\*\* geminin batışından 1 saat 20 dakika önce gemiden filika ile ayrılmıştır **#93⟧** , bu nedenle son şarkıyı duyması çok mümkün değildi. **»** Enkaz Titanic battıktan sonra tüm dünyada şok etkisi yara…

### C1 · q102 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser hastalarının ne kadarı uyku bozukluğu yaşamaktadır?

Kanıt 1 (4749–4966, 2 parça, bağlamda). Değen parçalar: #10 (bağlamda), #11 (bağlamda)

> …r yakınmadır (Clark ve ark., 2004; Savard ve Morin, 2001). **«** Literatürde kanserli hastaların yaklaşık yarısının, mevcut hastalıkları, ağrı, tedavi yan etkileri, stres **⟦#11** , anksiyete, depresyon, yorgunluk gibi faktörlerle ilişkili olarak uyku bozukluğu yaşadıkları **#10⟧** bildirilmektedir **»** (Chen ve Chang, 2004; Mystakitao ve ark., 2007; Simoes Wüs…

Kanıt 2 (5073–5189, 1 parça, bağlamda). Değen parçalar: #11 (bağlamda)

> …7; Simoes Wüst ve ark., 2015; Williams ve Schreier, 2004). **«** Yapılan bazı araştırmalarda ise, kanserli hastalarının %80-95’inin uyku bozukluğundan şikayetçi olduğu saptanmıştır **»** (Choi ve ark., 2016; Fiorentino ve Anconi- Israel, 2010).…

Kanıt 3 (15191–15401, 1 parça, bağlamda). Değen parçalar: #35 (bağlamda değil), #36 (bağlamda)

> …ne kadar ciddi boyutlarda yaşandığına dikkat çekmektedir. **«** Davis **#35⟧** ve Goforth (2014) çalışmalarında, kemoterapi ile uyku bozukluğunun ilişkili olduğunu, kanser hastalarında uyku bozukluğu yaşama durumunun %17 ile %70 arasında değişen bir aralıkta olduğunu bildirmiştir. **»** George ve ark. (2016), ileri evre kanser hastalarında uyku…

### C1 · q109 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser tipi ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (14563–14823, 2 parça, bağlamda değil). Değen parçalar: #34 (bağlamda), #35 (bağlamda değil)

> …kalitesi ile diğer parametrelerin ilişkisine bakılmış ancak **«** global PUKİ puanları ile sosyodemografik ve klinik özellikler; kanser tipi, histopat **⟦#35** olojik evre, medeni durum, eğitim durumu, aile yapısı, meslek, evde kimlerle yaşadığı ve gelir durumu arasında i **#34⟧** statistiki olarak anlamlı bir ilişki saptanmamıştır (p\>0.05). **»** TartıĢma Kemoterapi ile ilişkili uyku bozuklukları çok ya…

Kanıt 2 (19700–20090, 1 parça, bağlamda). Değen parçalar: #46 (bağlamda), #47 (bağlamda)

> …u saptanmıştır (Albayrak, 2006; Mystakitao ve ark., 2007). **«** Mystakitao ve ark. (2007), akciğer kanseri hastalarının meme kanseri hastalarına göre uyku bozukluklarını daha sık yaşadıklarını bildirmişlerdir. Biz hasta grubumuzda kanser tipi ile uyku kalitesi arasında istatistiksel anlamlı bir ilişki saptamadık. Bizim çalışmamızda bulduğumuz gibi Albayrak’ta (2006) çalışmasında, **⟦#47** kanser tipi ile uyku kalitesi arasında ilişki olmadığını bulmuştur. **»** Ayrıca Albayrak (2006), cinsiyet ve evre ile de uyku kalite…

### C1 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #57 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #57 (bağlamda değil), #58 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #58 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C1 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #9 (bağlamda), #10 (bağlamda), #11 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları **⟦#10** gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7 **#9⟧** \]. Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. Sinir ağları kullanılarak oluşturulan **⟦#11** bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C1 · q183 (bölünen, bulunamayan)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum sınıflandırma aracı geliştirilirken hangi yazılım ve kütüphaneler kullanılmıştır?

Kanıt 1 (14510–14584, 1 parça, bağlamda değil). Değen parçalar: #31 (bağlamda değil), #32 (bağlamda değil)

> …kullanılan yazılım iskeleti ve kütüphaneler açıklanacaktır. **«** Sistemin geliştirilmesi **#31⟧** boyunca yazılım dili olarak Python kullanılmıştır. **»** Python dilinin versiyon 3 altyapısı ile sistemin tasarlanma…

Kanıt 2 (14919–15039, 1 parça, bağlamda değil). Değen parçalar: #32 (bağlamda değil), #33 (bağlamda değil)

> …nın getirdiği okunabilirlik ve daha az karmaşıklıktır \[23\]. **«** Yapay sinir ağı Uygulama Programlama Arayüzü (Application Programming Interface - API) **#32⟧** olarak Keras kullanılmıştır \[17\]. **»** Keras versiyon 2.4.3 açık kaynak kodlu Python ile yazılmış,…

Kanıt 3 (15131–15207, 1 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil)

> …k kodlu Python ile yazılmış, geliştirici dostu bir API’dir. **«** TensorFlow, Theno ve CNTK gibi arka uçların (backend) üstünde çalışmaktadır. **»** Bu sebeple kendi başına bir derin öğrenme platformu değildi…

Kanıt 4 (15275–15466, 2 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil), #34 (bağlamda değil)

> …ple kendi başına bir derin öğrenme platformu değildir \[17\]. **«** Ses sinyallerinin elde edilmesi, ses verisinin ön **⟦#34** işlemesi, ses verisinden özniteliklerin elde edilmesi gibi birçok ses verisine dayalı işlemi gerçekleştirebilmek için Librosa **#33⟧** kullanılmıştır. **»** Librosa versiyon 0.8.0, müzik ve ses analizi için geliştiri…

Kanıt 5 (15558–15698, 1 parça, bağlamda değil). Değen parçalar: #34 (bağlamda değil)

> …e ses analizi için geliştirilmiş bir Python paketidir \[24\]. **«** Web ortamının geliştirilmesinde, yazılan kütüphaneler ile etkileşimin daha hızlı ve kolay kodlanabilir olması amacıyla Flask kullanılmıştır. **»** Flask, Python için Web iskeletidir. Boyutu ve getirdiği min…

Kanıt 6 (15952–16125, 1 parça, bağlamda değil). Değen parçalar: #35 (bağlamda değil)

> …ck şablonları ve eklentilerine olmaktadır \[25, 26, 27, 28\]. **«** Veri tabanı olarak özlü biçimde ve tek dosya üzerinden çalışabilmesi, kurulum ve konfigürasyon işlemlerinin vakit almaması gibi avantajlarından dolayı SQLite kullanılmıştır. **»** SQlite, sunucusuz, konfigürasyon Stretching): Ses verisini…

Kanıt 7 (17399–17570, 1 parça, bağlamda değil). Değen parçalar: #38 (bağlamda değil)

> …nyada en yaygın kullanılan veri tabanlarından biridir \[29\]. **«** Veri tabanı üzerinde yapılacak işlemlerde Nesne İlişkisel Eşleştirici (Object-Relational Mapper - ORM) yapısı kullanılması için SQLalchemy kütüphanesi kullanılmıştır \[30\]. **»** Derin öğrenme aşamasındaki sürecin görüntülenebilmesi için…

Kanıt 8 (17571–17657, 1 parça, bağlamda değil). Değen parçalar: #38 (bağlamda değil), #39 (bağlamda değil)

> …llanılması için SQLalchemy kütüphanesi kullanılmıştır \[30\]. **«** Derin öğrenme aşamasındaki sürecin **⟦#39** görüntülenebilmesi için Tensorboard kullanılmıştır. **»** Tensorboard, makine öğrenimi deneyleri için gereken görsell…

Kanıt 9 (18005–18181, 2 parça, bağlamda değil). Değen parçalar: #39 (bağlamda değil), #40 (bağlamda değil)

> …mesi gibi olgular Web arayüzü üzerinden sunulmaktadır \[31\]. **«** Ön yüz (frontend) için HTML, CSS, JavaScript dilleri kullanılır **⟦#40** ken sade ve kullanışlılık açısından "sbadmin-2" adlı açık kaynak lisanslı bir kontrol paneli kullanılmıştır **#39⟧** \[32\]. **»** Kullanıldığı belirtilen araçlar ve kütüphaneler ile oluştur…

### C1 · q186 (bulunamayan)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu çalışmasında hangi veri setlerinde örneği olmayan bir duygu sınıfı vardır?

Kanıt 1 (23437–23606, 1 parça, bağlamda değil). Değen parçalar: #52 (bağlamda değil)

> …rma sonucu bu büyük kümeye dahil edildiği gösterilmektedir. **«** Her veri kümesinde eşit sayıda sınıf etiketi mevcut olmasa da toplamda 8 sınıf etiketi bulunacak şekilde bir büyük veri kümesi oluşturarak bir birleştirmeye gidilmiştir. **»** Tablo 1. Deneylerdeki sınıf etiketleri için ses verisi (ö…

Kanıt 2 (24025–24053, 1 parça, bağlamda değil). Değen parçalar: #53 (bağlamda değil), #54 (bağlamda değil)

> …rilmektedir. 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘= 𝑇𝑃 𝑇𝑃+𝐹𝑃 (3) 𝐴𝑛𝑚𝑎= 𝑇𝑃 𝑇𝑃+𝐹𝑁 (4) **«** RAVDESS CREMA-D EMO **⟦#54** -DB SAVEE **»** Doğal 576 2096 78 240 Mutlu 384 2542 142 120 Üzgün 384 2542…

Kanıt 3 (24196–24216, 1 parça, bağlamda değil). Değen parçalar: #54 (bağlamda değil)

> …2 254 120 Korkmuş 384 2542 138 120 İğrenmiş 384 2542 92 120 **«** Şaşırmış 384 0 0 120 **»** Sıkılmış 0 0 162 0 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙…

Kanıt 4 (24217–24235, 1 parça, bağlamda değil). Değen parçalar: #54 (bağlamda değil)

> …2542 138 120 İğrenmiş 384 2542 92 120 Şaşırmış 384 0 0 120 **«** Sıkılmış 0 0 162 0 **»** 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 + 𝐴𝑛𝑚𝑎 (5) Çalı…

### C1 · q220 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi'ni kim inşa etmiştir?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #1 (bağlamda), #2 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar' **⟦#2** ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (908–992, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda)

> …serdir. MÖ 24 yıllarına kadar uzanan bir geçmişe sahiptir. **«** 1110'da Bizans İmparatoru I. Aleksios, taş duvarla korunan ahşap bir kule inşa etti. **»** Kuleden Konstantinopolis'teki Mangana semtinde (tarihî yarı…

Kanıt 3 (2720–3012, 2 parça, bağlamda). Değen parçalar: #6 (bağlamda), #7 (bağlamda)

> …uleden suyun içine bakıldığında yıkıntıları görülmektedir. **«** Kule 1509 depreminde yıkılmış, yeniden inşa edilmiş ve 1721'de yanmıştır. **⟦#7** Sadrazam Damat İbrahim Paşa tarafından imar emri verilmiş ve yeni bina deniz feneri olarak kullanılmış; çevre sur **#6⟧** lar 1731 ve 1734 yıllarında onarılmıştır. Sonunda 1763'te kule daha dayanıklı taştan yeniden inşa edildi. **»** 1829'dan itibaren karantina istasyonu olarak kullanılmış ve…

Kanıt 4 (4311–4477, 1 parça, bağlamda). Değen parçalar: #10 (bağlamda)

> …yapısıdır. Kulenin etrafındaki sahanlık geniş kaplanmıştır. **«** Üstündeki madalyon hâlindeki bir mermer levhada, kuleye şimdiki şeklini veren Sultan II. Mahmud'un, hattat Rasim'in kaleminden çıkmış 1832 tarihli bir tuğrası vardır. **»** Kulenin Eminönü tarafı daha genişçe olup burada bir de sarn…

### C1 · q255 (bölünen)

tek_parca, yapisal, TBB-ADLIYARDIM. Soru: Adli yardımla atanan avukat davayı almak istemezse ne yapılabilir?

Kanıt 1 (8144–8374, 2 parça, bağlamda). Değen parçalar: #18 (bağlamda), #19 (bağlamda)

> …eyanları ve aldıkları meslek içi eğitimler dikkate alınır. **«** c) Görevlendirilen avukat, bu işi **⟦#19** yapmaktan haklı bir neden olmaksızın çekinmek isterse, görevin kendisine bildirildiği tarihten itibaren on beş gün **#18⟧** içinde, o işin tarifede belirlenen ücretini baroya ödeyerek görevden çekilebilir. **»** d) Görevlendirilen avukat, 1136 sayılı Kanun hükümlerine g…

### C1 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #7 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 5 parça, bağlamda değil). Değen parçalar: #60 (bağlamda değil), #61 (bağlamda değil), #62 (bağlamda değil), #63 (bağlamda değil), #64 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 BAŞVURU FORMUNA EKLENECEK BELGELER 1- T.C. Kimlik Kartı **⟦#61** Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı 3- E- **#60⟧** Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan Taşınmaz Kaydına İlişkin Sorgulama **⟦#62** Sonucu Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyor **#61⟧** sa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım **⟦#63** ve Orman Bakanlığı Sorgulamaları Çıktısı 10- E-Devletten Alınacak Alacaklı ve Bor **#62⟧** çlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan Banka Sorgulama Sonucu Çıktısı 12- E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu **⟦#64** Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri Sorgulama Sonucu Çıktısı (Son 2 **#63⟧** Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına Başvurup Başvurmadığına İlişkin Çıktı) 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 

### C1 · q260 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusunda hatalı bilgi verilmesi durumunda ne olur?

Kanıt 1 (6100–6351, 1 parça, bağlamda). Değen parçalar: #14 (bağlamda)

> …lde edilecek maddi yararın %5’ini baroya ödeyeceği beyanı. **«** c) Adli yardım isteminin haksız olduğunun sonradan anlaşılması veya verdiği bilgi ve belgelerin doğru olmadığının tespiti halinde görevlendirilen avukata ödenen ücretin iki katı ve yapılmış masrafları yasal faizleri ile geri vereceğine ilişkin beyanı. **»** d) İstem sahibinin görevlendirilen avukatı azletmesi, başk…

Kanıt 2 (24112–24496, 2 parça, bağlamda). Değen parçalar: #57 (bağlamda), #58 (bağlamda)

> …aroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **«** 4. Adli yardım başvurum sırasında verdiğim bilgi ve belgeler doğrudur. Ay **⟦#58** kırılık tespit edilirse, adli yardım hizmetinin kendiliğinden son bulacağını ve görevlendirilen avukata **#57⟧** ödenen ücretin iki katı ücreti ve adli yardım bürosu tarafından yapılan masrafları yasal faiziyle birlikte hiçbir ihtar ve işleme gerek kalmaksızın baroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **»** 5. Başvuru sırasında bildirdiğim adresim yasal ikametgâh a…

### C1 · q270 (bölünen)

bolumler_arasi, duz, SDUTFD-ANTIBIYOTIK. Soru: Covid-19'a yakalanan hastada antibiyotiğe başlamadan önce ne yapılmalıdır?

Kanıt 1 (9137–9414, 2 parça, bağlamda). Değen parçalar: #20 (bağlamda), #21 (bağlamda)

> …irenç gelişiminin artmasına olumsuz katkı sağlamış oluruz. **«** Antibiyotik reçete edilmeden önce; “Antibiyotik kullanmak gerekli **⟦#21** mi?” ve “Antibiyotik kullanımı öncesi uygun laboratuvar tetkikleri yapılıp mikrobiyolojik inceleme için **#20⟧** uygun klinik örnekler alındı mı?” sorularına yanıt alınması gerekliliği kabul edilmiş bir yaklaşımdır (16). **»** İlk soruya verilecek olan ”evet” cevabı da kişisel anksiyet…

Kanıt 2 (12626–12743, 1 parça, bağlamda). Değen parçalar: #31 (bağlamda)

> …shed: 18 August 2015 https://www.nice.org.uk/guidance/ng15 **«** Sonuç olarak, antibiyotik tedavisine başlanmadan önce bize ışık tutacak kültür taramaları mutlaka hızla yapılmalıdır. **»** İşlemler sırasında da kurallara uymaya dikkat edilerek, kon…

## C2: 128 token, %0 overlap, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q038 | bolumler_arasi | yapisal | evet |  | 0.33 | 0.23 |
| q102 | bolumler_arasi | karma | evet |  | 1.00 | 1.00 |
| q103 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q104 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q105 | tek_parca | karma | evet | evet | 0.00 | 0.00 |
| q109 | bolumler_arasi | karma | evet |  | 0.50 | 0.97 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q186 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.08 |

### C2 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #18 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C2 · q038 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir ürünü taksitle, başka bir ürünü de internetten satın aldım. İkisinden de vazgeçmek istersem cayma süreleri aynı mıdır?

Kanıt 1 (20010–20151, 1 parça, bağlamda). Değen parçalar: #52 (bağlamda)

> …ticinin Korunması Hakkında Kanun Cayma hakkı MADDE 18- (1) **«** Tüketici, yedi gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin taksitle satış sözleşmesinden cayma hakkına sahiptir. **»** (2) Cayma hakkının kullanıldığına dair bildirimin bu süre i…

Kanıt 2 (46447–46805, 2 parça, bağlamda değil). Değen parçalar: #117 (bağlamda değil), #118 (bağlamda değil)

> …orunması Hakkında Kanun Mesafeli sözleşmeler MADDE 48- (1) **«** Mesafeli sözleşme, satıcı veya sağlayıcı ile tüketicinin eş zamanlı fiziksel varlığı olmaksızın, mal veya hizmetlerin uzaktan pazarlanmasına yönelik olarak **#117⟧ ⟦#118** oluşturulmuş bir sistem çerçevesinde, tara flar arasında sözleşmenin kurulduğu ana kadar ve kurulduğu an da dâhil olmak üzere uzaktan iletişim araçlarının kullanılması suretiyle kurulan sözleşmelerdir. **»** (2) Tüketici, mesafeli sözleşmeyi ya da buna karşılık gelen…

Kanıt 3 (47499–47625, 1 parça, bağlamda değil). Değen parçalar: #119 (bağlamda değil)

> …getirmemesi durumunda tüketici sözleşmeyi feshedebilir. (4) **«** Tüketici, on dört gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin sözleşmeden cayma hakkına sahiptir. **»** Cayma hakkının kullanıldığına dair bildirimin bu süre içind…

### C2 · q102 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser hastalarının ne kadarı uyku bozukluğu yaşamaktadır?

Kanıt 1 (4749–4966, 2 parça, bağlamda). Değen parçalar: #11 (bağlamda), #12 (bağlamda)

> …r yakınmadır (Clark ve ark., 2004; Savard ve Morin, 2001). **«** Literatürde kanserli hastaların yaklaşık yarısının, mevcut hastalıkları, ağrı, tedavi yan etkileri, stres, anksiyete, depresyon, **#11⟧ ⟦#12** yorgunluk gibi faktörlerle ilişkili olarak uyku bozukluğu yaşadıkları bildirilmektedir **»** (Chen ve Chang, 2004; Mystakitao ve ark., 2007; Simoes Wüs…

Kanıt 2 (5073–5189, 1 parça, bağlamda). Değen parçalar: #12 (bağlamda)

> …7; Simoes Wüst ve ark., 2015; Williams ve Schreier, 2004). **«** Yapılan bazı araştırmalarda ise, kanserli hastalarının %80-95’inin uyku bozukluğundan şikayetçi olduğu saptanmıştır **»** (Choi ve ark., 2016; Fiorentino ve Anconi- Israel, 2010).…

Kanıt 3 (15191–15401, 2 parça, bağlamda). Değen parçalar: #34 (bağlamda), #35 (bağlamda)

> …ne kadar ciddi boyutlarda yaşandığına dikkat çekmektedir. **«** Davis ve Goforth (2014) çalışmalarında, kemoterapi ile uyku bozukluğunun ilişkili olduğunu, kanser hastalarında uyku bozukluğu yaşama durumunun %17 ile %70 arasında **#34⟧ ⟦#35** değişen bir aralıkta olduğunu bildirmiştir. **»** George ve ark. (2016), ileri evre kanser hastalarında uyku…

### C2 · q103 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Kötü uyku kalitesine sahip bireylerde, iyi uyku kalitesine sahip bireylere nazaran eksik kalan şeyler nelerdir?

Kanıt 1 (5527–5702, 1 parça, bağlamda). Değen parçalar: #13 (bağlamda)

> …rıcı yararları olduğu bilinmektedir (Çınar ve Eşer, 2012). **«** İyi uyku kalitesi, bireyin uyandıktan sonra kendisini dinlenmiş, yeni güne hazır, günlük aktivitelerini yapabilecek performans yeteneğinde ve zinde hissetmesini sağlamaktadır **»** (Gelişken Akyüz, 2010). Kötü uyku kalitesi ise, özellikle…

Kanıt 2 (5728–6028, 2 parça, bağlamda). Değen parçalar: #13 (bağlamda), #14 (bağlamda)

> …e zinde hissetmesini sağlamaktadır (Gelişken Akyüz, 2010). **«** Kötü uyku kalitesi ise, özellikle hafıza ve öğrenmeyle ilgili **#13⟧ ⟦#14** bozukluklar, düşünce ve motivasyon bozuklukları, konsantrasyon kaybı, kaygı, sinirlilik, halüsinasyonlar ve yorgunluk, ağrı, iştahta azalma, konstipasyon, kazaya eğilim gibi pek çok fiziksel ve bilişsel sorunu beraberinde getirmektedir **»** (Davis ve Goforth, 2014; Mystakidou ve ark., 2009). Son y…

### C2 · q104 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Uykusuzluk ile doğal öldürücü (natural killer) hücreler arasında bir ilişki var mıdır?

Kanıt 1 (6083–6415, 2 parça, bağlamda). Değen parçalar: #14 (bağlamda), #15 (bağlamda)

> …tedir (Davis ve Goforth, 2014; Mystakidou ve ark., 2009). **«** Son yıllarda yayımlanmış olan çalışmalarda, uykusuzluğun; vücutta sitokin ekspresyonunu değiştirerek, immun sistem fonksiyonlarının azalmasına neden olduğu, ayrıca **#14⟧ ⟦#15** antitümor cevapta rol alan norepinefrin düzeyinin yükselmesinin, doğal öldürücü (Naturel killer-NK) hücrelerin miktarının azalması ile ilişkili olduğu belirtilmiştir **»** (Fiorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014…

Kanıt 2 (6478–6603, 1 parça, bağlamda). Değen parçalar: #15 (bağlamda)

> …iorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014). **«** Uykusuzluk, anormal kortizol sentezine neden olmaktadır bu da NK hücre sayısı ve aktivitesinin azalması ile sonuçlanmaktadır **»** (Yavuzşen ve ark., 2014). Kanser hastalarında, immün siste…

### C2 · q105 (bölünen, bulunamayan)

tek_parca, karma, MAKUSABED-UYKU. Soru: Kemoterapi alan hastalarda uyku kalitesini değerlendiren çalışma, hangi kanser türlerindeki hastalar üzerinde yapılmıştır?

Kanıt 1 (8039–8337, 2 parça, bağlamda değil). Değen parçalar: #18 (bağlamda değil), #19 (bağlamda değil)

> …inin öneminin vurgulanması amaçlanmıştır. Gereç ve Yöntem **«** Çalışmamız, Süleyman Demirel Üniversitesi Araştırma ve Uygulama Hastaneleri Zehra Ulusoy Onkoloji Merkezi kemoterapi ünitesine ayaktan kemoterapi almak için başvuran, evre I-III meme, kolon veya akciğer kanserli hastalar ile bir yılı aşkın bir zaman **#18⟧ ⟦#19** aralığında (Eylül 2006-Ekim 2007) yapılmıştır **»** . Basit rastgele örnekleme yöntemi ile seçilen 50 hasta ile…

### C2 · q109 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser tipi ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (14563–14823, 1 parça, bağlamda). Değen parçalar: #33 (bağlamda)

> …kalitesi ile diğer parametrelerin ilişkisine bakılmış ancak **«** global PUKİ puanları ile sosyodemografik ve klinik özellikler; kanser tipi, histopatolojik evre, medeni durum, eğitim durumu, aile yapısı, meslek, evde kimlerle yaşadığı ve gelir durumu arasında istatistiki olarak anlamlı bir ilişki saptanmamıştır (p\>0.05). **»** TartıĢma Kemoterapi ile ilişkili uyku bozuklukları çok ya…

Kanıt 2 (19700–20090, 2 parça, bağlamda değil). Değen parçalar: #43 (bağlamda), #44 (bağlamda değil)

> …u saptanmıştır (Albayrak, 2006; Mystakitao ve ark., 2007). **«** Mystakitao ve ark. (2007), akciğer kanseri hastalarının meme kanseri hastalarına göre uyku bozukluklarını daha sık yaşadıklarını bildirmişlerdir. Biz hasta grubumuzda kanser tipi ile uyku kalitesi arasında istatistiksel anlamlı bir ilişki saptamadık. Bizim çalışmamızda bulduğumuz gibi Albayrak’ta (2006) çalışmasında, kanser tipi ile uyku kalitesi arasında ilişki **#43⟧ ⟦#44** olmadığını bulmuştur. **»** Ayrıca Albayrak (2006), cinsiyet ve evre ile de uyku kalite…

### C2 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #65 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #65 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #66 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C2 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #12 (bağlamda), #13 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7\]. Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. **#12⟧ ⟦#13** Sinir ağları kullanılarak oluşturulan bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C2 · q186 (bulunamayan)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu çalışmasında hangi veri setlerinde örneği olmayan bir duygu sınıfı vardır?

Kanıt 1 (23437–23606, 1 parça, bağlamda değil). Değen parçalar: #58 (bağlamda değil)

> …rma sonucu bu büyük kümeye dahil edildiği gösterilmektedir. **«** Her veri kümesinde eşit sayıda sınıf etiketi mevcut olmasa da toplamda 8 sınıf etiketi bulunacak şekilde bir büyük veri kümesi oluşturarak bir birleştirmeye gidilmiştir. **»** Tablo 1. Deneylerdeki sınıf etiketleri için ses verisi (ö…

Kanıt 2 (24025–24053, 1 parça, bağlamda değil). Değen parçalar: #60 (bağlamda değil)

> …rilmektedir. 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘= 𝑇𝑃 𝑇𝑃+𝐹𝑃 (3) 𝐴𝑛𝑚𝑎= 𝑇𝑃 𝑇𝑃+𝐹𝑁 (4) **«** RAVDESS CREMA-D EMO-DB SAVEE **»** Doğal 576 2096 78 240 Mutlu 384 2542 142 120 Üzgün 384 2542…

Kanıt 3 (24196–24216, 1 parça, bağlamda değil). Değen parçalar: #60 (bağlamda değil)

> …2 254 120 Korkmuş 384 2542 138 120 İğrenmiş 384 2542 92 120 **«** Şaşırmış 384 0 0 120 **»** Sıkılmış 0 0 162 0 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙…

Kanıt 4 (24217–24235, 1 parça, bağlamda değil). Değen parçalar: #60 (bağlamda değil)

> …2542 138 120 İğrenmiş 384 2542 92 120 Şaşırmış 384 0 0 120 **«** Sıkılmış 0 0 162 0 **»** 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 + 𝐴𝑛𝑚𝑎 (5) Çalı…

### C2 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #8 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 6 parça, bağlamda değil). Değen parçalar: #64 (bağlamda değil), #65 (bağlamda değil), #66 (bağlamda değil), #67 (bağlamda değil), #68 (bağlamda değil), #69 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 BAŞVURU FORMUNA EKLENECEK BELGELER **#64⟧ ⟦#65** 1- T.C. Kimlik Kartı Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı **#65⟧ ⟦#66** 3- E-Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan Taşınmaz Kaydına İlişkin Sorgulama Sonucu Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyorsa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) **#66⟧ ⟦#67** 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım ve Orman Bakanlığı Sorgulamaları Çıktısı 10- E-Devletten Alınacak Alacaklı ve Borçlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan Banka Sorgulama Sonucu Çıktısı 12- **#67⟧ ⟦#68** E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri Sorgulama Sonucu Çıktısı (Son 2 Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına Başvurup Başvurmadığına İlişkin Çıktı) **#68⟧ ⟦#69** 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 

## C3: 128 token, %10 overlap, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q032 | cok_cumle | yapisal | evet |  | 1.00 | 1.00 |
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q037 | bolumler_arasi | yapisal | evet |  | 0.67 | 0.45 |
| q109 | bolumler_arasi | karma | evet |  | 1.00 | 1.00 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q219 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q220 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.08 |
| q260 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.51 |

### C3 · q032 (bölünen)

cok_cumle, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir malın ayıplı olması durumunda o ürüne ne yapılacağına dair karar hakkı tüketicinin mi satıcının mıdır?

Kanıt 1 (13264–13699, 2 parça, bağlamda). Değen parçalar: #29 (bağlamda), #30 (bağlamda)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, **#29⟧ ⟦#30** b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (13700–13773, 1 parça, bağlamda). Değen parçalar: #30 (bağlamda)

> …rilmesini isteme, seçimlik haklarından birini kullanabilir. **«** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmekle yükümlüdür. **»** (2) Ücretsiz onarım veya malın ayıpsız misli ile değiştiril…

### C3 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #15 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C3 · q037 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre garanti kapsamında telefonum arızalanmıştı. Onarıma gönderdim ama garanti süresi dolmadan tekrar bir arıza problemi yaşadım. Şu an bunun için ne yapabilirim?

Kanıt 1 (13264–13699, 2 parça, bağlamda değil). Değen parçalar: #29 (bağlamda değil), #30 (bağlamda değil)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, **#29⟧ ⟦#30** b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (67002–67320, 1 parça, bağlamda). Değen parçalar: #144 (bağlamda)

> …arı Bakanlıkça başka bir ölçü birimi ilebelirlenebilir. (3) **«** Tüketici bu Kanunun 11 inci maddesinde belirtilen seçimlik haklarından onarım hakkını kullanmışsa, malın garanti süresi içinde tekrar arızalanması veya tamiri için gereken azami sürenin aşılması veya tamirinin mümkün bulunmadığının anlaşılması hâllerinde 11 inci maddede yer alan diğer seçimlik haklarını kullanabilir. **»** Satıcı tüketicinin talebini reddedemez. Bu talebin yerine g…

Kanıt 3 (67321–67360, 1 parça, bağlamda). Değen parçalar: #144 (bağlamda)

> …nci maddede yer alan diğer seçimlik haklarını kullanabilir. **«** Satıcı tüketicinin talebini reddedemez. **»** Bu talebin yerine getirilmemesi durumunda satıcı, üretici v…

### C3 · q109 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser tipi ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (14563–14823, 2 parça, bağlamda). Değen parçalar: #33 (bağlamda), #34 (bağlamda)

> …kalitesi ile diğer parametrelerin ilişkisine bakılmış ancak **«** global **#33⟧ ⟦#34** PUKİ puanları ile sosyodemografik ve klinik özellikler; kanser tipi, histopatolojik evre, medeni durum, eğitim durumu, aile yapısı, meslek, evde kimlerle yaşadığı ve gelir durumu arasında istatistiki olarak anlamlı bir ilişki saptanmamıştır (p\>0.05). **»** TartıĢma Kemoterapi ile ilişkili uyku bozuklukları çok ya…

Kanıt 2 (19700–20090, 1 parça, bağlamda). Değen parçalar: #46 (bağlamda)

> …u saptanmıştır (Albayrak, 2006; Mystakitao ve ark., 2007). **«** Mystakitao ve ark. (2007), akciğer kanseri hastalarının meme kanseri hastalarına göre uyku bozukluklarını daha sık yaşadıklarını bildirmişlerdir. Biz hasta grubumuzda kanser tipi ile uyku kalitesi arasında istatistiksel anlamlı bir ilişki saptamadık. Bizim çalışmamızda bulduğumuz gibi Albayrak’ta (2006) çalışmasında, kanser tipi ile uyku kalitesi arasında ilişki olmadığını bulmuştur. **»** Ayrıca Albayrak (2006), cinsiyet ve evre ile de uyku kalite…

### C3 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #52 (bağlamda değil), #53 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #53 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #53 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C3 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #8 (bağlamda), #9 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7\]. **#8⟧ ⟦#9** Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. Sinir ağları kullanılarak oluşturulan bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C3 · q219 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi tarih boyunca hangi amaçlarla kullanılmıştır?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #1 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (1383–1497, 1 parça, bağlamda). Değen parçalar: #3 (bağlamda)

> …sano tarafından yönetilen bir Bizans garnizonu bulunuyordu. **«** Daha sonra yapı, Fatih Sultan Mehmed döneminde Osmanlı Türkleri tarafından gözetleme kulesi olarak kullanılmıştır. **»** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan b…

Kanıt 3 (1499–1931, 2 parça, bağlamda). Değen parçalar: #3 (bağlamda), #4 (bağlamda)

> …ürkleri tarafından gözetleme kulesi olarak kullanılmıştır. **«** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan bu ada, Bizans döneminde inşa edilen ek bina ile gümrük istasyonu olarak kullanılmıştır. **#3⟧ ⟦#4** Osmanlı döneminde ise gösteri platformundan savunma kalesine, sürgün istasyonundan karantina odasına kadar birçok işlev yüklenmiştir. Asli görevi olan ve yüzyıllardan beri varlığı ile insanlara, geceleri ise geçen gemilere göz kırpan feneri ile yol gösterme işlevini hiç kaybetmemiştir. **»** Bazı Avrupalı tarihçiler buraya Leander Kulesi derler. Kul…

Kanıt 4 (2264–2379, 1 parça, bağlamda). Değen parçalar: #5 (bağlamda)

> …ulesi ismi ile bütünleşmiştir ve bu ismi ile anılmaktadır. **«** Çok eski geçmişi olan Kız Kulesi, bir zamanlar Boğaz'dan geçen gemilerden vergi alınmak maksadı ile kullanılmıştır. **»** Kule ile Avrupa yakası boyunca büyük bir zincir çekilmiş ve…

Kanıt 5 (3863–3937, 1 parça, bağlamda). Değen parçalar: #9 (bağlamda)

> …eler gün boyunca kule ile kıyı arasında gidip gelmektedir. **«** Kız Kulesi 2000 yılında restore edilerek restoran hâline dönüştürülmüştür. **»** 2021 yılında Türkiye Cumhuriyeti Kültür ve Turizm Bakanlığı…

### C3 · q220 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi'ni kim inşa etmiştir?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #1 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (908–992, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda)

> …serdir. MÖ 24 yıllarına kadar uzanan bir geçmişe sahiptir. **«** 1110'da Bizans İmparatoru I. Aleksios, taş duvarla korunan ahşap bir kule inşa etti. **»** Kuleden Konstantinopolis'teki Mangana semtinde (tarihî yarı…

Kanıt 3 (2720–3012, 2 parça, bağlamda). Değen parçalar: #6 (bağlamda), #7 (bağlamda)

> …uleden suyun içine bakıldığında yıkıntıları görülmektedir. **«** Kule 1509 depreminde yıkılmış, yeniden inşa edilmiş ve 1721'de yanmıştır. **#6⟧ ⟦#7** Sadrazam Damat İbrahim Paşa tarafından imar emri verilmiş ve yeni bina deniz feneri olarak kullanılmış; çevre surlar 1731 ve 1734 yıllarında onarılmıştır. Sonunda 1763'te kule daha dayanıklı taştan yeniden inşa edildi. **»** 1829'dan itibaren karantina istasyonu olarak kullanılmış ve…

Kanıt 4 (4311–4477, 1 parça, bağlamda). Değen parçalar: #10 (bağlamda)

> …yapısıdır. Kulenin etrafındaki sahanlık geniş kaplanmıştır. **«** Üstündeki madalyon hâlindeki bir mermer levhada, kuleye şimdiki şeklini veren Sultan II. Mahmud'un, hattat Rasim'in kaleminden çıkmış 1832 tarihli bir tuğrası vardır. **»** Kulenin Eminönü tarafı daha genişçe olup burada bir de sarn…

### C3 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #7 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 5 parça, bağlamda değil). Değen parçalar: #57 (bağlamda değil), #58 (bağlamda değil), #59 (bağlamda değil), #60 (bağlamda değil), #61 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 BAŞVURU FORMUNA EKLENECEK BELGELER 1- T.C. Kimlik Kartı Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı **#57⟧ ⟦#58** 3- E-Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan Taşınmaz Kaydına İlişkin Sorgulama Sonucu Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyorsa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) **#58⟧ ⟦#59** 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım ve Orman Bakanlığı Sorgulamaları Çıktısı 10- E-Devletten Alınacak Alacaklı ve Borçlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan Banka Sorgulama Sonucu Çıktısı 12- **#59⟧ ⟦#60** E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri Sorgulama Sonucu Çıktısı (Son 2 Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına Başvurup Başvurmadığına İlişkin Çıktı) **#60⟧ ⟦#61** 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 

### C3 · q260 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusunda hatalı bilgi verilmesi durumunda ne olur?

Kanıt 1 (6100–6351, 1 parça, bağlamda). Değen parçalar: #14 (bağlamda)

> …lde edilecek maddi yararın %5’ini baroya ödeyeceği beyanı. **«** c) Adli yardım isteminin haksız olduğunun sonradan anlaşılması veya verdiği bilgi ve belgelerin doğru olmadığının tespiti halinde görevlendirilen avukata ödenen ücretin iki katı ve yapılmış masrafları yasal faizleri ile geri vereceğine ilişkin beyanı. **»** d) İstem sahibinin görevlendirilen avukatı azletmesi, başk…

Kanıt 2 (24112–24496, 2 parça, bağlamda değil). Değen parçalar: #54 (bağlamda), #55 (bağlamda değil)

> …aroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **«** 4. Adli yardım başvurum sırasında verdiğim bilgi ve belgeler doğrudur. **#54⟧ ⟦#55** Aykırılık tespit edilirse, adli yardım hizmetinin kendiliğinden son bulacağını ve görevlendirilen avukata ödenen ücretin iki katı ücreti ve adli yardım bürosu tarafından yapılan masrafları yasal faiziyle birlikte hiçbir ihtar ve işleme gerek kalmaksızın baroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **»** 5. Başvuru sırasında bildirdiğim adresim yasal ikametgâh a…

## C4: 128 token, %10 overlap, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q032 | cok_cumle | yapisal | evet |  | 1.00 | 1.00 |
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q037 | bolumler_arasi | yapisal | evet |  | 0.67 | 0.45 |
| q105 | tek_parca | karma |  | evet | 0.00 | 0.00 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q165 | cok_cumle | karma | evet |  | 0.50 | 0.52 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q219 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q220 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.08 |
| q260 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.51 |

### C4 · q032 (bölünen)

cok_cumle, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir malın ayıplı olması durumunda o ürüne ne yapılacağına dair karar hakkı tüketicinin mi satıcının mıdır?

Kanıt 1 (13264–13699, 2 parça, bağlamda). Değen parçalar: #33 (bağlamda), #34 (bağlamda)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#33⟧ ⟦#34** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (13700–13773, 1 parça, bağlamda). Değen parçalar: #34 (bağlamda)

> …rilmesini isteme, seçimlik haklarından birini kullanabilir. **«** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmekle yükümlüdür. **»** (2) Ücretsiz onarım veya malın ayıpsız misli ile değiştiril…

### C4 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #18 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C4 · q037 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre garanti kapsamında telefonum arızalanmıştı. Onarıma gönderdim ama garanti süresi dolmadan tekrar bir arıza problemi yaşadım. Şu an bunun için ne yapabilirim?

Kanıt 1 (13264–13699, 2 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil), #34 (bağlamda değil)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#33⟧ ⟦#34** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (67002–67320, 1 parça, bağlamda). Değen parçalar: #156 (bağlamda)

> …arı Bakanlıkça başka bir ölçü birimi ilebelirlenebilir. (3) **«** Tüketici bu Kanunun 11 inci maddesinde belirtilen seçimlik haklarından onarım hakkını kullanmışsa, malın garanti süresi içinde tekrar arızalanması veya tamiri için gereken azami sürenin aşılması veya tamirinin mümkün bulunmadığının anlaşılması hâllerinde 11 inci maddede yer alan diğer seçimlik haklarını kullanabilir. **»** Satıcı tüketicinin talebini reddedemez. Bu talebin yerine g…

Kanıt 3 (67321–67360, 1 parça, bağlamda). Değen parçalar: #156 (bağlamda)

> …nci maddede yer alan diğer seçimlik haklarını kullanabilir. **«** Satıcı tüketicinin talebini reddedemez. **»** Bu talebin yerine getirilmemesi durumunda satıcı, üretici v…

### C4 · q105 (bulunamayan)

tek_parca, karma, MAKUSABED-UYKU. Soru: Kemoterapi alan hastalarda uyku kalitesini değerlendiren çalışma, hangi kanser türlerindeki hastalar üzerinde yapılmıştır?

Kanıt 1 (8039–8337, 1 parça, bağlamda değil). Değen parçalar: #21 (bağlamda değil)

> …inin öneminin vurgulanması amaçlanmıştır. Gereç ve Yöntem **«** Çalışmamız, Süleyman Demirel Üniversitesi Araştırma ve Uygulama Hastaneleri Zehra Ulusoy Onkoloji Merkezi kemoterapi ünitesine ayaktan kemoterapi almak için başvuran, evre I-III meme, kolon veya akciğer kanserli hastalar ile bir yılı aşkın bir zaman aralığında (Eylül 2006-Ekim 2007) yapılmıştır **»** . Basit rastgele örnekleme yöntemi ile seçilen 50 hasta ile…

### C4 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #62 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #62 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #63 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C4 · q165 (bölünen)

cok_cumle, karma, SDUSBED-YZSAGLIK. Soru: Ankette en yüksek ve en düşük puanı alan maddeler hangileridir?

Kanıt 1 (15858–16076, 2 parça, bağlamda değil). Değen parçalar: #38 (bağlamda değil), #39 (bağlamda)

> …Hayır 87 21,48 Bilmiyorum 125 30,86 Toplam 405 100,0 **«** Öğrencilerin yapay zeka ve sağlıkta yapay zeka kullanımına ilişkin görüşlerini içeren maddeler arasından “Mesleğime yönelik yapay zeka ile ilgili gelişmeleri takip etmek önemlidir.” **#38⟧ ⟦#39** (3,80±1,06) en yüksek puan almıştır. **»** Bu maddeyi “Yapay zeka uygulamaları etik yönden de eğitilme…

Kanıt 2 (16335–16493, 2 parça, bağlamda). Değen parçalar: #39 (bağlamda), #40 (bağlamda)

> …nında kullanılmalıdır.” (3,71±1,09) maddeleri izlemektedir. **«** “Yapay zeka sistemleri ırkçı, cinsiyetçi, ayrımcı kararlar alarak toplumu olumsuz etkiler.” **#39⟧ ⟦#40** (2,43±1,07) maddesi en düşük puan ortalamasına sahiptir (Tablo 2). **»** Ayrıca Tablo 2 Likert maddelere verilen her bir cevap için…

### C4 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #10 (bağlamda), #11 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7\]. Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. **#10⟧ ⟦#11** Sinir ağları kullanılarak oluşturulan bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C4 · q219 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi tarih boyunca hangi amaçlarla kullanılmıştır?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (1383–1497, 1 parça, bağlamda). Değen parçalar: #4 (bağlamda)

> …sano tarafından yönetilen bir Bizans garnizonu bulunuyordu. **«** Daha sonra yapı, Fatih Sultan Mehmed döneminde Osmanlı Türkleri tarafından gözetleme kulesi olarak kullanılmıştır. **»** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan b…

Kanıt 3 (1499–1931, 2 parça, bağlamda). Değen parçalar: #4 (bağlamda), #5 (bağlamda)

> …ürkleri tarafından gözetleme kulesi olarak kullanılmıştır. **«** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan bu ada, Bizans döneminde inşa edilen ek bina ile gümrük istasyonu olarak kullanılmıştır. Osmanlı döneminde ise gösteri platformundan savunma kalesine, sürgün istasyonundan karantina odasına kadar birçok işlev yüklenmiştir. **#4⟧ ⟦#5** Asli görevi olan ve yüzyıllardan beri varlığı ile insanlara, geceleri ise geçen gemilere göz kırpan feneri ile yol gösterme işlevini hiç kaybetmemiştir. **»** Bazı Avrupalı tarihçiler buraya Leander Kulesi derler. Kul…

Kanıt 4 (2264–2379, 1 parça, bağlamda). Değen parçalar: #6 (bağlamda)

> …ulesi ismi ile bütünleşmiştir ve bu ismi ile anılmaktadır. **«** Çok eski geçmişi olan Kız Kulesi, bir zamanlar Boğaz'dan geçen gemilerden vergi alınmak maksadı ile kullanılmıştır. **»** Kule ile Avrupa yakası boyunca büyük bir zincir çekilmiş ve…

Kanıt 5 (3863–3937, 1 parça, bağlamda). Değen parçalar: #10 (bağlamda)

> …eler gün boyunca kule ile kıyı arasında gidip gelmektedir. **«** Kız Kulesi 2000 yılında restore edilerek restoran hâline dönüştürülmüştür. **»** 2021 yılında Türkiye Cumhuriyeti Kültür ve Turizm Bakanlığı…

### C4 · q220 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi'ni kim inşa etmiştir?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (908–992, 1 parça, bağlamda). Değen parçalar: #3 (bağlamda)

> …serdir. MÖ 24 yıllarına kadar uzanan bir geçmişe sahiptir. **«** 1110'da Bizans İmparatoru I. Aleksios, taş duvarla korunan ahşap bir kule inşa etti. **»** Kuleden Konstantinopolis'teki Mangana semtinde (tarihî yarı…

Kanıt 3 (2720–3012, 2 parça, bağlamda). Değen parçalar: #6 (bağlamda), #7 (bağlamda)

> …uleden suyun içine bakıldığında yıkıntıları görülmektedir. **«** Kule 1509 depreminde yıkılmış, yeniden inşa edilmiş ve 1721'de yanmıştır. **#6⟧ ⟦#7** Sadrazam Damat İbrahim Paşa tarafından imar emri verilmiş ve yeni bina deniz feneri olarak kullanılmış; çevre surlar 1731 ve 1734 yıllarında onarılmıştır. Sonunda 1763'te kule daha dayanıklı taştan yeniden inşa edildi. **»** 1829'dan itibaren karantina istasyonu olarak kullanılmış ve…

Kanıt 4 (4311–4477, 1 parça, bağlamda). Değen parçalar: #11 (bağlamda)

> …yapısıdır. Kulenin etrafındaki sahanlık geniş kaplanmıştır. **«** Üstündeki madalyon hâlindeki bir mermer levhada, kuleye şimdiki şeklini veren Sultan II. Mahmud'un, hattat Rasim'in kaleminden çıkmış 1832 tarihli bir tuğrası vardır. **»** Kulenin Eminönü tarafı daha genişçe olup burada bir de sarn…

### C4 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #7 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 4 parça, bağlamda değil). Değen parçalar: #68 (bağlamda değil), #69 (bağlamda değil), #70 (bağlamda değil), #71 (bağlamda değil), #72 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 **#68⟧** BAŞVURU FORMUNA EKLENECEK BELGELER 1- T.C. Kimlik Kartı Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı **#69⟧ ⟦#70** 3- E-Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan Taşınmaz Kaydına İlişkin Sorgulama Sonucu Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyorsa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) **#70⟧ ⟦#71** 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım ve Orman Bakanlığı Sorgulamaları Çıktısı 10- E-Devletten Alınacak Alacaklı ve Borçlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan **⟦#72** Banka Sorgulama Sonucu Çıktısı 12- **#71⟧** E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri Sorgulama Sonucu Çıktısı (Son 2 Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına Başvurup Başvurmadığına İlişkin Çıktı) 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 

### C4 · q260 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusunda hatalı bilgi verilmesi durumunda ne olur?

Kanıt 1 (6100–6351, 1 parça, bağlamda). Değen parçalar: #15 (bağlamda)

> …lde edilecek maddi yararın %5’ini baroya ödeyeceği beyanı. **«** c) Adli yardım isteminin haksız olduğunun sonradan anlaşılması veya verdiği bilgi ve belgelerin doğru olmadığının tespiti halinde görevlendirilen avukata ödenen ücretin iki katı ve yapılmış masrafları yasal faizleri ile geri vereceğine ilişkin beyanı. **»** d) İstem sahibinin görevlendirilen avukatı azletmesi, başk…

Kanıt 2 (24112–24496, 2 parça, bağlamda değil). Değen parçalar: #65 (bağlamda), #66 (bağlamda değil)

> …aroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **«** 4. Adli yardım başvurum sırasında verdiğim bilgi ve belgeler doğrudur. **#65⟧ ⟦#66** Aykırılık tespit edilirse, adli yardım hizmetinin kendiliğinden son bulacağını ve görevlendirilen avukata ödenen ücretin iki katı ücreti ve adli yardım bürosu tarafından yapılan masrafları yasal faiziyle birlikte hiçbir ihtar ve işleme gerek kalmaksızın baroya peşin olarak ödemeyi beyan, kabul ve taahhüt ederim. **»** 5. Başvuru sırasında bildirdiğim adresim yasal ikametgâh a…

## C5: 128 token, %10 overlap, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q032 | cok_cumle | yapisal | evet |  | 1.00 | 1.00 |
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q037 | bolumler_arasi | yapisal | evet |  | 0.67 | 0.45 |
| q038 | bolumler_arasi | yapisal | evet |  | 0.33 | 0.23 |
| q102 | bolumler_arasi | karma | evet |  | 1.00 | 1.00 |
| q104 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q105 | tek_parca | karma |  | evet | 0.00 | 0.00 |
| q109 | bolumler_arasi | karma | evet |  | 0.50 | 0.75 |
| q110 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q182 | tek_parca | karma | evet | evet | 0.00 | 0.42 |
| q186 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q220 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.36 |

### C5 · q032 (bölünen)

cok_cumle, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir malın ayıplı olması durumunda o ürüne ne yapılacağına dair karar hakkı tüketicinin mi satıcının mıdır?

Kanıt 1 (13264–13699, 2 parça, bağlamda). Değen parçalar: #38 (bağlamda), #39 (bağlamda)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#38⟧ ⟦#39** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (13700–13773, 1 parça, bağlamda). Değen parçalar: #39 (bağlamda)

> …rilmesini isteme, seçimlik haklarından birini kullanabilir. **«** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmekle yükümlüdür. **»** (2) Ücretsiz onarım veya malın ayıpsız misli ile değiştiril…

### C5 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #21 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C5 · q037 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre garanti kapsamında telefonum arızalanmıştı. Onarıma gönderdim ama garanti süresi dolmadan tekrar bir arıza problemi yaşadım. Şu an bunun için ne yapabilirim?

Kanıt 1 (13264–13699, 2 parça, bağlamda değil). Değen parçalar: #38 (bağlamda değil), #39 (bağlamda değil)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#38⟧ ⟦#39** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (67002–67320, 1 parça, bağlamda). Değen parçalar: #159 (bağlamda)

> …arı Bakanlıkça başka bir ölçü birimi ilebelirlenebilir. (3) **«** Tüketici bu Kanunun 11 inci maddesinde belirtilen seçimlik haklarından onarım hakkını kullanmışsa, malın garanti süresi içinde tekrar arızalanması veya tamiri için gereken azami sürenin aşılması veya tamirinin mümkün bulunmadığının anlaşılması hâllerinde 11 inci maddede yer alan diğer seçimlik haklarını kullanabilir. **»** Satıcı tüketicinin talebini reddedemez. Bu talebin yerine g…

Kanıt 3 (67321–67360, 1 parça, bağlamda). Değen parçalar: #159 (bağlamda)

> …nci maddede yer alan diğer seçimlik haklarını kullanabilir. **«** Satıcı tüketicinin talebini reddedemez. **»** Bu talebin yerine getirilmemesi durumunda satıcı, üretici v…

### C5 · q038 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir ürünü taksitle, başka bir ürünü de internetten satın aldım. İkisinden de vazgeçmek istersem cayma süreleri aynı mıdır?

Kanıt 1 (20010–20151, 1 parça, bağlamda). Değen parçalar: #53 (bağlamda)

> …ticinin Korunması Hakkında Kanun Cayma hakkı MADDE 18- (1) **«** Tüketici, yedi gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin taksitle satış sözleşmesinden cayma hakkına sahiptir. **»** (2) Cayma hakkının kullanıldığına dair bildirimin bu süre i…

Kanıt 2 (46447–46805, 2 parça, bağlamda değil). Değen parçalar: #114 (bağlamda değil), #115 (bağlamda değil)

> …orunması Hakkında Kanun Mesafeli sözleşmeler MADDE 48- (1) **«** Mesafeli sözleşme, satıcı veya sağlayıcı ile tüketicinin eş zamanlı fiziksel varlığı olmaksızın, mal veya hizmetlerin uzaktan pazarlanmasına yönelik olarak **#114⟧ ⟦#115** oluşturulmuş bir sistem çerçevesinde, tara flar arasında sözleşmenin kurulduğu ana kadar ve kurulduğu an da dâhil olmak üzere uzaktan iletişim araçlarının kullanılması suretiyle kurulan sözleşmelerdir. **»** (2) Tüketici, mesafeli sözleşmeyi ya da buna karşılık gelen…

Kanıt 3 (47499–47625, 1 parça, bağlamda değil). Değen parçalar: #116 (bağlamda değil)

> …getirmemesi durumunda tüketici sözleşmeyi feshedebilir. (4) **«** Tüketici, on dört gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin sözleşmeden cayma hakkına sahiptir. **»** Cayma hakkının kullanıldığına dair bildirimin bu süre içind…

### C5 · q102 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser hastalarının ne kadarı uyku bozukluğu yaşamaktadır?

Kanıt 1 (4749–4966, 2 parça, bağlamda). Değen parçalar: #11 (bağlamda), #12 (bağlamda)

> …r yakınmadır (Clark ve ark., 2004; Savard ve Morin, 2001). **«** Literatürde kanserli hastaların **#11⟧ ⟦#12** yaklaşık yarısının, mevcut hastalıkları, ağrı, tedavi yan etkileri, stres, anksiyete, depresyon, yorgunluk gibi faktörlerle ilişkili olarak uyku bozukluğu yaşadıkları bildirilmektedir **»** (Chen ve Chang, 2004; Mystakitao ve ark., 2007; Simoes Wüs…

Kanıt 2 (5073–5189, 1 parça, bağlamda). Değen parçalar: #12 (bağlamda)

> …7; Simoes Wüst ve ark., 2015; Williams ve Schreier, 2004). **«** Yapılan bazı araştırmalarda ise, kanserli hastalarının %80-95’inin uyku bozukluğundan şikayetçi olduğu saptanmıştır **»** (Choi ve ark., 2016; Fiorentino ve Anconi- Israel, 2010).…

Kanıt 3 (15191–15401, 1 parça, bağlamda). Değen parçalar: #36 (bağlamda)

> …ne kadar ciddi boyutlarda yaşandığına dikkat çekmektedir. **«** Davis ve Goforth (2014) çalışmalarında, kemoterapi ile uyku bozukluğunun ilişkili olduğunu, kanser hastalarında uyku bozukluğu yaşama durumunun %17 ile %70 arasında değişen bir aralıkta olduğunu bildirmiştir. **»** George ve ark. (2016), ileri evre kanser hastalarında uyku…

### C5 · q104 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Uykusuzluk ile doğal öldürücü (natural killer) hücreler arasında bir ilişki var mıdır?

Kanıt 1 (6083–6415, 2 parça, bağlamda). Değen parçalar: #14 (bağlamda), #15 (bağlamda)

> …tedir (Davis ve Goforth, 2014; Mystakidou ve ark., 2009). **«** Son yıllarda yayımlanmış olan çalışmalarda, uykusuzluğun; vücutta sitokin **#14⟧ ⟦#15** ekspresyonunu değiştirerek, immun sistem fonksiyonlarının azalmasına neden olduğu, ayrıca antitümor cevapta rol alan norepinefrin düzeyinin yükselmesinin, doğal öldürücü (Naturel killer-NK) hücrelerin miktarının azalması ile ilişkili olduğu belirtilmiştir **»** (Fiorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014…

Kanıt 2 (6478–6603, 1 parça, bağlamda). Değen parçalar: #15 (bağlamda)

> …iorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014). **«** Uykusuzluk, anormal kortizol sentezine neden olmaktadır bu da NK hücre sayısı ve aktivitesinin azalması ile sonuçlanmaktadır **»** (Yavuzşen ve ark., 2014). Kanser hastalarında, immün siste…

### C5 · q105 (bulunamayan)

tek_parca, karma, MAKUSABED-UYKU. Soru: Kemoterapi alan hastalarda uyku kalitesini değerlendiren çalışma, hangi kanser türlerindeki hastalar üzerinde yapılmıştır?

Kanıt 1 (8039–8337, 1 parça, bağlamda değil). Değen parçalar: #19 (bağlamda değil)

> …inin öneminin vurgulanması amaçlanmıştır. Gereç ve Yöntem **«** Çalışmamız, Süleyman Demirel Üniversitesi Araştırma ve Uygulama Hastaneleri Zehra Ulusoy Onkoloji Merkezi kemoterapi ünitesine ayaktan kemoterapi almak için başvuran, evre I-III meme, kolon veya akciğer kanserli hastalar ile bir yılı aşkın bir zaman aralığında (Eylül 2006-Ekim 2007) yapılmıştır **»** . Basit rastgele örnekleme yöntemi ile seçilen 50 hasta ile…

### C5 · q109 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser tipi ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (14563–14823, 2 parça, bağlamda değil). Değen parçalar: #34 (bağlamda), #35 (bağlamda değil)

> …kalitesi ile diğer parametrelerin ilişkisine bakılmış ancak **«** global PUKİ puanları ile sosyodemografik ve klinik özellikler; kanser tipi, histopatolojik evre, **#34⟧ ⟦#35** medeni durum, eğitim durumu, aile yapısı, meslek, evde kimlerle yaşadığı ve gelir durumu arasında istatistiki olarak anlamlı bir ilişki saptanmamıştır (p\>0.05). **»** TartıĢma Kemoterapi ile ilişkili uyku bozuklukları çok ya…

Kanıt 2 (19700–20090, 2 parça, bağlamda). Değen parçalar: #44 (bağlamda), #45 (bağlamda)

> …u saptanmıştır (Albayrak, 2006; Mystakitao ve ark., 2007). **«** Mystakitao ve ark. (2007), akciğer kanseri hastalarının meme kanseri hastalarına göre uyku bozukluklarını daha sık yaşadıklarını bildirmişlerdir. Biz hasta grubumuzda kanser tipi **#44⟧ ⟦#45** ile uyku kalitesi arasında istatistiksel anlamlı bir ilişki saptamadık. Bizim çalışmamızda bulduğumuz gibi Albayrak’ta (2006) çalışmasında, kanser tipi ile uyku kalitesi arasında ilişki olmadığını bulmuştur. **»** Ayrıca Albayrak (2006), cinsiyet ve evre ile de uyku kalite…

### C5 · q110 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Eğitim durumu ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (20316–20550, 2 parça, bağlamda). Değen parçalar: #45 (bağlamda), #46 (bağlamda)

> …cinsiyet ve evrenin uyku kalitesini etkilemediğini bulduk. **«** Koopman ve ark. (2002), gece ortasında uyanmanın daha az eğitim ile ilişkili olduğunu bildirmişlerdir. Oysa ki biz eğitim **#45⟧ ⟦#46** durumu ile meme, kolon ve akciğer kanserli kemoterapi alan hastalarda uyku kalitesi arasında ilişki bulmadık. **»** Koopman ve ark. (2002), bu durumu daha az eğitimi olan kadı…

### C5 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #58 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #58 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #59 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C5 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #9 (bağlamda), #10 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7\]. Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. **#9⟧ ⟦#10** Sinir ağları kullanılarak oluşturulan bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C5 · q182 (bölünen, bulunamayan)

tek_parca, karma, VBD-SESDUYGU. Soru: Ses özniteliklerinde de bulunan zıtlık maddesi neyi ifade eder?

Kanıt 1 (7613–7696, 2 parça, bağlamda değil). Değen parçalar: #14 (bağlamda değil), #15 (bağlamda)

> …en 12 parçanın belirtildiği ses için güçlü bir sunumudur.  **«** Zıtlık: Ses sinyalindeki tepeler ve çukurların **#14⟧ ⟦#15** arasındaki farkların seviyeleridir. **»**  Tonnetz: Belirli bir ses sinyalinin harmonik içeriğini i…

### C5 · q186 (bulunamayan)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu çalışmasında hangi veri setlerinde örneği olmayan bir duygu sınıfı vardır?

Kanıt 1 (23437–23606, 1 parça, bağlamda değil). Değen parçalar: #57 (bağlamda değil)

> …rma sonucu bu büyük kümeye dahil edildiği gösterilmektedir. **«** Her veri kümesinde eşit sayıda sınıf etiketi mevcut olmasa da toplamda 8 sınıf etiketi bulunacak şekilde bir büyük veri kümesi oluşturarak bir birleştirmeye gidilmiştir. **»** Tablo 1. Deneylerdeki sınıf etiketleri için ses verisi (ö…

Kanıt 2 (24025–24053, 1 parça, bağlamda değil). Değen parçalar: #59 (bağlamda değil)

> …rilmektedir. 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘= 𝑇𝑃 𝑇𝑃+𝐹𝑃 (3) 𝐴𝑛𝑚𝑎= 𝑇𝑃 𝑇𝑃+𝐹𝑁 (4) **«** RAVDESS CREMA-D EMO-DB SAVEE **»** Doğal 576 2096 78 240 Mutlu 384 2542 142 120 Üzgün 384 2542…

Kanıt 3 (24196–24216, 1 parça, bağlamda değil). Değen parçalar: #59 (bağlamda değil)

> …2 254 120 Korkmuş 384 2542 138 120 İğrenmiş 384 2542 92 120 **«** Şaşırmış 384 0 0 120 **»** Sıkılmış 0 0 162 0 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙…

Kanıt 4 (24217–24235, 1 parça, bağlamda değil). Değen parçalar: #59 (bağlamda değil)

> …2542 138 120 İğrenmiş 384 2542 92 120 Şaşırmış 384 0 0 120 **«** Sıkılmış 0 0 162 0 **»** 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 + 𝐴𝑛𝑚𝑎 (5) Çalı…

### C5 · q220 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi'ni kim inşa etmiştir?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (908–992, 1 parça, bağlamda). Değen parçalar: #2 (bağlamda), #3 (bağlamda)

> …serdir. MÖ 24 yıllarına kadar uzanan bir geçmişe sahiptir. **«** 1110'da Bizans İmparatoru I. **#2⟧** Aleksios, taş duvarla korunan ahşap bir kule inşa etti. **»** Kuleden Konstantinopolis'teki Mangana semtinde (tarihî yarı…

Kanıt 3 (2720–3012, 2 parça, bağlamda). Değen parçalar: #6 (bağlamda), #7 (bağlamda)

> …uleden suyun içine bakıldığında yıkıntıları görülmektedir. **«** Kule 1509 depreminde yıkılmış, yeniden inşa edilmiş ve 1721'de yanmıştır. **#6⟧ ⟦#7** Sadrazam Damat İbrahim Paşa tarafından imar emri verilmiş ve yeni bina deniz feneri olarak kullanılmış; çevre surlar 1731 ve 1734 yıllarında onarılmıştır. Sonunda 1763'te kule daha dayanıklı taştan yeniden inşa edildi. **»** 1829'dan itibaren karantina istasyonu olarak kullanılmış ve…

Kanıt 4 (4311–4477, 1 parça, bağlamda). Değen parçalar: #10 (bağlamda)

> …yapısıdır. Kulenin etrafındaki sahanlık geniş kaplanmıştır. **«** Üstündeki madalyon hâlindeki bir mermer levhada, kuleye şimdiki şeklini veren Sultan II. Mahmud'un, hattat Rasim'in kaleminden çıkmış 1832 tarihli bir tuğrası vardır. **»** Kulenin Eminönü tarafı daha genişçe olup burada bir de sarn…

### C5 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #9 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 5 parça, bağlamda değil). Değen parçalar: #65 (bağlamda değil), #66 (bağlamda), #67 (bağlamda değil), #68 (bağlamda değil), #69 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 **#65⟧ ⟦#66** BAŞVURU FORMUNA EKLENECEK BELGELER 1- T.C. Kimlik Kartı Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı 3- E-Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan **⟦#67** Taşınmaz Kaydına İlişkin Sorgulama Sonucu **#66⟧** Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyorsa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım **⟦#68** ve Orman Bakanlığı Sorgulamaları Çıktısı 10- **#67⟧** E-Devletten Alınacak Alacaklı ve Borçlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan Banka Sorgulama Sonucu Çıktısı 12- E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri **⟦#69** Sorgulama Sonucu Çıktısı (Son 2 **#68⟧** Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına Başvurup Başvurmadığına İlişkin Çıktı) 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 

## C6: uyarlamalı, k=20, bütçe 2048

| Soru | Tür | Kategori | Bölünen | Bulunamayan | Recall | Coverage |
|---|---|---|---|---|---:|---:|
| q032 | cok_cumle | yapisal | evet |  | 1.00 | 1.00 |
| q035 | tek_parca | yapisal |  | evet | 0.00 | 0.00 |
| q037 | bolumler_arasi | yapisal | evet |  | 0.67 | 0.45 |
| q038 | bolumler_arasi | yapisal | evet |  | 0.33 | 0.23 |
| q102 | bolumler_arasi | karma | evet |  | 1.00 | 1.00 |
| q104 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q105 | tek_parca | karma |  | evet | 0.00 | 0.00 |
| q109 | bolumler_arasi | karma | evet |  | 0.50 | 0.75 |
| q110 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q117 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q181 | cok_cumle | karma | evet |  | 1.00 | 1.00 |
| q186 | cok_cumle | karma |  | evet | 0.00 | 0.00 |
| q219 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q220 | bolumler_arasi | duz | evet |  | 1.00 | 1.00 |
| q259 | bolumler_arasi | yapisal | evet |  | 0.50 | 0.08 |

### C6 · q032 (bölünen)

cok_cumle, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir malın ayıplı olması durumunda o ürüne ne yapılacağına dair karar hakkı tüketicinin mi satıcının mıdır?

Kanıt 1 (13264–13699, 2 parça, bağlamda). Değen parçalar: #38 (bağlamda), #39 (bağlamda)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#38⟧ ⟦#39** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (13700–13773, 1 parça, bağlamda). Değen parçalar: #39 (bağlamda)

> …rilmesini isteme, seçimlik haklarından birini kullanabilir. **«** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmekle yükümlüdür. **»** (2) Ücretsiz onarım veya malın ayıpsız misli ile değiştiril…

### C6 · q035 (bulunamayan)

tek_parca, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre kredide gecikme faizi ana para üzerinden mi uygulanır, yoksa faiz işlendikçe artan yeni tutardan mı uygulanır?

Kanıt 1 (6322–6404, 1 parça, bağlamda değil). Değen parçalar: #21 (bağlamda değil)

> …a aksine hüküm bulunmadıkça müteselsil kefalet sayılır. (7) **«** Temerrüt hâli de dâhil olmak üzere, tüketici işlemlerinde bileşik faiz uygulanmaz. **»** (8) Bu Kanun tüm düzenlemeleri yönünden katılım bankalarını…

### C6 · q037 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre garanti kapsamında telefonum arızalanmıştı. Onarıma gönderdim ama garanti süresi dolmadan tekrar bir arıza problemi yaşadım. Şu an bunun için ne yapabilirim?

Kanıt 1 (13264–13699, 2 parça, bağlamda değil). Değen parçalar: #38 (bağlamda değil), #39 (bağlamda değil)

> …leri uygulanır. Tüketicinin seçimlik hakları MADDE 11- (1) **«** Malın ayıplı olduğunun anlaşılması durumunda tüketici; a) Satılanı geri vermeye hazır olduğunu bildirerek sözleşmeden dönme, b) Satılanı alıkoyup ayıp oranında satış bedelinden indirim isteme, c) Aşırı bir masraf gerektirmediği takdirde, bütün masraf ları satıcıya ait olmak üzere satılanın ücretsiz onarılmasını isteme, **#38⟧ ⟦#39** ç) İmkân varsa, satılanın ayıpsız bir misli ile değiştirilmesini isteme, seçimlik haklarından birini kullanabilir. **»** Satıcı, tüketicinin tercih ettiği bu talebi yerine getirmek…

Kanıt 2 (67002–67320, 1 parça, bağlamda). Değen parçalar: #159 (bağlamda)

> …arı Bakanlıkça başka bir ölçü birimi ilebelirlenebilir. (3) **«** Tüketici bu Kanunun 11 inci maddesinde belirtilen seçimlik haklarından onarım hakkını kullanmışsa, malın garanti süresi içinde tekrar arızalanması veya tamiri için gereken azami sürenin aşılması veya tamirinin mümkün bulunmadığının anlaşılması hâllerinde 11 inci maddede yer alan diğer seçimlik haklarını kullanabilir. **»** Satıcı tüketicinin talebini reddedemez. Bu talebin yerine g…

Kanıt 3 (67321–67360, 1 parça, bağlamda). Değen parçalar: #159 (bağlamda)

> …nci maddede yer alan diğer seçimlik haklarını kullanabilir. **«** Satıcı tüketicinin talebini reddedemez. **»** Bu talebin yerine getirilmemesi durumunda satıcı, üretici v…

### C6 · q038 (bölünen)

bolumler_arasi, yapisal, TKHK-6502. Soru: 6502 sayılı Tüketicinin Korunması Hakkında Kanun'a göre bir ürünü taksitle, başka bir ürünü de internetten satın aldım. İkisinden de vazgeçmek istersem cayma süreleri aynı mıdır?

Kanıt 1 (20010–20151, 1 parça, bağlamda). Değen parçalar: #53 (bağlamda)

> …ticinin Korunması Hakkında Kanun Cayma hakkı MADDE 18- (1) **«** Tüketici, yedi gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin taksitle satış sözleşmesinden cayma hakkına sahiptir. **»** (2) Cayma hakkının kullanıldığına dair bildirimin bu süre i…

Kanıt 2 (46447–46805, 2 parça, bağlamda değil). Değen parçalar: #114 (bağlamda değil), #115 (bağlamda değil)

> …orunması Hakkında Kanun Mesafeli sözleşmeler MADDE 48- (1) **«** Mesafeli sözleşme, satıcı veya sağlayıcı ile tüketicinin eş zamanlı fiziksel varlığı olmaksızın, mal veya hizmetlerin uzaktan pazarlanmasına yönelik olarak **#114⟧ ⟦#115** oluşturulmuş bir sistem çerçevesinde, tara flar arasında sözleşmenin kurulduğu ana kadar ve kurulduğu an da dâhil olmak üzere uzaktan iletişim araçlarının kullanılması suretiyle kurulan sözleşmelerdir. **»** (2) Tüketici, mesafeli sözleşmeyi ya da buna karşılık gelen…

Kanıt 3 (47499–47625, 1 parça, bağlamda değil). Değen parçalar: #116 (bağlamda değil)

> …getirmemesi durumunda tüketici sözleşmeyi feshedebilir. (4) **«** Tüketici, on dört gün içinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin sözleşmeden cayma hakkına sahiptir. **»** Cayma hakkının kullanıldığına dair bildirimin bu süre içind…

### C6 · q102 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser hastalarının ne kadarı uyku bozukluğu yaşamaktadır?

Kanıt 1 (4749–4966, 2 parça, bağlamda). Değen parçalar: #11 (bağlamda), #12 (bağlamda)

> …r yakınmadır (Clark ve ark., 2004; Savard ve Morin, 2001). **«** Literatürde kanserli hastaların **#11⟧ ⟦#12** yaklaşık yarısının, mevcut hastalıkları, ağrı, tedavi yan etkileri, stres, anksiyete, depresyon, yorgunluk gibi faktörlerle ilişkili olarak uyku bozukluğu yaşadıkları bildirilmektedir **»** (Chen ve Chang, 2004; Mystakitao ve ark., 2007; Simoes Wüs…

Kanıt 2 (5073–5189, 1 parça, bağlamda). Değen parçalar: #12 (bağlamda)

> …7; Simoes Wüst ve ark., 2015; Williams ve Schreier, 2004). **«** Yapılan bazı araştırmalarda ise, kanserli hastalarının %80-95’inin uyku bozukluğundan şikayetçi olduğu saptanmıştır **»** (Choi ve ark., 2016; Fiorentino ve Anconi- Israel, 2010).…

Kanıt 3 (15191–15401, 1 parça, bağlamda). Değen parçalar: #36 (bağlamda)

> …ne kadar ciddi boyutlarda yaşandığına dikkat çekmektedir. **«** Davis ve Goforth (2014) çalışmalarında, kemoterapi ile uyku bozukluğunun ilişkili olduğunu, kanser hastalarında uyku bozukluğu yaşama durumunun %17 ile %70 arasında değişen bir aralıkta olduğunu bildirmiştir. **»** George ve ark. (2016), ileri evre kanser hastalarında uyku…

### C6 · q104 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Uykusuzluk ile doğal öldürücü (natural killer) hücreler arasında bir ilişki var mıdır?

Kanıt 1 (6083–6415, 2 parça, bağlamda). Değen parçalar: #14 (bağlamda), #15 (bağlamda)

> …tedir (Davis ve Goforth, 2014; Mystakidou ve ark., 2009). **«** Son yıllarda yayımlanmış olan çalışmalarda, uykusuzluğun; vücutta sitokin **#14⟧ ⟦#15** ekspresyonunu değiştirerek, immun sistem fonksiyonlarının azalmasına neden olduğu, ayrıca antitümor cevapta rol alan norepinefrin düzeyinin yükselmesinin, doğal öldürücü (Naturel killer-NK) hücrelerin miktarının azalması ile ilişkili olduğu belirtilmiştir **»** (Fiorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014…

Kanıt 2 (6478–6603, 1 parça, bağlamda). Değen parçalar: #15 (bağlamda)

> …iorentino ve Anconi-Israel, 2010; Yavuzşen ve ark., 2014). **«** Uykusuzluk, anormal kortizol sentezine neden olmaktadır bu da NK hücre sayısı ve aktivitesinin azalması ile sonuçlanmaktadır **»** (Yavuzşen ve ark., 2014). Kanser hastalarında, immün siste…

### C6 · q105 (bulunamayan)

tek_parca, karma, MAKUSABED-UYKU. Soru: Kemoterapi alan hastalarda uyku kalitesini değerlendiren çalışma, hangi kanser türlerindeki hastalar üzerinde yapılmıştır?

Kanıt 1 (8039–8337, 1 parça, bağlamda değil). Değen parçalar: #19 (bağlamda değil)

> …inin öneminin vurgulanması amaçlanmıştır. Gereç ve Yöntem **«** Çalışmamız, Süleyman Demirel Üniversitesi Araştırma ve Uygulama Hastaneleri Zehra Ulusoy Onkoloji Merkezi kemoterapi ünitesine ayaktan kemoterapi almak için başvuran, evre I-III meme, kolon veya akciğer kanserli hastalar ile bir yılı aşkın bir zaman aralığında (Eylül 2006-Ekim 2007) yapılmıştır **»** . Basit rastgele örnekleme yöntemi ile seçilen 50 hasta ile…

### C6 · q109 (bölünen)

bolumler_arasi, karma, MAKUSABED-UYKU. Soru: Kanser tipi ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (14563–14823, 2 parça, bağlamda değil). Değen parçalar: #34 (bağlamda), #35 (bağlamda değil)

> …kalitesi ile diğer parametrelerin ilişkisine bakılmış ancak **«** global PUKİ puanları ile sosyodemografik ve klinik özellikler; kanser tipi, histopatolojik evre, **#34⟧ ⟦#35** medeni durum, eğitim durumu, aile yapısı, meslek, evde kimlerle yaşadığı ve gelir durumu arasında istatistiki olarak anlamlı bir ilişki saptanmamıştır (p\>0.05). **»** TartıĢma Kemoterapi ile ilişkili uyku bozuklukları çok ya…

Kanıt 2 (19700–20090, 2 parça, bağlamda). Değen parçalar: #44 (bağlamda), #45 (bağlamda)

> …u saptanmıştır (Albayrak, 2006; Mystakitao ve ark., 2007). **«** Mystakitao ve ark. (2007), akciğer kanseri hastalarının meme kanseri hastalarına göre uyku bozukluklarını daha sık yaşadıklarını bildirmişlerdir. Biz hasta grubumuzda kanser tipi **#44⟧ ⟦#45** ile uyku kalitesi arasında istatistiksel anlamlı bir ilişki saptamadık. Bizim çalışmamızda bulduğumuz gibi Albayrak’ta (2006) çalışmasında, kanser tipi ile uyku kalitesi arasında ilişki olmadığını bulmuştur. **»** Ayrıca Albayrak (2006), cinsiyet ve evre ile de uyku kalite…

### C6 · q110 (bölünen)

cok_cumle, karma, MAKUSABED-UYKU. Soru: Eğitim durumu ile uyku kalitesi arasında bir ilişki var mıdır?

Kanıt 1 (20316–20550, 2 parça, bağlamda). Değen parçalar: #45 (bağlamda), #46 (bağlamda)

> …cinsiyet ve evrenin uyku kalitesini etkilemediğini bulduk. **«** Koopman ve ark. (2002), gece ortasında uyanmanın daha az eğitim ile ilişkili olduğunu bildirmişlerdir. Oysa ki biz eğitim **#45⟧ ⟦#46** durumu ile meme, kolon ve akciğer kanserli kemoterapi alan hastalarda uyku kalitesi arasında ilişki bulmadık. **»** Koopman ve ark. (2002), bu durumu daha az eğitimi olan kadı…

### C6 · q117 (bulunamayan)

cok_cumle, karma, GMBD-DRONE. Soru: Görüntülerle drone tespiti yapılan çalışmada hiç %100 başarı vermiş bir model var mıdır?

Kanıt 1 (26391–26409, 1 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil)

> …) model1 %83.3 0.000004 model2 %92 0.0001 model3 %97 0.0003 **«** model4 %100 0.0001 **»** model5 %99.1 0.00036 model6 % 99.5 0.00072 model7 %100 0.00…

Kanıt 2 (26453–26471, 1 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil)

> …del4 %100 0.0001 model5 %99.1 0.00036 model6 % 99.5 0.00072 **«** model7 %100 0.0003 **»** model8 %98.7 0.0010 model9 %99.7 0.0016 Tablo 3’te verilen…

Kanıt 3 (26513–26635, 1 parça, bağlamda değil). Değen parçalar: #33 (bağlamda değil)

> …model7 %100 0.0003 model8 %98.7 0.0010 model9 %99.7 0.0016 **«** Tablo 3’te verilen deney sonuçlarında model4 ve model7’de aşırı öğrenme olduğu için başarı grafiklerinde gösterilmemiştir. **»** Şekil 7, Şekil 8 ve Şekil 9’da alınan veri sayısına göre el…

### C6 · q181 (bölünen)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu durum tanımada klasik makine öğrenmesi yöntemleri mi, yoksa CNN ve LSTM gibi sinir ağı modelleri mi daha başarılı olmuştur?

Kanıt 1 (4754–5319, 2 parça, bağlamda). Değen parçalar: #12 (bağlamda), #13 (bağlamda)

> …el bulgular değerlendirilmektedir. 2 Literatür İncelemesi **«** Çalışmalar incelendiğinde, Gizli Markov modeli, SVM, karar ağaçları gibi klasik makine öğrenimi yöntemleri duygu durum tanıma problemlerinin çözümü için uygulanmış olduğu görülmektedir \[5, 6, 7\]. Ses işleme ile elde edilen öznitelikler Evrişimli Sinir Ağı (Convolutional Neural Network-CNN) ve Uzun Kısa Süreli Bellek Ağları (Long Short Term Memory-LSTM) tabanlı sinir ağı modellerinde kullanılmıştır \[8, 9, 10\]. **#12⟧ ⟦#13** Sinir ağları kullanılarak oluşturulan bu modellerin klasik makine öğrenimi modelleri ile kıyaslandığında daha büyük bir başarım elde ettiği görülmüştür. **»** Ses duygu durum tanıma araştırmaları için hazırlanmış, araş…

### C6 · q186 (bulunamayan)

cok_cumle, karma, VBD-SESDUYGU. Soru: Ses duygu çalışmasında hangi veri setlerinde örneği olmayan bir duygu sınıfı vardır?

Kanıt 1 (23437–23606, 1 parça, bağlamda değil). Değen parçalar: #59 (bağlamda değil)

> …rma sonucu bu büyük kümeye dahil edildiği gösterilmektedir. **«** Her veri kümesinde eşit sayıda sınıf etiketi mevcut olmasa da toplamda 8 sınıf etiketi bulunacak şekilde bir büyük veri kümesi oluşturarak bir birleştirmeye gidilmiştir. **»** Tablo 1. Deneylerdeki sınıf etiketleri için ses verisi (ö…

Kanıt 2 (24025–24053, 1 parça, bağlamda değil). Değen parçalar: #61 (bağlamda değil)

> …rilmektedir. 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘= 𝑇𝑃 𝑇𝑃+𝐹𝑃 (3) 𝐴𝑛𝑚𝑎= 𝑇𝑃 𝑇𝑃+𝐹𝑁 (4) **«** RAVDESS CREMA-D EMO-DB SAVEE **»** Doğal 576 2096 78 240 Mutlu 384 2542 142 120 Üzgün 384 2542…

Kanıt 3 (24196–24216, 1 parça, bağlamda değil). Değen parçalar: #61 (bağlamda değil)

> …2 254 120 Korkmuş 384 2542 138 120 İğrenmiş 384 2542 92 120 **«** Şaşırmış 384 0 0 120 **»** Sıkılmış 0 0 162 0 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙…

Kanıt 4 (24217–24235, 1 parça, bağlamda değil). Değen parçalar: #61 (bağlamda değil)

> …2542 138 120 İğrenmiş 384 2542 92 120 Şaşırmış 384 0 0 120 **«** Sıkılmış 0 0 162 0 **»** 𝐹1 ö𝑙çü𝑡ü = 2 ∗ 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 ∗ 𝐴𝑛𝑚𝑎 𝐷𝑢𝑦𝑎𝑟𝑙𝚤𝑘 + 𝐴𝑛𝑚𝑎 (5) Çalı…

### C6 · q219 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi tarih boyunca hangi amaçlarla kullanılmıştır?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #4 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (1383–1497, 1 parça, bağlamda). Değen parçalar: #6 (bağlamda)

> …sano tarafından yönetilen bir Bizans garnizonu bulunuyordu. **«** Daha sonra yapı, Fatih Sultan Mehmed döneminde Osmanlı Türkleri tarafından gözetleme kulesi olarak kullanılmıştır. **»** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan b…

Kanıt 3 (1499–1931, 2 parça, bağlamda). Değen parçalar: #6 (bağlamda), #7 (bağlamda)

> …ürkleri tarafından gözetleme kulesi olarak kullanılmıştır. **«** İlk olarak Yunan döneminde bir mezara ev sahipliği yapan bu ada, Bizans döneminde inşa edilen ek bina ile gümrük istasyonu olarak kullanılmıştır. Osmanlı döneminde ise gösteri platformundan savunma kalesine, sürgün istasyonundan karantina odasına kadar birçok işlev yüklenmiştir. **#6⟧ ⟦#7** Asli görevi olan ve yüzyıllardan beri varlığı ile insanlara, geceleri ise geçen gemilere göz kırpan feneri ile yol gösterme işlevini hiç kaybetmemiştir. **»** Bazı Avrupalı tarihçiler buraya Leander Kulesi derler. Kul…

Kanıt 4 (2264–2379, 1 parça, bağlamda). Değen parçalar: #8 (bağlamda)

> …ulesi ismi ile bütünleşmiştir ve bu ismi ile anılmaktadır. **«** Çok eski geçmişi olan Kız Kulesi, bir zamanlar Boğaz'dan geçen gemilerden vergi alınmak maksadı ile kullanılmıştır. **»** Kule ile Avrupa yakası boyunca büyük bir zincir çekilmiş ve…

Kanıt 5 (3863–3937, 1 parça, bağlamda). Değen parçalar: #14 (bağlamda)

> …eler gün boyunca kule ile kıyı arasında gidip gelmektedir. **«** Kız Kulesi 2000 yılında restore edilerek restoran hâline dönüştürülmüştür. **»** 2021 yılında Türkiye Cumhuriyeti Kültür ve Turizm Bakanlığı…

### C6 · q220 (bölünen)

bolumler_arasi, duz, WIKI-KIZKULESI. Soru: Kız Kulesi'ni kim inşa etmiştir?

Kanıt 1 (579–769, 1 parça, bağlamda). Değen parçalar: #4 (bağlamda)

> …küçük adacık üzerinde inşa edilmiş yapıdır. == Tarihçe == **«** Kyzikos'taki deniz zaferinden sonra, MÖ 408'de Atinalı general Alkibiadis, muhtemelen Karadeniz'den gelen gemiler için Üsküdar'ın önündeki küçük bir kaya üzerine özel bir istasyon inşa etti. **»** Üsküdar'ın sembolü hâline gelen kule, Üsküdar'da Bizans de…

Kanıt 2 (908–992, 1 parça, bağlamda). Değen parçalar: #5 (bağlamda)

> …serdir. MÖ 24 yıllarına kadar uzanan bir geçmişe sahiptir. **«** 1110'da Bizans İmparatoru I. Aleksios, taş duvarla korunan ahşap bir kule inşa etti. **»** Kuleden Konstantinopolis'teki Mangana semtinde (tarihî yarı…

Kanıt 3 (2720–3012, 2 parça, bağlamda). Değen parçalar: #9 (bağlamda), #10 (bağlamda)

> …uleden suyun içine bakıldığında yıkıntıları görülmektedir. **«** Kule 1509 depreminde yıkılmış, yeniden inşa edilmiş ve 1721'de yanmıştır. **#9⟧ ⟦#10** Sadrazam Damat İbrahim Paşa tarafından imar emri verilmiş ve yeni bina deniz feneri olarak kullanılmış; çevre surlar 1731 ve 1734 yıllarında onarılmıştır. Sonunda 1763'te kule daha dayanıklı taştan yeniden inşa edildi. **»** 1829'dan itibaren karantina istasyonu olarak kullanılmış ve…

Kanıt 4 (4311–4477, 1 parça, bağlamda). Değen parçalar: #16 (bağlamda)

> …yapısıdır. Kulenin etrafındaki sahanlık geniş kaplanmıştır. **«** Üstündeki madalyon hâlindeki bir mermer levhada, kuleye şimdiki şeklini veren Sultan II. Mahmud'un, hattat Rasim'in kaleminden çıkmış 1832 tarihli bir tuğrası vardır. **»** Kulenin Eminönü tarafı daha genişçe olup burada bir de sarn…

### C6 · q259 (bölünen)

bolumler_arasi, yapisal, TBB-ADLIYARDIM. Soru: Adli yardım başvurusu için kişinin hangi belgeleri bulundurması gerekir?

Kanıt 1 (3000–3098, 1 parça, bağlamda). Değen parçalar: #8 (bağlamda)

> …e kaydedilir. Bu defter elektronik ortamda da tutulabilir. **«** Adli yardım bürosu ve temsilcilikleri, istem sahibinden Ek-3’te belirlenen gerekli belgeleri ister **»** , gerektiğinde istemin haklılığı konusunda uygun bulacağı ar…

Kanıt 2 (25296–26501, 6 parça, bağlamda değil). Değen parçalar: #65 (bağlamda değil), #66 (bağlamda değil), #67 (bağlamda değil), #68 (bağlamda değil), #69 (bağlamda değil), #70 (bağlamda değil)

> …kur- Yazar değilse parmak izi ve iki tanık isim ve imzası) **«** Ek-3 BAŞVURU FORMUNA EKLENECEK BELGELER **#65⟧ ⟦#66** 1- T.C. Kimlik Kartı Fotokopisi 2- E-Devletten Alınacak Nüfus Kayıt Örneği Çıktısı **#66⟧ ⟦#67** 3- E-Devletten Alınacak Yerleşim Yeri (İkametgâh) Belgesi Çıktısı 4- E-Devletten Alınacak Araç Kaydı Sorgulama Sonucu Çıktısı 5- E-Devletten Alınacak Tüm Türkiye Genelindeki Taşınmaz Kaydına veya Web Tapudan Taşınmaz Kaydına İlişkin Sorgulama Sonucu Çıktısı 6- Çalışıyorsa Maaş Bordrosu/Gelir Belgesi (çalışmıyorsa E-Devletten Alınacak SGK 4A-4B-4C Gelir Belgesi) **#67⟧ ⟦#68** 7- E-Devletten Alınacak Gelir Testi Sonucu Sorgulama Sonucu Çıktısı 8- E-Devletten Alınacak Çiftçi Kayıt Sistemi Sorgulama Sonucu Çıktısı 9- E-Devletten Alınacak Tarım ve Orman Bakanlığı Sorgulamaları Çıktısı 10- E-Devletten Alınacak Alacaklı ve Borçlu Olduğu İcra Dosyası Sorgulama Sonucu Çıktısı 11- E-Devletten Alınacak Mevduat / Katılım Fonu Hesabı Bulunan **⟦#69** Banka Sorgulama Sonucu Çıktısı 12- **#68⟧** E-Devletten Alınacak Sahibi / Ortağı / Yetkilisi Olduğum Ticari İşletme veya Şirketler Sorgulama Sonucu Çıktısı 13- E- Devletten Sosyal Yardım Bilgileri Sorgulama Sonucu Çıktısı (Son 2 Yıl İçerisinde Sosyal Yardımlaşma ve Dayanışma Vakfına **⟦#70** Başvurup Başvurmadığına İlişkin Çıktı) **#69⟧** 14- Açılmış Dava Var ise Dosya Fotokopisi **»** 
