# Bütün parçalama yöntemlerinin uyduğu ortak arayüz.
# Deney koşucusu ve metrikler hangi yöntemin çalıştığına bakmadan sadece chunk(doc) çağırır.

from abc import ABC, abstractmethod

from trchunk.core import Chunk, Document


class BaseChunker(ABC):
    name = "base"

    def __init__(self, chunk_size=512, overlap=0.1):
        if chunk_size <= 0:
            raise ValueError("chunk_size pozitif olmalı")
        if not 0 <= overlap < 1:
            raise ValueError("overlap 0 ile 1 arasında olmalı (örnek: 0.1 = %10)")
        self.chunk_size = chunk_size  # token cinsinden
        self.overlap = overlap  # chunk_size'ın oranı olarak

    @property
    def overlap_tokens(self) -> int:
        """Overlap'in token karşılığı (aşağı yuvarlanır). C1 ve C2 aynı hesabı kullanır."""
        return int(self.chunk_size * self.overlap)

    @abstractmethod
    def chunk(self, doc: Document) -> list[Chunk]:
        """Belgeyi parçalara böler. Parçalar metindeki sıraya göre dönmeli."""

    def make_chunk(self, doc: Document, index: int, start: int, end: int, **metadata) -> Chunk:
        # Metni konumdan kesiyoruz, böylece text ile konumlar hiçbir zaman ayrışmaz.
        return Chunk(
            doc_id=doc.doc_id,
            chunk_id=f"{doc.doc_id}_{self.name}_{index:04d}",
            text=doc.text[start:end],
            start_char=start,
            end_char=end,
            metadata={"method": self.name, **metadata},
        )


def check_chunks(doc: Document, chunks: list[Chunk]) -> None:
    """Her yöntemin testlerinde kullanılabilecek ortak kontrol."""
    previous_start = -1
    seen_ids = set()
    for c in chunks:
        if c.doc_id != doc.doc_id:
            raise AssertionError(f"{c.chunk_id} başka bir belgeye ait: {c.doc_id}")
        if c.end_char > len(doc.text):
            raise AssertionError(f"{c.chunk_id} belgenin sonunu aşıyor")
        if doc.text[c.start_char:c.end_char] != c.text:
            raise AssertionError(f"{c.chunk_id} metni konumlarıyla uyuşmuyor")
        if c.start_char < previous_start:
            raise AssertionError(f"{c.chunk_id} sırasız döndü")
        if c.chunk_id in seen_ids:
            raise AssertionError(f"{c.chunk_id} iki kez kullanılmış")
        previous_start = c.start_char
        seen_ids.add(c.chunk_id)
