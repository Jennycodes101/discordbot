from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

if TYPE_CHECKING:
    from main import DriftLeagueBot


class GeneralCog(commands.Cog):
    def __init__(self, bot: "DriftLeagueBot") -> None:
        self.bot = bot

    @app_commands.command(name="status", description="Show current bot sync status")
    async def status(self, interaction: discord.Interaction) -> None:
        if not interaction.guild:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return

        link = await self.bot.db.get_team_link_by_guild_id(interaction.guild.id)
        if not link:
            await interaction.response.send_message("This guild is not linked yet. Run `/setup link-team`.", ephemeral=True)
            return

        invite = self.bot.api_client.bot_invite_url(self.bot.application_id or 0)
        await interaction.response.send_message(
            (
                f"Linked Team ID: `{link.team_id}`\n"
                f"Scrim Channel ID: `{link.scrim_channel_id}`\n"
                f"Mod Role ID: `{link.mod_role_id}`\n"
                f"Captain Role ID: `{link.captain_role_id}`\n"
                f"Invite URL: {invite}"
            ),
            ephemeral=True,
        )

    @app_commands.command(name="help", description="Show bot usage instructions")
    async def help_command(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            (
                "**Drift League Bot Commands**\n"
                "`/setup link-team <team_id> <scrim_channel> <mod_role> <captain_role>`\n"
                "`/setup scrim-channel <channel>`\n"
                "`/status`\n"
                "When a scrim request arrives, captains receive a DM with Accept/Deny buttons."
            ),
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(GeneralCog(bot))
