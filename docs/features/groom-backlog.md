---
Kind: feature
Status: active
Last verified: 2026-12-15
Actors: [human, llm]
Surfaces: [skill, cli]
---

# Update work after a correction

Grooming traces a changed promise to the records and checks that depend on it.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-15
- **Read when:** Driving, reproducing, or verifying external behavior for Groom Backlog.

## Sub-features

- `feat.revise` (human, llm / skill) Revise an existing acceptance example and preserve its source.
- `feat.readiness` (human, llm / skill) Report what can start and what still needs evidence or a decision.
- `feat.stale` (human, llm / skill, cli) Propose close or merge for an open request older than the filing-date window.

## How to get to it

Ask the agent to “groom the backlog” after correcting an interview or before closing affected work. Give it the changed request ID and the authorized scope.

## Driving it

1. Clarify the bookmark request with “Even when I reopen it tomorrow.” Expect the next-day check on the existing request, alongside a record of the correction.
2. Repeat the review. Count definitions of the request ID. Expect one, with the same Proposed state.
3. Ask what can start. Expect the empty-document decision to stay open. For any waiting task, inspect its release check before declaring it ready.
4. Ask for the stale pass. Expect each open request older than 90 days to be proposed as close, or as merge into a newer linked request. Expect an undated open request to be listed and not aged. Expect the records themselves to stay unchanged until an owner accepts a proposal.

## Gotchas

Search incoming links, inherited rules and related wording. Stop following a branch when its delivered behavior stays the same.

A missing external record leaves readiness unknown. During a read-only review, report proposed edits.

The stale pass proposes close or merge. It does not retire a record or change its request state.
