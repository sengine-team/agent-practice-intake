---
kind: issue
status: active
last_verified: 2026-12-07
---
# Automated Immich upgrades on omarchy-basement

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Accepted — handed off to implementation plan
- **Scope:** immich-config, machine-configuration-omarchy-main
- **Next step:** Implement Wave 1 (`immich-config:plans/08-automated-immich-upgrades.md`), then Wave 2 (`intake:req-immich-major-agent-review`).
- **Session:** -
- **Read when:** reviewing requirements, design choices, or open questions for automated Immich upgrades on `omarchy-basement`.
- **Search terms:** immich, automated upgrade, omarchy-basement, update-rollout, alerts, rollback

## Coverage

Automated Immich upgrades on `omarchy-basement` covering pre-upgrade backup and safety checks, breaking-change and major-version guardrails, image pull and pin update, health check and rollback on failure, and surfacing failures or manual-review alerts through the `update-rollout` alert store so they appear on `omarchy-main`.

## Wants

1. "set up automated Immich upgrades on omarchy-basement (currently pinned manually to v3.3.3 in compose/server.guarded.yml under immich-stack.service, while Jellyfin upgrades automatically via update-rollout)" — [Automated Immich upgrades on omarchy-basement](../feature-requests/2026-12-07-immich-auto-upgrade.md).
2. "handling pre-upgrade backup/safety checks, breaking-change / release-note / major-version guardrails, image pull & pin update, health check + rollback on failure" — same request; reuses existing `/mnt/work/projects/immich-config/bin/immich-upgrade` for backup, restore test, `chattr +C` copy, offsite restic check, and post-upgrade verification.
3. "surfacing failures/manual-review alerts through the existing rollout alert store on basement so they pop up on omarchy-main" — same request; posts to `http://100.91.221.97:8475/alerts` on `omarchy-basement` so `update-rollout-notify.service` surfaces alerts on `omarchy-main`.
4. "non breaking, yes apply. major versions, have agent (opus/neon/sol tier) reivew the functionality changes and if it affects my integrations, and escalate to frontier if needed, or make changes as needed" — settles `intake:q-immich-version-scope` for non-breaking upgrades and adds [Agent-reviewed major Immich upgrades](../feature-requests/2026-12-07-immich-major-agent-review.md).
5. "ok thats fine daily." — overrides `intake:q-immich-schedule` to daily at `01:00`.
6. "i want alternaitve A for majors, if agent has updated everything and it's good, we can upgrade and just notify me on main that you did it" — settles `intake:q-immich-major-review-autonomy` to end-to-end automated major upgrades after passing agent review + validation, with a completion notice on `omarchy-main`.
7. "yes, recommended" — answers `intake:q-immich-rollback-policy` (auto-rollback when unblocked + open `hold:immich-upgrade`) and accepts both `intake:req-immich-auto-upgrade` and `intake:req-immich-major-agent-review`.

## Open questions

### Needs owner decision (`human_decides`)

None — all `human_decides` questions are answered.

### Answered questions

- `intake:q-immich-version-scope` (answered by human, 2026-12-07): Auto-apply non-breaking same-major minor and patch releases (`v3.x.y`) after soak and guardrails; route major versions to Opus/Neon/Sol-tier agent review with Frontier escalation (`intake:req-immich-major-agent-review`).
- `intake:q-immich-schedule` (overridden and answered by human, 2026-12-07; previously assumed weekly Wednesday 01:00): Run **daily at 01:00** on `omarchy-basement`.
- `intake:q-immich-major-review-autonomy` (answered by human, 2026-12-07): **Alternative A** — after the Opus/Neon/Sol review agent (escalating to Frontier if needed) updates integrations and all checks pass, ship and run `immich-upgrade` on `omarchy-basement` automatically, then notify on `omarchy-main` that it succeeded and what changed.
- `intake:q-immich-rollback-policy` (answered by human, 2026-12-07): Automatically run `immich-upgrade rollback` plus `--confirm` when unblocked on step-10 or real step-11 failure, and open `hold:immich-upgrade` so the next timer tick does not loop.

### Reversible assumptions (`assume_pending_override`)

- `intake:q-immich-pin-drift-notice`: Stage releases locally from `/opt/immich-config` on `omarchy-basement` and raise a `notice:immich-upgraded` alert on success reminding the owner to sync git pins in `immich-config` and the optional Legion CUDA worker image.
- `intake:q-immich-cleanup-policy`: Keep `immich-upgrade cleanup` manual by default, and add an `immich-upgrade` routing case to `update-rollout/libexec/alert-agent` in `machine-configuration-omarchy-main`.

## Work graph

```yaml
- id: intake:obs-immich-auto-upgrade
  kind: observation
  links: {}
- id: intake:obs-immich-major-agent-review
  kind: observation
  links: {}
- id: intake:q-immich-version-scope
  kind: question
  question:
    prompt: Should automated Immich upgrades apply non-breaking same-major minor and patch releases (v3.x.y) after a 72-hour soak, or patch releases (v3.3.x) only?
    route: human_decides
    status: answered
    affects: [intake:req-immich-auto-upgrade, intake:req-immich-major-agent-review]
    answer: Auto-apply non-breaking same-major minor and patch releases; send major versions to Opus/Neon/Sol-tier agent review (with Frontier escalation) to check integrations and make changes as needed.
    answered_by: human
    evidence: 'Owner chat reply 2026-12-07: "non breaking, yes apply. major versions, have agent (opus/neon/sol tier) reivew the functionality changes and if it affects my integrations, and escalate to frontier if needed, or make changes as needed"'
  links:
    originates_from: [intake:obs-immich-auto-upgrade, intake:obs-immich-major-agent-review]
- id: intake:q-immich-rollback-policy
  kind: question
  question:
    prompt: When a post-start health or verification check fails (step 10 or non-schema step 11), should automation run rollback --confirm automatically when unblocked and open hold:immich-upgrade, or stop for manual rollback?
    route: human_decides
    status: answered
    affects: [intake:req-immich-auto-upgrade]
    answer: Automatically run immich-upgrade rollback and --confirm when unblocked, and open hold:immich-upgrade so Immich stays online overnight without retry loops.
    answered_by: human
    evidence: 'Owner chat reply 2026-12-07: "yes, recommended"'
  links:
    originates_from: [intake:obs-immich-auto-upgrade]
- id: intake:q-immich-major-review-autonomy
  kind: question
  question:
    prompt: Should the major-version review agent run automatically on omarchy-main and stop at a tested branch plus alert before live basement deploy, auto-deploy live, or launch only when the owner clicks the alert?
    route: human_decides
    status: answered
    affects: [intake:req-immich-major-agent-review]
    answer: Alternative A — run automatically on omarchy-main; once the agent updates integrations and checks pass (with Frontier escalation if needed), ship and upgrade on omarchy-basement automatically and notify on omarchy-main.
    answered_by: human
    evidence: 'Owner chat reply 2026-12-07: "i want alternaitve A for majors, if agent has updated everything and it''s good, we can upgrade and just notify me on main that you did it"'
  links:
    originates_from: [intake:obs-immich-major-agent-review]
- id: intake:q-immich-schedule
  kind: question
  question:
    prompt: When should the automated Immich upgrade timer run on omarchy-basement?
    route: assume_pending_override
    status: answered
    affects: [intake:req-immich-auto-upgrade]
    assumption: Weekly on Wednesday at 01:00 local time, clear of the 02:00 dump, 03:30 photo backups, 04:30 update-rollout window, and Sunday maintenance.
    escalate_when: Owner prefers a daily check or a different maintenance window.
    answer: Daily at 01:00 local time on omarchy-basement (keeping the 72-hour release soak).
    answered_by: human
    evidence: 'Owner chat reply 2026-12-07: "ok thats fine daily."'
  links:
    originates_from: [intake:obs-immich-auto-upgrade]
- id: intake:q-immich-pin-drift-notice
  kind: question
  question:
    prompt: Should a passing unattended upgrade raise a notice:immich-upgraded alert reminding the owner to sync git pins in immich-config and the Legion CUDA ML worker?
    route: assume_pending_override
    status: open
    affects: [intake:req-immich-auto-upgrade]
    assumption: Raise notice:immich-upgraded after each successful unattended upgrade so git pins and the optional Legion CUDA tag stay visible without blocking upgrades.
    escalate_when: Owner wants zero notifications on successful upgrades or wants automatic git commits.
  links:
    originates_from: [intake:obs-immich-auto-upgrade]
- id: intake:q-immich-cleanup-policy
  kind: question
  question:
    prompt: Should 14-day immich-upgrade cleanup stay manual and should alert-agent add an immich-upgrade routing case?
    route: assume_pending_override
    status: open
    affects: [intake:req-immich-auto-upgrade]
    assumption: Keep immich-upgrade cleanup manual by default and add an immich-upgrade case to update-rollout/libexec/alert-agent.
    escalate_when: Owner wants automatic 14-day cleanup or prefers not to touch machine-configuration-omarchy-main.
  links:
    originates_from: [intake:obs-immich-auto-upgrade]
```

## Related interviews

None yet.

## Log

- 2026-12-07 — Captured owner request to automate Immich upgrades on `omarchy-basement` with backup/safety checks, breaking-change guardrails, rollback, and `update-rollout` alert integration. Inspected `immich-config` (`bin/immich-upgrade`, `compose/server.guarded.yml`, `plans/07-scripted-immich-upgrade.md`) and `machine-configuration-omarchy-main/update-rollout` (`rollout_store.py`, `notifier.py`, `alert-agent`). Filed Proposed request `intake:req-immich-auto-upgrade` with two `human_decides` questions and three `assume_pending_override` assumptions.
- 2026-12-07 — Owner answered `intake:q-immich-version-scope`: apply non-breaking releases automatically, and route major versions to Opus/Neon/Sol-tier agent review to check integration impact, escalate to Frontier if needed, or make changes as needed. Groomed backlog: updated `intake:req-immich-auto-upgrade` for non-breaking auto-apply, filed separate Proposed request `intake:req-immich-major-agent-review`, and opened `intake:q-immich-major-review-autonomy`.
- 2026-12-07 — Owner overrode `intake:q-immich-schedule` from weekly Wednesday 01:00 to daily 01:00, and answered `intake:q-immich-major-review-autonomy` with Alternative A (auto-deploy major upgrades after passing agent review + validation, then notify on `omarchy-main`). `intake:q-immich-rollback-policy` remains open.
