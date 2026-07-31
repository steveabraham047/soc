"""Shared FastAPI dependencies for authenticating requests to protected routes."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.token_repository import RevokedTokenRepository
from app.repositories.user_repository import UserRepository

_bearer_scheme = HTTPBearer(auto_error=True)

_credentials_error = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """Decodes the bearer token and rejects it if malformed, expired, or revoked."""
    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError as exc:
        raise _credentials_error from exc

    if payload.get("sub") is None or payload.get("jti") is None:
        raise _credentials_error

    if RevokedTokenRepository(db).is_revoked(payload["jti"]):
        raise _credentials_error

    return payload


def get_current_user(
    payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Resolves the authenticated user for use in protected route handlers."""
    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if user is None or not user.is_active:
        raise _credentials_error
    return user
