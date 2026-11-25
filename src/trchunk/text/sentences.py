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

END = re.compile(r"[.!?…]+[\"'”’)\]]*")
ROMAN = re.compile(r"[IVXLC]+")
DOTTED = re.compile(r"(?:\w\.)+\w|\d+(?:\.\d+)+")  # T.C, A.Ş, M.Ö, 1.2.3, 7.11 gibi
LIST_ITEM = re.compile(r"[a-zçğıöşü]{1,2}\)")  # a), ç), aa) gibi madde işaretleri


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
    if ROMAN.fullmatch(word) or (word.isdigit() and len(word) <= 3):
        return False
    # İçinde nokta olan kısaltmalar (T.C. Kimlik, A.Ş. tarafından)
    if DOTTED.fullmatch(word):
        return False
    return True


def split_sentences(text):
    if not text:
        return []

    cuts = set()
    for match in END.finditer(text):
        if is_sentence_end(text, match.start(), match.end()):
            cuts.add(match.end())
    # Satır sonu cümleyi bitirir
    for match in re.finditer(r"\n\s*", text):
        rest = text[match.end():match.end() + 3]
        if rest and rest[0].islower() and not LIST_ITEM.match(rest):
            continue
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
