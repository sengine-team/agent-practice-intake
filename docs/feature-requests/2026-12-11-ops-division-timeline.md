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
- **Requester / source:** Owner direction 2026-12-11, Agent Ops dispatch `d-20261211-1806-b864`. Fleet-mix display added by dispatch `d-20261211-2117-2fe9`.
- **Read when:** Deciding, designing, or implementing the operations and division timeline, including host and model counts, batch progress, and garden token totals.
- **Search terms:** ops timeline, division timeline, parent link, swimlane, handoff, blocker, milestone, Herdr, fleet mix, host, model, batch, cache hit rate, garden telemetry
- **Relates to:** [Owner direction](../interviews/2026-12-11-ops-division-timeline.md)

## Summary

The owner needs one timeline for the whole operation and one timeline for each division. The same view shows the live mix of agent hosts and models, the progress of a parallel batch, and the token totals garden has recorded. The tree follows each division's parent link, at whatever depth that link creates. The view reads the ledgers Agent Ops already keeps, and the garden telemetry record. It does not write those ledgers.

## User Need / Problem

- **Who:** The owner, watching many agent sessions across divisions.
- **Current friction:** A per-session Herdr timeline shows one session. It does not roll nested divisions up, and it does not put in-flight handoffs or waiting decisions in one place. A flat list of panes also hides which hosts and models are busy, and it hides the token totals for a worker after that worker finishes.
- **Desired outcome:** Open the overall timeline and see every division node, including nested divisions and standalone repos. Waiting decisions and blockers sit at the top. Expand a node only when the dispatch, commit, or evidence underneath is needed. The same view shows active and completed counts by host and by model, one progress group for a parallel batch, and garden's token buckets for running and finished workers.

## Proposed Behavior

The timeline reads the division tree, briefs, handoffs, runs, events, and decisions. It also reads the garden telemetry record for worker counts and token buckets. It does not write those ledgers, and it does not parse session transcripts.

Each division may name a parent in the Agent Ops config. The picture nests by that link. Oversee is the overall view above the roots. It is not a parent entry in the config. A repo that matches no division appears as its own node, with its workers underneath.

On 2026-12-11 the live tree is already uneven. `books` contains `public-domain`, which contains `pdomain` and `standard-ebooks`. `books` also contains `series-engine`. `colony` contains `retvrn-to-civ`. `agent-practice` has no parent and no child division. `sys` contains `herdr` and `catholic-desktop`. `household` contains `finance`.

A milestone recorded on a node also appears on every ancestor, up through the overall view. The same rollup applies to active goals and runs, landed outcomes, handoffs still in flight, and waiting decisions or blockers.

The top of the overall view lists waiting owner decisions and blockers from the whole tree. They stay visible while the division that filed them is collapsed.

Expanding a division, a nested division, or a milestone shows the child divisions and the worker dispatches under that node. It also shows the commits and pull requests tied to that work, and the before/after evidence already recorded for it.

Each division node, each repo, and the overall view show two counts for every agent host and every model. One count is workers still running. The other is workers that have finished. A worker on a node also counts on every ancestor, up through the overall view. A repo count stays on that repo. It does not move onto another repo under the same division.

The host is the agent program that ran the worker. The model is the model name recorded for that worker. The owner listed `grok-4.7`, `gemini-4-neon-high`, `gemini-4-carbon`, `gpt-6.2-astra`, and `claude` as examples. The first four are model names. `claude` is a host name. Other hosts and models use the same two groupings.

Workers started together under one run form one batch. The owner also called that set an initiative. The batch shows how many of its workers are still running and how many have finished. That progress group appears on the division that owns the run, on every ancestor, and on the overall view. It does not show the batch as only a flat list of panes. Opening the group shows the workers.

For each worker, and for each host, model, division, and repo group, the view shows the garden token buckets. The buckets are `uncached_input`, `cache_read`, `cache_write`, `output`, and `reasoning`. The view also shows `cache_hit_rate`. Garden defines that rate as `cache_read` divided by `total_input`. A running worker shows the latest totals garden has recorded. A finished worker keeps those final totals on the view. When a host does not report `cache_write` or `reasoning`, the view shows that bucket as not reported. The other buckets still show. When `total_input` is 0, the view shows the rate as not available. The same totals appear on that worker's division, repo, host, and model. A group's cache hit rate is that group's `cache_read` divided by that group's `total_input`. The view does not average the child rates. Reading the view leaves the garden record unchanged.

The first version exposes this model through one view. That view is a command that can also write HTML, or a Herdr plugin. One of those is enough.

A check of the first version uses 20 or more sessions from more than one agent, on a tree that is deeper in some branches than in others. The token check uses garden records for at least one running worker and one finished worker.

## Acceptance Criteria

1. **Roll up any depth.** Render a tree that includes `books` to `public-domain` to `pdomain`, `colony` to `retvrn-to-civ`, `agent-practice` with workers and no child division, and one standalone repo. A milestone that exists only on `pdomain` appears on `pdomain`, `public-domain`, `books`, and the overall view. A milestone on `series-engine` appears on `series-engine` and `books`. It does not appear on `public-domain`.
2. **Show the top view.** On that tree, the overall view shows an active goal or run, a recent milestone in plain language, and a landed outcome. It also shows a handoff that is still in flight between two divisions, and a waiting decision or blocker. The waiting item is visible at the top of the view while its division is collapsed.
3. **Drill down on demand.** Expand a division, then a child division, then a milestone. The expansion shows the child division, at least one worker dispatch, a commit or pull request for that work, and the before/after evidence recorded for it. A collapsed lane does not have to show that detail.
4. **Leave the ledgers unchanged.** Run the view against a copy of the division tree, briefs, handoffs, runs, events, and decisions. The files match afterward. The sample contains 20 or more sessions and more than one agent kind, and it covers the depths in criterion 1.
5. **Count hosts and models.** On the tree in criterion 1, place one running `grok-4.7` worker and one finished `grok-4.7` worker only on `pdomain`. Both use the `grok` host. The running worker increments only the active count. The finished worker increments only the completed count. Each worker increments both its `grok-4.7` model group and its `grok` host group. Those counts appear on `pdomain`, `public-domain`, `books`, the overall view, and the `pdomain` repo. They do not appear on `series-engine` or on any other repo. A `gemini-4-neon-high` worker on a standalone repo counts on that repo and the overall view, and not on `books`. `gemini-4-carbon`, `gpt-6.2-astra`, and the `claude` host use the same split when those workers are present.
6. **Roll up one parallel batch.** A run with at least two workers on `pdomain` shows one progress group on `pdomain`, on `public-domain`, on `books`, and on the overall view. The group states the active count and the completed count. The collapsed group is not a flat list of panes. Expanding it shows each worker.
7. **Show live and finished token totals.** A finished worker still shows `uncached_input`, `cache_read`, `cache_write`, `output`, `reasoning`, and `cache_hit_rate` from its garden record. A running worker shows the latest garden totals for those same fields. For a host that omits `cache_write` or `reasoning`, that bucket reads as not reported. The same worker's totals appear on its division, its repo, its host, and its model. A `pdomain`-only worker's totals appear on the `pdomain` repo and not on `series-engine`. For two workers in one group, the shown rate equals that group's `cache_read` divided by that group's `total_input`. It is not the average of the two workers' rates. When `total_input` is 0, the rate reads as not available. After the read, the garden telemetry file and the ledger files match the copies the view was given.

## Non-goals

- Building or replacing the per-session Herdr timeline, its screenshot capture, or its summary card.
- Writing briefs, handoffs, runs, events, decisions, or the garden telemetry record from this view.
- Parsing Claude, Codex, Grok, or Antigravity transcripts in this view.
- Flagging a cache-hit threshold. Garden owns that alert. This view shows the rate.
- Requiring both a command-line view and a Herdr plugin in the first version.
- Treating oversee, one division, and workers as the only allowed shape.

## Constraints / Compatibility

The parent links in the owner config remain the tree. The view does not keep a second hierarchy.

Garden digests, division briefs, and the existing division workspaces keep their current jobs. This view only reads them.

Standalone repos stay visible. A division with no parent stays a root under the overall view.

The token buckets and the cache hit rate come from the garden telemetry record. This request does not add a second definition of those fields. On 2026-12-11 the garden command on master does not yet write `uncached_input`, `cache_read`, `cache_write`, `output`, `reasoning`, or `cache_hit_rate`. Dispatch `d-20261211-2109-03a4` in agent-practice-ops is building that record. This view reads the record once it exists. Accepting this request does not build the parser.

This request stays Proposed until the owner accepts it.

## Evidence / Examples

The dispatch file for `d-20261211-1806-b864` states the owner goal as a high-level operations timeline and a per-division timeline, "instead of drowning in 24 individual worker session timelines."

The capture task's owner direction on 2026-12-11 adds the tree shape. Those words are: "Ragged hierarchy (NOT rigid 3-tier): divisions form an arbitrary parent-child tree via config.toml parent links". The same direction says: "The timeline must render and roll up recursively at any depth." The stated examples are oversee to books to public-domain to workers, oversee to colony to retvrn-to-civ to workers, oversee to agent-practice to workers, and standalone repos to workers.

The dispatch file for `d-20261211-2117-2fe9` adds the fleet mix. It asks the timeline to capture and display live and historical fleet-mix telemetry on the operations dashboard. The first part is active and completed worker counts by agent host and model. The second part is a batch or initiative progress group instead of a flat pane list. The third part is the per-agent and per-model token breakdown from Ops Garden telemetry.

The public thread by @jankeesvw on 2026-12-10 is the per-session timeline this request starts from. It describes 20 or more agents in Herdr, one session's turns and screenshots, and a before/after compare. Thread: https://teapaw.org/jankeesvw/status/2131103206751305771

The parent links named above were read from `/home/ntw/.config/agent-ops/config.toml` on 2026-12-11. The interview records the search for an existing request. [Owner direction](../interviews/2026-12-11-ops-division-timeline.md)

A check of `plugin/scripts/agent_ops/garden.py` on agent-practice-ops master on 2026-12-11 found no `uncached_input` or `cache_hit_rate`. The garden task that adds them is dispatch `d-20261211-2109-03a4`. That task names the buckets `uncached_input`, `cache_read`, `cache_write` when reported, `output`, `reasoning` when reported, and `total_input`. It defines `cache_hit_rate` as `cache_read` divided by `total_input`. It groups results by division, repo, run, host, and model. The four hosts it names are claude, codex, grok, and agy.

Worked example. A landed outcome recorded only under `pdomain` shows on `pdomain`, on `public-domain`, on `books`, and on the overall timeline. A blocker filed on `retvrn-to-civ` shows in the top waiting list and on `colony`. A resolved brief drops out of that waiting list.

A second worked example. One run under `agent-practice` starts three workers together. Two use `grok-4.7` on the `grok` host, and one of those has finished. The third uses `gemini-4-carbon` and is still running. The `agent-practice` lane shows one batch group of 2 active and 1 completed, not three pane rows. The `grok-4.7` model group and the `grok` host group each show 1 active and 1 completed. The `gemini-4-carbon` group shows 1 active. The finished `grok-4.7` worker still shows its final garden buckets and cache hit rate. Those counts also appear on the overall view. They do not appear on `books`. A batch recorded only on `pdomain` also shows on `public-domain` and on `books`.

## Alternatives Considered

1. **Per-session timeline only.** It answers what one session did. It does not roll a division tree up to an overall view.
2. **Garden digest as the timeline.** Garden already groups open briefs by division. It is a report, not a nested swimlane that expands to dispatches, commits, and evidence. Garden is the source of the token buckets. It is not the timeline.
3. **A fixed three-level picture.** The live tree is already deeper than that on the books side and shallower on agent-practice. The owner rejected a fixed three-level picture on 2026-12-11.
4. **A flat pane list with token columns.** It can show one worker's buckets. It does not show a parallel batch as one progress group, and it does not roll host and model counts up the division tree.
5. **The timeline parses transcripts.** The garden task already names the buckets and the rate. A second parser in the timeline would define those fields twice.

## Open Questions

- `intake:q-ops-timeline-surface`. The first view may be a command that can write HTML, or a Herdr plugin. Assumption: either one completes the first version. The command is the default if nobody chooses. Raise this to the owner if both views are required before the first version counts as done.
- `intake:q-ops-timeline-evidence`. Assumption: before/after evidence means the commit, pull request, and any before/after note already stored in the ledgers. Raise this to the owner if the first version must also capture new screenshots and offer a compare slider.
- `intake:q-ops-timeline-batch`. Assumption: workers started together under one run form one batch. Raise this to the owner if one named initiative must group workers from more than one run.
- `intake:q-ops-timeline-history`. Assumption: historical fleet mix means the current garden totals for running workers and the final garden totals for finished workers. Raise this to the owner if the view must plot samples across the life of a run.

All four questions live on the interview record.

## Handoff Target

When the owner accepts this request, write a spec in agent-practice-ops for the read-only model, the first view, and the fleet-mix display. The spec reads worker counts and token buckets from the garden telemetry record. It does not parse transcripts. If that view is a Herdr plugin, also file a child request in the Herdr repo and keep the end-to-end checks on this request. Leave the spec link empty until acceptance.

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
      - intake:obs-ops-timeline-fleet-mix
      - intake:obs-ops-timeline-batch
      - intake:obs-ops-timeline-tokens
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
- id: intake:ac-ops-timeline-fleet-mix
  kind: criterion
  check: One running grok-4.7 worker and one finished grok-4.7 worker, both only on pdomain and both on the grok host, increment only the matching active or completed count in both the grok-4.7 model group and the grok host group on pdomain, public-domain, books, the overall view, and the pdomain repo, and not on series-engine or any other repo.
  links:
    part_of: intake:req-ops-division-timeline
- id: intake:ac-ops-timeline-batch
  kind: criterion
  check: A pdomain run with at least two workers shows one progress group with an active count and a completed count on pdomain, public-domain, books, and the overall view, and the collapsed group is not a flat list of panes.
  links:
    part_of: intake:req-ops-division-timeline
- id: intake:ac-ops-timeline-tokens
  kind: criterion
  check: A finished worker and a running worker show uncached_input, cache_read, cache_write, output, reasoning, and cache_hit_rate from the garden record on the division, repo, host, and model groups. A pdomain-only worker's totals show on the pdomain repo and not on series-engine. An omitted cache_write or reasoning bucket reads as not reported. For two workers, the shown group rate equals that group's cache_read divided by that group's total_input, not the average of the two rates. The garden file matches after the read.
  links:
    part_of: intake:req-ops-division-timeline
```
