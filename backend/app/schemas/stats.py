from datetime import datetime

from pydantic import BaseModel


class SeverityBreakdownResponse(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class RuleBreakdownItem(BaseModel):
    rule_name: str
    count: int


class SourceTypeBreakdownItem(BaseModel):
    source_type: str
    count: int


class TopSourceIpItem(BaseModel):
    source_ip: str
    event_count: int


class EventsOverTimePoint(BaseModel):
    bucket_start: datetime
    count: int


class EventsOverTimeResponse(BaseModel):
    bucket_minutes: int
    since: datetime
    points: list[EventsOverTimePoint]
