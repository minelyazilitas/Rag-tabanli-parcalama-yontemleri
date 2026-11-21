"""UTF-8 metnin yapı ağacını kaynak konumlarıyla JSON olarak gösterir."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from trchunk.core import Document
from trchunk.text.structure import parse_structure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text_file", type=Path, help="Temizlenmiş UTF-8 belge")
    parser.add_argument("--repeated-header", action="append", default=[], help="PDF üstbilgisi; tekrarları bölüm açmaz")
    args = parser.parse_args()
    # Windows CRLF karakterlerini dönüştürmek kaynak konumlarını kaydırır.
    with args.text_file.open(encoding="utf-8", newline="") as handle:
        text = handle.read()
    root = parse_structure(Document(doc_id=args.text_file.stem, text=text), repeated_headers=tuple(args.repeated_header))
    # Windows'ta yönlendirilmiş stdout yerel ANSI kodlamasıyla açılabilir.
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(asdict(root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
