---
name: groom-backlog
description: Use after an intake batch, when a requirement or dependency changes, before closing affected implementation work, or for a requested backlog review.
---

# Groom the backlog

Read the [work graph convention](../collect-requirements/references/work-graph.md). Use the existing project issue and spec formats. Work within the authorized repo scope.

1. Identify what changed and which observable promise or prerequisite it changes. Locate the source observation, request, spec clause and active tasks. For a scheduled sweep, start with open blockers, duplicate outcomes and accepted criteria without coverage.
2. Follow incoming links, including rules inherited through part_of. Search issues, specs and relevant code for the same UI terms, aliases, interfaces and acceptance examples. List uncertain candidates separately. Sharing a component is grounds to inspect an item.
3. For each candidate, test its acceptance example against the new behavior. Keep valid items, revise stale checks, split independent outcomes or link a duplicate to its surviving record using the project's duplicate convention. Preserve the original evidence. For new independent work, file or link a Proposed request. Reuse an existing ID on reruns.
4. Propagate the review when a revision changes something another item consumes. Stop on branches whose delivered behavior is unchanged. Track visited IDs. Flag affected work already in progress. Ask the owner about changed product promises or priority choices; capture the question without silently accepting the change.
5. Check the graph conventions and review each affected blocker in both directions. Inspect acceptance evidence before releasing waiting work. Open tasks with satisfied prerequisites are candidates only within already authorized work. Owner acceptance and authorization to implement remain separate.
   Follow question.affects on new evidence, escalation, answer or override. Preserve the ID and decision history, check dependent release conditions, and report open human decisions, provisional assumptions and agent investigations separately.
6. Save affected records and verify the project's docs checks. Report what changed, what can start, what is blocked and by which check, and any owner decision. Cite the records. Mark unresolved links or unverified release checks explicitly. During a read-only review report proposed edits instead.
