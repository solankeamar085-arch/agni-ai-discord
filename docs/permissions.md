# AGNI Discord Permissions

## Invite AGNI with Administrator

For the broad permission set the owner requested, create or edit AGNI's invite in the Discord Developer Portal:

1. Open the AGNI application → **OAuth2 → URL Generator**.
2. Select scopes **bot** and **applications.commands**.
3. Under Bot Permissions, select **Administrator**.
4. Copy the generated URL, open it, and invite AGNI to the intended server.
5. In Server Settings → Roles, place AGNI's bot role high enough to manage only the roles it is expected to manage, while keeping it below the server owner and any protected staff roles.

Administrator is powerful: it grants broad access to server channels, roles, moderation, and settings. Give it only to a bot you trust, and protect the bot token as a password. Never post the token or commit it to GitHub.

## Discord's limits still apply

- Administrator does **not** let AGNI manage roles above or equal to its own highest role.
- Discord-managed integration roles and the `@everyone` role are not ordinary manageable roles.
- The server owner is not controlled by bot permissions.
- Discord may deny actions in protected or unavailable resources; AGNI must report these failures instead of claiming success.
- Permission grants do not authorize AI to act without policy. AGNI's high-impact server changes should still show a preview and require owner approval.

## Permission diagnostics

`agni/discord_permissions.py` inspects the actual permissions AGNI receives in each guild and checks role hierarchy before role/channel actions. Code should call these guards immediately before executing a server mutation; never rely on the invite URL or stale scan results alone.

## Recommended operating policy

Use Administrator only if the owner deliberately chooses it. Otherwise grant the smallest permission set needed for the features enabled. Keep owner-only setup, scans, approval prompts, and audit reports restricted to the actual guild owner; admin roles alone must not expose owner-private AI data.
