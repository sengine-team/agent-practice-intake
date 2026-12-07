---
name: run-intake-backlog
description: Turn an authorized project backlog into a bounded unattended Agent Practice Runs plan and dispatch it.
---

# Run a project backlog

Use the project session in `route` / `plan` mode. Read `collect-requirements`' graph convention, `groom-backlog`, and the installed `declare-run` and `orchestrate-run` skills. Declare the requested duration once (`agent-runs start <duration> "<goal>"`). Record the run ID, source checkout, branch, and revision.

Read the project's actual graph and interview log. If no groomed backlog exists yet ("intake for intake"), either run `collect-requirements` interactively first or start the run with an initial `mode: intake` skeleton unit that grooms raw notes/ideas into `docs/intake/` before downstream `research`, `plan`, and `build` units run. Honor later owner answers. Show open human decisions one at a time; leave them answerable during the run. Proceed with independent authorized units. Investigate agent questions and respect assumption escalation conditions. A `Proposed` feature needs an owner acceptance decision before implementation; separately authorized investigation may proceed as a read-only `research` unit.

## Emit an ADR-0003-ready plan

1. **Declare `## Run policy`** so unattended refill does not stall once the initial batch merges:
   - `backlog_paths`: point at the project's intake/backlog graph (for example `docs/issues, docs/intake`).
   - `allow_proposed_research: yes` so `Proposed` items can be investigated without blocking on an owner reply.
   - `allow_proposed_up_to_rev`: set the owner's ceiling (for example `2` for reversible/module-local work, or `none` if only already-`Accepted` items may build).
   - `max_workers` and `hard_stops` as authorized by the owner.
2. **Build `## Units` with `tier`, `mode`, and `irreversibility` (`0..5`) columns:**
   - Map every unit ID to its graph IDs, governing criteria, module names, affected paths, dependencies, and an executable acceptance check. Keep manual acceptance open.
   - Use `mode`:
     - `build` for `Accepted` implementation units (default `tier: T2-build`; escalate to `T3` via `consult` first when `irreversibility >= 3` or after repeated stalls).
     - `research` (read-only, exempt from writable worker slots) for investigating `Proposed` features, spikes, or open technical questions.
     - `intake` (writes only under `docs/{intake,issues,requirements,backlog}/` and `.superpowers/`; denied product code, `docs/adr/`, and `git push`) for mid-run scope triage, grooming newly discovered `agent-runs need` notes, and folding in owner answers without mixing requirements work into `plan` or `build`.
     - `review` (read-only, cross-family) for pre-merge correctness and **parity & ripple** checks (docs, skills, UIs/clients, configs, installers).
   - Include downstream work authorized within this run if its prerequisites are known. Report ready, later, and parked items.
3. **Verify base & dispatch:**
   - Verify the worker base contains the intake revision and tool dependencies before dispatch (pass `--base <ref>` to `agent-runs integrate` if pinning to a specific intake commit).
   - Start the run in one command: `agent-runs start <duration> "<goal>" --plan <plan.md> --tick` (declares the run, binds this session to `route`, loads `## Run policy` + `## Units`, and dispatches the first batch).
   - Workers spawn into the project's dedicated `agent-runs:<project>` `herdr` workspace (`--kind claude|codex|grok|agy` or `[tiers]` in `config.toml`).
   - Use `agent-runs tick [id] --wake` (and the optional `systemd --user` timer) for deterministic T0 integration and slot refill, and `agent-runs consult record <unit> --verdict approve|block` for `irreversibility >= 3` or writable `policy-added` units.
   - When the owner is available during the run, follow **push via `route`, pull into specialists**: route all interrupts/questions through `route` one decision at a time, while letting the owner click directly into `intake` or `consult` panes for deeper discussion.
   - If branch base or module constraints cannot represent the work safely, use an authorized sequential single-session run in an isolated project worktree instead and report the reason. Do not declare a second run.

After each integration, inspect `agent-runs status`, evidence for release checks, incoming owner answers, and remaining time. Route newly discovered scope into an `intake` unit for grooming; additive plan updates within `## Run policy` auto-approve via `agent-runs units init <plan.md>`, while other plan changes follow Runs' owner approval flow. Report partial work and owner questions when the deadline arrives, eligible work runs out, or the run pauses. Keep commits local unless separately authorized.
