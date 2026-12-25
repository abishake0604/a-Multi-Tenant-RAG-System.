from unittest.mock import Mock

import httpx
import pytest
from google.genai import errors

from app import documents, llm, rag
from app.companies import register_company

QUESTION = "When can customers return products?"


def api_error(code):
    return errors.APIError(code, {"error": {"code": code, "message": "x", "status": "X"}})


@pytest.fixture
def gemini(monkeypatch):
    mock = Mock(return_value="Within 15 days.")
    monkeypatch.setattr(llm, "generate_response", mock)
    return mock


@pytest.fixture
def indexed_company(company_id, fixtures):
    documents.upload_and_process_document(company_id, fixtures / "policy_v1.txt")
    return company_id


def test_answer_uses_company_documents(indexed_company, gemini):
    result = rag.answer_question(indexed_company, QUESTION)

    assert result["answer"] == "Within 15 days."
    assert len(result["sources"]) == 1
    system, user = gemini.call_args.args[0]
    assert system["content"] == rag.ANSWER_PROMPT
    assert "within 15 days of delivery" in user["content"]
    assert QUESTION in user["content"]


def test_other_companies_documents_are_never_used(indexed_company, gemini):
    other = register_company("Other")["company_id"]
    result = rag.answer_question(other, QUESTION)

    assert result["answer"] == rag.NO_ANSWER
    assert result["sources"] == []
    gemini.assert_not_called()


def test_unmatched_question_is_rewritten_and_searched_again(
    indexed_company, gemini, monkeypatch
):
    monkeypatch.setattr(rag, "generate_response", lambda messages: QUESTION)
    assert len(rag.answer_question(indexed_company, "zzqx")["sources"]) == 1


@pytest.mark.parametrize("error, status, attempts", [
    (api_error(400), "service_configuration_error", 1),
    (api_error(401), "service_configuration_error", 1),
    (api_error(403), "service_configuration_error", 1),
    (api_error(404), "service_configuration_error", 1),
    (api_error(429), "service_unavailable", 3),
    (api_error(503), "service_unavailable", 3),
    (httpx.ConnectError("Connection failed"), "service_unavailable", 3),
    (httpx.ReadTimeout("Timed out"), "service_unavailable", 3),
])
def test_ai_errors_become_polite_answers(indexed_company, gemini, error, status, attempts):
    gemini.side_effect = error
    result = rag.answer_question(indexed_company, QUESTION)

    assert result["status"] == status
    assert result["sources"] == []
    assert gemini.call_count == attempts


def test_retry_recovers_from_temporary_errors(gemini):
    gemini.side_effect = [api_error(503), httpx.ConnectError("x"), "Recovered"]

    assert llm.generate_response_with_retry([]) == "Recovered"
    assert gemini.call_count == 3
