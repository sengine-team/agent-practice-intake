---
Kind: feature
Status: active
Last verified: 2026-12-11
Actors: [human, llm]
Surfaces: [cli]
---

# Install the plugin for host agents

One command registers this plugin with Claude Code, Codex, Grok, and Antigravity, or removes those registrations.

## Agent Index

- **Kind:** feature
- **Status:** active
- **Last verified:** 2026-12-11
- **Read when:** Driving, reproducing, or verifying external behavior for Install Plugin.

## Sub-features

- `feat.hosts` (human, llm / cli) Choose auto, all, a host list, or none.
- `feat.dry-run` (human, llm / cli) Print the plan and leave host registrations unchanged.
- `feat.uninstall` (human, llm / cli) Remove this plugin's registrations for the selected hosts.

## How to get to it

From the checkout, run `./install.sh` or `just install`. Add `--host`, `--dry-run`, or `--uninstall`.

## Driving it

1. Run `./install.sh --help`. Expect exit 0, help text that names `--host`, and no stage directory.
2. Run `./install.sh --host none`. Expect exit 0, a skipped message, and no stage directory or staging lock.
3. Run `TMPDIR=/var/tmp just test-install` on a system where /var/tmp permits execution. Expect exit 0 and `test_install: passed`. The suite uses stub host CLIs for registration, dry-run and removal. It also requires the real `agy` CLI to validate the staged plugin with `plugin validate --strict`.

## Gotchas

`--host auto` installs only for host CLIs that are on `PATH`. `--host all` fails when any of the four is missing. A positional host name still works and prints a deprecation warning. Exit 2 means a bad argument. Exit 1 means a failed step or a missing required host.
