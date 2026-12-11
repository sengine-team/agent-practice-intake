---
kind: issue
status: active
level: I1
owner: Standard Ebooks
created: 2026-12-11
last_verified: 2026-12-11
---

# Prototype compressed, searchable Google Groups storage

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Accepted (2026-12-11, scratch prototype)
- **Requester / source:** Owner, Public Domain thread
- **Read when:** benchmarking archive storage, restoration or search.
- **Search terms:** Standard Ebooks, Google Groups, SQLite, FTS5, Zstandard, DuckDB, semantic search
- **Relates to:** [Public Domain intake](../interviews/2026-12-11-public-domain-catch-up-and-search.md)

## Summary

Test whether Standard Ebooks research can search a smaller local copy of the Google Groups archive and still cite and restore the original pages. Use the results to recommend a storage and search approach.

## User Need / Problem

The Dec 11 plan matched 4,461 manifest rows to 4,461 saved HTML files totaling 6,027,180,041 bytes. The downloader and existing research commands use the manifest and raw HTML. The search must preserve the thread and message references researchers use.

## Proposed Behavior

Benchmark a fixed-seed sample of about 200 captures. Include all 17 December captures and extremes of size and message count. Use the existing post parser and record parse gaps. Start with SQLite FTS5 and independently restorable per-file Zstandard frames at levels 1, 3 and 9.

## Acceptance Criteria

1. `intake:ac-groups-restore` — Restore every sample file with its original path, length, SHA-256 and bytes. Confirm parser and citation parity.
2. `intake:ac-groups-search` — Return thread and message identifiers, links and snippets. Check token phrases and literal substrings against direct scans and research examples. Include punctuation, accents, short strings and `z3998:phoneme`.
3. `intake:ac-groups-benchmark` — Report persisted bytes for payload, metadata, indexes and sidecars. Measure build time, peak memory, cold and warm search, point restoration and daily-batch updates. Compare them with raw storage and locally available alternatives. Include reproducible commands, limitations and a measured recommendation.
4. `intake:ac-groups-refresh` — Compare no-op, append, replacement, partial lines, source drift, crash and retry with a clean rebuild. Read only complete manifest lines. Defer missing or unstable files. Verify that the cursor and search data stay consistent.

## Non-goals

- Live migration, search cutover, publication, external API calls or uploads, network dependency installs, or spend.
- Tracked edits or commits in the archive or research repositories.

## Constraints / Compatibility

Keep the raw archive authoritative. Preserve both ledgers, the downloader, the daily timer and the live research paths. Keep code, test data and results in a dedicated local scratch directory. Build and query the index offline with already-local tools.

## Evidence / Examples

The [intake interview](../interviews/2026-12-11-public-domain-catch-up-and-search.md) records the owner’s question and continuation. Agent Ops plan `b-20261211-1402-81cb` records the baseline, search cases and update checks.

## Alternatives Considered

When available offline, compare DuckDB with Zstandard Parquet using original bytes and an equivalent search workload. Measure the size and benefit of a trigram index if feasible. If a working offline embedder is already available, compare semantic retrieval on held-out paraphrases using Recall@10 and latency. These comparisons come from the plan.

## Open Questions

The benchmark will establish the measured tradeoffs and report any alternatives it could not run locally.

## Handoff Target

Standard Ebooks handoff `h-20261211-1405-f19f` routed the scratch benchmark to `d-20261211-1406-cff7` under plan `b-20261211-1402-81cb`. Brief `b-20261211-1406-7b2e` records the launch. Close the task using the worker’s measured results and reproducible artifact paths.

## Resolution

The owner authorized the scratch benchmark on Dec 11 and delegated routine decisions. A live cutover would require separate authorization.

## Work graph

```yaml
- id: intake:req-google-groups-search-prototype
  kind: request
  links:
    originates_from: [intake:obs-google-groups-compressed-search, intake:obs-public-domain-continue-two-plans]
- id: intake:ac-groups-restore
  kind: criterion
  check: Verify path, length, SHA-256, bytes, parser output and citation parity for every sample restore.
  links:
    part_of: intake:req-google-groups-search-prototype
- id: intake:ac-groups-search
  kind: criterion
  check: Verify citation-bearing token phrase and literal substring results against reference queries and direct scans.
  links:
    part_of: intake:req-google-groups-search-prototype
- id: intake:ac-groups-benchmark
  kind: criterion
  check: Report measured footprint, build and update cost, query and restore performance, and comparable alternatives.
  links:
    part_of: intake:req-google-groups-search-prototype
- id: intake:ac-groups-refresh
  kind: criterion
  check: Replay update and interruption cases and compare resulting index and cursor with a clean rebuild.
  links:
    part_of: intake:req-google-groups-search-prototype
- id: intake:task-google-groups-search-prototype
  kind: task
  state: in_progress
  check: Dispatch receipt links reproducible scratch artifacts, parity and retry evidence, measurements and a recommendation.
  links:
    part_of: intake:req-google-groups-search-prototype
    governed_by: [intake:ac-groups-restore, intake:ac-groups-search, intake:ac-groups-benchmark, intake:ac-groups-refresh]
```
