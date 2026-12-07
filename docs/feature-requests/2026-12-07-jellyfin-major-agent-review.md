---
kind: issue
status: active
last_verified: 2026-12-07
---
# Agent-reviewed major Jellyfin upgrades with integration impact checks and Frontier escalation

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-07
- **Request type:** Feature request
- **Request state:** Accepted
- **Priority:** Medium - handles major and breaking Jellyfin releases safely without blind upgrades
- **Requester / source:** Owner, intake interview
- **Read when:** designing or implementing the agent-driven review workflow for major or breaking Jellyfin releases.
- **Search terms:** jellyfin, major version, breaking change, agent review, opus, neon, sol, frontier, agent-quota, integrations
- **Relates to:** [Automated Jellyfin upgrades interview](../interviews/2026-12-07-jellyfin-auto-upgrade.md), [Automated Jellyfin upgrades request](2026-12-07-jellyfin-auto-upgrade.md)

## Summary

When a new Jellyfin major version or guardrail-blocked breaking release appears on `omarchy-basement`, the owner wants a Wave 2 review runner on `omarchy-main` (modeled on `immich-config/tools/upgrade/major-review`) that selects an Opus, Neon, or Sol-tier agent via `agent-quota`, audits the upstream Jellyfin and Arch package changes against all local integrations, escalates to a Frontier-tier model when changes are complex or ambiguous, validates any required repository updates, and surfaces a clear report or completion notice through the rollout alert store.

## User Need / Problem

- **Who:** Owner maintaining `jellyfin-config`, `machine-configuration-omarchy-basement`, and Jellyfin clients (Roku, Fire tablet, mobile).
- **Current friction:** Reviewing Jellyfin major-version release notes, SQLite/EF Core database migrations, Arch runtime dependency shifts (`aspnet-runtime-*`, `jellyfin-ffmpeg`), config schema changes (`/etc/jellyfin/system.xml`), plugin compatibility (such as Intro Skipper), and backup/monitoring script assumptions by hand is slow and easy to miss.
- **Desired outcome:** Whenever `jellyfin-auto-upgrade` on `omarchy-basement` blocks a major or breaking release and raises `manual:jellyfin-upgrade`, an Opus/Neon/Sol-tier agent on `omarchy-main` automatically audits the release notes and Arch package diff against all local integrations, escalates to Frontier if needed, makes and validates any deterministic repo updates in an isolated worktree, and either deploys cleanly with a completion notice or stops with an actionable owner report.

## Proposed Behavior

Add a user-session review runner (`tools/upgrade/major-review`) and systemd user timer (`jellyfin-major-review.timer` / `jellyfin-major-review.service`) in `jellyfin-config` for `omarchy-main`:

1. **Trigger:** Poll `http://100.91.221.97:8475/alerts` for an open `manual:jellyfin-upgrade` alert on `omarchy-basement` containing structured `Current`, `Target`, pacman version, and guardrail reasons. Skip if no alert is open or if the target version was already reviewed.
2. **Context assembly:** Fetch upstream GitHub release notes (`jellyfin/jellyfin` and `jellyfin/jellyfin-web`) for all intermediate releases between current and target, plus the Arch package metadata/dependency diff (`pacman -Qi` vs `pacman -Si` from `omarchy-basement` read-only, and Arch `PKGBUILD` diff if available).
3. **Agent selection & Frontier escalation:** Pick an Opus/Neon/Sol-tier agent via `agent-quota pick --task jellyfin-major-review` (falling back to `knowledge-review` or configured default) and run it inside an isolated git worktree of `/mnt/work/projects/jellyfin-config` to audit:
   - `backup/jellyfin-state-backup.sh` and `backup/jellyfin-config-export.sh` (database filenames, SQLite paths, config paths, stop timeout),
   - `monitoring/` (`jellyfin-backup-health-publish.sh`, `lib-jellyfin-backup-checks.sh`) and `docs/runbooks/restore-state.md`,
   - `/etc/jellyfin/system.xml` (`EnableLegacyAuthorization=false`) and systemd drop-ins (`backup-stop-timeout.conf`, `media-identity.conf`, `mount.conf`),
   - Installed plugins (e.g., Intro Skipper) and known client/transcode constraints (VAAPI, `jellyfin-ffmpeg`, Fire tablet/Roku compatibility),
   - `immich-config` restic `jellyfin-backup` archive path assumptions and `disc-to-jellyfin` library layout.
   Require a structured verdict (`VERDICT: READY`, `VERDICT: ESCALATE_FRONTIER`, or `VERDICT: NEEDS_OWNER`). If `ESCALATE_FRONTIER` (or if validation fails on the first pass), run a second pass on the Frontier-tier model with the first pass's report.
4. **Validation:** Run `make check` in the isolated worktree (ShellCheck, `bash -n`, monitoring and upgrade tests, `agent-practice-docs check --strict`) before accepting any edits.
5. **Deploy or escalate:** Follow `intake:q-jellyfin-major-review-autonomy`:
   - If `VERDICT: READY` and validation passes (and Alternative A auto-deploy is approved): merge/ship any needed `jellyfin-config` updates, trigger the guarded `jellyfin-upgrade run <target>` on `omarchy-basement` (preserving automatic rollback + hold on failure), dismiss `manual:jellyfin-upgrade`, and post `notice:jellyfin-upgraded` with the summary and report path.
   - If `VERDICT: NEEDS_OWNER`, validation fails, or manual confirmation is chosen: leave `omarchy-basement` untouched, save the impact report under `/mnt/work/projects/jellyfin-config/.upgrade/`, and update `manual:jellyfin-upgrade` with the verdict and report path.

## Acceptance Criteria

1. `jellyfin:ac-major-review-audit` — Given a simulated major Jellyfin release with a database path rename, `aspnet-runtime` bump, or `system.xml` schema change, the review workflow identifies the affected `jellyfin-config` files and writes a structured impact report.
2. `jellyfin:ac-major-tier-selection` — The review runner selects an Opus/Neon/Sol-tier agent via `agent-quota` and records the chosen model plus any escalation trigger to Frontier.
3. `jellyfin:ac-major-validated-edits` — Any integration edits produced by the agent pass `make check` in an isolated git worktree before any deployment step.
4. `jellyfin:ac-major-deploy-and-notify` — On `VERDICT: READY` + passing checks (per `intake:q-jellyfin-major-review-autonomy`), the workflow executes or prepares the guarded upgrade and posts a summary notice to `http://100.91.221.97:8475/alerts`; on `VERDICT: NEEDS_OWNER` or failure, it does not deploy and surfaces an actionable `manual:jellyfin-upgrade` or `failure:jellyfin-upgrade` alert.

## Non-goals

- Running LLM agents directly on `omarchy-basement` (agents and `agent-quota` live on `omarchy-main`).
- Silently overriding destructive database migrations or incompatible plugin removals without Frontier verification or owner sign-off.

## Constraints / Compatibility

- Depends on `intake:req-jellyfin-auto-upgrade` raising structured `manual:jellyfin-upgrade` alerts when a major or breaking release is blocked.
- Follows `agent-quota` task selection on `omarchy-main` and `jellyfin-config`'s `make check` gate.
- Mirrors `immich-config/tools/upgrade/major-review` conventions (`VERDICT:` lines, isolated git worktree, `.upgrade/` reports, rollout store alerts).

## Evidence / Examples

- [Automated Jellyfin upgrades interview](../interviews/2026-12-07-jellyfin-auto-upgrade.md), observation `intake:obs-jellyfin-major-agent-review`.
- Reference implementation: `/mnt/work/projects/immich-config/tools/upgrade/major-review` (commit `73946fb`) and [Agent-reviewed major Immich upgrades](2026-12-07-immich-major-agent-review.md).

## Alternatives Considered

1. **Manual changelog and Arch PKGBUILD review for every major Jellyfin release** — Rejected because the owner requested the same Opus/Neon/Sol-tier automated review with Frontier escalation built for Immich.

## Open Questions

- `intake:q-jellyfin-major-review-autonomy` (**answered 2026-12-07**): Alternative A — auto-deploy to `omarchy-basement` once checks pass and post `notice:jellyfin-upgraded` on `omarchy-main`.
- `intake:q-jellyfin-plugin-audit` (`assume_pending_override`): Audit installed plugins (such as Intro Skipper) in Wave 2 without automating plugin updates.

## Work graph

```yaml
- id: intake:req-jellyfin-major-agent-review
  kind: request
  links:
    originates_from: [intake:obs-jellyfin-major-agent-review]
    blocked_by:
      - target: intake:req-jellyfin-auto-upgrade
        release_check: jellyfin-auto-upgrade raises structured manual:jellyfin-upgrade alerts for major or breaking releases on http://100.91.221.97:8475/alerts.
```

## Handoff Target

`jellyfin-config:docs/plans/automated-jellyfin-upgrades.md` (Wave 2 section covering `tools/upgrade/major-review`, `agent-quota` task profile, Frontier escalation, and user systemd timer on `omarchy-main`).

## Resolution

_Accepted (2026-12-07)._ All `human_decides` questions answered by the owner; queued behind Wave 1 (`intake:req-jellyfin-auto-upgrade`) in `jellyfin-config:docs/plans/automated-jellyfin-upgrades.md`.
