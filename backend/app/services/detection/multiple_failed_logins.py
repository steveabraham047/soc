from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.log import ParsedEvent
from app.services.detection.base import AlertCandidate, DetectionRule

settings = get_settings()


class MultipleFailedLoginsRule(DetectionRule):
    """Many failed Windows logons (Event ID 4625) against the same target account —
    a targeted credential-stuffing / account-takeover attempt, distinct from
    SSHBruteForceRule which is source-IP-centric rather than account-centric."""

    rule_name = "multiple_failed_logins"

    def evaluate(self, event: ParsedEvent, db: Session) -> AlertCandidate | None:
        if event.source_type != "windows_event" or event.event_id != "4625":
            return None
        if not event.username:
            return None

        window_seconds = settings.detection_failed_logins_window_seconds
        now = event.last_seen_at
        window_start = now - timedelta(seconds=window_seconds)

        matches = (
            db.query(ParsedEvent)
            .filter(
                ParsedEvent.source_type == "windows_event",
                ParsedEvent.event_id == "4625",
                ParsedEvent.username == event.username,
                ParsedEvent.last_seen_at >= window_start,
                ParsedEvent.last_seen_at <= now,
            )
            .all()
        )
        total_attempts = sum(m.occurrence_count for m in matches)

        threshold = settings.detection_failed_logins_threshold
        if total_attempts < threshold:
            return None

        severity = "high" if total_attempts >= threshold * 2 else "medium"

        return AlertCandidate(
            rule_name=self.rule_name,
            group_key=event.username,
            title=f"Multiple failed logins for {event.username}",
            description=(
                f"{total_attempts} failed Windows logon attempts (Event ID 4625) for "
                f"user '{event.username}' within {window_seconds} seconds."
            ),
            severity=severity,
            source_ip=event.source_ip,
            username=event.username,
            host=event.host,
            matched_event_ids=[m.id for m in matches],
            window_seconds=window_seconds,
        )
