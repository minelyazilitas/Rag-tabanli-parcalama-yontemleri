import sys
import types

import pytest

from trchunk.config import load_config
from trchunk.retrieval.device import pick_device


def fake_torch(cuda=False, mps=None):
    backends = types.SimpleNamespace()
    if mps is not None:
        backends.mps = types.SimpleNamespace(is_available=lambda: mps)
    return types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: cuda), backends=backends)


@pytest.mark.parametrize(
    ("torch_mod", "expected"),
    [
        (fake_torch(cuda=True, mps=True), "cuda"),
        (fake_torch(cuda=False, mps=True), "mps"),
        (fake_torch(cuda=False, mps=False), "cpu"),
        (fake_torch(cuda=False), "cpu"),  # eski torch: backends.mps hiç yok
    ],
)
def test_auto_cihaz_secimi(monkeypatch, torch_mod, expected):
    monkeypatch.setitem(sys.modules, "torch", torch_mod)
    assert pick_device("auto") == expected
    assert pick_device(None) == expected


def test_torch_yoksa_cpu(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", None)  # import torch -> ImportError
    assert pick_device() == "cpu"


def test_elle_verilen_cihaz_aynen_doner(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", fake_torch(cuda=True))
    assert pick_device("cpu") == "cpu"
    assert pick_device("cuda:1") == "cuda:1"


def test_bilinmeyen_cihaz_hata_verir():
    with pytest.raises(ValueError, match="Bilinmeyen cihaz"):
        pick_device("gpu")


def test_ayar_dosyasinda_embedding_ayarlari_var():
    emb = load_config()["embedding"]
    assert emb["device"] == "auto"
    assert emb["batch_size"] > 0
    assert emb["query_prefix"] == "" and emb["passage_prefix"] == ""
