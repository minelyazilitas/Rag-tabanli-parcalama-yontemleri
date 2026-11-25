"""Bir metindeki aday cümle sınırlarını ortak embedding modeliyle incele."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from trchunk.config import add_config_args, config_from_args
from trchunk.core import Document
from trchunk.retrieval import Embedder
from trchunk.text.similarity import sentence_similarities


def main():
    parser = add_config_args(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("input", type=Path)
    parser.add_argument("--window-size", type=int, default=1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    # CRLF dahil kaynak ofsetleri korunur.
    with args.input.open(encoding="utf-8", newline="") as handle:
        doc = Document(args.input.stem, handle.read())
    cfg = config_from_args(args)
    embedder = Embedder.from_config(cfg)
    try:
        profile = sentence_similarities(doc, embedder, window_size=args.window_size)
        output = {
            "model": embedder.model_name, "revision": embedder.revision,
            "max_seq_length": embedder.max_seq_length,
            "passage_prefix": embedder.passage_prefix,
            **asdict(profile), "embedding_stats": asdict(embedder.last_stats),
        }
        for boundary, row in zip(profile.boundaries, output["boundaries"]):
            row["boundary_char"] = boundary.boundary_char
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
