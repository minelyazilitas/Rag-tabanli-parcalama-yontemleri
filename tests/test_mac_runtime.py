"""Sahte embedding testlerinin yakalayamadığı macOS OpenMP çakışması."""

import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "darwin", reason="Mac wheel'lerinin OpenMP kopyaları için regresyon")
def test_torch_hesabindan_sonra_faiss_arama_ve_disk_turu(tmp_path):
    pytest.importorskip("torch")
    code = r'''
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch

from trchunk.core import Chunk
from trchunk.retrieval import ChunkIndex

# OpenMP'yi gerçekten başlat: yalnız import etmek çökmeyi tetiklemeyebilir.
torch.set_num_threads(2)
x = torch.arange(4096, dtype=torch.float32).reshape(64, 64)
assert torch.isfinite(x @ x.T).all()
rng = np.random.default_rng(491)
vectors = rng.normal(size=(80, 32)).astype('float32')
queries = rng.normal(size=(25, 32)).astype('float32')
chunks = [Chunk(doc_id=str(i % 2), chunk_id=str(i), text='metin', start_char=0, end_char=5) for i in range(80)]
index = ChunkIndex(chunks, vectors)
path = Path(sys.argv[1]) / 'İndeks'
index.save(path)
loaded = ChunkIndex.load(path)
expected = queries @ vectors.T

def check(doc_id):
    candidates = np.arange(80) if doc_id is None else np.arange(int(doc_id), 80, 2)
    for source in (index, loaded):
        hits = source.search_vectors(queries, 10, doc_id=doc_id)
        for i, row in enumerate(hits):
            order = candidates[np.lexsort((candidates, -expected[i, candidates]))[:10]]
            assert [int(h.chunk.chunk_id) for h in row] == order.tolist()
            np.testing.assert_allclose([h.score for h in row], expected[i, order], rtol=1e-5, atol=1e-5)

with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(check, (None, '0', '1')))
assert 'faiss' not in sys.modules
print('Torch + FAISS: arama, belge filtresi, paralel çağrı ve disk turu başarılı')
'''
    result = subprocess.run([sys.executable, "-X", "faulthandler", "-c", code, str(tmp_path)],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "disk turu başarılı" in result.stdout
