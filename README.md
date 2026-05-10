# Drift League Discord Bot

Production-ready Discord bot (Python 3.11+, `discord.py` 2.4+) for Drift League scrim requests.

## Features

- Receives scrim requests via `POST /webhook/scrim-request`
- DMs captains with rich embed + persistent `Accept Scrim` / `Deny Scrim` buttons
- Sends decision back to Drift League website API
- Posts accepted scrim announcements in configured guild channel and mentions mod/captain roles
- Slash commands:
  - `/setup link-team <team_id> <scrim_channel> <mod_role> <captain_role>`
  - `/setup scrim-channel <channel>`
  - `/status`
  - `/help`
- SQLite persistence for guild/team links, pending scrims, and webhook idempotency
- HMAC webhook signature validation (`X-Signature`, optional `X-Timestamp`)

## Required Environment Variables

- `DISCORD_TOKEN`
- `WEBSITE_API_SECRET`
- `WEBSITE_BASE_URL`
- Optional: `PORT` (or `WEBHOOK_PORT`), `WEBHOOK_HOST`, `DATABASE_PATH`

> Security note: explicitly set `WEBHOOK_HOST` in production to your intended bind address/network policy.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## driftleague.co Integration

### Webhook to Bot

`POST /webhook/scrim-request` with JSON body:

```json
{
  "scrim_id": "uuid-string",
  "requesting_team_name": "string",
  "requesting_team_id": "uuid",
  "target_team_id": "uuid",
  "captain_discord_id": "snowflake",
  "scrim_time": "ISO datetime string",
  "scrim_format": "string",
  "details": "string"
}
```

Headers:

- `X-Signature`: HMAC SHA256 hex digest of request body using `WEBSITE_API_SECRET`
- Optional `X-Timestamp`: if provided, signature must be over `{timestamp}.{raw_body}`

### Bot -> Website API Calls

- `POST /api/bot/scrim/{scrim_id}/respond`
- `POST /api/bot/link`

Both include `Authorization: Bearer <WEBSITE_API_SECRET>`.

## Discord Invite Link

Use `/status` to display a pre-filled bot invite URL with required permissions:

- Send Messages
- Embed Links
- Use Application Commands
- Read Message History

## Deployment

This bot runs Discord + FastAPI in one process, making it suitable for Docker, Railway, Render, or a VPS.

### Example Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
CMD ["python", "main.py"]
```
