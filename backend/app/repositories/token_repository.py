from datetime import datetime

from sqlalchemy.orm import Session

from app.models.revoked_token import RevokedToken


class RevokedTokenRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def is_revoked(self, jti: str) -> bool:
        return self._db.get(RevokedToken, jti) is not None

    def revoke(self, *, jti: str, expires_at: datetime) -> None:
        self._db.add(RevokedToken(jti=jti, expires_at=expires_at))
        self._db.commit()
