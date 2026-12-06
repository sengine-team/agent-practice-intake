---
kind: issue
status: active
last_verified: 2026-12-05
---
# Review requirements collected from conversation

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Feature request
- **Request state:** Proposed
- **Requester / source:** Owner, intake interview

## Summary

An owner can describe an idea or comment on a UI and read back what the agent understood.

## User Need / Problem

The owner wants to speak naturally and review an editable interpretation.

## Proposed Behavior

Collect fragments as they arrive. Return a short written list when the owner is ready to review.

## Acceptance Criteria

1. A new idea can enter intake before any existing workflow or incident exists.
2. A UI comment can be saved with its screen, action and observed difficulty when supplied. Unknown details remain open.
3. A correction to one item updates that item and preserves the owner's original evidence.
4. Pausing and resuming keeps decisions and open questions. A readback leaves each new request Proposed until the owner chooses.

## Non-goals

Building a speech recognizer or automatically scheduling implementation.

## Constraints / Compatibility

Accept existing Voxtype chat input and typed input.

## Evidence / Examples

[Owner interview](../interviews/2026-12-05-intake-feedback.md)

## Alternatives Considered

Spoken playback remains available if requested.

## Open Questions

How well does the first readback work on real commentary?

## Handoff Target

Try the collect-requirements skill on the next owner input, then revise the processing workflow from that result.
