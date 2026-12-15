"""Yerel sohbet modeli: yükleme, tek mesaj listesine yanıt, bellekten çıkarma (#33, #35).

Yanıt üretimi (AnswerGenerator) ve puanlama (Judge) aynı yolu kullanır; ikisi ayrı modeldir ve
8 GB kartta birlikte durmaz, sırayla yüklenir (unload).

Kararlar:
- Model ve revizyonu ayarlarda sabit. Varsayılan 4-bit NF4; 4-bit NVIDIA ister, kapatmak için
  <bölüm>.quantization=null. Nicemleme çıktıyı değiştirebilir: karşılaştırılan koşular aynı ayarla yapılmalı.
- temperature 0 = greedy (do_sample kapalı). İstekler tek tek işlenir: toplu üretimde dolgu, çıktıyı
  birlikte işlenen diğer isteklere bağımlı kılar. temperature > 0 ise seed her istekte yeniden kurulur.
"""

from __future__ import annotations

import gc
import time
from dataclasses import dataclass
from typing import Any

from trchunk.retrieval.device import pick_device


@dataclass(frozen=True)
class Reply:
    text: str  # modelin çıktısı, olduğu gibi (özel token'lar hariç)
    input_tokens: int  # sistem mesajı ve sohbet şablonu dahil
    output_tokens: int  # bitiş token'ı hariç
    seconds: float
    truncated: bool  # max_new_tokens'a takıldı


class LocalLLM:
    def __init__(self, model_name: str, revision: str | None = None, *, quantization: str | None = "4bit",
                 device: str | None = "auto", max_new_tokens: int = 256, temperature: float = 0, seed: int = 0,
                 template_kwargs: dict[str, Any] | None = None, section: str = "llm", model: Any = None, tokenizer: Any = None):
        if quantization not in (None, "4bit"):
            raise ValueError(f"{section}.quantization 4bit ya da null olmalı")
        if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int) or max_new_tokens < 1:
            raise ValueError(f"{section}.max_new_tokens pozitif bir tam sayı olmalı")
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or temperature < 0:
            raise ValueError(f"{section}.temperature negatif olmayan bir sayı olmalı")
        self.model_name, self.revision, self.quantization = model_name, revision, quantization
        self.device, self.max_new_tokens = pick_device(device), max_new_tokens
        self.temperature, self.seed, self.section = temperature, seed, section
        self.template_kwargs = dict(template_kwargs or {})  # ör. Qwen3'te düşünme kipini kapatmak
        self._model, self._tokenizer = model, tokenizer  # testlerde sahteleri verilir

    def load(self) -> None:
        """Modeli yükler; çağrılmazsa ilk istekte yüklenir (süreye girmez)."""
        if self._tokenizer is None:
            from transformers import AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name, revision=self.revision)
        if self._model is None:
            self._model = self._load_model()

    def unload(self) -> None:
        """Ekran kartını sonraki model için boşaltır; sonraki istek modeli yeniden yükler."""
        self._model = None
        gc.collect()
        try:
            import torch
        except ImportError:
            return
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _load_model(self) -> Any:
        import torch
        from transformers import AutoModelForCausalLM

        if self.quantization is None:
            model = AutoModelForCausalLM.from_pretrained(self.model_name, revision=self.revision, dtype="auto")
            return model.to(self.device).eval()
        if not self.device.startswith("cuda"):
            raise ValueError(f"4-bit LLM NVIDIA ekran kartı ister, cihaz: {self.device}. "
                             f"Kapatmak için --set {self.section}.quantization=null")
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

    def chat(self, messages: list[dict[str, str]]) -> Reply:
        import torch
        from transformers import GenerationConfig

        self.load()
        tokenizer, model = self._tokenizer, self._model
        start = time.perf_counter()
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **self.template_kwargs)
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
        return Reply(tokenizer.decode(new, skip_special_tokens=True), n_input, len(new), seconds, truncated=not finished)
