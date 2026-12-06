---
kind: process
status: active
last_verified: 2026-12-06
---
# Intake diagrams

## Agent Index

- **Kind:** process
- **Status:** active
- **Read when:** you need the branches of the intake workflow or the question routes at a glance.
- **Search terms:** intake diagram, activity diagram, question routes, escalation, PlantUML.

## Pictures

Each picture is a PlantUML activity diagram with its PNG beside it. Edit the `.puml`, then run `plantuml -tpng docs/diagrams/*.puml`. The shared skinparams are in `style.iuml`.

| Picture | What it shows | Follows |
| --- | --- | --- |
| [intake-to-delivery](intake-to-delivery.png) ([source](intake-to-delivery.puml)) | Where an interview is recorded, when a want becomes a request, and what happens after the owner accepts it. | [collect-requirements](../../plugin/skills/collect-requirements/SKILL.md) and [From owner feedback to delivered work](../process/intake-to-delivery.md) |
| [question-routes](question-routes.png) ([source](question-routes.puml)) | The three routes for an open question, escalation to the owner, overrides, and the release check before blocked work is ready. | The Questions and decisions section of the [work graph convention](../../plugin/skills/collect-requirements/references/work-graph.md) |

When the skill or the work-graph convention changes, update the picture to match. The picture follows the text, never the other way round.
