from __future__ import annotations

import asyncio
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal

import discord

from agni.discord_permissions import bot_can_manage_channels

log = logging.getLogger("agni.actions")

ActionKind = Literal["create_text_channel", "create_category", "create_role", "delete_channel"]
ALLOWED_ACTIONS = frozenset({"create_text_channel", "create_category", "create_role", "delete_channel"})
CHANNEL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,99}$")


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
    """Short-lived, single-use plans bound to the guild and its current owner."""

    def __init__(self) -> None:
        self._plans: dict[str, ActionPlan] = {}
        self._lock = asyncio.Lock()

    async def create(
        self, guild_id: int, owner_id: int, kind: ActionKind,
        name: str, reason: str, target_id: int | None = None,
    ) -> ActionPlan:
        if kind not in ALLOWED_ACTIONS:
            raise ValueError("Unsupported server action.")
        clean_name = name.strip()
        if not clean_name or len(clean_name) > 100:
            raise ValueError("Action name must contain 1–100 characters.")
        if kind in {"create_text_channel", "create_category"} and not CHANNEL_NAME_RE.fullmatch(clean_name):
            raise ValueError("Channel/category names must use lowercase letters, numbers, hyphens or underscores.")
        if kind == "delete_channel" and (target_id is None or target_id <= 0):
            raise ValueError("A valid target channel is required.")
        clean_reason = reason.strip()[:240] or "Owner request"
        plan = ActionPlan(
            token=secrets.token_urlsafe(24), guild_id=guild_id, owner_id=owner_id,
            kind=kind, target_id=target_id, name=clean_name, reason=clean_reason,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=3),
        )
        async with self._lock:
            self._purge_expired_locked()
            self._plans[plan.token] = plan
        return plan

    def _purge_expired_locked(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [token for token, plan in self._plans.items() if plan.expires_at <= now]
        for token in expired:
            self._plans.pop(token, None)

    async def consume(self, token: str, guild_id: int, owner_id: int) -> ActionPlan | None:
        async with self._lock:
            plan = self._plans.get(token)
            if plan is None:
                return None
            if plan.guild_id != guild_id or plan.owner_id != owner_id:
                return None
            self._plans.pop(token, None)
            if plan.expires_at <= datetime.now(timezone.utc):
                return None
            return plan


async def execute_approved_action(
    guild: discord.Guild, plan: ActionPlan, actor_id: int,
) -> ActionResult:
    """Execute only an allowlisted action after fresh owner and permission checks."""
    if plan.kind not in ALLOWED_ACTIONS:
        return ActionResult(False, "Unknown action type; action blocked.")
    if guild.id != plan.guild_id or guild.owner_id != plan.owner_id or actor_id != guild.owner_id:
        log.warning("Blocked owner/guild mismatch for action=%s guild=%s actor=%s", plan.kind, guild.id, actor_id)
        return ActionResult(False, "Approval owner or server mismatch. Action blocked.")
    if plan.expires_at <= datetime.now(timezone.utc):
        return ActionResult(False, "Approval expired. Create a fresh plan.")
    me = guild.me
    if me is None:
        return ActionResult(False, "AGNI's current server member data is unavailable.")

    try:
        if plan.kind in {"create_text_channel", "create_category"}:
            allowed, why = bot_can_manage_channels(guild)
            if not allowed:
                return ActionResult(False, why)
            audit_reason = f"Owner-approved AGNI action: {plan.reason}"[:512]
            if plan.kind == "create_text_channel":
                channel = await guild.create_text_channel(plan.name, reason=audit_reason)
                result = ActionResult(True, f"Created text channel {channel.mention}.", channel.id)
            else:
                category = await guild.create_category(plan.name, reason=audit_reason)
                result = ActionResult(True, f"Created category **{discord.utils.escape_markdown(category.name)}**.", category.id)
            log.info("Completed action=%s guild=%s actor=%s object=%s", plan.kind, guild.id, actor_id, result.object_id)
            return result

        if plan.kind == "create_role":
            if not (me.guild_permissions.administrator or me.guild_permissions.manage_roles):
                return ActionResult(False, "AGNI needs Manage Roles or Administrator.")
            role = await guild.create_role(
                name=plan.name, permissions=discord.Permissions.none(),
                reason=f"Owner-approved AGNI action: {plan.reason}"[:512],
            )
            log.info("Completed action=%s guild=%s actor=%s object=%s", plan.kind, guild.id, actor_id, role.id)
            return ActionResult(True, f"Created role **{discord.utils.escape_markdown(role.name)}** with no elevated permissions.", role.id)

        if plan.kind == "delete_channel":
            allowed, why = bot_can_manage_channels(guild)
            if not allowed:
                return ActionResult(False, why)
            channel = guild.get_channel(plan.target_id or 0)
            if channel is None:
                return ActionResult(False, "Target channel not found; action cancelled.")
            protected_ids = {guild.system_channel_id, guild.rules_channel_id, guild.public_updates_channel_id}
            if channel.id in protected_ids:
                return ActionResult(False, "A protected system/community channel cannot be deleted by this action.")
            channel_name = channel.name
            await channel.delete(reason=f"Owner-approved AGNI action: {plan.reason}"[:512])
            log.warning("Completed destructive action=%s guild=%s actor=%s target=%s", plan.kind, guild.id, actor_id, channel.id)
            return ActionResult(True, f"Deleted channel **{discord.utils.escape_markdown(channel_name)}**.", channel.id)

    except discord.Forbidden:
        log.warning("Discord denied action=%s guild=%s actor=%s", plan.kind, guild.id, actor_id)
        return ActionResult(False, "Discord denied the action. Check AGNI permissions and role hierarchy.")
    except discord.HTTPException as exc:
        log.exception("Discord API error during action=%s guild=%s", plan.kind, guild.id)
        return ActionResult(False, f"Discord API error ({exc.status}); check the server audit log before retrying.")

    return ActionResult(False, "Action was not executed.")
