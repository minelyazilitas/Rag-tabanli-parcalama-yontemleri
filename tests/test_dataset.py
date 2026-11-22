import pytest

from trchunk.core import Document
from trchunk.data.dataset import load_documents, load_questions


def test_belgeler_document_olarak_okunuyor(tmp_path):
    (tmp_path / "a.txt").write_text("Madde 1 - Deneme metni.", encoding="utf-8")
    row = '{"doc_id": "a", "category": "yapisal", "source": "a.pdf", "text_path": "a.txt"}\n'
    (tmp_path / "documents.jsonl").write_text(row, encoding="utf-8")

    docs = load_documents(tmp_path / "documents.jsonl")
    assert len(docs) == 1
    assert isinstance(docs[0], Document)
    assert docs[0].doc_id == "a"
    assert docs[0].category == "yapisal"
    assert docs[0].text == "Madde 1 - Deneme metni."
    assert docs[0].metadata["source"] == "a.pdf"


def test_sorular_okunuyor(tmp_path):
    row = '{"qid": "q1", "doc_id": "a", "question": "?", "question_type": "cevapsiz", "answer": "", "evidence": [], "group_id": "g1"}\n'
    (tmp_path / "questions.jsonl").write_text(row + "\n", encoding="utf-8")

    questions = load_questions(tmp_path / "questions.jsonl")
    assert len(questions) == 1
    assert questions[0]["qid"] == "q1"
    assert questions[0]["evidence"] == []


def test_bilinmeyen_kategori_hata_verir(tmp_path):
    (tmp_path / "a.txt").write_text("deneme", encoding="utf-8")
    row = '{"doc_id": "a", "category": "roman", "source": "a.pdf", "text_path": "a.txt"}\n'
    (tmp_path / "documents.jsonl").write_text(row, encoding="utf-8")
    with pytest.raises(ValueError):
        load_documents(tmp_path / "documents.jsonl")


def test_bilinmeyen_soru_tipi_hata_verir(tmp_path):
    row = '{"qid": "q1", "doc_id": "a", "question": "?", "question_type": "kolay", "answer": "", "evidence": [], "group_id": "g1"}\n'
    (tmp_path / "questions.jsonl").write_text(row, encoding="utf-8")
    with pytest.raises(ValueError):
        load_questions(tmp_path / "questions.jsonl")
