# Bu dosya modelin yanıtının "bilgi yok" türünde bir kaçınma olup olmadığını bulur (#36).
# Önce kalıplara bakıyoruz. Yanıt hem kaçınma cümlesi hem de başka bilgi içeriyorsa karar veremiyoruz,
# o zaman judge verildiyse ona soruyoruz, verilmediyse None (belirsiz) dönüyor.
# Sonra cevapsız sorularda doğru kaçınma ve cevaplı sorularda yanlışlıkla kaçınma oranlarını hesaplıyoruz.

import re
from collections.abc import Callable
from typing import Any

from trchunk.generation.answer import NO_ANSWER

# Olumsuz fiiller. Sonundaki \w* ile "belirtilmemiştir", "bulunmamaktadır" gibi ekli halleri de yakalıyoruz.
NEGATIVE = (r"(yok|yoktur|bulunmuyor|bulunmamakta\w*|yer almıyor|yer almamakta\w*|verilmemiş\w*|verilmemekte\w*"
            r"|belirtilmemiş\w*|belirtilmemekte\w*|yazmıyor|geçmiyor|mevcut değil\w*)")

# Yanıtta bu kalıplardan biri varsa model kaçınıyor olabilir
ABSTENTION_PATTERNS = [
    # "bilgi yok", "yanıtı bulunmamaktadır", "cevap yer almıyor", "bilgi verilmemiş" gibi
    re.compile(r"\b(bilgi|bilgisi|yanıt|yanıtı|cevap|cevabı)\b[\w\s,]{0,40}?\b" + NEGATIVE + r"(?!\w)"),
    # "parçalarda belirtilmemiş", "belgede yer almıyor" gibi
    re.compile(r"\b(belgede|belgelerde|parçalarda|metinde|kaynaklarda|bilgilerde)\b[\w\s,]{0,40}?\b" + NEGATIVE + r"(?!\w)"),
    # "yanıt veremiyorum", "cevap verilemez" gibi
    re.compile(r"\b(yanıt|cevap)\w*\s+(vere|verile)m\w*"),
]

# "Sınav günü belirtilmemiştir." gibi tek başına belirtilmemiş. Öznesi olmadığı için daha zayıf bir işaret,
# "Staj 20 gündür, ücreti belirtilmemiştir." gibi virgülle başka bilginin yanında gelebiliyor.
NOT_STATED = re.compile(r"\b(belirtilmemiş\w*|belirtilmemekte\w*)")

# Kaçınma cümlesinden sonra bunlar gelirse model yine de bir şey söylüyor demektir
CONTRAST_WORDS = re.compile(r"\b(ancak|fakat|ama|lakin|yine de|bununla birlikte|buna rağmen)\b")


def normalize(text: str) -> str:
    # Türkçede büyük İ ve I'nın küçüğü farklı, lower() bunu doğru yapmıyor
    text = text.replace("İ", "i").replace("I", "ı").lower()
    text = re.sub(r"[*_`\"'“”‘’]", "", text)  # markdown işaretleri ve tırnaklar
    return re.sub(r"\s+", " ", text).strip()


def sentence_count(text: str) -> int:
    return len([s for s in re.split(r"[.!?]+", text) if s.strip()])


def is_abstention(text: str | None, judge: Callable[[str], bool] | None = None) -> bool | None:
    text = normalize(text or "")
    # Boş yanıt bir kaçınma cümlesi değil
    if not text:
        return False
    if text.rstrip(".") == normalize(NO_ANSWER).rstrip("."):
        return True
    strong = any(p.search(text) for p in ABSTENTION_PATTERNS)
    if not strong and not NOT_STATED.search(text):
        return False
    # Tek cümlelik ve "ancak" gibi bir devamı olmayan "bilgi yok" yanıtı açıkça kaçınma.
    # Yalnız "belirtilmemiş" varsa cümlede virgülle ayrılmış başka bir bilgi de olmamalı.
    if sentence_count(text) == 1 and not CONTRAST_WORDS.search(text) and (strong or "," not in text):
        return True
    # Kaçınma cümlesinin yanında başka bilgi de var, kalıpla karar veremiyoruz
    if judge is None:
        return None
    return bool(judge(text))


def rate(part: int, total: int) -> float | None:
    return part / total if total else None


def abstention_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    # rows: her soru için question_type ve abstained (True, False ya da None) olan sözlükler.
    # evidence_in_context varsa cevaplı sorularda kanıtı bağlamda olanlar ayrıca sayılıyor.
    unanswerable = [r for r in rows if r["question_type"] == "cevapsiz"]
    answerable = [r for r in rows if r["question_type"] != "cevapsiz"]
    # Belirsiz yanıtlar oranlara katılmıyor, sayısı ayrı yazılıyor
    decided_unanswerable = [r for r in unanswerable if r["abstained"] is not None]
    decided_answerable = [r for r in answerable if r["abstained"] is not None]
    with_evidence = [r for r in decided_answerable if r.get("evidence_in_context")]
    correct = sum(r["abstained"] for r in decided_unanswerable)
    false = sum(r["abstained"] for r in decided_answerable)
    false_with_evidence = sum(r["abstained"] for r in with_evidence)
    return {
        "unanswerable_questions": len(unanswerable),
        "correct_abstentions": correct,
        "correct_abstention_rate": rate(correct, len(decided_unanswerable)),
        "answerable_questions": len(answerable),
        "false_abstentions": false,
        "false_abstention_rate": rate(false, len(decided_answerable)),
        "answerable_with_evidence": len(with_evidence),
        "false_abstention_rate_with_evidence": rate(false_with_evidence, len(with_evidence)),
        "undecided_answers": sum(r["abstained"] is None for r in rows),
    }
