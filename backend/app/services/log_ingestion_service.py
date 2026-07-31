import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.log import ParsedEvent, RawLog
from app.models.log_enums import ParseStatus
from app.repositories.parsed_event_repository import ParsedEventRepository
from app.repositories.raw_log_repository import RawLogRepository
from app.services.parsers import LogParseError, get_parser


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass
class IngestionResult:
    raw_log: RawLog
    parsed_event: ParsedEvent | None
    raw_duplicate: bool
    event_duplicate: bool


class LogIngestionService:
    """Turns one raw log line into a stored RawLog and (if parseable) a
    normalized, deduplicated ParsedEvent."""

    def __init__(self, db: Session) -> None:
        self._raw_logs = RawLogRepository(db)
        self._events = ParsedEventRepository(db)

    def ingest(
        self,
        *,
        source_type: str,
        raw_content: str,
        ingestion_method: str,
        source_filename: str | None = None,
        submitted_by_ip: str | None = None,
        submitted_by_user_id: int | None = None,
    ) -> IngestionResult:
        content_hash = _hash(f"{source_type}\n{raw_content}")

        existing_raw = self._raw_logs.get_by_content_hash(content_hash)
        if existing_raw is not None:
            parsed_event = (
                self._events.get_by_id(existing_raw.parsed_event_id)
                if existing_raw.parsed_event_id
                else None
            )
            return IngestionResult(existing_raw, parsed_event, raw_duplicate=True, event_duplicate=False)

        try:
            data = get_parser(source_type).parse(raw_content)
        except LogParseError as exc:
            raw_log = self._raw_logs.create(
                source_type=source_type,
                ingestion_method=ingestion_method,
                raw_content=raw_content,
                content_hash=content_hash,
                parse_status=ParseStatus.FAILED.value,
                source_filename=source_filename,
                submitted_by_ip=submitted_by_ip,
                submitted_by_user_id=submitted_by_user_id,
                parse_error=str(exc),
            )
            return IngestionResult(raw_log, None, raw_duplicate=False, event_duplicate=False)

        event_time = data.event_time or datetime.now(timezone.utc)
        event_hash = _hash(
            "|".join(
                [
                    source_type,
                    data.host or "",
                    data.source_ip or "",
                    data.username or "",
                    data.event_id or "",
                    data.message,
                ]
            )
        )

        existing_event = self._events.get_by_event_hash(event_hash)
        if existing_event is not None:
            parsed_event = self._events.increment_occurrence(existing_event, last_seen_at=event_time)
            event_duplicate = True
        else:
            parsed_event = self._events.create(
                source_type=source_type,
                event_hash=event_hash,
                event_time=event_time,
                host=data.host,
                source_ip=data.source_ip,
                username=data.username,
                event_id=data.event_id,
                severity=data.severity,
                message=data.message,
                raw_fields=data.raw_fields,
            )
            event_duplicate = False

        raw_log = self._raw_logs.create(
            source_type=source_type,
            ingestion_method=ingestion_method,
            raw_content=raw_content,
            content_hash=content_hash,
            parse_status=ParseStatus.PARSED.value,
            source_filename=source_filename,
            submitted_by_ip=submitted_by_ip,
            submitted_by_user_id=submitted_by_user_id,
            parsed_event_id=parsed_event.id,
        )
        return IngestionResult(raw_log, parsed_event, raw_duplicate=False, event_duplicate=event_duplicate)
