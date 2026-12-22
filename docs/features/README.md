---
kind: process
status: active
last_verified: 2026-12-15
---
# Intake feature map

Follow a request from the owner's first observation to a bounded work plan.

| Feature | What the operator can do | Actors | Surfaces |
| --- | --- | --- | --- |
| [Capture a request](collect-requirements.md) | Save feedback and return a linked proposal. | human, llm | skill |
| [Update work after a correction](groom-backlog.md) | Trace the change, reassess readiness, and propose stale close or merge. | human, llm | skill, cli |
| [Plan and dispatch a bounded run](run-intake-backlog.md) | Prepare work units and start an authorized run. | human, llm | skill, cli |
| [Verify request templates and work graphs](verify-records.md) | Check the shipped template, inspect linked work, scaffold records, or preview a plan. | human, llm | cli |
| [Install the plugin for host agents](install-plugin.md) | Register or remove the plugin with one command. | human, llm | cli |

## Coverage

All three shipped skills, the unified installer, and both record checks are mapped. Scratch verification covered capture, correction, a plan preview, and passing and failing CLI inputs. The installer suite passed on 2026-12-11. Live worker dispatch remains unrun because it starts a real run. On 2026-12-15 the loop-contract mapping and the stale close-or-merge rules were checked with the intake CLI unit tests. Use the [verification skill](../../.agents/skills/verify-app/SKILL.md) to repeat the checks.

| Verification on 2026-12-11 | Result |
| --- | --- |
| Capture and resume | Pass. The readback linked the Proposed request and identified the open owner decision from the paused interview. |
| Correction and readiness | Pass. The next-day example changed in place. A second review found one request ID and kept implementation parked. |
| Bounded run | Pass for the read-only research plan. Worker dispatch is Unrun (destructive/external side-effect). |
| Template and work graph checks | Pass. A one-byte template change failed comparison. A duplicate ID with a self-link produced both diagnostics. The restored scratch records passed with 21 blocks and 71 nodes. |
| Installer | Pass. `just test-install` exited 0. A help exit of 2 failed the help case, which expects 0. |
