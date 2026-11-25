"""Kaynak konumlarını değiştirmeden Türkçe belge yapısını tanıma.

Kurallar düz metin üzerinde çalışır; PDF yerleşimi veya OCR bilgisi çıkarmaz.
Numaralı başlık ile liste ayrımı sezgiseldir. Sayısal değerler tek başlarına
başlık değildir; metinsiz alt bölüm numarası için mevcut üst başlık gerekir.
Ayırıcısız PDF tabloları tablo/sütun başlıkları ve sayısal hücre kanıtıyla tanınır.
Ağacın yaprakları tek başına tüm metni içermez; C5 gibi
tüketiciler başlık/madde metnini de korumak için ``iter_blocks()`` kullanmalıdır.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator, Literal

from trchunk.core import Document

BlockKind = Literal[
    "document", "heading", "article", "clause", "subclause", "list_item", "paragraph", "table"
]


@dataclass
class StructureNode:
    """Bir kaynak bloğu ve ona bağlı alt yapı.

    ``[start_char:content_end_char]`` düğümün kendi bloğudur (ayırıcı boşluklar
    dahil). ``[start_char:end_char]`` ise bütün alt ağacı kapsar. Konumlar Python
    karakter indeksleri, bitişler hariçtir. Başlık ``level`` değeri 1'den başlar;
    diğer türlerde 0'dır. ``label`` yalnız gösterim içindir, kaynak metin değildir.
    """

    kind: BlockKind
    start_char: int
    end_char: int
    content_end_char: int
    label: str = ""
    level: int = 0
    children: list[StructureNode] = field(default_factory=list)

    def iter_nodes(self) -> Iterator[StructureNode]:
        """Kök dahil bütün düğümleri kaynak sırasıyla döndürür."""
        yield self
        for child in self.children:
            yield from child.iter_nodes()

    def iter_blocks(self) -> Iterator[StructureNode]:
        """Kök hariç kaynak bloklarını döndürür; alt ağaç metnini tekrarlamaz."""
        for node in self.iter_nodes():
            if node.kind != "document":
                yield node


_ARTICLE = re.compile(r"^(?:(?:GEÇİCİ|EK)\s+)?MADDE\s+\d+(?:/?[A-Za-zÇĞİÖŞÜçğıöşü])?(?=\s|[-–—.:]|$)", re.I)
_CLAUSE = re.compile(r"^\(\d+\)(?=\s|$)")
_SUBCLAUSE = re.compile(r"^[a-zçğıöşü]\)(?=\s|$)", re.I)
_LIST_ITEM = re.compile(r"^(?:\d+[.)]|[-•*])\s+")
_NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)(?:\.)?(?:\s+(.+))?$")
_COMPACT_NUMBERED = re.compile(r"^(\d+(?:\.\d+)+)\.([A-ZÇĞİÖŞÜa-zçğıöşü].*)$")
_TABLE_CAPTION = re.compile(
    r"^(?:tablo|çizelge|table)\s*[-–]?\s*\d+[A-Z]?(?:\.\d+)?(?=\s|[.:]|$)(?:[.:])?(?:\s|$)", re.I
)
_DATE = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-]\d{4}(?=\s|$|[.,;])")
_NUMERIC_CELL = re.compile(r"[+−-]?\d+(?:[.,]\d+)*(?:[%‰])?")
_QUANTITY_CELL = re.compile(
    r"[+−-]?\d+(?:[.,]\d+)?\s+(?:yıl|ay|(?:iş\s+)?gün(?:ü)?|saat|dakika|saniye|servis|adet)", re.I
)
_PRODUCT_COLUMN = re.compile(r"^(?:sektör\s*/\s*ürün|ürün(?:\s+adı)?)$", re.I)
_QUANTITY_COLUMN = re.compile(
    r"^\s*(?:garanti\s+süresi|servis\s+sayısı(?:\s+ve\s+coğrafi\s+bölge)?|kullanım\s+ömrü)"
    r"(?:\s*\([^()\r\n]*\))?\s*$", re.I | re.M
)
_REPEATED_STAMP = re.compile(r"([A-ZÇĞİÖŞÜ]{2,10})\1{2,}")
_SECTION = re.compile(
    r"^(?:[A-ZÇĞİÖŞÜ]+\s+){1,3}(?:BÖLÜM|KISIM|KİTAP)$|^EK(?:\s*[-–:]?\s*\d+)?$", re.I
)
_MARKDOWN = re.compile(r"^(#{1,6})\s+(.+)$")
# ragson1 / trrag.chunking.heading_starts içindeki == Başlık == kuralı.
# Eski pilotta aynı işaretleme madde numaralarına da uygulanmıştı.
_LEGACY_HEADING = re.compile(r"^(={2,})\s*([^=]{3,100}?)\s*={2,}(?=\s|$)")
_INLINE_CLAUSE = re.compile(
    r"[ \t–—.:-]*(?:\((?:Değişik|Ek|Mülga)[^()\r\n]*\)\d*[ \t–—.:-]*)*(\(\d+\))(?=\s|$)", re.I
)
_REPORT_TITLES = {
    "giriş", "öz", "özet", "abstract", "materyal ve yöntem", "yöntem", "bulgular",
    "materyal ve metot", "materyal ve metotlar", "gereç ve yöntem", "tartışma ve sonuç",
    "sonuç", "sonuçlar", "sonuçlar ve tartışma", "sonuçlar ve tartışmalar",
    "tartışma", "ilgili çalışmalar", "kaynaklar", "kaynakça", "ekler", "amaç", "kapsam",
}


def _is_upper_title(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    # ORCID numarası veya C:104 C:103 gibi sayısal tablo satırları başlık değildir.
    return (
        len(letters) >= 3 and all(char.isupper() for char in letters)
        and sum(char.isdigit() for char in text) <= len(letters)
        and not text.endswith((".", ":", ";", "!", "?"))
        and not _REPEATED_STAMP.search("".join(letters))
    )


def _is_report_title(text: str) -> bool:
    # Örn. "Giriş (Introduction)"; gövde içindeki "1. Kimlik belgesi" liste kalır.
    title = re.sub(r"\s*\([^()]*\)\s*$", "", text).strip()
    title = title.replace("İ", "i").lower()
    return _is_upper_title(text) or title in _REPORT_TITLES


def _is_table_row(line: str) -> bool:
    # DOCX çıkarıcısının "hücre | hücre" çıktısı ve TSV/Markdown tabloları.
    if len([cell for cell in re.split(r"(?<!\|)\|(?!\|)", line) if cell.strip()]) >= 2:
        return True
    # PDF denklemlerinde de sekmeler var; denklem/ payda satırlarını TSV sanma.
    if line.lstrip().startswith("(") or re.search(r"[=+∑∫√∗]", line):
        return False
    return len([cell for cell in line.split("\t") if cell.strip()]) >= 2


def _numbered_heading(text: str) -> tuple[str, str | None] | None:
    match = _NUMBERED.fullmatch(text) or _COMPACT_NUMBERED.fullmatch(text)
    if not match or _DATE.match(text):
        return None
    number, title = match.groups()
    # 0.836, 04.05.2015 ve kodlar bölüm numarası değildir.
    if any(part.startswith("0") for part in number.split(".")):
        return None
    if title and not any(char.isalpha() for char in title):
        return None
    return number, title


def _classify(line: str) -> tuple[BlockKind, int]:
    stripped = line.strip()
    if _is_table_row(line):
        return "table", 0
    if _DATE.match(stripped):
        return "paragraph", 0
    legacy = _LEGACY_HEADING.match(stripped)
    if legacy:
        if _ARTICLE.match(legacy[2]):
            return "article", 0
        if legacy.end() == len(stripped):
            return "heading", len(legacy[1]) - 1
    if _ARTICLE.match(stripped):
        return "article", 0
    if _CLAUSE.match(stripped):
        return "clause", 0
    if _SUBCLAUSE.match(stripped):
        return "subclause", 0
    heading = _MARKDOWN.match(stripped)
    if heading:
        return "heading", len(heading[1])
    if _SECTION.fullmatch(stripped):
        return "heading", 1
    # 2 YIL ve 1 SERVİS numaralı bölüm değil, birim içeren hücre değerleridir.
    # Açık başlık işaretleri yukarıda işlendi; 6502 SAYILI KANUN gibi
    # mevzuat başlıkları ise bu dar kuralla eşleşmez.
    if _QUANTITY_CELL.fullmatch(stripped):
        return "paragraph", 0
    numbered = _numbered_heading(stripped)
    if numbered:
        number, title = numbered
        if title and ("." in number or _is_report_title(title)):
            return "heading", number.count(".") + 1
    if _LIST_ITEM.match(stripped):
        return "list_item", 0
    if _NUMBERED.fullmatch(stripped) and not numbered:
        return "paragraph", 0
    # Uzun büyük harfli gövde paragraflarını başlık saymamak için üst sınır.
    # TYT/SAY/GÜNÜ gibi kısa tek hücreler biçim işareti olmadan başlık değildir.
    short_cell = len(stripped.split()) == 1 and sum(char.isalpha() for char in stripped) < 5
    known_title = stripped.replace("İ", "i").lower() in _REPORT_TITLES
    if len(stripped) <= 100 and _is_report_title(stripped) and (not short_cell or known_title):
        return "heading", 1
    return "paragraph", 0


def _pdf_table_groups(lines: list[str]) -> dict[int, int]:
    """Başlık + en az iki sayısal hücre içeren düzleşmiş tablo blokları.

    Yerleşimi kaybolmuş metinde sütunları yeniden kurmaz. Uzun gövde metni,
    açık bölüm/madde işareti veya yeni tablo başlığı bölgeyi keser. Yalnız bir
    tablo atfı ya da başlığı, tek başına tablo kanıtı sayılmaz.
    """
    groups: dict[int, int] = {}
    caption = None
    candidate: list[int] = []
    numeric_count = 0
    skipped_prose = 0
    quantity_table = False
    last_legal_title = None

    def save() -> bool:
        if len(candidate) < 4 or numeric_count < 2:
            return False
        start = candidate[0]
        for index in candidate:
            groups[index] = start
        if caption is not None and not any(lines[i].strip() for i in range(caption + 1, start)):
            groups[caption] = start
        return True

    for index, line in enumerate(lines):
        text = line.strip()
        normalized = text.replace("İ", "i").lower()
        legal_title = normalized if len(text) <= 160 and (
            normalized.endswith(("yönetmeliği", "tebliği")) or normalized == "tebliğ"
        ) else None
        # Aynı yönetmelik adı PDF sayfa altbilgisi olabilir. Başka bir
        # yönetmeliğin başlangıcı ise ek tablonun parçası değildir.
        legal_boundary = quantity_table and legal_title and (
            text.isupper() or (last_legal_title is not None and legal_title != last_legal_title)
        )
        if legal_title:
            last_legal_title = legal_title
        # Bazı mevzuat eklerinde "Tablo" etiketi yoktur. Bir ürün sütunu ve
        # yakınındaki garanti/servis sütunu birlikte aday oluşturabilir;
        # aşağıdaki sayısal kanıt kontrolü burada da zorunludur.
        product_header = bool(_PRODUCT_COLUMN.fullmatch(text) and _QUANTITY_COLUMN.search(
            "\n".join(lines[max(0, index - 6):index + 12])
        ))
        if _TABLE_CAPTION.match(text) or product_header:
            save()
            caption, candidate, numeric_count, skipped_prose = index, [], 0, 0
            quantity_table = product_header
            continue
        if caption is None or not text:
            continue
        numbered = _numbered_heading(text)
        explicit_heading = (
            any(pattern.match(text) for pattern in (_MARKDOWN, _LEGACY_HEADING, _SECTION, _ARTICLE))
            or (numbered and numbered[1] and _classify(text)[0] == "heading" and (
                not quantity_table or numbered[1].replace("İ", "i").lower() in _REPORT_TITLES
            ))
            or text.replace("İ", "i").lower() in _REPORT_TITLES
            or legal_boundary
        )
        # Birden çok sayısal sütunun tek satıra düştüğü PDF çıktısı da olabilir.
        tokens = text.split()
        numeric = sum(bool(_NUMERIC_CELL.fullmatch(token)) for token in tokens)
        scalar = bool(_NUMERIC_CELL.fullmatch(text) or _QUANTITY_CELL.fullmatch(text))
        prose = len(text) > 160 or (text.endswith((".", "!", "?")) and not scalar)
        if explicit_heading or prose:
            saved = save()
            candidate, numeric_count = [], 0
            skipped_prose += 1
            if explicit_heading or saved or skipped_prose > 4:
                caption = None
            continue
        candidate.append(index)
        numeric_count += int(scalar) if scalar else (numeric if numeric >= 2 else 0)
    save()
    return groups


def _source_lines(text: str) -> Iterator[str]:
    """Maddeyle aynı satırdaki ilk fıkrayı metne dokunmadan ayırır."""
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        marker = _LEGACY_HEADING.match(stripped) or _ARTICLE.match(stripped)
        if marker and _classify(line)[0] == "article":
            prefix = len(line) - len(stripped) + marker.end()
            clause = _INLINE_CLAUSE.match(line[prefix:])
            if clause:
                boundary = prefix + clause.start(1)
                yield line[:boundary]
                yield line[boundary:]
                continue
        yield line


def _heading_continuation(line: str) -> bool:
    """PDF'te satıra sığmayan başlığın numarasız devamını tanır."""
    stripped = line.strip()
    return not any(pattern.match(stripped) for pattern in (_MARKDOWN, _LEGACY_HEADING, _NUMBERED, _COMPACT_NUMBERED, _SECTION))


def _blocks(text: str) -> list[StructureNode]:
    """Kaynağı değiştirmeden eksiksiz ve örtüşmesiz bloklara böler."""
    nodes: list[StructureNode] = []
    position = 0
    after_blank = False
    lines = list(_source_lines(text))
    table_groups = _pdf_table_groups(lines)
    previous_table_group = None
    numbered_parent = None
    for index, line in enumerate(lines):
        end = position + len(line)
        if not line.strip():
            if nodes:
                nodes[-1].content_end_char = end
                nodes[-1].end_char = end
            after_blank = True
            position = end
            continue
        kind, level = _classify(line.rstrip("\r\n"))
        table_group = table_groups.get(index)
        numbered = _numbered_heading(line.strip())
        if table_group is not None:
            kind, level = "table", 0
        elif numbered and not numbered[1] and numbered[0].count(".") >= 2:
            # Örn. 1.1 başlığından sonra gelen metinsiz 1.1.1; tek başına
            # ondalık değerler ve tarihler bu istisnadan yararlanamaz.
            if numbered[0].rsplit(".", 1)[0] == numbered_parent:
                kind, level = "heading", numbered[0].count(".") + 1
        if kind == "heading":
            numbered_parent = numbered[0] if numbered else None
        # PDF hücreleri arasındaki boşluklar aynı tabloyu bölmez; yeni tablo
        # başlığı ise boş satır olmasa da ayrı blok başlatır.
        same_table = kind == "table" and table_group == previous_table_group and (
            table_group is not None or not after_blank
        )
        continuation = nodes and (
            (same_table and nodes[-1].kind == "table")
            or (not after_blank and (
                (kind == "paragraph" and nodes[-1].kind not in ("heading", "table"))
                or (kind == "heading" and nodes[-1].kind == "heading" and _heading_continuation(line))
            ))
        )
        if continuation:
            nodes[-1].content_end_char = end
            nodes[-1].end_char = end
        else:
            # İlk düğüm baştaki boşlukları da sahiplenir; ofsetler kaymaz.
            nodes.append(StructureNode(kind, position if nodes else 0, end, end, line.strip(), level))
        after_blank = False
        previous_table_group = table_group
        position = end
    if not nodes and text:
        nodes.append(StructureNode("paragraph", 0, len(text), len(text)))
    return nodes


def parse_structure(doc: Document, *, repeated_headers: tuple[str, ...] = ()) -> StructureNode:
    """Belge → başlık → madde → fıkra → bent ağacı oluşturur.

    Numaralı listeler en yakın bent/fıkra/madde/başlığın altına girer.
    Madde bağlamı yoksa (1) ve a) biçimleri fıkra/bent yerine liste sayılır.
    Sonraki eş düzey düğüm önceki alt ağacı kapatır. Düz paragraflar mevcut
    yapısal bağlama bağlanır; biçimi olmayan belgede kökün altında kalır.
    Kaynak metne normalizasyon uygulanmaz: konumlar verilen ``doc.text`` içindir.
    ``repeated_headers`` PDF'te üstbilgi olduğu doğrulanmış başlık adlarıdır.
    İlk görünüm başlık kalır; tekrarları metin silinmeden paragraf sayılır.
    Bu seçenek sayfa başlığının bölüm hiyerarşisini kesmesini önler.
    """
    root = StructureNode("document", 0, len(doc.text), 0, doc.doc_id)
    headings: list[StructureNode] = []
    article = clause = subclause = None
    header_names = set(repeated_headers)
    seen_headers: set[str] = set()
    # Sonda kapatılan düğümlerin end_char değerleri tek geçişte belirlenir.
    open_nodes = [root]
    for node in _blocks(doc.text):
        if node.kind == "heading" and node.label in header_names:
            if node.label in seen_headers:
                node.kind, node.level = "paragraph", 0
            seen_headers.add(node.label)
        if article is None and node.kind in ("clause", "subclause"):
            node.kind = "list_item"
        if node.kind == "heading":
            while headings and headings[-1].level >= node.level:
                headings.pop()
            parent = headings[-1] if headings else root
            headings.append(node)
            article = clause = subclause = None
        elif node.kind == "article":
            parent = headings[-1] if headings else root
            article, clause, subclause = node, None, None
        elif node.kind == "clause":
            parent = article or (headings[-1] if headings else root)
            clause, subclause = node, None
        elif node.kind == "subclause":
            parent = clause or article or (headings[-1] if headings else root)
            subclause = node
        else:
            parent = subclause or clause or article or (headings[-1] if headings else root)
        while open_nodes[-1] is not parent:
            open_nodes.pop().end_char = node.start_char
        parent.children.append(node)
        open_nodes.append(node)
    for node in open_nodes:
        node.end_char = len(doc.text)
    return root
