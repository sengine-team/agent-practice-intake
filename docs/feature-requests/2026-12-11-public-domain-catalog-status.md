---
status: active
owner: Public Domain
created: 2026-12-11
last_verified: 2026-12-11
kind: issue
level: I1
---

# Check every Public Domain catalog feed and open the verified report in Obsidian

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Accepted (2026-12-11)
- **Priority:** Unranked
- **Requester / source:** Owner, Agent Ops handoff `h-20261211-1407-3f24`.
- **Read when:** Implementing, verifying, or operating the unified corpus status command and private report.
- **Search terms:** corpus status, Current Public Domain catalog status, Gutenberg, Standard Ebooks, EPUB, Calibre, Google Groups, PGDP, backfill, Obsidian.
- **Relates to:** [Owner request and scope correction](../interviews/2026-12-11-public-domain-catalog-status.md)

## Summary

The operator needs one read-only status command for all Public Domain catalog feeds. The owner also wants the same verified snapshot in private Obsidian under **Current Public Domain catalog status**.

## User Need / Problem

The operator needs to tell which catalogs are current, which refreshes are due, and whether a recent run left gaps. The operator needs source evidence to verify each result and a saved report to revisit the same snapshot.

## Proposed Behavior

The command reads existing local evidence and produces a timestamped Markdown report. It covers Project Gutenberg, the Standard Ebooks source mirror, Standard Ebooks EPUB builds and Calibre imports, the Standard Ebooks Google Groups archive, and Distributed Proofreaders (PGDP). Include PGDP backfill when local evidence supports it.

For each feed, show counts with units, the schedule and next run when available, the latest attempt and success, and any partial failures. Show data freshness separately from job timestamps. Cite the files or logs behind the result and mark unavailable values as unknown with the reason.

## Acceptance Criteria

1. **Read every feed.** Run the command on the intended host and confirm it covers every feed above. Compare counts and units, schedules, latest attempts and successes, and freshness with the cited sources. Verify PGDP backfill where there is evidence. Confirm that collection uses read-only interfaces and leaves catalog and service state unchanged.
2. **Show incomplete runs and data gaps.** Exercise a newer attempt with partial failures after an older success. Both runs and the failures must be visible, and freshness must reflect the data timestamp. Exercise a missing source and check that it shows as unknown while other feeds still report. Distinguish in-progress work, stale data, and unavailable evidence.
3. **Open the verified report.** After a host smoke test, publish the verified command output to the private Obsidian note. Open the note and compare the report body with that saved output, including its timestamp, counts, failures, and evidence links or references.

## Non-goals

- A recurring report or changes to mirror timers and production mirror runtimes.
- Gutenberg catch-up, the Google Groups archive prototype, or daily failure triage.
- Public publishing or external sends.

## Constraints / Compatibility

Use the corpus readers and service evidence already available. Keep vault writing separate from status collection. The assigned Codex worker publishes through the vault CLI as `agent:codex`. Preserve unrelated note content. Run the vault check and commit the scoped note update. Public Domain can settle routine implementation details.

## Evidence / Examples

- The Intake handoff records the owner authorization and the scope correction. [Owner request](../interviews/2026-12-11-public-domain-catalog-status.md)
- Proposed failure example. The latest Calibre import has item errors after a successful import yesterday. The report shows today's partial attempt and yesterday's success. It also shows the data timestamp and import evidence. Other feeds remain visible.
- Proposed missing evidence example. If a PGDP backfill record is unavailable, show the evidence gap. A missing record does not establish a backfill count of zero.

## Alternatives Considered

The earlier Intake handoff treated the status command as a discussed idea. The owner later requested implementation and expanded the scope beyond PGDP.

## Open Questions

No owner decision is pending. Sys and Standard Ebooks are verifying which local sources support each field.

## Handoff Target

Public Domain owns delivery in `public-domain-mirror-tool` through Agent Ops dispatch `d-20261211-1407-03b8`. The dispatch covers the command, host verification, and private publication. Attach the implementation record, command invocation, verification result, and vault note location when available.

- Sys handoff `h-20261211-1407-f7ab` covers PGDP mirror and backfill evidence, local directories versus indexed records, and host service schedules and outcomes.
- Standard Ebooks handoff `h-20261211-1407-c669` covers source refresh, EPUB builds, Calibre imports, and Google Groups archival. It supplies counts, timestamps, and failure evidence.

Both handoffs inform verification. The active dispatch can publish an initial snapshot with evidence gaps shown explicitly while source receipts are pending.

## Resolution

The owner authorized implementation on 2026-12-11. The delivery dispatch is active. The host smoke test and private report comparison are pending in Public Domain.

## Work graph

```yaml
- id: intake:req-public-domain-catalog-status
  kind: request
  links:
    originates_from:
      - intake:obs-public-domain-catalog-status
      - intake:obs-public-domain-catalog-report
- id: intake:ac-public-domain-catalog-coverage
  kind: criterion
  check: Run the read-only command and compare every feed and reported field with its source.
  links:
    part_of: intake:req-public-domain-catalog-status
- id: intake:ac-public-domain-catalog-failures
  kind: criterion
  check: Verify distinct run and freshness states with partial failure and missing evidence examples.
  links:
    part_of: intake:req-public-domain-catalog-status
- id: intake:ac-public-domain-catalog-report
  kind: criterion
  check: Open the private Obsidian note and compare the report body with the verified command output.
  links:
    part_of: intake:req-public-domain-catalog-status
- id: intake:task-public-domain-catalog-command
  kind: task
  state: in_progress
  check: Record the actual invocation and evidence for coverage and failure cases.
  links:
    part_of: intake:req-public-domain-catalog-status
    governed_by:
      - intake:ac-public-domain-catalog-coverage
      - intake:ac-public-domain-catalog-failures
- id: intake:task-public-domain-catalog-publication
  kind: task
  state: open
  check: Record the private note location and successful comparison with the saved output.
  links:
    part_of: intake:req-public-domain-catalog-status
    governed_by: [intake:ac-public-domain-catalog-report]
    blocked_by:
      - target: intake:task-public-domain-catalog-command
        release_check: A host smoke test yields a verified report with any evidence gaps named.
```
