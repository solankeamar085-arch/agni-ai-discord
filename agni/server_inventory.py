from __future__ import annotations

from dataclasses import dataclass

import discord


RISKY_PERMISSIONS = (
    ("Administrator", "administrator", "critical"),
    ("Manage Server", "manage_guild", "high"),
    ("Manage Roles", "manage_roles", "high"),
    ("Manage Channels", "manage_channels", "high"),
    ("Ban Members", "ban_members", "high"),
    ("Kick Members", "kick_members", "medium"),
    ("Manage Webhooks", "manage_webhooks", "high"),
)


@dataclass(frozen=True, slots=True)
class RiskFinding:
    severity: str
    role_name: str
    permissions: tuple[str, ...]
    role_id: int


@dataclass(frozen=True, slots=True)
class ServerScan:
    summary: str
    risky_roles: tuple[str, ...]
    role_inventory: str
    channel_inventory: str
    agni_status: str
    findings: tuple[RiskFinding, ...]
    recommendations: tuple[str, ...]


def _safe(value: str) -> str:
    return discord.utils.escape_markdown(discord.utils.escape_mentions(value))


def _short_list(values: list[str], limit: int = 30) -> str:
    if not values:
        return "None"
    shown = values[:limit]
    result = "\n".join(f"• {item}" for item in shown)
    if len(values) > limit:
        result += f"\n• …and {len(values) - limit} more"
    return result[:3900]


def scan_guild(guild: discord.Guild) -> ServerScan:
    """Read-only inventory and risk review. Never changes guild configuration."""
    roles = sorted(guild.roles, key=lambda role: role.position, reverse=True)
    channels = sorted(guild.channels, key=lambda channel: (channel.category_id or 0, channel.position))
    risky: list[str] = []
    findings: list[RiskFinding] = []

    for role in roles:
        if role.is_default() or role.managed:
            continue
        enabled = [
            (label, severity) for label, attribute, severity in RISKY_PERMISSIONS
            if getattr(role.permissions, attribute, False)
        ]
        if enabled:
            severity = "critical" if any(level == "critical" for _, level in enabled) else (
                "high" if any(level == "high" for _, level in enabled) else "medium"
            )
            labels = tuple(label for label, _ in enabled)
            findings.append(RiskFinding(severity, role.name, labels, role.id))
            risky.append(f"{_safe(role.name)} — {', '.join(labels)} [{severity.upper()}]")

    text_channels = [channel for channel in channels if isinstance(channel, discord.TextChannel)]
    voice_channels = [channel for channel in channels if isinstance(channel, discord.VoiceChannel)]
    categories = [channel for channel in channels if isinstance(channel, discord.CategoryChannel)]
    forums = [channel for channel in channels if isinstance(channel, discord.ForumChannel)]
    me = guild.me
    recommendations: list[str] = []

    if me is None:
        agni_status = "AGNI member/permission cache unavailable; refresh guild cache and retry."
        recommendations.append("Refresh AGNI's guild member cache before attempting any server action.")
    else:
        perms = me.guild_permissions
        agni_status = (
            f"AGNI top role: {_safe(me.top_role.name)} (position {me.top_role.position})\n"
            f"Administrator: {'Yes' if perms.administrator else 'No'}\n"
            f"Manage Roles: {'Yes' if perms.manage_roles else 'No'}\n"
            f"Manage Channels: {'Yes' if perms.manage_channels else 'No'}"
        )
        if not (perms.administrator or perms.manage_roles):
            recommendations.append("Grant Manage Roles only if role-management features are required.")
        if not (perms.administrator or perms.manage_channels):
            recommendations.append("Grant Manage Channels only if channel-management features are required.")
        if findings:
            recommendations.append("Review each elevated role with its owner; remove unnecessary permissions manually or through a separately approved change.")
        if not recommendations:
            recommendations.append("No immediate AGNI permission prerequisite was detected; continue reviewing role access periodically.")

    summary = (
        f"**Server:** {_safe(guild.name)}\n"
        f"**Owner:** <@{guild.owner_id}>\n"
        f"**Members:** {guild.member_count or 'Unknown'}\n"
        f"**Roles:** {len(roles)} • **Categories:** {len(categories)}\n"
        f"**Text channels:** {len(text_channels)} • **Voice:** {len(voice_channels)} • **Forums:** {len(forums)}"
    )
    role_inventory = _short_list([f"{_safe(role.name)} (pos {role.position})" for role in roles])
    channel_inventory = _short_list([
        f"{_safe(channel.name)} [{channel.type.name}]"
        + (f" — {_safe(channel.category.name)}" if channel.category else "")
        for channel in channels
    ])
    return ServerScan(
        summary=summary,
        risky_roles=tuple(risky),
        role_inventory=role_inventory,
        channel_inventory=channel_inventory,
        agni_status=agni_status,
        findings=tuple(findings),
        recommendations=tuple(recommendations),
    )


def build_scan_embeds(guild: discord.Guild) -> list[discord.Embed]:
    report = scan_guild(guild)
    critical = sum(item.severity == "critical" for item in report.findings)
    high = sum(item.severity == "high" for item in report.findings)
    medium = sum(item.severity == "medium" for item in report.findings)
    risk_description = _short_list(list(report.risky_roles)) if report.risky_roles else (
        "No roles with the listed high-impact permissions were found."
    )
    embeds = [
        discord.Embed(
            title="AGNI AI • Server Intelligence Scan",
            description=(
                report.summary + "\n\n**AGNI permission & hierarchy**\n" + report.agni_status
                + f"\n\n**Risk findings:** {critical} critical • {high} high • {medium} medium"
            ),
            color=discord.Color.orange() if report.findings else discord.Color.green(),
        ),
        discord.Embed(
            title="Risk Review • Elevated Permission Roles",
            description=risk_description,
            color=discord.Color.gold() if report.findings else discord.Color.green(),
        ),
        discord.Embed(
            title="Recommended Review",
            description=_short_list(list(report.recommendations)),
            color=discord.Color.blurple(),
        ),
        discord.Embed(title="Role Inventory", description=report.role_inventory, color=discord.Color.blurple()),
        discord.Embed(title="Channel Inventory", description=report.channel_inventory, color=discord.Color.blurple()),
    ]
    embeds[-1].set_footer(text="Read-only scan • No settings changed • Fixes require a separate owner-approved action")
    return embeds
