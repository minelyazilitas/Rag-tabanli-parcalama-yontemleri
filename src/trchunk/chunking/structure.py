"""C5: madde bütünlüğünü ve özgün karakter konumlarını koruyan parçalama.

ragson1/trrag.chunking içindeki paketleme, boyut aşımı ve overlap yaklaşımı
#74 yapı ağacına uyarlanmıştır. Boyuta sığan madde tek bir birimdir; overlap
bu birimi parçalamaz. Sayaç çağırandan gelir ve embedding tokenizer'ını kullanır.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from numbers import Integral

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document
from trchunk.text.structure import StructureNode, parse_structure

TokenCounter = Callable[[str], int]
SentenceSplitter = Callable[[str], list[tuple[int, int]]]


def get_embedding_text(chunk: Chunk) -> str:
    """Embedding'e verilecek, ayara göre başlık bağlamı içeren metin."""
    return chunk.metadata.get("embedding_text", chunk.text)


@dataclass(frozen=True)
class _Unit:
    start: int
    end: int
    headings: tuple[StructureNode, ...]

    @property
    def context(self) -> tuple[int, ...]:
        return tuple(node.start_char for node in self.headings)


class _Builder:
    """Bir belgeye ait sayaç önbelleği ve geçici paketleme durumu."""

    def __init__(self, chunker: StructureChunker, doc: Document):
        self.chunker = chunker
        self.doc = doc
        self.text = doc.text

        @lru_cache(maxsize=4096)
        def count(text: str) -> int:
            result = chunker.count_tokens(text)
            if isinstance(result, bool) or not isinstance(result, Integral) or result < 0:
                raise ValueError("count_tokens negatif olmayan bir tam sayı döndürmeli")
            return int(result)

        self.count = count

    def heading_text(self, node: StructureNode) -> str:
        return self.text[node.start_char:node.content_end_char].strip()

    def embedding_text(self, unit: _Unit) -> str:
        text = self.text[unit.start:unit.end]
        if not self.chunker.include_heading_in_embedding:
            return text
        # Kaynak parçasında zaten bulunan başlık ikinci kez eklenmez.
        missing = [
            self.heading_text(node) for node in unit.headings
            if not unit.start <= node.start_char < node.content_end_char <= unit.end
        ]
        return "\n".join(missing) + "\n\n" + text if missing else text

    def fits(self, unit: _Unit) -> bool:
        return (
            self.count(self.text[unit.start:unit.end]) <= self.chunker.chunk_size
            and self.count(self.embedding_text(unit)) <= self.chunker.chunk_size
        )

    def sentence_ends(self, text: str) -> list[int]:
        if self.chunker.sentence_splitter is None:
            # Eski projenin sezgisel sınırları. #62'nin bölücüsü ayrıca verilebilir.
            return [m.end() for m in re.finditer(r"[.!?…]+[\"'”’»)\]]*\s+", text)]
        spans = self.chunker.sentence_splitter(text)
        previous = 0
        ends = []
        for start, end in spans:
            if not 0 <= previous <= start < end <= len(text) or text[previous:start].strip():
                raise ValueError("sentence_splitter sıralı kaynak aralıkları döndürmeli")
            ends.append(end)
            previous = end
        if text[previous:].strip():
            raise ValueError("sentence_splitter metnin tamamını kapsamalı")
        return ends

    def split_plain(self, unit: _Unit, level: int = 0) -> Iterator[_Unit]:
        """Paragraf → cümle → kelime → zorunlu karakter sınırı."""
        if self.fits(unit):
            yield unit
            return
        text = self.text[unit.start:unit.end]
        if level == 0:
            cuts = [m.end() for m in re.finditer(r"\n[ \t\r]*\n+", text)]
        elif level == 1:
            cuts = self.sentence_ends(text)
        elif level == 2:
            cuts = [m.end() for m in re.finditer(r"\s+", text)]
        else:
            # Tek cümle/kelime sınırı bütçeye sığmazsa kaynak karakterlerinden
            # ilerleyen bir pencere kullanılır. Hiçbir karakter atılmaz.
            start = unit.start
            while start < unit.end:
                low, high, best = start + 1, unit.end, None
                while low <= high:
                    mid = (low + high) // 2
                    if self.fits(_Unit(start, mid, unit.headings)):
                        best, low = mid, mid + 1
                    else:
                        high = mid - 1
                if best is None:
                    raise ValueError(
                        "C5: başlık bağlamı veya tek karakter token bütçesine sığmıyor; "
                        "chunk_size artırın veya başlığı embedding'e eklemeyi kapatın"
                    )
                yield _Unit(start, best, unit.headings)
                start = best
            return
        # Ayırıcı boşluklar soldaki parçada kalır; kaynak konumları değişmez.
        boundaries = [0, *sorted({c for c in cuts if 0 < c < len(text)}), len(text)]
        for start, end in zip(boundaries, boundaries[1:]):
            yield from self.split_plain(_Unit(unit.start + start, unit.start + end, unit.headings), level + 1)

    def units(self, node: StructureNode, headings: tuple[StructureNode, ...] = ()) -> Iterator[_Unit]:
        if node.kind == "document":
            for child in node.children:
                yield from self.units(child)
            return
        if node.kind == "heading":
            headings = (*headings, node)
        whole = _Unit(node.start_char, node.end_char, headings)
        # Başlıkların altındaki yeni başlık bağlamları ayrı tutulur. Maddeler ve
        # fıkralar bütçeye sığıyorsa alt düğümlerine inilmez.
        if node.kind != "heading" and self.fits(whole):
            yield whole
            return
        if node.start_char < node.content_end_char:
            yield from self.split_plain(_Unit(node.start_char, node.content_end_char, headings))
        for child in node.children:
            yield from self.units(child, headings)

    def pack(self, units: list[_Unit]) -> Iterator[_Unit]:
        """ragson1 paketleme yaklaşımı: aynı başlık altında en büyük uygun pencere."""
        index = 0
        overlap_budget = int(self.chunker.chunk_size * self.chunker.overlap)
        while index < len(units):
            first = units[index]
            end = index + 1
            while end < len(units) and units[end].context == first.context:
                if not self.fits(_Unit(first.start, units[end].end, first.headings)):
                    break
                end += 1
            yield _Unit(first.start, units[end - 1].end, first.headings)
            next_index = end
            if overlap_budget and end < len(units) and units[end].context == first.context:
                # Yalnız tam birimlerden suffix alınır. Yeni maddeye yer kalmıyorsa
                # overlap azaltılır/atlanır; sığan madde overlap için bölünmez.
                for candidate in range(end - 1, index, -1):
                    tail = self.text[units[candidate].start:units[end - 1].end]
                    combined = _Unit(units[candidate].start, units[end].end, first.headings)
                    if self.count(tail) <= overlap_budget and self.fits(combined):
                        next_index = candidate
            index = next_index

    def chunk(self) -> list[Chunk]:
        root = parse_structure(self.doc, repeated_headers=self.chunker.repeated_headers)
        articles = [n for n in root.iter_nodes() if n.kind == "article"]
        units = list(self.units(root))
        chunks = []
        for index, unit in enumerate(self.pack(units)):
            text = self.text[unit.start:unit.end]
            embedding_text = self.embedding_text(unit)
            chunks.append(self.chunker.make_chunk(
                self.doc, index, unit.start, unit.end,
                heading_path=[self.heading_text(n) for n in unit.headings],
                heading_spans=[{"start_char": n.start_char, "end_char": n.content_end_char} for n in unit.headings],
                embedding_text=embedding_text,
                token_count=self.count(text),
                embedding_token_count=self.count(embedding_text),
                article_spans=[
                    {"start_char": n.start_char, "end_char": n.end_char,
                     "is_complete": unit.start <= n.start_char and n.end_char <= unit.end}
                    for n in articles if n.start_char < unit.end and unit.start < n.end_char
                ],
            ))
        return chunks


@register("C5")
class StructureChunker(BaseChunker):
    """Yapısal parçalama; sayaç ortak embedding tokenizer'ından sağlanmalıdır.

    Token limiti hem özgün chunk.text hem embedding_text için geçerlidir.
    Başlıklar metadata'da her zaman bulunur; include_heading_in_embedding yalnız
    embedding girdisini değiştirir. Overlap tam birimlerle ve aynı başlık içinde
    uygulanır; sığan maddeleri korumak için istenen orandan daha az olabilir.
    """

    def __init__(
        self, chunk_size=512, overlap=0.1, *, count_tokens: TokenCounter,
        include_heading_in_embedding: bool = False,
        sentence_splitter: SentenceSplitter | None = None,
        repeated_headers: tuple[str, ...] = (),
    ):
        super().__init__(chunk_size=chunk_size, overlap=overlap)
        if isinstance(chunk_size, bool) or not isinstance(chunk_size, Integral):
            raise ValueError("chunk_size pozitif bir tam sayı olmalı")
        if not callable(count_tokens):
            raise TypeError("Ortak tokenizer'ı kullanan count_tokens fonksiyonu verilmeli")
        if sentence_splitter is not None and not callable(sentence_splitter):
            raise TypeError("sentence_splitter çağrılabilir olmalı")
        self.count_tokens = count_tokens
        self.include_heading_in_embedding = include_heading_in_embedding
        self.sentence_splitter = sentence_splitter
        self.repeated_headers = tuple(repeated_headers)

    def chunk(self, doc: Document) -> list[Chunk]:
        if not doc.text.strip():
            return []
        return _Builder(self, doc).chunk()
