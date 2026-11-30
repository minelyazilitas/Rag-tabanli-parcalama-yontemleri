# Bu dosya PDF ve DOCX'ten çıkan metni temizler.
# Temiz metin her seferinde aynı çıkmalı, çünkü kanıt konumlarını bu metne göre işaretleyeceğiz.

import re
import unicodedata
from collections import Counter

LOWER = "abcçdefgğhıijklmnoöprsştuüvyzqwx"

# Sadece sayfa numarası olan satırlar (12, - 12 -, Sayfa 12, 12 / 40). \u2013 = uzun tire
PAGE_NUMBER = re.compile(r"^(sayfa\s*)?[-\u2013]?\s*\d+\s*[-\u2013]?(\s*/\s*\d+)?$", re.IGNORECASE)

# Madde ve liste satırları (Madde 5, 1., a), tire veya yuvarlak nokta ile başlayanlar) ayrı satırda kalsın. \u2022 = yuvarlak nokta
LIST_START = re.compile(r"^(madde\s+\d+|\d+[.)]|[a-zçğıöşü]\)|-|\u2022)\s", re.IGNORECASE)


def fix_unicode(text):
    text = unicodedata.normalize("NFC", text)
    text = text.replace("i\u0307", "i").replace("İ\u0307", "İ")  # harfin üstündeki fazladan nokta
    text = text.replace("\u00ad\n", "-\n")  # gizli tire
    text = text.replace("\ufb01", "fi").replace("\ufb02", "fl")  # tek karakter fi ve fl
    # Boşlukları temizleme
    text = text.replace("\u00ad", "")  # gizli tireleri siliyoruz
    text = text.replace("\u00a0", " ")  # bölünmeyen boşluk
    text = text.replace("\r\n", "\n")  # Windows satır sonu
    return text


def line_key(line):
    return re.sub(r"\d+", "#", line.strip().lower())

#alt-üst bilgisinde tekrar eden satırları bul.
def edge_line_indexes(lines):
    filled = []
    for i in range(len(lines)):
        if lines[i].strip():
            filled.append(i)
    return set(filled[:2] + filled[-2:])

# Sayfanın ortasında ya da altında başka yazı olan sayfa numaralarını bulmak için.
# Sayfa numarası her sayfada bir artar (188, 189, 190), yani "sayı - sayfa sırası" her sayfada aynı çıkar.
def page_number_offsets(pages, limit):
    counts = Counter()
    for page_no, lines in enumerate(pages):
        offsets = set()
        for line in lines:
            if line.strip().isdecimal():
                offsets.add(int(line.strip()) - page_no)
        counts.update(offsets)

    result = set()
    for offset, count in counts.items():
        if count >= limit:
            result.add(offset)
    return result


#alt-üst bilgisini kaldır. (tekrar etme sıklığına göre değişiyor)
def remove_headers_and_page_numbers(pages):
    pages = [page.split("\n") for page in pages]

    counts = Counter()
    for lines in pages:
        keys = set()
        for i in edge_line_indexes(lines):
            keys.add(line_key(lines[i]))
        counts.update(keys)

    limit = max(3, len(pages) // 2)
    repeated = set()
    for key, count in counts.items():
        if count >= limit:
            repeated.add(key)
    offsets = page_number_offsets(pages, limit)

    result = []
    for page_no, lines in enumerate(pages):
        edges = edge_line_indexes(lines)
        # Sayfada aynı sayı birden fazla varsa (tablo hücresi olabilir) hiçbirini silmiyoruz
        numbers = []
        for i, line in enumerate(lines):
            if line.strip().isdecimal() and int(line.strip()) - page_no in offsets:
                numbers.append(i)
        kept = []
        for i, line in enumerate(lines):
            if i in edges and (line_key(line) in repeated or PAGE_NUMBER.match(line.strip())):
                continue
            if len(numbers) == 1 and i == numbers[0]:
                continue
            kept.append(line)
        result.append("\n".join(kept))
    return result

# Bölünmüş cümleleri birleştir maddeler ve tablolar ayrı kalsın.
def join_broken_lines(text):
    longest = 0
    for line in text.split("\n"):
        if len(line) > longest:
            longest = len(line)

    paragraphs = []
    for paragraph in text.split("\n\n"):
        lines = paragraph.split("\n")
        merged = lines[0]
        for line in lines[1:]:
            last = merged.split("\n")[-1]
            if " | " in line or " | " in last or LIST_START.match(line):
                merged += "\n" + line
            elif last.endswith("-") and len(last) > 1 and last[-2].isalpha():
                if line[0] in LOWER and "/" not in last.split(" ")[-1]:
                    merged = merged[:-1] + line
                else:
                    merged += line
            elif (len(last) > longest / 2 and (last[-1].isalpha() or last[-1] in ",.")) or line[0] in LOWER or line[0] == "(":
                merged += " " + line
            else:
                merged += "\n" + line
        paragraphs.append(merged)
    return "\n\n".join(paragraphs)

# Ana temizleme fonksiyonu, DOCX direkt buraya geliyor.
def clean_text(text):
    text = fix_unicode(text)
    # Fazla boşlukları tek boşluk yap
    lines = []
    for line in text.split("\n"):
        lines.append(re.sub(r"[ \t]+", " ", line).strip())
    text = "\n".join(lines)
    # Paragraflar arasında sadece bir boş satır bırak
    text = re.sub(r"\n{3,}", "\n\n", text)
    return join_broken_lines(text.strip())

# PDF için: üst/alt bilgileri silip temiz metni döndürüyoruz.
def clean_pages(pages):
    pages = remove_headers_and_page_numbers(pages)
    return clean_text("\n\n".join(page for page in pages if page.strip()))
