from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.alert import Alert
from app.models.log import ParsedEvent
from app.models.log_enums import EventSeverity, LogSourceType
from app.models.user import User
from app.repositories.alert_repository import AlertRepository
from app.repositories.parsed_event_repository import ParsedEventRepository
from app.schemas.alerts import AlertResponse
from app.schemas.events import (
    ParsedEventListResponse,
    ParsedEventResponse,
    RawLogResponse,
)

router = APIRouter(prefix="/events", tags=["Log Search"])


def _get_event_or_404(db: Session, event_id: int) -> ParsedEvent:
    event = ParsedEventRepository(db).get_by_id(event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


@router.get("", response_model=ParsedEventListResponse)
def search_events(
    source_type: LogSourceType | None = None,
    severity: EventSeverity | None = None,
    host: str | None = None,
    source_ip: str | None = Query(None, description="Exact source IP match"),
    username: str | None = Query(None, description="Exact username match"),
    q: str | None = Query(None, description="Keyword search within the event message"),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ParsedEventListResponse:
    items, total = ParsedEventRepository(db).search(
        source_type=source_type.value if source_type else None,
        severity=severity.value if severity else None,
        host=host,
        source_ip=source_ip,
        username=username,
        keyword=q,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
        offset=offset,
    )
    return ParsedEventListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/{event_id}", response_model=ParsedEventResponse)
def get_event(
    event_id: int, db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> ParsedEvent:
    return _get_event_or_404(db, event_id)


@router.get("/{event_id}/raw", response_model=list[RawLogResponse])
def get_event_raw_logs(
    event_id: int, db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> list:
    event = _get_event_or_404(db, event_id)
    return event.raw_logs


@router.get("/{event_id}/related-alerts", response_model=list[AlertResponse])
def get_event_related_alerts(
    event_id: int, db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> list[Alert]:
    """Alerts that share this event's source IP or username — was this event part
    of something the detection engine already flagged?"""
    event = _get_event_or_404(db, event_id)
    return AlertRepository(db).find_related(source_ip=event.source_ip, username=event.username)
