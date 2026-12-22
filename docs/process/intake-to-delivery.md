---
kind: process
status: active
last_verified: 2026-12-22
---
# From owner feedback to delivered work

## Where to record feedback today

| Record | Where it lives | What belongs there |
| --- | --- | --- |
| Interview | The project's repo when the skill is installed there, otherwise the central Intake repo, under `docs/interviews/` | The owner's words, examples, screenshot references, corrections, and unanswered questions. Start here for a new idea, an existing tool, or a UI walkthrough. |
| Feature request | The affected repo, under `docs/feature-requests/` | One distinct desired change, its acceptance examples, and a reference to the interview under **Evidence / Examples**. Several comments can support the same change. |
| Cross-repo request | A parent request in Intake and a child in each affected repo | The parent describes the combined outcome. Each child describes what its repo must deliver. A greenfield idea can stay in the interview until its destination is known. |

Give the owner a short written summary to review. Preserve the original observation when the owner corrects an interpretation. Intake drafts requests as **Proposed**. The owner decides which to accept. Route a demonstrated failure of existing behavior through the affected project's bug workflow.

The [interview skill](../../plugin/skills/collect-requirements/SKILL.md) defines collection. The [intake diagram](../diagrams/intake-to-delivery.png) shows its branches. Agent Practice Docs owns the [feature request format](../feature-requests/README.md). The [feedback interview](../interviews/2026-12-05-intake-feedback.md) and its [proposed request](../feature-requests/2026-12-05-review-intake.md) are a worked pair.

## How accepted requests connect to specs and delivery

Put the link to the spec or plan in the request's **Handoff Target**. A small change can point directly to a patch. Keep the user need and acceptance decision on the request. Keep design decisions in the spec and implementation steps in the plan. Use a relative link within a repo and a `repo:path` reference across repos.

The proposed next step is to link each spec back to the requests it covers and give its acceptance criteria stable labels. Each implementation task can then name the criterion it delivers. Record the check and delivery evidence in the request's **Resolution**. The owner judges whether the original need was met.

## Repo-local intake and proposed improvements

- **Repo-local intake.** Save single-project interviews beside the project. Keep central Intake for greenfield ideas and work spanning repos. The skill now keeps interviews in a single project when installed in that repo; shared or unassigned work uses central Intake.
- **A view from either end.** From an interview, show the request, spec, tasks and delivery evidence. From a spec, show the motivating requests and original feedback. Read status from the record that owns it.
- **Optional Beads export.** Feature requests stay in Markdown. Beads remains a candidate for implementation queues. Before adopting it, try one accepted request in one repo. Link each independently checkable task to its spec and criterion, repeat the export to check for duplicates, and verify that a worker can identify ready work. No exporter or pilot result exists in Intake today.

## Interview practices

- **Map rules to examples.** Take one desired outcome, write a rule, and show a concrete example. Try an exception. Save unanswered questions alongside the examples. This practice is called Example Mapping.
- **Ask about choices that change behavior.** Inspect the repo to settle current behavior. When two reasonable outcomes remain, show the owner where they differ.
- **Try a small complete workflow for a greenfield idea.** Describe the first useful outcome, the constraints it must respect and what the owner would need to see before extending it. Revisit the requirements after trying it. Story mapping and walking skeletons are practitioner methods for this.
- **Keep the source of a requirement.** Preserve the observation or quote, who supplied it and how the owner refined it. The proposed spec view would make that evidence reachable from a task.
- **Decide what finishes the first version.** Write down the intended outcome, scope, exclusions, verification and open questions when drafting a spec.

Intake has no local comparison of interview methods or task trackers yet.
