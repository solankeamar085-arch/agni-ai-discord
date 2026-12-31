from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    owner_id: int | None
    database_path: Path
    default_language: str
    max_input_chars: int
    max_output_tokens: int
    provider_timeout_seconds: float
    per_user_cooldown_seconds: float
    groq_api_key: str
    gemini_api_key: str
    openrouter_api_key: str
    cloudflare_account_id: str
    cloudflare_api_token: str
    openrouter_free_only: bool

    @classmethod
    def from_env(cls) -> "Settings":
        owner_raw = os.getenv("BOT_OWNER_ID", "").strip()
        return cls(
            discord_token=os.getenv("DISCORD_TOKEN", "").strip(),
            owner_id=int(owner_raw) if owner_raw.isdigit() else None,
            database_path=Path(os.getenv("DATABASE_PATH", "data/agni.sqlite3")),
            default_language=os.getenv("DEFAULT_LANGUAGE", "auto"),
            max_input_chars=max(500, int(os.getenv("MAX_INPUT_CHARS", "12000"))),
            max_output_tokens=max(100, int(os.getenv("MAX_OUTPUT_TOKENS", "1200"))),
            provider_timeout_seconds=max(5.0, float(os.getenv("PROVIDER_TIMEOUT_SECONDS", "25"))),
            per_user_cooldown_seconds=max(0.0, float(os.getenv("PER_USER_COOLDOWN_SECONDS", "3"))),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", "").strip(),
            cloudflare_account_id=os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip(),
            cloudflare_api_token=os.getenv("CLOUDFLARE_API_TOKEN", "").strip(),
            openrouter_free_only=os.getenv("ENABLE_OPENROUTER_FREE_ONLY", "true").lower() in {"1", "true", "yes", "on"},
        )

    @property
    def configured_provider_count(self) -> int:
        return sum(bool(x) for x in (
            self.groq_api_key,
            self.gemini_api_key,
            self.openrouter_api_key,
            self.cloudflare_account_id and self.cloudflare_api_token,
        ))

    def provider_status_lines(self) -> list[str]:
        rows = [
            ("Groq", bool(self.groq_api_key)),
            ("Gemini", bool(self.gemini_api_key)),
            ("OpenRouter", bool(self.openrouter_api_key) and self.openrouter_free_only),
            ("Cloudflare Workers AI", bool(self.cloudflare_account_id and self.cloudflare_api_token)),
        ]
        return [f"{'🟢 Configured' if enabled else '⚪ Not configured'} • {name}" for name, enabled in rows]
