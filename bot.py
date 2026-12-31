from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from agni.config import Settings
from agni.database import SettingsStore

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("agni")


class AgniBot(commands.Bot):
    def __init__(self, settings: Settings) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        self.settings = settings
        self.store = SettingsStore(settings.database_path)
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        await self.store.initialize()
        synced = await self.tree.sync()
        log.info("Synced %s global application commands", len(synced))

    async def close(self) -> None:
        await self.store.close()
        await super().close()


class AgniControlView(discord.ui.View):
    def __init__(self, bot: AgniBot, guild_id: int, owner_id: int) -> None:
        super().__init__(timeout=180)
        self.bot = bot
        self.guild_id = guild_id
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id or interaction.guild_id != self.guild_id:
            await interaction.response.send_message(
                "This AGNI control panel is restricted to this server's owner.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Status & Providers", style=discord.ButtonStyle.primary, emoji="📡")
    async def status_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_message(
            embed=discord.Embed(
                title="AGNI AI • Provider Status",
                description="\n".join(self.bot.settings.provider_status_lines()),
                color=discord.Color.blurple(),
            ), ephemeral=True,
        )

    @discord.ui.button(label="Server AI Setup", style=discord.ButtonStyle.secondary, emoji="🛠️")
    async def setup_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_message(
            "Setup controls are being built in the next milestone. Configuration storage is initialized.",
            ephemeral=True,
        )

    @discord.ui.button(label="Diagnostics", style=discord.ButtonStyle.success, emoji="🩺")
    async def diagnostics_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_message(
            f"AGNI is online. Database initialized. Provider keys configured: "
            f"{self.bot.settings.configured_provider_count}.", ephemeral=True,
        )


@app_commands.command(name="agni", description="Open AGNI AI's setup and control center")
async def agni_command(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Use /agni inside a server.", ephemeral=True)
        return
    if interaction.user.id != interaction.guild.owner_id:
        await interaction.response.send_message(
            "Only this server's owner can open the AGNI setup panel.", ephemeral=True
        )
        return

    settings = Settings.from_env()
    embed = discord.Embed(
        title="🔥 AGNI AI • Control Center",
        description=(
            "Your server's AI assistant setup panel.\n\n"
            "Configure providers, AI channels, server intelligence, and approval-based automation here."
        ), color=discord.Color.orange(),
    )
    embed.add_field(name="Guild", value=interaction.guild.name, inline=True)
    embed.add_field(name="Provider keys", value=f"{settings.configured_provider_count} configured", inline=True)
    embed.set_footer(text="Safe by default • Owner approval required for server changes")
    await interaction.response.send_message(
        embed=embed,
        view=AgniControlView(interaction.client, interaction.guild.id, interaction.guild.owner_id),
        ephemeral=True,
    )


async def main() -> None:
    settings = Settings.from_env()
    if not settings.discord_token:
        raise RuntimeError("DISCORD_TOKEN is missing. Set it in your hosting environment.")
    bot = AgniBot(settings)
    bot.tree.add_command(agni_command)
    async with bot:
        await bot.start(settings.discord_token)


if __name__ == "__main__":
    asyncio.run(main())
