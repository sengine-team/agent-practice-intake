"""Command-line interface for Intake work graphs, scaffolding, and plan compiling."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING

from intake_loop import add_stale_parser, run_stale_cli

from intake_cli.graph_loader import LoadedGraph, load_graph, resolve_repos
from intake_cli.graph_ops import (
    ActionableItem,
    ImpactReport,
    QuestionItem,
    QuestionsReport,
    ReadyReport,
    analyze_impact,
    collect_questions,
    compute_readiness,
    stale_requests,
    validate_graph,
)
from intake_cli.plan_compiler import PlanCompileError, PlanConfig, compile_plan
from intake_cli.scaffolder import (
    FeatureRequestSpec,
    InterviewSpec,
    RecordLevel,
    ScaffoldError,
    ScaffoldResult,
    scaffold_feature_request,
    scaffold_interview,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence


def _today_iso() -> str:
    return dt.datetime.now(tz=dt.UTC).date().isoformat()


def _add_repo_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--repo",
        action="append",
        default=[],
        help="Repository path (or name=path). Repeatable. Defaults to cwd.",
    )
    parser.add_argument(
        "--family",
        action="store_true",
        help="Load the local family list, or ./family-repos.txt without one.",
    )
    parser.add_argument(
        "--family-repos",
        type=Path,
        help="Path to a family-repos.txt file to load across repositories.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON output.",
    )


def _load_from_args(args: argparse.Namespace) -> tuple[LoadedGraph | None, list[str]]:
    cwd = Path.cwd()
    family_file: Path | None = args.family_repos
    if args.family and family_file is None:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        family_file = config / "agent-practices/intake/family-repos.txt"
        if not family_file.is_file():
            family_file = cwd / "family-repos.txt"
    targets, errors, warnings = resolve_repos(args.repo, family_file, cwd)
    if errors:
        return None, errors
    return load_graph(targets, warnings=warnings), []


def _parse_kv_map(entries: Sequence[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for entry in entries:
        if "=" not in entry:
            msg = f"expected key=value mapping, got {entry!r}"
            raise ValueError(msg)
        key, val = entry.split("=", 1)
        mapping[key.strip()] = val.strip()
    return mapping


def _parse_int_map(entries: Sequence[str]) -> dict[str, int]:
    raw = _parse_kv_map(entries)
    return {key: int(val) for key, val in raw.items()}


def _cmd_validate(args: argparse.Namespace) -> int:
    graph, repo_errors = _load_from_args(args)
    if repo_errors or graph is None:
        for err in repo_errors:
            print(err, file=sys.stderr)
        return 1
    errors = validate_graph(graph, check_dangling=not args.allow_external)
    if args.as_json:
        payload = {
            "ok": not errors,
            "repos": [r.name for r in graph.repos],
            "blocks": graph.block_count,
            "nodes": len(graph.nodes),
            "warnings": list(graph.warnings),
            "errors": errors,
        }
        print(json.dumps(payload, indent=2))
        return 1 if errors else 0
    for warn in graph.warnings:
        print(f"warning: {warn}", file=sys.stderr)
    for err in errors:
        print(err, file=sys.stderr)
    if errors:
        return 1
    print(
        f"work graphs: {graph.block_count} block(s), "
        f"{len(graph.nodes)} node(s) valid across {len(graph.repos)} repo(s)"
    )
    return 0


def _print_impact(report: ImpactReport) -> None:
    print(f"Impact from: {', '.join(report.seeds)}")
    if report.inherited_rules:
        print(f"Inherited/governing rules: {', '.join(report.inherited_rules)}")
    if report.in_progress_ids:
        print(f"In-progress work flagged: {', '.join(report.in_progress_ids)}")
    if not report.impacted:
        print("No downstream impacted nodes.")
        return
    for item in report.impacted:
        flag = " [IN PROGRESS]" if item.in_progress else ""
        check = f" (release_check: {item.release_check})" if item.release_check else ""
        print(
            f"  d={item.depth} {item.id} [{item.kind}] ({item.location}) "
            f"{item.via}{flag}{check}"
        )


def _emit_load_diagnostics(graph: LoadedGraph, *, as_json: bool) -> bool:
    """Emit warnings and fail on graph load errors; return True if errors occurred."""
    if not as_json:
        for warn in graph.warnings:
            print(f"warning: {warn}", file=sys.stderr)
    if not graph.errors:
        return False
    if as_json:
        print(
            json.dumps(
                {
                    "ok": False,
                    "warnings": list(graph.warnings),
                    "errors": list(graph.errors),
                },
                indent=2,
            )
        )
    else:
        for err in graph.errors:
            print(err, file=sys.stderr)
    return True


def _load_checked_graph(args: argparse.Namespace) -> LoadedGraph | None:
    graph, repo_errors = _load_from_args(args)
    if repo_errors or graph is None:
        for err in repo_errors:
            print(err, file=sys.stderr)
        return None
    if _emit_load_diagnostics(graph, as_json=args.as_json):
        return None
    return graph


def _cmd_impact(args: argparse.Namespace) -> int:
    graph = _load_checked_graph(args)
    if graph is None:
        return 1
    report = analyze_impact(graph, args.seeds)
    if args.as_json:
        print(json.dumps(asdict(report), indent=2))
    else:
        for missing in report.missing_seeds:
            print(f"unknown seed id: {missing}", file=sys.stderr)
        if not report.missing_seeds:
            _print_impact(report)
    return 1 if report.missing_seeds else 0


def _print_bucket(label: str, items: Sequence[ActionableItem]) -> None:
    if not items:
        return
    print(f"\n{label} ({len(items)}):")
    for item in items:
        suffix = f" [request: {item.request_state}]" if item.request_state else ""
        print(f"  - {item.id} ({item.kind}, {item.location}){suffix}")
        for blk in item.blockers:
            print(
                f"      {blk.status}: {blk.target} ({blk.detail}) "
                f"| release_check: {blk.release_check}"
            )


def _print_ready(report: ReadyReport) -> None:
    sections: tuple[tuple[str, Sequence[ActionableItem]], ...] = (
        ("Ready tasks", report.ready),
        (
            "Ready pending release-check verification",
            report.ready_pending_release_check,
        ),
        ("Ready requests (Accepted)", report.ready_requests),
        ("In progress", report.in_progress),
        ("Waiting acceptance (Proposed)", report.waiting_acceptance),
        ("Proposed requests", report.proposed_requests),
        ("Blocked tasks", report.blocked),
        ("Blocked requests", report.blocked_requests),
        ("Needs reassessment (cancelled prerequisite)", report.needs_reassessment),
        ("Unknown readiness (missing external blocker)", report.unknown_readiness),
    )
    printed = False
    for label, items in sections:
        if items:
            _print_bucket(label, items)
            printed = True
    if not printed:
        print("No open tasks or active requests found.")


def _cmd_ready(args: argparse.Namespace) -> int:
    graph = _load_checked_graph(args)
    if graph is None:
        return 1
    report = compute_readiness(graph, include_proposed=args.include_proposed)
    if args.as_json:
        payload = asdict(report)
        for items in payload.values():
            for item in items:
                if item["filing_date"] is None:
                    del item["filing_date"]
        print(json.dumps(payload, indent=2))
    else:
        _print_ready(report)
    return 0


def _print_question_group(label: str, items: Sequence[QuestionItem]) -> None:
    if not items:
        return
    print(f"\n{label} ({len(items)}):")
    for q in items:
        print(f"  - {q.id} ({q.location}): {q.prompt}")
        print(f"      affects: {', '.join(q.affects)}")
        if q.blocking:
            print(f"      blocking: {', '.join(q.blocking)}")
        if q.assumption:
            print(f"      assumption: {q.assumption}")
        if q.escalate_when:
            print(f"      escalate_when: {q.escalate_when}")
        if q.answer:
            print(
                f"      answer ({q.answered_by}): {q.answer} [evidence: {q.evidence}]"
            )


def _print_questions(report: QuestionsReport) -> None:
    groups: tuple[tuple[str, Sequence[QuestionItem]], ...] = (
        ("Needs owner decision (human_decides)", report.human_decides),
        (
            "Reversible assumptions (assume_pending_override)",
            report.assume_pending_override,
        ),
        ("Agent investigations (agent_investigates)", report.agent_investigates),
        ("Answered", report.answered),
    )
    printed = False
    for label, items in groups:
        if items:
            _print_question_group(label, items)
            printed = True
    if not printed:
        print("No matching questions found.")


def _cmd_questions(args: argparse.Namespace) -> int:
    graph = _load_checked_graph(args)
    if graph is None:
        return 1
    report = collect_questions(graph, include_answered=args.include_answered)
    if args.as_json:
        print(json.dumps(asdict(report), indent=2))
    else:
        _print_questions(report)
    return 0


def _emit_scaffold_result(result: ScaffoldResult, args: argparse.Namespace) -> int:
    if args.as_json:
        print(
            json.dumps(
                {
                    "record_path": result.record_path.as_posix(),
                    "node_ids": list(result.node_ids),
                    "intent_map_updated": result.intent_map_updated,
                    "dry_run": args.dry_run,
                },
                indent=2,
            )
        )
        return 0
    action = "Would write" if args.dry_run else "Created"
    print(f"{action} {result.record_path} (ids: {', '.join(result.node_ids)})")
    if result.intent_map_updated and result.intent_map_path is not None:
        print(f"Linked from {result.intent_map_path}")
    return 0


def _require_repo_dir(raw: str) -> Path | None:
    repo_root = Path(raw).resolve()
    if not repo_root.is_dir():
        print(
            f"scaffold error: repository directory not found: {repo_root}",
            file=sys.stderr,
        )
        return None
    return repo_root


def _cmd_scaffold_request(args: argparse.Namespace) -> int:
    repo_root = _require_repo_dir(args.repo)
    if repo_root is None:
        return 1
    level: RecordLevel = "I2" if args.level == "I2" else "I1"
    spec = FeatureRequestSpec(
        repo_root=repo_root,
        slug=args.slug,
        title=args.title,
        date=args.date or _today_iso(),
        owner=args.owner,
        level=level,
        priority=args.priority,
        requester=args.requester,
        search_terms=args.search_terms,
        interview_path=args.interview,
        node_id=args.node_id,
        originates_from=tuple(args.originates_from),
        intent_map_rel=None if args.no_intent_map else args.intent_map,
        dry_run=args.dry_run,
    )
    try:
        return _emit_scaffold_result(scaffold_feature_request(spec), args)
    except (ScaffoldError, OSError) as exc:
        print(f"scaffold error: {exc}", file=sys.stderr)
        return 1


def _cmd_scaffold_interview(args: argparse.Namespace) -> int:
    repo_root = _require_repo_dir(args.repo)
    if repo_root is None:
        return 1
    spec = InterviewSpec(
        repo_root=repo_root,
        slug=args.slug,
        title=args.title,
        scope=args.scope,
        date=args.date or _today_iso(),
        session=args.session,
        next_step=args.next_step,
        interview_state=args.interview_state,
        search_terms=args.search_terms,
        observation_ids=tuple(args.observation_id),
        intent_map_rel=None if args.no_intent_map else args.intent_map,
        dry_run=args.dry_run,
    )
    try:
        return _emit_scaffold_result(scaffold_interview(spec), args)
    except (ScaffoldError, OSError) as exc:
        print(f"scaffold error: {exc}", file=sys.stderr)
        return 1


def _parse_opt_rev(raw: str) -> int | None:
    cleaned = raw.strip().lower()
    if cleaned in {"", "-", "none", "off", "disabled"}:
        return None
    return int(cleaned)


def _plan_config_from_args(args: argparse.Namespace) -> PlanConfig:
    return PlanConfig(
        title=args.title,
        backlog_paths=tuple(
            part.strip() for part in args.backlog_paths.split(",") if part.strip()
        ),
        allow_proposed_research=args.allow_proposed_research,
        allow_proposed_up_to_rev=_parse_opt_rev(args.allow_proposed_up_to_rev),
        max_workers=args.max_workers,
        max_t3_consults=args.max_t3_consults,
        hard_stops=tuple(
            part.strip() for part in args.hard_stops.split(",") if part.strip()
        ),
        default_module=args.default_module,
        default_check=args.default_check,
        default_build_rev=args.default_build_rev,
        include_intake_skeleton=args.include_intake_skeleton,
        intake_check=args.intake_check,
        module_map=_parse_kv_map(args.module_map),
        check_map=_parse_kv_map(args.check_map),
        rev_map=_parse_int_map(args.rev_map),
        only_ids=tuple(args.only),
    )


def _cmd_compile_plan(args: argparse.Namespace) -> int:
    graph = _load_checked_graph(args)
    if graph is None:
        return 1
    try:
        compiled = compile_plan(graph, _plan_config_from_args(args))
        if args.out is not None:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(compiled.markdown, encoding="utf-8")
    except (PlanCompileError, ValueError, OSError) as exc:
        print(f"compile-plan error: {exc}", file=sys.stderr)
        return 1
    if args.as_json:
        print(
            json.dumps(
                {
                    "units": [asdict(u) for u in compiled.units],
                    "parked": [asdict(p) for p in compiled.parked],
                    "out": None if args.out is None else Path(args.out).as_posix(),
                },
                indent=2,
            )
        )
    elif args.out is None:
        print(compiled.markdown, end="")
    else:
        print(f"Compiled {len(compiled.units)} unit(s) to {args.out}")
    return 0


def _add_scaffold_parser(
    add_parser: Callable[..., argparse.ArgumentParser],
) -> None:
    scaffold_p = add_parser(
        "scaffold", help="Scaffold a synced feature-request or interview record."
    )
    scaffold_sub = scaffold_p.add_subparsers(dest="scaffold_kind", required=True)

    req_p = scaffold_sub.add_parser(
        "feature-request", help="Scaffold a Proposed feature-request record."
    )
    req_p.add_argument("--repo", default=".", help="Target repository directory.")
    req_p.add_argument("--slug", required=True, help="Short kebab-case slug.")
    req_p.add_argument("--title", required=True, help="One-line user need title.")
    req_p.add_argument("--date", help="ISO date YYYY-MM-DD (default today).")
    req_p.add_argument("--owner", default="agent-practice", help="Frontmatter owner.")
    req_p.add_argument("--level", choices=["I1", "I2"], default="I1")
    req_p.add_argument("--priority", default="Unranked")
    req_p.add_argument("--requester", default="Owner intake")
    req_p.add_argument("--search-terms", default="")
    req_p.add_argument("--interview", default=None, help="Source interview path.")
    req_p.add_argument("--id", dest="node_id", default=None, help="Work-graph node ID.")
    req_p.add_argument("--originates-from", action="append", default=[])
    req_p.add_argument("--intent-map", default="docs/context/intent-map.md")
    req_p.add_argument("--no-intent-map", action="store_true")
    req_p.add_argument("--dry-run", action="store_true")
    req_p.add_argument("--json", action="store_true", dest="as_json")
    req_p.set_defaults(handler=_cmd_scaffold_request)

    int_p = scaffold_sub.add_parser(
        "interview", help="Scaffold an intake interview record."
    )
    int_p.add_argument("--repo", default=".", help="Target repository directory.")
    int_p.add_argument("--slug", required=True, help="Short kebab-case slug.")
    int_p.add_argument("--title", required=True, help="Interview heading title.")
    int_p.add_argument("--scope", required=True, help="Interview scope description.")
    int_p.add_argument("--date", help="ISO date YYYY-MM-DD (default today).")
    int_p.add_argument("--session", default="-", help="Active session owner or '-'.")
    int_p.add_argument(
        "--next-step",
        default="Continue gathering requirements and confirm proposed requests.",
    )
    int_p.add_argument("--interview-state", default="In progress")
    int_p.add_argument("--search-terms", default="")
    int_p.add_argument("--observation-id", action="append", default=[])
    int_p.add_argument("--intent-map", default="docs/context/intent-map.md")
    int_p.add_argument("--no-intent-map", action="store_true")
    int_p.add_argument("--dry-run", action="store_true")
    int_p.add_argument("--json", action="store_true", dest="as_json")
    int_p.set_defaults(handler=_cmd_scaffold_interview)


def _cmd_stale(args: argparse.Namespace) -> int:
    graph = _load_checked_graph(args)
    if graph is None:
        return 1
    return run_stale_cli(
        stale_requests(graph),
        as_of_text=args.as_of,
        max_age_days=args.max_age_days,
        as_json=args.as_json,
    )


def _add_compile_plan_parser(
    add_parser: Callable[..., argparse.ArgumentParser],
) -> None:
    plan_p = add_parser(
        "compile-plan",
        help="Compile an ADR-0003 Run policy and ## Units table from work graphs.",
    )
    _add_repo_args(plan_p)
    plan_p.add_argument("--title", default="Backlog execution plan")
    plan_p.add_argument(
        "--backlog-paths", default="docs/feature-requests, docs/interviews"
    )
    plan_p.add_argument(
        "--no-proposed-research",
        action="store_false",
        dest="allow_proposed_research",
        default=True,
    )
    plan_p.add_argument("--allow-proposed-up-to-rev", default="none")
    plan_p.add_argument("--max-workers", type=int, default=2)
    plan_p.add_argument("--max-t3-consults", type=int, default=None)
    plan_p.add_argument(
        "--hard-stops",
        default=(
            "rev 4-5, taste/UX direction changes, "
            "external pushes/releases, ADR/doctrine edits"
        ),
    )
    plan_p.add_argument("--default-module", default="-")
    plan_p.add_argument("--default-check", default="just ci")
    plan_p.add_argument("--default-build-rev", type=int, default=1)
    plan_p.add_argument("--include-intake-skeleton", action="store_true")
    plan_p.add_argument("--intake-check", default="just check-work-graphs")
    plan_p.add_argument("--module-map", action="append", default=[])
    plan_p.add_argument("--check-map", action="append", default=[])
    plan_p.add_argument("--rev-map", action="append", default=[])
    plan_p.add_argument("--only", action="append", default=[])
    plan_p.add_argument("--out", default=None)
    plan_p.set_defaults(handler=_cmd_compile_plan)


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level ArgumentParser for intake_cli."""
    parser = argparse.ArgumentParser(
        prog="intake-cli",
        description=(
            "Deterministic cross-repo work-graph, record scaffolder, "
            "and plan compiler CLI."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    val_p = sub.add_parser(
        "validate",
        help="Validate schema, duplicate IDs, self-links, dangling links, and cycles.",
    )
    _add_repo_args(val_p)
    val_p.add_argument(
        "--allow-external",
        action="store_true",
        help="Do not fail on links targeting IDs outside the loaded repos.",
    )
    val_p.set_defaults(handler=_cmd_validate)

    imp_p = sub.add_parser(
        "impact",
        help="Traverse reverse links and part_of descendants from changed IDs.",
    )
    imp_p.add_argument("seeds", nargs="+", help="One or more changed node IDs.")
    _add_repo_args(imp_p)
    imp_p.set_defaults(handler=_cmd_impact)

    rdy_p = sub.add_parser(
        "ready", help="List unblocked actionable nodes, blockers, and release checks."
    )
    _add_repo_args(rdy_p)
    rdy_p.add_argument(
        "--include-proposed",
        action="store_true",
        help="Include open tasks whose owning request is still Proposed.",
    )
    rdy_p.set_defaults(handler=_cmd_ready)

    q_p = sub.add_parser(
        "questions", help="Report open questions grouped by route ('what needs me?')."
    )
    _add_repo_args(q_p)
    q_p.add_argument(
        "--all",
        action="store_true",
        dest="include_answered",
        help="Include answered questions as well.",
    )
    q_p.set_defaults(handler=_cmd_questions)

    _add_scaffold_parser(sub.add_parser)
    _add_compile_plan_parser(sub.add_parser)
    add_stale_parser(sub.add_parser, _add_repo_args, _today_iso, _cmd_stale)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv`` and execute the selected subcommand."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.handler(args))
