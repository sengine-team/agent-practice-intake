---
kind: issue
status: active
level: I1
owner: Agent Practice
created: 2026-12-11
last_verified: 2026-12-11
---

# Add browser stress fixtures and a reference-to-token example after Ops returns

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Low - after Agent Practice Ops is back up again
- **Requester / source:** Research brief `b-20261211-1802-7cd4` on the @EXM7777 UI post, filed by dispatch `d-20261211-1811-11fb`
- **Read when:** Scheduling or implementing the Builds fixtures or the Architecture example, and only after Agent Practice Ops is back up again.
- **Search terms:** browser stress fixtures, long text, delayed load, layout shift, retry, reduced motion, overflow, lost focus, reference-to-token
- **Relates to:** [Capture interview](../interviews/2026-12-11-browser-stress-and-reference-tokens.md)

## Summary

After Agent Practice Ops is back up again, Agent Practice Builds should add browser stress fixtures, and Agent Practice Architecture should add one reference-to-token example.

This record only captures that future work. It does not start either change while Ops is down.

## User Need / Problem

- **Who:** Maintainers of Agent Practice Builds and Agent Practice Architecture.
- **Current friction:** Architecture already requires a live replay, keyboard checks, and visual evidence.

  It also tells a design to use the project's color, type, and spacing tokens.

  It also tells a design to check long labels, loading, overflow, and reduced motion.

  Builds does not yet ship fixtures that seed those browser failures, catch them, and pass again after a repair.

  Architecture does not yet show one worked path from a visual reference to those tokens.
- **Desired outcome:** A first set of Builds fixtures covers long text, delayed load, retry, and reduced motion.

  A seeded run catches overflow, layout shift, and lost focus.

  The same run passes after repair.

  One Architecture example names a visual reference, the tokens taken from it, and one screen that uses them.

  Both stay unscheduled until Ops is back up again.

## Proposed Behavior

Add four browser fixtures in Agent Practice Builds.

1. Long text.
2. A delayed load that moves content after the first paint.
3. A retry.
4. Reduced motion, using the reduced-motion setting.

Before repair, the fixtures report overflow, layout shift, and lost focus.

Overflow means content spills out of its box.

Layout shift means content moves because something loads late.

Lost focus means keyboard focus leaves the control the person was using.

After each seeded failure is repaired, rerun the same check. The repaired run does not report that failure.

Add one reference-to-token example in Agent Practice Architecture.

Name one visual reference.

List the color, type, and spacing tokens taken from it.

Show one screen that uses those tokens.

Keep the existing live replay, keyboard checks, and visual evidence.

The example does not replace them.

## Acceptance Criteria

1. `intake:ac-builds-browser-stress-fixtures`. Run the long-text, delayed-load, retry, and reduced-motion fixtures.

   Before repair, the run reports overflow, layout shift, and lost focus.

   After repair, rerun the same fixtures and confirm those three failures are gone.
2. `intake:ac-architecture-reference-to-token`. Read the example and match the named visual reference to the listed color, type, and spacing tokens, and to one screen that uses those tokens.

   Confirm the existing live replay, keyboard, and visual evidence checks still apply.

## Non-goals

- Scheduling or implementing either item before Agent Practice Ops is back up again.
- A themed accessible component in Writing Code, paired width and state views in Diagramming, or a masked comparison of a reference prompt and a blank prompt in Building.

  The same brief names those three.

  They are separate future items.
- Adopting the post's component libraries, style ban list, or model choice.

  The brief says the captured thread supplies no controlled evidence for higher taste, a universal style ban, or a preferred model.
- Changing the existing Architecture replay, keyboard, or visual evidence requirements.

## Constraints / Compatibility

Leave this request Proposed.

Do not open an implementation dispatch until Agent Practice Ops is back up again.

The Architecture example has to keep the current verify-user-flow checks: live replay, keyboard behavior, and screenshots used with behavioral assertions.

Designs still use the project's shipped color, type, and spacing tokens.

## Evidence / Examples

- Research brief `b-20261211-1802-7cd4`, run `d-20261211-1800-8e73`, title "Post 3: pilot browser stress fixtures before adopting design tools".

  It asks for Builds fixtures for long text, delayed load, retry, and reduced motion.

  Seed overflow, layout shift, and lost focus, catch each, then rerun after repair.

  It also asks Architecture for a reference-to-token example.
- The source post is https://x.com/EXM7777/status/2130694234227478676 by @EXM7777 on 2026-12-09.

  The local summary is section 3 of `/mnt/scratch/x-research-20261211/summaries.md`.

  Phase 4 of that post is a live-browser polish loop.

  Phase 1 extracts a visual reference into tokens.

  This request does not adopt the post's timings, libraries, or ban list.
- Agent Practice Architecture already requires live replay and screenshots in `verify-user-flow`.

  Agent Practice Architecture already requires keyboard focus return in the same skill.

  UI patterns already say to check long labels, loading, overflow, and the reduced-motion setting.

  UI patterns also say to use the project's visual tokens.
- The brief says Panelo confirms 45 in its metadata and that Rare UI is accessible.

  Those checks do not by themselves justify new libraries.

  The captured thread supplies no controlled evidence for higher taste, a universal style ban, or a preferred model.
- [Capture interview](../interviews/2026-12-11-browser-stress-and-reference-tokens.md)

## Alternatives Considered

1. **Start the two items now.** This capture is explicitly for after Agent Practice Ops is back up again.
2. **Adopt the post's full tool list.** The review found no controlled evidence that those tools raise taste, that a universal style ban holds, or that one model is preferable.

   Panelo's count of 45 and the fact that Rare UI is accessible are narrower facts.
3. **File the Writing Code, Diagramming, and Building items here.** They come from the same brief and have their own outcomes.

   This request keeps the two items the dispatch named.

## Open Questions

No owner decision blocks this capture.

After Ops is back up again, Builds chooses the fixture harness.

After Ops is back up again, Architecture chooses the visual reference and token names.

Those choices must not drop a named fixture, a named failure, or the reference-to-token example.

## Handoff Target

Hand the fixtures to Agent Practice Builds when Agent Practice Ops is back up again, and only after an owner accepts this request.

Hand the example to Agent Practice Architecture when Agent Practice Ops is back up again, and only after an owner accepts this request.

Each owning repo then writes its spec or small patch and links it here.

Until that acceptance, this file is the only record.

## Resolution

_Proposed._ Future work, held until Agent Practice Ops is back up again.

Dispatch `d-20261211-1811-11fb` records the request and does not implement it.

## Work graph

```yaml
- id: intake:req-browser-stress-and-reference-tokens
  kind: request
  links:
    originates_from:
      - intake:obs-browser-stress-fixtures
      - intake:obs-architecture-reference-to-token
      - intake:obs-hold-until-ops-returns
    governed_by: [intake:rule-hold-ui-pilots-until-ops-returns]
- id: intake:rule-hold-ui-pilots-until-ops-returns
  kind: rule
  links:
    originates_from: [intake:obs-hold-until-ops-returns]
- id: intake:ac-builds-browser-stress-fixtures
  kind: criterion
  check: Run the long-text, delayed-load, retry, and reduced-motion fixtures. Before repair, the run reports overflow, layout shift, and lost focus. After repair, those three failures are gone.
  links:
    part_of: intake:req-browser-stress-and-reference-tokens
    governed_by: [intake:rule-hold-ui-pilots-until-ops-returns]
- id: intake:ac-architecture-reference-to-token
  kind: criterion
  check: Match the named visual reference to the listed color, type, and spacing tokens, and to one screen that uses those tokens.
  links:
    part_of: intake:req-browser-stress-and-reference-tokens
    governed_by: [intake:rule-hold-ui-pilots-until-ops-returns]
```
