from __future__ import annotations

import asyncio
import logging
import sqlite3

import aiohttp
import discord
import uvicorn
from discord.ext import commands
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import ValidationError

from models.database import Database, PendingScrim
from models.schemas import ScrimRequest
from utils.api_client import WebsiteAPIClient
from utils.config import Settings
from utils.logging_config import configure_logging
from utils.security import validate_webhook_signature
from views.scrim_decision import ScrimDecisionView

logger = logging.getLogger(__name__)


class DriftLeagueBot(commands.Bot):
    def __init__(self, *, settings: Settings, db: Database, api_client: WebsiteAPIClient) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        intents.guild_messages = True
        super().__init__(command_prefix="!", intents=intents)
        self.settings = settings
        self.db = db
        self.api_client = api_client

    async def setup_hook(self) -> None:
        await self.load_extension("cogs.setup")
        await self.load_extension("cogs.general")
        self.add_view(ScrimDecisionView(self))

    async def on_ready(self) -> None:
        logger.info("Bot connected as %s (%s)", self.user, self.user.id if self.user else "unknown")

    def build_scrim_embed(
        self,
        pending: PendingScrim,
        *,
        decision: str = "pending",
        include_site_link: bool = False,
    ) -> discord.Embed:
        color_map = {
            "pending": discord.Color.blurple(),
            "accepted": discord.Color.green(),
            "denied": discord.Color.red(),
        }
        status_emoji = {
            "pending": "⏳ Pending",
            "accepted": "✅ Accepted",
            "denied": "❌ Denied",
        }

        embed = discord.Embed(
            title="Drift League Scrim Request",
            description=f"Status: **{status_emoji.get(decision, decision)}**",
            color=color_map.get(decision, discord.Color.blurple()),
        )
        embed.add_field(name="Requesting Team", value=pending.requesting_team_name, inline=True)
        embed.add_field(name="Scrim Time", value=pending.scrim_time, inline=True)
        embed.add_field(name="Format", value=pending.scrim_format, inline=True)
        embed.add_field(name="Details", value=pending.details or "No extra details provided.", inline=False)
        if include_site_link:
            embed.add_field(name="Scrim Link", value=self.api_client.scrim_web_url(pending.scrim_id), inline=False)
        embed.set_footer(text=f"Scrim ID: {pending.scrim_id}")
        return embed

    async def handle_scrim_request(self, payload: ScrimRequest) -> None:
        user = await self.fetch_user(payload.captain_discord_id)
        pending = PendingScrim(
            scrim_id=payload.scrim_id,
            target_team_id=payload.target_team_id,
            captain_discord_id=payload.captain_discord_id,
            requesting_team_name=payload.requesting_team_name,
            scrim_time=payload.scrim_time.isoformat(),
            scrim_format=payload.scrim_format,
            details=payload.details,
            message_id=0,
            status="pending",
        )

        embed = self.build_scrim_embed(pending)
        view = ScrimDecisionView(self)
        message = await user.send(embed=embed, view=view)
        pending.message_id = message.id
        await self.db.save_pending_scrim(pending)

    async def post_scrim_announcement(self, pending: PendingScrim) -> None:
        link = await self.db.get_team_link_by_team_id(pending.target_team_id)
        if not link:
            logger.warning("No guild linkage found for target team %s", pending.target_team_id)
            return

        channel = self.get_channel(link.scrim_channel_id)
        if not isinstance(channel, discord.TextChannel):
            logger.warning("Scrim channel missing or not text channel for team %s", pending.target_team_id)
            return

        content = f"<@&{link.mod_role_id}> <@&{link.captain_role_id}>"
        embed = self.build_scrim_embed(pending, decision="accepted", include_site_link=True)
        await channel.send(content=content, embed=embed)


def create_web_app(bot: DriftLeagueBot, settings: Settings) -> FastAPI:
    app = FastAPI(title="Drift League Bot Webhook API")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook/scrim-request")
    async def scrim_request_webhook(
        request: Request,
        x_signature: str | None = Header(default=None, alias="X-Signature"),
        x_timestamp: str | None = Header(default=None, alias="X-Timestamp"),
    ) -> dict[str, str | bool]:
        body = await request.body()
        if not validate_webhook_signature(
            body=body,
            secret=settings.website_api_secret,
            provided_signature=x_signature,
            timestamp=x_timestamp,
        ):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        data = await request.json()
        try:
            payload = ScrimRequest.model_validate(data)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid payload: {exc}") from exc

        is_new = await bot.db.record_webhook_event(payload.scrim_id)
        if not is_new:
            return {"ok": True, "duplicate": True}

        try:
            await bot.handle_scrim_request(payload)
        except (discord.HTTPException, discord.Forbidden, RuntimeError, sqlite3.Error) as exc:
            logger.exception("Failed handling scrim webhook", extra={"scrim_id": payload.scrim_id})
            raise HTTPException(status_code=500, detail="Failed to process scrim request") from exc

        return {"ok": True, "duplicate": False}

    return app


async def run() -> None:
    configure_logging()
    settings = Settings.from_env()
    db = Database(settings.database_path)
    await db.initialize()

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        api_client = WebsiteAPIClient(
            base_url=settings.website_base_url,
            secret=settings.website_api_secret,
            session=session,
        )
        bot = DriftLeagueBot(settings=settings, db=db, api_client=api_client)
        app = create_web_app(bot, settings)

        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host=settings.webhook_host,
                port=settings.webhook_port,
                log_level="info",
            )
        )

        server_task = asyncio.create_task(server.serve(), name="fastapi-server")
        bot_task = asyncio.create_task(bot.start(settings.discord_token), name="discord-bot")

        done, pending = await asyncio.wait(
            {server_task, bot_task},
            return_when=asyncio.FIRST_EXCEPTION,
        )

        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

        for task in done:
            exc = task.exception()
            if exc:
                raise exc


if __name__ == "__main__":
    asyncio.run(run())
