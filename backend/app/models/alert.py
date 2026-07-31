from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Alert(Base):
    """A fired detection. Repeated matches for the same rule + group_key within the
    rule's window extend this row (see AlertRepository) instead of spawning
    duplicates — the same anti-flooding pattern as ParsedEvent's occurrence_count."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_name: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    group_key: Mapped[str] = mapped_column(String(255), index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(10), index=True, nullable=False)

    source_ip: Mapped[str | None] = mapped_column(String(45), index=True, nullable=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    host: Mapped[str | None] = mapped_column(String(255), nullable=True)

    matched_event_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    first_triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    linked_events: Mapped[list["AlertEvent"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan"
    )


class AlertEvent(Base):
    """Links an alert to the parsed events that contributed to it (many-to-many:
    one event could theoretically match more than one rule)."""

    __tablename__ = "alert_events"

    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), primary_key=True)
    parsed_event_id: Mapped[int] = mapped_column(ForeignKey("parsed_events.id"), primary_key=True)

    alert: Mapped["Alert"] = relationship(back_populates="linked_events")
    parsed_event: Mapped["ParsedEvent"] = relationship()  # noqa: F821
