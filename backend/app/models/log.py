from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.log_enums import ParseStatus


class ParsedEvent(Base):
    """A normalized, deduplicated security event. One row may represent many
    identical raw occurrences (see `occurrence_count` / `last_seen_at`)."""

    __tablename__ = "parsed_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_type: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    event_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    host: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    source_ip: Mapped[str | None] = mapped_column(String(45), index=True, nullable=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    event_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    severity: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_fields: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    raw_logs: Mapped[list["RawLog"]] = relationship(back_populates="parsed_event")


class RawLog(Base):
    """The verbatim, unmodified log entry exactly as received. Never mutated after
    creation — this is the forensic source of truth that survives parser bugs."""

    __tablename__ = "raw_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_type: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    ingestion_method: Mapped[str] = mapped_column(String(10), nullable=False)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    source_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    submitted_by_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    submitted_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    parsed_event_id: Mapped[int | None] = mapped_column(
        ForeignKey("parsed_events.id"), nullable=True, index=True
    )
    parse_status: Mapped[str] = mapped_column(
        String(10), nullable=False, default=ParseStatus.FAILED.value
    )
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    parsed_event: Mapped["ParsedEvent | None"] = relationship(back_populates="raw_logs")
