from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import aiosqlite


class SettingsStore:
    """Small async SQLite store; all settings are scoped by Discord guild ID."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.connection: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = await aiosqlite.connect(self.path)
        await self.connection.execute(
            "CREATE TABLE IF NOT EXISTS guild_settings ("
            "guild_id TEXT PRIMARY KEY, settings_json TEXT NOT NULL, updated_at TEXT "
            "NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
        await self.connection.commit()

    async def get_guild_settings(self, guild_id: int) -> dict[str, Any]:
        if self.connection is None:
            raise RuntimeError("SettingsStore has not been initialized")
        async with self.connection.execute(
            "SELECT settings_json FROM guild_settings WHERE guild_id = ?", (str(guild_id),)
        ) as cursor:
            row = await cursor.fetchone()
        return json.loads(row[0]) if row else {}

    async def save_guild_settings(self, guild_id: int, settings: dict[str, Any]) -> None:
        if self.connection is None:
            raise RuntimeError("SettingsStore has not been initialized")
        payload = json.dumps(settings, ensure_ascii=False)
        await self.connection.execute(
            "INSERT INTO guild_settings (guild_id, settings_json) VALUES (?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET settings_json = excluded.settings_json, "
            "updated_at = CURRENT_TIMESTAMP",
            (str(guild_id), payload),
        )
        await self.connection.commit()

    async def close(self) -> None:
        if self.connection is not None:
            await self.connection.close()
            self.connection = None
