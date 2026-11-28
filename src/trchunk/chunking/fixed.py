"""C1: sabit token pencereli parçalama. Karşılaştırmadaki en basit referans yöntem.

Belge ortak tokenizer'la bir kez token'lara ayrılır; pencere chunk_size token uzunluğunda,
adımı chunk_size - overlap token'dır (eski repodaki _fixed ile aynı mantık).

Konumlar:
- Parçalar token sınırında başlar ve biter; kelime ortasından bölünebilir (C1'in doğası).
- Token'lar arasındaki boşluklar bir sonraki parçanın başına yazılır. Böylece overlap 0 iken
  parçalar belgeyi boşluksuz örter; bir kanıt iki parçanın sınırındaki boşluğa düşüp
  "hiçbir parçada yok" sayılmaz. İlk parça 0'dan başlar, son parça metnin sonunda biter.

Boyut sınırı:
- Kelime ortasından kesilen bir parça tek başına token'lanınca bir iki token fazla sayılabilir
  ("mezun|iyet" -> "iyet" ayrı token'lanır). Sınırın hem belge token'ları hem parçanın kendi
  metni için geçerli olması için parça count_tokens(text) <= chunk_size olana kadar sağdan
  kısaltılır. Sonraki pencere, kısaltılmış parçanın sonundan overlap kadar geriden başlar.
"""

from __future__ import annotations

from collections.abc import Callable

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document

Offsets = list[tuple[int, int]]


@register("C1")
class FixedChunker(BaseChunker):
    def __init__(
        self,
        chunk_size: int = 512,
        overlap: float = 0.1,
        *,
        token_offsets: Callable[[str], Offsets] | None = None,
        count_tokens: Callable[[str], int] | None = None,
    ):
        super().__init__(chunk_size, overlap)
        if token_offsets is None or count_tokens is None:
            # Varsayılan: projenin ortak BGE-M3 tokenizer'ı (ilk kullanımda bir kez yüklenir)
            from trchunk.text import tokens

            token_offsets = token_offsets or tokens.token_offsets
            count_tokens = count_tokens or tokens.count_tokens
        self.token_offsets = token_offsets
        self.count_tokens = count_tokens

    def chunk(self, doc: Document) -> list[Chunk]:
        text = doc.text
        if not text.strip():
            return []
        offsets = self.token_offsets(text)
        n = len(offsets)
        if n == 0:
            return []

        size, ov = self.chunk_size, self.overlap_tokens
        chunks: list[Chunk] = []
        i = 0
        prev_end_token = 0
        while i < n:
            j = min(n, i + size)
            start = 0 if i == 0 else offsets[i - 1][1]
            while True:
                end = len(text) if j == n else offsets[j - 1][1]
                tokens_in_text = self.count_tokens(text[start:end])
                if tokens_in_text <= size or j - i == 1:
                    break
                j -= 1  # kelime ortasında kesilen parça fazla sayıldı; bir token kısalt
            chunks.append(self.make_chunk(
                doc, len(chunks), start, end,
                token_count=tokens_in_text, token_start=i, token_end=j,
                overlap_token_count=max(0, prev_end_token - i) if chunks else 0,
                chunk_size=size,
            ))
            if j == n:
                break
            prev_end_token = j
            i = max(i + 1, j - ov)  # her adımda en az bir token ilerle
        return chunks
