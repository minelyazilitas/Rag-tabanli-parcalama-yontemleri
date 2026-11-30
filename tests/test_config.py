import argparse

import pytest

from trchunk.config import DEFAULT_CONFIG, add_config_args, apply_overrides, config_from_args, load_config


def test_base_yaml_beklenen_alanlari_icerir():
    cfg = load_config()
    assert DEFAULT_CONFIG.exists()
    assert cfg["embedding"]["model"] == "BAAI/bge-m3"
    assert cfg["embedding"]["revision"]
    assert cfg["llm"]["model"]
    assert cfg["chunking"]["chunk_size"] == 512
    assert 0 <= cfg["chunking"]["overlap"] < 1
    assert cfg["retrieval"]["top_k"] > 0
    assert isinstance(cfg["seed"], int)
    assert {"raw_dir", "processed_dir"} <= set(cfg["paths"])


def test_ezme_degeri_tipiyle_uygular_ve_orijinali_bozmaz():
    cfg = load_config()
    new = apply_overrides(cfg, ["chunking.chunk_size=256", "chunking.overlap=0.2", "llm.model=baska/model"])
    assert new["chunking"]["chunk_size"] == 256
    assert new["chunking"]["overlap"] == 0.2
    assert new["llm"]["model"] == "baska/model"
    assert cfg["chunking"]["chunk_size"] == 512


@pytest.mark.parametrize("bad", ["chunking.chunk_sise=256", "yok.anahtar=1", "chunking=1", "seed.alt=1"])
def test_bilinmeyen_anahtar_hata_verir(bad):
    with pytest.raises(KeyError):
        load_config(overrides=[bad])


@pytest.mark.parametrize("bad", ["chunking.chunk_size", "=3", "chunking..x=1"])
def test_bozuk_ezme_hata_verir(bad):
    with pytest.raises(ValueError):
        load_config(overrides=[bad])


def test_komut_satiri_set_ve_config(tmp_path):
    custom = tmp_path / "deney.yaml"
    custom.write_text("chunking:\n  chunk_size: 128\n  overlap: 0.0\n", encoding="utf-8")
    parser = add_config_args(argparse.ArgumentParser())

    cfg = config_from_args(parser.parse_args(["--set", "retrieval.top_k=10", "--set", "seed=7"]))
    assert cfg["retrieval"]["top_k"] == 10
    assert cfg["seed"] == 7

    cfg = config_from_args(parser.parse_args(["--config", str(custom), "--set", "chunking.overlap=0.25"]))
    assert cfg == {"chunking": {"chunk_size": 128, "overlap": 0.25}}
