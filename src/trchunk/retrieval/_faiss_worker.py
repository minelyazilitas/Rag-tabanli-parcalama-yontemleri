"""Yalnız FAISS yükleyen yardımcı süreç; stdin/stdout üzerinden NumPy dizileri alır."""

import io
import sys

import numpy as np


def main() -> None:
    import faiss

    faiss.omp_set_num_threads(1)
    with np.load(io.BytesIO(sys.stdin.buffer.read()), allow_pickle=False) as request:
        operation = sys.argv[1]
        if operation == "build":
            vectors = request["vectors"]
            index = faiss.IndexFlatIP(vectors.shape[1])
            index.add(vectors)
            result = {"raw": faiss.serialize_index(index)}
        else:
            index = faiss.deserialize_index(request["raw"])
            if operation == "search":
                params = None
                if "ids" in request:
                    # Dizi arama bitene kadar canlı kalmalı (IDSelectorBatch referans tutar).
                    ids = request["ids"]
                    params = faiss.SearchParameters(sel=faiss.IDSelectorBatch(ids))
                scores, indices = index.search(request["vectors"], int(request["limit"]), params=params)
                result = {"scores": scores, "indices": indices}
            elif operation == "reconstruct":
                result = {"vectors": index.reconstruct_n(0, index.ntotal)}
            else:
                raise ValueError(f"Bilinmeyen FAISS işlemi: {operation}")
    output = io.BytesIO()
    np.savez(output, **result)
    sys.stdout.buffer.write(output.getvalue())


if __name__ == "__main__":
    main()
