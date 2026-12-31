from types import SimpleNamespace

from agni.server_inventory import scan_guild


class FakeRole:
    def __init__(self, name, position, permissions, default=False, managed=False):
        self.name = name
        self.position = position
        self.permissions = permissions
        self._default = default
        self.managed = managed

    def is_default(self):
        return self._default


def test_scan_reports_high_impact_role_permissions():
    risky_role = FakeRole(
        "Admin Team",
        4,
        SimpleNamespace(administrator=True, manage_guild=False, manage_roles=True,
                       manage_channels=False, ban_members=False, kick_members=False,
                       manage_webhooks=False),
    )
    everyone = FakeRole(
        "@everyone", 0,
        SimpleNamespace(administrator=False, manage_guild=False, manage_roles=False,
                       manage_channels=False, ban_members=False, kick_members=False,
                       manage_webhooks=False),
        default=True,
    )
    top_role = FakeRole("AGNI", 5, SimpleNamespace())
    guild = SimpleNamespace(
        name="Test Server",
        owner_id=123,
        member_count=10,
        roles=[everyone, risky_role, top_role],
        channels=[],
        me=SimpleNamespace(
            top_role=top_role,
            guild_permissions=SimpleNamespace(administrator=False, manage_roles=True,
                                             manage_channels=True),
        ),
    )

    result = scan_guild(guild)

    assert "Admin Team — Administrator, Manage Roles" in result.risky_roles
    assert "@everyone" not in "\n".join(result.risky_roles)
    assert "Administrator: No" in result.agni_status
    assert "**Roles:** 3" in result.summary


def test_scan_handles_missing_agni_member_cache():
    guild = SimpleNamespace(
        name="Cache Test", owner_id=1, member_count=2,
        roles=[], channels=[], me=None,
    )

    result = scan_guild(guild)

    assert "cache unavailable" in result.agni_status.lower()
    assert result.risky_roles == ()
