"""C1: sabit token pencereli parçalama. Karşılaştırmadaki en basit referans yöntem.

Belge ortak tokenizer'la bir kez token'lara ayrılır; pencere chunk_size token uzunluğunda,
adımı chunk_size - overlap token'dır (eski repodaki _fixed ile aynı mantık).

Konumlar:
- Parçalar token sınırında başlar ve biter; kelime ortasından bölünebilir (C1'in doğası).
- Token'lar arasındaki boşluklar bir sonraki parçanın başına yazılır. Böylece overlap 0 iken
  parçalar belgeyi boşluksuz örter; bir kanıt iki parçanın sınırındaki boşluğa düşüp
  "hiçbir parçada yok" sayılmaz. İlk parça 0'dan başlar, son parça metnin sonunda biter.
- Aynı karakter aralığını paylaşan token'ların arasından kesilmez. BGE-M3 örneğin tek başına
  "ğ"yi ['▁', 'ğ'] olarak verir ve ikisinin konumu da (0, 1)'dir; aralarından kesilirse ikinci
  parçanın metni boş kalırdı. Bu token'lar birlikte bölünemez bir birim sayılır.

Boyut sınırı (sert):
- Kelime ortasından kesilen bir parça tek başına token'lanınca bir iki token fazla sayılabilir
  ("mezun|iyet" -> "iyet" ayrı token'lanır). Sınırın hem belge token'ları hem parçanın kendi
  metni için geçerli olması için parça count_tokens(text) <= chunk_size olana kadar sağdan,
  geçerli kesim noktalarına geri çekilerek kısaltılır. Sonraki pencere kısaltılmış sondan
  overlap kadar geriden başlar.
- Bölünemez en küçük birim bile chunk_size'a sığmıyorsa sınırı aşan parça döndürülmez,
  ValueError verilir (yalnız çok küçük chunk_size değerlerinde olur; ör. chunk_size=1 ve "ğ").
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

        # can_cut[k]: k-1 ve k numaralı token'ların arasından kesilebilir mi?
        # Ancak k-1 bittikten sonra k başlıyorsa; aynı karakteri paylaşan token'lar ayrılmaz.
        can_cut = [True] * (n + 1)
        for k in range(1, n):
            can_cut[k] = offsets[k][0] >= offsets[k - 1][1]

        size, ov = self.chunk_size, self.overlap_tokens
        chunks: list[Chunk] = []
        i = 0
        prev_j = 0
        while i < n:
            start = 0 if i == 0 else offsets[i - 1][1]
            j = min(n, i + size)
            while j > i and not can_cut[j]:
                j -= 1
            if j == i:
                raise self._too_small(doc, i)
            while True:
                end = len(text) if j == n else offsets[j - 1][1]
                token_count = self.count_tokens(text[start:end])
                if token_count <= size:
                    break
                # Kelime ortasında kesilen parça fazla sayıldı: bir önceki geçerli kesime çekil
                j -= 1
                while j > i and not can_cut[j]:
                    j -= 1
                if j == i:
                    raise self._too_small(doc, i)
            chunks.append(self.make_chunk(
                doc, len(chunks), start, end,
                token_count=token_count, token_start=i, token_end=j,
                overlap_token_count=max(0, prev_j - i) if chunks else 0,
                chunk_size=size,
            ))
            if j == n:
                break
            prev_j = j
            # Sonraki pencere: overlap kadar geriden, geçerli bir kesim noktasından ve i'den ileride
            nxt = j - ov
            while nxt > i and not can_cut[nxt]:
                nxt -= 1
            i = nxt if nxt > i else j
        return chunks

    def _too_small(self, doc: Document, token_index: int) -> ValueError:
        return ValueError(
            f"C1: {doc.doc_id} belgesinde {token_index}. token'dan başlayan bölünemez birim "
            f"chunk_size={self.chunk_size} token'a sığmıyor; chunk_size artırılmalı"
        )
