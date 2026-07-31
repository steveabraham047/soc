import json
import re
from datetime import datetime
from xml.etree import ElementTree

from app.services.parsers.base import LogParseError, ParsedEventData

_STRIP_NAMESPACE_RE = re.compile(r"""\sxmlns=(?:"[^"]*"|'[^']*')""")
_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

_LEVEL_TEXT_MAP = {
    "critical": "critical",
    "error": "high",
    "warning": "medium",
    "information": "info",
    "informational": "info",
    "verbose": "low",
}
_LEVEL_NUMERIC_MAP = {
    "1": "critical",
    "2": "high",
    "3": "medium",
    "4": "info",
    "5": "low",
}


def _normalize_level(level: str | int | None) -> str:
    if level is None:
        return "info"
    level_str = str(level).strip().lower()
    return _LEVEL_TEXT_MAP.get(level_str) or _LEVEL_NUMERIC_MAP.get(level_str, "info")


def _parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class WindowsEventParser:
    """Parses Windows Event Log entries submitted either as JSON (from agents/APIs
    that already render the event) or as the per-event XML fragment produced by
    Event Viewer's "Copy Details as XML" / XML export."""

    def parse(self, raw_content: str) -> ParsedEventData:
        stripped = raw_content.strip()
        if stripped.startswith("{"):
            return self._from_json(stripped)
        if stripped.startswith("<"):
            return self._from_xml(stripped)
        raise LogParseError("Windows event content must be a JSON object or an XML <Event> fragment")

    def _from_json(self, content: str) -> ParsedEventData:
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise LogParseError(f"Invalid JSON: {exc}") from exc

        event_id = data.get("EventID")
        message = data.get("Message") or f"Event {event_id} from {data.get('Provider', 'unknown provider')}"
        ip_value = data.get("IpAddress")
        ip_match = None if ip_value else _IP_RE.search(message)

        return ParsedEventData(
            event_time=_parse_timestamp(data.get("TimeCreated")),
            host=data.get("Computer"),
            source_ip=ip_value or (ip_match.group(0) if ip_match else None),
            username=data.get("TargetUserName"),
            event_id=str(event_id) if event_id is not None else None,
            severity=_normalize_level(data.get("Level")),
            message=message,
            raw_fields=data,
        )

    def _from_xml(self, content: str) -> ParsedEventData:
        cleaned = _STRIP_NAMESPACE_RE.sub("", content)
        try:
            root = ElementTree.fromstring(cleaned)
        except ElementTree.ParseError as exc:
            raise LogParseError(f"Invalid XML: {exc}") from exc

        system = root.find("System")
        if system is None:
            raise LogParseError("Windows event XML is missing the <System> element")

        provider_el = system.find("Provider")
        provider = provider_el.get("Name") if provider_el is not None else "unknown"
        event_id_el = system.find("EventID")
        event_id = event_id_el.text if event_id_el is not None else None
        level_el = system.find("Level")
        level = level_el.text if level_el is not None else None
        time_el = system.find("TimeCreated")
        time_raw = time_el.get("SystemTime") if time_el is not None else None
        computer_el = system.find("Computer")
        computer = computer_el.text if computer_el is not None else None

        event_data: dict[str, str] = {}
        event_data_el = root.find("EventData")
        if event_data_el is not None:
            for data_el in event_data_el.findall("Data"):
                name = data_el.get("Name") or "Data"
                event_data[name] = data_el.text or ""

        # Raw XML exports don't include rendered message text — that requires the
        # provider's message-table resources, which we don't have access to here —
        # so a readable summary is synthesized from the structured EventData instead.
        summary = ", ".join(f"{key}={value}" for key, value in event_data.items())
        base_message = f"{provider} (Event ID {event_id})"
        message = f"{base_message}: {summary}" if summary else base_message

        ip_value = event_data.get("IpAddress")
        ip_match = None if ip_value else _IP_RE.search(summary)

        return ParsedEventData(
            event_time=_parse_timestamp(time_raw),
            host=computer,
            source_ip=ip_value or (ip_match.group(0) if ip_match else None),
            username=event_data.get("TargetUserName") or event_data.get("SubjectUserName"),
            event_id=event_id,
            severity=_normalize_level(level),
            message=message,
            raw_fields={"provider": provider, **event_data},
        )
