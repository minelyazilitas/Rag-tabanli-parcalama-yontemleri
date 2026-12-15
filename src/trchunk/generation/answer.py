"""Getirilen parçalarla Türkçe yanıt üretimi (#33).

    generator = AnswerGenerator.from_config(load_config())
    answer = generator.answer("Staj kaç gün?", [hit.chunk for hit in context])
    answer.text                # "Staj 20 iş günüdür."  (bilgi yoksa NO_ANSWER)
    answer.cited_chunk_ids     # modelin "Kaynak:" satırında gösterdiği parçalar
    answer.input_tokens, answer.output_tokens, answer.seconds

Kararlar:
- Model ve revizyonu ayarlarda sabit (llm.*). Varsayılan 4-bit NF4: 4B model fp16'da 8 GB karta sığmıyor.
  Yükleme, greedy üretim ve nicemleme kuralları ortak sınıfta (generation/llm.py, LocalLLM).
- Parçalar prompt'ta [1], [2]... diye numaralanır; dayanak yalnız son "Kaynak:" satırından okunur.
  Makale metinlerindeki [12] gibi atıflar yanıtın içinde geçebildiği için metin içi numaralar sayılmaz.
- Prompt yalnız eğitim bölümünde denendi (31 cevapsız, kanıtı bağlamda olan 40 cevaplı soru): cevapsızda
  kaçınma 10/31'den 25/31'e çıktı, cevaplıda gereksiz kaçınma 1/40'tan 4/40'a. Prompt değişirse bütün
  yöntemler yeniden koşulmalı.
- Modele kaynak metin (chunk.text) verilir; C5'in embedding'e eklenen başlığı verilmez, her yöntem eşit.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from trchunk.core import Chunk
from trchunk.generation.llm import LocalLLM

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


class AnswerGenerator(LocalLLM):
    @classmethod
    def from_config(cls, cfg: dict) -> AnswerGenerator:
        llm = cfg["llm"]
        return cls(llm["model"], llm["revision"], quantization=llm["quantization"], device=llm["device"],
                   max_new_tokens=llm["max_new_tokens"], temperature=llm["temperature"], seed=cfg["seed"])

    def answer(self, question: str, chunks: Sequence[Chunk]) -> Answer:
        reply = self.chat(build_messages(question, chunks))
        text, cited = parse_answer(reply.text, chunks)
        return Answer(text, reply.text, cited, reply.input_tokens, reply.output_tokens, reply.seconds, reply.truncated)
