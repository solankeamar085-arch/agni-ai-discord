from __future__ import annotations

import asyncio
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal

import discord

from agni.discord_permissions import bot_can_manage_channels, bot_can_manage_role


ActionKind = Literal["create_text_channel", "create_category", "create_role", "delete_channel"]


@dataclass(frozen=True, slots=True)
class ActionPlan:
    token: str
    guild_id: int
    owner_id: int
    kind: ActionKind
    target_id: int | None
    name: str
    reason: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class ActionResult:
    success: bool
    message: str
    object_id: int | None = None


class ApprovalStore:
    """Short-lived in-memory plans; approvals are bound to one guild and owner."""
    def __init__(self) -> None:
        self._plans: dict[str, ActionPlan] = {}
        self._lock = asyncio.Lock()

    async def create(
        self, guild_id: int, owner_id: int, kind: ActionKind,
        name: str, reason: str, target_id: int | None = None,
    ) -> ActionPlan:
        plan = ActionPlan(
            token=secrets.token_urlsafe(8), guild_id=guild_id, owner_id=owner_id,
            kind=kind, target_id=target_id, name=name[:90], reason=reason[:240],
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=3),
        )
        async with self._lock:
            self._plans[plan.token] = plan
        return plan

    async def consume(self, token: str, guild_id: int, owner_id: int) -> ActionPlan | None:
        async with self._lock:
            plan = self._plans.pop(token, None)
        if plan is None or plan.guild_id != guild_id or plan.owner_id != owner_id:
            return None
        if plan.expires_at < datetime.now(timezone.utc):
            return None
        return plan


async def execute_approved_action(
    guild: discord.Guild, plan: ActionPlan, actor_id: int,
) -> ActionResult:
    """Run only a reviewed allowlisted action, with fresh owner and permission checks."""
    if guild.id != plan.guild_id or guild.owner_id != plan.owner_id or actor_id != guild.owner_id:
        return ActionResult(False, "Approval owner or server mismatch. Action blocked.")
    me = guild.me
    if me is None:
        return ActionResult(False, "AGNI's current server member data is unavailable.")
    try:
        if plan.kind == "create_text_channel":
            allowed, why = bot_can_manage_channels(guild)
            if not allowed:
                return ActionResult(False, why)
            channel = await guild.create_text_channel(
                name=plan.name, reason=f"Owner-approved AGNI action: {plan.reason}"
            )
            return ActionResult(True, f"Created text channel {channel.mention}.", channel.id)

        if plan.kind == "create_category":
            allowed, why = bot_can_manage_channels(guild)
            if not allowed:
                return ActionResult(False, why)
            category = await guild.create_category(
                name=plan.name, reason=f"Owner-approved AGNI action: {plan.reason}"
            )
            return ActionResult(True, f"Created category **{category.name}**.", category.id)

        if plan.kind == "create_role":
            if not (me.guild_permissions.administrator or me.guild_permissions.manage_roles):
                return ActionResult(False, "AGNI needs Manage Roles or Administrator.")
            role = await guild.create_role(
                name=plan.name, permissions=discord.Permissions.none(),
                reason=f"Owner-approved AGNI action: {plan.reason}",
            )
            return ActionResult(True, f"Created role **{role.name}** with no elevated permissions.", role.id)

        if plan.kind == "delete_channel":
            allowed, why = bot_can_manage_channels(guild)
            if not allowed:
                return ActionResult(False, why)
            channel = guild.get_channel(plan.target_id or 0)
            if channel is None:
                return ActionResult(False, "Target channel not found; action cancelled.")
            if channel.id == guild.system_channel_id or channel.id == guild.rules_channel_id:
                return ActionResult(False, "System/rules channel deletion is blocked by AGNI's safety guard.")
            await channel.delete(reason=f"Owner-approved AGNI action: {plan.reason}")
            return ActionResult(True, f"Deleted channel **{channel.name}**.", channel.id)

        return ActionResult(False, "Unknown action type; action blocked.")
    except discord.Forbidden:
        return ActionResult(False, "Discord denied the action. Check AGNI permissions and role hierarchy.")
    except discord.HTTPException as exc:
        return ActionResult(False, f"Discord API error ({exc.status}); action did not complete.")
