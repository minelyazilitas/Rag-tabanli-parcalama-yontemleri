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


# --- inherit: yöntem dosyaları base.yaml'ı devralır (#70) ---------------------------------

def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_inherit_yalniz_farkli_degerleri_ezer(tmp_path):
    write(tmp_path / "base.yaml", "a:\n  x: 1\n  y: 2\nmethod:\n  name: C1\n  params: {}\n")
    child = write(tmp_path / "c.yaml", "inherit: base.yaml\na:\n  y: 5\nmethod:\n  name: C5\n  params:\n    flag: true\n")
    cfg = load_config(child, ["a.x=7"])
    assert cfg == {"a": {"x": 7, "y": 5}, "method": {"name": "C5", "params": {"flag": True}}}
    assert "inherit" not in cfg


def test_inherit_bilinmeyen_anahtar_ve_bolum_ezme_hata(tmp_path):
    write(tmp_path / "base.yaml", "a:\n  x: 1\n")
    with pytest.raises(KeyError, match="a.z"):
        load_config(write(tmp_path / "c.yaml", "inherit: base.yaml\na:\n  z: 1\n"))
    with pytest.raises(KeyError, match="bölüm"):
        load_config(write(tmp_path / "d.yaml", "inherit: base.yaml\na: 3\n"))


def test_inherit_dongusu_hata(tmp_path):
    write(tmp_path / "a.yaml", "inherit: b.yaml\nx: 1\n")
    write(tmp_path / "b.yaml", "inherit: a.yaml\nx: 2\n")
    with pytest.raises(ValueError, match="Döngüsel"):
        load_config(tmp_path / "a.yaml")


def test_c1_yaml_base_i_devralir():
    from trchunk.config import PROJECT_ROOT

    cfg = load_config(PROJECT_ROOT / "configs" / "c1.yaml")
    base = load_config()
    assert cfg["method"]["name"] == "C1"
    assert {k: v for k, v in cfg.items() if k != "method"} == {k: v for k, v in base.items() if k != "method"}
    assert cfg["retrieval"]["scope"] in ("corpus", "document")


def test_bos_birakilan_bolume_parametre_eklenebilir():
    """configs/base.yaml'da method.params boş: yönteme özel ayar hem bütün hem tek tek verilebilir (#142)."""
    assert load_config(overrides=["method.params={threshold: 10}"])["method"]["params"] == {"threshold": 10}
    both = load_config(overrides=["method.params.threshold=10", "method.params.window_size=2"])
    assert both["method"]["params"] == {"threshold": 10, "window_size": 2}
    mixed = load_config(overrides=["method.params={threshold: 10}", "method.params.threshold=20"])
    assert mixed["method"]["params"] == {"threshold": 20}
    assert load_config()["method"]["params"] == {}


@pytest.mark.parametrize("bad", ["method.params=10", "chunking={chunk_size: 8}", "method.parms={threshold: 10}", "method.threshold=10"])
def test_diger_bolumler_kapali_kalir(bad):
    with pytest.raises(KeyError):
        load_config(overrides=[bad])
