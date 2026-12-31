from __future__ import annotations

from dataclasses import dataclass

import discord


@dataclass(frozen=True, slots=True)
class PermissionReport:
    administrator: bool
    missing: tuple[str, ...]
    can_manage_roles: bool
    can_manage_channels: bool


def get_bot_permission_report(guild: discord.Guild) -> PermissionReport:
    """Inspect actual permissions granted to AGNI in a guild; never assume invite perms."""
    me = guild.me
    if me is None:
        return PermissionReport(False, ("Bot member cache unavailable",), False, False)

    perms = me.guild_permissions
    required = {
        "View Channels": perms.view_channel,
        "Send Messages": perms.send_messages,
        "Read Message History": perms.read_message_history,
        "Manage Channels": perms.manage_channels,
        "Manage Roles": perms.manage_roles,
        "Manage Server": perms.manage_guild,
        "Manage Messages": perms.manage_messages,
        "Moderate Members": perms.moderate_members,
        "Kick Members": perms.kick_members,
        "Ban Members": perms.ban_members,
        "Manage Webhooks": perms.manage_webhooks,
    }
    missing = tuple(name for name, granted in required.items() if not granted)
    return PermissionReport(
        administrator=perms.administrator,
        missing=missing,
        can_manage_roles=perms.administrator or perms.manage_roles,
        can_manage_channels=perms.administrator or perms.manage_channels,
    )


def bot_can_manage_role(guild: discord.Guild, target: discord.Role) -> tuple[bool, str]:
    """Respect Discord role hierarchy; admin permission does not bypass hierarchy."""
    me = guild.me
    if me is None:
        return False, "AGNI's server member data is unavailable."
    if target.is_default():
        return False, "The @everyone role cannot be edited as a normal role."
    if target.managed:
        return False, "This role is managed by a Discord integration and cannot be edited by AGNI."
    if target >= me.top_role:
        return False, "This role is at or above AGNI's highest role. Move AGNI's role higher first."
    if not (me.guild_permissions.administrator or me.guild_permissions.manage_roles):
        return False, "AGNI needs Manage Roles or Administrator permission for this action."
    return True, "Allowed by current permissions and role hierarchy."


def bot_can_manage_channels(guild: discord.Guild) -> tuple[bool, str]:
    me = guild.me
    if me is None:
        return False, "AGNI's server member data is unavailable."
    if not (me.guild_permissions.administrator or me.guild_permissions.manage_channels):
        return False, "AGNI needs Manage Channels or Administrator permission."
    return True, "Allowed by current permissions."
