from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.log import ParsedEvent
from app.repositories.alert_repository import AlertRepository
from app.services.detection import ALL_RULES


class DetectionService:
    """Runs every detection rule against a newly-parsed event, creating a new alert
    or extending a still-hot one (same rule + group_key within its window)."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._alerts = AlertRepository(db)

    def evaluate(self, event: ParsedEvent) -> list[Alert]:
        fired: list[Alert] = []

        for rule in ALL_RULES:
            candidate = rule.evaluate(event, self._db)
            if candidate is None:
                continue

            # last_seen_at (not event_time) is "now" for a deduplicated event: it
            # advances on every repeat occurrence, while event_time stays frozen at
            # the first-ever occurrence.
            now = event.last_seen_at

            existing = None
            if candidate.window_seconds > 0:
                since = now - timedelta(seconds=candidate.window_seconds)
                existing = self._alerts.find_active(
                    rule_name=candidate.rule_name, group_key=candidate.group_key, since=since
                )

            if existing is not None:
                alert = self._alerts.extend(
                    existing,
                    description=candidate.description,
                    severity=candidate.severity,
                    event_time=now,
                    matched_event_ids=candidate.matched_event_ids,
                )
            else:
                alert = self._alerts.create(
                    rule_name=candidate.rule_name,
                    group_key=candidate.group_key,
                    title=candidate.title,
                    description=candidate.description,
                    severity=candidate.severity,
                    event_time=now,
                    source_ip=candidate.source_ip,
                    username=candidate.username,
                    host=candidate.host,
                    matched_event_ids=candidate.matched_event_ids,
                )
            fired.append(alert)

        return fired
