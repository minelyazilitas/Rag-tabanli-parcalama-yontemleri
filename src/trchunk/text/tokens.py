"""Projenin tek token sayacı.

Chunk boyutları token cinsinden olduğu için herkes buradaki count_tokens'ı kullanır;
böylece "512 token" her yöntemde aynı anlama gelir. Sayım eski repodaki TokenMap ile
aynıdır: özel tokenlar (<s>, </s>) eklenmez, metinde karşılığı olmayan (boş offset'li)
tokenlar sayılmaz.

Tokenizer ilk çağrıda bir kez yüklenir (configs/base.yaml -> embedding.model/revision).
Testlerde veya farklı modelle çalışırken set_tokenizer() ile değiştirilebilir.
"""

from __future__ import annotations

from typing import Any

from trchunk.config import load_config

_tokenizer: Any = None


def load_tokenizer(model: str, revision: str | None = None) -> Any:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model, revision=revision)
    if not getattr(tokenizer, "is_fast", False):
        # return_offsets_mapping yalnızca hızlı (Rust) tokenizer'larda var
        raise ValueError(f"{model} için hızlı tokenizer bulunamadı; offset'ler hesaplanamıyor")
    return tokenizer


def get_tokenizer() -> Any:
    """Ortak tokenizer'ı döndürür; ilk çağrıda yükler, sonra aynı nesneyi verir."""
    global _tokenizer
    if _tokenizer is None:
        emb = load_config()["embedding"]
        _tokenizer = load_tokenizer(emb["model"], emb.get("revision"))
    return _tokenizer


def set_tokenizer(tokenizer: Any) -> None:
    """Ortak tokenizer'ı değiştirir. None verilirse bir sonraki çağrıda yeniden yüklenir."""
    global _tokenizer
    _tokenizer = tokenizer


def token_offsets(text: str) -> list[tuple[int, int]]:
    """Her tokenın metindeki (başlangıç, bitiş) karakter aralığı; boş aralıklar atılır."""
    if not text:
        return []
    enc = get_tokenizer()(text, add_special_tokens=False, return_offsets_mapping=True, truncation=False, verbose=False)
    return [(int(s), int(e)) for s, e in enc["offset_mapping"] if e > s]


def count_tokens(text: str) -> int:
    return len(token_offsets(text))
