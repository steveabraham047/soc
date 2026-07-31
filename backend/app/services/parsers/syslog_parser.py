import re
from datetime import datetime, timezone

from app.services.parsers.base import LogParseError, ParsedEventData

_RFC5424_RE = re.compile(
    r"^<(?P<pri>\d{1,3})>(?P<version>\d+)\s+(?P<timestamp>\S+)\s+(?P<hostname>\S+)\s+"
    r"(?P<appname>\S+)\s+(?P<procid>\S+)\s+(?P<msgid>\S+)\s+(?P<sd>(?:\[.*\]|-))\s+(?P<message>.*)$"
)
_RFC3164_RE = re.compile(
    r"^<(?P<pri>\d{1,3})>(?P<timestamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<hostname>\S+)\s+(?P<tag>[^:\[\s]+)(?:\[(?P<pid>\d+)\])?:\s*(?P<message>.*)$"
)
_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

_SEVERITY_BY_SYSLOG_LEVEL = {
    0: "critical",
    1: "critical",
    2: "critical",
    3: "high",
    4: "medium",
    5: "info",
    6: "info",
    7: "low",
}


def _severity_from_pri(pri: int) -> str:
    return _SEVERITY_BY_SYSLOG_LEVEL.get(pri & 0x07, "info")


class SyslogParser:
    """Parses RFC 5424 and RFC 3164 (BSD) syslog lines."""

    def parse(self, raw_content: str) -> ParsedEventData:
        line = raw_content.strip()

        match = _RFC5424_RE.match(line)
        if match:
            return self._from_rfc5424(match)

        match = _RFC3164_RE.match(line)
        if match:
            return self._from_rfc3164(match)

        raise LogParseError("Line does not match RFC 5424 or RFC 3164 syslog format")

    def _from_rfc5424(self, match: re.Match) -> ParsedEventData:
        fields = match.groupdict()
        pri = int(fields["pri"])

        try:
            event_time = datetime.fromisoformat(fields["timestamp"].replace("Z", "+00:00"))
        except ValueError:
            event_time = None

        message = fields["message"]
        ip_match = _IP_RE.search(message)

        return ParsedEventData(
            event_time=event_time,
            host=fields["hostname"] if fields["hostname"] != "-" else None,
            source_ip=ip_match.group(0) if ip_match else None,
            event_id=fields["appname"] if fields["appname"] != "-" else None,
            severity=_severity_from_pri(pri),
            message=message,
            raw_fields={
                "format": "rfc5424",
                "facility": pri >> 3,
                "syslog_severity": pri & 0x07,
                "appname": fields["appname"],
                "procid": fields["procid"],
                "msgid": fields["msgid"],
                "structured_data": fields["sd"],
            },
        )

    def _from_rfc3164(self, match: re.Match) -> ParsedEventData:
        fields = match.groupdict()
        pri = int(fields["pri"])

        try:
            # RFC 3164 timestamps omit the year; assume the current year.
            year = datetime.now(timezone.utc).year
            event_time = datetime.strptime(f"{year} {fields['timestamp']}", "%Y %b %d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            event_time = None

        message = fields["message"]
        ip_match = _IP_RE.search(message)

        return ParsedEventData(
            event_time=event_time,
            host=fields["hostname"],
            source_ip=ip_match.group(0) if ip_match else None,
            event_id=fields["tag"],
            severity=_severity_from_pri(pri),
            message=message,
            raw_fields={
                "format": "rfc3164",
                "facility": pri >> 3,
                "syslog_severity": pri & 0x07,
                "tag": fields["tag"],
                "pid": fields.get("pid"),
            },
        )
