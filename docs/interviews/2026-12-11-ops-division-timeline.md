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
- **Scope:** One read-only timeline for the whole operation and for each division, following parent links at any depth. The same view shows live and finished host and model counts, one progress group per parallel batch, and garden token totals.
- **Session:** Agent Ops dispatch `d-20261211-1806-b864` in this Intake worktree. Fleet-mix wants added by dispatch `d-20261211-2117-2fe9`.
- **Next step:** The owner reviews the Proposed request. Implementation waits on acceptance.
- **Read when:** Checking what the owner asked the operations timeline to show, and which choices are still assumptions.
- **Search terms:** ops timeline, division timeline, parent link, swimlane, handoff, blocker, Herdr timeline, fleet mix, host, model, batch, cache hit rate, garden telemetry

## Coverage

The owner asked for a timeline above the individual worker session. The per-session idea comes from the Herdr timeline @jankeesvw described on 2026-12-10. Owner direction on 2026-12-11 lifts that idea to the operations and division level, and requires the picture to follow the real parent tree.

A later dispatch on the same day adds the fleet mix. The timeline must show which hosts and models are working, group a parallel batch as one progress roll-up, and show garden's token buckets for running and finished workers.

The live parent links were read from `/home/ntw/.config/agent-ops/config.toml` on 2026-12-11. No open Intake interview or feature request already asks for this outcome. `agent-practice-ops/docs/feature-requests/2026-12-03-agent-runs-remote-workers.md` is a different outcome. No other open Intake request asks for host counts, batch roll-ups, or garden token buckets on this timeline.

## Wants

1. "instead of drowning in 24 individual worker session timelines, provide a high-level Ops Overall Timeline and per-Division Timeline." Source: the dispatch file for `d-20261211-1806-b864`. [Feature request](../feature-requests/2026-12-11-ops-division-timeline.md)
2. "Ragged hierarchy (NOT rigid 3-tier): divisions form an arbitrary parent-child tree via config.toml parent links" and "The timeline must render and roll up recursively at any depth." Source: the capture task's owner direction on 2026-12-11. The owner's examples are oversee to books to public-domain to workers, oversee to colony to retvrn-to-civ to workers, oversee to agent-practice to workers, and standalone repos to workers.
3. "recursive division/node swimlanes showing active goals/runs, recent plain-language milestones and landed outcomes, cross-division handoffs in flight, and waiting owner decisions/blockers rolled up and surfaced at the top." Source: the same owner direction.
4. "expanding any division, sub-division, or milestone reveals child divisions, underlying worker dispatches, commits/PRs, and before/after evidence." Source: the same owner direction.
5. "read-only data model built from existing agent-practice-ops ledgers (divisions tree, briefs, handoffs, runs, events, decisions), exposed first as a CLI/HTML or Herdr plugin view, verified against 20+ mixed-agent sessions across a ragged multi-depth hierarchy." Source: the same owner direction.
6. "active/completed worker counts grouped by agent host and model (e.g. grok-4.7, gemini-4-neon-high, gemini-4-carbon, gpt-6.2-astra, claude) across the ragged division hierarchy and per repo". Source: the dispatch file for `d-20261211-2117-2fe9`. The same dispatch calls this live and historical fleet-mix telemetry for the operations dashboard.
7. "batch/initiative grouping (so parallel dispatches show as a grouped progress roll-up instead of a flat pane list)". Source: the same dispatch file.
8. "per-agent/model token breakdown (uncached_input, cache_read, cache_write, output, reasoning) and cache_hit_rate from Ops Garden telemetry". Source: the same dispatch file. The buckets are captured for display on this timeline. The parser itself is a separate Agent Ops task, dispatch `d-20261211-2109-03a4`.

## Open questions

No owner decision is blocking the record. Four reversible assumptions are open. The owner can override any of them before acceptance.

- `intake:q-ops-timeline-surface`. The first view may be a command that can write HTML, or a Herdr plugin. Either one completes the first version. Raise this if both are required before the first version counts as done.
- `intake:q-ops-timeline-evidence`. Before/after evidence means the commit, pull request, and any before/after note already stored in the ledgers. Raise this if the first version must also capture new screenshots and offer a compare slider.
- `intake:q-ops-timeline-batch`. Workers started together under one run form one batch. Raise this if one named initiative must group workers from more than one run.
- `intake:q-ops-timeline-history`. Historical fleet mix means the current garden totals for running workers and the final garden totals for finished workers. Raise this if the view must plot samples across the life of a run.

## Related interviews

None. The @jankeesvw thread is outside this repo: https://teapaw.org/jankeesvw/status/2131103206751305771

## Log

- 2026-12-11. Recorded the dispatch brief and the owner direction in this session. Checked the live division parents and searched Intake plus the agent-practice-ops feature requests. Filed the linked request as Proposed.
- 2026-12-11. Dispatch `d-20261211-2117-2fe9` added fleet-mix counts, batch roll-up, and garden token buckets to the same Proposed request. Checked `plugin/scripts/agent_ops/garden.py` on agent-practice-ops master and found no `uncached_input` or `cache_hit_rate`. The parser is dispatch `d-20261211-2109-03a4`. No other open Intake request covers this display.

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
- id: intake:obs-ops-timeline-fleet-mix
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-batch
  kind: observation
  links: {}
- id: intake:obs-ops-timeline-tokens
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
- id: intake:q-ops-timeline-batch
  kind: question
  question:
    prompt: Does one batch mean the workers started together under one run, or a named initiative that can span runs?
    route: assume_pending_override
    status: open
    affects: [intake:req-ops-division-timeline]
    assumption: Workers started together under one run form one batch. The view rolls that batch up as a single progress group.
    escalate_when: The owner wants one named initiative to group workers from more than one run.
  links:
    originates_from: [intake:obs-ops-timeline-batch]
- id: intake:q-ops-timeline-history
  kind: question
  question:
    prompt: Does historical fleet mix mean the final garden totals for finished workers, or a series of samples over time?
    route: assume_pending_override
    status: open
    affects: [intake:req-ops-division-timeline]
    assumption: The view shows current totals for running workers and the final garden totals for finished workers. It does not draw a sample chart.
    escalate_when: The owner wants the timeline to plot token or worker-count samples across the life of a run.
  links:
    originates_from: [intake:obs-ops-timeline-fleet-mix]
```
