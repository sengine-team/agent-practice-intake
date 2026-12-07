---
kind: issue
status: active
last_verified: 2026-12-07
---
# Agent-reviewed major Immich upgrades with integration impact checks and Frontier escalation

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-07
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Medium - handles major and breaking Immich releases safely without blind upgrades
- **Requester / source:** Owner, intake interview
- **Read when:** designing or implementing the agent-driven review workflow for major or breaking Immich releases.
- **Search terms:** immich, major version, breaking change, agent review, opus, neon, sol, frontier, agent-quota, integrations
- **Relates to:** [Automated Immich upgrades interview](../interviews/2026-12-07-immich-auto-upgrade.md), [Automated Immich upgrades request](2026-12-07-immich-auto-upgrade.md)

## Summary

When a new Immich major version (or a breaking release blocked by the basement guardrails) is published, the owner wants an agent at the Opus, Neon, or Sol tier to review the upstream functionality and schema changes against every local integration in `immich-config`, escalate to a Frontier-tier model if the impact is complex or ambiguous, and prepare or apply the required integration changes.

## User Need / Problem

- **Who:** Owner maintaining `immich-config` and its integrations on `omarchy-basement`, `omarchy-main`, and `omarchy-legion-laptop`.
- **Current friction:** Reading multi-release changelogs and manually cross-checking Immich API, database schema, compose, and ML changes against local scripts (`bin/immich-upgrade` SQL queries, `backup/capture-trash.sh`, `mirror/`, `router/`, `compose/`, Legion CUDA worker, and Tailscale HTTPS) is tedious and easy to miss.
- **Desired outcome:** Whenever `omarchy-basement` blocks a major or breaking Immich release and raises `manual:immich-upgrade`, an Opus/Neon/Sol-tier agent on `omarchy-main` (selected through `agent-quota`) audits the release notes and upstream compose diff against all local integrations, escalates to Frontier when needed, makes the necessary repo adjustments on a tested branch, and surfaces a clear decision report through the rollout alert store.

## Proposed Behavior

1. When `immich-auto-upgrade` on `omarchy-basement` blocks a major or breaking release, it writes structured details (current version, target version, matched guardrail reasons, and release URLs) into `manual:immich-upgrade` on `http://100.91.221.97:8475/alerts`.
2. On `omarchy-main`, a review runner picks an Opus/Neon/Sol-tier model via `agent-quota pick --task immich-major-review` and inspects:
   - Full release notes and upstream `docker-compose.yml` diff between current and target versions.
   - Local integrations in `/mnt/work/projects/immich-config`: `compose/` (`server.cpu.reference.yml`, `server.guarded.yml`, `storage-layout.yml`, `ml-worker.gpu.yml`), `bin/immich-upgrade` count SQL and API checks, `backup/capture-trash.sh`, `mirror/`, `router/`, and `systemd/`.
3. If the changes involve non-trivial database migrations, breaking API redesigns, or uncertain integration impact, the review escalates to a Frontier-tier model for a second pass before proposing edits.
4. The agent creates an `upgrade/immich-<target>` branch with the pin bumps and any required integration updates, runs `bash checks/validate.sh`, writes a concise impact report, and updates the rollout alert with the verdict (`SAFE-NO-CHANGES`, `CHANGES-PREPARED`, or `ESCALATE-OWNER`) and exact next command.

## Acceptance Criteria

1. `immich:ac-major-review-audit` — Given a simulated major release with a schema column rename or compose DB image change, the review workflow identifies the affected `immich-config` files and writes a structured impact report.
2. `immich:ac-major-tier-selection` — The review runner selects an Opus/Neon/Sol-tier agent through `agent-quota` and records the chosen model plus any escalation trigger to Frontier.
3. `immich:ac-major-validated-edits` — Any integration or pin edits produced by the agent live on a branch and pass `bash checks/validate.sh` before reporting ready.
4. `immich:ac-major-alert-verdict` — The review posts its verdict, report path, and next action to the rollout alert store so it appears on `omarchy-main`.

## Non-goals

- Running LLM agents directly on `omarchy-basement` (agents and `agent-quota` live on `omarchy-main`).
- Silently migrating PostgreSQL major versions without an explicit verified dump and restore plan.

## Constraints / Compatibility

- Depends on `intake:req-immich-auto-upgrade` raising structured `manual:immich-upgrade` alerts when a major or breaking release is detected.
- Follows `agent-quota` task selection on `omarchy-main` and `immich-config`'s `bash checks/validate.sh` gate.

## Evidence / Examples

- [Automated Immich upgrades interview](../interviews/2026-12-07-immich-auto-upgrade.md), observation `intake:obs-immich-major-agent-review`.
- Owner quote (2026-12-07): "major versions, have agent (opus/neon/sol tier) reivew the functionality changes and if it affects my integrations, and escalate to frontier if needed, or make changes as needed".
- Precedent on `omarchy-main`: `knowledge-nightly-review` using `agent-quota pick --task knowledge-review` and `notification-agent/notification-agent-session`.

## Alternatives Considered

1. **Always require manual changelog reading** — Rejected by the owner in favor of Opus/Neon/Sol-tier automated review with Frontier escalation.

## Open Questions

- `intake:q-immich-major-review-autonomy` (`human_decides`): Should the review agent run automatically on `omarchy-main` and stop at a tested branch plus alert before deploying to `omarchy-basement`, auto-deploy live after passing tests, or launch only when the owner clicks the alert?

## Work graph

```yaml
- id: intake:req-immich-major-agent-review
  kind: request
  links:
    originates_from: [intake:obs-immich-major-agent-review]
    blocked_by:
      - target: intake:req-immich-auto-upgrade
        release_check: immich-auto-upgrade raises structured manual:immich-upgrade alerts for major or breaking releases on http://100.91.221.97:8475/alerts.
```

## Handoff Target

Once accepted by the owner, hand off to a wave-2 implementation plan covering `immich-config` review tooling and `agent-quota` / `update-rollout` wiring on `omarchy-main`.

## Resolution

_Proposed._ Waiting on owner answer to `intake:q-immich-major-review-autonomy` and acceptance of `intake:req-immich-auto-upgrade` and `intake:req-immich-major-agent-review`.
