---
kind: issue
status: active
last_verified: 2026-12-11
---

# Public Domain daily catalog failure triage

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Captured
- **Scope:** Daily failure triage across the Public Domain catalog.
- **Session:** Agent Ops handoff `h-20261211-1408-b7b4`, Intake dispatch `d-20261211-1408-cee5`.
- **Next step:** Public Domain supplies classification evidence to Sys for the daily schedule.
- **Read when:** Reviewing daily catalog failures, model escalation, or upstream PR authority.
- **Search terms:** catalog, daily failure triage, Gutenberg, Standard Ebooks, Google Groups, PGDP, upstream PR

## Coverage

Run daily triage across Project Gutenberg, Standard Ebooks source and EPUB/Calibre, the Standard Ebooks Google Groups archive, and Distributed Proofreaders (PGDP), including backfill where evidence exists. The source is the owner's triage handoff, `h-20261211-1408-b7b4`, and the catalog scope in `h-20261211-1407-3f24`.

## Wants

- “mostly a tool with a little simple LLM that escalates”

  The tool checks routine failures with deterministic rules and uses a small model for ambiguous cases. The owner can see the evidence that led to an escalation.
- “offer owner an option to file upstream PR if a broken book is confirmed; never file them yourself, EVER”

  The report offers the option privately when evidence confirms a broken book. The owner alone decides whether to file and files any PR. The workflow makes no external writes.

## Open questions

The owner delegated routine implementation decisions. Public Domain and Sys can settle the exact run time, model limits, and private reporting format. Escalate only choices that would change the promised behavior or require authority beyond this workflow.

## Related interviews

The earlier Public Domain intake handoff `h-20261211-1405-9fba` covers Gutenberg catch-up and Google Groups search. Handoff `h-20261211-1407-3f24` adds the read-only catalog status tool and private Obsidian report. Daily triage can use the same evidence and has its own schedule and acceptance checks in the [daily triage request](../feature-requests/2026-12-11-daily-catalog-failure-triage.md).

## Log

- 2026-12-11. Captured the daily triage and PR constraints from the handoff. Public Domain brief `b-20261211-1408-9723` records implementation in progress. Sys handoff `h-20261211-1408-0e41` covers scheduling after the working proof.

## Work graph

```yaml
- id: intake:obs-daily-catalog-failure-triage
  kind: observation
  links: {}
- id: intake:obs-catalog-triage-owner-files-pr
  kind: observation
  links: {}
```
