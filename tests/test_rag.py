import re

from app.rag.document_loader import load_policy_documents
from app.rag.retriever import retrieve_relevant_documents
from app.rag.answer_generator import generate_policy_answer


def test_document_loading():
    documents = load_policy_documents()
    assert len(documents) == 46


def test_unique_chunk_ids():
    documents = load_policy_documents()
    ids = [doc["id"] for doc in documents]
    assert len(ids) == len(set(ids))


def test_policy_retrieval():
    results = retrieve_relevant_documents(
        "How many annual leaves do employees get?"
    )
    assert results
    assert results[0]["policy_id"] == "HR-001"


def test_irrelevant_retrieval():
    results = retrieve_relevant_documents(
        "Who won the cricket world cup?"
    )
    assert results == []


def test_annual_leave_answer():
    result = generate_policy_answer(
        "How many annual leaves do employees get?"
    )

    assert result["supported"] is True
    assert re.search(r"\b20 days\b", result["answer"])
    assert re.search(r"(?<![\d.])3 working days", result["answer"])
    assert any(
        source["policy_id"] == "HR-001"
        and source["section"] == "2. Annual Leave"
        for source in result["sources"]
    )


def test_wfh_answer():
    result = generate_policy_answer(
        "Can I work from home?"
    )

    answer = result["answer"].lower()

    assert result["supported"] is True
    assert "24 hours" in answer
    assert "2 days" in answer
    assert "manager" in answer
    assert "probation" in answer
    assert any(
        source["section"] == "3. Approval"
        and source["policy_id"] == "HR-002"
        for source in result["sources"]
    )


def test_unsupported_policy():
    result = generate_policy_answer(
        "What is the maternity leave policy?"
    )

    assert result["supported"] is False
    assert result["sources"] == []