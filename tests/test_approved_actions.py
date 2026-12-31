from datetime import datetime, timedelta, timezone

import pytest

from agni.approved_actions import ActionPlan, ApprovalStore


@pytest.mark.asyncio
async def test_approval_is_single_use_and_owner_bound():
    store = ApprovalStore()
    plan = await store.create(100, 200, "create_role", "Helper", "Owner requested")

    assert await store.consume(plan.token, 100, 201) is None
    accepted = await store.consume(plan.token, 100, 200)
    assert accepted is not None
    assert accepted.kind == "create_role"
    assert await store.consume(plan.token, 100, 200) is None


@pytest.mark.asyncio
async def test_expired_plan_is_rejected():
    store = ApprovalStore()
    plan = await store.create(100, 200, "create_text_channel", "updates", "test")
    expired = ActionPlan(
        token=plan.token, guild_id=plan.guild_id, owner_id=plan.owner_id,
        kind=plan.kind, target_id=plan.target_id, name=plan.name, reason=plan.reason,
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
    )
    store._plans[expired.token] = expired

    assert await store.consume(expired.token, 100, 200) is None
