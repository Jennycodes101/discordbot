from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ScrimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scrim_id: str
    requesting_team_name: str
    requesting_team_id: str
    target_team_id: str
    captain_discord_id: int
    scrim_time: datetime
    scrim_format: str
    details: str = Field(default="")


class TeamLinkPayload(BaseModel):
    team_id: str
    guild_id: int
    scrim_channel_id: int
    mod_role_id: int
    captain_role_id: int


class ScrimDecisionPayload(BaseModel):
    decision: str
    responder_discord_id: int
