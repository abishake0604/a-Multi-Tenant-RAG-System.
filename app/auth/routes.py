from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.user_repository import get_user_by_email
from app.auth.security import hash_password, verify_password
from app.auth.token import create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


DUMMY_PASSWORD_HASH = hash_password(
    "dummy-password-for-verification"
)


class LoginRequest(BaseModel):

    email: str = Field(
        min_length=1,
        max_length=255
    )

    password: SecretStr = Field(
        min_length=1,
        max_length=128
    )


@router.post("/login")
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    user = get_user_by_email(db, request.email)

    password = request.password.get_secret_value()

    stored_hash = (
        user.password_hash
        if user is not None
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        password,
        stored_hash
    )

    if (
        user is None
        or not password_valid
        or not user.is_active
        or user.role != "super_admin"
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid login credentials"
        )

    access_token = create_access_token(user.user_id)

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.user_id,
        "full_name": user.full_name,
        "role": user.role
    }