# OmniWM MCP

Serveur MCP local en stdio pour piloter OmniWM avec un client MCP (Pi, Claude Desktop, Codex…). Il appelle `omniwmctl` directement, sans shell ni serveur réseau.

## Prérequis

- macOS, OmniWM démarré et `omniwmctl` installé (`omniwmctl ping`).
- [uv](https://docs.astral.sh/uv/getting-started/installation/) et Python 3.10 ou plus récent.

Décompressez l'archive dans un dossier permanent, puis, dans ce dossier :

```bash
uv sync
uv run omniwm-mcp
```

La dernière commande démarre le serveur et attend son client MCP : utilisez Ctrl+C pour l'arrêter. Au premier lancement, uv installe les dépendances.

## Configuration d'un client MCP

Exemple de configuration JSON ; adaptez le chemin du dossier et de `uv` (`which uv`) et consultez la documentation de votre client pour l'emplacement du fichier :

```json
{
  "mcpServers": {
    "omniwm": {
      "command": "/Users/VOTRE_NOM/.local/bin/uv",
      "args": ["--directory", "/CHEMIN/ABSOLU/omniwm-mcp", "run", "omniwm-mcp"],
      "env": {"OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl"}
    }
  }
}
```

Lancez le client sur le Mac où OmniWM est exécuté. `OMNIWMCTL_PATH` est facultatif si `omniwmctl` est dans le PATH du client ; un chemin absolu évite les différences de PATH des applications graphiques. Redémarrez votre client après modification de sa configuration.

## Outils

- `query` : état et découverte. Exemples : `windows`, `workspaces`, `displays`, `commands`, `capabilities`. Pour filtrer : nom `windows`, sélecteurs `["--workspace", "1"]`.
- `balance_sizes` : réinitialise les tailles dans le workspace actif.
- `command` : actions sur le contexte actif ; exemple `focus` avec `["left"]` ou `switch-workspace` avec `["2"]`.
- `action` : actions ciblées `window`, `workspace`, `rule`, `capture`, `shell`, `dwindle`, selon la version installée d'OmniWM. Exemple : `window` avec `["focus", "ID"]`. Récupérez les ID via `query windows` ; ils changent au redémarrage d'OmniWM.

Pour découvrir les commandes prises en charge par votre version : `query` avec `commands` et `capabilities`, ou `omniwmctl --help`. Les commandes continues `subscribe` et `watch` ne sont pas exposées. Le serveur renvoie les erreurs d'OmniWM au client ; il ne donne pas accès à un shell arbitraire. Certaines actions peuvent fermer des fenêtres ou modifier vos réglages : ne connectez ce serveur qu'à un client de confiance.

Documentation : https://omniwm.app/reference/cli/commands/ et https://omniwm.app/reference/cli/actions/.
