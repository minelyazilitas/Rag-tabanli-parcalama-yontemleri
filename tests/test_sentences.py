from trchunk.data.dataset import load_documents
from trchunk.text.sentences import split_sentences

# Kendi belgelerimizden seçilmiş zor örnekler. "|" işareti cümlenin bölünmesi gereken yer.
# Kısaltmalar (vb., vd., ark., Yrd. Doç. Dr.), sayılar (2,00, 12.000, 4.2.3.), Romen rakamları (IV. Mehmed),
# sıra sayıları (45. maddesi), tırnak içinde biten cümleler ve PDF'ten kalan satır bölünmeleri var.
CASES = [
    (
        'Sigorta primi, projedeki taşınmaz sayısı, proje süresi, proje bedeli, satıcının geçmiş faaliyetleri '
        'vb. hususlar göz önünde bulundurularak hesaplanır. |Prim ödeme koşulları poliçede belirlenir.'
    ),
    (
        'Çalışmaya beyaz kod bildirimi kayıt altına alınan toplam 212 sağlık çalışanı dahil edildi. |Beyaz '
        'kod bildirimi kaydedilen hastanemiz çalışanlarının %43,4 (n:92) ü erkek, %56,6 (n:120) sı kadındı.'
    ),
    (
        'Evliya Çelebi kuleyi "Deniz içinde karadan bir ok atımı uzak, dört köşe, sanatkârane yapılmış bir '
        'yüksek kuledir. |Yüksekliği tam 80 (seksen) arşındır. |Sath-ı mesehası iki yüz adımdır. |İki '
        'taraftan kapısı vardır." sözleriyle tarif etmiştir.\n\n|== Konumu ==\n\n|Karadeniz\'in Marmara ile '
        'birleştiği yerde, Salacak açıklarında küçük bir ada üzerinde kurulmuştur.'
    ),
    (
        'uyruklu adaylardan uyruğundan biri T.C. olan çift uyruklular, “T.C.” seçeneğini; T.C. hariç '
        'uyruğundan biri KKTC olan çift uyruklular ise “KKTC” seçeneğini işaretleyeceklerdir. |KKTC uyruklu '
        'adaylar ilgili alana KKTC Kimlik Numaralarını da yazacaklardır.'
    ),
    (
        'e) 6698 sayılı Kanun’un 7. maddesinde öngörülen şartlar çerçevesinde kişisel verilerin silinmesini '
        'veya yok edilmesini isteme,\n|f) (d) ve (e) bentleri uyarınca yapılan işlemlerin kişisel verilerin '
        'akta'
    ),
    (
        'Bostan vd. tarafından 2013 yılında yapılan araştırmada en fazla şikâyet edilen meslek grubunun '
        'uzman hekimler (% 29,8) olduğu sonucuna ulaşılmıştır. |En fazla şikâyet edilen konu ise hatalı '
        'uygulamalar ( % 43,5)’ dır (Bostan vd. 2014).\n\n|Toprak ve Şahin tarafından yapılan araştırmada ise '
        'en fazla şikâyet edilen birim % 45,6 ile poliklinik hizmetleridir.'
    ),
    (
        'Çalışmamıza paralel şekilde, Berger ve ark. (2003), kemoterapi sonrası 30., 60., ve 90.\n\ngünlerde '
        've birinci kemoterapiden bir yıl sonra uyku kalitelerini adjuvan meme kanseri\n\nkemoterapisi alan '
        'hastalarda tekrar değerlendirmiş ve kemoterapi sonrası 90.'
    ),
    (
        'IV. Mehmed devrinde 1656’da yeniçerilerle sipahilerin İstanbul’da çıkardıkları isyana verilen '
        'ad.\n\n|XVII. yüzyılın başlarından itibaren Osmanlı Devleti idarî yönden oldukça karışık bir döneme '
        'girmiştir. |Bu durum özellikle IV. Murad devrinden sonra daha da artmış, çocuk yaşta tahta geçen '
        'Sultan IV.'
    ),
    (
        "Zweig'ın anı kitabı Dünün Dünyası (1942), I. Franz Joseph yönetimindeki Avusturya-Macaristan "
        "İmparatorluğu'nun çöküş yıllarındaki yaşamı betimlemesiyle dikkat çeker ve Habsburg İmparatorluğu "
        'hakkındaki en ünlü kitap olarak anılır.'
    ),
    (
        'e) Eğitim ve sınav aracı (“C” sınıfı sertifika için): Azami yüklü ağırlığı 12.000 kilogramdan fazla '
        'yük taşımak için imal edilmiş çift fren, çift debriyaj sistemli kamyonu,\n\n|f) Eğitim ve sınav aracı '
        '(“C1” sınıfı sertifika için): Azami yüklü ağırlığı 3500 kilog'
    ),
    (
        'parametreler için MAPE %7.33 bulunmuştur. |Veri sayının ve çözünürlüğünün arttırılması ile '
        'MAPE\n\noranının düşmesi ön görülmektedir.\n\n|Tablo 1.'
    ),
    (
        'Vatanın her karış toprağı vatandaş kanıyla sulanmadıkça vatan terk olunamaz. |Onun için küçük, '
        'büyük her cüzütamı (birlik), bulunduğu mevziden atılabilir.'
    ),
    (
        'Antik Yunan’dan bu yana düşünürler, “İnsanlar seçimlerinde gerçekten özgür müdür, yoksa her şey '
        'önceden belirlenmiş midir?” sorusuna cevap aradılar. |Modern çağda bu tartışma, yalnızca felsefenin '
        'değil, nörobilimin de merkezine taşındı.'
    ),
    (
        'AKTS, önlisans programlarında 120 AKTS kredisini tamamlayarak AGNO’sunu en az 2,00 düzeyine '
        'çıkarmış öğrenci, öğrenimini bitirmiş sayılır ve mezuniyete hak kazanır.'
    ),
    'Moment Şiddeti = 7,4 (Kandilli, USGS, Afet İşleri Genel Md.',
    (
        'edilebilir duruma gelmesi vs. gibi ilerlemenin\n\ngetirdiği olumsuz sonuçlarla '
        'karşılaşılabileceği\n\nkonusunda endişeli olduğumu belirtmek isterim.”\n\n|“4.'
    ),
    (
        've ark. (1993), meme ve akciğer kanserli hastalarda yaptıkları bir çalışmada, kanser tanısı\n\nalan '
        'hastaların uyku kalitelerinin kötü olduğunu saptamış ancak bulduğumuzdan farklı olarak\n\nkanser '
        'hastalarının insomnia veya hipersomni ya da her ikisinden yakındıkl'
    ),
    'Yazışma Adresi/Correspondence: Yrd. Doç. Dr.',
    (
        'Cayma süresi içinde sözleşmeye konu mal veya hizmet karşılığında herhangi bir isim altında ödeme '
        'yapmanızı veya borç altına sokan herhangi bir belge vermenizi istemeyeceğimizi taahhüt ederiz.'
    ),
    (
        'Bu kursa devam edenlere kurs müdürlüğünce belirtilen eğitimi aldıklarına dair belge verilir.”\n\n|(4) '
        'Kurslarda günde 2 saatten az 6 saatten fazla teorik ders yapılamaz.'
    ),
    (
        '(S.S. Californian dört tane direğe sahipti.)\n\n|Çarpışma gecesi, SS Californian buzdan dolayı ve '
        "gece olduğu için durmuştu ancak Titanic'e oldukça yakındı, vapurun telsiz sistemi, operatör gece "
        'uyumaya gittiğinden dolayı k'
    ),
    (
        '2547 sayılı Yükseköğretim Kanunu’nun 45. maddesi kapsamında yükseköğretim kurumlarına öğrenci seçme '
        've yerleştirme esaslarını belirleyen bu kılavuzun yayımlanması ve uygulanması, Yükseköğretim Genel '
        'Kurulunun 05/02/2026 tarihli toplantısında kabul edilmiştir.'
    ),
    (
        'Bu adaylardan okuyucu yardımı alanlara ek süre verilirken, okuyucu yardımı almayıp sadece '
        'işaretleyici yardımı alanlar söz konusu Yönetmelik’in 6. maddesinin 1. fıkrasından istisna '
        'tutularak ek süreden yararlandırılmaz.'
    ),
    (
        'Pittsburgh Uyku Kalitesi İndeksi’ne (global skor ≥ 5 olanlar) göre kemoterapi alan kanser '
        'hastalarında kötü uyku kalitesi oranı, kemoterapi öncesi %96,7 ve altı kür kemoterapi sonrası '
        '%100’dür.'
    ),
    (
        'c) Bakanlık: T.C. Çevre ve Şehircilik Bakanlığını,\n|ç) Atık: DOÜ’de eğitim öğretim, üretim, hizmet '
        'birimlerinde ve araştırma laboratuvarlarında oluşan ve kullanım sonucu tüketilemeyen veya '
        'kullanılma o'
    ),
    (
        "Hıdırellez ya da Hıdrellez, Orta Asya, Orta Doğu, Anadolu ve Balkanlar'da kutlanan mevsimlik "
        'bayramlardan biridir.'
    ),
    (
        'Yerebatan Sarnıcı (Bizans Yunancası: βασιλική κινστέρνή; Latince: Basilica Cisterna) İmparator '
        "Justinianus (h. 527-565) döneminde İstanbul'da şehrin su ihtiyacını karşılamak üzere 526-527 "
        'senelerinde yaptırılmış kapalı su sarnıcıdır.'
    ),
    (
        "Çin Seddi, Çin'in kuzeybatısı boyunca uzanan, dünyanın en uzun savunma duvarıdır. |Kalıntıları Po "
        "Hay Körfezi'nde deniz kıyısında başlar. |Pekin'in kuzeyinden geçerek batıya yönelir ve Huang-Ho "
        "Nehri'ni ikiye bölerek güneybatıya uzanır. |Gobi Çölü'nün güneyinden batıya yönelerek devam eder."
    ),
    (
        'MADDE 1- (1) Bu Kanunun amacı, Türkiye Cumhuriyeti’nin siber uzaydaki milli gücünü meydana getiren '
        'bütün unsurlarına karşı içten ve dıştan yöneltilen mevcut ve muhtemel tehditlerin tespit ve '
        'bertaraf edilmesi, siber olayların muhtemel etkilerini azaltmaya yönelik esasların belirlenmesi, '
        'kamu kurum v'
    ),
    (
        'MADDE 1 – (1) Bu Yönetmelik yükseköğretim kurumlarında yürütülen yüksek lisans, doktora ve sanatta '
        'yeterlik programlarından oluşan lisansüstü eğitim ve öğretimi düzenler.'
    ),
    (
        'İngiliz ordusu bu öneriler doğrultusunda temel iyileştirmeleri yaparken Fransız ordusu yapmamış, '
        'ölüm oranları %60’ı bulunca İngiliz ordusu, Fransız ordusunu desteklemiştir (McDonald, '
        '2014:576).\n\n|Tablo 1.'
    ),
    (
        'Sinir ağı nedir?\n\n|Sinir ağı, bilgisayarlara verileri insan beyninden esinlenerek işlemeyi öğreten '
        'bir yapay zeka (AI) yöntemidir. |Bu da insan beynine benzeyen katmanlı bir yapıda birbirine bağlı '
        'düğümleri veya sinirleri kullanan, derin öğrenme adı verilen bir tür makine öğrenimi (ML) sürecidir.'
    ),
    (
        "Alan Turing Kimdir? |Bilgisayar Biliminin Babası ve Hayat Hikayesi (2026)\n\n|Alan Turing'in hayatı: "
        "Turing makinesi, Bletchley Park'ta Enigma'nın kırılması, Turing testi ve 50 poundluk banknota "
        'uzanan rehabilitasyon hikayesi.'
    ),
    (
        '4.2.3. Histogram eşitleme (Histogram synchronization)\n\n|Histogram sayısal görüntülerde, piksel '
        'değerlerinin ağırlığının grafiksel bir gösterimidir. |Histogramda frekans ve konum bilgisi '
        'bulunmaktadır.'
    ),
    (
        '1970‟lerin sonunda Prusiner ve ekibi scrapie ajanını ayrıştırmış olup bu ajanın nükleik asitleri '
        'bozan etkenlere karşı dirençli olduğunu ortaya koymuştur (Prusiner ve ark. 1978).'
    ),
    'Madde 5. fıkrasında belirtilir. |İkinci cümle burada.',
    'Ne yapmalı? |Bilmiyorum! |Belki... |Yarın bakarız.',
    'Bu 2. Dünya Savaşı sırasında oldu. |Sonra barış geldi.',
    'Kuruluş tarihi 1999. |Ertesi yıl artış oldu.',
    'MADDE 1 – Amaç\n|(1) Bu yönetmeliğin amacı belirlemektir.\n\n|MADDE 2 – Kapsam',
    (
        '2.1. Sınava Kimler Başvurabilir? ............................ 1\n|2.2. Sınava Girme Zorunluğu Var '
        'mıdır? ........ 1'
    ),
    'Not ortalaması 2.50 olan öğrenci onur öğrencisidir. |Ortalama 3,50 ise yüksek onur öğrencisidir.',
    'Smith et al. (2018) bunu gösterdi. |Sonuçlar benzerdi.',
    'Bkz. Ek-1. |Formun örneği ektedir.',
    'Ödeme A.Ş. tarafından yapılır. |Fatura sonra gönderilir.',
    # Yiğit'in review'ında bulunan durumlar
    # PDF'te satır sonunda devam eden cümle ve satır sonundaki kısaltma
    (
        'ÖSYM Sınav Koordinatörlüklerinin adres ve iletişim bilgileri\nÖSYM’nin http://www.osym.gov.tr internet '
        'adresinde yer almaktadır.'
    ),
    'Prof.\nDr. Ayşe açıklama yaptı.',
    'Sınava girecek kursiyerin kimliğini tespit etmek üzere;\nMEBBİS’ten alınan belge kullanılır.',
    # Sayıyla biten cümleler
    'Başvuru sayısı 25. |Sonuçlar açıklandı.',
    'Ölçülen değer 0.836. |Sonuç anlamlıdır.',
    # Sıra sayısı ve bölüm numarası olarak kalması gerekenler
    'Adaylar 11. ve 12. Sınıf seviyelerinde sorumludur. |Sınav iki oturumdur.',
    'Kanunun 15. Maddesinde ceza belirtilmiştir. |Ceza artırılabilir.',
    'Şekil 3. Çok katmanlı yapay sinir ağı modeli\n\n|Nöronlar önemlidir.',
    # Başlıklar ve listeler ayrı kalmalı
    'Özet\n|Bu çalışmada uyku kalitesi incelendi.',
    (
        'İKİNCİ BÖLÜM\n|Öğrenci Kayıt ve Kabul İşlemlerine İlişkin Esaslar\n|Kayıt ve kabul\n|MADDE 5 – (1) '
        'Üniversiteye kayıt yapılır.'
    ),
    '1- Kimlik Kartı Fotokopisi\n|2- Nüfus Kayıt Örneği\n|3- Gelir Belgesi',
    # Yiğit'in ikinci review'ı: kısa satır devamı, özel adla ve "Yıllık" ile başlayan cümleler
    'Bu başvuru Türkiye\nCumhuriyeti vatandaşlarına açıktır.',
    "Titanic'in kardeşi RMS Olympic'in\nTürk hamamının serinleme odasının bir tasviri.",
    'Başvuru sayısı 25. |Türkiye Cumhuriyeti vatandaşları başvurdu.',
    'Katılımcı sayısı 25. |Yıllık rapor yayımlandı.',
    'BİRİNCİ BÖLÜM\n|Müdafi, Avukat ve Noter ile Görüşme\n|Tutuklunun müdafi ile görüşmesi serbesttir.',
    'Ek – 2\n|Kredinin tamamının erken ödenmesi.',
    # Yiğit'in üçüncü review'ı: sayıdan sonra özel ad ya da kısaltmayla başlayan cümle
    'Öğrenci sayısı 25. |Yıldız Teknik Üniversitesi başvuruları açtı.',
    'Başvuru sayısı 25. |ÖSYM YKS sonuçlarını açıkladı.',
    'Öğrenci sayısı 25. |Sınıf temsilcisi seçildi.',
    'Formunun “25. TYT SOSYAL BİLİMLER TESTİ” alanını doldurun.',
    'Çivi yazısı günümüzden yak. 5. Bin yıl önce icat edilmiştir.',
    # Ondalık değerden sonra büyük harfli kısaltma, gerçek bölüm atfı ise korunmalı
    'Elde edilen sonuç 0.836. |ÖSYM YKS sonuçlarını açıkladı.',
    'Elde edilen sonuç 4.2. |YKS ÖSYM puanları açıklandı.',
    'Adaylar 7.11. ENGELİ/SAĞLIK SORUNU OLAN ADAYLAR başlığına bakmalıdır.',
]


def test_hard_sentences():
    for case in CASES:
        text = case.replace("|", "")
        expected = [part.strip() for part in case.split("|")]
        result = [text[start:end].strip() for start, end in split_sentences(text)]
        assert result == expected, text


def test_pieces_join_to_original():
    for case in CASES:
        text = case.replace("|", "")
        spans = split_sentences(text)
        assert "".join(text[start:end] for start, end in spans) == text


def test_all_documents():
    # Bütün belgelerde parçalar arka arkaya gelmeli ve boş cümle olmamalı
    for doc in load_documents():
        spans = split_sentences(doc.text)
        assert spans[0][0] == 0
        assert spans[-1][1] == len(doc.text)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            assert end == start
        for start, end in spans:
            assert doc.text[start:end].strip()


def test_empty_text():
    assert split_sentences("") == []
    assert split_sentences("   ") == [(0, 3)]
