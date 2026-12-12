---
status: active
owner: agent-practice
created: 2026-12-11
last_verified: 2026-12-11
kind: issue
level: I1
---

# Support sidecar-repo documentation with full CLI, MCP, and CI parity

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-11
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Unranked
- **Requester / source:** Agent Ops dispatch `d-20261212-0401-dcc2`, 2026-12-11
- **Read when:** evaluating, triaging, designing, or implementing sidecar-repository documentation parity across agent-practice-docs, agent-practice-builds, and agent-practice-sprawl.
- **Search terms:** sidecar repository, sidecar_repo, docs_root, agent-practice-docs, agent-practice-builds, agent-practice-sprawl, verify_features.py, feature_drift.py, verify-app, doc-sprawl, refers_to, cross-repo links, parity
- **Relates to:** [Intake work](../context/intent-map.md), [Sidecar Build path for apps we do not own](2026-12-12-sidecar-build-path.md)

## Summary

Projects need to store governed documentation either inside the main repository at `<main>/docs/` or in a dedicated sidecar repository at `<sidecar>/docs/` and get identical results from every CLI command, MCP tool, and CI gate. Today `agent-practice-docs`, `agent-practice-builds`, and `agent-practice-sprawl` assume `docs/` lives inside `<main>` and reject or miss paths outside that single checkout. Adding one explicit, opt-in sidecar pointer in `<main>` unlocks full parity across all three tools without weakening path-safety checks.

## User Need / Problem

- **Who:** Maintainers, agents, and CI pipelines operating projects whose documentation lives in a companion repository separate from application code.
- **Current friction:** Repositories that separate docs into a sidecar checkout lose automated doc indexing, MCP retrieval, cross-repo code-to-doc reference scanning, feature verification, feature-drift checks, and doc-sprawl checks. Running `agent-practice-docs`, `verify_features.py`, `feature_drift.py`, or `agent-practice-sprawl doc-sprawl` against `<main>` either fails path-containment checks, silently reads an empty `docs/features/` directory, or scans only `<main>`'s files.
- **Desired outcome:** Pointing CLI, MCP, and CI tools at `<main>` resolves the configured `<sidecar>/docs/` root transparently and returns the exact same findings, search rankings, orphan checks, broken-link checks, feature proofs, drift reports, and doc-sprawl findings as an in-repo `<main>/docs/` layout.

## Proposed Behavior

### 1. Configuration and discovery contract

A main repository opts in through an explicit pointer in `agent-practice-docs.toml`, such as `sidecar_repo` and optional `docs_root`, or an agreed shared suite config key read by `agent-practice-docs`, `agent-practice-builds`, and `agent-practice-sprawl`. The setting accepts a relative sibling path such as `../<project>-docs` resolved against `<main>` and supports a safe environment variable override for CI checkouts and isolated worktrees.

When no sidecar is configured, every tool keeps today's in-repo behavior unchanged. When a sidecar is configured and the target checkout or configured docs root is missing, unreadable, or not a directory, every CLI command, MCP tool, and CI script fails with a non-zero exit code or structured error naming the configured path and override variable. No tool silently falls back to an empty doc set.

Path-safety checks extend `resolve_within` to allow only two explicit roots: `<main>` and the resolved `<sidecar>` checkout. Symlinks and `..` segments that escape either declared root still fail containment checks.

### 2. Full `agent-practice-docs` CLI and MCP parity

Running `search`, `show`, `neighbors`, `graph`, `check`, `reindex`, `memory`, and `handoff` through either the `agent-practice-docs` CLI or the matching `agent_practice_docs_*` MCP tools with `--repo <main>` resolves transparently across `<main>` and `<sidecar>`.

- **Stable doc IDs:** Indexed sidecar documents keep the same canonical POSIX IDs they would have in-repo, such as `docs/context/current-state.md`, `docs/features/install.md`, and `docs/handoff/...`. Existing `infer_map`, `orphan_exclude`, `required_section_exclude`, `docs/features/README.md` checks, and `show` or `neighbors` queries work unchanged.
- **Index storage:** The SQLite index and parse caches remain stored under `<main>/.agent-practice-docs/` so indexing never dirties the sidecar checkout. Incremental cache keys include both `<main>` and `<sidecar>` git `HEAD` revisions.
- **Freshness and git history:** Git file discovery (`git ls-files`), `git_mtime` freshness lookup, touched-file frontmatter checks, and abandonment checks query `<sidecar>`'s git history for sidecar docs and `<main>`'s git history for main-repo files.
- **Handoff and memory:** All `handoff` subcommands (`name`, `active`, `list`, `scan`, `retire`, `prune`) operate on `<sidecar>/docs/handoff/` while retaining `docs/handoff/**` hard-exclusion from the main doc graph. Repo-scoped `[memory]` identity and lookups resolve cleanly when invoked against `<main>`.

### 3. Cross-repo code-to-doc reference and link resolution

The non-Markdown `refers_to` scanner (`discover_reference_sources` and `scan_reference_source`) scans code and config files in `<main>` according to `reference_include` and `reference_exclude` and resolves mentions such as `docs/features/foo.md#section` against the indexed sidecar doc IDs and heading index.

Markdown body links and Agent Index convention edges inside `<sidecar>` docs resolve intra-sidecar doc links and evidence or source-file targets inside `<main>`, bounded strictly to the declared `<main>` and `<sidecar>` roots. Orphan detection and dangling-link checks produce the same results as when `docs/` lives inside `<main>`.

### 4. `agent-practice-builds` and `agent-practice-sprawl` parity

All downstream suite tools read the same sidecar config contract from `<main>`:

- **`verify_features.py`:** Discovers feature docs from the resolved sidecar `docs/features/` directory when no explicit target overrides it, while still executing fenced shell proof blocks with `REPO_ROOT` set to `<main>` so proofs exercise the main repository's binaries and scripts.
- **`feature_drift.py`:** Resolves `docs/features/*.md` through the sidecar contract instead of reading only `<main>/docs/features/` and returning an empty string when absent.
- **`verify-app` feature-map lookup:** Skill guidance and helpers in `create-verification-skill`, `migrate-features`, and `maintain-verification-skill` resolve the configured sidecar `docs/features/` path when listing features or checking feature-to-source freshness against `<main>`'s git changes.
- **`agent-practice-sprawl`:** `doc-sprawl` resolves the configured sidecar docs root transparently in both default preview mode and `--agent-practice-docs` mode so Markdown enumeration, empty-file detection, identical-byte duplicate detection, and `agent-practice-docs cleanup --repo <main> --dry-run --json` match in-repo output. Any Sprawl doc lint rules targeting `docs/` such as `adr-lint` and `plan-lint` resolve through the same helper.

### 5. Deterministic parity test suite

A shared fixture test constructs one canonical sample project containing main-repo code with non-Markdown doc references, a CLI and `justfile` surface, governed docs, feature docs with shell proofs, handoff records, and seeded findings for an orphan doc, a broken link, a feature-drift item, and a duplicate or empty Markdown file.

The test materializes the fixture in both layouts: in-repo `<main>/docs/` and sidecar `<sidecar>/docs/` wired via `<main>`'s config. It runs `agent-practice-docs` (`reindex`, `check`, `search`, `neighbors`, `show`, `handoff`), `agent-practice-builds` (`verify_features.py`, `feature_drift.py`), and `agent-practice-sprawl` (`doc-sprawl`) against both layouts, normalizes only absolute checkout paths and runtime timestamps, and asserts identical structured outputs and exit codes.

## Acceptance Criteria

1. **Config discovery, failure mode, and path safety.** Configuring a sidecar pointer in `<main>` resolves a relative sibling path and honors the documented environment override. A missing or unreadable sidecar fails with a non-zero exit status or structured error naming the expected path. Any path or symlink attempting to escape `<main>` and `<sidecar>` is rejected by containment checks. Unconfigured repos behave identically to today.
2. **Full `agent-practice-docs` CLI and MCP parity.** Running `search`, `show`, `neighbors`, `graph`, `check`, `reindex`, `memory`, and `handoff` via CLI and MCP against `--repo <main>` resolves into `<sidecar>` transparently, keeps index and cache artifacts under `<main>/.agent-practice-docs/`, tracks freshness and git mtimes from `<sidecar>`'s git history for sidecar docs, and preserves canonical `docs/...` doc IDs.
3. **Cross-repo references and link checks.** Non-Markdown `refers_to` scanning reads code and config files in `<main>` and resolves references and heading anchors to docs in `<sidecar>`. Links from `<sidecar>` docs resolve intra-sidecar docs and `<main>` evidence targets within the two declared roots. Orphan detection and dangling-link checks match the in-repo layout.
4. **`agent-practice-builds` and `agent-practice-sprawl` parity.** `verify_features.py` discovers sidecar `docs/features/*.md` and runs proofs with `REPO_ROOT=<main>`. `feature_drift.py` reads sidecar `docs/features/*.md` when comparing live CLI help and `just --list`. `verify-app` feature-map lookup and `agent-practice-sprawl doc-sprawl` resolve the sidecar docs root transparently with identical findings to in-repo docs.
5. **Deterministic dual-layout parity test.** A fixture test runs the same project in both in-repo and sidecar layouts and asserts identical exit codes and identical normalized outputs for `check`, `search`, orphan detection, `feature_drift.py`, `verify_features.py`, and `agent-practice-sprawl doc-sprawl`.

## Non-goals

- Supporting multiple simultaneous sidecar documentation repositories for a single main repository.
- Fetching, cloning, or auto-updating a remote sidecar repository during `check`, `reindex`, or CI runs.
- Syncing commits, branches, or pull requests automatically between `<main>` and `<sidecar>`.
- Allowing arbitrary filesystem paths outside the explicitly declared `<main>` and `<sidecar>` roots.
- Requiring repos with in-repo `<main>/docs/` to change their configuration or workflow.

## Constraints / Compatibility

- Existing single-repo `agent-practice-docs.toml` files must keep working with zero changes when no sidecar key is set.
- `agent-practice-docs`, `agent-practice-builds`, and `agent-practice-sprawl` must parse the same sidecar config contract without introducing circular package dependencies between the three repos; each tool can parse the narrow TOML key and env override directly or share a tiny zero-dependency contract.
- Path containment must enforce physical-path checks so symlinks inside `<main>` or `<sidecar>` cannot leak files from outside those two roots.
- Index writes must stay confined to `<main>/.agent-practice-docs/` so read-only CI checkouts of `<sidecar>` do not fail or become dirty.
- This request stays `Proposed` until the owner accepts it.

## Evidence / Examples

Dispatch `d-20261212-0401-dcc2` requested this backlog item to specify full sidecar-repo documentation parity across `agent-practice-docs`, `agent-practice-builds`, and `agent-practice-sprawl`.

Direct inspection of the three repositories on 2026-12-11 confirmed the exact single-repo assumptions that block sidecar layouts today:

- **`agent-practice-docs`:** `src/agent_practice_docs/core/config.py` defines `roots = ["."]` and `include = ["*.md", "docs/**/*.md"]` with no sidecar pointer. `src/agent_practice_docs/core/safety.py` enforces `resolve_within(repo_root, roots, rel)` strictly inside `repo_root`. `src/agent_practice_docs/core/discover.py` lists files only via `git -C <repo_root> ls-files`. `src/agent_practice_docs/index/indexer.py` runs `_git_head(repo_root)`, `git_mtime(repo_root, rel)`, and `_references.discover_reference_sources(repo_root, ...)` against the single `repo_root`. `interfaces/cli/workflow_commands.py` and `interfaces/mcp/handoff_tools.py` default `handoff` to `docs/handoff` under `repo_root`.
- **`agent-practice-builds`:** `scripts/feature_drift.py` hardcodes `root = repo / "docs" / "features"` in `read_docs` and returns `""` when that directory is missing or a symlink. `scripts/verify_features.py` resolves `--features-dir` (`docs/features`) relative to `repo_root` with no config lookup. `plugin/skills/create-verification-skill/SKILL.md` assumes `.agents/skills/verify-app/SKILL.md` maps `docs/features/<slug>.md` inside the main repo.
- **`agent-practice-sprawl`:** `scripts/lib/agent_practice_sprawl/doc_sprawl.py` walks only `listed_files(root)`, rejects symlinked Markdown files with `file.resolve() == file`, and passes `--repo <root>` to `agent-practice-docs cleanup`. `adrlint.py` hardcodes `ADR_DIR = "docs/adr"` and `config.py` hardcodes `DEFAULT_PLAN_GLOBS = ("docs/**/plans/*.md",)`.

Worked example: A project `acme-app` keeps code in `../acme-app` and docs in `../acme-app-docs/docs/`. `acme-app/agent-practice-docs.toml` points to `../acme-app-docs`. When CI checks out both repos side by side and runs `agent-practice-docs check --strict --repo .`, `python3 scripts/feature_drift.py . --strict`, `python3 scripts/verify_features.py --strict-coverage`, and `agent-practice-sprawl doc-sprawl` inside `acme-app`, every command reads `../acme-app-docs/docs/`, scans `acme-app` source files for `docs/...` mentions, runs feature proofs against `acme-app`, and reports the exact same output as if `docs/` lived inside `acme-app`.

## Alternatives Considered

1. **Symlink `<main>/docs -> ../<sidecar>/docs`.** Rejected because `agent-practice-docs` git mode (`git ls-files`) sees only a symlink blob rather than sidecar files, `git_mtime` reads `<main>` instead of `<sidecar>`, `feature_drift.py` and `doc_sprawl.py` explicitly reject symlinks, and Windows checkouts handle symlinks inconsistently.
2. **Git submodules.** Rejected because submodules couple commit SHAs across repos, add friction to routine doc edits, and still require separate git-history handling in `agent-practice-docs`.
3. **Run tools directly against `<sidecar>`.** Rejected because `<sidecar>` does not contain `<main>`'s source code, CLI binaries, `justfile`, or non-Markdown code references, breaking `refers_to` scanning, orphan detection, `verify_features.py`, and `feature_drift.py`.
4. **Copy `<sidecar>/docs` into `<main>/docs` in CI before running gates.** Rejected because local CLI and MCP sessions still break, git history and freshness mtimes are lost on copied files, and edits risk going to the copied directory instead of the real sidecar.

## Open Questions

- `intake:q-sidecar-docs-config-owner`. Assumption: declare the sidecar pointer in `agent-practice-docs.toml` so repos do not need a new top-level config file, and have `agent-practice-builds` and `agent-practice-sprawl` read the same key. Raise to the owner if a separate shared suite config file is preferred.
- `intake:q-sidecar-docs-root-files`. Assumption: root-level main-repo Markdown files such as `README.md`, `AGENTS.md`, and `AGENT-PRACTICE-DOCS.md` stay indexed from `<main>` while `docs/**` resolves from `<sidecar>`, with duplicate path collisions failing explicitly. Raise to the owner if `<sidecar>` should own every Markdown file including root docs.
- `intake:q-sidecar-docs-sprawl-scope`. Assumption: Sprawl's `adr-lint` and `plan-lint` resolve the sidecar docs root through the same helper in the same milestone as `doc-sprawl`. Raise to the owner if `doc-sprawl` should ship alone first.

## Handoff Target

When the owner accepts this request, write a cross-repo design spec for the shared config contract and file child specs or implementation plans in `agent-practice-docs`, `agent-practice-builds`, and `agent-practice-sprawl`. Keep end-to-end dual-layout parity verification tracked on this request. Leave child links empty until acceptance.

## Resolution

_Proposed._ The owner has not accepted implementation.

## Work graph

```yaml
- id: intake:obs-sidecar-docs-parity
  kind: observation
  links: {}
- id: intake:req-sidecar-docs-parity
  kind: request
  links:
    originates_from:
      - intake:obs-sidecar-docs-parity
- id: intake:ac-sidecar-docs-config
  kind: criterion
  check: An explicit opt-in sidecar pointer in main-repo config resolves relative sibling paths and a safe env override, fails non-zero with an actionable error when the sidecar checkout is missing or unreadable, preserves strict containment within the declared main and sidecar roots against symlink or parent-traversal escapes, and leaves unconfigured repos unchanged.
  links:
    part_of: intake:req-sidecar-docs-parity
- id: intake:ac-sidecar-docs-cli-mcp
  kind: criterion
  check: Running search, show, neighbors, graph, check, reindex, memory, and handoff via agent-practice-docs CLI and MCP against --repo <main> resolves into the configured sidecar transparently, stores index and cache state under <main>/.agent-practice-docs/ keyed on both git HEADs, tracks freshness and git mtimes from the sidecar repo history, and preserves canonical docs/... doc IDs.
  links:
    part_of: intake:req-sidecar-docs-parity
- id: intake:ac-sidecar-docs-cross-refs
  kind: criterion
  check: The non-Markdown refers_to scanner scans code and config files in <main> and resolves doc paths and heading anchors in <sidecar>, sidecar Markdown links resolve intra-sidecar docs and <main> evidence targets within declared roots, and orphan and dangling-link checks match the in-repo layout.
  links:
    part_of: intake:req-sidecar-docs-parity
- id: intake:ac-sidecar-docs-builds-sprawl
  kind: criterion
  check: verify_features.py discovers sidecar docs/features/*.md while running proof blocks with REPO_ROOT=<main>, feature_drift.py compares live CLI help and just recipes against sidecar docs/features/*.md, verify-app feature-map lookups resolve the sidecar docs root, and agent-practice-sprawl doc-sprawl produces identical findings to an in-repo docs layout.
  links:
    part_of: intake:req-sidecar-docs-parity
- id: intake:ac-sidecar-docs-parity-tests
  kind: criterion
  check: A deterministic fixture test runs the same sample project with seeded findings in both in-repo (<main>/docs/) and sidecar (<sidecar>/docs/) layouts and asserts identical exit codes and identical normalized outputs for check, search, orphan detection, feature_drift.py, verify_features.py, and doc-sprawl.
  links:
    part_of: intake:req-sidecar-docs-parity
- id: intake:q-sidecar-docs-config-owner
  kind: question
  question:
    prompt: Should the canonical sidecar repo pointer live inside agent-practice-docs.toml (read by Builds and Sprawl too) or in a new shared suite config file?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-sidecar-docs-parity
      - intake:ac-sidecar-docs-config
      - intake:ac-sidecar-docs-builds-sprawl
    assumption: Store the pointer in agent-practice-docs.toml so repos do not add a new top-level config file, and have agent-practice-builds and agent-practice-sprawl parse the same key and env override.
    escalate_when: The owner wants a separate shared suite config file instead of reusing agent-practice-docs.toml.
  links:
    originates_from:
      - intake:obs-sidecar-docs-parity
- id: intake:q-sidecar-docs-root-files
  kind: question
  question:
    prompt: When a sidecar repo is configured, should root-level Markdown files in <main> (README.md, AGENTS.md, AGENT-PRACTICE-DOCS.md) stay indexed from <main> while docs/** resolves from <sidecar>, or should <sidecar> own every indexed Markdown file?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-sidecar-docs-parity
      - intake:ac-sidecar-docs-cli-mcp
      - intake:ac-sidecar-docs-cross-refs
    assumption: Root-level main-repo Markdown files remain indexed from <main> while docs/** resolves from <sidecar>, and any duplicate doc ID across both roots fails explicitly.
    escalate_when: The owner wants <sidecar> to own every indexed Markdown file including root docs.
  links:
    originates_from:
      - intake:obs-sidecar-docs-parity
- id: intake:q-sidecar-docs-sprawl-scope
  kind: question
  question:
    prompt: Should Sprawl's adr-lint and plan-lint (docs/adr/ and docs/**/plans/*.md) resolve the configured sidecar docs root in the same milestone as doc-sprawl?
    route: assume_pending_override
    status: open
    affects:
      - intake:req-sidecar-docs-parity
      - intake:ac-sidecar-docs-builds-sprawl
    assumption: Yes. Resolve adr-lint, plan-lint, and doc-sprawl through the same sidecar docs-root helper so every Sprawl doc check matches in-repo behavior.
    escalate_when: The owner wants doc-sprawl parity shipped first and adr-lint/plan-lint deferred to a follow-up.
  links:
    originates_from:
      - intake:obs-sidecar-docs-parity
```
