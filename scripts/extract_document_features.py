"""60 belge için C6 özellik tablosu üretir; retrieval/yanıt deneyi çalıştırmaz."""

import argparse
import csv
from pathlib import Path

from trchunk.chunking.features import extract_features
from trchunk.config import add_config_args, config_from_args
from trchunk.data.dataset import load_documents
from trchunk.retrieval import Embedder
from trchunk.text.tokens import load_tokenizer, set_tokenizer


def main():
    parser = add_config_args(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--input", type=Path, default=Path("data/documents.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("results/document_features.csv"))
    args = parser.parse_args()
    cfg = config_from_args(args)
    model = cfg["embedding"]
    set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
    embedder = Embedder.from_config(cfg)
    try:
        rows = [extract_features(
            doc, embedder=embedder,
            similarity_threshold=cfg["features"]["similarity_threshold"],
            window_size=cfg["features"]["window_size"],
        ) for doc in load_documents(args.input)]
        if not rows:
            raise ValueError("Girdi en az bir belge içermeli")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"{len(rows)} belgenin özellikleri: {args.output}")
    finally:
        if embedder.cache is not None:
            embedder.cache.close()


if __name__ == "__main__":
    main()
