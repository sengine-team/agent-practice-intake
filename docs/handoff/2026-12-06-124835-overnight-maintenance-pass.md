---
kind: handoff
status: "active"
created: "2026-12-06T12:48:35Z"
created_at: "2026-12-06T12:48:35Z"
owner: agent:claude
branch: main
scope: close-wet-p1
worktree: /mnt/work/projects/agent-practice-intake
base_commit: 8bbeb5409172953ebc715f26ccd85a5f584db2ee
supersedes: ""
handoff_reason: user_requested
host: claude-code
---
# Overnight Agent Practice maintenance pass

## Goal

Owner-requested overnight maintenance of this repo: doc cleanup, branch and worktree cleanup, diagrams, Sprawl and build configuration, then a reviewed push to `sengine-team/agent-practice-intake`.

## Done

- `807bab8` added a `just check` gate: manifest agreement, bundled template parity, work-graph YAML validation (`scripts/check_work_graphs.py`), ruff and basedpyright, strict docs check, and Sprawl. Added `agent-practice-sprawl.toml` and its baseline. `AGENTS.md` gained frontmatter.
- `8bbeb54` added two PlantUML activity diagrams in `docs/diagrams/` and fixed a dead link and a stale date in `docs/feature-requests/README.md`.
- One independent reviewer, two passes. All findings fixed except the two listed under Not yet done.
- First push: `main` pushed to the empty private remote. Remote tip verified equal to local `8bbeb54`. gitleaks found no leaks in all 12 commits; only the noreply author address appears.
- Branch and worktree cleanup: nothing to do, only `main` and one worktree.
- Declared run r-20261206-0002-7db0 ended; no wakeups are scheduled.

## Not yet done

- No check that diagram PNGs match their `.puml` sources.
- `docs/context/current-state.md` and `docs/context/decisions.md` do not exist. They need owner-stated content.
- Sprawl budgets are marked "Owner to review".

## Failed approaches

- A fresh-clone gate test under `/tmp` failed only because the `agent-practice-docs` host wrapper cannot see `/tmp`. A temporary worktree under the repo passed and was removed.

## Key decisions

- The `docs` recipe still runs `agent-practice-docs reindex` before the check, as sibling repos do; it only writes the gitignored index.
- The checker does not resolve links between nodes or detect cycles, because most links point to other repos. Its docstring says so.
- The Sprawl file-complexity warning on the checker is left as is; every function is under the limit.

## Current state

`just check` passes, with 0 Sprawl failures and 2 observe-mode warnings. Before this handoff the tree was clean and `main` matched `origin/main` at `8bbeb54`.

## Pointers

- `justfile`
- `scripts/check_work_graphs.py`
- `agent-practice-sprawl.toml`
- `docs/diagrams/README.md`
- `docs/feature-requests/README.md`

## Resume steps

1. `git pull` and run `just check`.
2. Ask the owner whether to write `docs/context/current-state.md` and `docs/context/decisions.md`, and to review the Sprawl budgets.
3. Optionally add a PNG freshness check for `docs/diagrams/`.

## Setup & warnings

The gate needs `just`, `uv`, `jq`, `agent-practice-docs` and `agent-practice-sprawl` on PATH. Run `agent-practice-docs` from a checkout under `/mnt/work`; its wrapper cannot see `/tmp`. Collaborator access is handled by the parent session.
