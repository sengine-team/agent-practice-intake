---
status: active
owner: agent-practice
created: 2026-12-12
last_verified: 2026-12-12
kind: issue
level: I1
---

# Build and test an unowned app from a sidecar we control

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-12
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Unranked
- **Requester / source:** Agent Ops dispatch `d-20261212-1126-fd17`, 2026-12-12
- **Read when:** evaluating, triaging, designing, or implementing a Sidecar Build path in agent-practice-builds for upstream or third-party apps.
- **Search terms:** Sidecar Build, sidecar justfile, APP_ROOT, _wait-cpu, wait-for-cpu, BUILD_SCRATCH_ROOT, strict-check overlays, docs/features, verify-app, remind.py, verify_features.py, feature_drift.py, audit_tests.py, git-status-clean
- **Relates to:** [Intake work](../context/intent-map.md), [sidecar-repo documentation parity](2026-12-11-sidecar-docs-parity.md)

## Summary

Agents need a first-class Sidecar Build path in Agent Practice Builds for apps we do not own. Those upstream or third-party checkouts cannot take a committed justfile, verify-app skill, `docs/features/` map, or strict-check config. The build interface lives in a sidecar we control. The upstream git tree stays clean while `just ci`, the CPU gate, and feature proofs run from that sidecar.

## User Need / Problem

- **Who:** Maintainers and agents who build, test, and verify an upstream or third-party app whose repository we cannot change.
- **Current friction:** Agent Practice Builds assumes the project owns a justfile, `.agents/skills/verify-app/SKILL.md`, `docs/features/`, and strict-check configs. An unowned checkout cannot accept those files. Writing them into that checkout dirties git status or is forbidden. Running the upstream project's own commands skips scratch routing, the CPU gate, feature proofs, and our overlays.
- **Desired outcome:** Configure a sidecar build path for the unowned checkout. Run the Builds gate from that sidecar. Leave the upstream repository with empty `git status` output, including no new untracked files.

## Proposed Behavior

A Sidecar Build is a companion directory that holds the build interface for one unowned application checkout. The sidecar is the working directory for Builds recipes and tools. `APP_ROOT` names the upstream checkout those recipes exercise. The sidecar build pointer lives outside that upstream checkout. A tool invoked with its working directory in the upstream checkout still resolves the configured sidecar.

### 1. Sidecar build layout

The sidecar contains the files Builds already expects in a project we own:

- A justfile whose recipes set `APP_ROOT` to the upstream checkout and run the upstream build and test commands against that tree.
- A private `_wait-cpu` recipe that calls `wait-for-cpu` when that command is on `PATH`, and is a no-op when it is not.
- Build-scratch routing through `BUILD_SCRATCH_ROOT` and the existing scratch wrapper, so compiler output and test temp files stay outside the upstream checkout.
- Strict-check overlays for the languages and configs the sidecar gate runs, without writing those configs into the upstream checkout.
- `docs/features/` and `.agents/skills/verify-app/SKILL.md` that describe the upstream app's public behavior.

None of those files are committed to the upstream checkout. A missing `APP_ROOT`, a missing sidecar justfile, or an `APP_ROOT` that is not a directory fails with a named error. Repositories that already own their justfile keep today's in-repo behavior when no sidecar build path is configured.

### 2. Hook and CLI awareness

When a sidecar build path is configured, these tools resolve it without treating the upstream checkout as the Builds project root:

- The PreToolUse hook in `plugin/hooks/remind.py` finds the sidecar justfile when the agent is working in the upstream checkout, and still suggests the annotated pytest recipe.
- `scripts/verify_features.py` reads feature docs from the sidecar `docs/features/` directory and runs proof blocks with `REPO_ROOT` set to `APP_ROOT`.
- `scripts/feature_drift.py` compares the upstream command help and the sidecar just recipes with the sidecar feature docs.
- `scripts/audit_tests.py` scans the configured test paths for that sidecar build, including upstream tests named by the sidecar, without writing findings or caches into the upstream checkout.

An unconfigured repository keeps the current lookup: justfile and `docs/features/` under the path the caller passed. A configured sidecar path that is missing or unreadable fails with a non-zero exit status and names the configured path.

### 3. Deterministic verification

A paired fixture test builds one untouched upstream git repository and one sidecar. The upstream repository starts with a commit and empty `git status --porcelain` output. The sidecar holds the justfile, `_wait-cpu`, scratch routing, overlays, `docs/features/`, and verify-app skill.

The test puts `wait-for-cpu`, or a test double for that command, on `PATH`. It then runs the sidecar `just ci` gate, the CPU gate, and `verify_features.py` from the sidecar. The fixture fails if the CPU gate is skipped. After those commands, the upstream repository still has empty `git status --porcelain` output. The same test fails if any Builds file appears in the upstream tree.

## Acceptance Criteria

1. **Sidecar layout leaves the upstream checkout untouched.** A configured sidecar holds the justfile with `APP_ROOT`, `_wait-cpu`, build-scratch routing, strict-check overlays, `docs/features/`, and the verify-app skill. Running those recipes does not add, change, or commit any file in the upstream checkout. A missing `APP_ROOT`, a missing sidecar justfile, or an `APP_ROOT` that is not a directory fails with a named error. An unconfigured owned repository keeps today's in-repo layout.
2. **Hook and CLI tools resolve the sidecar build path.** With a sidecar build path configured, `remind.py` finds the sidecar justfile from an upstream working directory and still suggests the annotated pytest recipe. `verify_features.py`, `feature_drift.py`, and `audit_tests.py` read Builds-owned files from the sidecar and exercise the upstream tree through `APP_ROOT`. Those four tools add no tracked or untracked file in the upstream checkout. A missing or unreadable sidecar path fails non-zero and names that path. An unconfigured repository keeps the current lookups.
3. **Paired fixture proves a clean upstream tree.** The fixture starts from an untouched upstream git repository with empty `git status --porcelain` output. It puts `wait-for-cpu`, or a test double for that command, on `PATH`. After sidecar `just ci`, the CPU gate, and `verify_features.py`, that status is still empty. The fixture fails if the CPU gate is skipped, or if the upstream tree gains a tracked or untracked file.

## Non-goals

- Committing a justfile, verify-app skill, `docs/features/`, or strict-check config into the upstream repository.
- Replacing [sidecar-repo documentation parity](2026-12-11-sidecar-docs-parity.md). That request keeps docs in a companion repository for a project we own. This request puts the build interface beside an app we do not own.
- Cloning, fetching, or updating the upstream remote as part of `just ci`.
- Supporting several upstream checkouts from one sidecar in the first version.
- Changing the in-repo Builds layout for repositories we own.

## Constraints / Compatibility

- Unconfigured repositories keep the current justfile, hook, and script lookups with no new required config.
- Path checks allow only the declared sidecar root and `APP_ROOT`. A symlink or `..` segment that escapes either root fails.
- Scratch files, proof scratch directories, and tool caches stay outside the upstream checkout.
- The sidecar `just ci` gate may call the upstream project's native build and test commands. Those commands must not be rewritten to hide a dirty upstream tree.
- This request stays Proposed until the owner accepts it.

## Evidence / Examples

Dispatch `d-20261212-1126-fd17` asked for this Proposed request. It named the sidecar justfile with `APP_ROOT`, `_wait-cpu`, build-scratch routing, strict-check overlays, `docs/features/`, the verify-app skill, hook and CLI awareness, and a paired fixture that keeps the upstream git status clean.

Inspection of `/mnt/work/projects/agent-practice-builds` on 2026-12-12, at Builds commit `60a23ad`, found no Sidecar Build path. The current tools assume the Builds files live in the repository the caller named:

- `plugin/hooks/remind.py` looks for `justfile`, `Justfile`, or `.justfile` only in the command working directory. An upstream checkout with no justfile gets no pytest reminder.
- `scripts/verify_features.py` defaults `--features-dir` to `docs/features` under `--repo-root`. With no path arguments, a missing directory yields an empty file list. Proof blocks export `REPO_ROOT` as that same `--repo-root`.
- `scripts/feature_drift.py` reads `docs/features/*.md` and the justfile from the repository path it is given. A missing `docs/features` directory is empty input. The feature doc says the checker does not follow links out of that directory.
- `scripts/audit_tests.py` scans the paths it is given, defaulting to `.`. It has no sidecar build pointer.
- The Builds justfile has `ci: check` and `just install-cpu-gate` for `wait-for-cpu`. It has no `_wait-cpu` recipe and no `APP_ROOT`.

Worked example: an upstream clone `../vendor-app` has no justfile. A sidecar `../vendor-app-build` holds the justfile, overlays, feature docs, and verify-app skill. `APP_ROOT` points at `../vendor-app`. `just --justfile ../vendor-app-build/justfile ci` builds and tests `../vendor-app`. `git -C ../vendor-app status --porcelain` stays empty.

## Alternatives Considered

1. **Commit Builds files on a local branch of the upstream repository.** Rejected because we do not own that repository, and a local commit still dirties the workflow we use to track upstream.
2. **Run only the upstream project's native build commands.** Rejected because that skips scratch routing, the CPU gate, feature proofs, and strict-check overlays.
3. **Copy the upstream tree into scratch and add Builds files to the copy.** Rejected because agents would then edit a copy, proofs could drift from the real checkout, and the copy is not the tree whose git status we need to keep clean.
4. **Reuse sidecar documentation parity alone.** Rejected because that request still treats the main repository as ours and moves docs. It does not put a justfile, overlays, and verify-app skill beside an unowned checkout.

## Open Questions

- `intake:q-sidecar-build-config-owner`. Assumption: store a sidecar build pointer separate from the sidecar docs pointer, because this path targets an unowned application checkout. Raise to the owner if one shared sidecar contract should cover both docs parity and Sidecar Build.
- `intake:q-sidecar-build-audit-scope`. Assumption: `audit_tests.py` scans the upstream tests named by the sidecar and any sidecar-owned test helpers, and writes no files into `APP_ROOT`. Raise to the owner if the first version should scan only sidecar-owned tests.

## Handoff Target

When the owner accepts this request, write an agent-practice-builds spec for the sidecar layout, the hook and CLI lookups, and the paired fixture. Keep the clean-upstream-tree proof on this request. Leave the spec link empty until acceptance.

## Resolution

_Proposed._ The owner has not accepted implementation.

## Work graph

```yaml
- id: intake:obs-sidecar-build-path
  kind: observation
  links: {}
- id: intake:req-sidecar-build-path
  kind: request
  links:
    originates_from:
      - intake:obs-sidecar-build-path
      - intake:req-sidecar-docs-parity
- id: intake:ac-sidecar-build-layout
  kind: criterion
  check: A configured sidecar holds the justfile with APP_ROOT, _wait-cpu, build-scratch routing, strict-check overlays, docs/features/, and the verify-app skill. Running those recipes adds, changes, or commits no file in the upstream checkout. A missing APP_ROOT, a missing sidecar justfile, or an APP_ROOT that is not a directory fails with a named error. An unconfigured owned repository keeps today's in-repo layout.
  links:
    part_of: intake:req-sidecar-build-path
- id: intake:ac-sidecar-build-hooks
  kind: criterion
  check: With a sidecar build path configured, remind.py finds the sidecar justfile from an upstream working directory and still suggests the annotated pytest recipe. verify_features.py, feature_drift.py, and audit_tests.py read Builds-owned files from the sidecar and exercise the upstream tree through APP_ROOT. Those four tools add no tracked or untracked file in the upstream checkout. A missing or unreadable sidecar path fails non-zero and names that path. An unconfigured repository keeps the current lookups.
  links:
    part_of: intake:req-sidecar-build-path
- id: intake:ac-sidecar-build-fixture
  kind: criterion
  check: A paired fixture starts from an untouched upstream git repository with empty git status --porcelain output. It puts wait-for-cpu, or a test double for that command, on PATH. After sidecar just ci, the CPU gate, and verify_features.py, that status is still empty. The fixture fails if the CPU gate is skipped, or if the upstream tree gains a tracked or untracked file.
  links:
    part_of: intake:req-sidecar-build-path
- id: intake:q-sidecar-build-config-owner
  kind: question
  question:
    prompt: Should the sidecar build pointer be a separate config key from the sidecar docs pointer?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-sidecar-build-path
      - intake:ac-sidecar-build-layout
      - intake:ac-sidecar-build-hooks
    assumption: Yes. Store a sidecar build pointer separate from the sidecar docs pointer, because Sidecar Build targets an unowned application checkout.
    escalate_when: The owner wants one shared sidecar contract for both documentation parity and Sidecar Build.
  links:
    originates_from:
      - intake:obs-sidecar-build-path
- id: intake:q-sidecar-build-audit-scope
  kind: question
  question:
    prompt: Should audit_tests.py scan upstream tests named by the sidecar, or only sidecar-owned tests, in the first version?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-sidecar-build-path
      - intake:ac-sidecar-build-hooks
    assumption: Scan the upstream tests named by the sidecar and any sidecar-owned test helpers, and write no files into APP_ROOT.
    escalate_when: The owner wants the first version to scan only sidecar-owned tests.
  links:
    originates_from:
      - intake:obs-sidecar-build-path
```
