---
kind: issue
status: active
last_verified: 2026-12-07
---
# Automated Jellyfin upgrades on omarchy-basement

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Accepted — handed off to implementation plan
- **Scope:** jellyfin-config, machine-configuration-omarchy-basement, machine-configuration-omarchy-main
- **Next step:** Implement Wave 1 (`jellyfin-config:docs/plans/automated-jellyfin-upgrades.md`), then Wave 2 (`intake:req-jellyfin-major-agent-review`).
- **Session:** -
- **Read when:** reviewing requirements, design choices, or open questions for automated Jellyfin upgrades on `omarchy-basement`.
- **Search terms:** jellyfin, automated upgrade, omarchy-basement, pacman, IgnorePkg, update-rollout, alerts, rollback

## Coverage

Structured, safe automated Jellyfin upgrades on `omarchy-basement` modeled on the Immich upgrade workflow (`immich-config`), adapted for Jellyfin's native Arch Linux `pacman` packages (`jellyfin-server`, `jellyfin-web`, `jellyfin-ffmpeg`). Covers decoupling Jellyfin from unguarded `update-rollout` upgrades, pre-upgrade state backup and package-cache preservation, breaking-change and major-version guardrails with soak, health verification, automatic rollback and hold on failure, Wave 2 Opus/Neon/Sol-tier agent review with Frontier escalation, and rollout alerts surfacing on `omarchy-main`.

## Wants

1. "a structured, safe automated Jellyfin upgrade workflow on omarchy-basement modeled on what was just built for Immich in /mnt/work/projects/immich-config" — [Automated Jellyfin upgrades on omarchy-basement](../feature-requests/2026-12-07-jellyfin-auto-upgrade.md).
2. "pre-upgrade backup/safety checks, breaking-change/major-version guardrails, daily non-breaking upgrades with soak, health check + automatic rollback + hold on failure" — same request; reuses `/usr/local/libexec/jellyfin-state-backup` (`backup/jellyfin-state-backup.sh`) for verified pre-upgrade state archives and preserves pre-upgrade `.pkg.tar.zst` packages for deterministic rollback.
3. "Wave 2 Opus/Neon/Sol-tier agent review with Frontier escalation for major/breaking releases" — [Agent-reviewed major Jellyfin upgrades](../feature-requests/2026-12-07-jellyfin-major-agent-review.md).
4. "rollout alerts surfacing on omarchy-main" — both requests; posts `hold:jellyfin-upgrade`, `manual:jellyfin-upgrade`, `failure:jellyfin-upgrade`, and `notice:jellyfin-upgraded` to `http://100.91.221.97:8475/alerts` and adds a `jellyfin-upgrade` routing case to `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent`.

## Open questions

### Needs owner decision (`human_decides`)

None — all `human_decides` questions are answered.

### Answered questions

- `intake:q-jellyfin-ignorepkg-scope` (answered by human, 2026-12-07): Ignore `jellyfin-server` and `jellyfin-web` only in `/etc/pacman.conf` on `omarchy-basement`, letting `jellyfin-ffmpeg` stay in lockstep with Arch VAAPI/system libraries unless a `jellyfin-server` dependency bumps.
- `intake:q-jellyfin-rollback-policy` (answered by human, 2026-12-07): Automatically downgrade the Jellyfin packages from the protected `.pkg.tar.zst` cache and restore `/var/lib/jellyfin` and `/etc/jellyfin` from the pre-upgrade archive on post-start failure, preserving the failed state for diagnosis and opening `hold:jellyfin-upgrade` plus `failure:jellyfin-upgrade`.
- `intake:q-jellyfin-major-review-autonomy` (answered by human, 2026-12-07): **Alternative A** — automatically deploy to `omarchy-basement` once Wave 2 agent review (with Frontier escalation if needed) returns `VERDICT: READY` and `make check` passes, then post `notice:jellyfin-upgraded` on `omarchy-main`.

### Reversible assumptions (`assume_pending_override`)

- `intake:q-jellyfin-schedule`: Run daily at `02:30` local time on `omarchy-basement` with a 72-hour upstream release soak (allowing same-upstream Arch `pkgrel` rebuilds after `update-rollout`'s 20-hour mirror pin), clear of `00:00` config export, `01:00` `immich-auto-upgrade`, `02:00` Immich dump, `03:15` `jellyfin-state-backup`, `04:30` `update-rollout`, and `05:30` restic `jellyfin-backup`.
- `intake:q-jellyfin-alert-agent`: Post `notice:jellyfin-upgraded` on successful upgrades and add a `manual:jellyfin-upgrade | failure:jellyfin-upgrade | notice:jellyfin-upgraded` routing case to `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent`.
- `intake:q-jellyfin-plugin-audit`: Check `/etc/jellyfin/system.xml` (`EnableLegacyAuthorization=false`), server identity `304716ee557c482da67f18ef716ecbc7`, and media-tree permissions in Wave 1 verification, and audit installed plugins (such as Intro Skipper) and client transcode notes in Wave 2 review, without automating third-party plugin updates.

## Work graph

```yaml
- id: intake:obs-jellyfin-auto-upgrade
  kind: observation
  links: {}
- id: intake:obs-jellyfin-major-agent-review
  kind: observation
  links: {}
- id: intake:q-jellyfin-ignorepkg-scope
  kind: question
  question:
    prompt: Should /etc/pacman.conf on omarchy-basement add IgnorePkg for jellyfin-server and jellyfin-web only, or also include jellyfin-ffmpeg?
    route: human_decides
    status: answered
    affects: [intake:req-jellyfin-auto-upgrade]
    answer: Ignore jellyfin-server and jellyfin-web only, letting jellyfin-ffmpeg stay in lockstep with Arch VAAPI/system libraries unless a server dep bumps.
    answered_by: human
    evidence: 'Owner multiple-choice selection 2026-12-07: "(Recommended) Ignore jellyfin-server and jellyfin-web only — lets jellyfin-ffmpeg stay in lockstep with Arch VAAPI/system libraries unless a server dep bumps"'
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
- id: intake:q-jellyfin-rollback-policy
  kind: question
  question:
    prompt: On post-start health or verification failure, should jellyfin-auto-upgrade automatically downgrade the Jellyfin packages and restore /var/lib/jellyfin and /etc/jellyfin from the pre-upgrade archive (saving failed state and opening hold:jellyfin-upgrade), or stop for manual restore?
    route: human_decides
    status: answered
    affects: [intake:req-jellyfin-auto-upgrade]
    answer: Auto-rollback packages plus /var/lib/jellyfin and /etc/jellyfin from the pre-upgrade archive, preserve failed state for diagnosis, and open hold:jellyfin-upgrade and failure:jellyfin-upgrade.
    answered_by: human
    evidence: 'Owner multiple-choice selection 2026-12-07: "(Recommended) Auto-rollback packages + /var/lib/jellyfin & /etc/jellyfin from the pre-upgrade archive, preserve failed state for diagnosis, and open hold:jellyfin-upgrade + failure:jellyfin-upgrade"'
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
- id: intake:q-jellyfin-major-review-autonomy
  kind: question
  question:
    prompt: When Wave 2 agent review (Opus/Neon/Sol tier, escalating to Frontier if needed) passes all checks for a major or breaking Jellyfin release, should it auto-deploy on omarchy-basement and notify on omarchy-main (Immich Alternative A) or stop for owner approval first?
    route: human_decides
    status: answered
    affects: [intake:req-jellyfin-major-agent-review]
    answer: Alternative A — auto-deploy to omarchy-basement once checks pass and post notice:jellyfin-upgraded on omarchy-main.
    answered_by: human
    evidence: 'Owner multiple-choice selection 2026-12-07: "(Recommended) Alternative A — auto-deploy to omarchy-basement once checks pass and post notice:jellyfin-upgraded on omarchy-main (matches Immich)"'
  links:
    originates_from: [intake:obs-jellyfin-major-agent-review]
- id: intake:q-jellyfin-schedule
  kind: question
  question:
    prompt: When should jellyfin-auto-upgrade.timer run on omarchy-basement and how should soak apply to Arch pkgrel rebuilds?
    route: assume_pending_override
    status: open
    affects: [intake:req-jellyfin-auto-upgrade]
    assumption: Daily at 02:30 local time on omarchy-basement with a 72-hour upstream GitHub release soak; same-upstream Arch pkgrel rebuilds apply after update-rollout's 20-hour mirror pin.
    escalate_when: Owner prefers a post-rollout time (e.g. 07:00) or wants a different soak window.
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
- id: intake:q-jellyfin-alert-agent
  kind: question
  question:
    prompt: Should successful upgrades post notice:jellyfin-upgraded and should update-rollout/libexec/alert-agent gain a jellyfin-upgrade routing case?
    route: assume_pending_override
    status: open
    affects: [intake:req-jellyfin-auto-upgrade, intake:req-jellyfin-major-agent-review]
    assumption: Post notice:jellyfin-upgraded on success and add manual/failure/notice jellyfin-upgrade handling to machine-configuration-omarchy-main:update-rollout/libexec/alert-agent.
    escalate_when: Owner wants silent successes or prefers not to touch machine-configuration-omarchy-main.
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade, intake:obs-jellyfin-major-agent-review]
- id: intake:q-jellyfin-plugin-audit
  kind: question
  question:
    prompt: Should Wave 1 and Wave 2 verify system.xml and audit installed plugins without auto-updating third-party plugins?
    route: assume_pending_override
    status: open
    affects: [intake:req-jellyfin-auto-upgrade, intake:req-jellyfin-major-agent-review]
    assumption: Verify EnableLegacyAuthorization=false, server ID, and media permissions in Wave 1, and audit installed plugins (e.g. Intro Skipper) in Wave 2 without auto-updating plugins.
    escalate_when: Owner wants automated plugin updates or wants plugin checks excluded.
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade, intake:obs-jellyfin-major-agent-review]
```

## Related interviews

- [Automated Immich upgrades on omarchy-basement](2026-12-07-immich-auto-upgrade.md)

## Log

- 2026-12-07 — Captured owner request for a structured, safe automated Jellyfin upgrade workflow on `omarchy-basement` modeled on `immich-config`'s Wave 1 (`bin/immich-auto-upgrade`) and Wave 2 (`tools/upgrade/major-review`). Inspected `jellyfin-config`, `machine-configuration-omarchy-main/update-rollout`, and live read-only state on `omarchy-basement` (`jellyfin-server 12.4-1`, `jellyfin-web 12.4-1`, `jellyfin-ffmpeg 1:8.1.3p2-3`, no `IgnorePkg` configured, upgraded 2026-12-07 05:50 during `update-rollout`). Filed Proposed requests `intake:req-jellyfin-auto-upgrade` and `intake:req-jellyfin-major-agent-review` with three `human_decides` questions and three `assume_pending_override` assumptions.
- 2026-12-07 — Owner answered all three `human_decides` questions via multiple choice (`IgnorePkg` for `jellyfin-server jellyfin-web` only; auto-rollback packages + state archive + `hold:jellyfin-upgrade`; Alternative A auto-deploy for Wave 2) and accepted both `intake:req-jellyfin-auto-upgrade` and `intake:req-jellyfin-major-agent-review` for planning in `jellyfin-config:docs/plans/automated-jellyfin-upgrades.md`.
