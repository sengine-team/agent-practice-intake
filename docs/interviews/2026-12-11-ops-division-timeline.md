---
kind: issue
status: active
last_verified: 2026-12-11
---

# Ops overall and division timeline

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Complete
- **Scope:** One read-only timeline for the whole operation and for each division, following parent links at any depth.
- **Session:** Agent Ops dispatch `d-20261211-1806-b864` in this Intake worktree.
- **Next step:** The owner reviews the Proposed request. Implementation waits on acceptance.
- **Read when:** Checking what the owner asked the operations timeline to show, and which choices are still assumptions.
- **Search terms:** ops timeline, division timeline, parent link, swimlane, handoff, blocker, Herdr timeline

## Coverage

The owner asked for a timeline above the individual worker session. The per-session idea comes from the Herdr timeline @jankeesvw described on 2026-12-10. Owner direction on 2026-12-11 lifts that idea to the operations and division level, and requires the picture to follow the real parent tree.

The live parent links were read from `/home/ntw/.config/agent-ops/config.toml` on 2026-12-11. No open Intake interview or feature request already asks for this outcome. `agent-practice-ops/docs/feature-requests/2026-12-03-agent-runs-remote-workers.md` is a different outcome.

## Wants

1. "instead of drowning in 24 individual worker session timelines, provide a high-level Ops Overall Timeline and per-Division Timeline." Source: the dispatch file for `d-20261211-1806-b864`. [Feature request](../feature-requests/2026-12-11-ops-division-timeline.md)
2. "Ragged hierarchy (NOT rigid 3-tier): divisions form an arbitrary parent-child tree via config.toml parent links" and "The timeline must render and roll up recursively at any depth." Source: the capture task's owner direction on 2026-12-11. The owner's examples are oversee to books to public-domain to workers, oversee to colony to retvrn-to-civ to workers, oversee to agent-practice to workers, and standalone repos to workers.
3. "recursive division/node swimlanes showing active goals/runs, recent plain-language milestones and landed outcomes, cross-division handoffs in flight, and waiting owner decisions/blockers rolled up and surfaced at the top." Source: the same owner direction.
4. "expanding any division, sub-division, or milestone reveals child divisions, underlying worker dispatches, commits/PRs, and before/after evidence." Source: the same owner direction.
5. "read-only data model built from existing agent-practice-ops ledgers (divisions tree, briefs, handoffs, runs, events, decisions), exposed first as a CLI/HTML or Herdr plugin view, verified against 20+ mixed-agent sessions across a ragged multi-depth hierarchy." Source: the same owner direction.

## Open questions

No owner decision is blocking the record. Two reversible assumptions are open. The owner can override either before acceptance.

- `intake:q-ops-timeline-surface`. The first view may be a command that can write HTML, or a Herdr plugin. Either one completes the first version. Raise this if both are required before the first version counts as done.
- `intake:q-ops-timeline-evidence`. Before/after evidence means the commit, pull request, and any before/after note already stored in the ledgers. Raise this if the first version must also capture new screenshots and offer a compare slider.

## Related interviews

None. The @jankeesvw thread is outside this repo: https://teapaw.org/jankeesvw/status/2131103206751305771

## Log

- 2026-12-11. Recorded the dispatch brief and the owner direction in this session. Checked the live division parents and searched Intake plus the agent-practice-ops feature requests. Filed the linked request as Proposed.

## Work graph

```yaml
- id: intake:obs-ops-timeline-sessions
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-ragged
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-top
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-drilldown
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-ledgers
  kind: observation
  links: {}
- id: intake:q-ops-timeline-surface
  kind: question
  question:
    prompt: Which single view completes the first version, a command that can write HTML or a Herdr plugin?
    route: assume_pending_override
    status: open
    affects: [intake:req-ops-division-timeline]
    assumption: Either view completes the first version. The command is the default if nobody chooses.
    escalate_when: The owner requires both views before the first version counts as done.
  links:
    originates_from: [intake:obs-ops-timeline-ledgers]
- id: intake:q-ops-timeline-evidence
  kind: question
  question:
    prompt: Does before/after evidence mean notes and diffs already in the ledgers, or new screenshot capture with a compare slider?
    route: assume_pending_override
    status: open
    affects: [intake:req-ops-division-timeline]
    assumption: The first version shows commits, pull requests, and before/after notes the ledgers already store.
    escalate_when: The owner requires new screenshot capture and a compare slider in the first version.
  links:
    originates_from: [intake:obs-ops-timeline-drilldown]
```
