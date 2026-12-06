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
