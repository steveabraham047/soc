from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.log import ParsedEvent


class StatsRepository:
    """Read-only aggregate queries backing the dashboard/statistics pages."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def alerts_by_severity(self) -> dict[str, int]:
        rows = self._db.query(Alert.severity, func.count(Alert.id)).group_by(Alert.severity).all()
        return {severity: count for severity, count in rows}

    def alerts_by_rule(self) -> dict[str, int]:
        rows = self._db.query(Alert.rule_name, func.count(Alert.id)).group_by(Alert.rule_name).all()
        return {rule_name: count for rule_name, count in rows}

    def events_by_source_type(self) -> dict[str, int]:
        rows = (
            self._db.query(ParsedEvent.source_type, func.count(ParsedEvent.id))
            .group_by(ParsedEvent.source_type)
            .all()
        )
        return {source_type: count for source_type, count in rows}

    def top_source_ips(self, *, limit: int = 10, since: datetime | None = None) -> list[tuple[str, int]]:
        query = self._db.query(
            ParsedEvent.source_ip, func.sum(ParsedEvent.occurrence_count)
        ).filter(ParsedEvent.source_ip.isnot(None))
        if since is not None:
            query = query.filter(ParsedEvent.event_time >= since)

        rows = (
            query.group_by(ParsedEvent.source_ip)
            .order_by(func.sum(ParsedEvent.occurrence_count).desc())
            .limit(limit)
            .all()
        )
        return [(source_ip, int(count)) for source_ip, count in rows]

    def events_over_time(
        self, *, since: datetime, bucket_minutes: int
    ) -> list[tuple[datetime, int]]:
        """A complete, zero-filled time series from `since` to now, bucketed every
        `bucket_minutes`. Bucketing is done in Python (not SQL date_trunc) so the
        bucket width can be an arbitrary number of minutes, not just fixed units."""
        bucket_seconds = bucket_minutes * 60
        now = datetime.now(timezone.utc)
        since_epoch = int(since.timestamp() // bucket_seconds) * bucket_seconds
        now_epoch = int(now.timestamp() // bucket_seconds) * bucket_seconds

        rows = (
            self._db.query(ParsedEvent.event_time, ParsedEvent.occurrence_count)
            .filter(ParsedEvent.event_time >= since)
            .all()
        )

        counts: dict[int, int] = {}
        for event_time, occurrence_count in rows:
            bucket_epoch = int(event_time.timestamp() // bucket_seconds) * bucket_seconds
            counts[bucket_epoch] = counts.get(bucket_epoch, 0) + occurrence_count

        series = []
        epoch = since_epoch
        while epoch <= now_epoch:
            series.append((datetime.fromtimestamp(epoch, tz=timezone.utc), counts.get(epoch, 0)))
            epoch += bucket_seconds
        return series
