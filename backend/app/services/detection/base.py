from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.log import ParsedEvent


@dataclass
class AlertCandidate:
    """What a rule found. window_seconds=0 means "always a fresh alert" (used by
    single-event rules) rather than being merged into a prior hot alert."""

    rule_name: str
    group_key: str
    title: str
    description: str
    severity: str
    source_ip: str | None
    username: str | None
    host: str | None
    matched_event_ids: list[int]
    window_seconds: int


class DetectionRule(ABC):
    rule_name: str

    @abstractmethod
    def evaluate(self, event: ParsedEvent, db: Session) -> AlertCandidate | None:
        """Inspect one newly-parsed event and decide whether it (alone or combined
        with recent matching events) should raise an alert."""
