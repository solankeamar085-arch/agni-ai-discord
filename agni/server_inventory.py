from __future__ import annotations

from dataclasses import dataclass

import discord


RISKY_PERMISSIONS = (
    ("Administrator", "administrator"),
    ("Manage Server", "manage_guild"),
    ("Manage Roles", "manage_roles"),
    ("Manage Channels", "manage_channels"),
    ("Ban Members", "ban_members"),
    ("Kick Members", "kick_members"),
    ("Manage Webhooks", "manage_webhooks"),
)


@dataclass(frozen=True, slots=True)
class ServerScan:
    summary: str
    risky_roles: tuple[str, ...]
    role_inventory: str
    channel_inventory: str
    agni_status: str


def _short_list(values: list[str], limit: int = 30) -> str:
    if not values:
        return "None"
    shown = values[:limit]
    result = "\n".join(f"• {item}" for item in shown)
    if len(values) > limit:
        result += f"\n• …and {len(values) - limit} more"
    return result[:3900]


def scan_guild(guild: discord.Guild) -> ServerScan:
    """Read-only inventory. This function never changes guild configuration."""
    roles = sorted(guild.roles, key=lambda role: role.position, reverse=True)
    channels = sorted(guild.channels, key=lambda channel: (channel.category_id or 0, channel.position))
    risky: list[str] = []

    for role in roles:
        if role.is_default() or role.managed:
            continue
        enabled = [
            label for label, attribute in RISKY_PERMISSIONS
            if getattr(role.permissions, attribute, False)
        ]
        if enabled:
            risky.append(f"{role.name} — {', '.join(enabled)}")

    text_channels = [channel for channel in channels if isinstance(channel, discord.TextChannel)]
    voice_channels = [channel for channel in channels if isinstance(channel, discord.VoiceChannel)]
    categories = [channel for channel in channels if isinstance(channel, discord.CategoryChannel)]
    forums = [channel for channel in channels if isinstance(channel, discord.ForumChannel)]
    me = guild.me
    if me is None:
        agni_status = "AGNI member/permission cache unavailable; refresh guild cache and retry."
    else:
        agni_status = (
            f"AGNI top role: {me.top_role.name} (position {me.top_role.position})\n"
            f"Administrator: {'Yes' if me.guild_permissions.administrator else 'No'}\n"
            f"Manage Roles: {'Yes' if me.guild_permissions.manage_roles else 'No'}\n"
            f"Manage Channels: {'Yes' if me.guild_permissions.manage_channels else 'No'}"
        )

    summary = (
        f"**Server:** {guild.name}\n"
        f"**Owner:** <@{guild.owner_id}>\n"
        f"**Members:** {guild.member_count or 'Unknown'}\n"
        f"**Roles:** {len(roles)} • **Categories:** {len(categories)}\n"
        f"**Text channels:** {len(text_channels)} • **Voice:** {len(voice_channels)} • **Forums:** {len(forums)}"
    )
    role_inventory = _short_list([f"{role.name} (pos {role.position})" for role in roles])
    channel_inventory = _short_list([
        f"{channel.name} [{channel.type.name}]"
        + (f" — {channel.category.name}" if channel.category else "")
        for channel in channels
    ])
    return ServerScan(
        summary=summary,
        risky_roles=tuple(risky),
        role_inventory=role_inventory,
        channel_inventory=channel_inventory,
        agni_status=agni_status,
    )


def build_scan_embeds(guild: discord.Guild) -> list[discord.Embed]:
    report = scan_guild(guild)
    embeds = [
        discord.Embed(
            title="AGNI AI • Server Intelligence Scan",
            description=report.summary + "\n\n**AGNI permission & hierarchy**\n" + report.agni_status,
            color=discord.Color.orange(),
        ),
        discord.Embed(
            title="Risk Review • Elevated Permission Roles",
            description=_short_list(list(report.risky_roles)) if report.risky_roles else "No roles with the listed high-impact permissions were found.",
            color=discord.Color.gold(),
        ),
        discord.Embed(title="Role Inventory", description=report.role_inventory, color=discord.Color.blurple()),
        discord.Embed(title="Channel Inventory", description=report.channel_inventory, color=discord.Color.blurple()),
    ]
    embeds[-1].set_footer(text="Read-only scan • No settings changed • Review findings before any fix")
    return embeds
