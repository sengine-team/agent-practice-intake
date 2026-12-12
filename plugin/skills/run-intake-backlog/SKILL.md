---
name: run-intake-backlog
description: Turn an authorized project backlog into a bounded unattended Agent Practice Ops plan and dispatch it.
---

# Run a project backlog

Use the project session in `route` / `plan` mode. Read `collect-requirements`' graph convention, `groom-backlog`, and the installed `declare-run` and `orchestrate-run` skills. Declare the requested duration once (`agent-ops start <duration> "<goal>"`) and record run ID, checkout, branch, and revision.

Use the bundled deterministic CLI (`CLI="uv run --no-project --with jsonschema --with pyyaml python ../../scripts/intake-cli"`, or `python scripts/check_work_graphs.py` from the Intake repo) instead of manually parsing work graphs and hand-building `## Units` tables:

1. **Inspect graph state deterministically:**
   - Run `$CLI validate --repo <dir>` (or `--family`) to verify zero schema errors, duplicate IDs, dangling links, or cycles.
   - Run `$CLI ready --repo <dir>` and `$CLI questions --repo <dir>` to classify ready, blocked, and `Proposed` work plus open `human_decides`, `assume_pending_override`, and `agent_investigates` items. Show open human decisions one at a time and leave them answerable during the run. A `Proposed` feature needs an owner acceptance decision before `build`; separately authorized investigation may proceed as read-only `research`.
2. **Compile an ADR-0003-ready plan (`## Run policy` + `## Units`):**
   - Run `$CLI compile-plan --repo <dir> --title "<goal>" --backlog-paths "docs/feature-requests, docs/interviews" --max-workers <N> --allow-proposed-up-to-rev <none|0..5> --default-check "<cmd>" --out <plan.md>` (add `--include-intake-skeleton` when no groomed backlog exists yet for "intake for intake", `--no-proposed-research` to park `Proposed` items, and `--module-map` / `--check-map` / `--rev-map` / `--only` for per-node overrides).
   - The compiler deterministically emits `## Run policy` (`backlog_paths`, `allow_proposed_research`, `allow_proposed_up_to_rev`, `max_workers`, `hard_stops`), a topologically sorted 9-column `## Units` table (`id | title | modules | depends_on | skeleton | check | tier | mode | irreversibility`), `## Unit mapping` (graph IDs, governing criteria, acceptance checks), `## Parked and blocked`, and `## Open questions`.
   - Review the compiled plan and refine `modules`, `check`, `tier`, `mode` (`build` for `Accepted`, `research` for `Proposed`/investigations, `intake` for backlog grooming, `review` for pre-merge parity checks), and `irreversibility` (`0..5`; escalate `>= 3` via `consult`). Keep manual acceptance open.
3. **Verify base & dispatch:**
   - Verify the worker base contains the intake revision and tool dependencies before dispatch (pass `--base <ref>` to `agent-ops integrate` if pinning to an intake commit).
   - Start the run in one command: `agent-ops start <duration> "<goal>" --plan <plan.md> --tick` (declares the run, binds this session to `route`, loads `## Run policy` + `## Units`, and dispatches the first batch into the project's `agent-ops:<project>` `herdr` workspace).
   - Use `agent-ops tick [id] --wake` for deterministic T0 integration and slot refill, and `agent-ops consult record <unit> --verdict approve|block` for `irreversibility >= 3` or writable `policy-added` units. When the owner is available, follow **push via `route`, pull into specialists**.
   - If branch base or module constraints cannot represent the work safely, use an authorized sequential single-session run in an isolated worktree instead and report the reason. Do not declare a second run.

After each integration, inspect `agent-ops status`, release-check evidence, incoming owner answers, and remaining time. Route newly discovered scope into an `intake` unit for grooming (`$CLI scaffold ...` + `$CLI compile-plan ...`); additive plan updates within `## Run policy` auto-approve via `agent-ops units init <plan.md>`, while other plan changes follow agent-ops' owner approval flow. Report partial work and owner questions when the deadline arrives, eligible work runs out, or the run pauses. Keep commits local unless separately authorized.
