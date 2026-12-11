---
status: active
owner: agent-practice
created: 2026-12-11
last_verified: 2026-12-11
kind: issue
level: I1
---

# See the whole operation on one timeline that follows the division tree

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Unranked
- **Requester / source:** Owner direction 2026-12-11, Agent Ops dispatch `d-20261211-1806-b864`.
- **Read when:** Deciding, designing, or implementing the operations and division timeline.
- **Search terms:** ops timeline, division timeline, parent link, swimlane, handoff, blocker, milestone, Herdr
- **Relates to:** [Owner direction](../interviews/2026-12-11-ops-division-timeline.md)

## Summary

The owner needs one timeline for the whole operation and one timeline for each division. The tree follows each division's parent link, at whatever depth that link creates. The view reads the ledgers Agent Ops already keeps, and it does not write them.

## User Need / Problem

- **Who:** The owner, watching many agent sessions across divisions.
- **Current friction:** A per-session Herdr timeline shows one session. It does not roll nested divisions up, and it does not put in-flight handoffs or waiting decisions in one place.
- **Desired outcome:** Open the overall timeline and see every division node, including nested divisions and standalone repos. Waiting decisions and blockers sit at the top. Expand a node only when the dispatch, commit, or evidence underneath is needed.

## Proposed Behavior

The timeline reads the division tree, briefs, handoffs, runs, events, and decisions. It does not write those ledgers.

Each division may name a parent in the Agent Ops config. The picture nests by that link. Oversee is the overall view above the roots. It is not a parent entry in the config. A repo that matches no division appears as its own node, with its workers underneath.

On 2026-12-11 the live tree is already uneven. `books` contains `public-domain`, which contains `pdomain` and `standard-ebooks`. `books` also contains `series-engine`. `colony` contains `retvrn-to-civ`. `agent-practice` has no parent and no child division. `sys` contains `herdr` and `catholic-desktop`. `household` contains `finance`.

A milestone recorded on a node also appears on every ancestor, up through the overall view. The same rollup applies to active goals and runs, landed outcomes, handoffs still in flight, and waiting decisions or blockers.

The top of the overall view lists waiting owner decisions and blockers from the whole tree. They stay visible while the division that filed them is collapsed.

Expanding a division, a nested division, or a milestone shows the child divisions and the worker dispatches under that node. It also shows the commits and pull requests tied to that work, and the before/after evidence already recorded for it.

The first version exposes this model through one view. That view is a command that can also write HTML, or a Herdr plugin. One of those is enough.

A check of the first version uses 20 or more sessions from more than one agent, on a tree that is deeper in some branches than in others.

## Acceptance Criteria

1. **Roll up any depth.** Render a tree that includes `books` to `public-domain` to `pdomain`, `colony` to `retvrn-to-civ`, `agent-practice` with workers and no child division, and one standalone repo. A milestone that exists only on `pdomain` appears on `pdomain`, `public-domain`, `books`, and the overall view. A milestone on `series-engine` appears on `series-engine` and `books`. It does not appear on `public-domain`.
2. **Show the top view.** On that tree, the overall view shows an active goal or run, a recent milestone in plain language, and a landed outcome. It also shows a handoff that is still in flight between two divisions, and a waiting decision or blocker. The waiting item is visible at the top of the view while its division is collapsed.
3. **Drill down on demand.** Expand a division, then a child division, then a milestone. The expansion shows the child division, at least one worker dispatch, a commit or pull request for that work, and the before/after evidence recorded for it. A collapsed lane does not have to show that detail.
4. **Leave the ledgers unchanged.** Run the view against a copy of the division tree, briefs, handoffs, runs, events, and decisions. The files match afterward. The sample contains 20 or more sessions and more than one agent kind, and it covers the depths in criterion 1.

## Non-goals

- Building or replacing the per-session Herdr timeline, its screenshot capture, or its summary card.
- Writing briefs, handoffs, runs, events, or decisions from this view.
- Requiring both a command-line view and a Herdr plugin in the first version.
- Treating oversee, one division, and workers as the only allowed shape.

## Constraints / Compatibility

The parent links in the owner config remain the tree. The view does not keep a second hierarchy.

Garden digests, division briefs, and the existing division workspaces keep their current jobs. This view only reads them.

Standalone repos stay visible. A division with no parent stays a root under the overall view.

This request stays Proposed until the owner accepts it.

## Evidence / Examples

The dispatch file for `d-20261211-1806-b864` states the owner goal as a high-level operations timeline and a per-division timeline, "instead of drowning in 24 individual worker session timelines."

The capture task's owner direction on 2026-12-11 adds the tree shape. Those words are: "Ragged hierarchy (NOT rigid 3-tier): divisions form an arbitrary parent-child tree via config.toml parent links". The same direction says: "The timeline must render and roll up recursively at any depth." The stated examples are oversee to books to public-domain to workers, oversee to colony to retvrn-to-civ to workers, oversee to agent-practice to workers, and standalone repos to workers.

The public thread by @jankeesvw on 2026-12-10 is the per-session timeline this request starts from. It describes 20 or more agents in Herdr, one session's turns and screenshots, and a before/after compare. Thread: https://teapaw.org/jankeesvw/status/2131103206751305771

The parent links named above were read from `/home/ntw/.config/agent-ops/config.toml` on 2026-12-11. The interview records the search for an existing request. [Owner direction](../interviews/2026-12-11-ops-division-timeline.md)

Worked example. A landed outcome recorded only under `pdomain` shows on `pdomain`, on `public-domain`, on `books`, and on the overall timeline. A blocker filed on `retvrn-to-civ` shows in the top waiting list and on `colony`. A resolved brief drops out of that waiting list.

## Alternatives Considered

1. **Per-session timeline only.** It answers what one session did. It does not roll a division tree up to an overall view.
2. **Garden digest as the timeline.** Garden already groups open briefs by division. It is a report, not a nested swimlane that expands to dispatches, commits, and evidence.
3. **A fixed three-level picture.** The live tree is already deeper than that on the books side and shallower on agent-practice. The owner rejected a fixed three-level picture on 2026-12-11.

## Open Questions

- `intake:q-ops-timeline-surface`. The first view may be a command that can write HTML, or a Herdr plugin. Assumption: either one completes the first version. The command is the default if nobody chooses. Raise this to the owner if both views are required before the first version counts as done.
- `intake:q-ops-timeline-evidence`. Assumption: before/after evidence means the commit, pull request, and any before/after note already stored in the ledgers. Raise this to the owner if the first version must also capture new screenshots and offer a compare slider.

Both questions live on the interview record.

## Handoff Target

When the owner accepts this request, write a spec in agent-practice-ops for the read-only model and the first view. If that view is a Herdr plugin, also file a child request in the Herdr repo and keep the end-to-end checks on this request. Leave this target empty until acceptance.

## Resolution

_Proposed._ The owner has not accepted implementation.

## Work graph

```yaml
- id: intake:req-ops-division-timeline
  kind: request
  links:
    originates_from:
      - intake:obs-ops-timeline-sessions
      - intake:obs-ops-timeline-ragged
      - intake:obs-ops-timeline-top
      - intake:obs-ops-timeline-drilldown
      - intake:obs-ops-timeline-ledgers
- id: intake:ac-ops-timeline-rollup
  kind: criterion
  check: A pdomain-only milestone appears on pdomain, public-domain, books, and the overall view, and a series-engine milestone does not appear on public-domain.
  links:
    part_of: intake:req-ops-division-timeline
- id: intake:ac-ops-timeline-top
  kind: criterion
  check: The collapsed overall view shows an active goal or run, a plain-language milestone, a landed outcome, a cross-division handoff still in flight, and a waiting decision or blocker at the top.
  links:
    part_of: intake:req-ops-division-timeline
- id: intake:ac-ops-timeline-drilldown
  kind: criterion
  check: Expanding a division, a child division, and a milestone shows the child, a worker dispatch, a commit or pull request, and the recorded before/after evidence.
  links:
    part_of: intake:req-ops-division-timeline
- id: intake:ac-ops-timeline-readonly
  kind: criterion
  check: A read-only run over 20 or more mixed-agent sessions on the ragged tree leaves the ledger files unchanged.
  links:
    part_of: intake:req-ops-division-timeline
```
