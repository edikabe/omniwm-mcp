"""MCP bridge to the locally installed OmniWM CLI."""

import asyncio
import json
import os
import shutil
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

mcp = FastMCP("OmniWM")
TOOL_DESCRIPTION_LANGUAGE = os.environ.get(
    "TOOL_DESCRIPTION_LANGUAGE", "en"
).strip().lower()
if TOOL_DESCRIPTION_LANGUAGE not in {"en", "fr"}:
    raise ValueError("TOOL_DESCRIPTION_LANGUAGE must be 'en' or 'fr'.")

TOOL_DESCRIPTIONS = {
    "en": {
        "query": "Inspect OmniWM state and capabilities. Examples: name='windows', selectors=['--workspace', '1']; name='workspaces'; name='commands' or 'capabilities'.",
        "balance_sizes": "Reset container and window sizes in the active workspace.",
        "command": "Run an OmniWM command in the active context. Examples: action='focus', arguments=['left']; action='switch-workspace', arguments=['2']. Use query('commands') to discover available commands.",
        "action": "Run a CLI action on the window, workspace, rule, capture, shell, or dwindle surface. Pass arguments as separate strings. Example: surface='window', arguments=['focus', '<id>']. Use query('commands') to discover supported actions. Some actions can close windows or change settings.",
    },
    "fr": {
        "query": "Consulter l’état et les capacités d’OmniWM. Exemples : name='windows', selectors=['--workspace', '1']; name='workspaces' ; name='commands' ou 'capabilities'.",
        "balance_sizes": "Réinitialiser les tailles des conteneurs et fenêtres dans le workspace actif.",
        "command": "Exécuter une commande OmniWM dans le contexte actif. Exemples : action='focus', arguments=['left'] ; action='switch-workspace', arguments=['2']. Utilisez query('commands') pour découvrir les commandes disponibles.",
        "action": "Exécuter une action CLI sur la surface window, workspace, rule, capture, shell ou dwindle. Passez les arguments sous forme de chaînes séparées. Exemple : surface='window', arguments=['focus', '<id>']. Utilisez query('commands') pour découvrir les actions prises en charge. Certaines actions peuvent fermer des fenêtres ou modifier les réglages.",
    },
}[TOOL_DESCRIPTION_LANGUAGE]

READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, openWorldHint=False
)
MUTATING = ToolAnnotations(
    readOnlyHint=False, destructiveHint=True, openWorldHint=False
)


async def run_cli(args: list[str]) -> Any:
    executable = os.environ.get("OMNIWMCTL_PATH") or shutil.which("omniwmctl")
    if not executable:
        raise RuntimeError(
            "omniwmctl introuvable. Définissez OMNIWMCTL_PATH avec son chemin absolu."
        )
    if any(not isinstance(arg, str) or "\0" in arg for arg in args):
        raise ValueError("Les arguments doivent être des chaînes sans caractère NUL.")
    try:
        process = await asyncio.create_subprocess_exec(
            executable,
            *args,
            "--json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            raise RuntimeError("omniwmctl n'a pas répondu après 10 secondes.") from None
    except OSError as exc:
        raise RuntimeError(f"Impossible de lancer omniwmctl : {exc}") from exc
    output = stdout.decode("utf-8", errors="replace").strip()
    error = stderr.decode("utf-8", errors="replace").strip()
    try:
        result = json.loads(output) if output else None
    except json.JSONDecodeError:
        result = output
    if process.returncode != 0 or (
        isinstance(result, dict) and result.get("ok") is False
    ):
        detail = (
            json.dumps(result, ensure_ascii=False)
            if isinstance(result, dict)
            else (error or output)
        )
        raise RuntimeError(f"omniwmctl a échoué (code {process.returncode}) : {detail}")
    return (
        result
        if result is not None
        else {"ok": True, "message": error or "Commande exécutée."}
    )


@mcp.tool(annotations=READ_ONLY, description=TOOL_DESCRIPTIONS["query"])
async def query(name: str, selectors: list[str] | None = None) -> Any:
    """Consulte OmniWM. Exemples : name='windows', selectors=['--workspace','1']; name='workspaces'; name='commands' ou 'capabilities'. Les sélecteurs sont des arguments séparés."""
    if not name or name.startswith("-"):
        raise ValueError("Nom de requête invalide.")
    return await run_cli(["query", name, *(selectors or [])])


@mcp.tool(
    annotations=MUTATING, description=TOOL_DESCRIPTIONS["balance_sizes"]
)
async def balance_sizes() -> Any:
    """Réinitialise les tailles des conteneurs et fenêtres dans le workspace actif."""
    return await run_cli(["command", "balance-sizes"])


@mcp.tool(annotations=MUTATING, description=TOOL_DESCRIPTIONS["command"])
async def command(action: str, arguments: list[str] | None = None) -> Any:
    """Exécute une commande OmniWM sur le contexte actif. Exemples : action='focus', arguments=['left']; action='switch-workspace', arguments=['2']. Voir query('commands')."""
    if not action or action.startswith("-"):
        raise ValueError("Nom de commande invalide.")
    return await run_cli(["command", action, *(arguments or [])])


@mcp.tool(annotations=MUTATING, description=TOOL_DESCRIPTIONS["action"])
async def action(surface: str, arguments: list[str]) -> Any:
    """Exécute une action CLI : surface est window, workspace, rule, capture, shell ou dwindle ; arguments sont séparés. Exemple : surface='window', arguments=['focus', '<id>']. Consultez query('commands') pour les actions disponibles. Certaines actions ferment des fenêtres ou modifient la configuration."""
    if surface not in {"window", "workspace", "rule", "capture", "shell", "dwindle"}:
        raise ValueError(
            "Surface non prise en charge : window, workspace, rule, capture, shell ou dwindle."
        )
    if not arguments or arguments[0].startswith("-"):
        raise ValueError("Indiquez une action en premier argument.")
    return await run_cli([surface, *arguments])


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
