from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.log import ParsedEvent
from app.services.detection.base import AlertCandidate, DetectionRule

settings = get_settings()


class SSHBruteForceRule(DetectionRule):
    """Many failed SSH auth attempts from the same source IP in a short window."""

    rule_name = "ssh_brute_force"

    def evaluate(self, event: ParsedEvent, db: Session) -> AlertCandidate | None:
        if event.source_type != "linux_syslog" or event.event_id != "sshd":
            return None
        if not event.source_ip or "failed password" not in event.message.lower():
            return None

        window_seconds = settings.detection_ssh_bruteforce_window_seconds
        # last_seen_at (not event_time) reflects "now" for a deduplicated event — it
        # advances on every repeat occurrence, while event_time is frozen at the
        # first-ever occurrence.
        now = event.last_seen_at
        window_start = now - timedelta(seconds=window_seconds)

        matches = (
            db.query(ParsedEvent)
            .filter(
                ParsedEvent.source_type == "linux_syslog",
                ParsedEvent.event_id == "sshd",
                ParsedEvent.source_ip == event.source_ip,
                ParsedEvent.message.ilike("%failed password%"),
                ParsedEvent.last_seen_at >= window_start,
                ParsedEvent.last_seen_at <= now,
            )
            .all()
        )
        # Sum occurrence_count, not row count: identical repeated attempts collapse
        # into one ParsedEvent row (Phase 4 dedup) but each still counts as an attempt.
        total_attempts = sum(m.occurrence_count for m in matches)

        threshold = settings.detection_ssh_bruteforce_threshold
        if total_attempts < threshold:
            return None

        severity = "critical" if total_attempts >= threshold * 2 else "high"

        return AlertCandidate(
            rule_name=self.rule_name,
            group_key=event.source_ip,
            title=f"SSH brute force from {event.source_ip}",
            description=(
                f"{total_attempts} failed SSH login attempts from {event.source_ip} "
                f"within {window_seconds} seconds."
            ),
            severity=severity,
            source_ip=event.source_ip,
            username=None,
            host=event.host,
            matched_event_ids=[m.id for m in matches],
            window_seconds=window_seconds,
        )
