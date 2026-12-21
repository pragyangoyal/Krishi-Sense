import hashlib
import os
import secrets
import time
from threading import BoundedSemaphore
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import APIKeyCookie
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from backend.database import DB, LoginSession, User

router = APIRouter(prefix="/api/auth", tags=["Accounts"])
COOKIE = "krishi_session"
session_cookie = APIKeyCookie(name=COOKIE, auto_error=False)
SESSION_TTL = 7 * 24 * 60 * 60
passwords = PasswordHash.recommended()
# Limit memory-intensive Argon2 operations per worker.
hash_slots = BoundedSemaphore(2)
dummy_hash = passwords.hash(secrets.token_urlsafe(32))


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128, repr=False)


class Account(BaseModel):
    email: str


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(token: Annotated[str | None, Depends(session_cookie)], db: DB) -> User:
    if token:
        user = db.scalar(
            select(User)
            .join(LoginSession)
            .where(
                LoginSession.token_hash == token_hash(token),
                LoginSession.expires_at > int(time.time()),
            )
        )
        if user:
            return user
    raise HTTPException(401, "Please sign in.")


Owner = Annotated[User, Depends(current_user)]


def start_session(db: DB, user: User, request: Request, response: Response) -> Account:
    now = int(time.time())
    old_token = request.cookies.get(COOKIE, "")
    db.execute(
        delete(LoginSession).where(
            (LoginSession.expires_at <= now)
            | (LoginSession.token_hash == token_hash(old_token))
        )
    )
    token = secrets.token_urlsafe(32)
    db.add(
        LoginSession(
            token_hash=token_hash(token), user_id=user.id, expires_at=now + SESSION_TTL
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_TTL,
        path="/api",
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="strict",
    )
    return Account(email=user.email)


async def limit_attempts(request: Request):
    client = request.client.host if request.client else "unknown"
    if not request.app.state.auth_limiter.allow(client):
        raise HTTPException(
            429,
            "Too many attempts. Try again in a minute.",
            headers={"Retry-After": "60"},
        )


@router.post("/register", status_code=201, dependencies=[Depends(limit_attempts)])
def register(
    data: Credentials, request: Request, response: Response, db: DB
) -> Account:
    with hash_slots:
        user = User(
            email=data.email.lower(), password_hash=passwords.hash(data.password)
        )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered.") from None
    return start_session(db, user, request, response)


@router.post("/login", dependencies=[Depends(limit_attempts)])
def login(data: Credentials, request: Request, response: Response, db: DB) -> Account:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    with hash_slots:
        valid = passwords.verify(
            data.password, user.password_hash if user else dummy_hash
        )
    if not user or not valid:
        raise HTTPException(401, "Incorrect email or password.")
    return start_session(db, user, request, response)


@router.get("/me")
def account(user: Owner) -> Account:
    return Account(email=user.email)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: DB) -> None:
    token = request.cookies.get(COOKIE, "")
    db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
    db.commit()
    response.delete_cookie(COOKIE, path="/api", httponly=True, samesite="strict")
