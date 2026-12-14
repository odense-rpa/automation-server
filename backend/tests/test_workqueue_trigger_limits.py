import pytest
from pydantic import ValidationError

from app.api.v1.schemas import TriggerCreate, TriggerUpdate
from app.scheduler.utils import should_scale_up


@pytest.mark.parametrize("schema", [TriggerCreate, TriggerUpdate])
def test_workqueue_trigger_default_can_start_a_session(schema):
    trigger = schema(type="workqueue", workqueue_id=1)
    assert trigger.workqueue_resource_limit == 1
    assert should_scale_up([], 1, trigger.workqueue_resource_limit)


@pytest.mark.parametrize("schema", [TriggerCreate, TriggerUpdate])
@pytest.mark.parametrize("limit", [0, -1])
def test_workqueue_trigger_rejects_nonpositive_limit(schema, limit):
    with pytest.raises(ValidationError, match="resource limit"):
        schema(type="workqueue", workqueue_id=1, workqueue_resource_limit=limit)


@pytest.mark.parametrize("schema", [TriggerCreate, TriggerUpdate])
def test_other_trigger_types_can_keep_zero_workqueue_limit(schema):
    trigger = schema(type="cron", cron="0 * * * *", workqueue_resource_limit=0)
    assert trigger.workqueue_resource_limit == 0
