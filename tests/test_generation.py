"""Yanıt üretimi (#33): internet ve ekran kartı istemeyen, rastgele ağırlıklı minik bir Qwen3 ile."""

import json

import pytest
import torch
import yaml
from conftest import QUESTIONS, cfg_for, read_csv

from trchunk import run as runner
from trchunk.config import load_config
from trchunk.core import Chunk
from trchunk.generation import NO_ANSWER, AnswerGenerator
from trchunk.generation.answer import build_messages, parse_answer

CHUNKS = [Chunk("V1", f"V1_{i}", text, 0, len(text)) for i, text in enumerate(["Staj yirmi iş günüdür.", "Kayıt eylülde."])]


@pytest.fixture(scope="module")
def tiny():
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM

    words = ["<unk>", "<eos>", "<pad>", "Staj", "kaç", "gün", "Kayıt", "Soru", "Kurallar", "parçalar", "?", "."]
    backend = Tokenizer(models.WordLevel({w: i for i, w in enumerate(words)}, unk_token="<unk>"))
    backend.pre_tokenizer = pre_tokenizers.Whitespace()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=backend, unk_token="<unk>", eos_token="<eos>", pad_token="<pad>")
    tokenizer.chat_template = "{% for m in messages %}{{ m['content'] }}\n{% endfor %}"
    torch.manual_seed(0)
    model = Qwen3ForCausalLM(Qwen3Config(vocab_size=len(words), hidden_size=16, intermediate_size=32, num_hidden_layers=1,
                                         num_attention_heads=2, num_key_value_heads=1, head_dim=8, eos_token_id=1, pad_token_id=2))
    # Gerçek Qwen gibi: modelin kendi varsayılanı örnekleme açık
    model.generation_config.do_sample, model.generation_config.temperature = True, 0.7
    return model.eval(), tokenizer


def make(tiny, **kwargs):
    model, tokenizer = tiny
    return AnswerGenerator("minik", quantization=None, device="cpu", model=model, tokenizer=tokenizer,
                           **{"max_new_tokens": 12, "seed": 491, **kwargs})


def test_prompt_parcalari_numaralar_ve_kurallari_icerir():
    system, user = build_messages("Staj kaç gün?", CHUNKS)
    assert "Parçalarda yazmayan" in system["content"]
    assert "[1]\nStaj yirmi iş günüdür.\n\n[2]\nKayıt eylülde." in user["content"]
    # Kurallar bağlamdan ve sorudan sonra gelir
    question, rules = user["content"].index("Soru: Staj kaç gün?"), user["content"].index(NO_ANSWER)
    assert user["content"].index("[2]\nKayıt") < question < rules and "Kaynak: [2]" in user["content"][rules:]
    assert "Parça bulunamadı" in build_messages("Soru?", [])[1]["content"]


@pytest.mark.parametrize("raw, text, cited", [
    ("20 iş günü.\nKaynak: [1]", "20 iş günü.", ("V1_0",)),
    ("20 iş günü. Kaynaklar: [2], [1].", "20 iş günü.", ("V1_1", "V1_0")),
    ("20 iş günü.\n**Kaynak:** [1, 2]\n", "20 iş günü.", ("V1_0", "V1_1")),
    ("20 iş günü.\nKaynak: 1 ve 2", "20 iş günü.", ("V1_0", "V1_1")),
    ("20 gün.\nKaynak: [1], [7], [1], [0]", "20 gün.", ("V1_0",)),  # bağlamda olmayan ve tekrar eden numaralar
    ("Yöntem [2] ile doğrulanmıştır.", "Yöntem [2] ile doğrulanmıştır.", ()),  # makale atfı dayanak sayılmaz
    ("Kaynak: yönetmelik 12. madde", "Kaynak: yönetmelik 12. madde", ()),
    (NO_ANSWER, NO_ANSWER, ()),
    (f"{NO_ANSWER}  \nKaynak: []", NO_ANSWER, ()),  # gerçek Qwen çıktısı: boş kaynak listesi yanıtta kalmasın
    (f"{NO_ANSWER}\nKaynak:", NO_ANSWER, ()),
    (f"{NO_ANSWER}\nKaynak: [1], [2]", NO_ANSWER, ()),  # kaçınırken sayılan parçalar dayanak değil
])
def test_dayanak_parcalar_kaynak_satirindan_okunur(raw, text, cited):
    assert parse_answer(raw, CHUNKS) == (text, cited)


def test_kaynak_satiri_bozuk_uzun_ciktida_takilmaz():
    raw = "Kaynak: " + "1" * 5000 + "x"
    assert parse_answer(raw, CHUNKS) == (raw, ())


def test_ayni_soru_ayni_yanit_ve_token_sayilari(tiny):
    generator = make(tiny)
    first = generator.answer("Staj kaç gün?", CHUNKS)
    torch.manual_seed(7)  # arada rastgelelik durumu değişse de
    generator.answer("Kayıt kaç gün?", CHUNKS[:1])
    again = generator.answer("Staj kaç gün?", CHUNKS)
    assert (first.raw_text, first.output_tokens) == (again.raw_text, again.output_tokens)
    prompt = "\n".join(m["content"] for m in build_messages("Staj kaç gün?", CHUNKS)) + "\n"
    assert first.input_tokens == len(tiny[1](prompt)["input_ids"])
    assert 0 <= first.output_tokens <= 12 and first.seconds > 0
    assert first.truncated == (first.output_tokens == 12)


def test_sicaklik_sifirken_ornekleme_yok(tiny):
    """Modelin kendi ayarı do_sample=True; sıcaklık 0'da yanıt seed'den bağımsız olmalı."""
    raws = {make(tiny, seed=seed, max_new_tokens=30).answer("Staj kaç gün?", CHUNKS).raw_text for seed in range(5)}
    assert len(raws) == 1


def test_sicaklik_sifirdan_buyukse_ayni_seed_ayni_yanit(tiny):
    runs = [make(tiny, temperature=5.0, max_new_tokens=30, seed=seed).answer("Staj?", CHUNKS).raw_text for seed in (1, 1, 2)]
    assert runs[0] == runs[1] != runs[2]


def test_ayar_hatalari():
    with pytest.raises(ValueError, match="quantization"):
        AnswerGenerator("m", quantization="8bit", device="cpu")
    with pytest.raises(ValueError, match="temperature"):
        AnswerGenerator("m", temperature=-1, device="cpu")
    with pytest.raises(ValueError, match="max_new_tokens"):
        AnswerGenerator("m", max_new_tokens=0, device="cpu")
    with pytest.raises(ValueError, match="quantization=null"):  # 4-bit, NVIDIA olmadan açık hata
        AnswerGenerator("m", quantization="4bit", device="cpu", tokenizer=object()).load()


def test_repo_ayarlari_sabit_model_ve_sicaklik_sifir():
    cfg = load_config()
    assert cfg["llm"]["enabled"] is False and cfg["llm"]["temperature"] == 0
    generator = AnswerGenerator.from_config(load_config(overrides=["llm.device=cpu"]))
    assert len(generator.revision) == 40 and generator.seed == cfg["seed"] and generator._model is None


def test_kosucu_yanit_ve_token_sutunlari(tiny, data_dir, tmp_path, fakes, monkeypatch):
    monkeypatch.setattr(runner.AnswerGenerator, "from_config", lambda cfg: make(tiny))
    out = runner.run(cfg_for(**{"llm.enabled": "true", "retrieval.context_budget": 12}), "val", data_dir=data_dir, output_root=tmp_path)
    rows = read_csv(out / "per_question.csv")
    answers = [json.loads(line) for line in (out / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [a["qid"] for a in answers] == [r["qid"] for r in rows] == ["v1", "v2", "v3", "v4"]  # cevapsız soru dahil
    for r, a in zip(rows, answers):
        # Modele yalnız bütçeli bağlam gider: sıralamanın ilk context_chunks parçası
        assert [c["chunk_id"] for c in a["context"]] == r["retrieved_chunk_ids"].split("|")[:int(r["context_chunks"])]
        assert a["answer"] == r["answer"].replace("\r\n", "\n") and int(r["input_tokens"]) > 0
        assert a["reference_answer"] == next(q for q in QUESTIONS if q["qid"] == a["qid"]).get("answer")
    summary = read_csv(out / "summary.csv")[0]
    assert float(summary["mean_input_tokens"]) == pytest.approx(sum(int(r["input_tokens"]) for r in rows) / 4)
    assert float(summary["mean_output_tokens"]) == pytest.approx(sum(int(r["output_tokens"]) for r in rows) / 4)
    assert float(summary["mean_generation_seconds"]) > 0
    assert yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))["llm"]["enabled"] is True


def test_llm_kapaliyken_yanit_yok_sutunlar_bos(data_dir, tmp_path, fakes):
    out = runner.run(cfg_for(), "val", data_dir=data_dir, output_root=tmp_path)
    assert not (out / "answers.jsonl").exists() and "answer" not in read_csv(out / "per_question.csv")[0]
    summary = read_csv(out / "summary.csv")[0]
    assert summary["mean_input_tokens"] == summary["mean_output_tokens"] == summary["llm"] == ""
    with pytest.raises(ValueError, match="llm.enabled"):
        runner.run(cfg_for(**{"llm.enabled": 1}), "val", data_dir=data_dir, output_root=tmp_path)
