from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import aiohttp
import discord

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from main import DriftLeagueBot


class ScrimDecisionView(discord.ui.View):
    def __init__(self, bot: "DriftLeagueBot", *, disabled: bool = False) -> None:
        super().__init__(timeout=None)
        self.bot = bot
        self.accept_button.disabled = disabled
        self.deny_button.disabled = disabled

    @staticmethod
    def _extract_scrim_id(interaction: discord.Interaction) -> str | None:
        message = interaction.message
        if not message or not message.embeds:
            return None
        footer = message.embeds[0].footer.text if message.embeds[0].footer else ""
        prefix = "Scrim ID: "
        if not footer.startswith(prefix):
            return None
        return footer.replace(prefix, "", 1).strip()

    async def _handle_decision(self, interaction: discord.Interaction, decision: str) -> None:
        scrim_id = self._extract_scrim_id(interaction)
        if not scrim_id:
            await interaction.response.send_message("Could not find scrim metadata.", ephemeral=True)
            return

        pending = await self.bot.db.get_pending_scrim(scrim_id)
        if not pending:
            await interaction.response.send_message("This scrim request is no longer active.", ephemeral=True)
            return

        if interaction.user.id != pending.captain_discord_id:
            await interaction.response.send_message("Only the target captain can respond.", ephemeral=True)
            return

        if pending.status in {"accepted", "denied"}:
            await interaction.response.send_message(
                f"This scrim has already been {pending.status}.",
                ephemeral=True,
            )
            return

        try:
            await self.bot.api_client.post_scrim_response(
                scrim_id=scrim_id,
                decision=decision,
                responder_discord_id=interaction.user.id,
            )
        except (aiohttp.ClientError, RuntimeError, asyncio.TimeoutError):
            logger.exception("Failed to post scrim decision", extra={"scrim_id": scrim_id})
            await interaction.response.send_message(
                "Failed to send your decision to driftleague.co. Please try again shortly.",
                ephemeral=True,
            )
            return

        await self.bot.db.update_scrim_status(scrim_id, decision)
        pending.status = decision
        updated_embed = self.bot.build_scrim_embed(
            pending,
            decision=decision,
            include_site_link=True,
        )
        disabled_view = ScrimDecisionView(self.bot, disabled=True)
        await interaction.response.edit_message(embed=updated_embed, view=disabled_view)

        if decision == "accepted":
            await self.bot.post_scrim_announcement(pending)

    @discord.ui.button(
        label="Accept Scrim",
        style=discord.ButtonStyle.success,
        custom_id="scrim:accept",
    )
    async def accept_button(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        await self._handle_decision(interaction, "accepted")

    @discord.ui.button(
        label="Deny Scrim",
        style=discord.ButtonStyle.danger,
        custom_id="scrim:deny",
    )
    async def deny_button(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        await self._handle_decision(interaction, "denied")
