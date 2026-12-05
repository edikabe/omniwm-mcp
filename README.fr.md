# OmniWM MCP

Serveur MCP local en **stdio** pour piloter [OmniWM](https://omniwm.app) depuis un agent compatible MCP (Pi, Claude Desktop, Claude Code ou Codex). Le serveur appelle directement `omniwmctl` : il n’ouvre pas de port réseau et ne permet pas l’exécution arbitraire de commandes shell.

[English](README.md)

## Sommaire

- [Prérequis](#prérequis)
- [Installation](#installation)
  - [Chemins utiles](#chemins-utiles)
- [Configuration des clients](#configuration-des-clients)
  - [Pi](#pi)
  - [Claude Desktop](#claude-desktop)
  - [Claude Code](#claude-code)
  - [Codex](#codex)
- [Tests](#tests)
- [Outils exposés](#outils-exposés)
- [Contribuer](#contribuer)
- [Dépannage](#dépannage)

## Prérequis

- macOS avec OmniWM installé et lancé.
- L’IPC d’OmniWM activé dans sa configuration. Depuis OmniWM 0.9, les réglages se trouvent dans `~/.config/omniwm/settings.luau` (et non `settings.toml`) : définissez `ipcEnabled = true` dans la table `general`, par exemple `general = { ipcEnabled = true, ... }`. Le serveur MCP et `omniwmctl` ont besoin de cette connexion IPC. Redémarrez OmniWM si nécessaire pour appliquer le réglage.
- `omniwmctl` installé et fonctionnel. Vérifiez-le dans un terminal avec `omniwmctl ping`.
- [Mise](https://mise.jdx.dev/getting-started.html) est recommandé pour l’environnement de développement : la configuration du projet installe une version épinglée de `uv` et lit la version de Python dans `.python-version`.
- Sinon, installez vous-même [uv](https://docs.astral.sh/uv/getting-started/installation/) et Python 3.10 ou plus récent.

Le client MCP doit tourner sur le même Mac que l’instance OmniWM à piloter.

## Installation

Clonez le dépôt dans un emplacement permanent, installez les outils de développement épinglés et synchronisez l’environnement du projet :

```bash
git clone <URL_DU_DEPOT_GITEA> ~/Code/repos/omniwm-mcp
cd ~/Code/repos/omniwm-mcp
mise install
mise run install
```

Le fichier `.python-version` à la racine épingle Python 3.14.10. `mise.toml` épingle `uv` 0.9.18 et Ruff 0.17.6, et définit les tâches du projet. `mise run install` crée `.venv` et installe les dépendances verrouillées dans `uv.lock`.

Tâches disponibles :

```bash
mise run lint      # vérifier les règles Ruff et le formatage
mise run lint-fix  # appliquer les corrections Ruff et formater les fichiers Python
mise run test      # lancer les tests unittest
mise run coverage  # lancer les tests et afficher la couverture des lignes
mise run build     # construire les distributions source et wheel
mise run check     # lancer lint, les tests et le build
mise run run       # lancer le serveur MCP en stdio
```

Si vous n’utilisez pas Mise, installez vous-même une version compatible de Python et `uv`, puis lancez `uv sync --locked`. Pour tester directement le serveur, lancez `uv run --locked omniwm-mcp` ; il attend un client MCP sur stdin/stdout. Arrêtez-le avec `Ctrl+C`. Les clients ci-dessous lanceront eux-mêmes le serveur ; ne lancez pas une seconde instance à la main en parallèle.

### Chemins utiles

Les configurations des clients graphiques ne développent pas toujours `~` et n’héritent pas nécessairement du `PATH` de votre shell. Récupérez les chemins absolus :

```bash
which uv
which omniwmctl
pwd  # depuis le dossier du dépôt
```

Sur Apple Silicon, `omniwmctl` se trouve souvent dans `/opt/homebrew/bin/omniwmctl`, mais utilisez le résultat réel de `which omniwmctl`. Dans les exemples ci-dessous, remplacez `/Users/VOTRE_NOM/Code/repos/omniwm-mcp` et `/opt/homebrew/bin/omniwmctl` par vos chemins.

Le serveur accepte la variable d’environnement facultative `OMNIWMCTL_PATH`. Si elle est absente, il cherche `omniwmctl` dans son `PATH`. Définir cette variable avec un chemin absolu est recommandé pour les applications graphiques.

Les descriptions des outils sont en anglais par défaut. Définissez `TOOL_DESCRIPTION_LANGUAGE` à `en` ou `fr` pour choisir la langue ; toute autre valeur empêche le démarrage du serveur. Ajoutez-la à l’objet `env` du client, par exemple :

```json
"env": {
  "OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl",
  "TOOL_DESCRIPTION_LANGUAGE": "fr"
}
```

Omettez cette variable ou indiquez `en` pour obtenir les descriptions en anglais.

## Configuration des clients

Tous les exemples exécutent le serveur depuis le clone local avec `uv --directory <dossier> run omniwm-mcp`.

### Pi

Ajoutez cette entrée à l’objet `mcpServers` de `~/.pi/agent/mcp.json` :

```json
{
  "omniwm": {
    "command": "/Users/VOTRE_NOM/.local/bin/uv",
    "args": [
      "--directory",
      "/Users/VOTRE_NOM/Code/repos/omniwm-mcp",
      "run",
      "omniwm-mcp"
    ],
    "env": {
      "OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl"
    }
  }
}
```

Le chemin de `uv` peut différer ; utilisez la sortie de `which uv`.

### Claude Desktop

Ajoutez l’entrée `omniwm` sous `mcpServers` dans `~/Library/Application Support/Claude/claude_desktop_config.json` :

```json
{
  "mcpServers": {
    "omniwm": {
      "command": "/Users/VOTRE_NOM/.local/bin/uv",
      "args": [
        "--directory",
        "/Users/VOTRE_NOM/Code/repos/omniwm-mcp",
        "run",
        "omniwm-mcp"
      ],
      "env": {
        "OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl"
      }
    }
  }
}
```

Si le fichier contient déjà d’autres serveurs, fusionnez cette entrée au lieu de remplacer tout le JSON. Redémarrez Claude Desktop après la modification.

### Claude Code

Enregistrez le serveur pour l’utilisateur courant depuis un terminal. Remplacez les chemins d’exemple :

```bash
claude mcp add --scope user --transport stdio \
  --env OMNIWMCTL_PATH=/opt/homebrew/bin/omniwmctl \
  omniwm -- /Users/VOTRE_NOM/.local/bin/uv \
  --directory /Users/VOTRE_NOM/Code/repos/omniwm-mcp run omniwm-mcp
```

Vérifiez l’enregistrement avec `claude mcp list`. Consultez `claude mcp get omniwm` pour inspecter sa configuration.

### Codex

Ajoutez ce bloc à `~/.codex/config.toml` :

```toml
[mcp_servers.omniwm]
command = "/Users/VOTRE_NOM/.local/bin/uv"
args = [
  "--directory",
  "/Users/VOTRE_NOM/Code/repos/omniwm-mcp",
  "run",
  "omniwm-mcp",
]

[mcp_servers.omniwm.env]
OMNIWMCTL_PATH = "/opt/homebrew/bin/omniwmctl"
```

Vous pouvez aussi enregistrer le serveur via la CLI Codex :

```bash
codex mcp add omniwm --env OMNIWMCTL_PATH=/opt/homebrew/bin/omniwmctl -- \
  /Users/VOTRE_NOM/.local/bin/uv \
  --directory /Users/VOTRE_NOM/Code/repos/omniwm-mcp run omniwm-mcp
```

Consultez `codex mcp list` pour vérifier l’enregistrement. La configuration utilisateur est accessible aux projets Codex locaux.

## Tests

Lancez les tests avec le module `unittest` fourni avec Python (aucune dépendance de test supplémentaire n’est nécessaire) :

```bash
uv run python -m unittest discover -s tests -v
```

Les tests passent par l’interface des outils MCP et utilisent de faux exécutables CLI temporaires ; aucune instance OmniWM active n’est nécessaire. Pour mesurer la couverture des lignes sans ajouter de dépendance au projet :

```bash
uv run --with coverage coverage run --source=omniwm_mcp -m unittest discover -s tests
uv run --with coverage coverage report -m
```

## Outils exposés

- `query` : consulter les fenêtres, workspaces, écrans, commandes et capacités. Exemple : `name="windows"`, éventuellement avec `selectors=["--workspace", "1"]`.
- `balance_sizes` : rééquilibrer les tailles dans le workspace actif.
- `command` : exécuter une commande OmniWM sur le contexte actif, par exemple `focus` avec `arguments=["left"]` ou `switch-workspace` avec `arguments=["2"]`.
- `action` : appeler une action ciblée (`window`, `workspace`, `rule`, `capture`, `shell` ou `dwindle`) avec ses arguments séparés. Utilisez `query` avec `name="commands"` ou `name="capabilities"` pour découvrir les actions prises en charge par votre version.

Les commandes continues `subscribe` et `watch` ne sont pas exposées. Les actions peuvent modifier l’agencement ou les réglages, voire fermer des fenêtres : connectez ce serveur uniquement à un agent de confiance.

## Contribuer

Les contributions sont les bienvenues. Toute fonctionnalité, correction de bogue ou tâche de maintenance doit passer par une pull request ciblant `main` sur [GitHub](https://github.com/edikabe/omniwm-mcp) et [Gitea](https://git.edikalab.net/julien/omniwm-mcp). Gardez les pull requests correspondantes synchronisées et ne poussez pas directement de changements sur `main`. Avant d’ouvrir une pull request, lancez `mise run check` ; la CI exécute le lint, les tests et le build.

## Dépannage

- Testez d’abord `omniwmctl ping` dans le terminal du Mac. Si cette commande échoue, le problème est en aval du serveur MCP.
- Vérifiez que l’IPC est activé avec `ipcEnabled = true` dans la table `general` de `~/.config/omniwm/settings.luau` (format utilisé depuis OmniWM 0.9), et qu’OmniWM est lancé.
- Vérifiez que `OMNIWMCTL_PATH` pointe vers le binaire réel.
- Vérifiez que la configuration du client utilise les chemins absolus corrects vers `uv` et le clone du dépôt.
- Après une modification de configuration, redémarrez le client MCP concerné.

Documentation OmniWM : [commandes CLI](https://omniwm.app/reference/cli/commands/) et [actions CLI](https://omniwm.app/reference/cli/actions/).
