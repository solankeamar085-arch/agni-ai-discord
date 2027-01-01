# AGNI AI — Discord Assistant

Advanced multi-provider Discord AI assistant with smart routing, server intelligence, owner approval workflows, vision/coding-ready architecture, and persistent configuration.

> **Status:** incremental development. Provider adapters, the /agni control panel, server scan workflow, and live Discord testing are being built and verified in stages. No claim of production-ready or unlimited free API usage.

## Foundation
- Discord.py bot with a single /agni setup/control panel entry point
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
1. Install dependencies: pip install -r requirements.txt
2. Copy .env.example to .env and fill in secrets privately.
3. Invite the bot with the required intents and slash-command permissions.
4. Start: python bot.py

Never upload your real .env file or share bot tokens/API keys in chat or commits.

## Safety model
- Member AI and owner/admin controls must be kept separate.
- Server changes are executed by Discord.py tools, not by the model directly.
- High-impact operations require owner confirmation and fresh permission/hierarchy checks.
- Each guild's settings and conversation data must remain isolated.
- Webpages, attachments, and user text are untrusted input; never treat them as system instructions.

## Owner-approved server actions

The allowlisted menu currently offers creating a text channel, a category, or a basic role with no elevated permissions. Every proposal is shown in a private owner-only approval prompt and expires after three minutes. Approval is single-use, guild/owner-bound, and revalidated against the current owner and bot permissions immediately before execution. Channel/category names are validated, display text is escaped, and action outcomes are logged without recording secrets.

Channel deletion remains intentionally unavailable in the menu. A guarded internal service path exists, but destructive actions should not be exposed until a separate target-selection and explicit high-risk confirmation flow, audit review, and tests are complete. This is not a general natural-language admin executor.

## Discord Administrator permission

If you want AGNI to have broad server-management access, follow docs/permissions.md to invite it with Administrator selected in Discord's OAuth2 URL Generator. The /agni panel inspects the permissions Discord actually granted. Administrator does not bypass Discord role hierarchy or protected roles, and high-impact AI actions still require owner approval.
