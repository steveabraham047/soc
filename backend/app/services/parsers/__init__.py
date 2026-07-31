"""Strategy registry: one parser per log source type."""

from app.models.log_enums import LogSourceType
from app.services.parsers.apache_parser import ApacheLogParser
from app.services.parsers.base import LogParseError, LogParser, ParsedEventData
from app.services.parsers.generic_parser import GenericLogParser
from app.services.parsers.syslog_parser import SyslogParser
from app.services.parsers.windows_event_parser import WindowsEventParser

_PARSERS: dict[str, LogParser] = {
    LogSourceType.WINDOWS_EVENT.value: WindowsEventParser(),
    LogSourceType.LINUX_SYSLOG.value: SyslogParser(),
    LogSourceType.APACHE_ACCESS.value: ApacheLogParser(),
    LogSourceType.GENERIC.value: GenericLogParser(),
}


def get_parser(source_type: str) -> LogParser:
    try:
        return _PARSERS[source_type]
    except KeyError as exc:
        raise ValueError(f"No parser registered for source type: {source_type}") from exc


__all__ = ["LogParseError", "LogParser", "ParsedEventData", "get_parser"]
