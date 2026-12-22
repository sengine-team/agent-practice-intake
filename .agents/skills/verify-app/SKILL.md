---
name: verify-app
description: Verify Agent Practice Intake skills and record checks in a disposable checkout.
---
# Verify Agent Practice Intake

Use a disposable clone to drive an interview, groom its request, preview a run, check the records and test the installer.

## Launch

Run these commands in one Bash session from a clean checkout of the commit under test. The skill driver is the current agent reading the three project-local skills.

```bash
TMPDIR=${TMPDIR:-/var/tmp}
export TMPDIR
source_repo=$(git rev-parse --show-toplevel)
test -z "$(git status --porcelain)" || { echo "Commit the target revision or use a clean checkout." >&2; exit 1; }
scratch=$(mktemp -d "$(dirname "$source_repo")/intake-verify.XXXXXXXX")
evidence=$(mktemp -d)
git clone --quiet --no-local "$source_repo" "$scratch/intake"
cd "$scratch/intake"
git switch --detach "$(git -C "$source_repo" rev-parse HEAD)"
git branch -f master "$(git -C "$source_repo" rev-parse master)"
git remote remove origin
mkdir -p .agents/skills
cp -R plugin/skills/. .agents/skills/
git config user.name 'Intake verifier'
git config user.email verifier@localhost
printf 'Evidence directory: %s\n' "$evidence"
git rev-parse HEAD > "$evidence/base"
```

## Doctor

Check the record commands and installer prerequisites before creating records. Keep the scratch clone beside the source checkout so the docs CLI can reach it. Use an executable temporary directory for the installer stubs.

```bash
for tool in git bash just jq cmp uv agent-practice-docs agy; do command -v "$tool" || exit 1; done
just check-plugin && just check-work-graphs
```

## Drive

1. Follow the [capture example](../../../docs/features/collect-requirements.md) for `feat.capture` and `feat.resume`. Act as the project agent using the copied skill and only the scratch checkout. Save the numbered readback, pause, then resume from the record. In the same pass, keep a quality sentence that has no workload, unit, or threshold as a goal, and file one that names all three.
2. Follow the [correction example](../../../docs/features/groom-backlog.md) for `feat.revise` and `feat.readiness`. Compare the request ID, release evidence and owner decisions before and after a second grooming pass. Save the changed records and readiness report.
3. Follow the [plan preview](../../../docs/features/run-intake-backlog.md) for `feat.plan`. Write the plan to `$evidence/plan.md` and record the scratch revision. Stop before `feat.dispatch`; the real command starts workers.
4. Follow the [CLI cases](../../../docs/features/verify-records.md) for `feat.template` and `feat.graph`. For the graph failure, copy the saved request ID into a second observation under a Work graph heading and set its `links.part_of` to itself. Restore the template and remove the extra observation before the last checks.
5. Follow the [install example](../../../docs/features/install-plugin.md) for `feat.hosts`, `feat.dry-run`, and `feat.uninstall`. Save the suite output and exit status.
6. Rerun both record checks, then run `just docs > "$evidence/docs.log" 2>&1` in the scratch checkout. Expect all three commands to exit zero. Keep the docs log with the evidence.

## Evidence

Capture both command output streams and the exit status for each CLI case. A negative case passes when its specific diagnostic appears and the command fails. For the skill cases, save the readback, proposed request, correction, readiness report and plan before cleanup. Mark each ID Pass for an observed match, Fail for an observed mismatch, or Unrun with the reason.

## Cleanup

Copy scratch records and local commit history before removing the clone. The evidence directory survives.

```bash
git log --oneline > "$evidence/history"
cp -R docs/interviews docs/feature-requests "$evidence/"
cd "$source_repo"
rm -rf -- "${scratch:?}/intake"
rmdir "$scratch"
```

## Helpers

Use the bundled feature-request template and work graph example in the scratch checkout.

## Feature-to-Source Map

| Feature document under docs/features | Source paths |
| --- | --- |
| collect-requirements.md | `plugin/skills/collect-requirements/SKILL.md`, `plugin/skills/collect-requirements/references/feature-request.md`, `plugin/skills/collect-requirements/references/work-graph.md` |
| groom-backlog.md | `plugin/skills/groom-backlog/SKILL.md`, `plugin/skills/collect-requirements/references/work-graph.md` |
| run-intake-backlog.md | `plugin/skills/run-intake-backlog/SKILL.md`, `plugin/skills/groom-backlog/SKILL.md` |
| verify-records.md | `justfile`, `scripts/check_work_graphs.py`, `scripts/work_graph_scan.py`, `scripts/work_graph_validate.py`, `tests/test_work_graphs.bash`, `plugin/skills/collect-requirements/references/work-graph.schema.json`, `docs/feature-requests/TEMPLATE.md`, `plugin/skills/collect-requirements/references/feature-request.md`, `plugin/.claude-plugin/plugin.json`, `plugin/.codex-plugin/plugin.json`, `plugin/.antigravity-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json` |
| install-plugin.md | `install.sh`, `justfile`, `tests/test_install.bash`, `tests/lib/install_harness.bash`, `tests/install_cli.bash`, `tests/install_publish.bash`, `tests/install_remove.bash` |
