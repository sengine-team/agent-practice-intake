"""Loop-contract plan mapping and age-based stale backlog dispositions."""

from __future__ import annotations

import json
from datetime import date
from typing import TYPE_CHECKING

import pytest
from intake_cli.cli import main
from intake_cli.graph_loader import RepoTarget, load_graph
from intake_cli.graph_ops import stale_requests
from intake_cli.plan_compiler import PlanCompileError, PlanConfig, compile_plan
from intake_loop import stale_dispositions

if TYPE_CHECKING:
    from pathlib import Path

_AS_OF = date(2026, 12, 15)


def _write(repo: Path, name: str, body: str) -> None:
    path = repo / "docs/feature-requests" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def test_compile_plan_copies_loop_fields_and_inherits_recovery(tmp_path: Path) -> None:
    """Filled loop fields land on the unit mapping line, including via part_of."""
    repo = tmp_path / "loop"
    _write(
        repo,
        "2026-06-01-parent.md",
        """---
created: "2026-06-01"
---
# Parent delivery

## Agent Index

- **Request state:** Accepted

## Loop contract

- **Outcome signal:** One integration for the same run id
- **Proxy:** Count of merge commits for that run
- **Proxy-break check:** Users still see a duplicate integration
- **Tolerance:** Low-priority waits may grow by 30s
- **Observe window:** 7 days
- **Pause on:** A second launch for the same run id
- **Recovery:** Restore the prior dispatch policy and reconcile launched requests

## Work graph

```yaml
- id: app:req-parent
  kind: request
  links: {}
```
""",
    )
    _write(
        repo,
        "2026-06-02-child.md",
        """# Child task

## Agent Index

- **Request state:** Accepted

## Work graph

```yaml
- id: app:task-child
  kind: task
  state: open
  check: Apply the dispatch policy
  links:
    part_of: app:req-parent
```
""",
    )
    graph = load_graph([RepoTarget("app", repo)])
    plan = compile_plan(graph, PlanConfig(rev_map={"app:task-child": 3}))
    child = next(unit for unit in plan.units if unit.graph_id == "app:task-child")
    line = next(
        row
        for row in plan.markdown.splitlines()
        if row.startswith(f"- `{child.unit_id}`")
    )
    assert "outcome_signal: One integration for the same run id" in line
    assert "proxy: Count of merge commits for that run" in line
    assert "proxy_break_check: Users still see a duplicate integration" in line
    assert "tolerance: Low-priority waits may grow by 30s" in line
    assert "observe_window: 7 days" in line
    assert "pause_on: A second launch for the same run id" in line
    assert "recovery: Restore the prior dispatch policy" in line
    assert (
        "tolerance:"
        not in plan.markdown.split("## Run policy", 1)[1].split("## Units", 1)[0]
    )


def test_compile_plan_omits_placeholders_and_requires_recovery(tmp_path: Path) -> None:
    """Unset placeholders are dropped. Irreversibility >= 2 needs recovery text."""
    repo = tmp_path / "need"
    _write(
        repo,
        "2026-06-01-plain.md",
        """# Plain accepted

## Agent Index

- **Request state:** Accepted

## Loop contract

- **Outcome signal:** <observable result the loop compares after the change>
- **Tolerance:** none
- **Recovery:** <optional how to restore the prior state and reconcile launched effects>

## Work graph

```yaml
- id: app:req-plain
  kind: request
  links: {}
```
""",
    )
    graph = load_graph([RepoTarget("app", repo)])
    quiet = compile_plan(graph, PlanConfig())
    mapping = quiet.markdown.split("## Unit mapping", 1)[1]
    assert "outcome_signal:" not in mapping
    assert "tolerance:" not in mapping
    assert "recovery:" not in mapping

    with pytest.raises(PlanCompileError, match="requires recovery"):
        compile_plan(graph, PlanConfig(rev_map={"app:req-plain": 2}))

    proposed = tmp_path / "research"
    _write(
        proposed,
        "2026-06-01-later.md",
        """# Later

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: app:req-later
  kind: request
  links: {}
```
""",
    )
    research = compile_plan(
        load_graph([RepoTarget("app", proposed)]),
        PlanConfig(rev_map={"app:req-later": 4}),
    )
    assert (
        next(
            unit.irreversibility
            for unit in research.units
            if unit.graph_id == "app:req-later"
        )
        == 0
    )


def test_stale_dispositions_close_merge_and_age_boundary(tmp_path: Path) -> None:
    """Older than the window is close or merge. The exact window day stays."""
    repo = tmp_path / "stale"
    _write(
        repo,
        "2026-09-15-old.md",
        """---
created: "2026-09-15"
---
# Old unlinked

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: app:req-old
  kind: request
  links: {}
- id: app:task-live
  kind: task
  state: in_progress
  check: Still editing
  links:
    part_of: app:req-old
```
""",
    )
    _write(
        repo,
        "2026-09-16-edge.md",
        """---
created: "2026-09-16"
---
# Edge of the window

## Agent Index

- **Request state:** Accepted

## Loop contract

- **Outcome signal:** One catalog row

## Work graph

```yaml
- id: app:req-edge
  kind: request
  links: {}
```
""",
    )
    _write(
        repo,
        "2026-11-01-same.md",
        """---
created: "2026-11-01"
---
# Same signal, newer

## Agent Index

- **Request state:** Accepted

## Loop contract

- **Outcome signal:** one catalog row

## Work graph

```yaml
- id: app:req-same
  kind: request
  links:
    originates_from: []
```
""",
    )
    _write(
        repo,
        "2026-08-15-signal.md",
        """---
created: "2026-08-15"
---
# Same signal, older

## Agent Index

- **Request state:** Proposed

## Loop contract

- **Outcome signal:** One catalog row

## Work graph

```yaml
- id: app:req-signal
  kind: request
  links: {}
```
""",
    )
    _write(
        repo,
        "2026-08-01-linked.md",
        """---
created: "2026-08-01"
---
# Linked older

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: app:req-linked
  kind: request
  links:
    originates_from: [app:req-same]
```
""",
    )
    _write(
        repo,
        "undated.md",
        """# No date

## Agent Index

- **Request state:** Proposed

## Work graph

```yaml
- id: app:req-undated
  kind: request
  links: {}
```
""",
    )
    _write(
        repo,
        "2026-01-01-shipped.md",
        """---
created: "2026-01-01"
---
# Shipped

## Agent Index

- **Request state:** Shipped

## Work graph

```yaml
- id: app:req-shipped
  kind: request
  links: {}
```
""",
    )
    graph = load_graph([RepoTarget("app", repo)])
    report = stale_dispositions(stale_requests(graph), as_of=_AS_OF, max_age_days=90)
    by_id = {item.id: item for item in report.proposals}
    assert "app:req-edge" not in by_id
    assert "app:req-shipped" not in by_id
    assert "app:req-same" not in by_id
    assert report.undated == ("app:req-undated",)
    assert by_id["app:req-old"].action == "close"
    assert by_id["app:req-old"].age_days == 91
    assert by_id["app:req-old"].in_progress is True
    assert by_id["app:req-old"].into is None
    assert by_id["app:req-linked"].action == "merge"
    assert by_id["app:req-linked"].into == "app:req-same"
    assert by_id["app:req-linked"].reason == "originates_from link"
    assert by_id["app:req-signal"].action == "merge"
    assert by_id["app:req-signal"].into == "app:req-same"
    assert by_id["app:req-signal"].reason == "same outcome signal"

    edge_age = (_AS_OF - date(2026, 9, 16)).days
    assert edge_age == 90


def test_loop_contract_joins_wraps_skips_fences_and_keeps_long_recovery(
    tmp_path: Path,
) -> None:
    """Wrapped placeholders stay unset, fences lose, and recovery is not cut."""
    repo = tmp_path / "wrap"
    recovery = "Restore the prior catalog row and reconcile the launched job. " * 3
    _write(
        repo,
        "2026-06-01-wrap.md",
        f"""# Wrapped

## Agent Index

- **Request state:** Accepted

```markdown
## Loop contract

- **Outcome signal:** fenced example that must not win
- **Recovery:** fenced recovery that must not win
```

## Loop contract

- **Outcome signal:** <observable result the loop
  compares after the change>
- **Recovery:** <optional how to restore
  the prior state>

## Notes

## Loop contract

- **Outcome signal:** One live catalog row
- **Proxy:** direct
- **Recovery:** {recovery}

## Work graph

```yaml
- id: app:req-wrap
  kind: request
  links: {{}}
```
""",
    )
    graph = load_graph([RepoTarget("app", repo)])
    node = graph.nodes["app:req-wrap"]
    assert node.loop is not None
    assert node.loop.outcome_signal == "One live catalog row"
    assert node.loop.proxy == "direct"
    assert node.loop.recovery == " ".join(recovery.split())
    plan = compile_plan(graph, PlanConfig(rev_map={"app:req-wrap": 2}))
    line = next(row for row in plan.markdown.splitlines() if "`app:req-wrap`" in row)
    assert f"recovery: {node.loop.recovery}" in line
    assert "..." not in line
    assert "fenced" not in line


def test_stale_same_day_peers_close_instead_of_merging(tmp_path: Path) -> None:
    """An equal filing date is not a newer merge target."""
    repo = tmp_path / "sameday"
    body = """---
created: "2026-06-01"
---
# {title}

## Agent Index

- **Request state:** Proposed

## Loop contract

- **Outcome signal:** One catalog row

## Work graph

```yaml
- id: {node_id}
  kind: request
  links: {{}}
```
"""
    _write(repo, "2026-06-01-a.md", body.format(title="Peer A", node_id="app:req-a"))
    _write(repo, "2026-06-01-b.md", body.format(title="Peer B", node_id="app:req-b"))
    report = stale_dispositions(
        stale_requests(load_graph([RepoTarget("app", repo)])),
        as_of=_AS_OF,
        max_age_days=90,
    )
    by_id = {item.id: item for item in report.proposals}
    assert by_id["app:req-a"].action == "close"
    assert by_id["app:req-a"].into is None
    assert by_id["app:req-b"].action == "close"
    assert by_id["app:req-b"].into is None


def test_stale_cli_json_reports_proposals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The stale command prints a JSON proposal and does not edit the record."""
    repo = tmp_path / "cli"
    _write(
        repo,
        "2026-01-02-aged.md",
        """---
created: "2026-01-02"
---
# Aged

## Agent Index

- **Request state:** Deferred

## Work graph

```yaml
- id: app:req-aged
  kind: request
  links: {}
```
""",
    )
    record = repo / "docs/feature-requests/2026-01-02-aged.md"
    before = record.read_text(encoding="utf-8")
    rc = main(
        [
            "stale",
            "--repo",
            str(repo),
            "--as-of",
            "2026-12-15",
            "--max-age-days",
            "90",
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["proposals"][0]["id"] == "app:req-aged"
    assert payload["proposals"][0]["action"] == "close"
    assert record.read_text(encoding="utf-8") == before
    assert main(["stale", "--repo", str(repo), "--as-of", "not-a-date"]) == 1
