---
kind: issue
status: active
last_verified: 2026-12-07
---
# Automate Jellyfin upgrades on omarchy-basement with guardrails, rollback, and rollout alerts

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-07
- **Request type:** Feature request
- **Request state:** Accepted
- **Priority:** Medium - protects Jellyfin state and playback from unguarded OS package upgrades
- **Requester / source:** Owner, intake interview
- **Read when:** evaluating, triaging, designing, or implementing automated Jellyfin upgrades on `omarchy-basement`.
- **Search terms:** jellyfin, automated upgrade, omarchy-basement, pacman, IgnorePkg, jellyfin-state-backup, update-rollout, alerts, rollback
- **Relates to:** [Automated Jellyfin upgrades interview](../interviews/2026-12-07-jellyfin-auto-upgrade.md)

## Summary

Jellyfin on `omarchy-basement` runs as native Arch Linux `extra` packages (`jellyfin-server`, `jellyfin-web`, `jellyfin-ffmpeg`) and currently upgrades blindly during the nightly `04:30` `update-rollout` (`pacman -Syu`) run without Jellyfin-specific breaking-change checks, immediate pre-upgrade backup verification, or post-upgrade rollback. Modeled on `immich-config`'s Wave 1 workflow, the owner wants a dedicated, guardrailed daily Jellyfin upgrade workflow that decouples Jellyfin from unguarded OS updates, enforces a soak window and breaking-change/major-version guardrails, captures a verified pre-upgrade backup and rollback package set, verifies health after upgrade, rolls back and holds on failure, and surfaces alerts on `omarchy-main` via `http://100.91.221.97:8475/alerts`.

## User Need / Problem

- **Who:** Owner operating `omarchy-basement` and monitoring rollout alerts on `omarchy-main`.
- **Current friction:** `update-rollout` upgrades `jellyfin-server` and `jellyfin-web` directly (for example `12.2-1` to `12.4-1` on 2026-12-07 at `05:50`) with no release-note guardrail, no major-version hold, no Jellyfin-specific health or identity verification, and no automatic rollback if a database migration or package change breaks playback or startup.
- **Desired outcome:** Non-breaking Jellyfin updates apply unattended on `omarchy-basement` after soak, guardrail checks, and a verified pre-upgrade backup; major or breaking releases stop cleanly and raise `manual:jellyfin-upgrade` on `omarchy-main`; any post-upgrade failure rolls back cleanly, opens `hold:jellyfin-upgrade`, and posts `failure:jellyfin-upgrade` on `omarchy-main`.

## Proposed Behavior

Add a root-owned upgrade engine and daily supervisor (`bin/jellyfin-upgrade`, `bin/jellyfin-auto-upgrade`, and systemd units `jellyfin-auto-upgrade.timer` / `jellyfin-auto-upgrade.service`) in `jellyfin-config`, paired with `IgnorePkg` on `omarchy-basement`:

1. **Decouple from unguarded `update-rollout`:** Add `jellyfin-server` and `jellyfin-web` (and `jellyfin-ffmpeg` pending `intake:q-jellyfin-ignorepkg-scope`) to `IgnorePkg` in `omarchy-basement`'s `/etc/pacman.conf` (tracked in `machine-configuration-omarchy-basement`) so nightly `update-rollout` does not silently upgrade Jellyfin.
2. **Pre-flight & hold check:** Acquire an exclusive lock (`/var/lib/jellyfin-upgrade/auto.lock`), confirm `jellyfin.service` is active and `/mnt/media` UUID `24fe6720-9311-427c-b289-6fe88a508569` (`/@media`) is mounted, and skip if `hold:jellyfin-upgrade` is open on `http://100.91.221.97:8475/alerts`.
3. **Candidate discovery & soak:** Compare installed `pacman -Q jellyfin-server jellyfin-web` against the already-synced pinned-mirror candidate (`pacman -Si`). Never run `pacman -Sy` partial syncs against an unpinned DB. Require `jellyfin-server` and `jellyfin-web` to share the same upstream version, and require upstream GitHub releases (`jellyfin/jellyfin` + `jellyfin/jellyfin-web`) to be non-draft, non-prerelease, and at least 72 hours old (same-upstream Arch `pkgrel` rebuilds apply after `update-rollout`'s 20-hour mirror pin).
4. **Guardrails:** Inspect all intermediate GitHub releases between current and target for:
   - Major-version jumps (e.g. `12.x` → `13.x`),
   - Breaking-change, database migration, SQLite/EF Core schema, plugin ABI, authentication, or systemd/config markers in release notes,
   - Runtime dependency changes between `pacman -Qi` and `pacman -Si` (such as a new `aspnet-runtime-*` major package or missing/conflicting shared-library deps).
   If any guardrail trips, leave Jellyfin untouched and raise a structured `manual:jellyfin-upgrade` alert (Current, Target, Pacman versions, Reasons, Release URLs) on `http://100.91.221.97:8475/alerts`.
5. **Pre-upgrade backup & rollback preservation:** Record pre-upgrade `/System/Info/Public` (`Id`, `Version`, `ServerName`) and SQLite item/user counts. Copy the currently installed `.pkg.tar.zst` (+ `.sig`) packages from `/var/cache/pacman/pkg/` into a protected run directory under `/var/lib/jellyfin-upgrade/runs/<run-id>/pkgs/` so `paccache` cannot evict them. Run `/usr/local/libexec/jellyfin-state-backup` (taking `/run/lock/jellyfin-state-backup.lock`, ensuring `jellyfin-config-export.service` is inactive) and verify the resulting completed archive (`completed.txt`, `SHA256SUMS`, `PRAGMA integrity_check == ok`). Abort without touching packages if either backup or rollback-package preservation fails.
6. **Upgrade & post-upgrade verification:** Stop `jellyfin.service` cleanly (respecting the 120s stop timeout), install the target packages from the synced mirror (`pacman -S --noconfirm --needed` overriding `IgnorePkg` explicitly for the Jellyfin packages), start `jellyfin.service`, and verify:
   - `http://127.0.0.1:8096/health` returns exact `Healthy` within 120s (HTTP 200 `Degraded` is failure),
   - `http://127.0.0.1:8096/System/Info/Public` preserves `Id` (`304716ee557c482da67f18ef716ecbc7`), `StartupWizardCompleted == true`, and reports the target `Version`,
   - `/etc/jellyfin/system.xml` still has `EnableLegacyAuthorization` set to `false`,
   - All five media library paths under `/mnt/media` remain accessible as user `jellyfin`,
   - No fatal migration or SQLite errors in `journalctl -u jellyfin` since restart.
7. **Failure handling, rollback, and alerts:**
   - On failure before package installation starts: leave Jellyfin running on the old version and raise `failure:jellyfin-upgrade`.
   - On post-install/post-start verification failure: follow `intake:q-jellyfin-rollback-policy` (stop `jellyfin.service`, preserve failed `/var/lib/jellyfin` + `/etc/jellyfin` for diagnosis, downgrade packages via `pacman -U --noconfirm` from the protected run cache, restore `/var/lib/jellyfin` + `/etc/jellyfin` from the pre-upgrade archive while keeping `/etc/systemd/system/jellyfin.service.d` host guards intact, restart and verify `Healthy` + `Id`), and open `hold:jellyfin-upgrade` plus `failure:jellyfin-upgrade` so subsequent timer runs do not loop.
   - On success: dismiss stale `manual:jellyfin-upgrade` and `failure:jellyfin-upgrade`, and raise `notice:jellyfin-upgraded` (per `intake:q-jellyfin-alert-agent`).
8. **Alert-agent routing:** Add a `manual:jellyfin-upgrade | failure:jellyfin-upgrade | notice:jellyfin-upgraded` case to `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent` so clicking a Jellyfin alert on `omarchy-main` opens a Herdr tab with Jellyfin diagnostic guidance.

## Acceptance Criteria

1. `jellyfin:ac-guardrails` — A major-version jump, breaking-change/migration release note, `jellyfin-server`/`jellyfin-web` version mismatch, or `aspnet-runtime-*` dependency change blocks the upgrade, leaves `jellyfin.service` untouched, and raises a structured `manual:jellyfin-upgrade` alert on `http://100.91.221.97:8475/alerts`.
2. `jellyfin:ac-soak` — An upstream Jellyfin release published less than 72 hours ago is skipped without modifying packages or raising an error alert; a same-upstream Arch `pkgrel` rebuild is eligible once present in the synced pinned mirror.
3. `jellyfin:ac-pre-upgrade-backup` — Before changing packages, the workflow preserves the installed `.pkg.tar.zst` files in a protected run directory and captures a verified `/usr/local/libexec/jellyfin-state-backup` archive; if either step fails, packages are not modified.
4. `jellyfin:ac-safe-upgrade` — An eligible release upgrades cleanly, passes exact `Healthy`, server `Id`, `Version`, `EnableLegacyAuthorization=false`, and 5-library access checks, dismisses stale failure/manual alerts, and posts `notice:jellyfin-upgraded`.
5. `jellyfin:ac-failure-rollback-hold` — A simulated post-start health or identity failure executes the configured rollback path (package downgrade + state restore with failed state preserved), opens `hold:jellyfin-upgrade` and `failure:jellyfin-upgrade` on the rollout store, and skips subsequent timer ticks while the hold is open.
6. `jellyfin:ac-repo-checks` — Repository checks in `jellyfin-config` (`make check`: ShellCheck, `bash -n`, monitoring tests, new isolated upgrade/supervisor tests, and `agent-practice-docs check --strict`) pass without touching live services or packages.

## Non-goals

- Automatically upgrading across major Jellyfin versions or breaking database/runtime migrations without Wave 2 agent review.
- Running `pacman -Sy` partial syncs against unpinned upstream Arch mirrors.
- Automating third-party Jellyfin plugin updates (e.g., Intro Skipper).
- Replacing `/usr/local/libexec/jellyfin-state-backup` or the `immich-config` restic `jellyfin-backup` integration.

## Constraints / Compatibility

- Must preserve all existing backup jobs (`jellyfin-state-backup.timer` at `03:15`, `jellyfin-config-export.timer` at `00:00`, `jellyfin-backup.timer` at `05:30`), monitoring (`jellyfin-backup-health.timer`, tower poller/notifier), and host mount drop-ins (`/etc/systemd/system/jellyfin.service.d/`).
- Must not break `update-rollout` unattended OS updates on `omarchy-basement` when Jellyfin packages are held via `IgnorePkg`.
- Must not deploy live to `omarchy-basement` or run root commands until the owner approves the design choices and plan.
- Cross-repo scope: primary implementation in `jellyfin-config` (Wave 1); `IgnorePkg` tracking in `machine-configuration-omarchy-basement`; `alert-agent` routing case in `machine-configuration-omarchy-main`.

## Evidence / Examples

- [Automated Jellyfin upgrades interview](../interviews/2026-12-07-jellyfin-auto-upgrade.md)
- Reference implementation: `/mnt/work/projects/immich-config/plans/08-automated-immich-upgrades.md` and `/mnt/work/projects/immich-config/bin/immich-auto-upgrade`
- Existing Jellyfin backup & restore procedures: `/mnt/work/projects/jellyfin-config/backup/jellyfin-state-backup.sh` and `/mnt/work/projects/jellyfin-config/docs/runbooks/restore-state.md`
- Live basement inspection (2026-12-07): `jellyfin-server 12.4-1`, `jellyfin-web 12.4-1`, `jellyfin-ffmpeg 1:8.1.3p2-3`, installed `2026-12-07 05:50:13 EST` with no `IgnorePkg` in `/etc/pacman.conf`; `/var/cache/pacman/pkg/` retains `10.11.11-1`, `12.2-1`, and `12.4-1`.
- Existing rollout alert store and agent launcher: `/mnt/work/projects/machine-configuration-omarchy-main/update-rollout/store/rollout_store.py` and `/mnt/work/projects/machine-configuration-omarchy-main/update-rollout/libexec/alert-agent`

## Alternatives Considered

1. **Keep Jellyfin inside `update-rollout` with a post-upgrade customization test** — Rejected because `update-rollout` runs `pacman -Syu` without Jellyfin-specific release-note/major-version guardrails, without a dedicated immediately-prior state archive, and without atomic package+SQLite rollback on Jellyfin failure.
2. **Switch Jellyfin from native Arch packages to Docker Compose** — Rejected because native VAAPI hardware transcoding, systemd mount-identity guards, and existing backup/monitoring scripts are already proven and accepted in `jellyfin-config`.

## Open Questions

- `intake:q-jellyfin-ignorepkg-scope` (**answered 2026-12-07**): Ignore `jellyfin-server` and `jellyfin-web` only in `/etc/pacman.conf` on `omarchy-basement`, letting `jellyfin-ffmpeg` stay in lockstep with Arch VAAPI/system libraries unless a server dep bumps.
- `intake:q-jellyfin-rollback-policy` (**answered 2026-12-07**): Auto-rollback packages + `/var/lib/jellyfin` & `/etc/jellyfin` from the pre-upgrade archive, preserve failed state for diagnosis, and open `hold:jellyfin-upgrade` + `failure:jellyfin-upgrade`.
- `intake:q-jellyfin-schedule` (`assume_pending_override`): Daily at `02:30` local time with 72-hour upstream soak and 20-hour mirror pin for `pkgrel` rebuilds.
- `intake:q-jellyfin-alert-agent` (`assume_pending_override`): Post `notice:jellyfin-upgraded` on success and add `jellyfin-upgrade` case to `alert-agent`.
- `intake:q-jellyfin-plugin-audit` (`assume_pending_override`): Verify `EnableLegacyAuthorization=false`, server ID, and media permissions without auto-updating plugins.

## Work graph

```yaml
- id: intake:req-jellyfin-auto-upgrade
  kind: request
  links:
    originates_from: [intake:obs-jellyfin-auto-upgrade]
```

## Handoff Target

`jellyfin-config:docs/plans/automated-jellyfin-upgrades.md` (Wave 1 implementation plan with complexity budgets and build verification handoff), plus `IgnorePkg` entry in `machine-configuration-omarchy-basement` and `alert-agent` routing case in `machine-configuration-omarchy-main:update-rollout/libexec/alert-agent`.

## Resolution

_Accepted (2026-12-07)._ All `human_decides` questions answered by the owner; handed off to `jellyfin-config:docs/plans/automated-jellyfin-upgrades.md`.
