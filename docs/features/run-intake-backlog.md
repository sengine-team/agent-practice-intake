---
Kind: feature
Status: draft
Last verified: 2026-12-15
Actors: [human, llm]
Surfaces: [skill, cli]
---

# Plan and dispatch a bounded run

An owner authorizes a duration and scope. The routing agent turns the project backlog into units with dependencies and checks.

## Agent Index

- **Kind:** feature
- **Status:** draft
- **Last verified:** 2026-12-15
- **Read when:** Driving, reproducing, or verifying external behavior for Run Intake Backlog.

## Sub-features

- `feat.plan` (human, llm / skill) Separate ready, dependent and parked work in a bounded plan.
- `feat.dispatch` (llm / skill, cli) Start the authorized run and inspect its progress.

## How to get to it

Ask the project session in route or plan mode to use `run-intake-backlog`. Supply the duration, allowed work, worker limit and hard stops.

## Driving it

1. Allow 15 minutes and one worker for read-only investigation of the Proposed bookmark request. Ask for a plan preview only.
2. Inspect `## Run policy` for backlog paths, Proposed research policy, reversibility ceiling, worker limit and hard stops. In `## Units`, expect a research unit with its graph ID, paths, dependencies, tier, mode, irreversibility and check. Park the build. On `## Unit mapping`, expect any filled outcome signal, proxy, proxy-break check, tolerance, observe window, pause condition, and recovery. A unit at irreversibility 2 or higher needs recovery text.
3. For an authorized live run, verify its base contains the intake revision and tools. Use `agent-ops start <duration> "<goal>" --plan <plan.md> --tick` once. Inspect status, release evidence and owner answers after integration.

## Gotchas

Keep manual acceptance open. Route new scope through intake. High-irreversibility work needs consultation.

Live dispatch starts workers and can integrate changes. Its verification status is Unrun (destructive/external side-effect).
