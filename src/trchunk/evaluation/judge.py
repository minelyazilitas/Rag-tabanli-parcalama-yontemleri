"""LLM-as-a-Judge: üretilen yanıtları ayrı bir modelle üç ölçütte puanlar (#35).

    judge = Judge.from_config(load_config())
    scores = judge.score_item(record)       # record: answers.jsonl satırı (koşucu yazar)
    scores["correctness"].score             # 0, 1, 2 ya da None (atlandı / puan alınamadı)

Ölçütler, her biri ayrı istek (0-2; insan formu #43 aynı ölçeği kullanır):
- correctness  (doğruluk): yanıt referans yanıtla çelişiyor mu, soruyu yanıtlıyor mu. Bağlam gösterilmez.
               Cevapsız sorularda referans "belgede cevap yok"tur; bilginin olmadığını söyleyen yanıt doğrudur.
- completeness (eksik bilgi): referanstaki bilgilerin ne kadarı yanıtta var. Cevapsız sorularda atlanır.
- faithfulness (kaynağa bağlılık): yanıttaki her bilgi modele verilen parçalarda yazıyor mu. Doğru olup
               olmadığına bakılmaz. Yanıt tam olarak NO_ANSWER ise iddia yoktur, atlanır.

Kararlar:
- Puanlayan model yanıt üretenden farklı olmalı (from_config kontrol eder). Varsayılan Qwen3-8B: erişim
  onayı istemiyor, 4-bit 8 GB karta sığıyor. Üreteçle aynı aileden; yöntemler aynı üreteçle
  karşılaştırıldığı için aile yanlılığı bütün yöntemlere eşit biner, ama mutlak puanlar iyimser olabilir.
- Düşünme kipi kapalı, greedy: aynı girdi aynı puanı verir. Önce kısa gerekçe, sonra puan istenir.
- Çıktı JSON: {"gerekce": "...", "puan": 0|1|2}. Bozuk ya da eksikse aynı sohbete hatayı söyleyip en fazla
  max_retries kez tekrar sorulur (greedy'de aynı istemi tekrarlamak aynı çıktıyı verir). Yine olmazsa puan None.
- Prompt'lar eğitim bölümünün yanıtlarında denendi; değişirse PROMPT_SHA değişir ve bütün koşular yeniden puanlanmalı.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from trchunk.generation.answer import NO_ANSWER
from trchunk.generation.llm import LocalLLM

CRITERIA = ("correctness", "completeness", "faithfulness")
SCORES = (0, 1, 2)

SYSTEM_PROMPT = ("Türkçe bir soru-yanıt sisteminin yanıtlarını puanlayan titiz bir değerlendiricisin. "
                 "Yalnız istenen ölçüte bakarsın ve yalnız istenen JSON'u yazarsın.")

OUTPUT_RULE = ('Yalnız şu biçimde tek bir JSON nesnesi yaz, başka hiçbir şey yazma:\n'
               '{"gerekce": "<en fazla iki kısa cümle>", "puan": <0, 1 ya da 2>}')

CORRECTNESS = """Ölçüt: DOĞRULUK. Sistemin yanıtını referans yanıtla karşılaştır.
- Yalnız yanıtın verdiği bilginin referansla uyuşup uyuşmadığına bak. Farklı ifade, daha kısa ya da daha \
uzun anlatım ve referansta olmayan ama onunla çelişmeyen ek ayrıntılar puanı düşürmez.
- Referanstaki bilgilerin bir kısmı yanıtta yoksa bu ayrı bir ölçütte puanlanır; burada yalnız verilen bilginin \
doğruluğuna bak.
- Referans yanıt belgede cevap olmadığını söylüyorsa doğru yanıt, bu bilginin belgede olmadığını söyleyen yanıttır; \
bir bilgi uyduran yanıt yanlıştır.
- Referans bir yanıt verirken sistem "bilgi yok" diyorsa soruyu yanıtlamamıştır: 0.

Puanlar:
2 = Yanıt soruyu yanıtlıyor ve verdiği bilgi referansla uyuşuyor.
1 = Bilginin bir kısmı referansla uyuşuyor, bir kısmı referansla çelişiyor.
0 = Ana bilgi referansla çelişiyor ya da yanıt soruyu yanıtlamıyor."""

COMPLETENESS = """Ölçüt: EKSİK BİLGİ. Sorunun yanıtı için gereken bilgilerin sistemin yanıtında bulunup bulunmadığına bak.
- Önce referanstan sorunun istediği bilgileri (sayı, süre, koşul, liste maddesi, istisna) çıkar. Referansta \
sorunun sormadığı ek bağlam da olabilir (arka plan, açıklama, parantez içi not); bunların eksikliği puanı düşürmez.
- Her gerekli bilgiyi sistemin yanıtında ara. Farklı ifade edilmesi sorun değil. Bir bilgiyi eksik saymadan önce \
yanıtta gerçekten olmadığından emin ol.
- Yanıttaki fazla bilgiye ve yanlışlara bakma; bunlar başka ölçütlerde puanlanır.
- Sistem "bilgi yok" diyorsa gerekli bilgilerin hiçbirini vermemiştir: 0.
- Gerekçede eksik bilgileri adıyla say; eksik yoksa "eksik yok" yaz.

Puanlar:
2 = Sorunun istediği bilgilerin hepsi yanıtta var.
1 = Bir kısmı var, bir kısmı eksik.
0 = Hiçbiri ya da yalnız önemsiz bir kısmı var."""

FAITHFULNESS = """Ölçüt: KAYNAĞA BAĞLILIK. Sistem yanıtı yalnız yukarıdaki numaralı parçalara dayanarak yazmalıydı.
- Yanıttaki her bilgiyi (sayı, süre, koşul, ad, liste maddesi) parçalarda ara.
- Bilginin gerçekte doğru olup olmadığına ya da sorunun tam yanıtlanıp yanıtlanmadığına bakma; yalnız parçalarda \
yazıp yazmadığına bak. Parçalardaki bilginin aynı anlamda yeniden ifade edilmesi desteklenmiş sayılır.
- Parçalardan çıkarılamayan, onlarla çelişen ya da onları aşan genelleme yapan bilgi desteklenmemiştir.

Puanlar:
2 = Yanıttaki bütün bilgiler parçalarda yazıyor.
1 = Ana bilgi parçalarda yazıyor ama küçük bir ayrıntı yazmıyor.
0 = Ana bilgi parçalarda yazmıyor ya da parçalarla çelişiyor."""

INSTRUCTIONS = {"correctness": CORRECTNESS, "completeness": COMPLETENESS, "faithfulness": FAITHFULNESS}
PROMPT_SHA = hashlib.sha256(json.dumps([SYSTEM_PROMPT, OUTPUT_RULE, INSTRUCTIONS], ensure_ascii=False,
                                       sort_keys=True).encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Judgment:
    criterion: str
    score: int | None  # None: atlandı ya da geçerli puan alınamadı
    reason: str | None  # modelin gerekçesi; atlandıysa atlama nedeni
    skipped: bool
    raw: tuple[str, ...] = ()  # her denemenin ham çıktısı
    error: str | None = None  # son denemenin ayrıştırma hatası (puan alınamadıysa)
    input_tokens: int = 0  # denemelerin toplamı
    output_tokens: int = 0
    seconds: float = 0.0


def skip_reason(record: dict[str, Any], criterion: str) -> str | None:
    if criterion == "completeness" and record["question_type"] == "cevapsiz":
        return "cevapsız soru: referansta aranacak bilgi yok"
    if criterion == "faithfulness" and record["answer"].strip() == NO_ANSWER:
        return "yanıt kaçınma: denetlenecek bilgi yok"
    return None


def build_messages(record: dict[str, Any], criterion: str) -> list[dict[str, str]]:
    """Ölçütün istemi. Doğruluk/eksik bilgi referansla, kaynağa bağlılık modele verilen parçalarla."""
    if criterion not in INSTRUCTIONS:
        raise ValueError(f"Bilinmeyen ölçüt: {criterion}. Seçenekler: {', '.join(CRITERIA)}")
    parts = [f"Soru: {record['question']}"]
    if criterion == "faithfulness":
        context = "\n\n".join(f"[{i}]\n{c['text'].strip()}" for i, c in enumerate(record["context"], start=1))
        parts.insert(0, "Sisteme verilen belge parçaları:\n\n" + (context or "(Parça verilmedi.)"))
    else:
        parts.append(f"Referans yanıt: {record['reference_answer']}")
    parts += [f"Sistemin yanıtı: {record['answer']}", INSTRUCTIONS[criterion], OUTPUT_RULE]
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "\n\n".join(parts)}]


_FENCE = re.compile(r"```(?:json)?", re.IGNORECASE)


def parse_judgment(raw: str) -> tuple[int, str]:
    """Ham çıktıdaki tek JSON nesnesi -> (puan, gerekçe). Geçersizse nedenini söyleyen ValueError."""
    text = _FENCE.sub("", raw).strip()
    decoder, found = json.JSONDecoder(), []
    position = text.find("{")
    while position != -1:
        try:
            value, end = decoder.raw_decode(text, position)
        except json.JSONDecodeError:
            position = text.find("{", position + 1)
            continue
        if isinstance(value, dict):
            found.append(value)
        position = text.find("{", end)
    if len(found) != 1:
        raise ValueError("JSON nesnesi bulunamadı" if not found else f"{len(found)} JSON nesnesi var, bir tane olmalı")
    value = found[0]
    score, reason = value.get("puan"), value.get("gerekce")
    if isinstance(score, str) and score.strip() in {"0", "1", "2"}:
        score = int(score.strip())
    if isinstance(score, bool) or score not in SCORES:
        raise ValueError(f'"puan" 0, 1 ya da 2 olmalı, gelen: {score!r}')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('"gerekce" boş olmayan bir metin olmalı')
    return int(score), reason.strip()


def retry_message(error: str) -> str:
    return f"Çıktın geçersizdi: {error}. {OUTPUT_RULE}"


class Judge:
    def __init__(self, llm: LocalLLM, *, max_retries: int = 2):
        if isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("judge.max_retries negatif olmayan bir tam sayı olmalı")
        self.llm, self.max_retries = llm, max_retries

    @classmethod
    def from_config(cls, cfg: dict) -> Judge:
        judge = cfg["judge"]
        if judge["model"] == cfg["llm"]["model"]:
            raise ValueError("Puanlayan model (judge.model) yanıt üreten modelden (llm.model) farklı olmalı")
        # Qwen3'ün düşünme kipi kapalı; şablonu bu anahtarı tanımayan modellerde etkisiz
        llm = LocalLLM(judge["model"], judge["revision"], quantization=judge["quantization"], device=judge["device"],
                       max_new_tokens=judge["max_new_tokens"], temperature=0, seed=cfg["seed"],
                       template_kwargs={"enable_thinking": False}, section="judge")
        return cls(llm, max_retries=judge["max_retries"])

    @property
    def model_name(self) -> str:
        return self.llm.model_name

    def score(self, record: dict[str, Any], criterion: str) -> Judgment:
        reason = skip_reason(record, criterion)
        if reason is not None:
            return Judgment(criterion, None, reason, skipped=True)
        messages = build_messages(record, criterion)
        raws, n_in, n_out, seconds, error = [], 0, 0, 0.0, None
        for _ in range(self.max_retries + 1):
            reply = self.llm.chat(messages)
            raws.append(reply.text)
            n_in, n_out, seconds = n_in + reply.input_tokens, n_out + reply.output_tokens, seconds + reply.seconds
            try:
                score, why = parse_judgment(reply.text)
            except ValueError as problem:
                error = "çıktı max_new_tokens'ta kesildi" if reply.truncated else str(problem)
                messages = [*messages, {"role": "assistant", "content": reply.text},
                            {"role": "user", "content": retry_message(error)}]
                continue
            return Judgment(criterion, score, why, False, tuple(raws), None, n_in, n_out, seconds)
        return Judgment(criterion, None, None, False, tuple(raws), error, n_in, n_out, seconds)

    def score_item(self, record: dict[str, Any]) -> dict[str, Judgment]:
        return {criterion: self.score(record, criterion) for criterion in CRITERIA}
