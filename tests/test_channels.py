import hashlib
import hmac
import json
from unittest.mock import Mock

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app import channels, main, repository
from app.companies import register_company

URL = "/webhooks/meta"


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setenv("META_VERIFY_TOKEN", "verify-me")
    monkeypatch.setenv("META_APP_SECRET", "meta-secret")
    monkeypatch.setenv("INSTAGRAM_APP_SECRET", "instagram-secret")
    monkeypatch.setenv("CHANNEL_ENCRYPTION_KEY", Fernet.generate_key().decode())


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def graph(monkeypatch):
    """Stands in for Meta's servers and records every request."""
    mock = Mock(return_value=httpx.Response(200, json={}))
    monkeypatch.setattr(channels.httpx, "request", mock)
    return mock


@pytest.fixture
def answers(monkeypatch):
    mock = Mock(return_value={"answer": "Within 15 days."})
    monkeypatch.setattr(channels, "answer_question", mock)
    return mock


@pytest.fixture
def connected(company_id):
    channels.save_account("whatsapp", "PHONE", company_id, "+1 555", "wa-token")
    channels.save_account("instagram", "IG", company_id, "shop", "ig-token")
    return company_id


def post(client, payload, secret="meta-secret"):
    body = json.dumps(payload).encode()
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post(
        URL, content=body, headers={"X-Hub-Signature-256": f"sha256={digest}"}
    )


def whatsapp(phone="PHONE", **message):
    message = {"from": "919999", "id": "wamid.1", "type": "text",
               "text": {"body": "Returns?"}} | message
    value = {"metadata": {"phone_number_id": phone}, "messages": [message]}
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": value}]}]}


def instagram(sender="CUSTOMER", **message):
    event = {"sender": {"id": sender}, "recipient": {"id": "IG"},
             "message": {"mid": "mid.1", "text": "Returns?"} | message}
    return {"object": "instagram", "entry": [{"id": "IG", "messaging": [event]}]}


def sent(graph):
    (method, url), kwargs = graph.call_args
    return url, kwargs["headers"]["Authorization"], kwargs["json"]


def test_webhook_verification(client, monkeypatch):
    params = {"hub.mode": "subscribe", "hub.verify_token": "verify-me",
              "hub.challenge": "1158"}
    response = client.get(URL, params=params)
    assert (response.status_code, response.text) == (200, "1158")
    assert client.get(URL, params=params | {"hub.verify_token": "x"}).status_code == 403

    monkeypatch.delenv("META_VERIFY_TOKEN")
    assert client.get(URL, params=params | {"hub.verify_token": ""}).status_code == 403


def test_unsigned_webhooks_are_rejected(client, connected, graph, answers, monkeypatch):
    assert client.post(URL, json=whatsapp()).status_code == 403
    assert post(client, whatsapp(), secret="wrong").status_code == 403

    monkeypatch.delenv("META_APP_SECRET")
    monkeypatch.delenv("INSTAGRAM_APP_SECRET")
    assert post(client, whatsapp(), secret="").status_code == 403
    answers.assert_not_called()


def test_whatsapp_message_is_answered(client, connected, graph, answers):
    assert post(client, whatsapp()).status_code == 200

    answers.assert_called_once_with(connected, "Returns?")
    url, authorization, body = sent(graph)
    assert url == "https://graph.facebook.com/v27.0/PHONE/messages"
    assert authorization == "Bearer wa-token"
    assert (body["to"], body["text"]["body"]) == ("919999", "Within 15 days.")


def test_whatsapp_customer_without_phone_number(client, connected, graph, answers):
    payload = whatsapp(from_user_id="IN.abc")
    del payload["entry"][0]["changes"][0]["value"]["messages"][0]["from"]
    post(client, payload)

    body = sent(graph)[2]
    assert body["recipient"] == "IN.abc"
    assert "to" not in body


def test_instagram_message_is_answered(client, connected, graph, answers):
    answers.return_value = {"answer": "é" * 900}
    assert post(client, instagram(), secret="instagram-secret").status_code == 200

    url, authorization, body = sent(graph)
    assert url == "https://graph.instagram.com/v27.0/IG/messages"
    assert authorization == "Bearer ig-token"
    assert body["recipient"] == {"id": "CUSTOMER"}
    assert body["message"]["text"] == "é" * 500  # Instagram allows 1000 bytes


def test_repeated_delivery_is_answered_once(client, connected, graph, answers):
    for _ in range(2):
        assert post(client, whatsapp()).status_code == 200
    assert graph.call_count == 1

    post(client, whatsapp(id="WAMID.1"))  # IDs are case-sensitive
    assert graph.call_count == 2


@pytest.mark.parametrize("payload", [
    whatsapp(type="reaction"),
    whatsapp(phone="UNKNOWN"),
    instagram(is_echo=True),
    instagram(is_self=True),
    instagram(is_deleted=True),
    instagram(sender="IG"),
    {"object": "whatsapp_business_account", "entry": [{"changes": [
        {"field": "messages", "value": {"statuses": [{"status": "read"}]}}]}]},
    {"object": "instagram", "entry": [{"messaging": [{"read": {"mid": "m"}}]}]},
    {"object": "page"},
])
def test_other_events_are_ignored(client, connected, graph, answers, payload):
    assert post(client, payload).status_code == 200
    answers.assert_not_called()
    graph.assert_not_called()


def test_inactive_company_is_not_answered(client, connected, graph, answers, db):
    repository.get_company(db, connected).status = "inactive"
    db.commit()
    assert post(client, whatsapp()).status_code == 200
    graph.assert_not_called()


def test_media_gets_a_text_only_notice(client, connected, graph, answers):
    post(client, whatsapp(type="image"))
    assert sent(graph)[2]["text"]["body"] == channels.TEXT_ONLY
    answers.assert_not_called()


def test_failures_do_not_reach_meta(client, connected, graph, answers):
    answers.side_effect = RuntimeError("broken")
    assert post(client, whatsapp()).status_code == 200
    assert sent(graph)[2]["text"]["body"] == channels.SERVICE_UNAVAILABLE

    graph.return_value = httpx.Response(401, json={"error": "expired"})
    assert post(client, whatsapp(id="wamid.2")).status_code == 200


def test_connect_whatsapp(company_id, graph, db):
    graph.return_value = httpx.Response(200, json={"display_phone_number": "+1 555"})
    channels.connect_whatsapp(company_id, "PHONE", "WABA", "secret-token")

    assert graph.call_args.args[1].endswith("/WABA/subscribed_apps")
    account = repository.get_channel_account(db, "whatsapp", "PHONE")
    assert account.company_id == company_id
    assert "secret-token" not in account.access_token
    assert channels.decrypt_token(account.access_token) == "secret-token"


@pytest.mark.parametrize("wrap", [lambda p: p, lambda p: {"data": [p]}])
def test_connect_instagram(company_id, graph, db, wrap):
    graph.return_value = httpx.Response(
        200, json=wrap({"user_id": "IG", "username": "shop"})
    )
    assert channels.connect_instagram(company_id, "token")["display_name"] == "shop"
    assert graph.call_args.kwargs["params"] == {"subscribed_fields": "messages"}


def test_reconnecting_moves_the_account(connected, graph, db):
    other = register_company("Other")["company_id"]
    channels.save_account("whatsapp", "PHONE", other, "+1 555", "new-token")
    account = repository.get_channel_account(db, "whatsapp", "PHONE")
    assert account.company_id == other
    assert channels.decrypt_token(account.access_token) == "new-token"


def test_rejected_token_is_not_saved(company_id, graph, db):
    graph.return_value = httpx.Response(401, json={"error": "expired"})
    with pytest.raises(ValueError, match="401"):
        channels.connect_whatsapp(company_id, "PHONE", "WABA", "bad")
    assert repository.get_channel_account(db, "whatsapp", "PHONE") is None
