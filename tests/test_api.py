import pytest
from fastapi.testclient import TestClient

from app import main
from app.repository import create_user

LOGIN = {"email": "admin@example.com", "password": "long-password-123"}
MISSING = "company_" + "0" * 32


@pytest.fixture
def anonymous():
    return TestClient(main.app)


@pytest.fixture
def client(db):
    create_user(db, "Admin", LOGIN["email"], LOGIN["password"], "super_admin")
    db.commit()
    client = TestClient(main.app)
    token = client.post("/auth/login", json=LOGIN).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def upload(client, method, url, text, name="policy.txt"):
    return client.request(method, url, files={"file": (name, text.encode())})


def test_every_company_route_requires_login(anonymous):
    routes = [
        (method, path)
        for path, methods in main.app.openapi()["paths"].items()
        if path.startswith("/companies")
        for method in methods
    ]
    assert len(routes) == 10

    for method, path in routes:
        url = path.format(company_id=MISSING, document_id="doc_x", version=2)
        assert anonymous.request(method, url).status_code == 401, (method, path)


def test_login_rejects_wrong_password(client):
    response = client.post("/auth/login", json=LOGIN | {"password": "wrong"})
    assert response.status_code == 401


def test_company_and_document_flow(client):
    created = client.post("/companies", json={"company_name": "Acme"})
    assert created.status_code == 201
    base = f"/companies/{created.json()['company_id']}"
    assert client.get("/companies").json()["total_companies"] == 1

    uploaded = upload(client, "POST", f"{base}/documents", "Returns within 15 days.")
    assert uploaded.status_code == 201
    document = f"{base}/documents/{uploaded.json()['document_id']}"

    assert upload(client, "PUT", document, "Returns within 45 days.").status_code == 200
    assert client.get(document).json()["active_version"] == 2
    assert client.get(f"{base}/documents").json()["total_documents"] == 1

    chat = client.post(f"{base}/chat", json={"question": "returns within days"})
    assert chat.json()["answer"] == "An answer"
    assert "45 days" in chat.json()["sources"][0]["text"]


def test_error_status_codes(client, company_id):
    assert client.get("/companies/bad-id").status_code == 400
    assert client.get(f"/companies/{MISSING}").status_code == 404
    response = upload(client, "POST", f"/companies/{company_id}/documents", "x", "x.exe")
    assert (response.status_code, response.json()["detail"]) == (400, "Unsupported file type")


@pytest.mark.parametrize("status", ["service_unavailable", "service_configuration_error"])
def test_chat_returns_503_when_ai_is_down(client, company_id, monkeypatch, status):
    monkeypatch.setattr(
        main, "answer_question", lambda *args: {"answer": "Sorry", "status": status}
    )
    response = client.post(f"/companies/{company_id}/chat", json={"question": "Hi"})
    assert (response.status_code, response.json()["detail"]) == (503, "Sorry")


def test_retry_routes(client, company_id, monkeypatch):
    calls = []
    monkeypatch.setattr(main, "get_document", lambda *args: None)
    monkeypatch.setattr(main, "retry_failed_document", lambda *args: calls.append(args))
    monkeypatch.setattr(main, "retry_failed_version", lambda *args: calls.append(args))
    base = f"/companies/{company_id}/documents/doc_1"

    assert client.post(f"{base}/retry").status_code == 200
    assert client.post(f"{base}/versions/4/retry").status_code == 200
    assert calls == [(company_id, "doc_1"), (company_id, "doc_1", 4)]
