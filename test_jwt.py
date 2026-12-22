from datetime import datetime, timedelta, timezone

import jwt

from app.auth.token import (
    create_access_token,
    verify_access_token,
    SECRET_KEY,
    ALGORITHM
)


user_id = "user_test123"

token = create_access_token(user_id)

payload = verify_access_token(token)

assert payload is not None
assert payload["sub"] == user_id

print("Token generation and verification: PASSED")


assert verify_access_token("invalid_token") is None

print("Invalid token rejection: PASSED")


tampered_token = token + "invalid"

assert verify_access_token(tampered_token) is None

print("Tampered token rejection: PASSED")


now = datetime.now(timezone.utc)

expired_token = jwt.encode(
    {
        "sub": user_id,
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=5),
        "type": "access"
    },
    SECRET_KEY,
    algorithm=ALGORITHM
)

assert verify_access_token(expired_token) is None

print("Expired token rejection: PASSED")


print("\nAll JWT security tests passed!")