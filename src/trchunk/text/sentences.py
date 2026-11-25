# Türkçe metni cümlelere ayırır, start, end konumlarını döndürür.

import re

# Noktadan sonra gelince cümleyi bitirmeyen kısaltmalar
ABBREVIATIONS = {
    "md", "mad", "fık", "vb", "vs", "vd", "bkz", "örn", "krş", "bk",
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
    "dönem", "yarıyıl", "yüzyıl", "yıl", "derece", "sıra", "seviye", "aşama", "kademe", "bin",
    "taksit", "adım", "hafta", "ayet",
    "ordu", "kolordu", "tümen", "alay", "tabur", "cephe", "dünya", "meclis", "kurultay",
    "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık",
)

END = re.compile(r"[.!?…]+[\"'”’)\]]*")
ROMAN = re.compile(r"[IVXLC]+")
NUMBER = re.compile(r"\d+(?:\.\d+)*")  # 25, 0.836, 4.2.3 gibi
DOTTED = re.compile(r"(?:\w\.)+\w")  # T.C, A.Ş, M.Ö, B.4 gibi
LIST_ITEM = re.compile(r"[a-zçğıöşü]{1,2}\)")  # a), ç), aa) gibi madde işaretleri
# Satır başında madde, fıkra, bent ya da liste işareti
STRUCTURE_START = re.compile(
    r"(madde\s+\d+|geçici\s+madde|ek\s+madde|\(\d+\)|[a-zçğıöşü]{1,2}\)|\d+(?:\.\d+)*[.)]\s|\d+-\s|[-•*–]\s)", re.I
)
ARTICLE_START = re.compile(r"((geçici|ek)\s+)?madde\s+\d+", re.I)


def is_title(line):
    # Kelimelerin çoğu büyük harfle başlıyorsa başlıktır (Öğrenci Kayıt ve Kabul İşlemlerine İlişkin Esaslar)
    words = [word.lstrip("(\"'“‘[") for word in line.split()]
    words = [word for word in words if word[:1].isalpha()]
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
        words = rest.split()
        # Sıra sayısından sonra gelen tipik kelime (12. Sınıf, 3. Bölümde)
        if len(word) <= 3 and words[0].replace("İ", "i").lower().startswith(ORDINAL_NOUNS):
            return False
        # İki büyük harfli kelime (2. Dünya Savaşı, 7.11. ENGELİ OLAN ADAYLAR)
        if len(words) >= 2 and words[0][0].isupper() and words[1][0].isupper():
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
    # Tablo satırları
    if "|" in prev_line or "|" in next_line:
        return True
    # Büyük harfli başlık, sayı ya da tablo hücresi
    if not any(char.islower() for char in prev_line):
        return True
    if prev_line[-1] not in ".,;:!?…":
        # Noktalamasız kısa satır başlıktır (Özet, Amaç gibi)
        if len(prev_line) < 50 or is_title(prev_line):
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
