---
Kind: feature
Status: active
Last verified: 2026-12-22
Actors: [human, llm]
Surfaces: [cli]
---

# Verify request templates and work graphs

Use the Intake CLI to check linked work graphs and inspect the backlog. Use the repository checks to verify the shipped template, plugin manifests, and local work graph records.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-22
- **Read when:** Driving, reproducing, or verifying external behavior for Verify Records.

## Sub-features

- `feat.template` (human, llm / cli) Detect a mismatch between the shipped and repository request templates.
- `feat.graph` (human, llm / cli) Check graph syntax, schema, unique IDs and self-links.
- `feat.graph-cli` (human, llm / cli) Validate links across repositories, trace impact, and inspect ready work and open questions.

## How to get to it

Run `just check-plugin` and `just check-work-graphs` from the checkout. Use a disposable clone for the failure cases.

## Driving it

1. Run both commands against unchanged records. Expect exit zero and a block and node count from the graph check.
2. Append one newline to the bundled request template. Expect the plugin check to fail. Restore the original bytes and rerun.
3. Under a Work graph heading, repeat an existing node ID and link it to itself. Expect a nonzero exit with the offending path, duplicate ID and self-link diagnostics. Remove the fixture and rerun.

## Gotchas

Use a fenced YAML list in a Work graph section. An empty section, malformed YAML or unclosed fence can fail the check.

The local checker leaves link resolution and cycle checks to `intake-cli validate`. Template equality checks the blank form. Review a completed request against its acceptance examples.

## Select repositories for the Intake CLI

Run these examples from the Intake checkout. When working in another repo, point the wrapper at the Intake checkout or the installed skill's plugin directory. The wrapper lives at `scripts/intake-cli` relative to the plugin directory. With the same dependencies available, `PYTHONPATH=plugin/scripts python -m intake_cli` also works from this checkout.

```sh
intake_cli() {
    uv run --no-project --with jsonschema --with pyyaml python plugin/scripts/intake-cli "$@"
}
intake_cli validate --repo . --allow-external
intake_cli ready --repo . --json
intake_cli questions --repo . --all
```

`validate`, `impact`, `ready`, `questions`, and `compile-plan` default to the current directory. Repeat `--repo PATH` or `--repo NAME=PATH` to load several checkouts. `--family` reads `${XDG_CONFIG_HOME:-~/.config}/agent-practices/intake/family-repos.txt` when it exists, and otherwise `family-repos.txt` in the current directory. The tracked list is a sample that expects sibling checkouts. Use `--family-repos FILE` for a different list. Each line is `name path`, with relative paths based on the list's directory after links are resolved. To keep central records outside this checkout, point the local list's `intake` entry at their directory. The CLI skips missing family directories with a warning. When using the current directory's list, the Intake entry points to the current checkout. Check which repos loaded before relying on a cross-repo report.

## Inspect links, readiness, and questions

| Command | Use |
| --- | --- |
| `validate [--allow-external]` | Check schema, duplicate IDs, self-links, missing targets, and containment and blocker cycles. Use `--allow-external` when some linked repos are outside the selected scope. It skips missing-target errors. |
| `impact ID [ID ...]` | Trace reverse links and containment descendants from changed IDs. The report includes inherited rules and affected work in progress. An unknown seed returns exit 1. |
| `ready [--include-proposed]` | Group tasks and requests by readiness and acceptance. The flag lets open tasks under Proposed requests enter the normal readiness classification. It grants no approval. |
| `questions [--all]` | List open questions by who acts next. Add `--all` to include answered questions. |

Add `--json` for structured output. A task with a completed prerequisite can appear in `ready_pending_release_check`. Read each item's blocker evidence before reporting work ready, including blockers attached to request rows. Missing external blockers leave readiness unknown.

In `ready --json`, a request row can include `filing_date` as a `YYYY-MM-DD` string. It comes from the record's frontmatter `created` field. When that field is absent, the CLI tries the filename's `YYYY-MM-DD-` prefix. An invalid `created` value suppresses the date. Undated requests and task rows omit the key. Use it for display or ordering in consumers. It has no effect on readiness, output order, or the text report.

## Scaffold records and preview plans

```sh
intake_cli scaffold interview --repo . --slug bookmark --title "Restore bookmark" --scope "Reopening a document" --dry-run
intake_cli scaffold feature-request --repo . --slug restore-bookmark --title "Restore bookmark on reopen" --dry-run
intake_cli compile-plan --repo . --title "Backlog preview" --max-workers 1
```

`scaffold` takes one target repo and defaults to the current directory. It refuses to overwrite a dated record. `--date` overrides today's UTC date. For a new request, `--interview PATH` links its evidence and repeatable `--originates-from ID` links source nodes. The request uses the target repo's template if present and the bundled template otherwise. Fill in the generated request before treating it as intake evidence. The scaffolder links the record from an existing intent map. Use `--intent-map PATH` to select a different map or `--no-intent-map` to skip the update. Add `--json` to a dry run for the planned path, node IDs, and whether it would update the intent map.

`compile-plan` prints Markdown by default. Use `--out PATH` to write the plan or `--json` for units and parked records. The Markdown includes run policy, dependency-ordered units, and open questions. By default, Proposed work can generate research units and the build ceiling for Proposed work is `none`. `--no-proposed-research` disables research units for Proposed work and agent investigations. Set `--allow-proposed-up-to-rev` to an integer from 0 through 5 to allow Proposed candidates at or below that irreversibility level to compile as build units. Use a numeric ceiling only within an authorized run policy. Review the plan and release checks before dispatch. See [the plan and run feature](run-intake-backlog.md).

Use repeatable `--only ID` to select candidates. Set per-node overrides with `--module-map ID=MODULES`, `--check-map 'ID=COMMAND'`, and `--rev-map ID=LEVEL`. The defaults are module `-`, check `just ci`, build irreversibility `1`, and two workers. `--backlog-paths` and `--hard-stops` take comma-separated values for the rendered run policy. `--max-t3-consults` adds a consultation limit. `--include-intake-skeleton` adds an intake unit with the check from `--intake-check`, which defaults to `just check-work-graphs`.

## Run the repository gates

`just check` runs the plugin and template checks, local graph checks and diagnostics tests, Intake CLI tests, Python lint and types, strict docs validation, Sprawl, and stub installer tests. `just ci` runs the same suite. `just docs` rebuilds the docs index and runs the strict graph check. Pytest removes its `tmp_path` fixtures after a session under the repo's `tmp_path_retention_policy = none` setting. The GitHub matrix runs the graph and installer tests on Ubuntu, macOS, and Windows Git Bash with Python 3.13.
