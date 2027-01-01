from __future__ import annotations

import logging

import discord

from agni.approved_actions import ApprovalStore, ActionPlan, execute_approved_action

log = logging.getLogger("agni.action_panel")


class ActionApprovalView(discord.ui.View):
    def __init__(self, guild: discord.Guild, plan: ActionPlan, store: ApprovalStore) -> None:
        super().__init__(timeout=180)
        self.guild = guild
        self.plan = plan
        self.store = store

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild_id != self.plan.guild_id or interaction.user.id != self.plan.owner_id:
            await interaction.response.send_message("Only the server owner can approve this action.", ephemeral=True)
            return False
        return True

    async def on_timeout(self) -> None:
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        self.stop()

    @discord.ui.button(label="Approve & Execute", style=discord.ButtonStyle.success, emoji="✅")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        plan = await self.store.consume(self.plan.token, self.guild.id, interaction.user.id)
        if plan is None:
            for child in self.children:
                child.disabled = True
            await interaction.response.edit_message(
                content="Approval expired or already used. Create a fresh plan.", embed=None, view=self
            )
            self.stop()
            return

        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(view=self)
        result = await execute_approved_action(self.guild, plan, interaction.user.id)
        embed = discord.Embed(
            title="AGNI • Action Result",
            description=result.message,
            color=discord.Color.green() if result.success else discord.Color.red(),
        )
        embed.add_field(name="Action", value=plan.kind.replace("_", " ").title(), inline=True)
        embed.add_field(name="Reason", value=discord.utils.escape_markdown(plan.reason), inline=True)
        embed.set_footer(text="Owner approval • Permissions rechecked at execution")
        try:
            await interaction.followup.send(embed=embed, ephemeral=True)
        except discord.HTTPException:
            log.exception("Could not deliver action result to owner for guild=%s", self.guild.id)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger, emoji="✖️")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.store.consume(self.plan.token, self.guild.id, interaction.user.id)
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(
            content="Action cancelled by server owner. No change made.", embed=None, view=self
        )
        self.stop()


def build_approval_embed(plan: ActionPlan) -> discord.Embed:
    embed = discord.Embed(
        title="AGNI AI • Owner Approval Required",
        description=(
            "Review the proposed server action. Nothing will change unless you approve.\n\n"
            f"**Action:** {plan.kind.replace('_', ' ').title()}\n"
            f"**Name:** {discord.utils.escape_markdown(plan.name)}\n"
            f"**Reason:** {discord.utils.escape_markdown(plan.reason)}\n"
            "**Expires:** 3 minutes"
        ),
        color=discord.Color.orange(),
    )
    embed.set_footer(text="Approve only if this action and target are correct.")
    return embed
