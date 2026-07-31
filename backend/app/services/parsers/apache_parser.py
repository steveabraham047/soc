import re
from datetime import datetime

from app.services.parsers.base import LogParseError, ParsedEventData

_APACHE_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+(?P<user>\S+)\s+\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<method>[A-Z]+)\s+(?P<path>\S+)\s+(?P<protocol>[^"]+)"\s+'
    r'(?P<status>\d{3})\s+(?P<size>\S+)'
    r'(?:\s+"(?P<referer>[^"]*)"\s+"(?P<agent>[^"]*)")?\s*$'
)


def _severity_from_status(status: int) -> str:
    if status >= 500:
        return "high"
    if status >= 400:
        return "medium"
    return "info"


class ApacheLogParser:
    """Parses Apache/Nginx Common and Combined Log Format access log lines."""

    def parse(self, raw_content: str) -> ParsedEventData:
        match = _APACHE_RE.match(raw_content.strip())
        if not match:
            raise LogParseError("Line does not match Apache Common/Combined Log Format")

        fields = match.groupdict()
        status = int(fields["status"])

        try:
            event_time = datetime.strptime(fields["timestamp"], "%d/%b/%Y:%H:%M:%S %z")
        except ValueError:
            event_time = None

        username = fields["user"] if fields["user"] != "-" else None
        size = None if fields["size"] == "-" else fields["size"]

        return ParsedEventData(
            event_time=event_time,
            source_ip=fields["ip"],
            username=username,
            severity=_severity_from_status(status),
            message=f'{fields["method"]} {fields["path"]} {fields["protocol"]} -> {status}',
            raw_fields={
                "format": "apache_combined",
                "method": fields["method"],
                "path": fields["path"],
                "protocol": fields["protocol"],
                "status": status,
                "size": size,
                "referer": fields.get("referer"),
                "user_agent": fields.get("agent"),
            },
        )
