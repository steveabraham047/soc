from sqlalchemy.orm import Session

from app.models.log import ParsedEvent
from app.services.detection.base import AlertCandidate, DetectionRule

# Deliberately simple substring indicators, in the spirit of common Sigma rules for
# suspicious PowerShell usage (obfuscation, download cradles, AMSI/defense bypass).
_SUSPICIOUS_INDICATORS = (
    "-encodedcommand",
    "-enc ",
    "downloadstring",
    "downloadfile",
    "invoke-expression",
    "iex(",
    "invoke-mimikatz",
    "frombase64string",
    "-windowstyle hidden",
    "-w hidden",
    "-nop",
    "bypass",
    "net.webclient",
)


class SuspiciousPowerShellRule(DetectionRule):
    """Single-event content match — no correlation window, each hit is its own alert."""

    rule_name = "suspicious_powershell"

    def evaluate(self, event: ParsedEvent, db: Session) -> AlertCandidate | None:
        message_lower = event.message.lower()
        if "powershell" not in message_lower and "pwsh" not in message_lower:
            return None

        matched = [indicator for indicator in _SUSPICIOUS_INDICATORS if indicator in message_lower]
        if not matched:
            return None

        severity = "critical" if len(matched) >= 2 else "high"
        host_label = event.host or "unknown host"

        return AlertCandidate(
            rule_name=self.rule_name,
            group_key=event.host or event.username or "unknown",
            title=f"Suspicious PowerShell activity on {host_label}",
            description=f"Matched indicators: {', '.join(matched)}. Message: {event.message}",
            severity=severity,
            source_ip=event.source_ip,
            username=event.username,
            host=event.host,
            matched_event_ids=[event.id],
            window_seconds=0,
        )
