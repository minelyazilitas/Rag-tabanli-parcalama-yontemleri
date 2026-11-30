import re

import pytest

from trchunk.chunking import get_chunker
from trchunk.core import Document
from trchunk.text.sentences import split_sentences


def word_offsets(text):
    return [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def word_count(text):
    return len(word_offsets(text))


def make_chunker(method, overlap=0.0):
    kwargs = {"count_tokens": word_count}
    if method == "C1":
        kwargs["token_offsets"] = word_offsets
    return get_chunker(
        method, chunk_size=10, overlap=overlap, **kwargs
    )


def make_doc(text):
    return Document(doc_id="test", text=text, category="duz")


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
@pytest.mark.parametrize("overlap", [0.0, 0.2])
def test_chunk_offsets_and_overlap(method, overlap):
    text = "\n\n".join(
        f"Öğrenci{i} geldi." for i in range(20)
    )
    chunks = make_chunker(method, overlap).chunk(make_doc(text))

    assert len(chunks) > 1
    for chunk in chunks:
        assert text[chunk.start_char:chunk.end_char] == chunk.text
        assert word_count(chunk.text) <= 10

    for a, b in zip(chunks, chunks[1:]):
        if overlap == 0:
            assert a.end_char == b.start_char
        else:
            assert b.start_char < a.end_char
            assert word_count(text[b.start_char:a.end_char]) == 2


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
@pytest.mark.parametrize("text", ["", " \n\t "])
def test_empty_document(method, text):
    assert make_chunker(method).chunk(make_doc(text)) == []


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
def test_single_sentence(method):
    text = "Öğrenci bugün okula geldi."
    chunks = make_chunker(method).chunk(make_doc(text))
    assert len(chunks) == 1
    assert chunks[0].text == text


@pytest.mark.parametrize("method", ["C1", "C2", "C3"])
def test_long_sentence(method):
    text = " ".join(["Kelime"] * 50) + "."
    chunks = make_chunker(method).chunk(make_doc(text))

    assert len(chunks) > 1
    assert "".join(c.text for c in chunks) == text
    assert all(word_count(c.text) <= 10 for c in chunks)
    for c in chunks:
        assert text[c.start_char:c.end_char] == c.text


@pytest.mark.parametrize("overlap", [0.0, 0.2])
def test_c3_sentence_boundaries(overlap):
    text = " ".join(f"Öğrenci{i} geldi." for i in range(20))
    chunks = make_chunker("C3", overlap).chunk(make_doc(text))
    bounds = {s for s, _ in split_sentences(text)} | {len(text)}

    for c in chunks:
        assert c.start_char in bounds
        assert c.end_char in bounds
        assert not c.metadata["sentence_fragment"]
