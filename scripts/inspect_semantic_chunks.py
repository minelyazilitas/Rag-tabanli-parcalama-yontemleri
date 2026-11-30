"""C4 sınırlarını ortak model ve tokenizer ile bir metin üzerinde incele."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from trchunk.chunking import get_chunker
from trchunk.config import add_config_args, config_from_args
from trchunk.core import Document
from trchunk.retrieval import Embedder
from trchunk.text.tokens import count_tokens, load_tokenizer, set_tokenizer


def main():
    parser = add_config_args(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("input", type=Path)
    parser.add_argument("--chunk-size", type=int)
    parser.add_argument("--min-chunk-size", type=int)
    parser.add_argument("--overlap", type=float)
    parser.add_argument("--threshold-mode", choices=("fixed", "percentile"), default="percentile")
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--window-size", type=int, default=1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cfg = config_from_args(args)
    with args.input.open(encoding="utf-8", newline="") as handle:
        doc = Document(args.input.stem, handle.read())
    model = cfg["embedding"]
    set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
    embedder = Embedder.from_config(cfg)
    try:
        chunker = get_chunker(
            "C4", embedder=embedder, count_tokens=count_tokens,
            chunk_size=cfg["chunking"]["chunk_size"] if args.chunk_size is None else args.chunk_size,
            min_chunk_size=args.min_chunk_size,
            overlap=cfg["chunking"]["overlap"] if args.overlap is None else args.overlap,
            threshold_mode=args.threshold_mode, threshold=args.threshold, window_size=args.window_size,
        )
        chunks = chunker.chunk(doc)
        output = {
            "doc_id": doc.doc_id, "model": model, "chunk_size": chunker.chunk_size,
            "min_chunk_size": chunker.min_chunk_size, "overlap": chunker.overlap,
            "threshold_mode": chunker.threshold_mode, "threshold": chunker.threshold,
            "window_size": chunker.window_size, "embedding_stats": asdict(embedder.last_stats),
            "chunks": [asdict(chunk) for chunk in chunks],
        }
        content = json.dumps(output, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(content, encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
        print(content, end="")
    finally:
        if embedder.cache is not None:
            embedder.cache.close()


if __name__ == "__main__":
    main()
