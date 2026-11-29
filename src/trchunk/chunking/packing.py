"""C2 ve C3'ün ortak iskeleti: metni sınıra sığan birimlere ayırıp token bütçesine kadar biriktirme.

İki adım var:

1. split_groups: Metin, sırayla daha ince ayırıcılarla (C2: paragraf -> cümle -> kelime -> karakter,
   C3: cümle -> kelime -> karakter) her biri chunk_size'a sığan birimlere bölünür. Bir seviyede
   sığan ardışık parçalar aynı gruba girer; sığmayan parça bir alt seviyede ayrıca bölünür ve
   kendi gruplarını oluşturur (LangChain RecursiveCharacterTextSplitter'daki mantık). Bir parça
   hiçbir zaman başka gruptan birimle birleştirilmez; böylece örneğin uzun bir paragrafın
   cümleleri sonraki paragrafın başıyla aynı parçaya düşmez.
   Ayırıcı (paragraf arası boşluk, cümle sonrası boşluk) soldaki birimde kalır; birimler belgeyi
   boşluksuz örter, hiçbir karakter atılmaz.

2. pack: Gruplar içinde birimler, gerçek sayım count_tokens(text[start:end]) <= chunk_size olduğu
   sürece biriktirilir. Parçanın tamamı (overlap dahil) chunk_size'ı geçmez. Overlap C1 ile aynı
   bütçeyi kullanır (BaseChunker.overlap_tokens): önceki parçanın sonundaki birimlerden, toplamı
   bu bütçeyi aşmayan en uzun dizi yeni parçanın başında tekrar edilir. Birim bölünmediği için
   gerçek overlap bütçeden az olabilir (son birim bütçeden uzunsa 0); metadata'da
   overlap_token_count olarak görünür. Overlap grup sınırını geçebilir, çünkü yalnızca tekrar
   edilen metindir.

Token sayımı toplanabilir değildir (iki parçanın sayımı birleşiminkine eşit olmayabilir), bu yüzden
her karar parçanın kendi metni sayılarak verilir.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import lru_cache

Span = tuple[int, int]
# (metin, başlangıç, bitiş) -> [başlangıç, bitiş) aralığını boşluksuz örten alt aralıklar
Splitter = Callable[[str, int, int], list[Span]]

PARAGRAPH = re.compile(r"\n[ \t]*\n\s*")
WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class Unit:
    start: int
    end: int
    level: str  # hangi seviyede ayrıldı: document, paragraph, sentence, word, char


@dataclass(frozen=True)
class Packed:
    start: int  # overlap dahil başlangıç
    base_start: int  # bu parçaya ilk kez giren metnin başlangıcı
    end: int
    token_count: int
    overlap_token_count: int
    units: tuple[Unit, ...]  # overlap hariç, bu parçaya yeni giren birimler


def _spans(start: int, end: int, cuts: Sequence[int]) -> list[Span]:
    bounds = [start, *sorted({c for c in cuts if start < c < end}), end]
    return list(zip(bounds, bounds[1:]))


def split_paragraphs(text: str, start: int, end: int) -> list[Span]:
    return _spans(start, end, [m.end() for m in PARAGRAPH.finditer(text, start, end)])


def split_words(text: str, start: int, end: int) -> list[Span]:
    return _spans(start, end, [m.end() for m in WHITESPACE.finditer(text, start, end)])


def sentence_splitter(split_sentences: Callable[[str], list[Span]]) -> Splitter:
    """Belge düzeyindeki cümle bölücüyü bir alt aralığa uygular (konumlar kaydırılır)."""

    def split(text: str, start: int, end: int) -> list[Span]:
        return _spans(start, end, [start + e for _, e in split_sentences(text[start:end])])

    return split


class Packer:
    def __init__(self, text: str, chunk_size: int, overlap_tokens: int, count_tokens: Callable[[str], int], method: str):
        self.text = text
        self.size = chunk_size
        self.ov = overlap_tokens
        self.method = method

        @lru_cache(maxsize=8192)
        def count(start: int, end: int) -> int:
            return int(count_tokens(text[start:end]))

        self.count = count

    # 1. adım -------------------------------------------------------------
    def split_groups(self, levels: Sequence[tuple[str, Splitter]]) -> list[list[Unit]]:
        """Belgeyi her biri chunk_size'a sığan birim gruplarına ayırır."""
        if self.count(0, len(self.text)) <= self.size:
            return [[Unit(0, len(self.text), "document")]]
        return self._split(0, len(self.text), levels, 0)

    def _split(self, start: int, end: int, levels: Sequence[tuple[str, Splitter]], depth: int) -> list[list[Unit]]:
        if depth == len(levels):
            return [self._split_chars(start, end)]
        name, splitter = levels[depth]
        parts = self._absorb_blank(splitter(self.text, start, end))
        if len(parts) <= 1:
            return self._split(start, end, levels, depth + 1)
        groups: list[list[Unit]] = []
        pending: list[Unit] = []
        for s, e in parts:
            if self.count(s, e) <= self.size:
                pending.append(Unit(s, e, name))
                continue
            if pending:
                groups.append(pending)
                pending = []
            groups.extend(self._split(s, e, levels, depth + 1))
        if pending:
            groups.append(pending)
        return groups

    def _absorb_blank(self, parts: list[Span]) -> list[Span]:
        # Salt boşluk parçası tek başına bir chunk olmasın: soldakine, yoksa sağdakine katılır.
        out: list[Span] = []
        for s, e in parts:
            if out and not self.text[s:e].strip():
                out[-1] = (out[-1][0], e)
            elif out and not self.text[slice(*out[-1])].strip():
                out[-1] = (out[-1][0], e)
            else:
                out.append((s, e))
        return out

    def _split_chars(self, start: int, end: int) -> list[Unit]:
        # Son çare: ayırıcısı olmayan çok uzun dizgi (URL, boşluksuz tablo satırı). Karakter birimleri.
        units = []
        for k in range(start, end):
            if self.count(k, k + 1) > self.size:
                raise ValueError(
                    f"{self.method}: {k}. karakter tek başına chunk_size={self.size} token'a sığmıyor; chunk_size artırılmalı"
                )
            units.append(Unit(k, k + 1, "char"))
        return units

    # 2. adım -------------------------------------------------------------
    def pack(self, groups: list[list[Unit]], overlap_ok: Callable[[Unit], bool] = lambda u: True) -> list[Packed]:
        """Grupları sırayla parçalara biriktirir. overlap_ok(u) False ise u overlap olarak tekrar edilmez."""
        out: list[Packed] = []
        prev: list[Unit] = []  # önceki parçanın tüm birimleri (overlap dahil), overlap adayları
        for group in groups:
            i = 0
            while i < len(group):
                lead = self._overlap(prev, group[i], overlap_ok)
                start = lead[0].start if lead else group[i].start
                j = i + 1
                while j < len(group) and self.count(start, group[j].end) <= self.size:
                    j += 1
                end = group[j - 1].end
                base = group[i].start
                out.append(Packed(
                    start=start, base_start=base, end=end,
                    token_count=self.count(start, end),
                    overlap_token_count=self.count(start, base) if lead else 0,
                    units=tuple(group[i:j]),
                ))
                prev = [*lead, *group[i:j]]
                i = j
        return out

    def _overlap(self, prev: list[Unit], first: Unit, overlap_ok: Callable[[Unit], bool]) -> list[Unit]:
        """Önceki parçanın sonundan tekrar edilecek birimler.

        Toplamı overlap bütçesini aşmayan, yeni parçanın ilk birimiyle birlikte chunk_size'a sığan en
        uzun son ek. Önceki parçanın tamamı hiçbir zaman tekrar edilmez (k >= 1): C1'deki gibi yeni
        parça her zaman öncekinden ileride başlar.
        """
        if not self.ov:
            return []
        end = prev[-1].end if prev else 0
        best = len(prev)
        for k in range(len(prev) - 1, 0, -1):
            u = prev[k]
            if not overlap_ok(u) or self.count(u.start, end) > self.ov or self.count(u.start, first.end) > self.size:
                break
            best = k
        return prev[best:]
