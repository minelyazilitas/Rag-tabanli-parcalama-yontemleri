"""C6 belge karar tablosu, karar günlüğü ve isteğe bağlı kaynak parçalarını üret."""

import argparse
import csv
import json
import time
from dataclasses import asdict
from pathlib import Path

from trchunk.chunking.adaptive import DEFAULT_COMPONENTS, DEFAULT_POLICY, AdaptiveChunker
from trchunk.config import add_config_args, config_from_args, load_config
from trchunk.data.dataset import load_documents
from trchunk.retrieval import Embedder
from trchunk.text.tokens import load_tokenizer, set_tokenizer


def main():
    parser = add_config_args(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--input", type=Path, default=Path("data/documents.jsonl"))
    parser.add_argument("--policy-config", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--output-dir", type=Path, default=Path("results/c6_selection"))
    parser.add_argument("--chunk-size-cap", type=int)
    parser.add_argument("--selections-only", action="store_true", help="Parça üretmeden yalnız kararları kaydet")
    parser.add_argument("--disable-component", action="append", default=[], choices=sorted(DEFAULT_COMPONENTS))
    args = parser.parse_args()
    if args.output_dir.exists():
        raise ValueError("Çıktı klasörü zaten var; kayıtları korumak için yeni bir --output-dir seçin")
    cfg = config_from_args(args)
    policy = load_config(args.policy_config)["c6"]
    model = cfg["embedding"]
    set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
    embedder = Embedder.from_config(cfg)
    started = time.perf_counter()
    try:
        chunker = AdaptiveChunker(
            policy=policy, chunk_size=args.chunk_size_cap, embedder=embedder,
            components={name: False for name in args.disable_component},
            similarity_threshold=cfg["features"]["similarity_threshold"], window_size=cfg["features"]["window_size"],
        )
        decisions, chunks, table = [], [], []
        for doc in load_documents(args.input):
            doc_started = time.perf_counter()
            if args.selections_only:
                decision = chunker.select(doc)
                doc_chunks = []
            else:
                doc_chunks, decision = chunker.chunk_with_decision(doc)
            row = asdict(decision)
            row["elapsed_seconds"] = time.perf_counter() - doc_started
            print(f"{doc.doc_id}: {decision.method}, {decision.chunk_size} token, {row['elapsed_seconds']:.2f} saniye", flush=True)
            decisions.append(row)
            table.append({
                **{key: value for key, value in row.items() if key not in ("features", "components")},
                **{f"component_{name}": enabled for name, enabled in row["components"].items()},
                **{key: row["features"][key] for key in (
                    "structural_density", "table_ratio", "topic_transition_density", "token_count", "sentence_count",
                )},
                "chunk_count": len(doc_chunks) if not args.selections_only else None,
            })
            chunks.extend(asdict(chunk) for chunk in doc_chunks)
        if not table:
            raise ValueError("Girdi en az bir belge içermeli")
        args.output_dir.mkdir(parents=True, exist_ok=False)
        with (args.output_dir / "selections.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=table[0].keys())
            writer.writeheader()
            writer.writerows(table)
        with (args.output_dir / "decisions.jsonl").open("w", encoding="utf-8") as handle:
            for row in decisions:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        if not args.selections_only:
            with (args.output_dir / "chunks.jsonl").open("w", encoding="utf-8") as handle:
                for chunk in chunks:
                    handle.write(json.dumps(chunk, ensure_ascii=False, allow_nan=False) + "\n")
        run = {
            "config": cfg, "policy": chunker.policy, "policy_sha256": chunker.policy_sha256,
            "input": str(args.input), "documents": len(table), "chunk_size_cap": chunker.chunk_size,
            "selections_only": args.selections_only, "elapsed_seconds": time.perf_counter() - started,
        }
        (args.output_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{len(table)} belge, {len(chunks)} parça: {args.output_dir}")
    finally:
        if embedder.cache is not None:
            embedder.cache.close()


if __name__ == "__main__":
    main()
