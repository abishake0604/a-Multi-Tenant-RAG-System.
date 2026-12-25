"""JWT access tokens, route guards and the login endpoint."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy.orm import Session

import app.config  # noqa: F401  (loads .env)
from app.database import get_db
from app.repository import get_user_by_email, get_user_by_id
from app.security import hash_password, verify_password

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "60"))

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError("Invalid JWT secret key")
if ALGORITHM != "HS256":
    raise RuntimeError("Unsupported JWT algorithm")
if EXPIRATION_MINUTES <= 0:
    raise RuntimeError("Invalid JWT expiration time")

# Verified when the email is unknown, so response time doesn't reveal accounts.
DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-verification")

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


# Tokens

def create_access_token(user_id: str):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=EXPIRATION_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str):
    """Return the token payload, or None if it is not a valid access token."""
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "iat", "exp", "type"]},
        )
    except jwt.InvalidTokenError:
        return None

    subject = payload["sub"]
    if payload["type"] != "access" or not isinstance(subject, str) or not subject:
        return None
    return payload


# Route guards

def unauthorized(detail):
    return HTTPException(
        status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise unauthorized("Authentication required")

    payload = verify_access_token(credentials.credentials)
    if payload is None:
        raise unauthorized("Invalid or expired token")

    user = get_user_by_id(db, payload["sub"])
    if user is None or not user.is_active:
        raise unauthorized("Invalid or inactive account")
    return user


def require_super_admin(user=Depends(get_current_user)):
    if user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Super Admin access required")
    return user


# Login

class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    password: SecretStr = Field(min_length=1, max_length=128)


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, request.email)

    password_valid = verify_password(
        request.password.get_secret_value(),
        user.password_hash if user is not None else DUMMY_PASSWORD_HASH,
    )

    if (
        user is None
        or not password_valid
        or not user.is_active
        or user.role != "super_admin"
    ):
        raise HTTPException(status_code=401, detail="Invalid login credentials")

    return {
        "message": "Login successful",
        "access_token": create_access_token(user.user_id),
        "token_type": "bearer",
        "user_id": user.user_id,
        "full_name": user.full_name,
        "role": user.role,
    }
