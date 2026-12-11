---
kind: process
status: active
last_verified: 2026-12-09
---
# Agent Practice Intake

Tell the agent “collect requirements” and describe a new idea, a change, or something awkward on screen. Dictation into chat works as input. Read the agent's summary and correct any item before deciding what should become work.

## Install

Install the plugin from a local checkout for your host:

- **Antigravity (`agy`):** `agy plugin install ./plugin`
- **Grok:** `grok plugin install ./plugin --trust`
- **Claude Code / Codex:** add the local checkout as a plugin source or copy `plugin/skills/*` into your skills directory.

## Workflow & references

- [Intake feature map](docs/features/README.md)

- [Interview workflow](plugin/skills/collect-requirements/SKILL.md) · [Current interview and proposed request](docs/context/intent-map.md)
- [Backlog grooming](plugin/skills/groom-backlog/SKILL.md) · [Run an intake backlog with Agent Practice Ops](plugin/skills/run-intake-backlog/SKILL.md)
- [Feature request format](docs/feature-requests/README.md) · [Work graph fields and example](plugin/skills/collect-requirements/references/work-graph.md)
- [From owner feedback to delivered work](docs/process/intake-to-delivery.md)

Run `just check` to verify a change. `just` lists the narrower checks.
