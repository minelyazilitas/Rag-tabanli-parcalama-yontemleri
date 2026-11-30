import re
import sys
import types

import pytest

from trchunk import text as text_pkg
from trchunk.config import load_config
from trchunk.text import count_tokens, get_tokenizer, set_tokenizer, token_offsets
from trchunk.text import tokens as tokens_mod


class FakeTokenizer:
    """Boşlukla ayıran sahte tokenizer; başa BGE-M3'teki gibi boş offset'li bir token koyar."""

    is_fast = True

    def __init__(self):
        self.calls = []

    def __call__(self, text, **kwargs):
        self.calls.append(kwargs)
        offsets = [(0, 0)] + [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        return {"offset_mapping": offsets}


@pytest.fixture
def fake_tokenizer():
    tok = FakeTokenizer()
    set_tokenizer(tok)
    yield tok
    set_tokenizer(None)


def test_count_tokens_bos_offsetleri_saymaz(fake_tokenizer):
    assert count_tokens("Madde 1 - Bu yönetmeliğin amacı") == 6
    assert token_offsets("İşçi ğüşıöç") == [(0, 4), (5, 11)]
    assert count_tokens("") == 0


def test_tokenizer_eski_tokenmap_ile_ayni_ayarlarla_cagrilir(fake_tokenizer):
    count_tokens("bir iki")
    assert fake_tokenizer.calls[-1]["add_special_tokens"] is False
    assert fake_tokenizer.calls[-1]["return_offsets_mapping"] is True
    assert fake_tokenizer.calls[-1]["truncation"] is False


def test_her_yerden_ayni_sayi(fake_tokenizer):
    metin = "Öğrenci işleri  daire başkanlığı\n\nMadde 2 - Kapsam."
    assert count_tokens(metin) == text_pkg.count_tokens(metin) == tokens_mod.count_tokens(metin)
    assert len({count_tokens(metin) for _ in range(5)}) == 1


def test_tokenizer_bir_kez_yuklenir(monkeypatch):
    """Gerçek yükleme yolu; transformers yerine sahte modül, model indirilmez."""
    loads = []

    class FakeAuto:
        @staticmethod
        def from_pretrained(model, revision=None):
            loads.append((model, revision))
            return FakeTokenizer()

    monkeypatch.setitem(sys.modules, "transformers", types.SimpleNamespace(AutoTokenizer=FakeAuto))
    set_tokenizer(None)
    try:
        for _ in range(3):
            count_tokens("bir iki üç")
        assert get_tokenizer() is get_tokenizer()
        cfg = load_config()["embedding"]
        assert loads == [(cfg["model"], cfg["revision"])]
    finally:
        set_tokenizer(None)


def test_yavas_tokenizer_reddedilir(monkeypatch):
    class Slow(FakeTokenizer):
        is_fast = False

    fake = types.SimpleNamespace(AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda m, revision=None: Slow()))
    monkeypatch.setitem(sys.modules, "transformers", fake)
    with pytest.raises(ValueError, match="hızlı"):
        tokens_mod.load_tokenizer("x")
