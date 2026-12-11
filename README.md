---
kind: process
status: active
last_verified: 2026-12-11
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

Run `just check` to verify a change. `just` lists the narrower checks.
