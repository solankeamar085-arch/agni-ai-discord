from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import asyncio

import pytest

from agni.approved_actions import ActionPlan, ApprovalStore, execute_approved_action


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


@pytest.mark.asyncio
async def test_invalid_action_and_channel_name_are_rejected():
    store = ApprovalStore()
    with pytest.raises(ValueError):
        await store.create(1, 2, "unknown", "x", "test")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await store.create(1, 2, "create_text_channel", "Bad Channel Name", "test")


@pytest.mark.asyncio
async def test_concurrent_approval_can_only_be_consumed_once():
    store = ApprovalStore()
    plan = await store.create(1, 2, "create_role", "Helper", "test")
    first, second = await asyncio.gather(
        store.consume(plan.token, 1, 2),
        store.consume(plan.token, 1, 2),
    )
    assert sum(item is not None for item in (first, second)) == 1


@pytest.mark.asyncio
async def test_execution_blocks_wrong_guild_before_mutation():
    calls = []

    async def create_text_channel(name, reason=None):
        calls.append(name)
        return SimpleNamespace(id=999, mention="#updates")

    guild = SimpleNamespace(
        id=10, owner_id=20,
        me=SimpleNamespace(guild_permissions=SimpleNamespace(administrator=True, manage_channels=True)),
        create_text_channel=create_text_channel,
    )
    plan = await ApprovalStore().create(11, 20, "create_text_channel", "updates", "test")
    result = await execute_approved_action(guild, plan, actor_id=20)  # type: ignore[arg-type]
    assert not result.success
    assert calls == []


@pytest.mark.asyncio
async def test_execution_rechecks_current_permissions():
    calls = []

    async def create_text_channel(name, reason=None):
        calls.append(name)
        return SimpleNamespace(id=999, mention="#updates")

    guild = SimpleNamespace(
        id=10, owner_id=20,
        me=SimpleNamespace(guild_permissions=SimpleNamespace(administrator=False, manage_channels=False)),
        create_text_channel=create_text_channel,
    )
    plan = await ApprovalStore().create(10, 20, "create_text_channel", "updates", "test")
    result = await execute_approved_action(guild, plan, actor_id=20)  # type: ignore[arg-type]
    assert not result.success
    assert calls == []
