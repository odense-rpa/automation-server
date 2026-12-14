import time
from datetime import datetime

import pytest

from app.api.v1.schemas import AuditLogCreate, TriggerCreate, TriggerUpdate


@pytest.mark.parametrize("schema", [TriggerCreate, TriggerUpdate])
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-12-01T08:00:00+01:00", datetime(2026, 12, 1, 2)),
        ("2026-07-01T08:00:00Z", datetime(2026, 7, 1, 4)),
        ("2026-12-01T08:00:00", datetime(2026, 12, 1, 8)),
    ],
)
def test_trigger_date_uses_naive_local_time(schema, value, expected, monkeypatch):
    with monkeypatch.context() as env:
        env.setenv("TZ", "America/New_York")
        time.tzset()
        try:
            trigger = schema(type="date", date=value)
            assert trigger.date == expected
            assert trigger.date.tzinfo is None
        finally:
            env.undo()
            time.tzset()


def test_optional_trigger_date_remains_none():
    assert TriggerCreate(type="cron", cron="0 * * * *").date is None


def test_audit_event_timestamp_keeps_timezone():
    log = AuditLogCreate(message="event", event_timestamp="2026-12-01T08:00:00+01:00")
    assert log.event_timestamp.utcoffset().total_seconds() == 3600
