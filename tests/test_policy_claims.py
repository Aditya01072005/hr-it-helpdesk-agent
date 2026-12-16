import json

import pytest

from app.rag import answer_generator as generator
from app.rag.document_loader import load_policy_documents


@pytest.fixture
def answer(monkeypatch):
    chunks = {
        chunk["id"]: {"text": chunk["text"], **chunk["metadata"]}
        for chunk in load_policy_documents()
    }

    def run(question, claim, ids, *, supported=True):
        docs = [chunks[key] for key in ids]
        monkeypatch.setattr(generator, "retrieve_relevant_documents", lambda query: docs)
        monkeypatch.setattr(generator, "generate_response", lambda **kwargs: json.dumps({
            "supported": supported, "answer": claim, "source_ids": list(range(1, len(ids) + 1))
        }))
        return generator.generate_policy_answer(question)

    return run


@pytest.mark.parametrize("question,claim,ids,expected", [
    ("What are the WFH core working hours?", "Core hours are 1 PM to 4 PM IST.",
     ["HR-003-1", "HR-002-3", "HR-002-4"],
     "Employees must remain available during core working hours from 10 AM to 4 PM IST."),
    ("How much notice is required for annual leave?", "Apply 3 calendar days ahead.",
     ["HR-001-3", "HR-001-2"], "Employees must apply at least 3 working days in advance."),
    ("What is the annual leave notice period?", "Apply 20 working days in advance.",
     ["HR-001-2"], "Employees must apply at least 3 working days in advance."),
    ("What is the domestic hotel reimbursement?", "Hotels are covered up to INR 800 per night.",
     ["HR-005-4", "HR-005-3"], "Domestic hotel reimbursement is limited to INR 4000 per night."),
    ("What is the domestic hotel reimbursement?", "The cap is INR 4000 per month.",
     ["HR-005-3"], "Domestic hotel reimbursement is limited to INR 4000 per night."),
    ("What is the response target for high priority incidents?", "High priority incidents: 8 working hours.",
     ["IT-005-3"], "High priority incidents: 2 hours."),
    ("How many failed attempts lock an account?", "Accounts lock after three failed attempts.",
     ["IT-001-4"], "Accounts are temporarily locked after 5 consecutive failed attempts."),
])
def test_corrects_quantity_in_context(answer, question, claim, ids, expected):
    result = answer(question, claim, ids)
    assert result["supported"]
    assert result["answer"] == expected
    assert len(result["sources"]) == 1
    source = result["sources"][0]
    assert source["policy_id"] + "-" + source["section"].split(".")[0] == ids[-1]


def test_preserves_verified_claim(answer):
    claim = "Employees receive 20 days of annual leave per calendar year."
    result = answer("How many annual leaves do employees get?", claim, ["HR-001-2"])
    assert result["answer"] == claim


def test_no_evidence(answer):
    for supported in [True, False]:
        result = answer("What is the dental allowance?", "INR 50", ["HR-001-2"],
                        supported=supported)
        assert result == {"answer": generator.NO_ANSWER, "supported": False, "sources": []}


def test_approval_duration_cannot_support_working_hours(answer):
    result = answer("What are the WFH working hours?", "1 PM to 4 PM IST.", ["HR-002-3"])
    assert not result["supported"]
    assert result["sources"] == []


def test_general_policy_keeps_related_conditions(answer):
    result = answer("Can I work from home?", "You may work from home for 8 days.",
                    ["HR-002-1", "HR-002-2", "HR-002-3", "HR-002-4", "HR-003-1"])
    for term in ["probation", "2 days per week", "24 hours", "manager", "10 AM to 4 PM IST"]:
        assert term in result["answer"]
    assert len(result["sources"]) == 4
    assert all(source["policy_id"] == "HR-002" for source in result["sources"])
