import os
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


SECRET_KEY = os.getenv("JWT_SECRET_KEY")

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

EXPIRATION_MINUTES = int(
    os.getenv("JWT_EXPIRATION_MINUTES", "60")
)


if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError("Invalid JWT secret key")

if ALGORITHM != "HS256":
    raise RuntimeError("Unsupported JWT algorithm")

if EXPIRATION_MINUTES <= 0:
    raise RuntimeError("Invalid JWT expiration time")


def create_access_token(user_id: str):

    now = datetime.now(timezone.utc)

    expiration = now + timedelta(
        minutes=EXPIRATION_MINUTES
    )

    payload = {
        "sub": user_id,
        "iat": now,
        "exp": expiration,
        "type": "access"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def verify_access_token(token: str):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": [
                    "sub", "iat", "exp", "type"
                ]
            }
        )

        if payload["type"] != "access":
            return None

        if not isinstance(payload["sub"], str):
            return None

        if not payload["sub"]:
            return None

        return payload

    except jwt.InvalidTokenError:

        return None