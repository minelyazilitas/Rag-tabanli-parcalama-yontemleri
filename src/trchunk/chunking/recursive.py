"""C2: yinelemeli (recursive) parçalama.

Belge sığıyorsa tek parça. Sığmıyorsa önce paragraflardan (boş satır), sığmayan paragraf
cümlelerden (projenin Türkçe cümle bölücüsü), sığmayan cümle kelime aralarından, o da sığmazsa
karakterlerden bölünür. Sığan küçük parçalar aynı seviyede chunk_size'a kadar birleştirilir.

- Boyut sınırı serttir: her parça (overlap dahil) count_tokens(text) <= chunk_size.
- Sığan bir paragraf asla bölünmez; uzun bir paragrafın parçaları komşu paragraflarla
  birleştirilmez. Bu yüzden C2 parçaları C1'e göre daha kısa ve sayıca biraz fazla olabilir.
- Overlap C1 ile aynı bütçedir (BaseChunker.overlap_tokens), ama önceki parçanın son
  birimlerinden (cümle/paragraf/kelime) bütün olarak alınır. Ayrıntılar: chunking/packing.py.
"""

from __future__ import annotations

from collections.abc import Callable

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.packing import Packer, sentence_splitter, split_paragraphs, split_words
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document
from trchunk.text.sentences import split_sentences


@register("C2")
class RecursiveChunker(BaseChunker):
    def __init__(
        self,
        chunk_size: int = 512,
        overlap: float = 0.1,
        *,
        count_tokens: Callable[[str], int] | None = None,
        sentence_split: Callable[[str], list[tuple[int, int]]] = split_sentences,
    ):
        super().__init__(chunk_size, overlap)
        if count_tokens is None:
            from trchunk.text import tokens

            count_tokens = tokens.count_tokens
        self.count_tokens = count_tokens
        self.levels = [
            ("paragraph", split_paragraphs),
            ("sentence", sentence_splitter(sentence_split)),
            ("word", split_words),
        ]

    def chunk(self, doc: Document) -> list[Chunk]:
        if not doc.text.strip():
            return []
        packer = Packer(doc.text, self.chunk_size, self.overlap_tokens, self.count_tokens, "C2")
        packed = packer.pack(packer.split_groups(self.levels))
        return [
            self.make_chunk(
                doc, i, p.start, p.end,
                token_count=p.token_count,
                base_start_char=p.base_start,
                overlap_token_count=p.overlap_token_count,
                # Parçaya yeni giren birimlerin en ince seviyesi: document/paragraph/sentence/word/char
                split_level=_finest(u.level for u in p.units),
                chunk_size=self.chunk_size,
            )
            for i, p in enumerate(packed)
        ]


_ORDER = ["document", "paragraph", "sentence", "word", "char"]


def _finest(levels) -> str:
    return max(levels, key=_ORDER.index)
