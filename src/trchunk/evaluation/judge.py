"""LLM-as-a-Judge: üretilen yanıtları ayrı bir modelle üç ölçütte puanlar (#35).

    judge = Judge.from_config(load_config())
    scores = judge.score_item(record)       # record: answers.jsonl satırı (koşucu yazar)
    scores["correctness"].score             # 0, 1, 2 ya da None (atlandı / puan alınamadı)

Ölçütler, her biri ayrı istek (0-2, üçünde de 2 en iyi; insan formu #43 aynı ölçeği kullanır):
- correctness  (doğruluk): yanıt referans yanıtla çelişiyor mu, soruyu yanıtlıyor mu. Bağlam gösterilmez.
               Cevapsız sorularda referans "belgede cevap yok"tur; bilginin olmadığını söyleyen yanıt doğrudur.
- completeness (bilgi tamlığı; istemde "EKSİK BİLGİ" başlığıyla): sorunun istediği bilgilerin (referansa göre)
               ne kadarı yanıtta var, 2 = eksik yok. Cevapsız sorularda atlanır.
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


_FENCED = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.IGNORECASE | re.DOTALL)


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    duplicated = sorted({key for key in keys if keys.count(key) > 1})
    if duplicated:
        raise ValueError(f"aynı anahtar birden fazla kez var: {', '.join(duplicated)}")
    return dict(pairs)


def parse_judgment(raw: str) -> tuple[int, str]:
    """Çıktı -> (puan, gerekçe). Geçersizse nedenini söyleyen ValueError (bu metin modele geri gönderilir).

    Çıktının tamamı tek bir JSON nesnesi olmalı (isteğe bağlı ```json çiti içinde). Öncesinde ya da sonrasında
    metin, ikinci ya da yarım kalmış nesne, kapanmamış dış nesne veya tekrar eden anahtar varsa hangisinin
    modelin kararı olduğu belirsizdir; puan seçilmez, yeniden sorulur (#148). Train'deki 992 gerçek çıktının
    990'ı bu biçimde geldi, kalan 2'si zaten bozuktu.
    """
    text = raw.strip()
    fenced = _FENCED.match(text)
    if fenced:
        text = fenced.group(1)
    try:
        value = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except json.JSONDecodeError as problem:
        if problem.msg == "Extra data":
            raise ValueError("JSON nesnesinden sonra fazladan metin var; yalnız tek bir nesne yaz") from None
        raise ValueError("çıktı tek bir geçerli JSON nesnesi değil (yarım ya da bozuk)") from None
    if not isinstance(value, dict):
        raise ValueError("çıktı bir JSON nesnesi olmalı")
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


JUDGE_KEYS = ("model", "revision", "quantization", "device", "max_new_tokens", "max_retries")


def judge_enabled(cfg: dict[str, Any]) -> bool:
    """judge bölümü olmayan ayar (#35 öncesi koşu ve protokol kayıtları) kapalı sayılır.

    Bölüm varsa enabled açıkça true ya da false olmalı; açıksa eksik alan Judge.from_config'te hata verir.
    """
    section = cfg.get("judge")
    if section is None:
        return False
    if not isinstance(section, dict) or not isinstance(section.get("enabled"), bool):
        raise ValueError("judge.enabled true ya da false olmalı")
    return section["enabled"]


class Judge:
    def __init__(self, llm: LocalLLM, *, max_retries: int = 2):
        if isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("judge.max_retries negatif olmayan bir tam sayı olmalı")
        self.llm, self.max_retries = llm, max_retries

    @classmethod
    def from_config(cls, cfg: dict, *, generator_model: str | None) -> Judge:
        """generator_model: yanıtları üreten model. Koşucu kendi üretecini verir. Sonradan puanlamada (CLI)
        None verilir; üreteç her klasörün kendi config.yaml'ından denetlenir (check_folder), güncel ayardan değil."""
        judge = cfg.get("judge")
        if not isinstance(judge, dict):
            raise ValueError("Ayarda judge bölümü yok")
        missing = [key for key in JUDGE_KEYS if key not in judge]
        if missing:
            raise ValueError(f"judge bölümünde eksik alan: {', '.join(missing)}")
        if generator_model is not None and judge["model"] == generator_model:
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
