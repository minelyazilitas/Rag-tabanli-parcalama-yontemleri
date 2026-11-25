import runpy
from pathlib import Path

from trchunk.core import Document
from trchunk.data.dataset import load_documents, load_questions

SCRIPT = Path(__file__).parent.parent / "scripts" / "make_splits.py"
functions = runpy.run_path(str(SCRIPT))
make_units = functions["make_units"]
split_units = functions["split_units"]
check_splits = functions["check_splits"]


def make_documents():
    # Her kategoriden 5 belge, ikisi aynı kurumdan (DOGUS)
    documents = [Document("DOGUS-A", "", "yapisal"), Document("DOGUS-B", "", "yapisal")]
    for i in range(3):
        documents.append(Document(f"Y{i}", "", "yapisal"))
    for i in range(5):
        documents.append(Document(f"D{i}", "", "duz"))
        documents.append(Document(f"K{i}", "", "karma"))
    return documents


def make_questions(documents):
    questions = []
    for doc in documents:
        questions.append({"qid": f"q-{doc.doc_id}", "doc_id": doc.doc_id, "group_id": f"q-{doc.doc_id}"})
    # Aynı sorunun farklı ifadesi başka bir belgede
    questions.append({"qid": "q-x", "doc_id": "K0", "group_id": "g1"})
    questions.append({"qid": "q-y", "doc_id": "K1", "group_id": "g1"})
    return questions


def split_of(splits, doc_id):
    for name, doc_ids in splits.items():
        if doc_id in doc_ids:
            return name


def test_valid_split():
    documents = make_documents()
    questions = make_questions(documents)
    splits = split_units(make_units(documents, questions))
    assert check_splits(splits, documents, questions) == []


def test_same_source_together():
    documents = make_documents()
    questions = make_questions(documents)
    splits = split_units(make_units(documents, questions))
    assert split_of(splits, "DOGUS-A") == split_of(splits, "DOGUS-B")


def test_same_group_together():
    documents = make_documents()
    questions = make_questions(documents)
    splits = split_units(make_units(documents, questions))
    assert split_of(splits, "K0") == split_of(splits, "K1")


def test_same_seed_same_result():
    documents = make_documents()
    questions = make_questions(documents)
    first = split_units(make_units(documents, questions), seed=7)
    second = split_units(make_units(documents, questions), seed=7)
    assert first == second


def test_check_finds_errors():
    documents = make_documents()
    questions = make_questions(documents)
    splits = {"train": ["K0", "D0"], "validation": ["K0"], "test": ["K1"]}
    errors = check_splits(splits, documents, questions)
    assert any("hem train hem validation" in e for e in errors)
    assert any("g1 grubunun" in e for e in errors)
    assert any("hiçbir kümede değil" in e for e in errors)
    assert any("test kümesinde hiç yapisal" in e for e in errors)


def test_source_of_long_names():
    # Çok parçalı belge adları ve farklı adla başlayan aynı kurum belgeleri
    source_of = functions["source_of"]
    assert source_of("WEB-TPD-OKB") == source_of("WEB-TPD-SOSYALFOBI")
    assert source_of("MTSK") == source_of("MEB-ACIKOGRETIM")
    assert source_of("WEB-AWS-SINIRAGI") != source_of("WEB-TPD-OKB")


def test_check_finds_source_error():
    documents = make_documents()
    questions = make_questions(documents)
    splits = split_units(make_units(documents, questions))
    # DOGUS-B'yi bilerek başka kümeye taşıyoruz
    first = split_of(splits, "DOGUS-B")
    other = "test" if first != "test" else "train"
    splits[first].remove("DOGUS-B")
    splits[other].append("DOGUS-B")
    errors = check_splits(splits, documents, questions)
    assert any("Doğuş Üniversitesi belgeleri farklı kümelerde" in e for e in errors)


def test_real_data_sources_together():
    documents = load_documents()
    questions = load_questions()
    splits = split_units(make_units(documents, questions))
    assert check_splits(splits, documents, questions) == []
    assert split_of(splits, "WEB-TPD-OKB") == split_of(splits, "WEB-TPD-SOSYALFOBI")
    assert split_of(splits, "MTSK") == split_of(splits, "MEB-ACIKOGRETIM")
