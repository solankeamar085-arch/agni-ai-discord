from agni.config import Settings


def test_empty_provider_keys_report_zero_configured(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "agni.db"))
    monkeypatch.setenv("DISCORD_TOKEN", "")
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    settings = Settings.from_env()
    assert settings.configured_provider_count == 0
    assert len(settings.provider_status_lines()) == 4


def test_cloudflare_requires_both_credentials(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "account")
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    settings = Settings.from_env()
    assert settings.configured_provider_count == 0


def test_openrouter_free_only_default_is_enabled(monkeypatch):
    monkeypatch.delenv("ENABLE_OPENROUTER_FREE_ONLY", raising=False)
    assert Settings.from_env().openrouter_free_only is True
