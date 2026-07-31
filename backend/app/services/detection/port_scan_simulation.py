from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.log import ParsedEvent
from app.services.detection.base import AlertCandidate, DetectionRule

settings = get_settings()

_SCANNABLE_SOURCE_TYPES = ("linux_syslog", "apache_access")


class PortScanSimulationRule(DetectionRule):
    """Approximates port-scan detection from application/OS logs. We don't collect
    raw packet or port-level flow data, so this flags a burst of many distinct log
    events from a single source IP in a short window as a volumetric proxy — not a
    real port-level scan detection, hence "(simulated)"."""

    rule_name = "port_scan_simulation"

    def evaluate(self, event: ParsedEvent, db: Session) -> AlertCandidate | None:
        if event.source_type not in _SCANNABLE_SOURCE_TYPES or not event.source_ip:
            return None

        window_seconds = settings.detection_port_scan_window_seconds
        now = event.last_seen_at
        window_start = now - timedelta(seconds=window_seconds)

        matches = (
            db.query(ParsedEvent)
            .filter(
                ParsedEvent.source_type.in_(_SCANNABLE_SOURCE_TYPES),
                ParsedEvent.source_ip == event.source_ip,
                ParsedEvent.last_seen_at >= window_start,
                ParsedEvent.last_seen_at <= now,
            )
            .all()
        )
        total_hits = sum(m.occurrence_count for m in matches)

        threshold = settings.detection_port_scan_threshold
        if total_hits < threshold:
            return None

        severity = "high" if total_hits >= threshold * 2 else "medium"

        return AlertCandidate(
            rule_name=self.rule_name,
            group_key=event.source_ip,
            title=f"Possible port scan (simulated) from {event.source_ip}",
            description=(
                f"{total_hits} distinct log events from {event.source_ip} within "
                f"{window_seconds} seconds. Simulated volumetric proxy for scan "
                "activity — no raw port/flow data is collected in this version."
            ),
            severity=severity,
            source_ip=event.source_ip,
            username=None,
            host=event.host,
            matched_event_ids=[m.id for m in matches],
            window_seconds=window_seconds,
        )
