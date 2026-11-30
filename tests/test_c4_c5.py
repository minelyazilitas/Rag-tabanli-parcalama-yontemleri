"""C4 ve C5 ortak birim testleri."""

import numpy as np
import pytest

from trchunk.chunking import get_chunker
from trchunk.core import Document


def count_words(text):
    return len(text.split())


class FakeEmbedder:
    def embed_passages(self, texts):
        return np.array([[1.0, 0.0] for _ in texts])


def make_chunker(method):
    kwargs = {
        "chunk_size": 12,
        "overlap": 0,
        "count_tokens": count_words,
    }
    if method == "C4":
        kwargs["embedder"] = FakeEmbedder()
        kwargs["min_chunk_size"] = 3
    return get_chunker(method, **kwargs)


@pytest.mark.parametrize("method", ["C4", "C5"])
def test_chunk_offsets(method):
    doc = Document(
        "offset",
        "Birinci cümle burada. İkinci cümle burada. " * 10,
    )
    chunks = make_chunker(method).chunk(doc)
    assert chunks
    for chunk in chunks:
        assert doc.text[chunk.start_char:chunk.end_char] == chunk.text
    assert "".join(chunk.text for chunk in chunks) == doc.text


class SemanticFakeEmbedder:
    def embed_passages(self, texts):
        return np.array([
            [1.0, 0.0] if "Elma" in text else [0.0, 1.0]
            for text in texts
        ])


def test_c4_size_limits():
    doc = Document(
        "size",
        "Elma kırmızı. Araba yolda gidiyor. "
        "Araba hızlı ilerliyor. Araba durakta bekliyor.",
    )

    def run(minimum):
        return get_chunker(
            "C4",
            chunk_size=12,
            overlap=0,
            count_tokens=count_words,
            embedder=SemanticFakeEmbedder(),
            min_chunk_size=minimum,
            threshold_mode="fixed",
            threshold=0.5,
            window_size=1,
        ).chunk(doc)

    small = run(1)
    repaired = run(3)

    assert len(small) == 2
    assert count_words(small[0].text) == 2
    assert len(repaired) == 1

    for chunk in repaired:
        assert 3 <= count_words(chunk.text) <= 12

    assert "".join(c.text for c in repaired) == doc.text


def test_c5_article_integrity():
    text = (
        "MADDE 1- Amaç\n"
        "(1) İlk fıkra.\n"
        "(2) İkinci fıkra.\n\n"
        "MADDE 2- Kapsam\n"
        "(1) Üçüncü fıkra.\n"
        "(2) Dördüncü fıkra."
    )
    doc = Document("regulation", text)
    chunks = make_chunker("C5").chunk(doc)
    assert any(
        "İlk fıkra." in c.text and "İkinci fıkra." in c.text
        for c in chunks
    )
    assert any(
        "Üçüncü fıkra." in c.text and "Dördüncü fıkra." in c.text
        for c in chunks
    )


@pytest.mark.parametrize("method", ["C4", "C5"])
@pytest.mark.parametrize("text", ["", " \n\t "])
def test_empty_document(method, text):
    assert make_chunker(method).chunk(Document("empty", text)) == []


@pytest.mark.parametrize("method", ["C4", "C5"])
def test_document_without_heading(method):
    doc = Document("plain", "Bu normal bir metindir. " * 8)
    chunks = make_chunker(method).chunk(doc)
    assert chunks
    assert "".join(c.text for c in chunks) == doc.text
    if method == "C5":
        assert all(not c.metadata["heading_path"] for c in chunks)


def test_c4_max_size_limit():
    doc = Document("max_size", "Bir iki üç dört. " * 9)
    chunks = make_chunker("C4").chunk(doc)

    assert count_words(doc.text) == 36
    assert len(chunks) > 1

    for chunk in chunks:
        assert 3 <= count_words(chunk.text) <= 12

    assert "".join(c.text for c in chunks) == doc.text
