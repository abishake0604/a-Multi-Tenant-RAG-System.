import pytest

from app import documents, rag
from app.extraction import chunk_text, load_document
from app.storage import read_json


def fail(*args, **kwargs):
    raise RuntimeError("Simulated failure")


@pytest.fixture
def document_id(company_id, fixtures):
    result = documents.upload_and_process_document(company_id, fixtures / "policy_v1.txt")
    return result["document_id"]


def search(company_id):
    found = rag.retrieve_documents(company_id, "When can customers return products?")
    return [result["text"] for result in found]


def test_chunks_overlap_and_cover_the_text():
    words = [str(number) for number in range(400)]
    chunks = [chunk.split() for chunk in chunk_text(" ".join(words))]

    assert [len(chunk) for chunk in chunks] == [150, 150, 150, 40]
    assert chunks[0][-30:] == chunks[1][:30]
    assert chunks[-1][-1] == "399"
    with pytest.raises(ValueError):
        chunk_text("text", chunk_size=10, overlap=10)


def test_load_document(tmp_path):
    table = tmp_path / "prices.csv"
    table.write_text("item,price\nlaptop,10\nphone,\n")
    assert load_document(table).startswith("item: laptop | price: 10")

    empty = tmp_path / "empty.txt"
    empty.write_text("  ")
    with pytest.raises(ValueError, match="No readable text"):
        load_document(empty)


def test_upload_indexes_the_document(company_id, document_id):
    document = documents.get_document(company_id, document_id)

    assert document["status"] == "indexed"
    assert document["active_version"] == 1
    assert document["chunk_count"] == document["embedding_count"] == 1
    assert "15 days" in search(company_id)[0]


@pytest.mark.parametrize("function, stage", [
    ("load_document", "extraction"),
    ("chunk_text", "chunking"),
    ("generate_embeddings", "indexing"),
])
def test_failed_upload_can_be_retried(company_id, fixtures, monkeypatch, function, stage):
    with monkeypatch.context() as patch:
        patch.setattr(documents, function, fail)
        with pytest.raises(RuntimeError):
            documents.upload_and_process_document(company_id, fixtures / "support_hours.txt")

    failed = documents.list_documents(company_id)[0]
    assert (failed["status"], failed["failed_stage"]) == ("failed", stage)
    assert failed["failed_at"]

    documents.retry_failed_document(company_id, failed["document_id"])

    recovered = documents.get_document(company_id, failed["document_id"])
    assert recovered["status"] == "indexed"
    assert recovered["recovered_at"]
    assert "failed_stage" not in recovered and "failed_at" not in recovered
    with pytest.raises(ValueError, match="Only failed documents"):
        documents.retry_failed_document(company_id, failed["document_id"])


def test_update_replaces_the_searchable_version(company_id, document_id, fixtures):
    result = documents.update_document(company_id, document_id, fixtures / "policy_v2.txt")

    assert (result["previous_version"], result["active_version"]) == (1, 2)
    assert result["cleanup_status"] == "completed"
    assert documents.get_document(company_id, document_id)["active_version"] == 2
    texts = search(company_id)
    assert len(texts) == 1 and "45 days" in texts[0]


def test_failed_update_keeps_the_old_version_active(
    company_id, document_id, fixtures, monkeypatch
):
    with monkeypatch.context() as patch:
        patch.setattr(documents, "generate_embeddings", fail)
        with pytest.raises(RuntimeError):
            documents.update_document(company_id, document_id, fixtures / "policy_v2.txt")

    failed = read_json(documents.version_path(company_id, document_id, 2))
    assert failed["status"] == "failed" and failed["failed_at"]
    active = documents.get_document(company_id, document_id)
    assert (active["active_version"], active["status"]) == (1, "indexed")
    assert "15 days" in search(company_id)[0]

    result = documents.retry_failed_version(company_id, document_id, 2)

    assert result["active_version"] == 2
    recovered = documents.get_document(company_id, document_id)
    assert recovered["recovered_at"] and "failed_at" not in recovered
    assert "45 days" in search(company_id)[0]
