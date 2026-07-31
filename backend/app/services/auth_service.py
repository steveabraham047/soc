from datetime import datetime

from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.token_repository import RevokedTokenRepository
from app.repositories.user_repository import UserRepository
from app.services.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError


class AuthService:
    def __init__(self, db: Session) -> None:
        self._users = UserRepository(db)
        self._revoked_tokens = RevokedTokenRepository(db)

    def register(self, *, email: str, password: str, full_name: str) -> User:
        if self._users.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError(email)
        return self._users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
        )

    def authenticate(self, *, email: str, password: str) -> User:
        user = self._users.get_by_email(email)
        if user is None or not user.is_active or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError(email)
        return user

    def issue_token(self, user: User) -> str:
        token, _jti, _expires_at = create_access_token(user_id=user.id, email=user.email)
        return token

    def revoke_token(self, *, jti: str, expires_at: datetime) -> None:
        self._revoked_tokens.revoke(jti=jti, expires_at=expires_at)

    def is_token_revoked(self, jti: str) -> bool:
        return self._revoked_tokens.is_revoked(jti)
