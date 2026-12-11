---
kind: issue
status: active
level: I1
owner: Public Domain
created: 2026-12-11
last_verified: 2026-12-11
---

# Recheck stale and unchecked Gutenberg titles

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Accepted (2026-12-11, one bounded catch-up)
- **Requester / source:** Owner, Public Domain thread
- **Read when:** running or verifying the bounded Gutenberg HTTPS catch-up.
- **Search terms:** Project Gutenberg, stale HTTPS markers, catch-up, scheduled refresh
- **Relates to:** [Public Domain intake](../interviews/2026-12-11-public-domain-catch-up-and-search.md)

## Summary

Reconcile the Gutenberg titles the last HTTPS refresh left stale or unchecked. Give the owner a receipt that shows which titles cleared and which still need a check.

## User Need / Problem

The Dec 5 catalog cache and manifest agreed on 62,124 English texts. The refresh plan found that 56,638 of 62,027 HTTPS markers advanced. Another 5,389 markers stayed stale. 97 October-listed titles had no marker. A current catalog count alone cannot establish coverage of the book files.

## Proposed Behavior

Recompute the target set and compare it with the 5,486-ID plan baseline. Use the installed HTTPS launcher, the existing catalog, four workers and the normal lock. Start only when the service is idle, the lock is free and at least four hours remain before the next scheduled refresh. Cap the transient run at three hours.

## Acceptance Criteria

1. `intake:ac-gutenberg-catch-up-start` — Record the exact eligible IDs and explain any difference from the plan. Confirm service, lock and timer checks before starting.
2. `intake:ac-gutenberg-catch-up-reconcile` — Verify a fresh HTTPS marker or an explicit journaled mirror skip for every selected ID. A complete run has zero unresolved failures. If errors persist or time runs short, stop and retain completed files. List the exact unresolved IDs. Retry only that subset within the allowed window or defer it to the scheduled scan.

## Non-goals

- Timer, configuration or product changes, pruning, root operations or pushes.
- A full corpus scan or catalog rebuild as a substitute for the targeted recheck.

## Constraints / Compatibility

The scheduled scan remains the fallback. If the next timer is less than four hours away or a refresh already holds the lock, defer and record the reason.

## Evidence / Examples

The [intake interview](../interviews/2026-12-11-public-domain-catch-up-and-search.md) records the owner’s request and continuation. Agent Ops plan `b-20261211-1403-3896` records the baseline and verified launcher selection.

## Alternatives Considered

The weekly scan can handle deferred IDs if the one-off run cannot meet its launch or runtime bounds.

## Open Questions

The delivery worker checks the current selection and available time before launch.

## Handoff Target

Public Domain dispatch `d-20261211-1405-7e66` owns the job under plan `b-20261211-1403-3896`. Close the task using the worker’s receipt and per-ID reconciliation.

Start receipt `b-20261211-1407-e5c2` confirms the worker recomputed 5,486 IDs and checked the service, lock and timer before launch.

## Resolution

The owner authorized the bounded catch-up on Dec 11 and delegated routine decisions. The dispatch owns execution and verification.

## Work graph

```yaml
- id: intake:req-gutenberg-https-catch-up
  kind: request
  links:
    originates_from: [intake:obs-gutenberg-catch-up, intake:obs-public-domain-continue-two-plans]
- id: intake:ac-gutenberg-catch-up-start
  kind: criterion
  check: Reconcile the eligible IDs and confirm the idle service, free lock and four-hour window.
  links:
    part_of: intake:req-gutenberg-https-catch-up
- id: intake:ac-gutenberg-catch-up-reconcile
  kind: criterion
  check: Reconcile every selected ID against markers and journal and name any deferred failures.
  links:
    part_of: intake:req-gutenberg-https-catch-up
- id: intake:task-gutenberg-https-catch-up
  kind: task
  state: in_progress
  check: Dispatch receipt shows the launch checks, bounded run and final per-ID outcomes, or the exact unmet launch condition.
  links:
    part_of: intake:req-gutenberg-https-catch-up
    governed_by: [intake:ac-gutenberg-catch-up-start, intake:ac-gutenberg-catch-up-reconcile]
```
