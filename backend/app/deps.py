from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .db import get_db
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User:
    unauthorized = HTTPException(401, "Please sign in to continue.", headers={"WWW-Authenticate": "Bearer"})
    if not creds:
        raise unauthorized
    user_id = decode_access_token(creds.credentials)
    if not user_id:
        raise unauthorized
    # Role and status come from the database, never from the token, so suspensions apply immediately.
    user = db.get(User, user_id)
    if not user or not user.is_active or not user.email_verified:
        raise unauthorized
    return user


def require_roles(*roles: str):
    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "You don't have access to this page.")
        return user

    return dep


citizen_only = require_roles("citizen")
lawyer_only = require_roles("lawyer")
admin_only = require_roles("admin")


def optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User | None:
    """For public endpoints that personalise when a valid token is present (never errors)."""
    if not creds:
        return None
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id) if user_id else None
    return user if user and user.is_active and user.email_verified else None
