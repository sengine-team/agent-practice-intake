---
Kind: feature
Status: active
Last verified: 2026-12-11
Actors: [human, llm]
Surfaces: [cli]
---

# Verify request templates and work graphs

Two repository commands check the bundled request template, plugin manifests and Markdown work graphs.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-11
- **Read when:** Driving, reproducing, or verifying external behavior for Verify Records.

## Sub-features

- `feat.template` (human, llm / cli) Detect a mismatch between the shipped and repository request templates.
- `feat.graph` (human, llm / cli) Check graph syntax, schema, unique IDs and self-links.

## How to get to it

Run `just check-plugin` and `just check-work-graphs` from the checkout. Use a disposable clone for the failure cases.

## Driving it

1. Run both commands against unchanged records. Expect exit zero and a block and node count from the graph check.
2. Append one newline to the bundled request template. Expect the plugin check to fail. Restore the original bytes and rerun.
3. Under a Work graph heading, repeat an existing node ID and link it to itself. Expect a nonzero exit with the offending path, duplicate ID and self-link diagnostics. Remove the fixture and rerun.

## Gotchas

Use a fenced YAML list in a Work graph section. An empty section, malformed YAML or unclosed fence can fail the check.

Resolve external links, inspect release evidence and check cycles separately. Template equality checks the blank form. Review a completed request against its acceptance examples.
