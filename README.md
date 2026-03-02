# Humanizer Web UI

Small web interface for your `humanize.sh` script.

You paste text, click **Humanize**, and get the main `message` result from the script response.

## Features

- Clean single-output UI (focuses on `message` only)
- 1800-character input limit with live counter
- Copy-to-clipboard button for result text
- Docker-first setup with auto-restart (`unless-stopped`)
- No external Python dependencies (standard library server)

## Project Structure

- `humanize.sh` - calls `https://www.humanizeai.io/humanize_adv.php`
- `webui.py` - lightweight HTTP server + embedded frontend
- `Dockerfile` - container image definition
- `docker-compose.yml` - long-running service config

## Quick Start (Docker)

```bash
docker compose up -d --build
```

Open:

- http://localhost:8080

Stop:

```bash
docker compose down
```

Logs:

```bash
docker compose logs -f
```

## Run Without Docker

```bash
python3 webui.py
```

Open:

- http://127.0.0.1:8080

## Configuration

Environment variables:

- `HUMANIZE_SCRIPT` (default: `./humanize.sh` locally, `/app/humanize.sh` in Docker)
- `HUMANIZE_HOST` (default: `127.0.0.1` locally, `0.0.0.0` in Docker)
- `HUMANIZE_PORT` (default: `8080`)
- `HUMANIZE_TIMEOUT` (default: `90` seconds)

Example local override:

```bash
HUMANIZE_PORT=8090 HUMANIZE_TIMEOUT=120 python3 webui.py
```

## Notes

- The backend enforces the same 1800-char limit as the UI.
- The app reads `message` from the script output and ignores `message2`.
