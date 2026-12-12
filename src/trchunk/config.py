"""YAML ayarlarını okur; komut satırından --set anahtar=değer ile ezmeye izin verir.

Örnek:
    cfg = load_config(overrides=["chunking.chunk_size=256", "retrieval.top_k=10"])

Bir ayar dosyası başka bir dosyayı devralabilir; yalnız farklı olan değerleri yazar:

    # configs/c1.yaml
    inherit: base.yaml        # bu dosyanın klasörüne göre
    method:
      name: C1

Devralınan dosyada olmayan anahtar hata verir (yazım hatası sessizce kaybolmasın); tek istisna
devralınan dosyada boş sözlük olarak açık bırakılmış bölümlerdir (ör. method.params).

Komut satırı betiklerinde:
    parser = argparse.ArgumentParser()
    add_config_args(parser)
    cfg = config_from_args(parser.parse_args())
"""

from __future__ import annotations

import argparse
import copy
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

# src/trchunk/config.py -> repo kökü
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "base.yaml"
SELECTED_CONFIG = PROJECT_ROOT / "configs" / "selected.yaml"  # python -m trchunk.sweep yazar


def load_config(path: str | Path | None = None, overrides: Iterable[str] = ()) -> dict[str, Any]:
    """Ayar dosyasını (devraldıklarıyla birlikte) okur ve "a.b=değer" biçimindeki ezmeleri uygular."""
    path = Path(path) if path is not None else DEFAULT_CONFIG
    return apply_overrides(_read(path, ()), overrides)


def _read(path: Path, chain: tuple[Path, ...]) -> dict[str, Any]:
    path = path.resolve()
    if path in chain:
        raise ValueError(f"Döngüsel inherit: {' -> '.join(str(p) for p in (*chain, path))}")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    if not isinstance(cfg, dict):
        raise ValueError(f"{path}: ayar dosyası bir sözlük olmalı")
    parent = cfg.pop("inherit", None)
    if parent is None:
        return cfg
    return _merge(_read(path.parent / parent, (*chain, path)), cfg, str(path))


def _merge(base: dict[str, Any], child: dict[str, Any], where: str, prefix: str = "") -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in child.items():
        name = f"{prefix}{key}"
        if key not in out:
            raise KeyError(f"{where}: devralınan ayarlarda olmayan anahtar: {name}. Mevcut: {', '.join(sorted(out))}")
        if isinstance(out[key], dict) and out[key] and isinstance(value, dict):
            out[key] = _merge(out[key], value, where, f"{name}.")
        elif isinstance(out[key], dict) and out[key]:
            raise KeyError(f"{where}: {name} bir bölüm; içindeki anahtarları yazın")
        else:
            out[key] = copy.deepcopy(value)
    return out


def parse_override(item: str) -> tuple[list[str], Any]:
    """"chunking.chunk_size=256" -> (["chunking", "chunk_size"], 256). Değer YAML olarak okunur."""
    key, sep, raw = item.partition("=")
    keys = key.strip().split(".")
    if not sep or not all(k.strip() for k in keys):
        raise ValueError(f"Geçersiz ayar ezme: {item!r} (beklenen biçim: bolum.anahtar=deger)")
    return [k.strip() for k in keys], yaml.safe_load(raw)


def apply_overrides(cfg: dict[str, Any], overrides: Iterable[str]) -> dict[str, Any]:
    """Ezmeleri kopya üzerinde uygular. Olmayan anahtar hata verir; yazım hatası sessizce kaybolmasın.

    İstisna inherit ile aynı: ayar dosyasında boş sözlük olarak açık bırakılan bölüme (method.params) yeni
    anahtar eklenebilir (method.params.threshold=10) ya da bölüm bütün verilebilir (method.params={threshold: 10}).
    """
    cfg = copy.deepcopy(cfg)
    open_sections: list[dict] = []  # çağrının başında boş olanlar; ilk ezmeden sonra da açık kalır

    def is_open(section: Any) -> bool:
        if section == {} and not any(section is s for s in open_sections):
            open_sections.append(section)
        return any(section is s for s in open_sections)

    for item in overrides:
        keys, value = parse_override(item)
        node = cfg
        for depth, k in enumerate(keys[:-1]):
            if not isinstance(node.get(k), dict):
                raise KeyError(f"Bilinmeyen ayar bölümü: {'.'.join(keys[:depth + 1])} ({item!r})")
            node = node[k]
        last = keys[-1]
        if last not in node and not is_open(node):
            raise KeyError(f"Bilinmeyen ayar: {'.'.join(keys)}. Mevcut: {', '.join(sorted(node))}")
        if isinstance(node.get(last), dict):
            if not (is_open(node[last]) and isinstance(value, dict)):
                raise KeyError(f"{'.'.join(keys)} bir bölüm; içindeki tek bir anahtarı ezin")
            node[last].clear()
            node[last].update(value)
            continue
        node[last] = value
    return cfg


def selected_overrides(method: str, path: str | Path | None = None) -> list[str]:
    """Taramada (#77) yöntem için seçilen ayarlar, load_config(overrides=...) biçiminde."""
    methods = yaml.safe_load(Path(path or SELECTED_CONFIG).read_text(encoding="utf-8"))["methods"]
    if method not in methods:
        raise KeyError(f"{method} için seçilmiş ayar yok. Mevcut: {', '.join(methods)}")
    return [f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in methods[method]["settings"].items()]


def add_config_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Ayar dosyası (varsayılan: configs/base.yaml)")
    parser.add_argument(
        "--set", dest="overrides", action="append", default=[], metavar="ANAHTAR=DEGER",
        help="Ayar ezme, birden çok kez verilebilir. Ör: --set chunking.chunk_size=256",
    )
    return parser


def config_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return load_config(args.config, args.overrides)
