import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import audit
from ..config import get_settings
from ..db import get_db
from ..deps import current_user
from ..mailer import send_mail
from ..models import EmailToken, LawyerProfile, RefreshToken, User
from ..ratelimit import rate_limit
from ..security import (
    create_access_token,
    hash_password,
    hash_token,
    needs_rehash,
    new_opaque_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
COOKIE = "qs_refresh"
MAX_FAILED = 5
LOCK_MINUTES = 15
GENERIC_LOGIN_ERROR = "Email or password is incorrect."


def now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ schemas
def _check_password(v: str) -> str:
    if len(v) < 10 or len(v) > 128:
        raise ValueError("Password must be 10 to 128 characters.")
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("Password must include at least one letter and one number.")
    return v


class LawyerInfo(BaseModel):
    bar_council: str = Field(min_length=2, max_length=80)
    bar_council_no: str = Field(min_length=2, max_length=40)
    city: str = Field(min_length=2, max_length=60)
    practice_areas: list[str] = Field(min_length=1, max_length=8)
    languages: list[str] = Field(default_factory=lambda: ["English"], max_length=6)
    experience_years: int = Field(ge=0, le=60)


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str
    role: Literal["citizen", "lawyer"] = "citizen"  # "admin" is deliberately not accepted here
    phone: str | None = Field(default=None, pattern=r"^(\+92|0)3\d{9}$")
    lawyer: LawyerInfo | None = None

    _pw = field_validator("password")(_check_password)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class EmailIn(BaseModel):
    email: EmailStr


class TokenIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class ResetIn(TokenIn):
    password: str

    _pw = field_validator("password")(_check_password)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str

    _pw = field_validator("new_password")(_check_password)


class ProfileUpdate(BaseModel):
    # Allowlist: role, email, is_active etc. can never be set through this endpoint.
    full_name: str | None = Field(default=None, min_length=2, max_length=80)
    phone: str | None = Field(default=None, pattern=r"^(\+92|0)3\d{9}$")
    language: Literal["en", "ur"] | None = None
    default_category: str | None = Field(default=None, max_length=40)


def user_out(u: User) -> dict:
    return {
        "id": str(u.id),
        "email": u.email,
        "full_name": u.full_name,
        "phone": u.phone,
        "role": u.role,
        "language": u.language,
        "default_category": u.default_category,
        "created_at": u.created_at,
    }


# ------------------------------------------------------------------ helpers
def _issue_email_token(db: Session, user: User, kind: str, hours: int) -> str:
    raw, hashed = new_opaque_token()
    db.add(EmailToken(user_id=user.id, kind=kind, token_hash=hashed, expires_at=now() + timedelta(hours=hours)))
    return raw


def _send_verification(db: Session, user: User) -> None:
    raw = _issue_email_token(db, user, "verify", 24)
    link = f"{get_settings().frontend_origin}/verify-email?token={raw}"
    send_mail(user.email, "Verify your Qanoon Saathi account", f"Hello {user.full_name},\n\nConfirm your email to activate your account:\n{link}\n\nThis link expires in 24 hours.")


def _set_refresh_cookie(response: Response, raw: str) -> None:
    s = get_settings()
    response.set_cookie(
        COOKIE,
        raw,
        max_age=s.refresh_token_days * 86400,
        httponly=True,
        secure=s.cookie_secure,
        samesite="strict",
        path="/api/auth",
    )


def _start_session(db: Session, user: User, response: Response, family_id: uuid.UUID | None = None) -> dict:
    raw, hashed = new_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4(),
            token_hash=hashed,
            expires_at=now() + timedelta(days=get_settings().refresh_token_days),
        )
    )
    _set_refresh_cookie(response, raw)
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": user_out(user)}


def _require_xhr(x_requested_with: str | None):
    # Defence in depth on top of SameSite=Strict for the cookie-authenticated endpoints.
    if x_requested_with != "fetch":
        raise HTTPException(403, "Request blocked.")


# ------------------------------------------------------------------ endpoints
@router.post("/register", status_code=201, dependencies=[Depends(rate_limit("register", 10, 3600))])
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if body.role == "lawyer" and not body.lawyer:
        raise HTTPException(422, "Lawyer accounts need bar council details.")
    existing = db.scalar(select(User).where(User.email.ilike(body.email)))
    if existing:
        # Same response as success so the form can't be used to discover registered emails.
        send_mail(existing.email, "Qanoon Saathi sign-up attempt", "Someone tried to register with this email. If it was you, sign in or reset your password.")
        return {"message": "Check your email to verify your account."}
    user = User(
        email=body.email.lower(),
        password_hash=hash_password(body.password),
        full_name=body.full_name.strip(),
        phone=body.phone,
        role=body.role,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return {"message": "Check your email to verify your account."}
    if body.role == "lawyer":
        info = body.lawyer
        db.add(LawyerProfile(user_id=user.id, **info.model_dump()))
    _send_verification(db, user)
    audit.record(db, request, user.id, "user.register", f"user:{user.id}", {"role": body.role})
    db.commit()
    return {"message": "Check your email to verify your account."}


@router.post("/verify-email", dependencies=[Depends(rate_limit("verify", 20, 3600))])
def verify_email(body: TokenIn, db: Session = Depends(get_db)):
    tok = db.scalar(select(EmailToken).where(EmailToken.token_hash == hash_token(body.token), EmailToken.kind == "verify"))
    if not tok or tok.used_at or tok.expires_at < now():
        raise HTTPException(400, "This verification link is invalid or has expired. Request a new one.")
    tok.used_at = now()
    db.execute(update(User).where(User.id == tok.user_id).values(email_verified=True))
    db.commit()
    return {"message": "Email verified. You can sign in now."}


@router.post("/resend-verification", dependencies=[Depends(rate_limit("resend", 5, 3600))])
def resend_verification(body: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email.ilike(body.email)))
    if user and not user.email_verified and user.is_active:
        _send_verification(db, user)
        db.commit()
    return {"message": "If that account needs verification, a new link is on its way."}


@router.post("/login", dependencies=[Depends(rate_limit("login", 20, 300))])
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email.ilike(body.email)))
    if user and user.locked_until and user.locked_until > now():
        raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")
    ok = verify_password(body.password, user.password_hash if user else None)
    if not user or not ok:
        if user:
            user.failed_logins += 1
            if user.failed_logins >= MAX_FAILED:
                user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
                user.failed_logins = 0
                audit.record(db, request, user.id, "auth.locked", f"user:{user.id}")
            db.commit()
        raise HTTPException(401, GENERIC_LOGIN_ERROR)
    if not user.email_verified:
        raise HTTPException(403, "Verify your email first. Check your inbox for the link.")
    if not user.is_active:
        raise HTTPException(403, "This account is suspended. Contact support.")
    user.failed_logins, user.locked_until = 0, None
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)
    result = _start_session(db, user, response)
    audit.record(db, request, user.id, "auth.login", f"user:{user.id}")
    db.commit()
    return result


@router.post("/refresh")
def refresh(
    response: Response,
    qs_refresh: str | None = Cookie(default=None),
    x_requested_with: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    _require_xhr(x_requested_with)
    if not qs_refresh:
        raise HTTPException(401, "Session expired. Please sign in again.")
    tok = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(qs_refresh)).with_for_update())
    if not tok:
        raise HTTPException(401, "Session expired. Please sign in again.")
    if tok.revoked_at is not None:
        # A rotated token was replayed: assume theft and kill the whole chain.
        db.execute(update(RefreshToken).where(RefreshToken.family_id == tok.family_id, RefreshToken.revoked_at.is_(None)).values(revoked_at=now()))
        db.commit()
        raise HTTPException(401, "Session expired. Please sign in again.")
    user = db.get(User, tok.user_id)
    if tok.expires_at < now() or not user or not user.is_active or not user.email_verified:
        raise HTTPException(401, "Session expired. Please sign in again.")
    tok.revoked_at = now()
    result = _start_session(db, user, response, family_id=tok.family_id)
    db.commit()
    return result


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    qs_refresh: str | None = Cookie(default=None),
    x_requested_with: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    _require_xhr(x_requested_with)
    if qs_refresh:
        tok = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(qs_refresh)))
        if tok:
            db.execute(update(RefreshToken).where(RefreshToken.family_id == tok.family_id, RefreshToken.revoked_at.is_(None)).values(revoked_at=now()))
            db.commit()
    response.delete_cookie(COOKIE, path="/api/auth")


@router.post("/forgot-password", dependencies=[Depends(rate_limit("forgot", 5, 3600))])
def forgot_password(body: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email.ilike(body.email)))
    if user and user.is_active:
        raw = _issue_email_token(db, user, "reset", 1)
        # Link host comes from config, never from the request's Host header.
        link = f"{get_settings().frontend_origin}/reset-password?token={raw}"
        send_mail(user.email, "Reset your Qanoon Saathi password", f"Use this link within one hour to choose a new password:\n{link}\n\nIf you didn't ask for this, ignore this email.")
        db.commit()
    return {"message": "If an account exists for that email, a reset link is on its way."}


@router.post("/reset-password", dependencies=[Depends(rate_limit("reset", 10, 3600))])
def reset_password(body: ResetIn, db: Session = Depends(get_db)):
    tok = db.scalar(select(EmailToken).where(EmailToken.token_hash == hash_token(body.token), EmailToken.kind == "reset"))
    if not tok or tok.used_at or tok.expires_at < now():
        raise HTTPException(400, "This reset link is invalid or has expired. Request a new one.")
    tok.used_at = now()
    user = db.get(User, tok.user_id)
    user.password_hash = hash_password(body.password)
    user.failed_logins, user.locked_until = 0, None
    db.execute(update(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)).values(revoked_at=now()))
    db.commit()
    return {"message": "Password updated. Sign in with your new password."}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.patch("/me")
def update_me(body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return user_out(user)


@router.post("/change-password", status_code=204)
def change_password(body: ChangePasswordIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    user.password_hash = hash_password(body.new_password)
    db.execute(update(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)).values(revoked_at=now()))
    audit.record(db, request, user.id, "auth.password_changed", f"user:{user.id}")
    db.commit()
