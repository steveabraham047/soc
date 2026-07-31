from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.alert import Alert
from app.models.log_enums import EventSeverity
from app.models.user import User
from app.repositories.alert_repository import AlertRepository
from app.schemas.alerts import AlertListResponse, AlertResponse
from app.schemas.events import ParsedEventResponse

router = APIRouter(prefix="/alerts", tags=["Detection Engine"])


def _get_alert_or_404(db: Session, alert_id: int) -> Alert:
    alert = AlertRepository(db).get_by_id(alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    return alert


@router.get("", response_model=AlertListResponse)
def search_alerts(
    rule_name: str | None = None,
    severity: EventSeverity | None = None,
    source_ip: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> AlertListResponse:
    """The detection log: every alert the detection engine has fired, newest first."""
    items, total = AlertRepository(db).search(
        rule_name=rule_name,
        severity=severity.value if severity else None,
        source_ip=source_ip,
        limit=limit,
        offset=offset,
    )
    return AlertListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(
    alert_id: int, db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> Alert:
    return _get_alert_or_404(db, alert_id)


@router.get("/{alert_id}/events", response_model=list[ParsedEventResponse])
def get_alert_events(
    alert_id: int, db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> list:
    """The normalized events that triggered this alert — from here you can also
    follow /api/events/{id}/raw back to the original raw log lines."""
    alert = _get_alert_or_404(db, alert_id)
    return [link.parsed_event for link in alert.linked_events]
