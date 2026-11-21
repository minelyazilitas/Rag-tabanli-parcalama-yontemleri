"""Yerel doğrulama korpusunda C5 kaynak/token/madde sözleşmesini kontrol eder.

Embedding veya LLM çalıştırmaz; dışarıdan verilen yerel tokenizer kullanılır.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from trchunk.chunking import check_chunks, get_chunker
from trchunk.chunking.structure import get_embedding_text
from trchunk.core import Document
from trchunk.text.structure import parse_structure


def article_contexts(root, text, headings=()):
    if root.kind == "heading":
        headings = (*headings, text[root.start_char:root.content_end_char].strip())
    if root.kind == "article":
        yield root, headings
    for child in root.children:
        yield from article_contexts(child, text, headings)


def check_corpus(manifest, texts_dir, count_tokens, chunk_size=512, overlap=0.1):
    results = []
    for entry in manifest["documents"]:
        with (texts_dir / f"{entry['doc_id']}.txt").open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != entry["sha256"]:
            raise ValueError(f"{entry['doc_id']}: kaynak hash'i uyuşmuyor")
        doc = Document(entry["doc_id"], text)
        headers = tuple(entry.get("repeated_headers", ()))
        root = parse_structure(doc, repeated_headers=headers)
        articles = list(article_contexts(root, text))
        for include_heading in (False, True):
            chunker = get_chunker(
                "C5", count_tokens=count_tokens, chunk_size=chunk_size, overlap=overlap,
                include_heading_in_embedding=include_heading, repeated_headers=headers,
            )
            chunks = chunker.chunk(doc)
            check_chunks(doc, chunks)
            cursor = 0
            source_counts, embedding_counts = [], []
            for chunk in chunks:
                if chunk.start_char > cursor or chunk.end_char <= cursor:
                    raise AssertionError(f"{doc.doc_id}: metin kaybı veya ilerlemeyen overlap")
                cursor = chunk.end_char
                source_tokens = count_tokens(chunk.text)
                embedding_tokens = count_tokens(get_embedding_text(chunk))
                if source_tokens > chunk_size or embedding_tokens > chunk_size:
                    raise AssertionError(f"{doc.doc_id}: token sınırı aşıldı")
                if source_tokens != chunk.metadata["token_count"] or embedding_tokens != chunk.metadata["embedding_token_count"]:
                    raise AssertionError(f"{doc.doc_id}: token metadata'sı uyuşmuyor")
                source_counts.append(source_tokens)
                embedding_counts.append(embedding_tokens)
            if cursor != len(text):
                raise AssertionError(f"{doc.doc_id}: belgenin sonu kapsanmıyor")
            protected = 0
            for article, headings in articles:
                source = text[article.start_char:article.end_char]
                embedding = "\n".join(headings) + "\n\n" + source if include_heading and headings else source
                if count_tokens(source) > chunk_size or count_tokens(embedding) > chunk_size:
                    continue
                protected += 1
                if not any(c.start_char <= article.start_char and article.end_char <= c.end_char for c in chunks):
                    raise AssertionError(f"{doc.doc_id}: sığan madde parçalandı")
                if any(article.start_char < boundary < article.end_char for c in chunks for boundary in (c.start_char, c.end_char)):
                    raise AssertionError(f"{doc.doc_id}: chunk sınırı sığan maddenin içinde")
            results.append({
                "doc_id": doc.doc_id, "chunk_size": chunk_size, "overlap": overlap,
                "include_heading_in_embedding": include_heading, "chunks": len(chunks),
                "max_source_tokens": max(source_counts, default=0),
                "max_embedding_tokens": max(embedding_counts, default=0),
                "protected_articles": protected, "status": "passed",
            })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("texts_dir", type=Path)
    parser.add_argument("--tokenizer", required=True, help="Önbellekteki tokenizer adı veya yerel snapshot yolu")
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--overlap", type=float, default=0.1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)

    def count_tokens(text):
        return len(tokenizer(text, add_special_tokens=False, truncation=False, verbose=False)["input_ids"])

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    results = check_corpus(manifest, args.texts_dir, count_tokens, args.chunk_size, args.overlap)
    output = json.dumps(results, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
