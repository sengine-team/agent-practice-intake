---
kind: issue
status: active
last_verified: 2026-12-11
---

# Gutenberg catch-up and Google Groups archive search

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Completed for the original two requests
- **Scope:** Gutenberg Corpus and Standard Ebooks Google Groups archive
- **Session:** Public Domain lead, Codex session `01a26111-9824-7c71-bed4-aa82e8d90fe6`
- **Next step:** Follow the two existing worker dispatches and check their completion receipts.
- **Search terms:** Gutenberg, HTTPS catch-up, Google Groups, archive compression, FTS5, corpus status

## Coverage

The owner authorized a bounded Gutenberg catch-up and a scratch test of compressed archive search. This readback records both routes and their completion checks.

## Wants

1. **See the current catalog and daemon status.** At 13:52 UTC, the owner asked to “report on the daemons and current catalog state.” The lead reported counts, recent runs and failures across Gutenberg, Standard Ebooks, Google Groups and PGDP. At 13:53, the owner suggested this “probably should be at tool.” The lead suggested a read-only `corpus status` command.
2. **Catch up Gutenberg.** At 13:59 UTC the owner asked “sounds like PG needs catch up runs?” A run receipt should account for each selected book with a fresh check marker, an explicit mirror skip or a named deferred failure. See the [Gutenberg catch-up request](../feature-requests/2026-12-11-gutenberg-https-catch-up.md).
3. **Make the Google Groups archive smaller and easy to search.** In the same message, the owner asked for a “more compressed but easily searchable format” and suggested DuckDB or SQLite with semantic search. A scratch prototype should demonstrate searchable citations and byte-exact restores. It should then report the measured size and speed tradeoffs. See the [Google Groups archive request](../feature-requests/2026-12-11-google-groups-search-prototype.md).
4. **Plan both jobs, then proceed.** At 14:00 UTC, the owner said “lets plan those out. send agents.” The lead returned both plans at 14:03. At 14:05, the owner said “continue work, you don't nee me for decisions” and asked for formal intake and a separate Garden review. That continuation authorized the two scoped jobs and delegated routine decisions. The recorded bounds and checks come from the plans and dispatches.

## Open questions

No routine owner decision is pending for the original pair. The workers will check the live Gutenberg launch conditions and which comparison tools are available offline. Their receipts will record any limits and deferred work.

## Related interviews

The owner made the status tool an explicit third request at 14:06 UTC and clarified “not just pgdp!” at 14:07. Handoff `h-20261211-1407-3f24` carries that later scope and its private Obsidian deliverable.

## Log

- **2026-12-11:** Checked the owner messages at 13:52–14:07 UTC in the Public Domain lead transcript against readback `b-20261211-1406-b086`, the two plan briefs and their dispatches. Intake handoff `h-20261211-1405-9fba` also routes the process review to a separate Garden worker.
- **2026-12-11:** Searched Intake interviews, requests and work-graph records, plus relevant Gutenberg, archive and research docs. The Gutenberg storage migration and Google Groups downloader and offline research plans cover adjacent work. The two existing Agent Ops plans remain the delivery references for the two new Intake requests. Both workers were already routed.

## Work graph

```yaml
- id: intake:obs-public-domain-daemon-report
  kind: observation
  links: {}
- id: intake:obs-gutenberg-catch-up
  kind: observation
  links: {}
- id: intake:obs-google-groups-compressed-search
  kind: observation
  links: {}
- id: intake:obs-public-domain-continue-two-plans
  kind: observation
  links: {}
```
