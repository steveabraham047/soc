from app.services.parsers.base import ParsedEventData


class GenericLogParser:
    """No structured format assumed — stores the whole line as the message.
    Always succeeds; used for source_type=generic, not as a silent fallback for
    other parsers' failures."""

    def parse(self, raw_content: str) -> ParsedEventData:
        return ParsedEventData(message=raw_content.strip(), severity="info", raw_fields={})
