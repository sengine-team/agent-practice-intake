---
Kind: feature
Status: active
Last verified: 2026-12-11
Actors: [human, llm]
Surfaces: [skill]
---

# Update work after a correction

Grooming traces a changed promise to the records and checks that depend on it.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-11
- **Read when:** Driving, reproducing, or verifying external behavior for Groom Backlog.

## Sub-features

- `feat.revise` (human, llm / skill) Revise an existing acceptance example and preserve its source.
- `feat.readiness` (human, llm / skill) Report what can start and what still needs evidence or a decision.

## How to get to it

Ask the agent to “groom the backlog” after correcting an interview or before closing affected work. Give it the changed request ID and the authorized scope.

## Driving it

1. Clarify the bookmark request with “Even when I reopen it tomorrow.” Expect the next-day check on the existing request, alongside a record of the correction.
2. Repeat the review. Count definitions of the request ID. Expect one, with the same Proposed state.
3. Ask what can start. Expect the empty-document decision to stay open. For any waiting task, inspect its release check before declaring it ready.

## Gotchas

Search incoming links, inherited rules and related wording. Stop following a branch when its delivered behavior stays the same.

A missing external record leaves readiness unknown. During a read-only review, report proposed edits.
