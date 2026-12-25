from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.auth import ALGORITHM, SECRET_KEY, create_access_token, verify_access_token
from app.security import hash_password, verify_password


def make_token(**changes):
    now = datetime.now(timezone.utc)
    payload = {"sub": "user_1", "iat": now, "exp": now + timedelta(minutes=5), "type": "access"}
    return jwt.encode(payload | changes, SECRET_KEY, algorithm=ALGORITHM)


def test_token_round_trip():
    assert verify_access_token(create_access_token("user_1"))["sub"] == "user_1"


@pytest.mark.parametrize("token", [
    "invalid_token",
    create_access_token("user_1") + "invalid",
    make_token(exp=datetime.now(timezone.utc) - timedelta(minutes=5)),
    make_token(type="refresh"),
    make_token(sub=""),
])
def test_bad_tokens_are_rejected(token):
    assert verify_access_token(token) is None


def test_password_hashing():
    password = "TestPassword@123"
    hashed = hash_password(password)

    assert hashed != password
    assert hash_password(password) != hashed  # random salt
    assert verify_password(password, hashed)
    assert not verify_password("WrongPassword", hashed)
    assert not verify_password(password, "invalid_hash")
