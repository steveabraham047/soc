from datetime import datetime

from pydantic import BaseModel

from app.models.log_enums import LogSourceType


class ParsedEventResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    source_type: LogSourceType
    event_time: datetime
    host: str | None
    source_ip: str | None
    username: str | None
    event_id: str | None
    severity: str
    message: str
    raw_fields: dict
    occurrence_count: int
    last_seen_at: datetime


class ParsedEventListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[ParsedEventResponse]


class RawLogResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    source_type: LogSourceType
    ingestion_method: str
    raw_content: str
    source_filename: str | None
    submitted_by_ip: str | None
    parse_status: str
    parse_error: str | None
    received_at: datetime
