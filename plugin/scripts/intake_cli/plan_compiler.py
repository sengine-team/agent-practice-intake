"""Compile work graphs into ADR-0003-ready plan.md Run policy and Units tables."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from intake_loop import LoopContract, loop_suffix, merge_loops, missing_recovery

from intake_cli.graph_ops import (
    CANCELLED_REQUEST_STATES,
    CLOSED_REQUEST_STATES,
    DONE_REQUEST_STATES,
    PROPOSED_REQUEST_STATES,
    collect_questions,
    compute_readiness,
    effective_request_state,
    request_state_token,
    validate_graph,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from intake_cli.graph_loader import GraphNode, LoadedGraph

_UNIT_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_MAX_TITLE_LEN = 88
_MIN_IRREV = 0
_MAX_IRREV = 5
_DIRECT_T3_IRREV = 4
_FORBIDDEN_CELL_CHARS = ("\n", "\r", "|", "`")


class PlanCompileError(ValueError):
    """Raised when a work graph cannot be compiled into a valid ADR-0003 plan."""


@dataclass(frozen=True)
class PlanConfig:
    """Configuration controlling ADR-0003 plan generation."""

    title: str = "Backlog execution plan"
    backlog_paths: tuple[str, ...] = ("docs/feature-requests", "docs/interviews")
    allow_proposed_research: bool = True
    allow_proposed_up_to_rev: int | None = None
    max_workers: int | None = 2
    max_t3_consults: int | None = None
    hard_stops: tuple[str, ...] = (
        "rev 4-5",
        "taste/UX direction changes",
        "external pushes/releases",
        "ADR/doctrine edits",
    )
    default_module: str = "-"
    default_check: str = "just ci"
    default_build_rev: int = 1
    include_intake_skeleton: bool = False
    intake_check: str = "just check-work-graphs"
    module_map: dict[str, str] = field(default_factory=dict[str, str])
    check_map: dict[str, str] = field(default_factory=dict[str, str])
    rev_map: dict[str, int] = field(default_factory=dict[str, int])
    only_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompiledUnit:
    """One compiled row for the ADR-0003 ``## Units`` table."""

    unit_id: str
    graph_id: str
    title: str
    modules: str
    depends_on: tuple[str, ...]
    skeleton: bool
    check_cmd: str
    tier: str
    mode: str
    irreversibility: int
    location: str
    governing: tuple[str, ...]
    prose_check: str
    release_checks: tuple[str, ...] = ()


@dataclass(frozen=True)
class ParkedEntry:
    """One item intentionally excluded from ``## Units`` with its reason."""

    graph_id: str
    kind: str
    location: str
    reason: str


@dataclass(frozen=True)
class CompiledPlan:
    """Structured output of compiling a work graph into an ADR-0003 plan."""

    units: tuple[CompiledUnit, ...]
    parked: tuple[ParkedEntry, ...]
    markdown: str


def _sanitize_cell(text: str) -> str:
    collapsed = " ".join(text.replace("|", "/").replace("`", "'").split())
    if len(collapsed) <= _MAX_TITLE_LEN:
        return collapsed
    return collapsed[: _MAX_TITLE_LEN - 3].rstrip() + "..."


def _unit_id_for(graph_id: str, used: set[str]) -> str:
    base = _UNIT_SLUG_RE.sub("-", graph_id.lower().replace(":", "-")).strip("-")
    if not base or not base[0].isalnum():
        base = f"u-{base}" if base else "u-unit"
    if base == "integration":
        base = "unit-integration"
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = f"{base}-{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


def _governing_ids(graph: LoadedGraph, node: GraphNode) -> tuple[str, ...]:
    found: set[str] = set()
    seen: set[str] = set()
    curr: GraphNode | None = node
    while curr is not None and curr.id not in seen:
        seen.add(curr.id)
        found.update(curr.links.governed_by)
        parent = curr.links.part_of
        curr = graph.nodes.get(parent) if parent is not None else None
    return tuple(sorted(found))


def _node_title(node: GraphNode) -> str:
    if node.kind == "question" and node.question is not None:
        return _sanitize_cell(f"Investigate {node.id}: {node.question.prompt}")
    if node.check:
        return _sanitize_cell(f"[{node.id}] {node.check}")
    if node.doc_title:
        return _sanitize_cell(f"[{node.id}] {node.doc_title}")
    return _sanitize_cell(node.id)


def _node_rev(node_id: str, config: PlanConfig) -> int:
    rev = config.rev_map.get(node_id, config.default_build_rev)
    if not (_MIN_IRREV <= rev <= _MAX_IRREV):
        msg = f"irreversibility for {node_id} must be 0..5, got {rev}"
        raise PlanCompileError(msg)
    return rev


def _has_open_child_tasks(graph: LoadedGraph, request_id: str) -> bool:
    return any(
        node.kind == "task"
        and node.state in {"open", "in_progress"}
        and node.links.part_of == request_id
        for node in graph.nodes.values()
    )


def _validate_check_cmd(label: str, cmd: str) -> None:
    cleaned = cmd.strip()
    if not cleaned or any(ch in cleaned for ch in _FORBIDDEN_CELL_CHARS):
        msg = f"{label} must be a single-line command without pipes or backticks"
        raise PlanCompileError(msg)
    try:
        parts = shlex.split(cleaned)
    except ValueError as exc:
        msg = f"{label} cannot be parsed as a shell command: {exc}"
        raise PlanCompileError(msg) from exc
    if not parts:
        msg = f"{label} must not be empty"
        raise PlanCompileError(msg)


def _validate_modules(label: str, value: str) -> None:
    cleaned = value.strip()
    if not cleaned or any(ch in cleaned for ch in _FORBIDDEN_CELL_CHARS):
        msg = f"{label} must be a non-empty single-line module list"
        raise PlanCompileError(msg)


def _validate_config(cfg: PlanConfig) -> None:
    if not (_MIN_IRREV <= cfg.default_build_rev <= _MAX_IRREV):
        msg = f"default_build_rev must be 0..5, got {cfg.default_build_rev}"
        raise PlanCompileError(msg)
    if cfg.allow_proposed_up_to_rev is not None and not (
        _MIN_IRREV <= cfg.allow_proposed_up_to_rev <= _MAX_IRREV
    ):
        msg = (
            "allow_proposed_up_to_rev must be 0..5 or none, "
            f"got {cfg.allow_proposed_up_to_rev}"
        )
        raise PlanCompileError(msg)
    if cfg.max_workers is not None and cfg.max_workers < 1:
        msg = f"max_workers must be >= 1, got {cfg.max_workers}"
        raise PlanCompileError(msg)
    if cfg.max_t3_consults is not None and cfg.max_t3_consults < 1:
        msg = f"max_t3_consults must be >= 1, got {cfg.max_t3_consults}"
        raise PlanCompileError(msg)
    _validate_check_cmd("default_check", cfg.default_check)
    _validate_check_cmd("intake_check", cfg.intake_check)
    _validate_modules("default_module", cfg.default_module)
    for node_id, cmd in cfg.check_map.items():
        _validate_check_cmd(f"check_map[{node_id}]", cmd)
    for node_id, mods in cfg.module_map.items():
        _validate_modules(f"module_map[{node_id}]", mods)


def _select_unit_mode(
    req_state: str | None,
    rev: int,
    config: PlanConfig,
) -> tuple[str | None, str | None]:
    if request_state_token(req_state) in PROPOSED_REQUEST_STATES:
        ceiling = config.allow_proposed_up_to_rev
        if ceiling is not None and rev <= ceiling:
            return "build", None
        if config.allow_proposed_research:
            return "research", None
        return None, f"request is {req_state} and allow_proposed_research is disabled"
    return "build", None


def _unmet_request_reason(target: GraphNode) -> str | None:
    req_token = request_state_token(target.request_state or "Proposed")
    if req_token in CANCELLED_REQUEST_STATES:
        return (
            f"prerequisite request {target.id} is {target.request_state} "
            "(needs reassessment)"
        )
    if req_token not in DONE_REQUEST_STATES:
        return f"blocked by request {target.id} ({target.request_state or 'Proposed'})"
    return None


def _unmet_target_reason(target: GraphNode | None, target_id: str) -> str | None:
    if target is None:
        return f"missing external blocker {target_id}"
    if target.kind == "task" and target.state == "cancelled":
        return f"prerequisite {target.id} is cancelled (needs reassessment)"
    if target.kind == "task" and target.state != "done":
        return f"blocked by {target.id} ({target.state})"
    if (
        target.kind == "question"
        and target.question is not None
        and target.question.status == "open"
    ):
        return f"blocked by open question {target.id} ({target.question.route})"
    if target.kind == "request":
        return _unmet_request_reason(target)
    return None


def _external_block_reason(
    graph: LoadedGraph,
    node: GraphNode,
    node_mode: str,
    mode_by_id: Mapping[str, tuple[str, int]],
) -> str | None:
    for blocker in node.links.blocked_by:
        target = graph.nodes.get(blocker.target)
        if blocker.target in mode_by_id:
            target_mode = mode_by_id[blocker.target][0]
            if (
                node_mode == "build"
                and target is not None
                and target.kind in {"task", "request"}
                and target_mode != "build"
            ):
                return (
                    f"blocked by {blocker.target} "
                    f"(scheduled as {target_mode}, not build)"
                )
            continue
        reason = _unmet_target_reason(target, blocker.target)
        if reason is not None:
            return reason
    return None


def _topo_sort(units: list[CompiledUnit]) -> list[CompiledUnit]:
    by_id = {unit.unit_id: unit for unit in units}
    done: set[str] = set()
    remaining = sorted(units, key=lambda u: u.unit_id)
    ordered: list[CompiledUnit] = []
    while remaining:
        ready = [u for u in remaining if set(u.depends_on) <= done]
        if not ready:
            msg = "dependency cycle detected while compiling ## Units"
            raise PlanCompileError(msg)
        ordered.extend(ready)
        done.update(u.unit_id for u in ready)
        remaining = [u for u in remaining if u.unit_id not in done]
    return [by_id[u.unit_id] for u in ordered]


def _render_run_policy(config: PlanConfig) -> list[str]:
    rev_str = (
        "none"
        if config.allow_proposed_up_to_rev is None
        else str(config.allow_proposed_up_to_rev)
    )
    proposed_research = "yes" if config.allow_proposed_research else "no"
    workers = "none" if config.max_workers is None else str(config.max_workers)
    lines = [
        "## Run policy",
        "",
        f"- backlog_paths: {', '.join(config.backlog_paths) or 'none'}",
        f"- allow_proposed_research: {proposed_research}",
        f"- allow_proposed_up_to_rev: {rev_str}",
        f"- max_workers: {workers}",
    ]
    if config.max_t3_consults is not None:
        lines.append(f"- max_t3_consults: {config.max_t3_consults}")
    if config.hard_stops:
        lines.append(f"- hard_stops: {', '.join(config.hard_stops)}")
    return lines


def _render_markdown(
    graph: LoadedGraph,
    config: PlanConfig,
    units: tuple[CompiledUnit, ...],
    parked: tuple[ParkedEntry, ...],
) -> str:
    lines: list[str] = [f"# {config.title}", "", *_render_run_policy(config), ""]
    units_header = (
        "| id | title | modules | depends_on | skeleton "
        "| check | tier | mode | irreversibility |"
    )
    lines.extend(
        [
            "## Units",
            "",
            units_header,
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for unit in units:
        deps = ", ".join(unit.depends_on) if unit.depends_on else "-"
        skel = "yes" if unit.skeleton else "no"
        check_cmd = unit.check_cmd.strip().strip("`")
        lines.append(
            f"| {unit.unit_id} | {unit.title} | {unit.modules} | {deps} "
            f"| {skel} | `{check_cmd}` | {unit.tier} | {unit.mode} "
            f"| {unit.irreversibility} |"
        )

    lines.extend(["", "## Unit mapping", ""])
    for unit in units:
        gov = ", ".join(unit.governing) if unit.governing else "none"
        rel = (
            f"; verify release_check: {'; '.join(unit.release_checks)}"
            if unit.release_checks
            else ""
        )
        lines.append(
            f"- `{unit.unit_id}` -> `{unit.graph_id}` ({unit.location}); "
            f"governed_by: {gov}; acceptance: {unit.prose_check}{rel}"
            f"{loop_suffix(_resolved_loop(graph, graph.nodes.get(unit.graph_id)))}"
        )

    lines.extend(["", "## Parked and blocked", ""])
    if parked:
        lines.extend(
            f"- `{entry.graph_id}` ({entry.kind}, {entry.location}): {entry.reason}"
            for entry in parked
        )
    else:
        lines.append("None.")

    questions = collect_questions(graph)
    lines.extend(["", "## Open questions", ""])
    if questions.human_decides:
        lines.append("### Needs owner decision (`human_decides`)")
        lines.extend(
            f"- `{q.id}` ({q.location}): {q.prompt} [affects: {', '.join(q.affects)}]"
            for q in questions.human_decides
        )
    if questions.assume_pending_override:
        lines.append("### Reversible assumptions (`assume_pending_override`)")
        lines.extend(
            f"- `{q.id}` ({q.location}): {q.prompt} "
            f"(assumption: {q.assumption}; escalate when: {q.escalate_when})"
            for q in questions.assume_pending_override
        )
    if not questions.human_decides and not questions.assume_pending_override:
        lines.append("None.")

    return "\n".join(lines) + "\n"


def _is_candidate_node(graph: LoadedGraph, node: GraphNode) -> bool:
    if node.kind == "task" and node.state == "open":
        req_token = request_state_token(effective_request_state(graph, node))
        return req_token not in CLOSED_REQUEST_STATES
    if (
        node.kind == "request"
        and request_state_token(node.request_state or "Proposed")
        not in CLOSED_REQUEST_STATES
        and not _has_open_child_tasks(graph, node.id)
    ):
        return True
    return (
        node.kind == "question"
        and node.question is not None
        and node.question.status == "open"
        and node.question.route == "agent_investigates"
    )


def _candidate_nodes(graph: LoadedGraph, only_ids: tuple[str, ...]) -> list[GraphNode]:
    allow = set(only_ids)
    return [
        graph.nodes[node_id]
        for node_id in sorted(graph.nodes)
        if (not allow or node_id in allow)
        and _is_candidate_node(graph, graph.nodes[node_id])
    ]


def _classify_candidates(
    graph: LoadedGraph,
    candidates: list[GraphNode],
    cfg: PlanConfig,
) -> tuple[dict[str, tuple[str, int]], list[ParkedEntry]]:
    mode_by_id: dict[str, tuple[str, int]] = {}
    parked: list[ParkedEntry] = []
    for node in candidates:
        if node.kind == "question":
            if cfg.allow_proposed_research:
                mode_by_id[node.id] = ("research", 0)
            else:
                parked.append(
                    ParkedEntry(node.id, node.kind, node.location, "research disabled")
                )
            continue
        req_state = effective_request_state(graph, node)
        rev = _node_rev(node.id, cfg)
        mode, reason = _select_unit_mode(req_state, rev, cfg)
        if mode is None:
            parked.append(
                ParkedEntry(node.id, node.kind, node.location, reason or "parked")
            )
        else:
            mode_by_id[node.id] = (mode, 0 if mode == "research" else rev)
    return mode_by_id, parked


def _prune_blocked(
    graph: LoadedGraph,
    mode_by_id: dict[str, tuple[str, int]],
    parked: list[ParkedEntry],
) -> None:
    changed = True
    while changed:
        changed = False
        for node_id in sorted(mode_by_id):
            node = graph.nodes[node_id]
            node_mode = mode_by_id[node_id][0]
            reason = _external_block_reason(graph, node, node_mode, mode_by_id)
            if reason is not None:
                del mode_by_id[node_id]
                parked.append(ParkedEntry(node.id, node.kind, node.location, reason))
                changed = True


def _resolved_loop(graph: LoadedGraph, node: GraphNode | None) -> LoopContract | None:
    """Nearest Loop contract wins per field, then parent requests fill gaps."""
    if node is None:
        return None
    seen: set[str] = set()
    loops: list[LoopContract] = []
    curr: GraphNode | None = node
    while curr is not None and curr.id not in seen:
        seen.add(curr.id)
        if curr.loop is not None:
            loops.append(curr.loop)
        parent_id = curr.links.part_of
        curr = graph.nodes.get(parent_id) if parent_id is not None else None
    return merge_loops(loops)


def _compile_one_unit(
    graph: LoadedGraph,
    node: GraphNode,
    mode_rev: tuple[str, int],
    ctx: tuple[dict[str, str], str | None, PlanConfig],
) -> CompiledUnit:
    graph_to_unit, skeleton_id, cfg = ctx
    mode, rev = mode_rev
    loop = _resolved_loop(graph, node)
    if missing_recovery(rev, loop):
        msg = f"{node.id} irreversibility {rev} requires recovery text"
        raise PlanCompileError(msg)
    tier = (
        "T2-light"
        if mode == "research"
        else ("T3" if rev >= _DIRECT_T3_IRREV else "T2-build")
    )
    deps = sorted(
        {
            graph_to_unit[blk.target]
            for blk in node.links.blocked_by
            if blk.target in graph_to_unit
        }
    )
    if skeleton_id is not None and not deps:
        deps = [skeleton_id]
    modules = (
        "-" if mode == "research" else cfg.module_map.get(node.id, cfg.default_module)
    )
    prose = (
        node.check
        or (node.question.prompt if node.question is not None else "")
        or node.doc_title
        or node.id
    )
    release_checks = tuple(
        f"{blk.target}: {_sanitize_cell(blk.release_check)}"
        for blk in node.links.blocked_by
        if blk.target not in graph_to_unit
    )
    return CompiledUnit(
        unit_id=graph_to_unit[node.id],
        graph_id=node.id,
        title=_node_title(node),
        modules=modules,
        depends_on=tuple(deps),
        skeleton=False,
        check_cmd=cfg.check_map.get(node.id, cfg.default_check),
        tier=tier,
        mode=mode,
        irreversibility=rev,
        location=node.location,
        governing=_governing_ids(graph, node),
        prose_check=_sanitize_cell(prose),
        release_checks=release_checks,
    )


def _build_units(
    graph: LoadedGraph,
    mode_by_id: dict[str, tuple[str, int]],
    cfg: PlanConfig,
) -> list[CompiledUnit]:
    used_unit_ids: set[str] = set()
    graph_to_unit = {
        node_id: _unit_id_for(node_id, used_unit_ids) for node_id in sorted(mode_by_id)
    }
    raw_units: list[CompiledUnit] = []
    skeleton_id: str | None = None
    if cfg.include_intake_skeleton or not mode_by_id:
        skeleton_id = _unit_id_for("intake-groom", used_unit_ids)
        raw_units.append(
            CompiledUnit(
                unit_id=skeleton_id,
                graph_id="intake:groom",
                title="Groom raw backlog notes into work-graph records",
                modules="-",
                depends_on=(),
                skeleton=True,
                check_cmd=cfg.intake_check,
                tier="T2-light",
                mode="intake",
                irreversibility=1,
                location="intake:backlog",
                governing=(),
                prose_check="Work graphs pass validation with zero errors.",
            )
        )
    ctx = (graph_to_unit, skeleton_id, cfg)
    raw_units.extend(
        _compile_one_unit(graph, graph.nodes[node_id], mode_by_id[node_id], ctx)
        for node_id in sorted(mode_by_id)
    )
    return raw_units


def compile_plan(graph: LoadedGraph, config: PlanConfig | None = None) -> CompiledPlan:
    """Compile a validated work graph into an ADR-0003 Run policy and Units plan."""
    cfg = PlanConfig() if config is None else config
    _validate_config(cfg)

    graph_errors = validate_graph(graph, check_dangling=False)
    if graph_errors:
        raise PlanCompileError("; ".join(graph_errors))

    missing_only = [nid for nid in cfg.only_ids if nid not in graph.nodes]
    if missing_only:
        msg = f"unknown node ID(s) in --only: {', '.join(missing_only)}"
        raise PlanCompileError(msg)

    readiness = compute_readiness(graph, include_proposed=True)
    candidates = _candidate_nodes(graph, cfg.only_ids)
    mode_by_id, parked = _classify_candidates(graph, candidates, cfg)
    _prune_blocked(graph, mode_by_id, parked)
    raw_units = _build_units(graph, mode_by_id, cfg)
    parked.extend(
        ParkedEntry(item.id, item.kind, item.location, "already in_progress")
        for item in readiness.in_progress
        if not cfg.only_ids or item.id in cfg.only_ids
    )
    ordered_units = tuple(_topo_sort(raw_units))
    parked_sorted = tuple(sorted(parked, key=lambda p: p.graph_id))
    markdown = _render_markdown(graph, cfg, ordered_units, parked_sorted)
    return CompiledPlan(units=ordered_units, parked=parked_sorted, markdown=markdown)
