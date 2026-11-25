# Türkçe metni cümlelere ayırır, start, end konumlarını döndürür.

import re
import unicodedata

# Noktadan sonra gelince cümleyi bitirmeyen kısaltmalar
ABBREVIATIONS = {
    "md", "mad", "fık", "vb", "vs", "vd", "bkz", "örn", "krş", "bk", "yak",
    "prof", "doç", "dr", "yrd", "öğr", "gör", "uzm", "arş", "av", "op", "hz", "st", "sn",
    "no", "nr", "ss", "sf", "sy", "yy", "ark", "al", "ing", "alm", "fr", "lat",
    "dk", "sa", "km", "kg", "cm", "mm", "ltd", "şti", "tel", "fak", "üniv",
    "mah", "cad", "sok", "apt", "bşk", "müd", "çev", "ed", "eds", "vol", "pp", "fig",
}

# Önünde sayı gelince noktası cümleyi bitirmeyen kelimeler (Tablo 1. Deneylerdeki veriler)
CAPTION_WORDS = {"tablo", "şekil", "çizelge", "grafik", "resim", "table", "figure", "fig"}

# Sıra sayısından sonra sık gelen kelimelerin başı (12. Sınıf, 15. Maddesinde, 26. Mayıs)
ORDINAL_NOUNS = (
    "madde", "fıkra", "bent", "bölüm", "kısım", "sınıf", "cilt", "baskı", "sayfa", "oturum", "grup",
    "dönem", "yarıyıl", "yüzyıl", "yıl", "derece", "sıra", "seviye", "aşama", "kademe",
    "taksit", "adım", "hafta", "ayet", "sokak", "cadde", "sayı",
    "ordu", "kolordu", "tümen", "alay", "tabur", "cephe", "dünya", "meclis", "kurultay",
    "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık",
)

END = re.compile(r"[.!?…]+[\"'”’)\]]*")
ROMAN = re.compile(r"[IVXLC]+")
NUMBER = re.compile(r"\d+(?:\.\d+)*")  # 25, 0.836, 4.2.3 gibi
SECTION_NUMBER = re.compile(r"[1-9]\d?(?:\.[1-9]\d?)+")  # 7.11, 4.2.3 gibi bölüm numaraları
SECTION_REFERENCE = re.compile(r"(başlı|madde|bölüm|kısm)")  # başlığı, maddesi, bölümünde
DOTTED = re.compile(r"(?:\w\.)+\w")  # T.C, A.Ş, M.Ö, B.4 gibi
LIST_ITEM = re.compile(r"[a-zçğıöşü]{1,2}\)")  # a), ç), aa) gibi madde işaretleri
# Satır başında madde, fıkra, bent ya da liste işareti
STRUCTURE_START = re.compile(
    r"(madde\s+\d+|geçici\s+madde|ek\s+madde|\(\d+\)|[a-zçğıöşü]{1,2}\)|\d+(?:\.\d+)*[.)]\s|\d+-\s|[-•*–]\s)", re.I
)
ARTICLE_START = re.compile(r"((geçici|ek)\s+)?madde\s+\d+", re.I)
# Hal ve iyelik ekleri: -ı, -sı, -ın, -nin, -da, -dan, -ya, -ında, -sinde, -daki gibi
NOUN_SUFFIX = re.compile(r"(s?[ıiuü](n[ıiuü]n|n)?|n?[ıiuü]n|y?[ae]|s?[ıiuü]?n?[dt][ae](n|ki)?|s?[ıiuü]n[ae])?")
# Sayıdan önce gelince o sayının miktar olduğunu gösteren kelimeler (Başvuru sayısı 25.)
QUANTITY_WORDS = ("sayı", "oran", "toplam", "değer", "puan", "yaş", "miktar", "tutar", "ortalama", "skor")
LABEL = re.compile(r"[^\W\d][\w*/ ]{0,25}:\s")  # Geliş: 03.01.2019, Bolu: 270 gibi
# Satır sonunda devam isteyen ekler ve bağlaçlar (Olympic'in, ve, ile)
CONTINUES = re.compile(r"(['’]n?[ıiuü]n|\b(ve|veya|ile|için|olan|gibi|göre|kadar|bu|bir))$", re.I)
# Makale ve yönetmeliklerdeki bilinen bölüm adları
SECTION_TITLES = {
    "özet", "öz", "abstract", "giriş", "amaç", "kapsam", "dayanak", "tanımlar", "yöntem", "bulgular",
    "tartışma", "sonuç", "sonuçlar", "kaynaklar", "kaynakça", "ekler", "teşekkür", "materyal ve yöntem",
    "gereç ve yöntem", "sonuç ve öneriler", "tartışma ve sonuç", "sonuçlar ve tartışma",
}


def is_ordinal_noun(word):
    # Sıra sayısından sonra gelen kelime mi? (12. Sınıf, 15. Maddesinde, 3. Bölümde)
    word = word.replace("İ", "i").lower().strip("(\"'“‘”’),.;:")
    # "5. Bin yıl önce" (Bina gibi kelimeler karışmasın diye sadece tam hali)
    if word == "bin":
        return True
    for stem in ORDINAL_NOUNS:
        # Kökten sonra sadece hal ve iyelik ekleri gelebilir (Maddesinde, Yılında).
        # Yıldız, Yıllık, Binlerce gibi başka kelimeler eşleşmesin.
        if word.startswith(stem) and NOUN_SUFFIX.fullmatch(word[len(stem):]):
            return True
    return False


def is_heading(line):
    # Noktalamasız bir satır başlık mı?
    if CONTINUES.search(line):
        return False
    # Tek kelimelik satır (Özet, Ek – 2) ya da bilinen bölüm adı
    words = [word for word in line.split() if any(char.isalpha() for char in word)]
    if len(words) <= 1 or line.replace("İ", "i").lower() in SECTION_TITLES:
        return True
    # Numaralı bölüm başlığı (4. Sonuç ve Öneriler)
    if re.match(r"\d+(\.\d+)*\.?\s", line):
        return True
    return is_title(line)


def is_title(line):
    # Kelimelerin çoğu büyük harfle başlıyorsa başlıktır (Öğrenci Kayıt ve Kabul İşlemlerine İlişkin Esaslar)
    words = [word.lstrip("(\"'“‘[") for word in line.split()]
    # ve, ile gibi bağlaçlar başlıkta da küçük yazılır, onları saymıyoruz
    words = [word for word in words if word[:1].isalpha() and word.lower() not in ("ve", "ile", "veya", "ya", "da", "de", "için")]
    if len(words) < 2:
        return False
    upper = sum(1 for word in words if word[0].isupper())
    return upper / len(words) >= 0.7


def previous_word(text, start):
    # Noktalamadan hemen önceki kelime
    match = re.search(r"(\S+)$", text[max(0, start - 40):start])
    if not match:
        return ""
    return match.group(1).lstrip("(\"'“‘[")


def is_sentence_end(text, start, end):
    mark = text[start:end]
    # Devamında boşluk yok cümle devam eder (2.50, 1.2.3, www.site.com gibi)
    if end < len(text) and not text[end].isspace():
        return False
    # İçindekiler sayfasındaki "........ 12" gibi noktalar
    if "...." in mark:
        return False

    rest = text[end:].lstrip()
    if not rest:
        return True
    # Sonraki kelime küçük harfle başlıyorsa cümle devam ediyordur
    if rest[0].islower() or rest[0] == ".":
        return False
    if mark.rstrip("\"'”’)]") != ".":
        return True

    word = previous_word(text, start)
    if word.lower() in ABBREVIATIONS:
        return False
    # Tek harfse kısaltma
    if len(word) == 1 and word.isalpha():
        return False
    if ROMAN.fullmatch(word):
        return False
    # Sayıdan sonraki nokta: bölüm ya da sıra numarası mı, yoksa sayıyla biten bir cümle mi?
    if NUMBER.fullmatch(word):
        # Satırdaki kelimeler (PDF'ten gelen harfsiz madde işaretlerini saymıyoruz)
        line = text[text.rfind("\n", 0, start) + 1:start].split()
        line = [token for token in line if any(c.isalnum() for c in token)]
        # Satırın ilk kelimesiyse bölüm numarasıdır (1. Giriş, 4.2.3. Histogram)
        if len(line) == 1:
            return False
        # Tablo 1. ve Şekil 3. gibi başlıklar
        if len(line) >= 2 and line[-2].lower() in CAPTION_WORDS:
            return False
        # Tırnakla başlıyorsa bir başlığa atıftır (Formun “25. TYT SOSYAL BİLİMLER TESTİ” alanı)
        if line and line[-1][0] in "\"'“‘":
            return False
        words = rest.split()
        # Önünde sayısı, oranı, toplam gibi bir kelime varsa sayı miktardır, cümle biter (Öğrenci sayısı 25.)
        if len(line) >= 2 and line[-2].replace("İ", "i").lower().startswith(QUANTITY_WORDS):
            return True
        # Sıra sayısından sonra gelen tipik kelime (12. Sınıf, 3. Bölümde, 2. Dünya Savaşı)
        if is_ordinal_noun(words[0]):
            return False
        # Bölüm numarasına atıf (7.11. ENGELİ OLAN ADAYLAR başlığı).
        # Sayı bölüm numarası biçiminde olmalı (0.836 gibi ondalıklar olmaz) ve
        # büyük harfli başlıktan sonra "başlığı", "maddesi", "bölümü" gibi bir kelime gelmeli.
        if SECTION_NUMBER.fullmatch(word):
            caps = 0
            while caps < len(words) and words[caps].isupper():
                caps += 1
            if caps >= 2 and caps < len(words) and SECTION_REFERENCE.match(words[caps].replace("İ", "i").lower()):
                return False
        # Diğerleri sayıyla biten cümle (Başvuru sayısı 25. Sonuçlar açıklandı.)
        return True
    # İçinde nokta olan kısaltmalar (T.C. Kimlik, A.Ş. tarafından)
    if DOTTED.fullmatch(word):
        return False
    return True


def is_line_end(prev_line, next_line, after_next, blank):
    # Satır sonu cümleyi bitiriyor mu?
    prev_line = prev_line.strip()
    next_line = next_line.strip()
    after_next = after_next.strip()
    if not prev_line or not next_line:
        return True
    # Alt satır küçük harfle başlıyorsa PDF'te sayfa ya da sütun değişmiştir, cümle devam ediyor
    if next_line[0].islower() and not LIST_ITEM.match(next_line):
        return False
    # Boş satır paragrafı bitirir
    if blank:
        return True
    # Madde, fıkra, bent ya da liste başlıyorsa
    if STRUCTURE_START.match(next_line):
        return True
    # PDF'ten gelen madde işareti (●, ) ya da "Geliş: 03.01.2019" gibi etiket satırı
    if unicodedata.category(next_line[0]) in ("Co", "So") or LABEL.match(next_line):
        return True
    # Tablo satırları
    if "|" in prev_line or "|" in next_line:
        return True
    # Büyük harfli başlık, sayı ya da tablo hücresi
    if not any(char.islower() for char in prev_line):
        return True
    if prev_line[-1] not in ".,;:!?…":
        # Noktalamasız başlık satırı (Özet, Öğrenci Kayıt ve Kabul İşlemlerine İlişkin Esaslar)
        if is_heading(prev_line):
            return True
        # Altında MADDE satırı olan kısa satır madde başlığıdır (Kayıt ve kabul)
        if len(next_line) < 50 and next_line[-1] not in ".,;:!?…" and ARTICLE_START.match(after_next):
            return True
    # Diğer durumlarda cümle alt satırda devam ediyor, karar noktalama kurallarında
    return False


def split_sentences(text):
    if not text:
        return []

    cuts = set()
    for match in END.finditer(text):
        if is_sentence_end(text, match.start(), match.end()):
            cuts.add(match.end())
    # Satır sonları
    for match in re.finditer(r"\n\s*", text):
        prev_line = text[text.rfind("\n", 0, match.start()) + 1:match.start()]
        next_lines = text[match.end():match.end() + 400].split("\n")
        next_line = next_lines[0]
        after_next = next_lines[1] if len(next_lines) > 1 else ""
        blank = match.group().count("\n") > 1
        if is_line_end(prev_line, next_line, after_next, blank):
            cuts.add(match.start())

    ends = set()
    for cut in cuts:
        while cut < len(text) and text[cut].isspace():
            cut += 1
        ends.add(cut)
    ends.add(len(text))

    spans = []
    start = 0
    for end in sorted(ends):
        # boşluktan sonraki cümleye katılsın
        if text[start:end].strip():
            spans.append((start, end))
            start = end
    # Metin sadece boşluksa ya da sonda boşluk kaldıysa
    if start < len(text):
        if spans:
            spans[-1] = (spans[-1][0], len(text))
        else:
            spans.append((0, len(text)))
    return spans
