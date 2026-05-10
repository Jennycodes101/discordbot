from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass
class TeamLink:
    team_id: str
    guild_id: int
    scrim_channel_id: int
    mod_role_id: int
    captain_role_id: int


@dataclass
class PendingScrim:
    scrim_id: str
    target_team_id: str
    captain_discord_id: int
    requesting_team_name: str
    scrim_time: str
    scrim_format: str
    details: str
    message_id: int
    status: str


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)

    async def initialize(self) -> None:
        def _initialize() -> None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS team_links (
                        team_id TEXT PRIMARY KEY,
                        guild_id INTEGER UNIQUE NOT NULL,
                        scrim_channel_id INTEGER NOT NULL,
                        mod_role_id INTEGER NOT NULL,
                        captain_role_id INTEGER NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pending_scrims (
                        scrim_id TEXT PRIMARY KEY,
                        target_team_id TEXT NOT NULL,
                        captain_discord_id INTEGER NOT NULL,
                        requesting_team_name TEXT NOT NULL,
                        scrim_time TEXT NOT NULL,
                        scrim_format TEXT NOT NULL,
                        details TEXT NOT NULL,
                        message_id INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS webhook_events (
                        scrim_id TEXT PRIMARY KEY,
                        received_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()

        await asyncio.to_thread(_initialize)

    async def upsert_team_link(self, link: TeamLink) -> None:
        now = datetime.now(UTC).isoformat()
        def _upsert_team_link(link_value: TeamLink, now_value: str) -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO team_links (
                        team_id, guild_id, scrim_channel_id, mod_role_id, captain_role_id, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(team_id) DO UPDATE SET
                        guild_id=excluded.guild_id,
                        scrim_channel_id=excluded.scrim_channel_id,
                        mod_role_id=excluded.mod_role_id,
                        captain_role_id=excluded.captain_role_id,
                        updated_at=excluded.updated_at
                    """,
                    (
                        link_value.team_id,
                        link_value.guild_id,
                        link_value.scrim_channel_id,
                        link_value.mod_role_id,
                        link_value.captain_role_id,
                        now_value,
                    ),
                )
                conn.commit()

        await asyncio.to_thread(_upsert_team_link, link, now)

    async def get_team_link_by_team_id(self, team_id: str) -> TeamLink | None:
        def _get_team_link_by_team_id() -> tuple[str, int, int, int, int] | None:
            with sqlite3.connect(self.db_path) as conn:
                return conn.execute(
                    "SELECT team_id, guild_id, scrim_channel_id, mod_role_id, captain_role_id FROM team_links WHERE team_id = ?",
                    (team_id,),
                ).fetchone()

        row = await asyncio.to_thread(_get_team_link_by_team_id)
        if not row:
            return None
        return TeamLink(*row)

    async def get_team_link_by_guild_id(self, guild_id: int) -> TeamLink | None:
        def _get_team_link_by_guild_id() -> tuple[str, int, int, int, int] | None:
            with sqlite3.connect(self.db_path) as conn:
                return conn.execute(
                    "SELECT team_id, guild_id, scrim_channel_id, mod_role_id, captain_role_id FROM team_links WHERE guild_id = ?",
                    (guild_id,),
                ).fetchone()

        row = await asyncio.to_thread(_get_team_link_by_guild_id)
        if not row:
            return None
        return TeamLink(*row)

    async def update_scrim_channel(self, guild_id: int, channel_id: int) -> TeamLink | None:
        now = datetime.now(UTC).isoformat()
        def _update_scrim_channel(guild_id_value: int, channel_id_value: int, now_value: str) -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "UPDATE team_links SET scrim_channel_id = ?, updated_at = ? WHERE guild_id = ?",
                    (channel_id_value, now_value, guild_id_value),
                )
                conn.commit()

        await asyncio.to_thread(_update_scrim_channel, guild_id, channel_id, now)
        return await self.get_team_link_by_guild_id(guild_id)

    async def save_pending_scrim(self, scrim: PendingScrim) -> None:
        now = datetime.now(UTC).isoformat()
        def _save_pending_scrim(scrim_value: PendingScrim, now_value: str) -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO pending_scrims (
                        scrim_id, target_team_id, captain_discord_id, requesting_team_name,
                        scrim_time, scrim_format, details, message_id, status, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(scrim_id) DO UPDATE SET
                        target_team_id=excluded.target_team_id,
                        captain_discord_id=excluded.captain_discord_id,
                        requesting_team_name=excluded.requesting_team_name,
                        scrim_time=excluded.scrim_time,
                        scrim_format=excluded.scrim_format,
                        details=excluded.details,
                        message_id=excluded.message_id,
                        status=excluded.status,
                        updated_at=excluded.updated_at
                    """,
                    (
                        scrim_value.scrim_id,
                        scrim_value.target_team_id,
                        scrim_value.captain_discord_id,
                        scrim_value.requesting_team_name,
                        scrim_value.scrim_time,
                        scrim_value.scrim_format,
                        scrim_value.details,
                        scrim_value.message_id,
                        scrim_value.status,
                        now_value,
                    ),
                )
                conn.commit()

        await asyncio.to_thread(_save_pending_scrim, scrim, now)

    async def get_pending_scrim(self, scrim_id: str) -> PendingScrim | None:
        def _get_pending_scrim() -> tuple[str, str, int, str, str, str, str, int, str] | None:
            with sqlite3.connect(self.db_path) as conn:
                return conn.execute(
                    """
                    SELECT scrim_id, target_team_id, captain_discord_id, requesting_team_name,
                           scrim_time, scrim_format, details, message_id, status
                    FROM pending_scrims
                    WHERE scrim_id = ?
                    """,
                    (scrim_id,),
                ).fetchone()

        row = await asyncio.to_thread(_get_pending_scrim)
        if not row:
            return None
        return PendingScrim(*row)

    async def update_scrim_status(self, scrim_id: str, status: str) -> None:
        now = datetime.now(UTC).isoformat()
        def _update_scrim_status(scrim_id_value: str, status_value: str, now_value: str) -> None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "UPDATE pending_scrims SET status = ?, updated_at = ? WHERE scrim_id = ?",
                    (status_value, now_value, scrim_id_value),
                )
                conn.commit()

        await asyncio.to_thread(_update_scrim_status, scrim_id, status, now)

    async def record_webhook_event(self, scrim_id: str) -> bool:
        now = datetime.now(UTC).isoformat()
        def _record_webhook_event(scrim_id_value: str, now_value: str) -> bool:
            with sqlite3.connect(self.db_path) as conn:
                try:
                    conn.execute(
                        "INSERT INTO webhook_events (scrim_id, received_at) VALUES (?, ?)",
                        (scrim_id_value, now_value),
                    )
                    conn.commit()
                    return True
                except sqlite3.IntegrityError:
                    return False

        return await asyncio.to_thread(_record_webhook_event, scrim_id, now)
