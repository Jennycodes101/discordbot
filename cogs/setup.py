from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from models.database import TeamLink
from models.schemas import TeamLinkPayload

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from main import DriftLeagueBot


class SetupCog(commands.GroupCog, group_name="setup", group_description="Team setup commands"):
    def __init__(self, bot: "DriftLeagueBot") -> None:
        self.bot = bot
        super().__init__()

    @app_commands.command(name="link-team", description="Link this server to your driftleague team")
    @app_commands.default_permissions(manage_guild=True)
    async def link_team(
        self,
        interaction: discord.Interaction,
        team_id: str,
        scrim_channel: discord.TextChannel,
        mod_role: discord.Role,
        captain_role: discord.Role,
    ) -> None:
        if not interaction.guild:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        link = TeamLink(
            team_id=team_id,
            guild_id=interaction.guild.id,
            scrim_channel_id=scrim_channel.id,
            mod_role_id=mod_role.id,
            captain_role_id=captain_role.id,
        )
        payload = TeamLinkPayload(
            team_id=team_id,
            guild_id=interaction.guild.id,
            scrim_channel_id=scrim_channel.id,
            mod_role_id=mod_role.id,
            captain_role_id=captain_role.id,
        )

        try:
            await self.bot.api_client.post_team_link(payload)
            await self.bot.db.upsert_team_link(link)
        except (aiohttp.ClientError, RuntimeError):
            logger.exception("Failed linking team", extra={"team_id": team_id, "guild_id": interaction.guild.id})
            await interaction.followup.send(
                "Failed to link with driftleague.co. Please verify the team ID and try again.",
                ephemeral=True,
            )
            return

        await interaction.followup.send(f"Linked this server to team `{team_id}` successfully.", ephemeral=True)

    @app_commands.command(name="scrim-channel", description="Update the public scrim announcement channel")
    @app_commands.default_permissions(manage_guild=True)
    async def scrim_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not interaction.guild:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        link = await self.bot.db.update_scrim_channel(interaction.guild.id, channel.id)
        if not link:
            await interaction.followup.send("Run `/setup link-team` first.", ephemeral=True)
            return

        payload = TeamLinkPayload(
            team_id=link.team_id,
            guild_id=link.guild_id,
            scrim_channel_id=channel.id,
            mod_role_id=link.mod_role_id,
            captain_role_id=link.captain_role_id,
        )

        try:
            await self.bot.api_client.post_team_link(payload)
        except (aiohttp.ClientError, RuntimeError):
            logger.exception("Failed syncing scrim channel", extra={"guild_id": interaction.guild.id})
            await interaction.followup.send(
                "Updated locally but failed to sync with driftleague.co. Please retry.",
                ephemeral=True,
            )
            return

        await interaction.followup.send(f"Scrim announcement channel set to {channel.mention}.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SetupCog(bot))
