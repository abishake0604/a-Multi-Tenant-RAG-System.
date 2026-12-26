"""WhatsApp and Instagram: Meta webhook, message parsing and replies.

Meta posts customer messages for every connected account to one webhook. The
receiving account decides which company's documents answer the message.
"""
import hashlib
import hmac
import json
import logging
import os
from dataclasses import dataclass

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app import repository
from app.database import SessionLocal, get_db
from app.rag import SERVICE_UNAVAILABLE, answer_question

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

GRAPH_VERSION = os.getenv("META_GRAPH_VERSION") or "v27.0"
GRAPH_HOSTS = {
    "whatsapp": "https://graph.facebook.com",
    "instagram": "https://graph.instagram.com",
}
MAX_QUESTION_LENGTH = 2000
WHATSAPP_MAX_CHARACTERS = 4096
INSTAGRAM_MAX_BYTES = 1000

TEXT_ONLY = "I can only read text messages at the moment. Please type your question."
WHATSAPP_MEDIA = {
    "audio", "contacts", "document", "image", "location", "sticker", "video",
}


@dataclass(frozen=True)
class IncomingMessage:
    channel: str
    account_id: str  # WhatsApp phone number ID or Instagram account ID
    message_id: str
    recipient: dict  # where the reply goes, in the form the Graph API expects
    text: str | None  # None for photos, voice notes and other media


# Access tokens (encrypted in the database)

def token_cipher():
    key = os.getenv("CHANNEL_ENCRYPTION_KEY")
    if not key:
        raise ValueError("CHANNEL_ENCRYPTION_KEY is not configured")
    return Fernet(key)


def encrypt_token(token):
    return token_cipher().encrypt(token.encode()).decode()


def decrypt_token(encrypted):
    try:
        return token_cipher().decrypt(encrypted.encode()).decode()
    except InvalidToken as error:
        raise ValueError(
            "Access token cannot be decrypted. Connect the account again."
        ) from error


# Graph API

def call_graph(channel, method, path, token, **kwargs):
    response = httpx.request(
        method,
        f"{GRAPH_HOSTS[channel]}/{GRAPH_VERSION}/{path}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=20,
        **kwargs,
    )
    if response.is_error:
        raise ValueError(
            f"Meta rejected the request ({response.status_code}): {response.text[:500]}"
        )
    return response.json()


def send_text(message, token, text):
    if message.channel == "whatsapp":
        body = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            **message.recipient,
            "type": "text",
            "text": {"body": text[:WHATSAPP_MAX_CHARACTERS]},
        }
    else:
        text = text.encode()[:INSTAGRAM_MAX_BYTES].decode(errors="ignore")
        body = {"recipient": message.recipient, "message": {"text": text}}

    call_graph(
        message.channel, "POST", f"{message.account_id}/messages", token, json=body
    )


# Connecting accounts

def connect_whatsapp(company_id, phone_number_id, business_account_id, token):
    """Check the token, turn on webhooks and link the number to a company."""
    phone = call_graph(
        "whatsapp", "GET", phone_number_id, token,
        params={"fields": "display_phone_number"},
    )
    call_graph("whatsapp", "POST", f"{business_account_id}/subscribed_apps", token)
    return save_account(
        "whatsapp", phone_number_id, company_id, phone["display_phone_number"], token
    )


def connect_instagram(company_id, token):
    """Check the token, turn on webhooks and link its account to a company."""
    profile = call_graph(
        "instagram", "GET", "me", token, params={"fields": "user_id,username"}
    )
    # Meta documents this object inside a "data" list.
    if "data" in profile:
        profile = profile["data"][0]
    account_id = str(profile["user_id"])

    call_graph(
        "instagram", "POST", f"{account_id}/subscribed_apps", token,
        params={"subscribed_fields": "messages"},
    )
    return save_account(
        "instagram", account_id, company_id, profile["username"], token
    )


def save_account(channel, account_id, company_id, display_name, token):
    with SessionLocal.begin() as db:
        repository.save_channel_account(
            db, channel, account_id, company_id, display_name, encrypt_token(token)
        )
    return {
        "channel": channel,
        "account_id": account_id,
        "display_name": display_name,
        "company_id": company_id,
    }


# Reading webhook payloads

def parse_messages(payload):
    """Yield customer messages; skip receipts, reactions and our own replies."""
    if payload.get("object") == "whatsapp_business_account":
        parse = parse_whatsapp_entry
    elif payload.get("object") == "instagram":
        parse = parse_instagram_entry
    else:
        return

    for entry in payload.get("entry", []):
        yield from parse(entry)


def parse_whatsapp_entry(entry):
    for change in entry.get("changes", []):
        if change.get("field") != "messages":
            continue
        value = change["value"]

        for message in value.get("messages", []):
            if message["type"] == "text":
                text = message["text"]["body"]
            elif message["type"] in WHATSAPP_MEDIA:
                text = None
            else:
                continue

            # The phone number is missing when the customer hides it behind a
            # username; the business-scoped user ID is used instead.
            if message.get("from"):
                recipient = {"to": message["from"]}
            else:
                recipient = {"recipient": message["from_user_id"]}

            yield IncomingMessage(
                channel="whatsapp",
                account_id=value["metadata"]["phone_number_id"],
                message_id=message["id"],
                recipient=recipient,
                text=text,
            )


def parse_instagram_entry(entry):
    for event in entry.get("messaging", []):
        message = event.get("message")
        if not message:
            continue

        sender, account = event["sender"]["id"], event["recipient"]["id"]
        # Answering our own messages would make the bot talk to itself forever.
        if message.get("is_echo") or message.get("is_self") or sender == account:
            continue
        if message.get("is_deleted"):
            continue

        yield IncomingMessage(
            channel="instagram",
            account_id=account,
            message_id=message["mid"],
            recipient={"id": sender},
            text=message.get("text"),
        )


# Answering

def answer_message(message, company_id, encrypted_token):
    """Runs after Meta has its response, so failures are logged, not raised."""
    try:
        if message.text is None:
            answer = TEXT_ONLY
        elif not message.text.strip():
            return
        else:
            try:
                question = message.text[:MAX_QUESTION_LENGTH]
                answer = answer_question(company_id, question)["answer"]
            except Exception:
                logger.exception("Could not answer a %s message", message.channel)
                answer = SERVICE_UNAVAILABLE

        send_text(message, decrypt_token(encrypted_token), answer)
    except Exception:
        logger.exception("Could not reply to a %s message", message.channel)


# Webhook endpoints

async def signed_payload(request: Request):
    """Return the JSON body if it was signed with one of our app secrets."""
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "").encode()

    # Instagram has its own app secret, separate from the Meta app secret.
    for name in ("META_APP_SECRET", "INSTAGRAM_APP_SECRET"):
        secret = os.getenv(name)
        if not secret:
            continue
        digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        if hmac.compare_digest(signature, f"sha256={digest}".encode()):
            return json.loads(body)

    logger.warning("Rejected a webhook with an invalid signature. Check the app secrets.")
    raise HTTPException(status_code=403, detail="Invalid signature")


@router.get("/meta", response_class=PlainTextResponse)
def verify_webhook(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
):
    expected = os.getenv("META_VERIFY_TOKEN")
    if (
        not expected
        or mode != "subscribe"
        or not hmac.compare_digest(token.encode(), expected.encode())
    ):
        raise HTTPException(status_code=403, detail="Verification failed")
    return challenge


@router.post("/meta")
def receive_webhook(
    background_tasks: BackgroundTasks,
    payload: dict = Depends(signed_payload),
    db: Session = Depends(get_db),
):
    """Accept messages quickly and answer them after responding to Meta."""
    for message in parse_messages(payload):
        account = repository.get_channel_account(
            db, message.channel, message.account_id
        )
        if account is None:
            logger.warning(
                "No company is connected to %s account %s",
                message.channel, message.account_id,
            )
            continue
        if repository.get_company(db, account.company_id).status != "active":
            continue
        # Meta delivers the same message again after errors and timeouts.
        if not repository.claim_message(db, message.channel, message.message_id):
            continue

        background_tasks.add_task(
            answer_message, message, account.company_id, account.access_token
        )

    db.commit()
    return {"status": "received"}
