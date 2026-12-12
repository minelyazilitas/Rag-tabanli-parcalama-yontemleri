"""Getirilen parçalarla Türkçe yanıt üretimi (#33).

    generator = AnswerGenerator.from_config(load_config())
    answer = generator.answer("Staj kaç gün?", [hit.chunk for hit in context])
    answer.text                # "Staj 20 iş günüdür."  (bilgi yoksa NO_ANSWER)
    answer.cited_chunk_ids     # modelin "Kaynak:" satırında gösterdiği parçalar
    answer.input_tokens, answer.output_tokens, answer.seconds

Kararlar:
- Model ve revizyonu ayarlarda sabit (llm.*). Varsayılan 4-bit NF4: 4B model fp16'da 8 GB karta sığmıyor.
  4-bit NVIDIA ister; kapatmak için llm.quantization=null. Nicemleme yanıtı değiştirebilir, bu yüzden
  karşılaştırılacak bütün koşular aynı ayarla yapılmalı.
- temperature 0 = greedy (do_sample kapalı). Sorular tek tek üretilir: toplu üretimde dolgu, yanıtı
  birlikte işlenen diğer sorulara bağımlı kılar. temperature > 0 ise seed her soruda yeniden kurulur.
- Parçalar prompt'ta [1], [2]... diye numaralanır; dayanak yalnız son "Kaynak:" satırından okunur.
  Makale metinlerindeki [12] gibi atıflar yanıtın içinde geçebildiği için metin içi numaralar sayılmaz.
- Prompt yalnız eğitim bölümünde denendi (31 cevapsız, kanıtı bağlamda olan 40 cevaplı soru): cevapsızda
  kaçınma 10/31'den 25/31'e çıktı, cevaplıda gereksiz kaçınma 1/40'tan 4/40'a. Prompt değişirse bütün
  yöntemler yeniden koşulmalı.
- Modele kaynak metin (chunk.text) verilir; C5'in embedding'e eklenen başlığı verilmez, her yöntem eşit.
"""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from trchunk.core import Chunk
from trchunk.retrieval.device import pick_device

NO_ANSWER = "Belgede bu bilgi yok."  # kaçınma ölçümü (#36) bu kalıbı arar

SYSTEM_PROMPT = ("Numaralı belge parçalarına dayanarak soruları Türkçe yanıtlıyorsun. "
                 "Parçalarda yazmayan hiçbir bilgiyi kullanmazsın.")

# Kurallar sorudan sonra: sistem mesajında, 3000 token'lık bağlamın önünde verilince model çoğunlukla uymadı
RULES = f"""Yanıtlamadan önce parçalarda bu sorunun yanıtının açıkça yazıp yazmadığına bak.
- Yazmıyorsa, konuyla ilgili başka bilgiler olsa bile, yalnız şu cümleyi yaz ve dur: {NO_ANSWER}
- Yazıyorsa en fazla üç cümleyle yalnız sorulanı yanıtla; yorum ve tahmin ekleme. \
Sonra yeni satıra yalnız yanıtı aldığın parçaları yaz. Örnek: Kaynak: [2]"""

# Numara listesi tek karakter sınıfı: "[1], [3]", "[1, 3]", "1 ve 3" hepsi; iç içe tekrar yok (geri izleme patlamaz)
_SOURCE_LINE = re.compile(r"\**\bKaynak(?:lar)?\**\s*:([\[\]\d\s,;.*ve]*)$", re.IGNORECASE)


@dataclass(frozen=True)
class Answer:
    text: str  # "Kaynak:" satırı çıkarılmış yanıt
    raw_text: str  # modelin çıktısı, olduğu gibi
    cited_chunk_ids: tuple[str, ...]  # bağlamda olmayan numaralar atılır
    input_tokens: int  # sistem prompt'u ve sohbet şablonu dahil
    output_tokens: int  # bitiş token'ı hariç
    seconds: float
    truncated: bool  # max_new_tokens'a takıldı


def build_messages(question: str, chunks: Sequence[Chunk]) -> list[dict[str, str]]:
    context = "\n\n".join(f"[{i}]\n{c.text.strip()}" for i, c in enumerate(chunks, start=1)) or "(Parça bulunamadı.)"
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Belge parçaları:\n\n{context}\n\nSoru: {question}\n\n{RULES}"}]


def parse_answer(raw: str, chunks: Sequence[Chunk]) -> tuple[str, tuple[str, ...]]:
    """Modelin çıktısı -> (kaynak satırı çıkarılmış yanıt, dayandığı parçaların kimlikleri)."""
    match = _SOURCE_LINE.search(raw)
    if match is None:
        return raw.strip(), ()
    text = raw[:match.start()].strip()
    if text == NO_ANSWER:  # model kaçınırken de parça sayabiliyor; dayanak değil
        return text, ()
    numbers = dict.fromkeys(int(n) for n in re.findall(r"\d+", match.group(1)))  # "Kaynak: []" -> boş
    return text, tuple(chunks[n - 1].chunk_id for n in numbers if 1 <= n <= len(chunks))


class AnswerGenerator:
    def __init__(self, model_name: str, revision: str | None = None, *, quantization: str | None = "4bit",
                 device: str | None = "auto", max_new_tokens: int = 256, temperature: float = 0, seed: int = 0,
                 model: Any = None, tokenizer: Any = None):
        if quantization not in (None, "4bit"):
            raise ValueError("llm.quantization 4bit ya da null olmalı")
        if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int) or max_new_tokens < 1:
            raise ValueError("llm.max_new_tokens pozitif bir tam sayı olmalı")
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or temperature < 0:
            raise ValueError("llm.temperature negatif olmayan bir sayı olmalı")
        self.model_name, self.revision, self.quantization = model_name, revision, quantization
        self.device, self.max_new_tokens = pick_device(device), max_new_tokens
        self.temperature, self.seed = temperature, seed
        self._model, self._tokenizer = model, tokenizer  # testlerde sahteleri verilir

    @classmethod
    def from_config(cls, cfg: dict) -> AnswerGenerator:
        llm = cfg["llm"]
        return cls(llm["model"], llm["revision"], quantization=llm["quantization"], device=llm["device"],
                   max_new_tokens=llm["max_new_tokens"], temperature=llm["temperature"], seed=cfg["seed"])

    def load(self) -> None:
        """Modeli yükler; çağrılmazsa ilk yanıtta yüklenir (süreye girmez)."""
        if self._tokenizer is None:
            from transformers import AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name, revision=self.revision)
        if self._model is None:
            self._model = self._load_model()

    def _load_model(self) -> Any:
        import torch
        from transformers import AutoModelForCausalLM

        if self.quantization is None:
            model = AutoModelForCausalLM.from_pretrained(self.model_name, revision=self.revision, dtype="auto")
            return model.to(self.device).eval()
        if not self.device.startswith("cuda"):
            raise ValueError(f"4-bit LLM NVIDIA ekran kartı ister, cihaz: {self.device}. Kapatmak için --set llm.quantization=null")
        try:
            import accelerate  # noqa: F401
            import bitsandbytes  # noqa: F401
        except ImportError as error:
            raise ImportError('4-bit LLM için ek paketler gerekli: pip install -e ".[llm]"') from error
        from transformers import BitsAndBytesConfig

        config = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                    bnb_4bit_compute_dtype=torch.bfloat16)
        device_map = {"": 0 if self.device == "cuda" else self.device}
        return AutoModelForCausalLM.from_pretrained(
            self.model_name, revision=self.revision, quantization_config=config, device_map=device_map).eval()

    def answer(self, question: str, chunks: Sequence[Chunk]) -> Answer:
        import torch
        from transformers import GenerationConfig

        self.load()
        tokenizer, model = self._tokenizer, self._model
        start = time.perf_counter()
        prompt = tokenizer.apply_chat_template(build_messages(question, chunks), tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(model.device)
        eos = model.generation_config.eos_token_id
        eos = list(eos) if isinstance(eos, (list, tuple)) else [eos]
        # Modelin kendi generation_config'i örnekleme açık geliyor (temperature 0.7); ayarlar buradan verilir
        sampling = {"do_sample": True, "temperature": float(self.temperature)} if self.temperature else {"do_sample": False}
        config = GenerationConfig(max_new_tokens=self.max_new_tokens, eos_token_id=eos,
                                  pad_token_id=model.generation_config.pad_token_id, **sampling)
        torch.manual_seed(self.seed)
        with torch.inference_mode():
            output = model.generate(**inputs, generation_config=config)
        n_input = inputs["input_ids"].shape[1]
        new = output[0, n_input:].tolist()  # CPU'ya kopyalama GPU'yu bekler; süre doğru ölçülür
        seconds = time.perf_counter() - start
        finished = bool(new) and new[-1] in eos
        if finished:
            new = new[:-1]
        raw = tokenizer.decode(new, skip_special_tokens=True)
        text, cited = parse_answer(raw, chunks)
        return Answer(text, raw, cited, n_input, len(new), seconds, truncated=not finished)
