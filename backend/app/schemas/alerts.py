from datetime import datetime

from pydantic import BaseModel

from app.models.log_enums import EventSeverity


class AlertResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    rule_name: str
    group_key: str
    title: str
    description: str
    severity: EventSeverity
    source_ip: str | None
    username: str | None
    host: str | None
    matched_event_count: int
    first_triggered_at: datetime
    last_triggered_at: datetime


class AlertListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[AlertResponse]
