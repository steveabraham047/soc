from enum import StrEnum


class LogSourceType(StrEnum):
    WINDOWS_EVENT = "windows_event"
    LINUX_SYSLOG = "linux_syslog"
    APACHE_ACCESS = "apache_access"
    GENERIC = "generic"


class IngestionMethod(StrEnum):
    UPLOAD = "upload"
    API = "api"


class ParseStatus(StrEnum):
    PARSED = "parsed"
    FAILED = "failed"


class EventSeverity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"
