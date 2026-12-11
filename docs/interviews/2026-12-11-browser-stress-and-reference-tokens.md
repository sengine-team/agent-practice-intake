---
kind: issue
status: active
last_verified: 2026-12-11
---

# Browser stress fixtures and a reference-to-token example

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Captured
- **Scope:** Future Builds browser stress fixtures and one Architecture reference-to-token example. Hold both until Agent Practice Ops is back up again.
- **Session:** Research brief `b-20261211-1802-7cd4`, Intake dispatch `d-20261211-1811-11fb`.
- **Next step:** Leave the request Proposed. Do not schedule implementation until Agent Practice Ops is back up again.
- **Read when:** Deciding whether to schedule the Builds fixtures or the Architecture example.
- **Search terms:** browser stress, long text, layout shift, reduced motion, reference tokens, Ops

## Coverage

This note records two future items from the 11 December review of the @EXM7777 UI post. The review is brief `b-20261211-1802-7cd4`. Filing them does not accept them. Agent Practice Ops must be back up again before anyone schedules the work.

## Wants

- Builds browser stress fixtures for long text, delayed load, retry, and reduced motion.

  Seed overflow, layout shift, and lost focus. Catch each failure. Repair the behavior under test, keep the seed, and rerun the same fixture. The repaired run should no longer report those failures.

- An Architecture example that turns a visual reference into tokens.

  The example names one visual reference, lists the color, type, and spacing tokens taken from it, and shows one screen that uses those tokens.

## Open questions

No owner decision is pending for this capture. After Agent Practice Ops is back up again, Agent Practice Builds chooses the fixture harness. Agent Practice Architecture chooses the visual reference and the token names.

## Related interviews

The same brief also names three items this note does not file. Writing Code would adapt one themed accessible component. Diagramming would add paired width and state views. Building would compare a reference prompt with a blank prompt under a mask. The brief also says the captured thread supplies no controlled evidence for higher taste, a universal style ban, or a preferred model.

The filed request is [Browser stress fixtures and a reference-to-token example](../feature-requests/2026-12-11-browser-stress-and-reference-tokens.md).

## Log

- 2026-12-11. Captured the two future items from brief `b-20261211-1802-7cd4` (run `d-20261211-1800-8e73`). Dispatch `d-20261211-1811-11fb` says to mark them for after Agent Practice Ops is back up again.

## Work graph

```yaml
- id: intake:obs-browser-stress-fixtures
  kind: observation
  links: {}
- id: intake:obs-architecture-reference-to-token
  kind: observation
  links: {}
- id: intake:obs-hold-until-ops-returns
  kind: observation
  links: {}
```
