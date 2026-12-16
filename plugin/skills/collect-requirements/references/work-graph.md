# Link intake, specs and tasks

In a Markdown record, put one fenced YAML list under a heading named **Work graph**. Validate the parsed list against work-graph.schema.json beside this file. Each node lives once, beside the observation, request, spec clause or task that owns it. A document may own several nodes. Use stable repo-qualified IDs. Keep the quote, interpretation and decisions in the readable body. Request acceptance stays in the existing Request state field. For independently tracked Markdown tasks use the graph state as the single editable status.

| Field on the source | Meaning |
| --- | --- |
| part_of | One immediate container. Its governing rules and criteria also apply to descendants. Grouping alone creates no scheduling dependency. |
| governed_by | Rules or criteria this item must satisfy. Keep an enduring shell rule separate from the task implementing it. |
| blocked_by | A prerequisite task and the observable condition that releases the specific work. Apply at the narrowest affected task. |
| originates_from | IDs of observations or earlier requests that explain why this item exists. |

Example excerpt from a task record. Its referenced nodes live in their owning documents.

```yaml
- id: demo:restore-selection
  kind: task
  state: open
  check: Reopen the document and see the previous selection.
  links:
    part_of: demo:resume-editing
    governed_by: [demo:restore-on-open]
    blocked_by:
      - target: demo:save-selection
        release_check: The selected item ID survives closing the document.
```

Check IDs for uniqueness across the relevant repos. Resolve every link. Search existing records before minting IDs. Reject self-links, containment cycles and blocking cycles. Keep the release condition with the waiting task. When a prerequisite closes, verify the release condition before reporting the dependent ready. A cancelled prerequisite calls for reassessment. Derive reverse links by lookup. A missing external record leaves readiness unknown.

Add structure to records created or affected by the current work. Keep old documents readable and locate unlinked candidates by searching their wording and implementation references. If the evidence is incomplete, record a question. Create a direct blocker only after identifying a check that actually depends on it.

For request filing dates, use a valid `created: YYYY-MM-DD` in the record's frontmatter. `intake-cli ready --json` reports this as `filing_date` on request rows. When `created` is absent, the CLI tries the filename's `YYYY-MM-DD-` prefix. An invalid `created` value prevents that fallback. Task rows and requests without a valid date omit the key. Keep the date out of the Work graph block.

## Questions and decisions

Give each distinct unresolved question one stable ID. Store it with its source. Link the observations in originates_from and the affected records in question.affects. Reuse that ID in readbacks. Affected work can continue unless a task explicitly names the question in blocked_by with a release check.

| Route | Who acts and when |
| --- | --- |
| agent_investigates | An agent checks code, docs or observed behavior. State when to raise it to the owner, such as conflicting evidence or a product choice the evidence cannot resolve. |
| assume_pending_override | The agent states a reversible assumption and what would trigger escalation. Show the assumption to the owner and keep the question open. Proceed only with authorized work within that assumption. |
| human_decides | Ask the owner before making the dependent choice. Keep independent work available. Use for consequential commitments, conflicting owner instructions, or choices only the owner can settle. |

On escalation keep the ID, change the route to human_decides and log the trigger. On a human override, preserve the previous assumption or answer in the log, record the owner's words and source, and groom affected work before using the new decision. Silence leaves the question open. For answered questions record answer, answered_by and evidence. Before releasing blocked work check that the answer satisfies its release condition.

For “what needs me?” list open human_decides items first, then reversible assumptions the owner can override, with IDs and affected outcomes. Agent investigations have their own list. The route describes the next action, independent of business priority.
