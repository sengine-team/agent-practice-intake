"""Unit tests for the cross-repo work-graph CLI (validate, impact, ready, questions)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from intake_cli.cli import main
from intake_cli.graph_loader import RepoTarget, load_graph
from intake_cli.graph_ops import (
    analyze_impact,
    collect_questions,
    compute_readiness,
    validate_graph,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_IMPACT_COUNT = 3


def _write_doc(repo: Path, rel: str, body: str) -> Path:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    return target


def _make_sample_repos(tmp_path: Path) -> tuple[Path, Path]:
    repo_a = tmp_path / "repo-a"
    repo_b = tmp_path / "repo-b"
    _write_doc(
        repo_a,
        "docs/interviews/2026-12-12-bookmarks.md",
        """---
kind: issue
status: active
last_verified: 2026-12-12
---

# Bookmark interview

## Work graph

```yaml
- id: alpha:obs-bookmark
  kind: observation
  links: {}
- id: alpha:q-empty-doc
  kind: question
  question:
    prompt: Where should an empty document open?
    route: human_decides
    status: open
    affects: [alpha:req-bookmark]
  links:
    originates_from: [alpha:obs-bookmark]
- id: alpha:q-storage-format
  kind: question
  question:
    prompt: Store bookmarks in JSON or TOML?
    route: assume_pending_override
    status: open
    affects: [alpha:req-bookmark]
    assumption: Store in JSON beside existing settings.
    escalate_when: Owner requires TOML for hand-editing.
  links:
    originates_from: [alpha:obs-bookmark]
- id: alpha:q-existing-hook
  kind: question
  question:
    prompt: Does the editor emit a close hook?
    route: agent_investigates
    status: open
    affects: [beta:task-save]
    escalate_when: No lifecycle hook exists.
  links:
    originates_from: [alpha:obs-bookmark]
- id: alpha:q-resolved
  kind: question
  question:
    prompt: Keep last position per file?
    route: human_decides
    status: answered
    affects: [alpha:req-bookmark]
    answer: Yes, per file path.
    answered_by: human
    evidence: Owner reply 2026-12-12.
  links: {}
```
""",
    )
    _write_doc(
        repo_a,
        "docs/feature-requests/2026-12-12-bookmarks.md",
        """---
kind: issue
status: active
last_verified: 2026-12-12
---

# Restore last bookmark on open

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request state:** Accepted (2026-12-12)

## Work graph

```yaml
- id: alpha:rule-preserve-cursor
  kind: rule
  links: {}
- id: alpha:req-bookmark
  kind: request
  links:
    originates_from: [alpha:obs-bookmark]
    governed_by: [alpha:rule-preserve-cursor]
```
""",
    )
    _write_doc(
        repo_b,
        "docs/tasks/bookmarks.md",
        """# Bookmark tasks

## Work graph

```yaml
- id: beta:task-save
  kind: task
  state: done
  check: Closing writes bookmark state.
  links:
    part_of: alpha:req-bookmark
- id: beta:task-restore
  kind: task
  state: open
  check: Reopening restores saved bookmark.
  links:
    part_of: alpha:req-bookmark
    blocked_by:
      - target: beta:task-save
        release_check: Saved bookmark survives close.
- id: beta:task-ui
  kind: task
  state: in_progress
  check: Highlight active bookmark in sidebar.
  links:
    part_of: alpha:req-bookmark
    blocked_by:
      - target: beta:task-restore
        release_check: Restore API returns bookmark id.
- id: beta:task-empty
  kind: task
  state: open
  check: Handle empty document open state.
  links:
    part_of: alpha:req-bookmark
    blocked_by:
      - target: alpha:q-empty-doc
        release_check: Owner picks default empty-document behavior.
```
""",
    )
    return repo_a, repo_b


def test_cross_repo_validate_passes_and_detects_duplicates(tmp_path: Path) -> None:
    """Validate passes on clean cross-repo graph and rejects cross-repo dup IDs."""
    repo_a, repo_b = _make_sample_repos(tmp_path)
    graph = load_graph([RepoTarget("alpha", repo_a), RepoTarget("beta", repo_b)])
    assert validate_graph(graph) == []

    _write_doc(
        repo_b,
        "docs/dup.md",
        (
            "## Work graph\n```yaml\n"
            "- id: alpha:obs-bookmark\n  kind: observation\n  links: {}\n```\n"
        ),
    )
    dup_graph = load_graph([RepoTarget("alpha", repo_a), RepoTarget("beta", repo_b)])
    errors = validate_graph(dup_graph)
    assert any(
        "already defined at" in err and "alpha:obs-bookmark" in err for err in errors
    )


def test_validate_detects_dangling_self_and_cycles(tmp_path: Path) -> None:
    """Validate catches dangling links, self-links, and part_of/blocked_by cycles."""
    repo = tmp_path / "cycles"
    _write_doc(
        repo,
        "docs/bad.md",
        """## Work graph

```yaml
- id: demo:a
  kind: task
  state: open
  check: check a
  links:
    part_of: demo:b
    blocked_by:
      - target: demo:c
        release_check: c finishes
- id: demo:b
  kind: task
  state: open
  check: check b
  links:
    part_of: demo:a
    originates_from: [demo:missing-origin]
- id: demo:c
  kind: task
  state: open
  check: check c
  links:
    blocked_by:
      - target: demo:a
        release_check: a finishes
- id: demo:self
  kind: observation
  links:
    originates_from: [demo:self]
```
""",
    )
    graph = load_graph([RepoTarget("demo", repo)])
    errors = validate_graph(graph)
    assert any(
        "dangling originates_from link to demo:missing-origin" in e for e in errors
    )
    assert any("demo:self links to itself via originates_from" in e for e in errors)
    assert any(
        "containment cycle (part_of): demo:a -> demo:b -> demo:a" in e for e in errors
    )
    assert any(
        "blocking cycle (blocked_by): demo:a -> demo:c -> demo:a" in e for e in errors
    )

    no_dangling = validate_graph(graph, check_dangling=False)
    assert not any("dangling" in e for e in no_dangling)
    assert any("containment cycle" in e for e in no_dangling)


def test_impact_traverses_reverse_part_of_and_flags_in_progress(tmp_path: Path) -> None:
    """Impact walks reverse links, part_of children, rules, and in_progress tasks."""
    repo_a, repo_b = _make_sample_repos(tmp_path)
    graph = load_graph([RepoTarget("alpha", repo_a), RepoTarget("beta", repo_b)])

    report = analyze_impact(graph, ["alpha:obs-bookmark"])
    impacted_ids = {item.id for item in report.impacted}
    assert report.missing_seeds == ()
    assert "alpha:req-bookmark" in impacted_ids
    assert "beta:task-restore" in impacted_ids
    assert "beta:task-ui" in impacted_ids
    assert "alpha:rule-preserve-cursor" in report.inherited_rules
    assert report.in_progress_ids == ("beta:task-ui",)

    q_report = analyze_impact(graph, ["alpha:q-empty-doc"])
    assert len(q_report.impacted) >= EXPECTED_IMPACT_COUNT
    assert "beta:task-empty" in {item.id for item in q_report.impacted}

    missing = analyze_impact(graph, ["alpha:does-not-exist"])
    assert missing.missing_seeds == ("alpha:does-not-exist",)


@pytest.mark.parametrize("request_state", ["Proposed", "Deferred"])
def test_ready_classifies_blockers_release_checks_cancelled_and_unknown(
    tmp_path: Path, request_state: str
) -> None:
    """Ready classifies unblocked, release-check, blocked, reassess, and unknown."""
    repo = tmp_path / "ready"
    _write_doc(
        repo,
        "docs/feature-requests/2026-12-12-prop.md",
        f"""# Proposed thing

## Agent Index

- **Request state:** {request_state} (2026-12-12)

## Work graph

```yaml
- id: r:req-prop
  kind: request
  links: {{}}
- id: r:task-prop
  kind: task
  state: open
  check: proposed task
  links:
    part_of: r:req-prop
```
""",
    )
    _write_doc(
        repo,
        "docs/tasks.md",
        """# Tasks

## Work graph

```yaml
- id: r:task-free
  kind: task
  state: open
  check: free task
  links: {}
- id: r:task-done
  kind: task
  state: done
  check: done task
  links: {}
- id: r:task-verify
  kind: task
  state: open
  check: wait for done check
  links:
    blocked_by:
      - target: r:task-done
        release_check: output matches golden
- id: r:task-cancelled
  kind: task
  state: cancelled
  check: dropped
  links: {}
- id: r:task-reassess
  kind: task
  state: open
  check: depends on cancelled
  links:
    blocked_by:
      - target: r:task-cancelled
        release_check: never happens
- id: r:task-unknown
  kind: task
  state: open
  check: depends on external
  links:
    blocked_by:
      - target: other:missing
        release_check: external check
```
""",
    )
    graph = load_graph([RepoTarget("r", repo)])
    report = compute_readiness(graph)
    assert [i.id for i in report.ready] == ["r:task-free"]
    assert [i.id for i in report.ready_pending_release_check] == ["r:task-verify"]
    assert report.ready_pending_release_check[0].blockers[0].release_check == (
        "output matches golden"
    )
    assert [i.id for i in report.needs_reassessment] == ["r:task-reassess"]
    assert [i.id for i in report.unknown_readiness] == ["r:task-unknown"]
    assert [i.id for i in report.waiting_acceptance] == ["r:task-prop"]
    assert report.proposed_requests[0].filing_date == "2026-12-12"
    assert report.waiting_acceptance[0].filing_date is None

    with_prop = compute_readiness(graph, include_proposed=True)
    assert "r:task-prop" in [i.id for i in with_prop.ready]


@pytest.mark.parametrize(
    ("metadata", "fixture"),
    [
        ('Created: "2026-11-30" # original filing', "ready-dated.json"),
        ("last_verified: 2026-12-13", "ready-undated.json"),
        ("created: 2026-02-29", "ready-undated.json"),
    ],
)
def test_ready_json_matches_filing_date_fixture(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], metadata: str, fixture: str
) -> None:
    """Ready JSON preserves Proposed classification with or without a valid date."""
    _write_doc(
        tmp_path,
        "docs/request.md",
        f"""---
{metadata}
---
# Sample request

## Agent Index
- **Request state:** Proposed (2026-12-13)

## Work graph
```yaml
- id: sample:req-backlog
  kind: request
  links: {{}}
```
""",
    )
    assert main(["ready", "--repo", f"sample={tmp_path}", "--json"]) == 0
    expected = Path(__file__).with_name("fixtures") / fixture
    assert json.loads(capsys.readouterr().out) == json.loads(
        expected.read_text(encoding="utf-8")
    )


def test_questions_groups_by_route_and_tracks_blocked_nodes(tmp_path: Path) -> None:
    """Questions groups open questions by route and optionally includes answered."""
    repo_a, repo_b = _make_sample_repos(tmp_path)
    graph = load_graph([RepoTarget("alpha", repo_a), RepoTarget("beta", repo_b)])

    open_q = collect_questions(graph)
    assert [q.id for q in open_q.human_decides] == ["alpha:q-empty-doc"]
    assert open_q.human_decides[0].blocking == ("beta:task-empty",)
    assert [q.id for q in open_q.assume_pending_override] == ["alpha:q-storage-format"]
    assert [q.id for q in open_q.agent_investigates] == ["alpha:q-existing-hook"]
    assert open_q.answered == ()

    all_q = collect_questions(graph, include_answered=True)
    assert [q.id for q in all_q.answered] == ["alpha:q-resolved"]
    assert all_q.answered[0].answered_by == "human"


def test_cli_json_and_check_work_graphs_delegation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI emits JSON and scripts/check_work_graphs.py delegates subcommands."""
    repo_a, repo_b = _make_sample_repos(tmp_path)
    family_text = f"alpha {repo_a}\nbeta {repo_b}\nmissing {tmp_path / 'absent'}\n"
    local_list = "agent-practices/intake/family-repos.txt"
    family_file = _write_doc(tmp_path, local_list, family_text)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    rc = main(["validate", "--family-repos", str(family_file), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["repos"] == ["alpha", "beta"]
    assert len(payload["warnings"]) == 1

    rc = main(["questions", "--family", "--json"])
    assert rc == 0
    q_data = json.loads(capsys.readouterr().out)
    assert [q["id"] for q in q_data["human_decides"]] == ["alpha:q-empty-doc"]

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/check_work_graphs.py"),
            "ready",
            "--repo",
            f"alpha={repo_a}",
            "--repo",
            f"beta={repo_b}",
            "--json",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    ready_data = json.loads(proc.stdout)
    assert [item["id"] for item in ready_data["ready_pending_release_check"]] == [
        "beta:task-restore"
    ]

    wrapper_proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "plugin/scripts/intake-cli"),
            "impact",
            "alpha:obs-bookmark",
            "--repo",
            f"alpha={repo_a}",
            "--repo",
            f"beta={repo_b}",
            "--json",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert wrapper_proc.returncode == 0, wrapper_proc.stderr
    impact_data = json.loads(wrapper_proc.stdout)
    assert impact_data["in_progress_ids"] == ["beta:task-ui"]


def test_broken_yaml_fails_cli_and_frontmatter_comments_are_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Broken YAML fails ready/questions/impact; frontmatter comments are skipped."""
    repo = tmp_path / "fm"
    _write_doc(
        repo,
        "docs/good.md",
        """---
# Work graph
kind: issue
status: active
---

# Real title

## Work graph

```yaml
- id: fm:req-one
  kind: request
  links: {}
```
""",
    )
    graph = load_graph([RepoTarget("fm", repo)])
    assert graph.errors == ()
    assert graph.nodes["fm:req-one"].doc_title == "Real title"

    _write_doc(
        repo,
        "docs/broken.md",
        "## Work graph\n```yaml\n- id: [unterminated\n```\n",
    )
    for subcmd in (["ready"], ["questions"], ["impact", "fm:req-one"]):
        rc = main([*subcmd, "--repo", str(repo), "--json"])
        assert rc == 1
        err_payload = json.loads(capsys.readouterr().out)
        assert err_payload["ok"] is False
        assert err_payload["errors"]


def test_terminal_and_missing_request_states_and_relative_family_paths(
    tmp_path: Path,
) -> None:
    """Rejected requests reassess dependents; relative family paths resolve cleanly."""
    nested = tmp_path / "cfg"
    repo_a = nested / "rel-intake"
    _write_doc(
        repo_a,
        "docs/requests.md",
        """# Missing state defaults to Proposed

## Work graph

```yaml
- id: rel:req-implicit
  kind: request
  links: {}
- id: rel:task-implicit
  kind: task
  state: open
  check: should wait for acceptance
  links:
    part_of: rel:req-implicit
```
""",
    )
    _write_doc(
        repo_a,
        "docs/rejected.md",
        """# Rejected request

## Agent Index

- **Request state:** Rejected (2026-12-12)

## Work graph

```yaml
- id: rel:req-rej
  kind: request
  links: {}
- id: rel:task-after-rej
  kind: task
  state: open
  check: blocked by rejected request
  links:
    blocked_by:
      - target: rel:req-rej
        release_check: rejected request ships
```
""",
    )
    family_file = nested / "custom-family.txt"
    family_file.write_text("intake rel-intake\n", encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "plugin/scripts/intake-cli"),
            "ready",
            "--family-repos",
            str(family_file),
            "--json",
        ],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert [i["id"] for i in data["waiting_acceptance"]] == ["rel:task-implicit"]
    assert [i["id"] for i in data["needs_reassessment"]] == ["rel:task-after-rej"]
    assert data["ready_requests"] == []
