"""FAISS retrieval'ı bir veri bölümünde (train/validation) C1-C3 ile hızlıca ölçer.

Koşucu (#20) gelene kadar ChunkIndex'in uçtan uca çalıştığını ve sayıların makul olduğunu
görmek içindir; nihai deney değildir.

- Yalnız seçilen bölümün belgeleri parçalanıp indekslenir ve yalnız o belgelerin soruları sorulur
  (bölümler belge bazlıdır, data/splits.json). "korpus" kapsamı = bölümdeki bütün belgeler,
  "belge" kapsamı = yalnız sorunun belgesi (doc_id filtresi).
- Test bölümü nihai değerlendirmeye (#47) ayrılmıştır; --allow-test olmadan çalışmaz.
- Parça boyutunu sayan ortak tokenizer, embedding ile aynı model/revizyondan yüklenir
  (--config/--set ile model değişirse ikisi birlikte değişir; #136).

Örnek:
    python scripts/retrieval_check.py --split validation
    python scripts/retrieval_check.py --split train --methods C1 C3 --chunk-size 256
"""

import argparse
import json
from pathlib import Path

from trchunk.chunking import get_chunker
from trchunk.config import PROJECT_ROOT, add_config_args, config_from_args
from trchunk.data.dataset import load_documents, load_questions
from trchunk.evaluation.retrieval import retrieval_metrics, summarize_retrieval
from trchunk.retrieval import ChunkIndex, Embedder
from trchunk.text.tokens import load_tokenizer, set_tokenizer


def main():
    parser = add_config_args(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter))
    parser.add_argument("--split", choices=("train", "validation", "test"), default="validation")
    parser.add_argument("--allow-test", action="store_true", help="test bölümünü kullanmaya açıkça izin ver (#47)")
    parser.add_argument("--methods", nargs="+", default=["C1", "C2", "C3"])
    parser.add_argument("--chunk-size", type=int)
    parser.add_argument("--overlap", type=float)
    parser.add_argument("--k", type=int, nargs="+", default=[3, 5, 10])
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data",
                        help="documents.jsonl, questions.jsonl ve splits.json klasörü")
    args = parser.parse_args()
    if args.split == "test" and not args.allow_test:
        parser.error("test bölümü nihai değerlendirmeye (#47) ayrılmış; bilerek kullanılacaksa --allow-test")

    cfg = config_from_args(args)
    size = cfg["chunking"]["chunk_size"] if args.chunk_size is None else args.chunk_size
    overlap = cfg["chunking"]["overlap"] if args.overlap is None else args.overlap
    data = args.data_dir
    split_docs = set(json.loads((data / "splits.json").read_text(encoding="utf-8"))[args.split])
    docs = {d.doc_id: d for d in load_documents(data / "documents.jsonl") if d.doc_id in split_docs}
    questions = [q for q in load_questions(data / "questions.jsonl") if q["doc_id"] in docs]
    if len(docs) != len(split_docs):
        raise SystemExit(f"splits.json'daki {len(split_docs)} belgeden yalnız {len(docs)} tanesi documents.jsonl'da")
    # Parçalayıcıların ortak sayacı embedding modeliyle aynı tokenizer'ı kullanmalı; yoksa base.yaml'dakini yükler
    model = cfg["embedding"]
    set_tokenizer(load_tokenizer(model["model"], model.get("revision")))
    embedder = Embedder.from_config(cfg)
    print(f"model={model['model']} revizyon={model.get('revision')} (embedding ve tokenizer)")
    texts = [q["question"] for q in questions]
    print(f"bölüm={args.split} belge={len(docs)} soru={len(questions)} chunk_size={size} overlap={overlap}")

    for method in args.methods:
        chunks = [c for d in docs.values() for c in get_chunker(method, chunk_size=size, overlap=overlap).chunk(d)]
        index = ChunkIndex.build(chunks, embedder)
        ranked = {
            "korpus": index.search_many(texts, k=max(10, *args.k)),
            "belge": [index.search(t, k=max(10, *args.k), doc_id=q["doc_id"]) for t, q in zip(texts, questions)],
        }
        s = index.stats
        print(f"\n{method}: {s.n_chunks} parça, embedding {s.embed_seconds:.1f} sn "
              f"(hesaplanan {s.embedded_computed}, önbellek {s.embedded_from_cache}), indeks {s.index_bytes / 1e6:.2f} MB")
        for scope, hits in ranked.items():
            cells = []
            for k in args.k:
                rows = [retrieval_metrics(q, [h.chunk for h in r], document=docs[q["doc_id"]], corpus_chunks=chunks, k=k)
                        for q, r in zip(questions, hits)]
                summary = summarize_retrieval(rows)
                cells.append(f"R@{k}={summary['means'][f'evidence_recall_at_{k}']:.3f}")
            evaluated = summary["metric_counts"][f"evidence_recall_at_{args.k[-1]}"]
            print(f"  {scope:6s} " + "  ".join(cells) + f"  MRR@10={summary['means']['mrr_at_10']:.3f}"
                  f"  (ölçülen soru {evaluated}, dışlanan {dict(summary['exclusions'])})")


if __name__ == "__main__":
    main()
