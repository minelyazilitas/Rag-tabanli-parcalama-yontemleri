# Örnek yöntem: belgenin tamamını tek parça yapar.
# Gerçek deneylerde kullanılmaz; arayüzü ve deney hattını denemek için var.

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.registry import register
from trchunk.core import Chunk, Document


@register("dummy")
class DummyChunker(BaseChunker):
    def chunk(self, doc: Document) -> list[Chunk]:
        if not doc.text:
            return []
        return [self.make_chunk(doc, 0, 0, len(doc.text))]
