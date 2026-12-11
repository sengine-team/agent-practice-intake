---
status: active
owner: agent-practice
created: 2026-12-11
last_verified: 2026-12-11
kind: issue
level: I1
---

# Run public agent-practice tests on Ubuntu, macOS, and Windows

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Unranked
- **Requester / source:** Agent Ops dispatch `d-20261211-2245-c943`, 2026-12-11
- **Read when:** deciding, designing, or implementing cross-platform GitHub Actions tests for the public agent-practice repositories.
- **Search terms:** GitHub Actions, ubuntu-latest, macos-latest, windows-latest, Bash 3.2, BSD sed, BSD stat, BSD readlink, Git Bash, WSL2, public runners
- **Relates to:** [Intake work](../context/intent-map.md)

## Summary

The public agent-practice repositories need their tests to run on GitHub-hosted Ubuntu, macOS, and Windows before a change merges. macOS must use that runner's BSD tools and Bash 3.2. Windows must run the Python CLI and installer under Git Bash and under Windows Subsystem for Linux 2 (WSL2). The jobs use the free labels for public repositories: `ubuntu-latest`, `macos-latest`, and `windows-latest`.

## User Need / Problem

- **Who:** Maintainers of the 13 public `sengine-team/agent-practice-*` repositories.
- **Current friction:** A test that passes on Linux can still fail on a Mac or a Windows machine. On 2026-12-11, ten of the thirteen public repositories had no GitHub Actions workflow. The other three do not run the repository test entry on all three operating systems.
- **Desired outcome:** A pull request on each of the 13 repositories runs that repository's tests on Ubuntu, macOS, and Windows. The jobs use the free public-repository runner labels. The run fails when macOS or Windows compatibility breaks.

## Proposed Behavior

Each of the 13 repositories below has a workflow on its default branch. The workflow runs on `push`, `pull_request`, and `workflow_dispatch`. It requests `contents: read`. It does not need a secret.

The jobs use only these GitHub-hosted labels:

- `ubuntu-latest`
- `macos-latest`
- `windows-latest`

On `macos-latest`, shell checks use the runner's BSD `sed`, BSD `stat`, BSD `readlink`, and Bash 3.2. A GNU-only flag fails that job. Examples are `sed -i` without a backup suffix, `stat -c`, and `readlink -m`. macOS `readlink` accepts `-f`, so that flag is not a failure. A Bash 4 feature fails that job. Examples are `declare -A` and `mapfile`. Installing a newer Bash or GNU coreutils, and treating that as the macOS result, does not pass this check.

On `windows-latest`, Git Bash is the Bash shipped with Git for Windows. WSL2 means Windows Subsystem for Linux 2, as named in the summary. The WSL2 job installs a named Linux distribution before its checks. On 2026-12-11 the docs workflow installed Ubuntu-24.04 with `wsl --install --distribution Ubuntu-24.04` on `windows-2025`. This request does not require that distribution name.

Every repository runs its test entry under Git Bash and under WSL2. Where the repository ships a Python command-line tool or an installer, both also run under Git Bash and under WSL2.

The test entry is the repository's existing `just ci`, or the test command its docs name when it has no `just ci`. A test-entry check may be skipped only when that repository's docs already say the check does not apply on that operating system. The workflow names the check and the doc. A failure of BSD `sed`, BSD `stat`, BSD `readlink`, Bash 3.2, Git Bash, WSL2, the Python CLI, or the installer fails the job.

These are the 13 public repositories, read from `gh repo list sengine-team` on 2026-12-11:

1. `agent-practice-architecture`
2. `agent-practice-building`
3. `agent-practice-builds`
4. `agent-practice-diagramming`
5. `agent-practice-docs`
6. `agent-practice-intake`
7. `agent-practice-ops`
8. `agent-practice-quota-select`
9. `agent-practice-research`
10. `agent-practice-shared-knowledge`
11. `agent-practice-sprawl`
12. `agent-practice-suite`
13. `agent-practice-writing-code`

## Acceptance Criteria

1. **Cover all 13.** On each repository in the list above, the default branch has a workflow that runs on `push`, `pull_request`, and `workflow_dispatch`. It runs a job on `ubuntu-latest`, a job on `macos-latest`, and a job on `windows-latest`. No job uses another runner label. The suite Pages deploy may stay on `ubuntu-latest`. The workflow file requests `contents: read` and names no secret.
2. **Fail macOS incompatibilities.** On `macos-latest`, the shell steps use BSD `sed`, BSD `stat`, BSD `readlink`, and Bash 3.2. A step that needs `sed -i` without a backup suffix, `stat -c`, `readlink -m`, `declare -A`, or `mapfile` fails the job. A step that uses `readlink -f` does not fail for that flag. The job does not install GNU coreutils or a newer Bash to hide a failure.
3. **Run the Windows test entry.** On `windows-latest`, every repository runs its test entry under Git Bash and under WSL2. The WSL2 job installs a named Linux distribution before those checks. A repository that ships a Python CLI or an installer also runs both under Git Bash and under WSL2.
4. **Run the repository tests.** Each operating system runs that repository's `just ci`, or the documented test command when `just ci` is absent. A skip is allowed only when the repository docs already say that check does not apply on that operating system. The workflow names the check and the doc. A failure named in criterion 2 or criterion 3 is not a skip.

## Non-goals

- Making `agent-practice-runs` public, or adding this workflow to it. It was still private on 2026-12-11.
- Adding this workflow to the private `agent-practice-*-legacy-dec9` archives.
- Using a larger runner, a self-hosted runner, or any label other than the three named above.
- Publishing the suite manual from macOS or Windows. The `agent-practice-suite` Pages deploy may stay on `ubuntu-latest`.
- Adding a scheduled nightly run.
- Replacing a repository's test entry with a second suite written only for Actions.

## Constraints / Compatibility

The 13 repositories are public, so the workflow logs are public. The workflow must not print or require a secret.

`agent-practice-docs` already has `ci.yml` on the default branch. Its `test` job runs on `ubuntu-latest` only. Its installer matrix covers `ubuntu-latest` and `macos-latest`. Its WSL installer job uses `windows-2025`, not `windows-latest`. That file does not yet meet the criteria above.

`agent-practice-sprawl` has `install-smoke.yml`. That workflow builds and installs the wheel on `ubuntu-latest`, `macos-latest`, and `windows-latest`. It skips the shell installer when `runner.os` is Windows. It does not run the repository test entry on those labels.

`agent-practice-suite` has `pages.yml`. Validation runs `just check` on `ubuntu-latest`. The Pages deploy also runs on `ubuntu-latest`.

The other ten repositories returned 404 for `.github/workflows` on 2026-12-11. They are architecture, building, builds, diagramming, intake, ops, quota-select, research, shared-knowledge, and writing-code.

A workflow that exists only on an unmerged branch does not satisfy the criteria. The check is the default branch.

This request stays Proposed until the owner accepts it.

## Evidence / Examples

Dispatch `d-20261211-2245-c943` asks for a Proposed backlog item for cross-platform Windows and macOS GitHub Actions test runs across all 13 public `sengine-team/agent-practice-*` repositories. It names `ubuntu-latest`, `macos-latest` for BSD `sed`, `stat`, `readlink`, and Bash 3.2, and `windows-latest` for Git Bash, WSL2, and Python CLI and installer compatibility. It says to use free public-repository Actions runners.

On 2026-12-11, `gh repo list sengine-team --limit 300` returned 13 public repositories whose names start with `agent-practice-` and do not contain `legacy`. `agent-practice-runs` was private. Ten `agent-practice-*-legacy-dec9` repositories were private.

The workflow inventory is `gh api repos/sengine-team/<repo>/contents/.github/workflows` against the default branch on that date. `agent-practice-docs` returned `ci.yml`. `agent-practice-sprawl` returned `install-smoke.yml`. `agent-practice-suite` returned `pages.yml`. The other ten returned 404.

In `agent-practice-docs` `.github/workflows/ci.yml`, the job names and labels were `test` on `ubuntu-latest`, `shell-installers` on `ubuntu-latest` and `macos-latest`, and `wsl-installer` on `windows-2025`. The WSL job runs `wsl --install --distribution Ubuntu-24.04`.

## Alternatives Considered

1. **Install smoke only.** Sprawl already installs its wheel on three operating systems. An install check does not show that `sed`, `stat`, `readlink`, or Bash 3.2 broke the tests.
2. **Ubuntu only, plus a local Mac or Windows check.** That misses a pull request that never gets a manual run. The public runners can run the three labels without a maintainer machine.
3. **One shared workflow reused by all 13.** The test entry differs by repository. Each repository keeps its own workflow and its own test command. The acceptance list is what they share.
4. **Pin `windows-2025` instead of `windows-latest`.** Docs does that today for the WSL installer. The request asks for the `windows-latest` label so the job follows the current free Windows image.

## Open Questions

- `intake:q-cross-platform-ci-skips`. Assumption: a skip is allowed only when the repository docs already say that check does not apply on that operating system. Raise this to the owner if the workflow may add a skip the docs do not already mark.
- `intake:q-cross-platform-ci-wsl`. Assumption: every repository runs its test entry under WSL2 on `windows-latest`. Raise this to the owner if a repository with no Python CLI and no installer may skip WSL2.

## Handoff Target

When the owner accepts this request, file a child request or a workflow patch in each of the 13 repositories that does not yet meet the criteria. Keep the combined outcome on this request. Leave the child links empty until acceptance.

## Resolution

_Proposed._ The owner has not accepted implementation.

## Work graph

```yaml
- id: intake:obs-cross-platform-ci
  kind: observation
  links: {}
- id: intake:req-cross-platform-ci
  kind: request
  links:
    originates_from:
      - intake:obs-cross-platform-ci
- id: intake:ac-cross-platform-ci-runners
  kind: criterion
  check: Each of the 13 public repositories has a default-branch workflow on push, pull_request, and workflow_dispatch with a job on ubuntu-latest, a job on macos-latest, and a job on windows-latest, no other runner label, contents read, and no secret. The suite Pages deploy may stay on ubuntu-latest.
  links:
    part_of: intake:req-cross-platform-ci
- id: intake:ac-cross-platform-ci-macos
  kind: criterion
  check: The macos-latest shell steps use BSD sed, BSD stat, BSD readlink, and Bash 3.2, and fail on sed -i without a backup suffix, stat -c, readlink -m, declare -A, or mapfile. readlink -f is not a failure. The job does not install GNU coreutils or a newer Bash.
  links:
    part_of: intake:req-cross-platform-ci
- id: intake:ac-cross-platform-ci-windows
  kind: criterion
  check: On windows-latest, every repository runs its test entry under Git Bash and under WSL2 after installing a named Linux distribution. A repository with a Python CLI or installer also runs both under Git Bash and under WSL2.
  links:
    part_of: intake:req-cross-platform-ci
- id: intake:ac-cross-platform-ci-tests
  kind: criterion
  check: Each operating system runs the repository just ci, or the documented test command when just ci is absent. A skip is allowed only when the repository docs already say that check does not apply on that OS, and the workflow names the check and the doc.
  links:
    part_of: intake:req-cross-platform-ci
- id: intake:q-cross-platform-ci-skips
  kind: question
  question:
    prompt: May the workflow skip a test-entry check that the repository docs do not already mark as not applicable on that operating system?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-cross-platform-ci
      - intake:ac-cross-platform-ci-tests
    assumption: No. A skip is allowed only when the repository docs already say the check does not apply on that operating system, and the workflow names the check and the doc.
    escalate_when: The owner allows the workflow to add a skip that the repository docs do not already mark.
  links:
    originates_from:
      - intake:obs-cross-platform-ci
- id: intake:q-cross-platform-ci-wsl
  kind: question
  question:
    prompt: May a repository with no Python CLI and no installer skip the WSL2 test entry on windows-latest?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-cross-platform-ci
      - intake:ac-cross-platform-ci-windows
    assumption: No. Every repository runs its test entry under WSL2 on windows-latest until the owner says a repository with neither may skip it.
    escalate_when: The owner says a repository with no Python CLI and no installer may skip WSL2.
  links:
    originates_from:
      - intake:obs-cross-platform-ci
```
