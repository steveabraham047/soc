from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.stats_repository import StatsRepository
from app.schemas.stats import (
    EventsOverTimePoint,
    EventsOverTimeResponse,
    RuleBreakdownItem,
    SeverityBreakdownResponse,
    SourceTypeBreakdownItem,
    TopSourceIpItem,
)

router = APIRouter(prefix="/stats", tags=["Statistics"])


@router.get("/alerts-by-severity", response_model=SeverityBreakdownResponse)
def alerts_by_severity(
    db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> SeverityBreakdownResponse:
    return SeverityBreakdownResponse(**StatsRepository(db).alerts_by_severity())


@router.get("/alerts-by-rule", response_model=list[RuleBreakdownItem])
def alerts_by_rule(
    db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> list[RuleBreakdownItem]:
    counts = StatsRepository(db).alerts_by_rule()
    return [
        RuleBreakdownItem(rule_name=name, count=count)
        for name, count in sorted(counts.items(), key=lambda kv: -kv[1])
    ]


@router.get("/events-by-source-type", response_model=list[SourceTypeBreakdownItem])
def events_by_source_type(
    db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)
) -> list[SourceTypeBreakdownItem]:
    counts = StatsRepository(db).events_by_source_type()
    return [
        SourceTypeBreakdownItem(source_type=name, count=count)
        for name, count in sorted(counts.items(), key=lambda kv: -kv[1])
    ]


@router.get("/top-source-ips", response_model=list[TopSourceIpItem])
def top_source_ips(
    limit: int = Query(10, ge=1, le=100),
    hours: int | None = Query(
        None, ge=1, le=24 * 30, description="Restrict to the last N hours; omit for all-time"
    ),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[TopSourceIpItem]:
    since = datetime.now(timezone.utc) - timedelta(hours=hours) if hours else None
    rows = StatsRepository(db).top_source_ips(limit=limit, since=since)
    return [TopSourceIpItem(source_ip=ip, event_count=count) for ip, count in rows]


@router.get("/events-over-time", response_model=EventsOverTimeResponse)
def events_over_time(
    hours: int = Query(24, ge=1, le=24 * 30),
    bucket_minutes: int = Query(60, ge=5, le=24 * 60),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> EventsOverTimeResponse:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    points = StatsRepository(db).events_over_time(since=since, bucket_minutes=bucket_minutes)
    return EventsOverTimeResponse(
        bucket_minutes=bucket_minutes,
        since=since,
        points=[EventsOverTimePoint(bucket_start=bucket, count=count) for bucket, count in points],
    )
