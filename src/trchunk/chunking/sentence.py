"""C3: cümle tabanlı parçalama.

Projenin Türkçe cümle bölücüsünden (text/sentences.py) gelen cümleler, toplam token sayısı
chunk_size'ı aşmadığı sürece aynı parçada biriktirilir. Parça sınırları her zaman cümle
sınırına düşer; cümle ortadan bölünmez. Belge tek parçaya sığıyorsa bölünmez.

Belge yapısına (paragraf, madde, başlık) bakılmaz (karar): chunk_size'a sığan bir yönetmelik
maddesi de iki parçaya düşebilir (DOGUS-LIS'te 512 token'da sığan 41 maddenin 11'i). Maddeyi
bütün tutmak C5'in (structure-aware) işidir; C3 yapı bilgisi kullanırsa iki yöntemin
karşılaştırmadaki farkı bulanıklaşır. C3 yalnız "cümle bölünmez" garantisini ölçer.

Tek bir cümle chunk_size'tan uzunsa (karar):
  Sert boyut sınırı cümle bütünlüğünden önce gelir. Böyle bir cümle tek başına, kelime
  aralarından bölünür (kelime de sığmazsa karakterlerden) ve parçaları yalnız birbirleriyle
  birleştirilir; komşu cümlelerle aynı parçaya girmez. Bu parçalar metadata'da
  sentence_fragment=True ile işaretlenir. Neden: sınırı aşan parça embedding'de kesilir ya da
  bağlam bütçesini (2048) bozar, ve yöntemler arası karşılaştırmada "512 token" her yöntemde aynı
  üst sınır olmalı. C4 ve C5 de uzun cümleyi aynı şekilde kelime sınırından bölüyor.
  Gerçek belgelerde 512 token'ı aşan cümle nadirdir (PDF'ten gelen noktalamasız tablolar gibi).

Overlap: önceki parçanın son cümle(ler)i yeni parçanın başında tekrar edilir. Kaç cümle alınacağını
C1/C2 ile aynı bütçe belirler (BaseChunker.overlap_tokens): toplamı bütçeyi aşmayan en çok son
cümle. Son cümle bütçeden uzunsa o geçişte overlap 0'dır; gerçek miktar overlap_token_count'ta.
Cümle parçaları (sentence_fragment) overlap olarak tekrar edilmez, böylece overlap'li parça da
her zaman bir cümle başında başlar.
"""

from __future__ import annotations

from collections.abc import Callable

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.packing import Packer, sentence_splitter, split_words
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document
from trchunk.text.sentences import split_sentences

FRAGMENT_LEVELS = ("word", "char")


@register("C3")
class SentenceChunker(BaseChunker):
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
        self.sentence_split = sentence_split
        self.levels = [("sentence", sentence_splitter(sentence_split)), ("word", split_words)]

    def chunk(self, doc: Document) -> list[Chunk]:
        if not doc.text.strip():
            return []
        packer = Packer(doc.text, self.chunk_size, self.overlap_tokens, self.count_tokens, "C3")
        packed = packer.pack(packer.split_groups(self.levels), overlap_ok=lambda u: u.level not in FRAGMENT_LEVELS)
        return [
            self.make_chunk(
                doc, i, p.start, p.end,
                token_count=p.token_count,
                base_start_char=p.base_start,
                overlap_token_count=p.overlap_token_count,
                sentence_count=sum(self._sentences_in(doc.text, u) for u in p.units),
                sentence_fragment=any(u.level in FRAGMENT_LEVELS for u in p.units),
                chunk_size=self.chunk_size,
            )
            for i, p in enumerate(packed)
        ]

    def _sentences_in(self, text: str, unit) -> int:
        """sentence_count: parçaya yeni giren tam cümle sayısı.

        Overlap olarak tekrar edilen cümleler sayılmaz (onlar önceki parçada sayıldı), böylece
        bütün parçaların toplamı belgenin cümle sayısına eşittir. Uzun cümlenin parçaları
        (sentence_fragment) 0 sayılır. Belge tek parçaya sığınca paketleyici cümle bölücüyü hiç
        çağırmadan tek "document" birimi döndürür; o durumda sayı aynı bölücüyle ayrıca hesaplanır.
        """
        if unit.level == "document":
            return len(self.sentence_split(text[unit.start:unit.end]))
        return 1 if unit.level == "sentence" else 0
