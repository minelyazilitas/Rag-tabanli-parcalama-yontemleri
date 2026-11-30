"""YAML ayarlarını okur; komut satırından --set anahtar=değer ile ezmeye izin verir.

Örnek:
    cfg = load_config(overrides=["chunking.chunk_size=256", "retrieval.top_k=10"])

Komut satırı betiklerinde:
    parser = argparse.ArgumentParser()
    add_config_args(parser)
    cfg = config_from_args(parser.parse_args())
"""

from __future__ import annotations

import argparse
import copy
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

# src/trchunk/config.py -> repo kökü
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "base.yaml"


def load_config(path: str | Path | None = None, overrides: Iterable[str] = ()) -> dict[str, Any]:
    """Ayar dosyasını okur ve "a.b=değer" biçimindeki ezmeleri uygular."""
    path = Path(path) if path is not None else DEFAULT_CONFIG
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    if not isinstance(cfg, dict):
        raise ValueError(f"{path}: ayar dosyası bir sözlük olmalı")
    return apply_overrides(cfg, overrides)


def parse_override(item: str) -> tuple[list[str], Any]:
    """"chunking.chunk_size=256" -> (["chunking", "chunk_size"], 256). Değer YAML olarak okunur."""
    key, sep, raw = item.partition("=")
    keys = key.strip().split(".")
    if not sep or not all(k.strip() for k in keys):
        raise ValueError(f"Geçersiz ayar ezme: {item!r} (beklenen biçim: bolum.anahtar=deger)")
    return [k.strip() for k in keys], yaml.safe_load(raw)


def apply_overrides(cfg: dict[str, Any], overrides: Iterable[str]) -> dict[str, Any]:
    """Ezmeleri kopya üzerinde uygular. Olmayan anahtar hata verir; yazım hatası sessizce kaybolmasın."""
    cfg = copy.deepcopy(cfg)
    for item in overrides:
        keys, value = parse_override(item)
        node = cfg
        for depth, k in enumerate(keys[:-1]):
            if not isinstance(node.get(k), dict):
                raise KeyError(f"Bilinmeyen ayar bölümü: {'.'.join(keys[:depth + 1])} ({item!r})")
            node = node[k]
        last = keys[-1]
        if last not in node:
            raise KeyError(f"Bilinmeyen ayar: {'.'.join(keys)}. Mevcut: {', '.join(sorted(node))}")
        if isinstance(node[last], dict):
            raise KeyError(f"{'.'.join(keys)} bir bölüm; içindeki tek bir anahtarı ezin")
        node[last] = value
    return cfg


def add_config_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Ayar dosyası (varsayılan: configs/base.yaml)")
    parser.add_argument(
        "--set", dest="overrides", action="append", default=[], metavar="ANAHTAR=DEGER",
        help="Ayar ezme, birden çok kez verilebilir. Ör: --set chunking.chunk_size=256",
    )
    return parser


def config_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return load_config(args.config, args.overrides)
