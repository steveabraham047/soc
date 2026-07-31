from sqlalchemy.orm import Session

from app.models.log import RawLog


class RawLogRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_content_hash(self, content_hash: str) -> RawLog | None:
        return self._db.query(RawLog).filter(RawLog.content_hash == content_hash).first()

    def get_by_id(self, raw_log_id: int) -> RawLog | None:
        return self._db.get(RawLog, raw_log_id)

    def create(
        self,
        *,
        source_type: str,
        ingestion_method: str,
        raw_content: str,
        content_hash: str,
        parse_status: str,
        source_filename: str | None = None,
        submitted_by_ip: str | None = None,
        submitted_by_user_id: int | None = None,
        parsed_event_id: int | None = None,
        parse_error: str | None = None,
    ) -> RawLog:
        raw_log = RawLog(
            source_type=source_type,
            ingestion_method=ingestion_method,
            raw_content=raw_content,
            content_hash=content_hash,
            parse_status=parse_status,
            source_filename=source_filename,
            submitted_by_ip=submitted_by_ip,
            submitted_by_user_id=submitted_by_user_id,
            parsed_event_id=parsed_event_id,
            parse_error=parse_error,
        )
        self._db.add(raw_log)
        self._db.commit()
        self._db.refresh(raw_log)
        return raw_log
