---
kind: issue
status: active
last_verified: 2026-12-07
---
# Automate Immich upgrades on omarchy-basement with guardrails, rollback, and rollout alerts

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-07
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Medium - removes manual toil while protecting the photo library
- **Requester / source:** Owner, intake interview
- **Read when:** evaluating, triaging, designing, or implementing automated Immich upgrades on `omarchy-basement`.
- **Search terms:** immich, automated upgrade, omarchy-basement, immich-upgrade, update-rollout, alerts, rollback
- **Relates to:** [Automated Immich upgrades interview](../interviews/2026-12-07-immich-auto-upgrade.md)

## Summary

Immich on `omarchy-basement` is currently pinned manually to `v3.3.3` in `compose/server.guarded.yml` under `immich-stack.service`, even though a tested upgrade script (`bin/immich-upgrade`) is already installed on the basement and Jellyfin upgrades automatically through `update-rollout`. The owner wants an automated, safe Immich upgrade workflow on `omarchy-basement` that applies eligible releases with full pre-upgrade backup and verification, blocks risky releases for manual review, rolls back cleanly on failure, and surfaces alerts on `omarchy-main` through the existing `update-rollout` alert store.

## User Need / Problem

- **Who:** Owner operating `omarchy-basement` and monitoring alerts on `omarchy-main`.
- **Current friction:** Every Immich upgrade requires manually checking releases, running `tools/upgrade/prepare` and `tools/upgrade/ship` on `omarchy-main`, and starting `immich-upgrade@<version>.service` on `omarchy-basement`. There is no scheduled check, no automated guardrail filter, and no desktop alert on `omarchy-main` when an upgrade needs manual review or fails.
- **Desired outcome:** Safe Immich releases upgrade unattended on `omarchy-basement` using the existing backed-up `immich-upgrade` engine, risky or major releases stop and pop up a `manual:immich-upgrade` alert on `omarchy-main`, and any failure recovers cleanly and pops up an actionable alert on `omarchy-main`.

## Proposed Behavior

Add a root-owned supervisor script (`bin/immich-auto-upgrade`) and systemd timer (`immich-auto-upgrade.timer` / `immich-auto-upgrade.service`) in `immich-config` that wraps the existing `bin/immich-upgrade`:

1. Check the lock, confirm `immich-stack.service` is active, and skip if `hold:immich-upgrade` is open in `http://100.91.221.97:8475/alerts`.
2. Discover published, non-draft, non-prerelease `vX.Y.Z` GitHub releases for `immich-app/immich` newer than the running version and at least 72 hours old.
3. Inspect every intermediate release between current and target for major-version jumps, breaking-change/migration/database markers in release notes, and changes to upstream `docker-compose.yml` (`database`/`redis` image tags or required env keys). If any guardrail trips, raise `manual:immich-upgrade` on the rollout store and stop.
4. Stage a root-owned release copy from `/opt/immich-config` with only the server and CPU ML tags in `compose/server.guarded.yml` updated, validate with `docker compose config --quiet`, and invoke `immich-upgrade run <target>`.
5. On failure in steps 1–9, rely on `immich-upgrade`'s built-in restore of the old stack and raise `failure:immich-upgrade`. On step-11 exit 3 (schema query mismatch), leave the healthy new version running and open `hold:immich-upgrade` plus `manual:immich-upgrade`. On step-10 or real step-11 failure, follow the owner's rollback choice (`intake:q-immich-rollback-policy`) and open `hold:immich-upgrade` plus `failure:immich-upgrade`.
6. Optionally add an `immich-upgrade` routing case to `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent` so left-clicking an Immich alert on `omarchy-main` opens a Herdr tab with Immich diagnostic guidance.

## Acceptance Criteria

1. `immich:ac-guardrails` — A major-version bump, breaking-change release note, or upstream PostgreSQL/Valkey compose change blocks the upgrade, leaves `immich-stack.service` untouched, and raises `manual:immich-upgrade` on `http://100.91.221.97:8475/alerts`.
2. `immich:ac-soak` — A release published less than 72 hours ago is skipped without modifying the stack or raising an error alert.
3. `immich:ac-safe-upgrade` — An eligible release runs through `immich-upgrade` (mount guard, `pg_dumpall` + scratch restore, `chattr +C` DB copy, offsite restic verification, health wait, and count + API checks) and ends with the target version healthy and photo backup timers running.
4. `immich:ac-failure-and-hold` — A simulated failure raises `failure:immich-upgrade` (and `hold:immich-upgrade` for post-start failures) on the rollout store so `update-rollout-notify.service` displays it on `omarchy-main`, and subsequent timer ticks do not retry while the hold is open.
5. `immich:ac-repo-checks` — All repository checks in `immich-config` (`bash checks/validate.sh`, `agent-practice-docs check --strict`, `agent-practice-sprawl check --no-update --strict`) pass with isolated tests covering guardrails, staging, rollback, and alert posting without touching live containers.

## Non-goals

- Automatically upgrading across major Immich versions (`v3.x` to `v4.0.0`) or automatically migrating PostgreSQL/Valkey major versions.
- Automatically pushing git commits from `omarchy-basement` back to `omarchy-main` or remotely upgrading the optional CUDA worker on `omarchy-legion-laptop`.
- Replacing `bin/immich-upgrade` with a new backup or restore implementation.

## Constraints / Compatibility

- Must preserve manual `tools/upgrade/prepare`, `tools/upgrade/ship`, and `immich-upgrade@<version>.service` workflows.
- Must respect `immich-stack.service` safety rules: `restart: 'no'`, `create_host_path: false`, `check-photo-mount.sh`, and `chattr +C` on PostgreSQL data copies.
- Must not deploy live to `omarchy-basement` or run root commands until the owner approves the plan and choices.
- Cross-repo scope: primary implementation in `immich-config` (wave 1); optional `alert-agent` routing case in `machine-configuration-omarchy-main` (wave 2).

## Evidence / Examples

- [Automated Immich upgrades interview](../interviews/2026-12-07-immich-auto-upgrade.md)
- Existing upgrade engine: `/mnt/work/projects/immich-config/bin/immich-upgrade` and `/mnt/work/projects/immich-config/plans/07-scripted-immich-upgrade.md`
- Existing alert store and desktop notifier: `/mnt/work/projects/machine-configuration-omarchy-main/update-rollout/store/rollout_store.py` and `/mnt/work/projects/machine-configuration-omarchy-main/update-rollout/rollout/notifier.py`

## Alternatives Considered

1. **Watchtower / moving `:release` tag** — Rejected because Immich explicitly warns against unpinned `:release` tags and Watchtower has no pre-upgrade `pg_dumpall` restore test, `chattr +C` DB copy, or library count verification.
2. **SSH push from `omarchy-main` on a timer** — Rejected because `omarchy-basement` already runs `immich-upgrade` and `rollout-store.service` locally, and unattended upgrades should not depend on `omarchy-main` being awake or holding an unlocked SSH key.

## Open Questions

- `intake:q-immich-version-scope` (**answered 2026-12-07**): Auto-apply non-breaking same-major minor and patch releases (`v3.x.y`) after soak and guardrails; major versions route to [Agent-reviewed major Immich upgrades](2026-12-07-immich-major-agent-review.md).
- `intake:q-immich-rollback-policy` (`human_decides`): Auto-rollback (`rollback` + `--confirm`) when unblocked on step 10/11 failure, or stop and wait for manual rollback?
- `intake:q-immich-schedule` (**answered 2026-12-07**): Daily at `01:00` on `omarchy-basement` (with 72-hour release soak).
- `intake:q-immich-pin-drift-notice` (`assume_pending_override`): Raise `notice:immich-upgraded` on success.
- `intake:q-immich-cleanup-policy` (`assume_pending_override`): Keep 14-day cleanup manual; add `immich-upgrade` case to `alert-agent`.

## Work graph

```yaml
- id: intake:req-immich-auto-upgrade
  kind: request
  links:
    originates_from: [intake:obs-immich-auto-upgrade]
```

## Handoff Target

Once accepted by the owner, hand off to an implementation plan in `immich-config:plans/` (with Complexity budget and Library search sections per `agent-practice-sprawl`, and verification handoff per `agent-practice-builds`), plus an optional small follow-up patch in `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent`.

## Resolution

_Proposed._ Waiting on owner answers to `intake:q-immich-version-scope` and `intake:q-immich-rollback-policy`, and owner acceptance before creating the implementation plan or deploying to `omarchy-basement`.
