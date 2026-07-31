from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.log import ParsedEvent


class ParsedEventRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_event_hash(self, event_hash: str) -> ParsedEvent | None:
        return self._db.query(ParsedEvent).filter(ParsedEvent.event_hash == event_hash).first()

    def get_by_id(self, event_id: int) -> ParsedEvent | None:
        return self._db.get(ParsedEvent, event_id)

    def create(
        self,
        *,
        source_type: str,
        event_hash: str,
        event_time: datetime,
        severity: str,
        message: str,
        host: str | None = None,
        source_ip: str | None = None,
        username: str | None = None,
        event_id: str | None = None,
        raw_fields: dict | None = None,
    ) -> ParsedEvent:
        event = ParsedEvent(
            source_type=source_type,
            event_hash=event_hash,
            event_time=event_time,
            host=host,
            source_ip=source_ip,
            username=username,
            event_id=event_id,
            severity=severity,
            message=message,
            raw_fields=raw_fields or {},
            occurrence_count=1,
            last_seen_at=event_time,
        )
        self._db.add(event)
        self._db.commit()
        self._db.refresh(event)
        return event

    def increment_occurrence(self, event: ParsedEvent, *, last_seen_at: datetime) -> ParsedEvent:
        event.occurrence_count += 1
        event.last_seen_at = max(event.last_seen_at, last_seen_at)
        self._db.commit()
        self._db.refresh(event)
        return event

    def search(
        self,
        *,
        source_type: str | None = None,
        severity: str | None = None,
        host: str | None = None,
        source_ip: str | None = None,
        username: str | None = None,
        keyword: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ParsedEvent], int]:
        query = self._db.query(ParsedEvent)

        if source_type:
            query = query.filter(ParsedEvent.source_type == source_type)
        if severity:
            query = query.filter(ParsedEvent.severity == severity)
        if host:
            query = query.filter(ParsedEvent.host == host)
        if source_ip:
            query = query.filter(ParsedEvent.source_ip == source_ip)
        if username:
            query = query.filter(ParsedEvent.username == username)
        if keyword:
            query = query.filter(ParsedEvent.message.ilike(f"%{keyword}%"))
        if start_time:
            query = query.filter(ParsedEvent.event_time >= start_time)
        if end_time:
            query = query.filter(ParsedEvent.event_time <= end_time)

        total = query.with_entities(func.count(ParsedEvent.id)).scalar() or 0
        items = query.order_by(ParsedEvent.event_time.desc()).offset(offset).limit(limit).all()
        return items, total
