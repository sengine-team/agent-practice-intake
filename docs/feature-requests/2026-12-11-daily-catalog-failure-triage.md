---
kind: issue
status: active
level: I1
owner: Public Domain
created: 2026-12-11
last_verified: 2026-12-11
---

# Triage Public Domain catalog failures daily

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Unset
- **Requester / source:** Owner via Agent Ops handoff `h-20261211-1408-b7b4`
- **Read when:** Designing, implementing, scheduling, or verifying catalog failure triage.
- **Search terms:** daily triage, catalog failures, offline, broken book, upstream PR
- **Relates to:** [Daily catalog failure triage interview](../interviews/2026-12-11-public-domain-catalog-failure-triage.md)

## Summary

The owner wants a daily check that finds and explains failures across the Public Domain catalog. The tool does routine classification and uses a small model to help escalate ambiguous cases. Only the owner may file an upstream pull request.

## User Need / Problem

The owner needs to see which failures require attention and what evidence supports that judgment. The scope covers Gutenberg, Standard Ebooks source and EPUB/Calibre, the Standard Ebooks Google Groups archive, and PGDP, including backfill where evidenced.

## Proposed Behavior

Read the available refresh and validation evidence. Use deterministic checks for routine failures. The local report shows the affected source, failure, and evidence. Use a bounded model step for ambiguous cases. If the model is unavailable or the evidence remains inconclusive, preserve the evidence and escalate the uncertainty.

Offer the owner an upstream PR option privately only after evidence confirms a broken book. The owner alone decides and files. Apply this constraint to every run, including retries, model suggestions, and follow-up agents. The workflow performs no external writes.

## Acceptance Criteria

1. `intake:ac-catalog-triage-daily`. After the morning refreshes, a scheduled run reports on each catalog source. An offline host or missing or stale refresh evidence yields an explicit incomplete result. If the previous triage report is missing, record that gap and assess the current evidence. Runs do not overlap.
2. `intake:ac-catalog-triage-classify`. Given a known refresh timeout and a successful retry, the tool reports the timeout and recovery with evidence, without invoking a model. Given an unexplained validation failure, the tool sends only that case through bounded model escalation. If the model is unavailable or inconclusive, the case remains unresolved and visible.
3. `intake:ac-catalog-triage-owner-pr`. Given a reproduced book defect with evidence tying it to the upstream book, the report identifies the book, cites the evidence, and offers the owner the option to file. A local conversion error, stale input, or model suspicion alone produces no PR option. In all cases, a test checks that neither the tool nor any delegated step attempts an external write, including opening a draft PR.

## Non-goals

- Upstream filing, publishing, or automated fixes.
- Gutenberg catch-up, the Google Groups search prototype, and the read-only status report each have their own intake scope.

## Constraints / Compatibility

Keep the existing refresh timers. Coordinate private Obsidian reporting with the catalog status worker so one writer owns each report. The owner delegated routine implementation decisions. Use existing evidence for the proof. Give Sys the working command and acceptance receipt before activating the daily timer.

## Evidence / Examples

- [Owner wording and scope](../interviews/2026-12-11-public-domain-catalog-failure-triage.md)
- Public Domain implementation brief `b-20261211-1408-9723` and Sys scheduling handoff `h-20261211-1408-0e41`.

## Alternatives Considered

- Sending every failure to a model would add model work to cases with known signatures. The owner asked for a tool with a small escalation step.

## Open Questions

No open owner decision. Public Domain and Sys are settling the routine schedule and implementation details.

## Handoff Target

Public Domain worker `ao-corpus-failure-triage-c35f` owns the tool and classification proof. Sys owns the scheduling plan and activation after that proof. Share the criteria with both teams through the existing handoffs. Send the separate triage request and its owner-only PR constraint to the Garden worker on `h-20261211-1405-9fba`. The Garden worker uses them for the intake review.

## Resolution

_Proposed._ Public Domain implementation is already routed. The daily timer still needs the working proof and exact command.

## Work graph

```yaml
- id: intake:req-daily-catalog-failure-triage
  kind: request
  links:
    originates_from: [intake:obs-daily-catalog-failure-triage, intake:obs-catalog-triage-owner-files-pr]
    governed_by: [intake:rule-catalog-triage-owner-files-pr]
- id: intake:rule-catalog-triage-owner-files-pr
  kind: rule
  links:
    originates_from: [intake:obs-catalog-triage-owner-files-pr]
- id: intake:ac-catalog-triage-daily
  kind: criterion
  check: Verify all sources, missing evidence or prior report, offline handling, and non-overlap in scheduled runs.
  links:
    part_of: intake:req-daily-catalog-failure-triage
- id: intake:ac-catalog-triage-classify
  kind: criterion
  check: Exercise a known timeout, an ambiguous failure, and an unavailable or inconclusive model.
  links:
    part_of: intake:req-daily-catalog-failure-triage
- id: intake:ac-catalog-triage-owner-pr
  kind: criterion
  check: Check confirmed and unconfirmed book failures and verify zero external write attempts.
  links:
    part_of: intake:req-daily-catalog-failure-triage
```
