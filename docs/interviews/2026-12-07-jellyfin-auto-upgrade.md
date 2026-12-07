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
- **Interview state:** Proposed — awaiting owner decisions on Jellyfin-specific choices
- **Scope:** jellyfin-config, machine-configuration-omarchy-basement, machine-configuration-omarchy-main
- **Next step:** Owner reviews the intake readback and settles `intake:q-jellyfin-ignorepkg-scope`, `intake:q-jellyfin-rollback-policy`, and `intake:q-jellyfin-major-review-autonomy`, then accepts `intake:req-jellyfin-auto-upgrade` and `intake:req-jellyfin-major-agent-review` for planning.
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

- `intake:q-jellyfin-ignorepkg-scope`: Today `update-rollout` (`pacman -Syu` at `04:30`) upgrades `jellyfin-server`, `jellyfin-web`, and `jellyfin-ffmpeg` directly with no Jellyfin-specific guardrails (it upgraded `12.2-1` to `12.4-1` on 2026-12-07 at `05:50`). Should `/etc/pacman.conf` on `omarchy-basement` set `IgnorePkg = jellyfin-server jellyfin-web` (leaving `jellyfin-ffmpeg` to upgrade with Arch's system VAAPI/ffmpeg libraries) or also include `jellyfin-ffmpeg` in `IgnorePkg`?
- `intake:q-jellyfin-rollback-policy`: On post-start health or verification failure, should `jellyfin-auto-upgrade` automatically downgrade `jellyfin-server` and `jellyfin-web` from preserved `.pkg.tar.zst` packages AND restore `/var/lib/jellyfin` + `/etc/jellyfin` from the pre-upgrade verified archive (saving the failed state for diagnosis and opening `hold:jellyfin-upgrade` + `failure:jellyfin-upgrade`), or stop for manual restore? Note: on 2026-10-16 the owner declined a live DB replacement *rehearsal*, so automatic live DB+package rollback on an actual failed upgrade needs explicit confirmation.
- `intake:q-jellyfin-major-review-autonomy`: For Wave 2 major or breaking Jellyfin releases reviewed by the Opus/Neon/Sol-tier agent on `omarchy-main` (with Frontier escalation if needed), should it automatically trigger the guarded basement upgrade when checks pass and post `notice:jellyfin-upgraded` on `omarchy-main` (matching Immich Alternative A), or stop at a tested branch + impact report and wait for owner confirmation?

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
    status: open
    affects: [intake:req-jellyfin-auto-upgrade]
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
- id: intake:q-jellyfin-rollback-policy
  kind: question
  question:
    prompt: On post-start health or verification failure, should jellyfin-auto-upgrade automatically downgrade the Jellyfin packages and restore /var/lib/jellyfin and /etc/jellyfin from the pre-upgrade archive (saving failed state and opening hold:jellyfin-upgrade), or stop for manual restore?
    route: human_decides
    status: open
    affects: [intake:req-jellyfin-auto-upgrade]
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
- id: intake:q-jellyfin-major-review-autonomy
  kind: question
  question:
    prompt: When Wave 2 agent review (Opus/Neon/Sol tier, escalating to Frontier if needed) passes all checks for a major or breaking Jellyfin release, should it auto-deploy on omarchy-basement and notify on omarchy-main (Immich Alternative A) or stop for owner approval first?
    route: human_decides
    status: open
    affects: [intake:req-jellyfin-major-agent-review]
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
