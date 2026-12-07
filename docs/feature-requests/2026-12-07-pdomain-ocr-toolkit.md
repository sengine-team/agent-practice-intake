---
kind: issue
status: active
last_verified: 2026-12-07
---
# Pdomain apps become one usable OCR toolkit that people and agents can drive

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-07
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** High - the owner's overriding goal for the pdomain suite
- **Requester / source:** Owner, intake interview
- **Read when:** filing a pdomain child request, prioritizing pdomain work, or deciding whether a pdomain change serves the suite's goal.
- **Search terms:** pdomain, OCR toolkit, labeler, trainer, model checker, scan prep, PGDP prep, proofing, agent API, UI redesign
- **Relates to:** [Pdomain toolkit interview](../interviews/2026-12-07-pdomain-toolkit.md)

## Summary

The owner wants the pdomain apps to work together as one usable toolkit. It labels OCR ground truth, trains OCR models, checks a trained model against real pages, preps scans, and preps pages for PGDP. Proofing may follow later. A person can do each task through a UI, and an LLM agent can do or assist with it through a supported API or CLI. The UI needs an expert redesign.

## User Need / Problem

- **Who:** The owner doing OCR and PGDP production work, and the agents that help.
- **Current friction:** The suite is split across 17 repos. The owner reports that the UI "still has a lot of problems". Only the labeler has an automation API today. The agent-control design for prep, trainer and simple GUI was approved on 2026-12-02 and is partly built. Nobody has reviewed the end-to-end workflows as a whole, and gaps are not tracked in one place.
- **Desired outcome:** A person can follow each workflow from start to finish in the apps without falling back to scripts. An agent can do the same work through the apps' interfaces. Every known gap is a tracked record.

## Proposed Behavior

Each repo's issue-log run files child requests and bugs that link here with `part_of: intake:req-pdomain-ocr-toolkit`. The children cover these workflows:

1. **Label:** load scans, correct OCR words, lines and styles, and export ground truth (`pdomain-ocr-labeler-spa`, `pdomain-ui`, `pdomain-book-contracts`).
2. **Train:** build datasets from labels, source data and synthetic data, then run training (`pdomain-ocr-trainer-spa`, `pdomain-ocr-training`, `pdomain-ocr-synth`, `pdomain-source-data`, `pdomain-fonts`).
3. **Check:** measure a trained model against held-out and real PGDP pages and compare it with the current model (`pdomain-pgdp-measure`, `pdomain-ocr-cli`, `pdomain-ocr-simple-gui`).
4. **Scan prep and PGDP page prep:** deskew, crop and clean scans, then produce PGDP-ready pages (`pdomain-prep-for-pgdp`, `pdomain-book-tools`, `pdomain-pgdp-api-client`).
5. **Proofing, later:** record the gaps only. Building it is a later decision.
6. **Agent interface:** every workflow above can be inspected, edited, previewed and resumed through an API or CLI, following the 2026-12-02 agent-control pattern.
7. **Suite plumbing:** install, update, model distribution and package indexes (`pdomain-ops`, `pdomain-index-npm`, `pdomain-index-pip`).

## Acceptance Criteria

1. `pdomain:ac-issue-log` — Every pdomain repo has open gaps filed under its `docs/issues/` or `docs/feature-requests/`. Each record names its workflow from the list above and links `intake:req-pdomain-ocr-toolkit`.
2. `pdomain:ac-workflow-review` — Each of workflows 1–4 has a written walkthrough of the current behavior. Each break in the walkthrough is filed as a record.
3. `pdomain:ac-ui-consult` — A UI consult produces a reviewed user-flow design for the labeler and the trainer before any UI rework is accepted.
4. `pdomain:ac-agent-interface` — For each workflow, the review records whether an agent can complete it through a supported interface, and files the gaps.

## Non-goals

- Building the proofing toolkit now.
- Releasing, pushing or publishing anything as part of building the issue log.

## Constraints / Compatibility

- Labeler code edits, Task 8, trained-model use, the full-corpus crop run, the Ops and UI releases, and pushes stay gated on the owner, as listed in `/mnt/work/projects/pdomain/docs/coordination/2026-12-05-resume/OWNER-DIGEST.md`.
- Fan-out workers are Codex `--yolo`, model `gpt-6.2-sol`, medium effort. Gates run in build scratch, never `/tmp`.

## Evidence / Examples

- [Pdomain toolkit interview](../interviews/2026-12-07-pdomain-toolkit.md)
- Agent-control design: `pdomain-prep-for-pgdp:docs/specs/2026-12-02-agent-control-design.md`
- Open owner decisions from the Dec 2–6 rollout: `/mnt/work/projects/pdomain/docs/coordination/2026-12-05-resume/OWNER-DIGEST.md`

## Alternatives Considered

1. **Central Intake records only:** rejected, because gaps in a single repo belong beside that repo's code, as the intake-to-delivery process directs.

## Open Questions

- `intake:q-pdomain-decision-policy` (`human_decides`)
- `intake:q-pdomain-orphan-worktree-dirs` (`human_decides`)
- `intake:q-pdomain-unmerged-branches` (`human_decides`)
- `intake:q-pdomain-run-shape` (`assume_pending_override`)

## Work graph

```yaml
- id: intake:req-pdomain-ocr-toolkit
  kind: request
  links:
    originates_from: [intake:obs-pdomain-toolkit-goal, intake:obs-pdomain-issue-log-runs]
```

## Handoff Target

Per-repo child requests filed by each repo's agent-runs issue-log run. A UI consult spec follows once the labeler and trainer reviews land.

## Resolution

_Open._
