from pydantic import BaseModel, Field

from app.models.log_enums import LogSourceType


class LogIngestRequest(BaseModel):
    source_type: LogSourceType
    content: str = Field(..., min_length=1, max_length=32_768)


class IngestionOutcome(BaseModel):
    raw_log_id: int
    source_type: LogSourceType
    raw_duplicate: bool
    parsed: bool
    event_duplicate: bool
    parsed_event_id: int | None = None
    parse_error: str | None = None
    alerts_triggered: int = 0


class UploadSummary(BaseModel):
    filename: str
    source_type: LogSourceType
    lines_received: int
    raw_logs_stored: int
    raw_duplicates_skipped: int
    events_parsed: int
    event_duplicates: int
    parse_failures: int
    alerts_triggered: int = 0
