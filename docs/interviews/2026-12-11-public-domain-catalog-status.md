---
kind: issue
status: active
last_verified: 2026-12-11
---

# Owner request for unified Public Domain catalog status

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Complete
- **Scope:** Read-only corpus status and a verified private Obsidian report.
- **Session:** Agent Ops handoff `h-20261211-1407-3f24`, Intake dispatch `d-20261211-1408-5af7`.
- **Next step:** Public Domain implements and verifies the linked request in its existing dispatch.
- **Read when:** Confirming what the owner asked the Public Domain status tool and report to cover.
- **Search terms:** corpus status, Current Public Domain catalog status, Gutenberg, Standard Ebooks, Calibre, Google Groups, PGDP, backfill, Obsidian.

## Coverage

The owner asked to build the unified corpus status tool and publish its verified report in private Obsidian. The status tool had been discussed as an idea in the earlier Intake handoff. The follow-up authorized implementation and corrected the scope to cover all the catalog feeds.

## Wants

1. Run one read-only command to see counts, schedules, latest attempt and latest success, partial failures, freshness, and source evidence. The handoff records the owner's correction as “not just pgdp.” Cover Gutenberg, Standard Ebooks source and EPUB/Calibre, Standard Ebooks Google Groups, and PGDP. Include PGDP backfill when evidence supports it.
2. Open the same verified report in Obsidian under the title **Current Public Domain catalog status**. This request calls for one publication and leaves recurring scheduling outside its scope.

Public Domain owns implementation and coordinates with Sys and Standard Ebooks. The owner delegated routine decisions. [Feature request and checks](../feature-requests/2026-12-11-public-domain-catalog-status.md)

## Open questions

No owner decision is pending. The implementation and evidence handoffs own source verification.

## Related interviews

Earlier Intake handoff `h-20261211-1405-9fba` covers the separate Gutenberg catch-up and Google Groups archive prototype. Later Intake handoff `h-20261211-1408-b7b4` covers daily failure triage. Each has its own outcome and verification.

## Log

- 2026-12-11. Recorded the request and scope correction from Agent Ops handoff `h-20261211-1407-3f24`. Matched it to Public Domain dispatch `d-20261211-1407-03b8`.

## Work graph

```yaml
- id: intake:obs-public-domain-catalog-status
  kind: observation
  links: {}
- id: intake:obs-public-domain-catalog-report
  kind: observation
  links: {}
```
