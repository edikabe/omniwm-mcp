import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp.server.fastmcp.exceptions import ToolError

import omniwm_mcp


class McpToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_query_invokes_cli_and_returns_its_json_result(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            executable = temp / "fake-omniwmctl"
            captured_args = temp / "args.json"
            executable.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                "with open(os.environ['CAPTURE_ARGS_FILE'], 'w') as f:\n"
                "    json.dump(sys.argv[1:], f)\n"
                "print(json.dumps({'ok': True, 'result': {'kind': 'windows'}}))\n"
            )
            executable.chmod(0o755)
            env = {
                "OMNIWMCTL_PATH": str(executable),
                "CAPTURE_ARGS_FILE": str(captured_args),
            }
            with patch.dict(os.environ, env):
                result = await omniwm_mcp.mcp.call_tool("query", {"name": "windows"})

            self.assertEqual(
                json.loads(result[0].text),
                {"ok": True, "result": {"kind": "windows"}},
            )
            self.assertEqual(
                json.loads(captured_args.read_text()),
                ["query", "windows", "--json"],
            )

    async def test_query_rejects_an_invalid_name_before_running_cli(self) -> None:
        with (
            patch.dict(os.environ, {"OMNIWMCTL_PATH": "/does/not/run"}),
            self.assertRaisesRegex(ToolError, "Nom de requête invalide"),
        ):
            await omniwm_mcp.mcp.call_tool("query", {"name": "-bad"})

    async def test_action_rejects_an_unsupported_surface(self) -> None:
        with (
            patch.dict(os.environ, {"OMNIWMCTL_PATH": "/does/not/run"}),
            self.assertRaisesRegex(ToolError, "Surface non prise en charge"),
        ):
            await omniwm_mcp.mcp.call_tool(
                "action", {"surface": "unknown", "arguments": ["focus"]}
            )

    async def test_mutating_tools_map_arguments_to_cli_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            executable = temp / "fake-omniwmctl"
            captured_args = temp / "calls.json"
            executable.write_text(
                f"#!{os.path.realpath(os.sys.executable)}\n"
                "import json, os, sys\n"
                "with open(os.environ['CAPTURE_ARGS_FILE'], 'a') as f:\n"
                "    f.write(json.dumps(sys.argv[1:]) + '\\n')\n"
                "print(json.dumps({'ok': True}))\n"
            )
            executable.chmod(0o755)
            env = {
                "OMNIWMCTL_PATH": str(executable),
                "CAPTURE_ARGS_FILE": str(captured_args),
            }
            calls = [
                ("balance_sizes", {}, ["command", "balance-sizes", "--json"]),
                (
                    "command",
                    {"action": "focus", "arguments": ["left"]},
                    ["command", "focus", "left", "--json"],
                ),
                (
                    "action",
                    {"surface": "window", "arguments": ["focus", "42"]},
                    ["window", "focus", "42", "--json"],
                ),
            ]
            with patch.dict(os.environ, env):
                for name, arguments, _ in calls:
                    await omniwm_mcp.mcp.call_tool(name, arguments)

            recorded_calls = [
                json.loads(line) for line in captured_args.read_text().splitlines()
            ]
            self.assertEqual(recorded_calls, [expected for _, _, expected in calls])

    async def test_cli_rejects_arguments_containing_nul(self) -> None:
        with (
            patch.dict(os.environ, {"OMNIWMCTL_PATH": "/does/not/run"}),
            self.assertRaisesRegex(ToolError, "chaînes sans caractère NUL"),
        ):
            await omniwm_mcp.mcp.call_tool(
                "action", {"surface": "window", "arguments": ["focus", "bad\0id"]}
            )

    async def test_missing_cli_is_reported_as_a_tool_error(self) -> None:
        with patch.dict(os.environ, {"PATH": ""}, clear=False):
            os.environ.pop("OMNIWMCTL_PATH", None)
            with self.assertRaisesRegex(ToolError, "omniwmctl introuvable"):
                await omniwm_mcp.mcp.call_tool("query", {"name": "windows"})

    async def test_cli_failure_is_reported_as_a_tool_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            executable = Path(temp_dir) / "fake-omniwmctl"
            executable.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "print(json.dumps({'ok': False, 'error': 'unknown query'}))\n"
                "sys.exit(2)\n"
            )
            executable.chmod(0o755)
            with (
                patch.dict(os.environ, {"OMNIWMCTL_PATH": str(executable)}),
                self.assertRaisesRegex(ToolError, "unknown query"),
            ):
                await omniwm_mcp.mcp.call_tool("query", {"name": "unknown"})

    async def test_non_json_cli_output_is_returned_as_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            executable = Path(temp_dir) / "fake-omniwmctl"
            executable.write_text(
                f"#!{os.path.realpath(os.sys.executable)}\nprint('OmniWM is ready')\n"
            )
            executable.chmod(0o755)
            with patch.dict(os.environ, {"OMNIWMCTL_PATH": str(executable)}):
                result = await omniwm_mcp.mcp.call_tool("query", {"name": "status"})

            self.assertEqual(result[0].text, "OmniWM is ready")

    async def test_cli_launch_error_is_reported_as_a_tool_error(self) -> None:
        with (
            patch.dict(os.environ, {"OMNIWMCTL_PATH": "/does/not/exist"}),
            self.assertRaisesRegex(ToolError, "Impossible de lancer omniwmctl"),
        ):
            await omniwm_mcp.mcp.call_tool("query", {"name": "windows"})

    async def test_cli_timeout_is_reported_as_a_tool_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            executable = Path(temp_dir) / "fake-omniwmctl"
            executable.write_text(
                f"#!{os.path.realpath(os.sys.executable)}\n"
                "import time\ntime.sleep(20)\n"
            )
            executable.chmod(0o755)
            with (
                patch.dict(os.environ, {"OMNIWMCTL_PATH": str(executable)}),
                self.assertRaisesRegex(ToolError, "n'a pas répondu après 10 secondes"),
            ):
                await omniwm_mcp.mcp.call_tool("query", {"name": "windows"})


if __name__ == "__main__":
    unittest.main()
