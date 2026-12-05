import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ToolDescriptionLanguageTests(unittest.TestCase):
    def get_tool_descriptions(self, language: str | None = None) -> dict[str, str]:
        env = os.environ.copy()
        env.pop("TOOL_DESCRIPTION_LANGUAGE", None)
        if language is not None:
            env["TOOL_DESCRIPTION_LANGUAGE"] = language
        script = """
import asyncio, json, omniwm_mcp
async def main():
    tools = await omniwm_mcp.mcp.list_tools()
    print(json.dumps({tool.name: tool.description for tool in tools}))
asyncio.run(main())
"""
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=PROJECT_ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    def test_tool_descriptions_default_to_english(self) -> None:
        descriptions = self.get_tool_descriptions()

        self.assertIn("Inspect OmniWM", descriptions["query"])
        self.assertIn("Reset container", descriptions["balance_sizes"])
        self.assertIn("Run an OmniWM command", descriptions["command"])
        self.assertIn("Run a CLI action", descriptions["action"])

    def test_tool_descriptions_can_be_french(self) -> None:
        descriptions = self.get_tool_descriptions("fr")

        self.assertIn("Consulter l’état", descriptions["query"])
        self.assertIn("Réinitialiser les tailles", descriptions["balance_sizes"])
        self.assertIn("Exécuter une commande", descriptions["command"])
        self.assertIn("Exécuter une action", descriptions["action"])

    def test_unknown_description_language_prevents_startup(self) -> None:
        env = os.environ.copy()
        env["TOOL_DESCRIPTION_LANGUAGE"] = "de"
        result = subprocess.run(
            [sys.executable, "-c", "import omniwm_mcp"],
            check=False,
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TOOL_DESCRIPTION_LANGUAGE must be 'en' or 'fr'.", result.stderr)


if __name__ == "__main__":
    unittest.main()
