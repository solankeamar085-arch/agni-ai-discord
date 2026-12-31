from __future__ import annotations

import discord

from agni.approved_actions import ApprovalStore, ActionPlan, execute_approved_action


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

    @discord.ui.button(label="Approve & Execute", style=discord.ButtonStyle.success, emoji="✅")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        plan = await self.store.consume(self.plan.token, self.guild.id, interaction.user.id)
        if plan is None:
            await interaction.response.send_message("Approval expired or already used. Create a fresh plan.", ephemeral=True)
            self.stop()
            return
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(view=self)
        result = await execute_approved_action(self.guild, plan, interaction.user.id)
        color = discord.Color.green() if result.success else discord.Color.red()
        embed = discord.Embed(
            title="AGNI • Action Result",
            description=result.message,
            color=color,
        )
        embed.add_field(name="Action", value=plan.kind.replace("_", " ").title(), inline=True)
        embed.add_field(name="Reason", value=plan.reason or "Owner request", inline=True)
        embed.set_footer(text="Owner approval • Permission rechecked at execution")
        await interaction.followup.send(embed=embed, ephemeral=True)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger, emoji="✖️")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.store.consume(self.plan.token, self.guild.id, interaction.user.id)
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Action cancelled by server owner. No change made.", view=self)
        self.stop()


def build_approval_embed(plan: ActionPlan) -> discord.Embed:
    embed = discord.Embed(
        title="AGNI AI • Owner Approval Required",
        description=(
            "Review the proposed server action. Nothing will change unless you approve.\n\n"
            f"**Action:** {plan.kind.replace('_', ' ').title()}\n"
            f"**Name:** {discord.utils.escape_markdown(plan.name)}\n"
            f"**Reason:** {discord.utils.escape_markdown(plan.reason or 'Owner request')}\n"
            f"**Expires:** 3 minutes"
        ),
        color=discord.Color.orange(),
    )
    embed.set_footer(text="Approve only if this action and target are correct.")
    return embed
