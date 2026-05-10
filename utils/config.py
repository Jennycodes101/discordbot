from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    discord_token: str
    website_api_secret: str
    website_base_url: str
    webhook_host: str = "0.0.0.0"
    webhook_port: int = 8000
    database_path: str = "bot_data.sqlite3"

    @classmethod
    def from_env(cls) -> "Settings":
        discord_token = os.getenv("DISCORD_TOKEN", "").strip()
        website_api_secret = os.getenv("WEBSITE_API_SECRET", "").strip()
        website_base_url = os.getenv("WEBSITE_BASE_URL", "").strip().rstrip("/")
        webhook_host = os.getenv("WEBHOOK_HOST", "0.0.0.0")
        webhook_port = int(os.getenv("PORT", os.getenv("WEBHOOK_PORT", "8000")))
        database_path = os.getenv("DATABASE_PATH", "bot_data.sqlite3")

        missing = [
            name
            for name, value in (
                ("DISCORD_TOKEN", discord_token),
                ("WEBSITE_API_SECRET", website_api_secret),
                ("WEBSITE_BASE_URL", website_base_url),
            )
            if not value
        ]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        return cls(
            discord_token=discord_token,
            website_api_secret=website_api_secret,
            website_base_url=website_base_url,
            webhook_host=webhook_host,
            webhook_port=webhook_port,
            database_path=database_path,
        )
