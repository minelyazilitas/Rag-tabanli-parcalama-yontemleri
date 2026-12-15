"""Ayar taraması (#77): sahte modellerle uçtan uca, devam etme ve seçim kuralı."""

import json

import pytest
import yaml
from conftest import read_csv

from trchunk import run as runner
from trchunk import sweep as sweeper
from trchunk.config import PROJECT_ROOT, load_config, selected_overrides


def write_spec(tmp_path, runs, **extra):
    path = tmp_path / "sweep.yaml"
    spec = {"name": "deneme", "base": str(PROJECT_ROOT / "configs" / "base.yaml"), "split": "val", "runs": runs, **extra}
    path.write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")
    return path


GRID = [{"method.name": ["C1", "C2"], "chunking.chunk_size": [6, 12], "chunking.overlap": 0.0, "retrieval.top_k": [1, 3]}]


@pytest.fixture
def sweep(tmp_path, data_dir):
    def call(runs=GRID, spec_extra=None, **kwargs):
        spec = sweeper.load_spec(write_spec(tmp_path, runs, **(spec_extra or {})))
        return sweeper.sweep(spec, data_dir=data_dir, output_root=tmp_path / "results",
                             selected_output=tmp_path / "selected.yaml", log=lambda m: None, **kwargs)
    return call


@pytest.fixture
def counted(monkeypatch):
    """Gerçek koşucuyu çağırır, hangi ayarların koşulduğunu sayar."""
    calls = []

    def counting(cfg, *args, **kwargs):
        calls.append((cfg["method"]["name"], cfg["chunking"]["chunk_size"], cfg["retrieval"]["top_k"]))
        return runner.run(cfg, *args, **kwargs)

    monkeypatch.setattr(sweeper, "run", counting)
    return calls


def test_repodaki_tarama_dosyasi_issue_kapsamini_icerir():
    combos = sweeper.expand(sweeper.load_spec(PROJECT_ROOT / "configs" / "sweep.yaml"))
    assert len(combos) == 5 * 4 * 3 * 4
    # 128 ve k=20 #143'ten sonra: C6'nın kullandığı boyut aralığı C1-C5'te de taransın
    assert {c["chunking.chunk_size"] for c in combos} == {128, 256, 512, 1024}
    assert {c["chunking.overlap"] for c in combos} == {0.0, 0.1, 0.2}
    assert {c["retrieval.top_k"] for c in combos} == {3, 5, 10, 20}


def test_tarama_tek_tablo_ve_secilen_ayarlar(sweep, tmp_path, fakes, counted):
    rows = sweep()
    assert len(rows) == len(counted) == 8
    table = read_csv(tmp_path / "results" / "sweeps" / "deneme" / "results.csv")
    assert len(table) == 8 and {r["top_k"] for r in table} == {"1", "3"}
    # k'dan bağımsız sütunlar her satırda dolu; k'ya bağlı adlar tabloda yok
    assert all(r["recall_at_k"] != "" and r["unbudgeted_recall_at_k"] != "" for r in table)
    assert not any("_at_3" in c or "_at_1" in c.replace("_at_10", "") for c in table[0])
    selected = yaml.safe_load((tmp_path / "selected.yaml").read_text(encoding="utf-8"))
    assert set(selected["methods"]) == {"C1", "C2"} and selected["sweep"]["split"] == "validation"
    # Seçilen ayar doğrudan ayar ezmesi olarak okunur
    cfg = load_config(overrides=selected_overrides("C2", tmp_path / "selected.yaml"))
    assert cfg["method"]["name"] == "C2" and cfg["chunking"]["chunk_size"] in (6, 12)
    with pytest.raises(KeyError, match="C9"):
        selected_overrides("C9", tmp_path / "selected.yaml")


def test_yarida_kesilince_tamamlananlari_atlar(sweep, tmp_path, fakes, counted, monkeypatch):
    real, limit = sweeper.run, 3

    def interrupted(*args, **kwargs):
        if len(counted) == limit:
            raise KeyboardInterrupt
        return real(*args, **kwargs)

    monkeypatch.setattr(sweeper, "run", interrupted)
    with pytest.raises(KeyboardInterrupt):
        sweep()
    assert len(counted) == 3 and not (tmp_path / "selected.yaml").exists()
    manifest = tmp_path / "results" / "sweeps" / "deneme" / "manifest.jsonl"
    with open(manifest, "a", encoding="utf-8") as f:
        f.write('\n{"key": "yarim')  # yazılırken kesilmiş satır
    monkeypatch.setattr(sweeper, "run", real)
    assert len(sweep()) == 8
    assert len(counted) == 8 and len(set(counted)) == 8  # hiçbir ayar iki kez koşulmadı
    assert len(sweep()) == 8 and len(counted) == 8  # tamamlanmış tarama: yeni koşu yok
    sweep(restart=True)
    assert len(counted) == 16


def test_veri_veya_ayar_degisince_eski_sonuc_sayilmaz(sweep, data_dir, fakes, counted):
    runs = [{"method.name": "C1", "chunking.chunk_size": 8, "chunking.overlap": 0.0}]
    sweep(runs)
    sweep(runs)
    assert len(counted) == 1
    path = data_dir / "questions.jsonl"
    path.write_text(path.read_text(encoding="utf-8").replace("Staj kaç gün?", "Staj kaç iş günü?"), encoding="utf-8")
    sweep(runs)
    assert len(counted) == 2
    sweep([{**runs[0], "retrieval.context_budget": 10}])
    assert len(counted) == 3


def test_hata_veren_ayar_taramayi_durdurmaz_ama_secim_yapilmaz(sweep, tmp_path, fakes, counted):
    runs = [{"method.name": ["C1", "C9", "C2"], "chunking.chunk_size": 8, "chunking.overlap": 0.0}]
    with pytest.raises(RuntimeError, match="C9"):
        sweep(runs)
    assert [c[0] for c in counted] == ["C1", "C9", "C2"]
    assert len(read_csv(tmp_path / "results" / "sweeps" / "deneme" / "results.csv")) == 2
    assert not (tmp_path / "selected.yaml").exists()


def test_gecersiz_tarama_dosyasi(tmp_path):
    with pytest.raises(ValueError, match="test"):
        sweeper.load_spec(write_spec(tmp_path, GRID, split="test"))
    with pytest.raises(ValueError, match="izin verilen"):
        sweeper.load_spec(write_spec(tmp_path, GRID, secim={}))
    with pytest.raises(ValueError, match="iki kez"):
        sweeper.expand(sweeper.load_spec(write_spec(tmp_path, GRID + [{k: v[0] if isinstance(v, list) else v
                                                                      for k, v in GRID[0].items()}])))


def row(name, recall, tokens, mrr=0.5, method="C1"):
    return {"run": name, "method": method, "recall_at_k": recall, "evaluated_questions": 50, "mean_context_tokens": tokens,
            "mrr_at_10": mrr, "n_chunks": 10, "settings": json.dumps({})}


def test_secim_kurali():
    # 50 soruda bir soru = 0.02
    rows = [row("en_iyi", 0.80, 2000), row("yakin_ucuz", 0.79, 1200), row("tam_sinirda", 0.78, 500), row("uzak", 0.60, 100)]
    assert sweeper.select(rows, 1)["C1"]["run"] == "yakin_ucuz"  # fark bir sorudan az; tam bir soru fark eşdeğer değil
    assert sweeper.select(rows, 1)["C1"]["equivalent_configs"] == 2
    assert sweeper.select(rows, 0)["C1"]["run"] == "en_iyi"
    tie = [row("a", 0.8, 1000, mrr=0.5), row("b", 0.8, 1000, mrr=0.6)]
    assert sweeper.select(tie, 1)["C1"]["run"] == "b"


def test_kosucu_selected_secenegi(tmp_path, data_dir, fakes, monkeypatch):
    from trchunk import config

    path = tmp_path / "selected.yaml"
    path.write_text(yaml.safe_dump({"methods": {"C3": {"settings": {
        "method.name": "C3", "chunking.chunk_size": 9, "chunking.overlap": 0.0, "retrieval.top_k": 3}}}}), encoding="utf-8")
    monkeypatch.setattr(config, "SELECTED_CONFIG", path)
    base = ["--data-dir", str(data_dir), "--output-dir", str(tmp_path / "r")]
    assert "_C3_9-ov0.0_k3_" in runner.main(["--selected", "C3", *base]).name
    assert "_k1_" in runner.main(["--selected", "C3", "--set", "retrieval.top_k=1", *base]).name  # --set önceliklidir
    for bad in (["--selected", "C9"], ["--selected", "C3", "--config", str(PROJECT_ROOT / "configs" / "c1.yaml")]):
        with pytest.raises(SystemExit):
            runner.main([*bad, *base])


def test_repodaki_secilen_ayarlar_kullanilabilir_ve_tabloyla_tutarli():
    """configs/selected.yaml, docs'taki tarama tablosuna kuralın uygulanmış hali olmalı."""
    selected = yaml.safe_load((PROJECT_ROOT / "configs" / "selected.yaml").read_text(encoding="utf-8"))
    rows = read_csv(PROJECT_ROOT / "docs" / "sweep_c1_c5_val.csv")
    numeric = ("recall_at_k", "evaluated_questions", "mean_context_tokens", "mrr_at_10", "n_chunks")
    chosen = sweeper.select([{**r, **{key: float(r[key]) for key in numeric}} for r in rows],
                            selected["sweep"]["tolerance_questions"])
    assert set(chosen) == set(selected["methods"]) == {"C1", "C2", "C3", "C4", "C5"}
    for method, row in chosen.items():
        assert json.loads(row["settings"]) == selected["methods"][method]["settings"]
        cfg = load_config(overrides=selected_overrides(method))
        assert (cfg["method"]["name"], str(cfg["chunking"]["chunk_size"])) == (method, row["chunk_size"])


# --- #142 ---------------------------------------------------------------------------------

def documented_examples():
    """configs/sweep.yaml'ın açıklamasında gösterilen blokları, yazıldığı haliyle okur."""
    lines = (PROJECT_ROOT / "configs" / "sweep.yaml").read_text(encoding="utf-8").splitlines()
    return [yaml.safe_load(line.lstrip("# "))[0] for line in lines if line.startswith("#   - {")]


def test_sweep_yaml_da_belgelenen_ornekler_bastan_sona_calisir(sweep, tmp_path, data_dir, fakes, monkeypatch):
    from trchunk import config

    whole, single = documented_examples()
    assert whole["method.params"] == {"threshold": 10} and single["method.params.threshold"] == [10, 20, 30]
    rows = sweep([whole, {**single, "method.params.threshold": [20, 30]}])
    thresholds = []
    for r in rows:
        saved = yaml.safe_load((tmp_path / "results" / "sweeps" / "deneme" / "runs" / r["folder"] / "config.yaml").read_text("utf-8"))
        thresholds.append(saved["method"]["params"]["threshold"])
    assert thresholds == [10, 20, 30]
    # selected.yaml'dan geri yükleme
    chosen = json.loads(sweeper.select(rows, 1)["C4"]["settings"])
    cfg = load_config(overrides=selected_overrides("C4", tmp_path / "selected.yaml"))
    assert cfg["method"]["params"]["threshold"] == chosen.get("method.params.threshold", 10)
    monkeypatch.setattr(config, "SELECTED_CONFIG", tmp_path / "selected.yaml")
    assert "_C4_256-" in runner.main(["--selected", "C4", "--data-dir", str(data_dir), "--output-dir", str(tmp_path / "r")]).name


MIXED = [{"method.name": m, "chunking.chunk_size": 8, "chunking.overlap": 0.0, "cost.measure_timings": t}
         for m, t in (("C1", False), ("C2", True))]


def test_normal_ve_olcumlu_kosular_ayni_tabloda(sweep, tmp_path, fakes, counted):
    for _ in range(2):  # ikincisi yalnız manifest'ten devam eder
        sweep(MIXED)
        normal, measured = read_csv(tmp_path / "results" / "sweeps" / "deneme" / "results.csv")
        assert (normal["timings_measured"], measured["timings_measured"]) == ("False", "True")
        assert normal["indexing_seconds"] == normal["mean_query_ms"] == normal["embed_seconds"] == ""
        assert float(measured["indexing_seconds"]) > 0 and float(measured["mean_query_ms"]) > 0
        assert set(yaml.safe_load((tmp_path / "selected.yaml").read_text(encoding="utf-8"))["methods"]) == {"C1", "C2"}
        (tmp_path / "selected.yaml").unlink()
    assert len(counted) == 2


def test_sonradan_istenen_olcum_tamam_sayilip_atlanmaz(sweep, fakes, counted):
    plain = {"method.name": "C1", "chunking.chunk_size": 8, "chunking.overlap": 0.0}
    sweep([plain])
    assert sweep([{**plain, "cost.measure_timings": True}])[0]["indexing_seconds"] > 0
    assert len(counted) == 2
    sweep([{**plain, "cost.measure_timings": False}])  # varsayılanı açıkça yazmak yeni koşu değil
    assert len(counted) == 2
