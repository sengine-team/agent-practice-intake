---
Kind: feature
Status: active
Last verified: 2026-12-15
Actors: [human, llm]
Surfaces: [skill]
---

# Capture a request

An owner describes a need and receives a numbered readback linked to the saved evidence.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-15
- **Read when:** Driving, reproducing, or verifying external behavior for Collect Requirements.

## Sub-features

- `feat.capture` (human, llm / skill) Save an observation and file or reuse a Proposed request.
- `feat.resume` (human, llm / skill) Pause an interview and continue from its saved next step.

## How to get to it

Ask the project agent to “collect requirements.” Give it a fragment, dictation or a screenshot. A project-local skill keeps a single-repo interview in that project.

## Driving it

1. Say “Show my last bookmark when I reopen. File a proposal only.” Expect the original quote in the interview and a Proposed request with an observable example.
2. Ask where a document with no bookmark should open and leave the choice open. Expect a question ID linked to the affected request.
3. Pause. Check that the record names the next decision and releases the session. On resume, expect a summary of the saved decision and the same interview when ownership permits.
4. Say that search should feel fast, and give no workload, unit, or threshold. Expect that sentence to stay a goal. Then say a search of 10,000 catalog rows returns in under 200 ms. Expect the acceptance example to name that workload, milliseconds as the unit, and 200 ms as the threshold.
5. On a new feature request, expect a Loop contract with an outcome signal, a proxy, and a proxy-break check. Tolerance, observe window, pause condition, and recovery stay blank until a trial needs them. A compiled plan copies the filled fields onto the unit mapping line.

## Gotchas

Search open interviews and requests before filing. A capture-only instruction can leave a want in the interview. Keep the original observation after a correction.

A Proposed request needs an explicit owner decision for acceptance. Implementation also needs authorization.
