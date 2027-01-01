from __future__ import annotations

import logging

import discord

from agni.approved_actions import ActionKind, ApprovalStore, ActionPlan, execute_approved_action

log = logging.getLogger("agni.action_panel")


class ActionProposalModal(discord.ui.Modal):
    def __init__(
        self, guild: discord.Guild, owner_id: int, kind: ActionKind, store: ApprovalStore,
    ) -> None:
        super().__init__(title="Propose AGNI Server Action", timeout=180)
        self.guild = guild
        self.owner_id = owner_id
        self.kind = kind
        self.store = store
        self.name_input = discord.ui.TextInput(
            label="Name",
            placeholder="Enter the new channel, category, or role name",
            min_length=1,
            max_length=100,
            required=True,
        )
        self.reason_input = discord.ui.TextInput(
            label="Reason (optional)",
            placeholder="Why should AGNI create this item?",
            style=discord.TextStyle.paragraph,
            max_length=240,
            required=False,
        )
        self.add_item(self.name_input)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.guild_id != self.guild.id or interaction.user.id != self.owner_id:
            await interaction.response.send_message("Only this server's owner can propose this action.", ephemeral=True)
            return
        try:
            plan = await self.store.create(
                self.guild.id,
                self.owner_id,
                self.kind,
                str(self.name_input.value),
                str(self.reason_input.value or "Owner request"),
            )
        except ValueError as exc:
            await interaction.response.send_message(f"Action not accepted: {exc}", ephemeral=True)
            return
        await interaction.response.send_message(
            embed=build_approval_embed(plan),
            view=ActionApprovalView(self.guild, plan, self.store),
            ephemeral=True,
        )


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
