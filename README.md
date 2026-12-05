# OmniWM MCP

A local **stdio** MCP server for controlling [OmniWM](https://omniwm.app) from MCP-compatible agents such as Pi, Claude Desktop, Claude Code, and Codex. It invokes `omniwmctl` directly: it opens no network port and does not provide arbitrary shell access.

[Français](README.fr.md)

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Find the required paths](#find-the-required-paths)
- [Client configuration](#client-configuration)
  - [Pi](#pi)
  - [Claude Desktop](#claude-desktop)
  - [Claude Code](#claude-code)
  - [Codex](#codex)
- [Tests](#tests)
- [Available tools](#available-tools)
- [Contributing](#contributing)
- [Troubleshooting](#troubleshooting)

## Prerequisites

- macOS with OmniWM installed and running.
- OmniWM IPC enabled in its configuration. Since OmniWM 0.9, settings are configured in `~/.config/omniwm/settings.luau` (not `settings.toml`): set `ipcEnabled = true` inside the `general` table, for example `general = { ipcEnabled = true, ... }`. The MCP server and `omniwmctl` need this IPC connection. Restart OmniWM if required for the setting to take effect.
- A working `omniwmctl` installation. Test it in Terminal with `omniwmctl ping`.
- [Mise](https://mise.jdx.dev/getting-started.html) is recommended for the development setup; the project config installs a pinned `uv` version and reads the Python version from `.python-version`.
- Alternatively, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.10 or newer yourself.

The MCP client must run on the same Mac as the OmniWM instance it will control.

## Installation

Clone the repository to a permanent location, install the pinned development tools, and sync the project environment:

```bash
git clone <GITEA_REPOSITORY_URL> ~/Code/repos/omniwm-mcp
cd ~/Code/repos/omniwm-mcp
mise install
mise run install
```

The root `.python-version` pins Python 3.14.10. `mise.toml` pins `uv` 0.9.18 and Ruff 0.17.6, and defines the project tasks. `mise run install` creates `.venv` and installs the dependencies locked in `uv.lock`.

Available tasks:

```bash
mise run lint      # check Ruff lint rules and formatting
mise run lint-fix  # apply Ruff fixes and format Python files
mise run test      # run the unittest suite
mise run coverage  # run tests and report line coverage
mise run build     # build source and wheel distributions
mise run check     # run lint, tests, and build
mise run run       # start the MCP server over stdio
```

If you do not use Mise, install a compatible Python and `uv` yourself, then run `uv sync --locked`. To test the server directly, run `uv run --locked omniwm-mcp`; it waits for an MCP client on stdin/stdout. Stop it with `Ctrl+C`. The client configurations below start the server themselves; do not run a second manual instance alongside a client.

### Find the required paths

GUI clients may not expand `~` or inherit your shell's `PATH`. Find the absolute paths:

```bash
which uv
which omniwmctl
pwd  # from the repository directory
```

On Apple Silicon, `omniwmctl` is often at `/opt/homebrew/bin/omniwmctl`; use the actual result of `which omniwmctl`. In the examples below, replace `/Users/YOUR_NAME/Code/repos/omniwm-mcp` and `/opt/homebrew/bin/omniwmctl` with your own paths.

The server accepts the optional `OMNIWMCTL_PATH` environment variable. If it is unset, the server searches for `omniwmctl` on its `PATH`. Setting an absolute path is recommended for GUI applications.

Tool descriptions are in English by default. Set `TOOL_DESCRIPTION_LANGUAGE` to `en` or `fr` to choose their language; any other value prevents the server from starting. Add it to the client's `env` object, for example:

```json
"env": {
  "OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl",
  "TOOL_DESCRIPTION_LANGUAGE": "fr"
}
```

Omit the variable or set it to `en` for English descriptions.

## Client configuration

All examples run the server from the local clone using `uv --directory <directory> run omniwm-mcp`.

### Pi

Add this entry inside the `mcpServers` object in `~/.pi/agent/mcp.json`:

```json
{
  "omniwm": {
    "command": "/Users/YOUR_NAME/.local/bin/uv",
    "args": [
      "--directory",
      "/Users/YOUR_NAME/Code/repos/omniwm-mcp",
      "run",
      "omniwm-mcp"
    ],
    "env": {
      "OMNIWMCTL_PATH": "/opt/homebrew/bin/omniwmctl"
    }
  }
}
```

The path to `uv` may differ; use the output of `which uv`.

### Claude Desktop

Add the `omniwm` entry under `mcpServers` in `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "omniwm": {
      "command": "/Users/YOUR_NAME/.local/bin/uv",
      "args": [
        "--directory",
        "/Users/YOUR_NAME/Code/repos/omniwm-mcp",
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

If the file already contains other servers, merge this entry instead of replacing the whole JSON file. Restart Claude Desktop after editing it.

### Claude Code

Register the server for the current user from a terminal. Replace the example paths:

```bash
claude mcp add --scope user --transport stdio \
  --env OMNIWMCTL_PATH=/opt/homebrew/bin/omniwmctl \
  omniwm -- /Users/YOUR_NAME/.local/bin/uv \
  --directory /Users/YOUR_NAME/Code/repos/omniwm-mcp run omniwm-mcp
```

Check the registration with `claude mcp list`; inspect its configuration with `claude mcp get omniwm`.

### Codex

Add this section to `~/.codex/config.toml`:

```toml
[mcp_servers.omniwm]
command = "/Users/YOUR_NAME/.local/bin/uv"
args = [
  "--directory",
  "/Users/YOUR_NAME/Code/repos/omniwm-mcp",
  "run",
  "omniwm-mcp",
]

[mcp_servers.omniwm.env]
OMNIWMCTL_PATH = "/opt/homebrew/bin/omniwmctl"
```

Alternatively, register the server with the Codex CLI:

```bash
codex mcp add omniwm --env OMNIWMCTL_PATH=/opt/homebrew/bin/omniwmctl -- \
  /Users/YOUR_NAME/.local/bin/uv \
  --directory /Users/YOUR_NAME/Code/repos/omniwm-mcp run omniwm-mcp
```

Run `codex mcp list` to verify the registration. User-level configuration is available to local Codex projects.

## Tests

Run the test suite with Python's built-in `unittest` runner (no extra test dependencies are required):

```bash
uv run python -m unittest discover -s tests -v
```

Tests exercise the MCP tool interface using temporary fake CLI executables; they do not require a running OmniWM instance. To measure line coverage without adding a project dependency:

```bash
uv run --with coverage coverage run --source=omniwm_mcp -m unittest discover -s tests
uv run --with coverage coverage report -m
```

## Available tools

- `query`: inspect windows, workspaces, displays, commands, and capabilities. For example, use `name="windows"`, optionally with `selectors=["--workspace", "1"]`.
- `balance_sizes`: rebalance sizes in the active workspace.
- `command`: run an OmniWM command in the active context, e.g. `focus` with `arguments=["left"]` or `switch-workspace` with `arguments=["2"]`.
- `action`: run a targeted action on `window`, `workspace`, `rule`, `capture`, `shell`, or `dwindle`, passing arguments separately. Use `query` with `name="commands"` or `name="capabilities"` to discover actions supported by your installed version.

Continuous `subscribe` and `watch` commands are not exposed. Actions may change your layout or settings, or close windows; only connect this server to an agent you trust.

## Contributing

Contributions are welcome. Every feature, bug fix, and maintenance change must go through a pull request targeting `main` on both [GitHub](https://github.com/edikabe/omniwm-mcp) and [Gitea](https://git.edikalab.net/julien/omniwm-mcp). Keep the corresponding pull requests in sync; do not push changes directly to `main`. Before opening a pull request, run `mise run check`; CI runs lint, tests, and build.

## Troubleshooting

- First test `omniwmctl ping` in Terminal on the Mac. If it fails there, the problem is downstream of this MCP server.
- Check that IPC is enabled with `ipcEnabled = true` inside the `general` table in `~/.config/omniwm/settings.luau` (the settings format used since OmniWM 0.9), and that OmniWM is running.
- Check that `OMNIWMCTL_PATH` points to the actual executable.
- Verify that the client configuration uses the correct absolute paths to `uv` and the repository clone.
- Restart the relevant MCP client after changing its configuration.

OmniWM documentation: [CLI commands](https://omniwm.app/reference/cli/commands/) and [CLI actions](https://omniwm.app/reference/cli/actions/).
