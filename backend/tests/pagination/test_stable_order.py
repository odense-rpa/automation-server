from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app import enums
from app.database.models import AuditLog, Session, WorkItem
from app.database.repository import AuditLogRepository, WorkqueueRepository
from tests import generate_basic_data


@pytest.mark.parametrize("search", [None, "paging-test"])
async def test_session_log_pages_are_ordered_by_event_time_and_id(session, search):
    await generate_basic_data(session)
    process_session = Session(process_id=1, status=enums.SessionStatus.NEW)
    session.add(process_session)
    await session.commit()
    session_id = process_session.id
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    logs = [
        AuditLog(
            session_id=session_id,
            message="paging-test",
            event_timestamp=timestamp + timedelta(hours=1),
        ),
        AuditLog(
            session_id=session_id, message="paging-test", event_timestamp=timestamp
        ),
        AuditLog(
            session_id=session_id, message="paging-test", event_timestamp=timestamp
        ),
    ]
    session.add_all(logs)
    await session.commit()
    await session.execute(text("SET LOCAL enable_indexscan = off"))
    await session.execute(text("SET LOCAL enable_bitmapscan = off"))
    repo = AuditLogRepository(session)

    first, total = await repo.get_paginated(session_id, search=search, limit=2)
    second, _ = await repo.get_paginated(session_id, search=search, skip=2, limit=2)
    assert total == 3
    assert [log.id for log in first + second] == [logs[1].id, logs[2].id, logs[0].id]
    first = await repo.get_logs_by_session_id(session_id, search=search, limit=2)
    second = await repo.get_logs_by_session_id(
        session_id, search=search, skip=2, limit=2
    )
    assert [log.id for log in first + second] == [logs[1].id, logs[2].id, logs[0].id]


async def test_workitem_pages_break_updated_at_ties_by_id(session):
    await generate_basic_data(session)
    timestamp = datetime(2026, 1, 1)
    items = [
        WorkItem(
            workqueue_id=1,
            reference="paging-test",
            data={},
            locked=False,
            status=enums.WorkItemStatus.NEW,
            updated_at=timestamp,
        ),
        WorkItem(
            workqueue_id=1,
            reference="paging-test",
            data={},
            locked=False,
            status=enums.WorkItemStatus.NEW,
            updated_at=timestamp,
        ),
        WorkItem(
            workqueue_id=1,
            reference="paging-test",
            data={},
            locked=False,
            status=enums.WorkItemStatus.NEW,
            updated_at=timestamp + timedelta(hours=1),
        ),
    ]
    session.add_all(items)
    await session.commit()
    repo = WorkqueueRepository(session)
    first, total = await repo.get_workitems_paginated(1, search="paging-test", limit=2)
    second, _ = await repo.get_workitems_paginated(
        1, search="paging-test", skip=2, limit=2
    )
    assert total == 3
    assert [item.id for item in first + second] == [
        items[2].id,
        items[1].id,
        items[0].id,
    ]
