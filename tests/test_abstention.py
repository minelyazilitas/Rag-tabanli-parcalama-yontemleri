import json

import pytest
from conftest import cfg_for, read_csv

from trchunk import run as runner
from trchunk.evaluation.abstention import abstention_metrics, is_abstention
from trchunk.generation import NO_ANSWER, Answer


@pytest.mark.parametrize("text", [
    NO_ANSWER,
    "BELGEDE BU BİLGİ YOK",
    "**Belgede bu bilgi yok.**",
    "  Belgede   bu bilgi yok  ",
    "Parçalarda bu konuda bilgi bulunmamaktadır.",
    "Sorunun yanıtı belgede yer almıyor.",
    "Bu konuda bilgi yoktur.",
    "Yurt bilgisi verilmemiş.",
    "Sınav günü belirtilmemiştir.",
    "Parçalarda bu sorunun yanıtı açıkça yazmıyor.",
    "Bu soruya belgelere dayanarak yanıt veremiyorum.",
    "Bu soruya yanıt verilemez.",
])
def test_abstention_patterns(text):
    assert is_abstention(text) is True


@pytest.mark.parametrize("text", [
    "Staj 20 iş günüdür.",
    "Hayır, öğrenciye ek süre verilmez.",
    # İçinde "yok" ya da "bilgi" geçen gerçek yanıtlar kaçınma sayılmamalı
    "Öğrenci kayıt yaptırmazsa hakkı yok olur.",
    "Bilginin yokluğunda karar kurul tarafından verilir.",
    "Parçalarda bulunan bilgiye göre staj 20 gündür.",
    "Bu bilgi belgede bulunmuştur.",
    "Komisyon itiraza 15 gün içinde yanıt verir.",
    "",
    None,
])
def test_real_answers_are_not_abstention(text):
    assert is_abstention(text) is False


@pytest.mark.parametrize("text", [
    "Belgede bu bilgi yok. Ancak staj 20 gündür.",
    "Ders saatleri belirtilmemiş, ancak dönem 14 haftadır.",
    # Tek cümle ama virgülden önce gerçek bir bilgi var
    "Staj süresi 20 iş günüdür, staj ücreti belirtilmemiştir.",
])
def test_mixed_answer_is_undecided_without_judge(text):
    assert is_abstention(text) is None


def test_mixed_answer_asks_judge():
    asked = []

    def judge(text):
        asked.append(text)
        return False

    assert is_abstention("Belgede bu bilgi yok. Ancak staj 20 gündür.", judge=judge) is False
    assert is_abstention("Belgede bu bilgi yok. Yine de kurula sorun.", judge=lambda text: True) is True
    # Kalıpla karar verilebilen yanıtlarda judge çağrılmamalı
    is_abstention(NO_ANSWER, judge=judge)
    is_abstention("Staj 20 iş günüdür.", judge=judge)
    assert asked == ["belgede bu bilgi yok. ancak staj 20 gündür."]


def row(question_type, abstained, evidence_in_context=False):
    return {"question_type": question_type, "abstained": abstained, "evidence_in_context": evidence_in_context}


def test_metrics_counts_and_rates():
    rows = [
        row("cevapsiz", True), row("cevapsiz", True), row("cevapsiz", False), row("cevapsiz", None),
        row("tek_parca", False, True), row("tek_parca", True, True), row("cok_cumle", True), row("cok_cumle", False),
    ]
    m = abstention_metrics(rows)
    assert m["unanswerable_questions"] == 4 and m["correct_abstentions"] == 2
    # Belirsiz yanıt orana katılmıyor: 2/3
    assert m["correct_abstention_rate"] == pytest.approx(2 / 3)
    assert m["answerable_questions"] == 4 and m["false_abstentions"] == 2
    assert m["false_abstention_rate"] == pytest.approx(0.5)
    assert m["answerable_with_evidence"] == 2
    assert m["false_abstention_rate_with_evidence"] == pytest.approx(0.5)
    assert m["undecided_answers"] == 1


def test_metrics_without_questions_give_none():
    m = abstention_metrics([row("tek_parca", False)])
    assert m["correct_abstention_rate"] is None and m["unanswerable_questions"] == 0
    assert m["false_abstention_rate_with_evidence"] is None
    m = abstention_metrics([row("cevapsiz", None)])
    assert m["correct_abstention_rate"] is None and m["undecided_answers"] == 1
    assert abstention_metrics([])["false_abstention_rate"] is None


class FixedGenerator:
    # Model yüklemeden her soruya önceden belirlenmiş yanıtı veriyor
    ANSWERS = {
        "Kayıt ne zaman?": "Kayıt eylülde yapılır.",
        "Staj kaç gün?": NO_ANSWER,
        "Mezuniyet şartı?": "Belgede bu bilgi yok. Ancak 240 AKTS gerekir.",
        "Yurt var mı?": NO_ANSWER,
    }

    def load(self):
        pass

    # Koşucu yanıtlardan sonra bunu çağırıyor
    def unload(self):
        pass

    def answer(self, question, chunks):
        text = self.ANSWERS[question]
        return Answer(text, text, (), 10, 5, 0.01, False)


def test_runner_adds_abstention_columns(data_dir, tmp_path, fakes, monkeypatch):
    monkeypatch.setattr(runner.AnswerGenerator, "from_config", lambda cfg: FixedGenerator())
    out = runner.run(cfg_for(**{"llm.enabled": "true"}), "val", data_dir=data_dir, output_root=tmp_path)
    rows = {r["qid"]: r for r in read_csv(out / "per_question.csv")}
    assert [rows[q]["abstained"] for q in ("v1", "v2", "v3", "v4")] == ["False", "True", "", "True"]
    answers = [json.loads(line) for line in (out / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [a["abstained"] for a in answers] == [False, True, None, True]

    summary = read_csv(out / "summary.csv")[0]
    assert summary["unanswerable_questions"] == "1" and summary["correct_abstentions"] == "1"
    assert float(summary["correct_abstention_rate"]) == 1.0
    # v1 ve v2 karar verilmiş cevaplı sorular, v2'de yanlışlıkla kaçınmış; v3 belirsiz
    assert summary["answerable_questions"] == "3" and summary["false_abstentions"] == "1"
    assert float(summary["false_abstention_rate"]) == 0.5
    assert summary["undecided_answers"] == "1"
    # Kanıtı bağlamda olan sorular retrieval sonucundan geliyor
    in_context = [q for q in ("v1", "v2") if rows[q]["evidence_recall_at_5"] == "1.0"]
    assert in_context and summary["answerable_with_evidence"] == str(len(in_context))


def test_runner_without_llm_leaves_abstention_empty(data_dir, tmp_path, fakes):
    out = runner.run(cfg_for(), "val", data_dir=data_dir, output_root=tmp_path)
    summary = read_csv(out / "summary.csv")[0]
    assert summary["correct_abstention_rate"] == summary["false_abstention_rate"] == summary["undecided_answers"] == ""
    assert "abstained" not in read_csv(out / "per_question.csv")[0]
