# TMAS Academy Community Bot

A Discord bot built for the **TMAS Academy** community server. It provides slash commands that help members discover educational resources, explore TMAS Academy books, and access useful information about the organization and its Discord community.

> **Project Status:** Core functionality implemented and locally verified. Live Discord testing and deployment are pending.

## Features

The bot currently provides eight slash commands:

| Command | Description |
|---|---|
| `/help` | Displays the available bot commands and how to use them. |
| `/resources` | Shares useful TMAS Academy educational resources. |
| `/recommend` | Recommends a TMAS Academy book based on a subject or topic. |
| `/about` | Provides information about TMAS Academy. |
| `/website` | Links members to the TMAS Academy website. |
| `/server_info` | Displays information about the Discord server. |
| `/rules` | Displays the community rules. |
| `/ping` | Checks the bot's response latency. |

### Book Recommendation System

The `/recommend` command uses a curated book catalog and topic-keyword matching system to help members find relevant TMAS Academy publications.

The catalog currently covers:

- AMC 10 and AMC 12
- AP Calculus AB and BC
- AP Physics 1
- AP Physics C: Mechanics
- AP Chemistry
- AP Computer Science Principles
- AP Statistics
- AP Biology
- AP Psychology
- AP Human Geography
- Multivariable Calculus
- Differential Equations and Linear Algebra

Recommendations use predefined topic keywords rather than an AI-powered semantic search system.

## Technology Stack

- **Python** — Core programming language
- **discord.py** — Discord API integration and slash commands
- **python-dotenv** — Environment-variable management

The Community Bot does not currently require a database.

## Project Structure

```text
tmas-community-bot/
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   └── tmas_bot/
│       ├── __init__.py
│       ├── bot.py
│       ├── config.py
│       ├── constants.py
│       ├── smoke.py
│       └── commands/
│           ├── __init__.py
│           ├── about.py
│           ├── help.py
│           ├── ping.py
│           ├── recommend.py
│           ├── resources.py
│           ├── rules.py
│           ├── server_info.py
│           └── website.py
├── tests/
│   ├── __init__.py
│   ├── test_bot_extensions.py
│   ├── test_commands.py
│   ├── test_config.py
│   ├── test_recommend.py
│   └── test_smoke.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── Procfile
├── requirements.txt
├── README.md
└── LICENSE
```

## Getting Started

### Prerequisites

- Python 3.10 or newer
- A Discord application and bot token
- Access to a Discord server where the bot can be tested

### 1. Clone the Repository

```bash
git clone https://github.com/TMAS-Academy/tmas-community-bot.git
cd tmas-community-bot
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the repository root using `.env.example` as a template:

```env
DISCORD_TOKEN=your_discord_bot_token
GUILD_ID=your_discord_server_id
```

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Authentication token for the Discord bot. |
| `GUILD_ID` | Discord server ID used for guild-specific slash-command synchronization during development. |

**Important:** Never commit your `.env` file or expose your Discord bot token publicly.

### 5. Run the Bot

From the repository root:

**Windows PowerShell:**

```powershell
$env:PYTHONPATH = "src"
python -m tmas_bot.bot
```

**macOS / Linux:**

```bash
PYTHONPATH=src python -m tmas_bot.bot
```

The bot loads its command extensions and synchronizes slash commands with the configured development guild.

## Development and Verification

Commands are organized into separate extensions under `src/tmas_bot/commands/`. The main bot module loads these extensions dynamically.

The following local verification checks have been completed:

- Ruff lint checks (`ruff check src tests`)
- Python syntax compilation (`python -m compileall -q src tests`)
- Unit tests covering configuration, book recommendation matching, extension registration, and command handlers (`python -m unittest discover -s tests -v`)
- Dependency consistency verification using `pip check`

Live interaction testing in Discord and production deployment remain pending.

## Deployment

The repository includes everything needed to run the bot on a persistent 24/7 host.

### Heroku / Railway / Render (Procfile platforms)

The included `Procfile` starts the bot as a worker process:

```text
worker: PYTHONPATH=src python -m tmas_bot.bot
```

On the hosting platform:

1. Create a new worker app connected to this repository.
2. Set the production config vars `DISCORD_TOKEN` and `GUILD_ID` in the platform dashboard (never commit them).
3. Scale the worker dyno/process to 1. The platform restarts the process automatically after crashes and host restarts.

### Docker / VPS

Build and run with Docker:

```bash
docker build -t tmas-community-bot .
docker run -d --restart unless-stopped \
  -e DISCORD_TOKEN=your_discord_bot_token \
  -e GUILD_ID=your_discord_server_id \
  tmas-community-bot
```

The `--restart unless-stopped` policy keeps the bot online across host reboots and process crashes. Inside the process, discord.py automatically resumes gateway sessions after disconnects (`reconnect=True` in `src/tmas_bot/bot.py`), and the bot logs each disconnect and resume event.

### Live smoke test

After deploying, run the live smoke test to verify the token, guild access, and slash-command registration:

```bash
PYTHONPATH=src python -m tmas_bot.smoke
```

The smoke test logs in with the configured production credentials, fetches the configured guild, and verifies that all eight slash commands (`/help`, `/resources`, `/recommend`, `/about`, `/website`, `/server_info`, `/rules`, `/ping`) are synced. It exits with a non-zero status if any check fails. Manual in-server verification of `/recommend` dropdown filtering and unknown-topic fallback replies should follow in the TMAS community server.

## Deployment Status

**Deployment tooling is in place; production hosting is pending maintainer credentials.**

The bot is packaged for persistent hosting (Procfile, Dockerfile, automatic reconnection, live smoke-test harness), but no production `DISCORD_TOKEN` or `GUILD_ID` is available to contributors, so the live smoke test in the TMAS community server and the final hosting activation remain maintainer tasks:

- [ ] Deploy on a persistent host with production `DISCORD_TOKEN` and `GUILD_ID`
- [ ] Run `python -m tmas_bot.smoke` against production credentials and smoke-test all 8 slash commands live
- [ ] Verify `/recommend` dropdown filtering and unknown-topic fallback in Discord
- [ ] Confirm reconnection stability (watch disconnect/resume log lines across restarts)

Once hosting is live, this section should be updated with the provider name and the date the smoke test passed.

## TMAS Academy

- **Website:** https://www.tmasacademy.com/
- **Books:** https://www.tmasacademy.com/books

## License

See the [LICENSE](LICENSE) file for license details.