from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


class LogParseError(Exception):
    """Raised when raw content does not match its declared source type's expected format."""


@dataclass
class ParsedEventData:
    """Normalized fields extracted from one raw log entry, prior to persistence."""

    message: str
    event_time: datetime | None = None
    host: str | None = None
    source_ip: str | None = None
    username: str | None = None
    event_id: str | None = None
    severity: str = "info"
    raw_fields: dict = field(default_factory=dict)


class LogParser(Protocol):
    def parse(self, raw_content: str) -> ParsedEventData: ...
