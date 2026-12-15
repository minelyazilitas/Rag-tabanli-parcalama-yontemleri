"""LLM-as-a-Judge (#35): model yüklemeden, sıradaki çıktıları veren sahte bir sohbet modeliyle."""

import json

import pytest
import yaml
from conftest import cfg_for, read_csv

from trchunk import judge as judge_cli
from trchunk import run as runner
from trchunk import sweep
from trchunk.config import PROJECT_ROOT, load_config
from trchunk.evaluation.judge import (
    CRITERIA,
    OUTPUT_RULE,
    Judge,
    build_messages,
    judge_enabled,
    parse_judgment,
    skip_reason,
)
from trchunk.generation import NO_ANSWER, Answer
from trchunk.generation.llm import LocalLLM, Reply

RECORD = {"qid": "q1", "question_type": "tek_parca", "question": "Staj kaç gün?", "reference_answer": "20 iş günü.",
          "answer": "Staj 20 iş günüdür.", "context": [{"chunk_id": "a", "text": "Staj yirmi iş günüdür."},
                                                       {"chunk_id": "b", "text": "Kayıt eylülde."}]}


def ok(score, reason="uyuşuyor"):
    return json.dumps({"gerekce": reason, "puan": score}, ensure_ascii=False)


class FakeLLM:
    """Verilen çıktıları sırayla döndürür, gelen mesajları kaydeder."""

    model_name, revision = "sahte/judge", "r1"

    def __init__(self, outputs, truncated=False):
        self.outputs, self.truncated, self.calls, self.unloaded = list(outputs), truncated, [], 0

    def chat(self, messages):
        self.calls.append(messages)
        return Reply(self.outputs.pop(0), 100, 10, 0.5, self.truncated)

    def unload(self):
        self.unloaded += 1


@pytest.mark.parametrize("raw, expected", [
    ('{"gerekce": "Aynı süre.", "puan": 2}', (2, "Aynı süre.")),
    ('```json\n{"gerekce": "Kısmen.", "puan": 1}\n```', (1, "Kısmen.")),
    ('  {"gerekce": "Yanlış.", "puan": "0"}\n', (0, "Yanlış.")),
    ('{"puan": 2, "gerekce": "  Süslü {parantez} içeriyor. "}', (2, "Süslü {parantez} içeriyor.")),
])
def test_gecerli_json_puan_ve_gerekce(raw, expected):
    assert parse_judgment(raw) == expected


@pytest.mark.parametrize("raw, message", [
    ("Puan: 2", "geçerli JSON"),
    ('{"gerekce": "a", "puan": 2', "geçerli JSON"),  # max_new_tokens'ta kesilmiş
    ('Değerlendirme: {"gerekce": "a", "puan": 0} bitti', "geçerli JSON"),  # nesnenin dışında metin
    ('{"gerekce": "a", "puan": 3}', "0, 1 ya da 2"),
    ('{"gerekce": "a", "puan": true}', "0, 1 ya da 2"),
    ('{"gerekce": "a", "puan": 1.5}', "0, 1 ya da 2"),
    ('{"gerekce": "", "puan": 1}', "gerekce"),
    ('{"puan": 1}', "gerekce"),
    ('{"gerekce": "a", "puan": 1} {"gerekce": "b", "puan": 2}', "fazladan"),
    # #148: geçerli nesneden sonra yarım kalmış ikinci nesne, kapanmamış dış nesne, tekrar eden anahtar
    ('{"gerekce":"ilk puan","puan":2} {"gerekce":"düzeltme","puan":0', "fazladan"),
    ('{"wrapper":{"gerekce":"iç nesne","puan":2}', "geçerli JSON"),
    ('{"gerekce": "a", "puan": 2, "puan": 0}', "aynı anahtar"),
    ('[{"gerekce": "a", "puan": 2}]', "JSON nesnesi olmalı"),
    ('```json\n{"gerekce": "a", "puan": 2}\n``` ek açıklama', "geçerli JSON"),
])
def test_gecersiz_cikti_nedeniyle_reddedilir(raw, message):
    with pytest.raises(ValueError, match=message):
        parse_judgment(raw)


def test_istemler_olcute_gore_referans_ya_da_baglam_icerir():
    system, user = build_messages(RECORD, "correctness")
    assert "değerlendirici" in system["content"]
    text = user["content"]
    assert "Referans yanıt: 20 iş günü." in text and "Staj yirmi" not in text  # doğrulukta bağlam gösterilmez
    assert text.index("Soru:") < text.index("Referans") < text.index("Sistemin yanıtı") < text.index("DOĞRULUK")
    assert text.endswith(OUTPUT_RULE)
    faithful = build_messages(RECORD, "faithfulness")[1]["content"]
    assert "[1]\nStaj yirmi iş günüdür.\n\n[2]\nKayıt eylülde." in faithful and "Referans yanıt" not in faithful
    assert "Parça verilmedi" in build_messages({**RECORD, "context": []}, "faithfulness")[1]["content"]
    assert "EKSİK BİLGİ" in build_messages(RECORD, "completeness")[1]["content"]
    with pytest.raises(ValueError, match="ölçüt"):
        build_messages(RECORD, "fluency")


def test_atlama_kurallari():
    assert all(skip_reason(RECORD, c) is None for c in CRITERIA)
    unanswerable = {**RECORD, "question_type": "cevapsiz", "reference_answer": "Belgede cevap yok."}
    assert skip_reason(unanswerable, "completeness") and skip_reason(unanswerable, "correctness") is None
    abstained = {**RECORD, "answer": NO_ANSWER}
    assert skip_reason(abstained, "faithfulness") and skip_reason(abstained, "correctness") is None


def test_bozuk_ciktida_hata_soylenip_tekrar_sorulur():
    llm = FakeLLM(["Puan 2 bence", ok(2)])
    judgment = Judge(llm, max_retries=2).score(RECORD, "correctness")
    assert (judgment.score, judgment.reason, judgment.error) == (2, "uyuşuyor", None)
    assert judgment.raw == ("Puan 2 bence", ok(2)) and judgment.input_tokens == 200 and judgment.seconds == 1.0
    retry = llm.calls[1]
    assert retry[:2] == llm.calls[0] and retry[2] == {"role": "assistant", "content": "Puan 2 bence"}
    assert retry[3]["role"] == "user" and "geçersizdi: çıktı tek bir geçerli JSON" in retry[3]["content"]


@pytest.mark.parametrize("broken", ['{"gerekce":"ilk puan","puan":2} {"gerekce":"düzeltme","puan":0',
                                    '{"wrapper":{"gerekce":"iç nesne","puan":2}'])
def test_148_bozuk_ek_nesne_puan_sayilmaz_yeniden_sorulur(broken):
    llm = FakeLLM([broken, ok(0, "düzeltme")])
    judgment = Judge(llm, max_retries=2).score(RECORD, "correctness")
    assert len(llm.calls) == 2 and (judgment.score, judgment.reason) == (0, "düzeltme")
    assert judgment.raw == (broken, ok(0, "düzeltme")) and judgment.error is None
    hopeless = FakeLLM([broken] * 3)
    judgment = Judge(hopeless, max_retries=2).score(RECORD, "correctness")
    assert len(hopeless.calls) == 3 and judgment.score is None and judgment.error and len(judgment.raw) == 3


def test_tekrarlar_bitince_puan_bos_ve_hata_kaydedilir():
    llm = FakeLLM(['{"gerekce": "a", "puan": 5}'] * 3)
    judgment = Judge(llm, max_retries=2).score(RECORD, "faithfulness")
    assert judgment.score is None and not judgment.skipped and len(judgment.raw) == 3 and "0, 1 ya da 2" in judgment.error
    truncated = Judge(FakeLLM(['{"gerekce": "uzun'], truncated=True), max_retries=0).score(RECORD, "correctness")
    assert truncated.error == "çıktı max_new_tokens'ta kesildi"


def test_atlanan_olcut_modele_sorulmaz():
    llm = FakeLLM([ok(2), ok(0)])
    scores = Judge(llm).score_item({**RECORD, "answer": NO_ANSWER})
    assert [scores[c].score for c in CRITERIA] == [2, 0, None] and scores["faithfulness"].skipped
    assert len(llm.calls) == 2


def test_ayarlar_ve_model_ayrimi():
    cfg = load_config()
    assert cfg["judge"]["enabled"] is False and len(cfg["judge"]["revision"]) == 40
    assert cfg["judge"]["model"] != cfg["llm"]["model"]
    generator = cfg["llm"]["model"]
    judge = Judge.from_config(load_config(overrides=["judge.device=cpu"]), generator_model=generator)
    assert judge.llm.temperature == 0 and judge.llm.template_kwargs == {"enable_thinking": False}
    assert judge.llm._model is None  # kurulurken model yüklenmez
    same = load_config(overrides=[f"judge.model={generator}", "judge.device=cpu"])
    with pytest.raises(ValueError, match="farklı olmalı"):
        Judge.from_config(same, generator_model=generator)
    assert Judge.from_config(same, generator_model=None).model_name == generator  # CLI: klasör başına denetlenir
    with pytest.raises(ValueError, match="judge.max_retries"):
        Judge.from_config(load_config(overrides=["judge.max_retries=-1", "judge.device=cpu"]), generator_model=generator)
    with pytest.raises(ValueError, match="judge.quantization"):
        Judge.from_config(load_config(overrides=["judge.quantization=8bit", "judge.device=cpu"]), generator_model=generator)
    with pytest.raises(ValueError, match="eksik alan: model, revision"):
        Judge.from_config({**cfg, "judge": {"enabled": True, "quantization": "4bit", "device": "cpu",
                                            "max_new_tokens": 8, "max_retries": 1}}, generator_model=generator)


def test_judge_bolumu_yoksa_kapali_varsa_denetlenir():
    cfg = load_config()
    assert judge_enabled(cfg) is False and judge_enabled({k: v for k, v in cfg.items() if k != "judge"}) is False
    assert judge_enabled(load_config(overrides=["judge.enabled=true"])) is True
    for broken in ({"model": "x"}, {"enabled": "yes"}, "açık"):
        with pytest.raises(ValueError, match="judge.enabled"):
            judge_enabled({**cfg, "judge": broken})


class FakeGenerator:
    """Yanıt üretimi: v2'de kaçınır, diğerlerinde sabit bir yanıt verir."""

    def __init__(self):
        self.unloaded = 0

    def load(self):
        pass

    def unload(self):
        self.unloaded += 1

    def answer(self, question, chunks):
        text = NO_ANSWER if question.startswith("Staj") else "Eylülde."
        return Answer(text, text, (), 10, 2, 0.1, False)


def run_with_judge(tmp_path, data_dir, monkeypatch, outputs):
    generator, llm = FakeGenerator(), FakeLLM(outputs)
    monkeypatch.setattr(runner.AnswerGenerator, "from_config", lambda cfg: generator)
    class FakeJudgeFactory:  # sınıfın kendisi değil koşucudaki ad değişir; CLI gerçek Judge'ı kullanır
        @staticmethod
        def from_config(cfg, *, generator_model):
            assert generator_model == cfg["llm"]["model"]  # koşucu kendi üretecini verir
            return Judge(llm, max_retries=1)

    monkeypatch.setattr(runner, "Judge", FakeJudgeFactory)
    out = runner.run(cfg_for(**{"llm.enabled": "true", "judge.enabled": "true"}), "val", data_dir=data_dir, output_root=tmp_path)
    return out, generator, llm


def test_kosucu_puanlari_soru_ve_ozet_dosyalarina_ekler(tmp_path, data_dir, fakes, monkeypatch):
    # Sorular: v1, v2 (kaçınma: bağlılık atlanır), v3, v4 (cevapsız: eksik bilgi atlanır)
    outputs = [ok(2), ok(2), ok(1),  ok(0), ok(0),  ok(2), "bozuk", "bozuk", ok(1),  ok(2), ok(0)]
    out, generator, llm = run_with_judge(tmp_path, data_dir, monkeypatch, outputs)
    assert generator.unloaded == 1 and llm.unloaded == 1 and not llm.outputs
    rows = read_csv(out / "per_question.csv")
    table = [[r[f"judge_{c}"] for c in CRITERIA] for r in rows]
    assert table == [["2", "2", "1"], ["0", "0", ""], ["2", "", "1"], ["2", "", "0"]]
    judgments = [json.loads(line) for line in (out / "judgments.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(judgments) == 12 and [j["criterion"] for j in judgments[:3]] == list(CRITERIA)
    failed = next(j for j in judgments if j["qid"] == "v3" and j["criterion"] == "completeness")
    assert failed["score"] is None and failed["attempts"] == 2 and failed["raw"] == ["bozuk", "bozuk"]
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["mean_judge_correctness"] == pytest.approx(4 / 3)  # yalnız cevaplı sorular
    assert summary["mean_judge_correctness_unanswerable"] == 2
    assert summary["mean_judge_completeness"] == 1  # v1=2, v2=0; v3 alınamadı
    assert summary["mean_judge_faithfulness"] == pytest.approx(2 / 3)
    assert (summary["judge_scored"], summary["judge_skipped"], summary["judge_failed"], summary["judge_retried"]) == (9, 2, 1, 1)
    assert read_csv(out / "summary.csv")[0]["judge_model"] == "sahte/judge"
    assert read_csv(out / "summary.csv")[0]["evidence_recall_at_5"] == str(summary["evidence_recall_at_5"])
    info = yaml.safe_load((out / "judge.yaml").read_text(encoding="utf-8"))
    assert info["model"] == "sahte/judge" and len(info["prompt_sha"]) == 12 and info["judge"]["enabled"] is True


def test_klasor_sonradan_yeniden_puanlanabilir(tmp_path, data_dir, fakes, monkeypatch):
    out, _, _ = run_with_judge(tmp_path, data_dir, monkeypatch, [ok(2)] * 10)
    columns = list(read_csv(out / "per_question.csv")[0])
    judge_cli.score_run(out, Judge(FakeLLM([ok(0)] * 10)), log=lambda m: None)
    rows = read_csv(out / "per_question.csv")
    assert list(rows[0]) == columns and {r["judge_correctness"] for r in rows} == {"0"}
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["mean_judge_correctness"] == 0


def test_judge_ayar_hatalari_model_yuklemeden(tmp_path, data_dir, fakes):
    with pytest.raises(ValueError, match="llm.enabled=true"):
        runner.run(cfg_for(**{"judge.enabled": "true"}), "val", data_dir=data_dir, output_root=tmp_path)
    with pytest.raises(ValueError, match="judge.enabled"):
        runner.run(cfg_for(**{"judge.enabled": 1}), "val", data_dir=data_dir, output_root=tmp_path)
    out = runner.run(cfg_for(), "val", data_dir=data_dir, output_root=tmp_path)
    with pytest.raises(FileNotFoundError, match="answers.jsonl"):
        judge_cli.score_run(out, Judge(FakeLLM([])))


def test_ayni_model_yanitlari_puanlayamaz(tmp_path, data_dir, fakes, monkeypatch):
    out, _, _ = run_with_judge(tmp_path, data_dir, monkeypatch, [ok(2)] * 10)
    same = FakeLLM([])
    same.model_name = load_config()["llm"]["model"]
    with pytest.raises(ValueError, match="farklı olmalı"):
        judge_cli.score_run(out, Judge(same))


def test_kapali_judge_tarama_anahtarini_degistirmez():
    base = load_config()
    key = sweep.config_key(base, "validation", "d")
    other_model = load_config(overrides=["judge.model=baska/model"])
    assert sweep.config_key(other_model, "validation", "d") == key  # eski taramalar geçerli kalır
    on = load_config(overrides=["llm.enabled=true", "judge.enabled=true"])
    on_other = load_config(overrides=["llm.enabled=true", "judge.enabled=true", "judge.max_retries=5"])
    assert sweep.config_key(on, "validation", "d") != sweep.config_key(on_other, "validation", "d")


# --- #148: sonradan puanlama arşivin kendi üretecine bakar ---

def fake_chat(monkeypatch, score=2):
    """Gerçek Judge.from_config / LocalLLM yolu, yalnız üretim sahte: model indirilmez, yüklenmez."""
    calls = []

    def chat(self, messages):
        calls.append(self.model_name)
        return Reply(ok(score), 10, 2, 0.1, False)

    monkeypatch.setattr(LocalLLM, "chat", chat)
    monkeypatch.setattr(LocalLLM, "unload", lambda self: None)
    return calls


def archive(tmp_path, data_dir, monkeypatch, generator_model, name):
    out, _, _ = run_with_judge(tmp_path / name, data_dir, monkeypatch, [ok(2)] * 10)
    config = yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))
    config["llm"]["model"] = generator_model
    (out / "config.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    return out


def test_148_cli_uretici_kontrolu_arsivin_kendi_ayarindan(tmp_path, data_dir, fakes, monkeypatch):
    base_generator = load_config()["llm"]["model"]
    other = archive(tmp_path, data_dir, monkeypatch, "arsiv/baska-uretec", "a")
    calls = fake_chat(monkeypatch, score=1)
    # Güncel temel ayardaki üreteçle aynı judge, başka üreteçle yapılmış arşivi puanlayabilir
    judge_cli.main([str(other), "--set", f"judge.model={base_generator}", "--set", "judge.device=cpu"])
    assert calls and set(calls) == {base_generator}
    assert {r["judge_correctness"] for r in read_csv(other / "per_question.csv")} == {"1"}
    # Arşivin gerçek üreteciyle aynı judge reddedilir
    calls.clear()
    with pytest.raises(ValueError, match="farklı olmalı"):
        judge_cli.main([str(other), "--set", "judge.model=arsiv/baska-uretec", "--set", "judge.device=cpu"])
    assert calls == []


def test_148_cli_coklu_klasorde_hepsi_puanlamadan_once_denetlenir(tmp_path, data_dir, fakes, monkeypatch):
    good = archive(tmp_path, data_dir, monkeypatch, "arsiv/uretec-a", "a")
    bad = archive(tmp_path, data_dir, monkeypatch, "arsiv/uretec-b", "b")
    before = (good / "judgments.jsonl").read_text(encoding="utf-8")
    calls = fake_chat(monkeypatch, score=0)
    with pytest.raises(ValueError, match="uretec-b ile üretilmiş"):
        judge_cli.main([str(good), str(bad), "--set", "judge.model=arsiv/uretec-b", "--set", "judge.device=cpu"])
    assert calls == [] and (good / "judgments.jsonl").read_text(encoding="utf-8") == before
    judge_cli.main([str(good), str(bad), "--set", "judge.model=arsiv/uretec-c", "--set", "judge.device=cpu"])
    assert {r["judge_correctness"] for r in read_csv(good / "per_question.csv")} == {"0"}
    assert {r["judge_correctness"] for r in read_csv(bad / "per_question.csv")} == {"0"}


# --- #148: judge bölümü olmayan eski ayarlar ---

def without_judge(cfg):
    return {k: v for k, v in cfg.items() if k != "judge"}


def test_148_dondurulmus_protokol_ayari_tarama_anahtarinda_calisir():
    protocol = PROJECT_ROOT / "docs" / "c6_tuning_protocol.json"
    raw = protocol.read_bytes()
    frozen = json.loads(raw)["base"]
    assert "judge" not in frozen  # #35 öncesi dondurulmuş kayıt
    key = sweep.config_key(frozen, "validation", "d")
    assert key == sweep.config_key({**frozen, "judge": load_config()["judge"]}, "validation", "d")
    assert protocol.read_bytes() == raw  # kayıt değiştirilmez


def test_148_judge_bolumu_olmayan_ayarla_kosu(tmp_path, data_dir, fakes, monkeypatch):
    out = runner.run(without_judge(cfg_for()), "val", data_dir=data_dir, output_root=tmp_path / "r")
    assert not (out / "judgments.jsonl").exists()
    generator = FakeGenerator()
    monkeypatch.setattr(runner.AnswerGenerator, "from_config", lambda cfg: generator)
    out = runner.run(without_judge(cfg_for(**{"llm.enabled": "true"})), "val", data_dir=data_dir, output_root=tmp_path / "g")
    assert (out / "answers.jsonl").exists() and not (out / "judgments.jsonl").exists()
    # Açıkça etkinleştirilmiş ama eksik bölüm hâlâ model yüklenmeden reddedilir
    broken = {**cfg_for(**{"llm.enabled": "true"}), "judge": {"enabled": True}}
    with pytest.raises(ValueError, match="eksik alan"):
        runner.run(broken, "val", data_dir=data_dir, output_root=tmp_path / "x")
