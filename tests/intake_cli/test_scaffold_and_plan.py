"""Unit tests for the deterministic record scaffolder and ADR-0003 plan compiler."""

from __future__ import annotations

import json
import re
import shlex
from typing import TYPE_CHECKING

import pytest
from intake_cli.cli import main
from intake_cli.graph_loader import RepoTarget, load_graph
from intake_cli.graph_ops import validate_graph
from intake_cli.plan_compiler import PlanCompileError, PlanConfig, compile_plan
from intake_cli.scaffolder import (
    FeatureRequestSpec,
    InterviewSpec,
    ScaffoldError,
    check_session_lock,
    scaffold_feature_request,
    scaffold_interview,
)

if TYPE_CHECKING:
    from pathlib import Path

_UNIT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_VALID_TIERS = {"T1", "T2-light", "T2-build", "T3"}
_VALID_MODES = {"route", "plan", "consult", "research", "intake", "build", "review"}


def _seed_intent_map(repo: Path) -> Path:
    intent = repo / "docs/context/intent-map.md"
    intent.parent.mkdir(parents=True, exist_ok=True)
    intent.write_text(
        "---\nkind: process\nstatus: active\nlast_verified: 2026-12-01\n---\n"
        "# Work\n\n"
        "- [Existing doc](../feature-requests/existing.md)\n",
        encoding="utf-8",
    )
    return intent


def test_scaffold_interview_and_feature_request_sync_and_validate(
    tmp_path: Path,
) -> None:
    """Scaffolded interview and request pass validation and link intent-map."""
    repo = tmp_path / "demo-app"
    repo.mkdir()
    intent = _seed_intent_map(repo)

    iv = scaffold_interview(
        InterviewSpec(
            repo_root=repo,
            slug="fast-search",
            title="Fast catalog search",
            scope="Search latency and keyboard navigation.",
            date="2026-12-12",
            session="agent-a",
        )
    )
    assert iv.record_path == repo / "docs/interviews/2026-12-12-fast-search.md"
    assert iv.intent_map_updated is True
    assert check_session_lock(iv.record_path) == "agent-a"
    assert iv.node_ids == ("demo-app:obs-fast-search",)

    with pytest.raises(ScaffoldError, match="owned by session 'agent-a'"):
        scaffold_interview(
            InterviewSpec(
                repo_root=repo,
                slug="fast-search",
                title="Fast catalog search",
                scope="Duplicate attempt.",
                date="2026-12-12",
            )
        )

    req = scaffold_feature_request(
        FeatureRequestSpec(
            repo_root=repo,
            slug="fast-search",
            title="Return catalog search results under 200 ms",
            date="2026-12-12",
            owner="demo-team",
            level="I2",
            priority="High - blocks daily lookup",
            interview_path="docs/interviews/2026-12-12-fast-search.md",
            originates_from=iv.node_ids,
        )
    )
    assert req.record_path == repo / "docs/feature-requests/2026-12-12-fast-search.md"
    assert req.intent_map_updated is True
    text = req.record_path.read_text(encoding="utf-8")
    assert "agent-practice-docs: ignore" not in text
    assert "FEATURE REQUEST TEMPLATE" not in text
    assert "status: active" in text
    assert "- **Status:** active" in text
    assert "level: I2" in text
    assert "- **Level:** I2" in text
    assert "last_verified: 2026-12-12" in text
    assert "- **Last verified:** 2026-12-12" in text
    assert "- **Request state:** Proposed" in text
    assert "## Loop contract" in text
    assert "- **Outcome signal:**" in text
    assert "- **Proxy-break check:**" in text
    assert "- **Recovery:**" in text
    assert "[Source interview](../interviews/2026-12-12-fast-search.md)" in text

    intent_text = intent.read_text(encoding="utf-8")
    assert "last_verified: 2026-12-12" in intent_text
    assert "(../interviews/2026-12-12-fast-search.md)" in intent_text
    assert "(../feature-requests/2026-12-12-fast-search.md)" in intent_text

    graph = load_graph([RepoTarget("demo-app", repo)])
    assert validate_graph(graph) == []
    assert set(graph.nodes) == {"demo-app:obs-fast-search", "demo-app:req-fast-search"}
    req.record_path.rename(req.record_path.with_name("2026-12-13-fast-search.md"))
    graph = load_graph([RepoTarget("demo-app", repo)])
    assert graph.nodes["demo-app:req-fast-search"].filing_date == "2026-12-12"


def test_scaffold_dry_run_and_validation_errors(tmp_path: Path) -> None:
    """Dry-run writes nothing, and invalid slugs/dates fail with ScaffoldError."""
    repo = tmp_path / "proj"
    repo.mkdir()
    _seed_intent_map(repo)

    res = scaffold_feature_request(
        FeatureRequestSpec(
            repo_root=repo,
            slug="preview-only",
            title="Preview feature",
            date="2026-12-12",
            dry_run=True,
        )
    )
    assert not res.record_path.exists()
    assert res.intent_map_updated is True
    assert "preview-only" not in (repo / "docs/context/intent-map.md").read_text(
        encoding="utf-8"
    )

    with pytest.raises(ScaffoldError, match="slug"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="Bad_Slug!",
                title="Bad",
                date="2026-12-12",
            )
        )
    with pytest.raises(ScaffoldError, match="YYYY-MM-DD"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="good-slug",
                title="Bad date",
                date="12/12/2026",
            )
        )
    with pytest.raises(ScaffoldError, match="invalid calendar date"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="good-slug",
                title="Feb 31",
                date="2026-02-31",
            )
        )
    with pytest.raises(ScaffoldError, match="single line"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="good-slug",
                title="Line one\nLine two",
                date="2026-12-12",
            )
        )
    with pytest.raises(ScaffoldError, match="duplicate"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="good-slug",
                title="Dup origin",
                date="2026-12-12",
                originates_from=("proj:obs-a", "proj:obs-a"),
            )
        )
    with pytest.raises(ScaffoldError, match="self-link"):
        scaffold_feature_request(
            FeatureRequestSpec(
                repo_root=repo,
                slug="good-slug",
                title="Self link",
                date="2026-12-12",
                node_id="proj:req-self",
                originates_from=("proj:req-self",),
            )
        )


def test_scaffold_uses_local_template_and_cli_rejects_missing_repo(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Local TEMPLATE.md takes precedence, and CLI rejects nonexistent --repo."""
    repo = tmp_path / "custom"
    (repo / "docs/feature-requests").mkdir(parents=True)
    (repo / "docs/feature-requests/TEMPLATE.md").write_text(
        "<!-- agent-practice-docs: ignore -->\n"
        "---\nStatus: active\nOwner: <owner>\nCreated: <YYYY-MM-DD>\n"
        "Last verified: <YYYY-MM-DD>\nKind: issue\nLevel: I1\n---\n"
        "# <One-line user need or capability request>\n\n"
        "## Agent Index\n\n"
        "- **Relates to:** [<governed doc>](<relative/path.md>)\n\n"
        "Custom local marker.\n",
        encoding="utf-8",
    )
    rc = main(
        [
            "scaffold",
            "feature-request",
            "--repo",
            str(repo),
            "--slug",
            "local-tpl",
            "--title",
            "Use local template",
            "--date",
            "2026-12-12",
            "--no-intent-map",
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    text = (repo / "docs/feature-requests/2026-12-12-local-tpl.md").read_text(
        encoding="utf-8"
    )
    assert payload["intent_map_updated"] is False
    assert "Custom local marker." in text
    assert "- **Relates to:** None" in text

    bad_rc = main(
        [
            "scaffold",
            "interview",
            "--repo",
            str(tmp_path / "missing-repo"),
            "--slug",
            "x",
            "--title",
            "X",
            "--scope",
            "Scope",
        ]
    )
    assert bad_rc == 1
    assert "repository directory not found" in capsys.readouterr().err


def _extract_units_rows(markdown: str) -> list[list[str]]:
    in_units = False
    rows: list[list[str]] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            if in_units:
                break
            in_units = stripped == "## Units"
            continue
        if in_units and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            rows.append(cells)
    return rows


def test_compile_plan_emits_valid_adr0003_table_and_ordering(tmp_path: Path) -> None:
    """Compiled plan has valid Run policy, ADR-0003 9-column table, and topo order."""
    repo = tmp_path / "work"
    (repo / "docs/feature-requests").mkdir(parents=True)
    (repo / "docs/feature-requests/2026-12-12-accepted.md").write_text(
        """# Accepted delivery

## Agent Index

- **Request state:** Accepted (2026-12-12)

## Loop contract

- **Recovery:** Restore the prior parser and drop queued jobs.

## Work graph

```yaml
- id: app:rule-safe
  kind: rule
  links: {}
- id: app:req-core
  kind: request
  links:
    governed_by: [app:rule-safe]
- id: app:task-base
  kind: task
  state: open
  check: Build base parser
  links:
    part_of: app:req-core
- id: app:task-cli
  kind: task
  state: open
  check: Wire CLI command
  links:
    part_of: app:req-core
    blocked_by:
      - target: app:task-base
        release_check: Base parser tests pass
- id: app:task-blocked-human
  kind: task
  state: open
  check: Wait on owner
  links:
    part_of: app:req-core
    blocked_by:
      - target: app:q-owner
        release_check: Owner approves format
- id: app:q-owner
  kind: question
  question:
    prompt: Pick output format?
    route: human_decides
    status: open
    affects: [app:task-blocked-human]
  links: {}
- id: app:q-spike
  kind: question
  question:
    prompt: Check existing parser hooks?
    route: agent_investigates
    status: open
    affects: [app:task-base]
    escalate_when: Hook API is missing.
  links: {}
```
""",
        encoding="utf-8",
    )
    (repo / "docs/feature-requests/2026-12-12-proposed.md").write_text(
        """# Proposed feature

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: app:req-later
  kind: request
  links: {}
```
""",
        encoding="utf-8",
    )

    graph = load_graph([RepoTarget("app", repo)])
    plan = compile_plan(
        graph,
        PlanConfig(
            title="App backlog run",
            default_module="core",
            default_check="just ci",
            module_map={"app:task-cli": "cli"},
            rev_map={"app:task-cli": 4},
        ),
    )

    rows = _extract_units_rows(plan.markdown)
    assert rows[0] == [
        "id",
        "title",
        "modules",
        "depends_on",
        "skeleton",
        "check",
        "tier",
        "mode",
        "irreversibility",
    ]
    data_rows = rows[2:]
    unit_ids = [r[0] for r in data_rows]
    assert unit_ids.index("app-task-base") < unit_ids.index("app-task-cli")
    assert "app-q-spike" in unit_ids
    assert "app-req-later" in unit_ids
    assert "app-task-blocked-human" not in unit_ids

    by_id = {r[0]: r for r in data_rows}
    assert by_id["app-task-cli"][2] == "cli"
    assert by_id["app-task-cli"][3] == "app-task-base"
    assert by_id["app-task-cli"][6] == "T3"
    assert by_id["app-task-cli"][7] == "build"
    assert by_id["app-task-cli"][8] == "4"
    assert by_id["app-req-later"][7] == "research"
    assert by_id["app-req-later"][2] == "-"

    for row in data_rows:
        assert _UNIT_ID_RE.fullmatch(row[0])
        assert row[0] != "integration"
        assert row[4] in {"yes", "no"}
        assert row[5].startswith("`")
        assert row[5].endswith("`")
        assert shlex.split(row[5].strip("`"))
        assert row[6] in _VALID_TIERS
        assert row[7] in _VALID_MODES
        assert 0 <= int(row[8]) <= 5

    assert any(p.graph_id == "app:task-blocked-human" for p in plan.parked)
    assert "app:rule-safe" in plan.markdown
    assert "## Run policy" in plan.markdown
    assert "### Needs owner decision (`human_decides`)" in plan.markdown


def test_compile_plan_skeleton_and_cycle_rejection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Empty backlog emits intake skeleton; cycles fail; CLI writes --out and --json."""
    empty_repo = tmp_path / "empty"
    (empty_repo / "docs").mkdir(parents=True)
    out_plan = tmp_path / "out/plan.md"

    rc = main(
        [
            "compile-plan",
            "--repo",
            str(empty_repo),
            "--out",
            str(out_plan),
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["units"]) == 1
    assert payload["units"][0]["mode"] == "intake"
    assert payload["units"][0]["skeleton"] is True
    assert out_plan.is_file()

    cyc_repo = tmp_path / "cyc"
    (cyc_repo / "docs").mkdir(parents=True)
    (cyc_repo / "docs/cyc.md").write_text(
        """## Work graph

```yaml
- id: c:one
  kind: task
  state: open
  check: one
  links:
    blocked_by:
      - target: c:two
        release_check: two done
- id: c:two
  kind: task
  state: open
  check: two
  links:
    blocked_by:
      - target: c:one
        release_check: one done
```
""",
        encoding="utf-8",
    )
    with pytest.raises(PlanCompileError, match="blocking cycle"):
        compile_plan(load_graph([RepoTarget("c", cyc_repo)]))


def test_compile_plan_policy_flags_release_checks_and_validation(
    tmp_path: Path,
) -> None:
    """Test rev ceiling, research gating, release checks, skeleton, and validation."""
    repo = tmp_path / "pol"
    (repo / "docs/feature-requests").mkdir(parents=True)
    (repo / "docs/feature-requests/2026-12-12-prop.md").write_text(
        """# Proposed prereq

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: p:req-prop
  kind: request
  links: {}
```
""",
        encoding="utf-8",
    )
    (repo / "docs/feature-requests/2026-12-12-acc.md").write_text(
        """# Accepted work

## Agent Index

- **Request state:** Accepted

## Work graph

```yaml
- id: p:task-done
  kind: task
  state: done
  check: already finished
  links: {}
- id: p:task-after-done
  kind: task
  state: open
  check: verify done check before start
  links:
    blocked_by:
      - target: p:task-done
        release_check: artifact checksum matches
- id: p:task-after-prop
  kind: task
  state: open
  check: depends on proposed request
  links:
    blocked_by:
      - target: p:req-prop
        release_check: proposed request implemented
```
""",
        encoding="utf-8",
    )

    graph = load_graph([RepoTarget("p", repo)])

    # With allow_proposed_up_to_rev=None, p:req-prop compiles as research, so
    # p:task-after-prop (build) must be parked rather than scheduled without a build.
    plan_default = compile_plan(graph, PlanConfig(include_intake_skeleton=True))
    unit_map = {u.graph_id: u for u in plan_default.units}
    assert "intake:groom" in unit_map
    assert unit_map["p:task-after-done"].depends_on == ("intake-groom",)
    assert "artifact checksum matches" in plan_default.markdown
    assert "p:task-after-prop" not in unit_map
    assert any(p.graph_id == "p:task-after-prop" for p in plan_default.parked)

    # With allow_proposed_up_to_rev=2, p:req-prop builds so downstream unlocks.
    plan_rev = compile_plan(graph, PlanConfig(allow_proposed_up_to_rev=2))
    rev_ids = {u.graph_id for u in plan_rev.units}
    assert {"p:req-prop", "p:task-after-prop"} <= rev_ids

    # With allow_proposed_research=False, Proposed items are parked.
    plan_no_res = compile_plan(graph, PlanConfig(allow_proposed_research=False))
    assert "p:req-prop" not in {u.graph_id for u in plan_no_res.units}

    # Unknown --only ID and malformed check_cmd/max_workers raise PlanCompileError.
    with pytest.raises(PlanCompileError, match="unknown node ID"):
        compile_plan(graph, PlanConfig(only_ids=("p:missing",)))
    with pytest.raises(PlanCompileError, match="pipes or backticks"):
        compile_plan(graph, PlanConfig(default_check="just ci | cat"))
    with pytest.raises(PlanCompileError, match="max_workers"):
        compile_plan(graph, PlanConfig(max_workers=0))
