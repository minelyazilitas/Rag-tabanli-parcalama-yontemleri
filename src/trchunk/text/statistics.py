"""Belge istatistikleri ve C6 için ortak, kaynak metni değiştirmeyen ölçümler."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Sequence

from trchunk.core import Document
from trchunk.text.sentences import split_sentences
from trchunk.text.structure import parse_structure
from trchunk.text.tokens import count_tokens as shared_count_tokens

BLOCK_KINDS = ("heading", "article", "clause", "subclause", "list_item", "paragraph", "table")
_PARAGRAPH_SEPARATOR = re.compile(r"\n\s*\n")
_NUMERIC_HEADING = re.compile(r"\d+(?:[.,]\d+)+\.?")
_NUMBERED_LIST = re.compile(r"(?:\(\d+\)|\d+[.)])(?:\s|$)")
_TABLE_CAPTION = re.compile(
    r"^[ \t]*(?:tablo|çizelge|table)[ \t]+\d+[A-Z]?(?:[.:][ \t]*|[ \t]+|$)[^\n]*", re.I | re.M
)


def paragraph_spans(text: str) -> tuple[tuple[int, int], ...]:
    """Boş satırlarla ayrılan, boş olmayan paragrafların kaynak aralıkları."""
    spans = []
    start = 0
    for match in _PARAGRAPH_SEPARATOR.finditer(text):
        if text[start:match.start()].strip():
            spans.append((start, match.start()))
        start = match.end()
    if text[start:].strip():
        spans.append((start, len(text)))
    return tuple(spans)


def document_statistics(
    doc: Document,
    *,
    count_tokens: Callable[[str], int] = shared_count_tokens,
    sentence_spans: Sequence[tuple[int, int]] | None = None,
) -> dict[str, str | int | float | bool]:
    """Yapıyı bir kez ayrıştırıp betik ve C6'nın ortak temel özelliklerini döndür.

    Uzunluk ortalamaları boşlukla ayrılan kelime cinsindendir. Yoğunluklar
    ilgili blok sayısı / tüm kaynak bloklarıdır. Tablo oranı, ayırıcı
    boşluklar hariç tablo karakterlerinin bütün belgeye oranıdır; PDF tablo
    adedi değildir. sentence_spans ortak bölücüden önceden alınabilir.
    """
    text = doc.text
    blocks = list(parse_structure(doc).iter_blocks())
    counts = Counter(block.kind for block in blocks)
    sentences = (split_sentences(text) if sentence_spans is None else sentence_spans) if text.strip() else ()
    n_sentences = len(sentences)
    n_paragraphs = len(paragraph_spans(text))
    words = len(text.split())
    tokens = count_tokens(text) if text.strip() else 0
    if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
        raise ValueError("count_tokens negatif olmayan bir tam sayı döndürmeli")
    numeric_headings = sum(
        block.kind == "heading" and bool(_NUMERIC_HEADING.fullmatch(block.label.strip())) for block in blocks
    )
    captions = len(_TABLE_CAPTION.findall(text))
    n_blocks = len(blocks)
    numbered_lists = counts["clause"] + sum(
        block.kind == "list_item" and bool(_NUMBERED_LIST.match(block.label)) for block in blocks
    )
    structural = sum(counts[kind] for kind in ("heading", "article", "clause", "subclause", "list_item"))
    content_chars = sum(not char.isspace() for char in text)
    table_chars = sum(
        sum(not char.isspace() for char in text[block.start_char:block.content_end_char])
        for block in blocks if block.kind == "table"
    )
    stats = {
        "doc_id": doc.doc_id, "category": doc.category,
        "char_count": len(text), "token_count": tokens,
        "paragraph_count": n_paragraphs, "sentence_count": n_sentences,
        "average_sentence_length": words / n_sentences if n_sentences else 0.0,
        "has_table": counts["table"] > 0 or captions > 0,
        "numeric_heading_count": numeric_headings,
        "table_caption_count": captions, "has_table_caption": captions > 0,
        **{kind: counts[kind] for kind in BLOCK_KINDS},
        "word_count": words, "block_count": n_blocks,
        "average_paragraph_length": words / n_paragraphs if n_paragraphs else 0.0,
        "numbered_list_count": numbered_lists,
        "heading_density": counts["heading"] / n_blocks if n_blocks else 0.0,
        "article_density": counts["article"] / n_blocks if n_blocks else 0.0,
        "numbered_list_density": numbered_lists / n_blocks if n_blocks else 0.0,
        "structural_density": structural / n_blocks if n_blocks else 0.0,
        "table_ratio": table_chars / content_chars if content_chars else 0.0,
    }
    return stats
