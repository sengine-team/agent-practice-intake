---
name: groom-backlog
description: Use after an intake batch, when a requirement or dependency changes, before closing affected implementation work, or for a requested backlog review.
---

# Groom the backlog

Read the [work graph convention](../collect-requirements/references/work-graph.md). Use the existing project issue and spec formats. Work within the authorized repo scope. For the `$CLI` examples, run `uv run --no-project --with jsonschema --with pyyaml python <wrapper>` with the absolute path to `scripts/intake-cli` in this skill's plugin directory. From the Intake checkout the wrapper is `plugin/scripts/intake-cli`. Pass the same repo options to each graph command. Repeat `--repo <path>` for multiple checkouts, use `--family` for the current directory's `family-repos.txt`, or pass `--family-repos <file>` for another list.

1. Run `$CLI validate [--family | --repo <path>...]` first to catch YAML/schema errors, cross-repo duplicate IDs, self-links, dangling links, and containment (`part_of`) or blocking (`blocked_by`) cycles before inspecting individual records.
2. Identify what changed and run `$CLI impact <changed-id...>` to compute reverse links (`originates_from`, `governed_by`, `blocked_by`, `question.affects`), `part_of` descendants, inherited rules, and flagged `in_progress` work deterministically. Complement with targeted wording/code search only for unlinked legacy docs or shared components.
3. For each candidate, test its acceptance example against the new behavior. Keep valid items, revise stale checks, split independent outcomes or link a duplicate to its surviving record using the project's duplicate convention. Preserve the original evidence. For new independent work, file or link a Proposed request (via `$CLI scaffold feature-request`). Reuse an existing ID on reruns.
4. Propagate the review when a revision changes something another item consumes. Stop on branches whose delivered behavior is unchanged. Flag affected work already `in_progress`. Ask the owner about changed product promises or priority choices; capture the question without silently accepting the change.
5. Run `$CLI ready` and `$CLI questions` instead of manually walking blockers and open questions. Inspect acceptance evidence for every `ready_pending_release_check` item before reporting it ready, reassess cancelled prerequisites, and treat missing external records as unknown readiness. Owner acceptance and authorization to implement remain separate. Report open `human_decides`, `assume_pending_override`, and `agent_investigates` questions from `$CLI questions` separately; on answers or overrides, preserve the ID and decision history and rerun `$CLI impact <question-id>`.
6. Save affected records, rerun `$CLI validate`, and verify the project's docs checks. Report what changed, what can start, what is blocked and by which check, and any owner decision. Cite the records. Mark unresolved links or unverified release checks explicitly. During a read-only review report proposed edits instead.
7. Run `$CLI stale --repo <dir> --max-age-days 90` (optional `--as-of YYYY-MM-DD`). Report each aged open request as `close` or `merge`, and list undated open requests separately. Propose only; do not retire or merge without an owner decision.

For a structured readiness report, use `$CLI ready --json`. Read `filing_date` as an optional ISO date on request rows. Use it as filing metadata and keep readiness and priority based on the record and its evidence.
