---
kind: issue
status: active
last_verified: 2026-12-07
---
# Pdomain OCR toolkit: issue log, migration and UI direction

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Collecting — per-repo issue-log runs file child requests
- **Scope:** all 17 repos under `/mnt/work/projects/pdomain/` (cross-repo; parent request lives here)
- **Next step:** Run the pilot issue-log run in `pdomain-ocr-trainer-spa`, then one run per remaining repo. Each files Proposed child requests that link `intake:req-pdomain-ocr-toolkit`.
- **Session:** Claude Code orchestrator in `/mnt/work/projects/pdomain` (2026-12-07)
- **Read when:** filing, grooming or prioritizing pdomain work; deciding UI redesign scope; checking which owner decisions are open for pdomain.
- **Search terms:** pdomain, OCR labeler, OCR trainer, model checker, PGDP prep, scan prep, proofing, agent API, UI redesign, issue log, agent-runs, worktree cleanup, Sprawl

## Coverage

The owner's standing goal for the pdomain suite, the housekeeping that must happen across its 17 repos, and how gaps are captured. Product scope: labeling, training and checking OCR models; scan prep and PGDP page prep; proofing later. Every app also exposes an interface an LLM agent can drive. Process scope: agent-practice tooling, worktree cleanup, Sprawl and module work, and an issue log built with Agent Practice Runs.

## Wants

1. "use our agent-practice- tools to configure this repo and migrate to latest in build processes and docs" — all pdomain repos run the current Agent Practice Docs, Sprawl, Builds and just setup.
2. "cleanup old worktrees" — done on 2026-12-07 for merged, clean worktrees and branches. 58 unmerged branches and 23 unregistered folders in `/mnt/work/projects/pdomain/.worktrees/` (about 20 GB) remain; see `intake:q-pdomain-unmerged-branches` and `intake:q-pdomain-orphan-worktree-dirs`.
3. "work on sprawl and modules" — reduce the Sprawl findings and finish the module-boundary plans already drafted in several repos.
4. "capture open gaps in intake" and, as a correction, "we should be building out our issue log with agent-practice-runs" — each repo gets an agent-runs run whose `intake` units file gaps under that repo's `docs/issues/` and `docs/feature-requests/`, linked to [the parent request](../feature-requests/2026-12-07-pdomain-ocr-toolkit.md).
5. "drive the pdomain apps toward a fully usable ML model labeler, trainer, checker, and PDGP page prepping, scan prep, with future possibility to even manage proofing itself in its own toolkit" — the product outcome, recorded as `intake:req-pdomain-ocr-toolkit`.
6. "all with APIs to support LLM-driven/assisted work as well" — extends the agent-control design approved on 2026-12-02 (`pdomain-prep-for-pgdp/docs/specs/2026-12-02-agent-control-design.md`) to every app.
7. "Our UI still has a lot of problems, we'll need UI expert consults to design a better UI using our skills (fable is good at UIs generally also)" — UI review and redesign consults, using the design-a-user-flow and verify-user-flow skills, with Fable for UI design.
8. "we need a solid backlog and review of every workflow, tool, missing piece, and more" — every workflow and tool reviewed and its gaps filed.
9. "we'll need to configure the tools across all pdomain repos" — same scope as want 1, across all 17 repos.
10. "if you fan out, use cx-yolo sol 6.2-mediaum agents" — fan-out workers are Codex with `--yolo`, model `gpt-6.2-sol`, medium reasoning effort.

## Open questions

### Needs owner decision (`human_decides`)

- `intake:q-pdomain-decision-policy`: The Dec 2–6 rollout left about 150 decisions in `/mnt/work/projects/pdomain/docs/coordination/2026-12-05-resume/OWNER-DIGEST.md`. Should workers settle low-risk calls themselves and log them for review? Low-risk here means charters, timeouts, fast-forwards of green branches, and dropping merged or superseded branches. Only product and UI direction, releases and pushes, GPU or corpus-scale runs, and labeler edits would reach the owner.
- `intake:q-pdomain-orphan-worktree-dirs`: May the 23 unregistered folders in `/mnt/work/projects/pdomain/.worktrees/` be deleted? Most are temporary CI copies such as `ocr-update-ci.*`; three are about 6 GB each.
- `intake:q-pdomain-unmerged-branches`: Which of the 58 unmerged branches should be merged, kept or dropped? Each repo's issue-log run lists its own with the commits a delete would lose.

### Reversible assumptions (`assume_pending_override`)

- `intake:q-pdomain-run-shape`: One agent-runs run per repo, because a run has a single units repo. The first run, a pilot in `pdomain-ocr-trainer-spa`, checks the plan shape before the other 16 start. Each run has one `intake` unit and one read-only `review` unit, with at most 2 workers per run and 3 runs at a time, which keeps `/tmp` below its 2026-12-05 failure point.

## Work graph

```yaml
- id: intake:obs-pdomain-toolkit-goal
  kind: observation
  links: {}
- id: intake:obs-pdomain-issue-log-runs
  kind: observation
  links: {}
- id: intake:q-pdomain-decision-policy
  kind: question
  question:
    prompt: Should pdomain workers settle low-risk calls (charters, timeouts, fast-forwards of green branches, dropping merged or superseded branches) and log them, escalating only product/UI direction, releases and pushes, GPU or corpus-scale runs, and labeler edits?
    route: human_decides
    status: open
    affects: [intake:req-pdomain-ocr-toolkit]
  links:
    originates_from: [intake:obs-pdomain-toolkit-goal]
- id: intake:q-pdomain-orphan-worktree-dirs
  kind: question
  question:
    prompt: May the 23 unregistered folders in /mnt/work/projects/pdomain/.worktrees/ (about 20 GB, mostly temporary CI copies) be deleted?
    route: human_decides
    status: open
    affects: [intake:req-pdomain-ocr-toolkit]
  links:
    originates_from: [intake:obs-pdomain-toolkit-goal]
- id: intake:q-pdomain-unmerged-branches
  kind: question
  question:
    prompt: Which of the 58 unmerged pdomain branches should be merged, kept or dropped?
    route: human_decides
    status: open
    affects: [intake:req-pdomain-ocr-toolkit]
  links:
    originates_from: [intake:obs-pdomain-toolkit-goal]
- id: intake:q-pdomain-run-shape
  kind: question
  question:
    prompt: How should the pdomain issue-log work be split into agent-runs runs?
    route: assume_pending_override
    status: open
    affects: [intake:req-pdomain-ocr-toolkit]
    assumption: One run per repo, pilot in pdomain-ocr-trainer-spa first; each run has an intake unit and a read-only review unit, at most 2 workers per run and 3 runs at a time.
    escalate_when: The pilot shows the plan shape cannot represent the work, or the owner wants a different order or concurrency.
  links:
    originates_from: [intake:obs-pdomain-issue-log-runs]
```

## Related interviews

None yet.

## Log

- 2026-12-07 — Captured the owner's request in the pdomain orchestrator session. Found the Dec 2–6 rollout state in `/mnt/work/projects/pdomain/docs/coordination/2026-12-05-resume/`. Reaped 70 merged branches and 58 clean merged worktrees across the 17 repos with git-cleanup. Owner corrected the approach: build the issue log with Agent Practice Runs instead of asking first. Owner set fan-out workers to Codex gpt-6.2-sol at medium effort with `--yolo`. Filed Proposed parent request `intake:req-pdomain-ocr-toolkit`.
