"""Kanıt metninin belgedeki özgün karakter konumlarını bulur."""

import argparse
import json
import sys
from pathlib import Path

from trchunk.data.dataset import load_documents
from trchunk.data.spans import find_spans


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="JSON çıktısı: tek eşleşmede nesne, birden çok eşleşmede liste, eşleşme yoksa []. Bitiş indeksi hariçtir.",
    )
    parser.add_argument("doc_id", help="Manifestteki belge kimliği")
    parser.add_argument("evidence", help="Aranacak kanıt metni")
    parser.add_argument("--documents", type=Path, default=Path("data/documents.jsonl"), help="Belge manifesti (varsayılan: %(default)s)")
    args = parser.parse_args()

    if not args.evidence.strip():
        parser.error("Kanıt metni boş olamaz.")
    try:
        documents = load_documents(args.documents)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(f"Belge manifesti okunamadı ({args.documents}): {exc}")

    documents_by_id = {}
    for document in documents:
        if not isinstance(document.doc_id, str) or not document.doc_id.strip():
            parser.error(f"Geçersiz belge kimliği: {document.doc_id!r}")
        if document.doc_id in documents_by_id:
            parser.error(f"Yinelenen belge kimliği: {document.doc_id!r}")
        documents_by_id[document.doc_id] = document

    document = documents_by_id.get(args.doc_id)
    if document is None:
        parser.error(f"Belge kimliği bulunamadı: {args.doc_id!r}")

    spans = find_spans(document.text, args.evidence)
    print(json.dumps(spans[0] if len(spans) == 1 else spans))
    if not spans:
        print("Kanıt metni belgede bulunamadı.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
