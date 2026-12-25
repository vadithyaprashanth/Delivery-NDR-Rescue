"""Lightweight Ops Console auth router with seeded demo credentials."""

import hashlib
import hmac
import time

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str
    email: str
    role: str


def _sign_token(email: str) -> str:
    secret = get_settings().ops_token_secret.encode("utf-8")
    ts = str(int(time.time()))
    payload = f"{email}:{ts}".encode("utf-8")
    sig = hmac.new(secret, payload, hashlib.sha256).hexdigest()[:24]
    return f"{email}:{ts}:{sig}"


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest) -> LoginResponse:
    settings = get_settings()
    if req.email.strip().lower() != settings.ops_demo_email.lower() or req.password != settings.ops_demo_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Use the demo credentials listed in README.md.",
        )
    return LoginResponse(
        token=_sign_token(settings.ops_demo_email),
        email=settings.ops_demo_email,
        role="ops_lead",
    )
