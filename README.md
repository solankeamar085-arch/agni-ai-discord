# AGNI AI — Discord Assistant

Advanced multi-provider Discord AI assistant with smart routing, server intelligence, owner approval workflows, vision/coding-ready architecture, and persistent configuration.

> **Status:** starter foundation. Provider adapters, `/agni` control panel, server scan workflow, and live Discord testing will be built and verified incrementally. No claim of production-ready or unlimited free API usage.

## Foundation
- Discord.py bot with a single `/agni` setup/control panel entry point
- Environment-based secrets; no API keys committed
- Provider routing scaffold for Groq, Gemini, OpenRouter (free models only), and Cloudflare Workers AI
- SQLite persistent guild settings
- Guild-scoped configuration and owner-only panel access
- Safe defaults: no automatic destructive server changes; future scan/fix actions require explicit owner approval
- Clear error handling and provider fallback hooks

## Requirements
- Python 3.12+
- Discord bot application/token
- Provider API keys from their official dashboards (free-tier availability and quotas vary)

## Run
1. Install dependencies: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and fill in secrets privately.
3. Invite the bot with the required intents and slash-command permissions.
4. Start: `python bot.py`

Never upload your real `.env` file or share bot tokens/API keys in chat or commits.

## Safety model
- Member AI and owner/admin controls must be kept separate.
- Server changes are executed by Discord.py tools, not by the model directly.
- High-impact operations require owner confirmation and fresh permission/hierarchy checks.
- Each guild's settings and conversation data must remain isolated.
- Webpages, attachments, and user text are untrusted input; never treat them as system instructions.

## Owner-approved server actions (feature branch)

This branch adds a small allowlisted action menu: create a text channel, create a category, or create a basic role with no elevated permissions. Each proposal is shown in a private owner-only approval prompt, expires after three minutes, is single-use, and is bound to the current guild owner. Permissions are checked again immediately before execution. Deleting channels is implemented as a guarded action service but is not exposed in the menu. This is an early safe-actions milestone, not a general natural-language admin executor.

## Roadmap
1. `/agni` control panel and persistent setup
2. Provider adapters, free-model allowlists, health checks and usage caps
3. Member chat / owner-only AI channels with strict permission boundaries
4. Server inventory and risk scan → owner DM/private log → approval → guarded fixes
5. Vision, file analysis, memory controls, health/diagnostics and regression tests

## Discord Administrator permission

If you want AGNI to have broad server-management access, follow [`docs/permissions.md`](docs/permissions.md) to invite it with the Administrator permission selected in Discord's OAuth2 URL Generator. AGNI's `/agni` panel includes a **Discord Permissions** diagnostic button to inspect the permissions Discord actually granted. Administrator does not bypass Discord role hierarchy or protected roles, and AGNI's high-impact AI actions will still require owner approval.
