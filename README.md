---
kind: process
status: active
last_verified: 2026-12-16
---
# Agent Practice Intake

Tell the agent “collect requirements” and describe a new idea, a change, or something awkward on screen. Dictation into chat works as input. Read the agent's summary and correct any item before deciding what should become work.

## Install

From this checkout, register the plugin for every host CLI found on `PATH`:

```sh
./install.sh
```

`just install` runs that script and forwards its arguments. The script copies the plugin into `$XDG_DATA_HOME/agent-practices/agent-practice-intake/` (or `~/.local/share/agent-practices/agent-practice-intake/` when `XDG_DATA_HOME` is unset) and registers that copy.

```sh
./install.sh --host claude,codex
./install.sh --host all
./install.sh --dry-run
./install.sh --uninstall
```

`--host auto` is the default. It registers each of `claude`, `codex`, `grok`, and `agy` that is on `PATH`, and prints one skip line for each missing CLI. `--host all` requires all four. `--host none` skips registration. `--dry-run` prints the plan and leaves the machine unchanged. `--uninstall` removes this plugin's registrations for the selected hosts.

The installer does not create per-repo interview files. Add `docs/interviews/`, `docs/feature-requests/`, and `docs/context/intent-map.md` in the product repo when that work starts.

## Workflow & references

- [Intake feature map](docs/features/README.md)

- [Interview workflow](plugin/skills/collect-requirements/SKILL.md) · [Current interview and proposed request](docs/context/intent-map.md)
- [Backlog grooming](plugin/skills/groom-backlog/SKILL.md) · [Run an intake backlog with Agent Practice Ops](plugin/skills/run-intake-backlog/SKILL.md)
- [Feature request format](docs/feature-requests/README.md) · [Work graph fields and example](plugin/skills/collect-requirements/references/work-graph.md)
- [From owner feedback to delivered work](docs/process/intake-to-delivery.md)

## Intake CLI

Run the bundled CLI from this checkout with `uv`. From another project, use the absolute path to the wrapper in the Intake checkout or staged plugin.

```sh
uv run --no-project --with jsonschema --with pyyaml python plugin/scripts/intake-cli validate --repo . --allow-external
uv run --no-project --with jsonschema --with pyyaml python plugin/scripts/intake-cli ready --repo . --json
```

The CLI validates linked records, traces changes, reports readiness and open questions, scaffolds records, and previews backlog plans. See the [CLI and verification reference](docs/features/verify-records.md) for repo selection, optional filing dates in JSON, and examples for each command.

## Repository checks

Run `just check` or `just ci` for the full local gate. Both wait for host CPU capacity when `wait-for-cpu` is on `PATH`. GitHub CI runs the graph checker, graph and CLI tests, and stub installer tests on Ubuntu, macOS, and Windows Git Bash. See [repository verification](docs/features/verify-records.md).

Run `just clean` to remove local index, test, lint, coverage, and Python cache artifacts. Tracked files, Git metadata, and dispatch worktrees stay in place. Run `just docs` to rebuild and check the documentation index. `just` lists the other recipes.
