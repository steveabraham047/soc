from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertEvent


class AlertRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, alert_id: int) -> Alert | None:
        return self._db.get(Alert, alert_id)

    def find_active(self, *, rule_name: str, group_key: str, since: datetime) -> Alert | None:
        return (
            self._db.query(Alert)
            .filter(
                Alert.rule_name == rule_name,
                Alert.group_key == group_key,
                Alert.last_triggered_at >= since,
            )
            .order_by(Alert.last_triggered_at.desc())
            .first()
        )

    def create(
        self,
        *,
        rule_name: str,
        group_key: str,
        title: str,
        description: str,
        severity: str,
        event_time: datetime,
        matched_event_ids: list[int],
        source_ip: str | None = None,
        username: str | None = None,
        host: str | None = None,
    ) -> Alert:
        alert = Alert(
            rule_name=rule_name,
            group_key=group_key,
            title=title,
            description=description,
            severity=severity,
            source_ip=source_ip,
            username=username,
            host=host,
            matched_event_count=len(matched_event_ids),
            first_triggered_at=event_time,
            last_triggered_at=event_time,
        )
        alert.linked_events = [AlertEvent(parsed_event_id=event_id) for event_id in matched_event_ids]
        self._db.add(alert)
        self._db.commit()
        self._db.refresh(alert)
        return alert

    def extend(
        self,
        alert: Alert,
        *,
        description: str,
        severity: str,
        event_time: datetime,
        matched_event_ids: list[int],
    ) -> Alert:
        existing_ids = {link.parsed_event_id for link in alert.linked_events}
        for event_id in matched_event_ids:
            if event_id not in existing_ids:
                alert.linked_events.append(AlertEvent(parsed_event_id=event_id))
                existing_ids.add(event_id)

        alert.matched_event_count = len(existing_ids)
        alert.description = description
        alert.severity = severity  # severity can escalate as more matches accumulate
        alert.last_triggered_at = max(alert.last_triggered_at, event_time)
        self._db.commit()
        self._db.refresh(alert)
        return alert

    def search(
        self,
        *,
        rule_name: str | None = None,
        severity: str | None = None,
        source_ip: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Alert], int]:
        query = self._db.query(Alert)
        if rule_name:
            query = query.filter(Alert.rule_name == rule_name)
        if severity:
            query = query.filter(Alert.severity == severity)
        if source_ip:
            query = query.filter(Alert.source_ip == source_ip)

        total = query.with_entities(func.count(Alert.id)).scalar() or 0
        items = query.order_by(Alert.last_triggered_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def find_related(
        self, *, source_ip: str | None, username: str | None, limit: int = 10
    ) -> list[Alert]:
        """Alerts sharing this source IP or username — surfaced on the Incident
        Details page so an analyst can see whether an event was part of a
        detected incident."""
        if not source_ip and not username:
            return []

        conditions = []
        if source_ip:
            conditions.append(Alert.source_ip == source_ip)
        if username:
            conditions.append(Alert.username == username)

        return (
            self._db.query(Alert)
            .filter(or_(*conditions))
            .order_by(Alert.last_triggered_at.desc())
            .limit(limit)
            .all()
        )
