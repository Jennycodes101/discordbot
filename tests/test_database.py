from __future__ import annotations

import pytest

from models.database import Database, TeamLink


@pytest.mark.asyncio
async def test_team_link_upsert_and_fetch(tmp_path) -> None:
    db = Database(str(tmp_path / "test.sqlite3"))
    await db.initialize()

    link = TeamLink(
        team_id="team-1",
        guild_id=123,
        scrim_channel_id=456,
        mod_role_id=789,
        captain_role_id=101,
    )

    await db.upsert_team_link(link)

    by_team = await db.get_team_link_by_team_id("team-1")
    by_guild = await db.get_team_link_by_guild_id(123)

    assert by_team is not None
    assert by_team.scrim_channel_id == 456
    assert by_guild is not None
    assert by_guild.team_id == "team-1"
