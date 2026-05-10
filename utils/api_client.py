from __future__ import annotations

import logging

import aiohttp
import discord

from models.schemas import ScrimDecisionPayload, TeamLinkPayload

logger = logging.getLogger(__name__)


class WebsiteAPIClient:
    def __init__(self, *, base_url: str, secret: str, session: aiohttp.ClientSession) -> None:
        self.base_url = base_url.rstrip("/")
        self.secret = secret
        self.session = session

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.secret}",
            "Content-Type": "application/json",
        }

    async def post_scrim_response(self, *, scrim_id: str, decision: str, responder_discord_id: int) -> None:
        url = f"{self.base_url}/api/bot/scrim/{scrim_id}/respond"
        payload = ScrimDecisionPayload(decision=decision, responder_discord_id=responder_discord_id)
        async with self.session.post(url, headers=self._headers, json=payload.model_dump()) as response:
            if response.status >= 400:
                body = await response.text()
                logger.error("Failed posting scrim response", extra={"status": response.status, "body": body})
                raise RuntimeError(f"Website responded with {response.status}")

    async def post_team_link(self, payload: TeamLinkPayload) -> None:
        url = f"{self.base_url}/api/bot/link"
        async with self.session.post(url, headers=self._headers, json=payload.model_dump()) as response:
            if response.status >= 400:
                body = await response.text()
                logger.error("Failed posting team link", extra={"status": response.status, "body": body})
                raise RuntimeError(f"Website responded with {response.status}")

    def scrim_web_url(self, scrim_id: str) -> str:
        return f"{self.base_url}/scrims/{scrim_id}"

    def bot_invite_url(self, client_id: int) -> str:
        permissions = discord.Permissions(
            send_messages=True,
            embed_links=True,
            use_application_commands=True,
            read_message_history=True,
        ).value
        return (
            "https://discord.com/oauth2/authorize"
            f"?client_id={client_id}&permissions={permissions}&integration_type=0&scope=bot%20applications.commands"
        )
