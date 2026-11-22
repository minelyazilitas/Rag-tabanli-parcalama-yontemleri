import json
import runpy
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "validate_dataset.py"
find_errors = runpy.run_path(str(SCRIPT))["find_errors"]

TEXT = "Madde 1 - Ders kayıtları ilk hafta yapılır.\n\nMadde 2 - Geç kayıt için dilekçe verilir."


def make_files(tmp_path, questions):
    (tmp_path / "a.txt").write_text(TEXT, encoding="utf-8")
    doc = {"doc_id": "a", "category": "yapisal", "source": "a.pdf", "text_path": "a.txt"}
    (tmp_path / "documents.jsonl").write_text(json.dumps(doc) + "\n", encoding="utf-8")
    lines = []
    for q in questions:
        lines.append(q if isinstance(q, str) else json.dumps(q, ensure_ascii=False))
    (tmp_path / "questions.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp_path / "documents.jsonl", tmp_path / "questions.jsonl"


def question(qid, question_type="tek_parca", evidence=None, doc_id="a"):
    if evidence is None:
        evidence = [{"start": 10, "end": 43}]  # "Ders kayıtları ilk hafta yapılır."
    return {"qid": qid, "doc_id": doc_id, "question": "?", "question_type": question_type,
            "answer": "", "evidence": evidence, "group_id": qid}


def test_valid_file(tmp_path):
    docs, questions = make_files(tmp_path, [question("q1"), question("q2", "cevapsiz", [])])
    assert find_errors(docs, questions) == []


def test_broken_file(tmp_path):
    rows = [
        question("q1"),
        question("q2", evidence=[{"start": 30, "end": 500}]),  # metnin dışına taşıyor
        question("q3", evidence=[{"start": 20, "end": 10}]),  # başlangıç bitişten büyük
        question("q4", evidence=[{"start": 43, "end": 45}]),  # sadece boşluk
        question("q5", "cevapsiz"),  # cevapsız ama kanıt var
        question("q6", evidence=[]),  # kanıt yok
        question("q1"),  # tekrarlanan qid
        question("q8", doc_id="b"),  # olmayan belge
        "{bozuk satır",
    ]
    docs, questions = make_files(tmp_path, rows)
    errors = find_errors(docs, questions)

    assert len(errors) == 8
    assert "2. satır" in errors[0] and "dışına taşıyor" in errors[0]
    assert "3. satır" in errors[1] and "küçük olmalı" in errors[1]
    assert "4. satır" in errors[2] and "boş" in errors[2]
    assert "5. satır" in errors[3] and "cevapsız" in errors[3]
    assert "6. satır" in errors[4] and "kanıt yok" in errors[4]
    assert "7. satır" in errors[5] and "daha önce" in errors[5]
    assert "8. satır" in errors[6] and "belge yok" in errors[6]
    assert "9. satır" in errors[7] and "JSON" in errors[7]


def test_missing_field(tmp_path):
    row = question("q1")
    del row["answer"]
    docs, questions = make_files(tmp_path, [row])
    errors = find_errors(docs, questions)
    assert len(errors) == 1
    assert "'answer' alanı yok" in errors[0]
