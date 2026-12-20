import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tmas_bot import smoke


def make_synced_commands(names):
    commands = []
    for name in names:
        command = MagicMock()
        command.name = name
        commands.append(command)
    return commands


class RunSmokeTestTests(unittest.IsolatedAsyncioTestCase):
    async def _run_with_mocked_bot(self, synced_names):
        guild = MagicMock()
        guild.name = "Test Guild"
        guild.id = 123456789

        bot = MagicMock(spec=[])
        bot.user = "tmas-bot#0001"
        bot.guild_id = 123456789
        bot.is_closed = MagicMock(return_value=False)
        bot.close = AsyncMock()
        bot.login = AsyncMock()
        bot.fetch_guild = AsyncMock(return_value=guild)
        bot.get_guild = MagicMock(return_value=guild)

        tree = MagicMock()
        tree.fetch_commands = AsyncMock(
            return_value=make_synced_commands(synced_names)
        )
        bot.tree = tree

        captured = {}

        class FakeBot:
            def __init__(self, guild_id):
                self.guild_id = guild_id
                self.user = "tmas-bot#0001"
                self.tree = tree
                self._closed = False
                captured["bot"] = self

            def is_closed(self):
                return self._closed

            async def close(self):
                self._closed = True

            async def start(self, token, reconnect=True):
                self.token = token
                if self.on_ready is not None:
                    await self.on_ready()
                await asyncio.Event().wait()

            def get_guild(self, guild_id):
                return guild if guild_id == self.guild_id else None

            async def fetch_guild(self, guild_id):
                return guild

            async def on_ready(self):
                pass

        with patch.object(smoke, "TMASBot", FakeBot):
            result = await smoke.run_smoke_test("fake-token", 123456789, timeout=5.0)

        return result

    async def test_success_returns_sorted_command_names(self):
        result = await self._run_with_mocked_bot(list(smoke.EXPECTED_COMMANDS))
        self.assertEqual(result, sorted(smoke.EXPECTED_COMMANDS))

    async def test_missing_commands_raise_failure(self):
        with self.assertRaises(smoke.SmokeTestFailure) as context:
            await self._run_with_mocked_bot(["help", "ping"])

        self.assertIn("recommend", str(context.exception))


class ExpectedCommandsTests(unittest.TestCase):
    def test_all_eight_commands_expected(self):
        self.assertEqual(len(smoke.EXPECTED_COMMANDS), 8)
        self.assertIn("recommend", smoke.EXPECTED_COMMANDS)
        self.assertIn("server_info", smoke.EXPECTED_COMMANDS)


class MainTests(unittest.TestCase):
    def test_main_returns_nonzero_without_valid_config(self):
        with (
            patch.dict("os.environ", {}, clear=True),
            self.assertRaises(RuntimeError),
        ):
            smoke.main()


if __name__ == "__main__":
    unittest.main()
