"""Live smoke test for the TMAS Academy Community Bot.

Connects to Discord with the configured token, verifies that the bot can
log in, reach the configured guild, and that all expected slash commands
are synced. Intended to run against a live deployment; exits with a
non-zero status if any check fails.
"""

import asyncio
import contextlib
import logging
import sys

import discord

from tmas_bot.bot import TMASBot
from tmas_bot.config import load_config

logger = logging.getLogger("tmas_community_bot.smoke")

EXPECTED_COMMANDS: tuple[str, ...] = (
    "help",
    "resources",
    "recommend",
    "about",
    "website",
    "server_info",
    "rules",
    "ping",
)


class SmokeTestFailure(Exception):
    """Raised when a live smoke-test check does not pass."""


async def run_smoke_test(token: str, guild_id: int, timeout: float = 60.0) -> list[str]:
    """Connect the bot and validate login, guild access, and command sync.

    Returns the sorted list of synced slash-command names on success.
    """
    bot = TMASBot(guild_id=guild_id)
    ready = asyncio.Event()

    original_on_ready = bot.on_ready

    async def on_ready() -> None:
        await original_on_ready()
        ready.set()

    bot.on_ready = on_ready  # type: ignore[method-assign]

    connect_task = asyncio.create_task(bot.start(token, reconnect=False))
    try:
        ready_task = asyncio.ensure_future(asyncio.shield(ready.wait()))
        done, _pending = await asyncio.wait(
            {ready_task, connect_task},
            timeout=timeout,
            return_when=asyncio.FIRST_COMPLETED,
        )
        ready_task.cancel()
        if not done:
            raise SmokeTestFailure(
                f"Bot did not become ready within {timeout} seconds."
            )
        if connect_task in done:
            exception = connect_task.exception()
            if exception is not None:
                raise exception
            raise SmokeTestFailure("Connection closed before the bot was ready.")

        logger.info("Login check passed: %s", bot.user)

        guild = bot.get_guild(guild_id)
        if guild is None:
            guild = await bot.fetch_guild(guild_id)
        logger.info("Guild check passed: %s (%s)", guild.name, guild.id)

        synced = await bot.tree.fetch_commands(guild=discord.Object(id=guild_id))
        names = sorted(command.name for command in synced)
        missing = [name for name in EXPECTED_COMMANDS if name not in names]
        if missing:
            raise SmokeTestFailure(
                "Missing synced slash commands: " + ", ".join(missing)
            )
        logger.info("Synced slash commands: %s", ", ".join(names))
        return names
    finally:
        if not bot.is_closed():
            await bot.close()
        connect_task.cancel()
        with contextlib.suppress(asyncio.CancelledError, discord.HTTPException):
            await connect_task


def main() -> int:
    """Run the live smoke test and return a process exit code."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_config()
    try:
        asyncio.run(run_smoke_test(settings.discord_token, settings.guild_id))
    except SmokeTestFailure as error:
        logger.error("Smoke test failed: %s", error)
        return 1
    except discord.LoginFailure:
        logger.error("Smoke test failed: invalid Discord token.")
        return 1
    except discord.HTTPException as error:
        logger.error("Smoke test failed: Discord API error: %s", error)
        return 1
    logger.info("Smoke test passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
