"""Pure work-graph validation, impact traversal, readiness, and question grouping."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import TYPE_CHECKING

from intake_loop import StaleRequest

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from intake_cli.graph_loader import GraphNode, LoadedGraph

DONE_REQUEST_STATES = frozenset({"shipped", "done", "completed", "retired"})
CANCELLED_REQUEST_STATES = frozenset(
    {"rejected", "duplicate", "duplicated", "superseded"}
)
CLOSED_REQUEST_STATES = DONE_REQUEST_STATES | CANCELLED_REQUEST_STATES
PROPOSED_REQUEST_STATES = frozenset({"proposed", "deferred"})


def request_state_token(raw: str | None) -> str:
    """Return the normalized leading keyword of an Agent Index Request state."""
    if raw is None:
        return ""
    stripped = raw.strip().lower()
    for sep in (" ", "(", ",", "-", ":"):
        stripped = stripped.split(sep, 1)[0]
    return stripped


@dataclass(frozen=True)
class ImpactItem:
    """One node reached during impact traversal from a changed seed."""

    id: str
    kind: str
    location: str
    depth: int
    via: str
    state: str | None
    request_state: str | None
    in_progress: bool
    release_check: str | None = None


@dataclass(frozen=True)
class ImpactReport:
    """Result of reverse and containment traversal from seed IDs."""

    seeds: tuple[str, ...]
    missing_seeds: tuple[str, ...]
    impacted: tuple[ImpactItem, ...]
    inherited_rules: tuple[str, ...]
    in_progress_ids: tuple[str, ...]


@dataclass(frozen=True)
class BlockerDetail:
    """Evaluated status of one blocked_by prerequisite."""

    target: str
    status: str
    release_check: str
    detail: str


@dataclass(frozen=True)
class ActionableItem:
    """One task or request classified by readiness."""

    id: str
    kind: str
    location: str
    doc_title: str
    state: str | None
    request_state: str | None
    check: str | None
    blockers: tuple[BlockerDetail, ...] = ()
    filing_date: str | None = None


@dataclass(frozen=True)
class ReadyReport:
    """Actionable readiness breakdown for tasks and requests."""

    ready: tuple[ActionableItem, ...]
    ready_pending_release_check: tuple[ActionableItem, ...]
    blocked: tuple[ActionableItem, ...]
    needs_reassessment: tuple[ActionableItem, ...]
    unknown_readiness: tuple[ActionableItem, ...]
    waiting_acceptance: tuple[ActionableItem, ...]
    in_progress: tuple[ActionableItem, ...]
    ready_requests: tuple[ActionableItem, ...]
    proposed_requests: tuple[ActionableItem, ...]
    blocked_requests: tuple[ActionableItem, ...]


@dataclass(frozen=True)
class QuestionItem:
    """One question formatted for 'what needs me?' grouping."""

    id: str
    location: str
    prompt: str
    route: str
    status: str
    affects: tuple[str, ...]
    blocking: tuple[str, ...]
    assumption: str | None = None
    escalate_when: str | None = None
    answer: str | None = None
    answered_by: str | None = None
    evidence: str | None = None


@dataclass(frozen=True)
class QuestionsReport:
    """Questions grouped by canonical action route."""

    human_decides: tuple[QuestionItem, ...]
    assume_pending_override: tuple[QuestionItem, ...]
    agent_investigates: tuple[QuestionItem, ...]
    answered: tuple[QuestionItem, ...]


def outgoing_links(node: GraphNode) -> tuple[tuple[str, str], ...]:
    """Return every outgoing ``(relation, target_id)`` edge of ``node``."""
    edges: list[tuple[str, str]] = []
    if node.links.part_of is not None:
        edges.append(("part_of", node.links.part_of))
    edges.extend(("governed_by", target) for target in node.links.governed_by)
    edges.extend(("originates_from", target) for target in node.links.originates_from)
    edges.extend(("blocked_by", blocker.target) for blocker in node.links.blocked_by)
    if node.question is not None:
        edges.extend(("question.affects", target) for target in node.question.affects)
    return tuple(edges)


def _canonical_cycle(path: Sequence[str]) -> tuple[str, ...]:
    smallest = min(range(len(path)), key=path.__getitem__)
    rotated = (*path[smallest:], *path[:smallest])
    return (*rotated, rotated[0])


def find_cycles(adjacency: Mapping[str, Sequence[str]]) -> tuple[tuple[str, ...], ...]:
    """Return canonical directed cycles (at least one per cyclic component)."""
    found: set[tuple[str, ...]] = set()
    state: dict[str, int] = {}
    stack: list[str] = []

    def dfs(node_id: str) -> None:
        state[node_id] = 1
        stack.append(node_id)
        for neighbor in sorted(adjacency.get(node_id, ())):
            if neighbor not in adjacency:
                continue
            neighbor_state = state.get(neighbor, 0)
            if neighbor_state == 0:
                dfs(neighbor)
            elif neighbor_state == 1:
                idx = stack.index(neighbor)
                found.add(_canonical_cycle(stack[idx:]))
        stack.pop()
        state[node_id] = 2

    for node_id in sorted(adjacency):
        if state.get(node_id, 0) == 0:
            dfs(node_id)
    return tuple(sorted(found))


def validate_graph(graph: LoadedGraph, *, check_dangling: bool = True) -> list[str]:
    """Validate schema, duplicate IDs, self-links, dangling links, and cycles."""
    errors = list(graph.errors)
    known = set(graph.nodes)
    part_of_adj: dict[str, list[str]] = {nid: [] for nid in known}
    blocked_adj: dict[str, list[str]] = {nid: [] for nid in known}

    for node_id in sorted(graph.nodes):
        node = graph.nodes[node_id]
        for relation, target in outgoing_links(node):
            if target == node_id:
                errors.append(
                    f"{node.location}: {node_id} links to itself via {relation}"
                )
            elif check_dangling and target not in known:
                errors.append(
                    f"{node.location}: {node_id} has dangling "
                    f"{relation} link to {target}"
                )
        if node.links.part_of is not None and node.links.part_of != node_id:
            part_of_adj[node_id].append(node.links.part_of)
        blocked_adj[node_id].extend(
            blk.target for blk in node.links.blocked_by if blk.target != node_id
        )

    errors.extend(
        f"containment cycle (part_of): {' -> '.join(cycle)}"
        for cycle in find_cycles(part_of_adj)
    )
    errors.extend(
        f"blocking cycle (blocked_by): {' -> '.join(cycle)}"
        for cycle in find_cycles(blocked_adj)
    )
    return errors


def _build_reverse_index(
    graph: LoadedGraph,
) -> dict[str, list[tuple[str, str, str | None]]]:
    reverse: dict[str, list[tuple[str, str, str | None]]] = {}
    for node_id in sorted(graph.nodes):
        node = graph.nodes[node_id]
        if node.links.part_of is not None:
            reverse.setdefault(node.links.part_of, []).append(
                (node_id, "part_of_child", None)
            )
        for target in node.links.governed_by:
            reverse.setdefault(target, []).append((node_id, "governed_by", None))
        for target in node.links.originates_from:
            reverse.setdefault(target, []).append((node_id, "originates_from", None))
        for blocker in node.links.blocked_by:
            reverse.setdefault(blocker.target, []).append(
                (node_id, "blocked_by", blocker.release_check)
            )
        if node.question is not None:
            for target in node.question.affects:
                reverse.setdefault(target, []).append(
                    (node_id, "question_affecting", None)
                )
    return reverse


def _inherited_rules(graph: LoadedGraph, node_ids: Sequence[str]) -> tuple[str, ...]:
    rules: set[str] = set()
    for start in node_ids:
        seen: set[str] = set()
        curr: str | None = start
        while curr is not None and curr not in seen:
            seen.add(curr)
            node = graph.nodes.get(curr)
            if node is None:
                break
            rules.update(node.links.governed_by)
            curr = node.links.part_of
    return tuple(sorted(rules))


def _step_impact(
    graph: LoadedGraph,
    reverse: Mapping[str, Sequence[tuple[str, str, str | None]]],
    curr_id: str,
    depth: int,
    visited: set[str],
) -> list[ImpactItem]:
    neighbors: list[tuple[str, str, str | None]] = list(reverse.get(curr_id, ()))
    curr_node = graph.nodes.get(curr_id)
    if curr_node is not None and curr_node.question is not None:
        neighbors.extend(
            (target, "question_affects", None) for target in curr_node.question.affects
        )
    added: list[ImpactItem] = []
    for target_id, via, release_check in neighbors:
        if target_id in visited:
            continue
        visited.add(target_id)
        target_node = graph.nodes.get(target_id)
        if target_node is None:
            continue
        added.append(
            ImpactItem(
                id=target_node.id,
                kind=target_node.kind,
                location=target_node.location,
                depth=depth + 1,
                via=f"{curr_id} -[{via}]->",
                state=target_node.state,
                request_state=target_node.request_state,
                in_progress=target_node.state == "in_progress",
                release_check=release_check,
            )
        )
    return added


def analyze_impact(graph: LoadedGraph, seed_ids: Sequence[str]) -> ImpactReport:
    """Traverse reverse links, part_of descendants, and question.affects from seeds."""
    missing = tuple(sid for sid in seed_ids if sid not in graph.nodes)
    valid_seeds = tuple(sid for sid in seed_ids if sid in graph.nodes)
    reverse = _build_reverse_index(graph)
    visited: set[str] = set(valid_seeds)
    queue: deque[tuple[str, int]] = deque((sid, 0) for sid in valid_seeds)
    impacted: list[ImpactItem] = []

    while queue:
        curr_id, depth = queue.popleft()
        step = _step_impact(graph, reverse, curr_id, depth, visited)
        impacted.extend(step)
        queue.extend((item.id, item.depth) for item in step)

    in_progress = tuple(item.id for item in impacted if item.in_progress)
    rules = _inherited_rules(graph, (*valid_seeds, *(i.id for i in impacted)))
    return ImpactReport(
        seeds=valid_seeds,
        missing_seeds=missing,
        impacted=tuple(impacted),
        inherited_rules=rules,
        in_progress_ids=in_progress,
    )


def effective_request_state(graph: LoadedGraph, node: GraphNode) -> str | None:
    """Return ``node``'s Request state, or inherit it from its ``part_of`` ancestor."""
    seen: set[str] = set()
    curr: GraphNode | None = node
    while curr is not None and curr.id not in seen:
        seen.add(curr.id)
        if curr.request_state is not None:
            return curr.request_state
        if curr.kind == "request":
            return "Proposed"
        parent_id = curr.links.part_of
        curr = graph.nodes.get(parent_id) if parent_id is not None else None
    return None


def _evaluate_task_blocker(
    target_id: str, state: str | None, release_check: str
) -> BlockerDetail:
    if state == "done":
        return BlockerDetail(
            target_id, "verify_release", release_check, "task done; verify release"
        )
    if state == "cancelled":
        return BlockerDetail(
            target_id, "reassess", release_check, "prerequisite task cancelled"
        )
    return BlockerDetail(target_id, "blocked", release_check, f"task is {state}")


def _evaluate_request_blocker(
    target_id: str, request_state: str | None, release_check: str
) -> BlockerDetail:
    req_token = request_state_token(request_state or "Proposed")
    if req_token in DONE_REQUEST_STATES:
        return BlockerDetail(
            target_id,
            "verify_release",
            release_check,
            f"request {request_state}; verify release",
        )
    if req_token in CANCELLED_REQUEST_STATES:
        return BlockerDetail(
            target_id,
            "reassess",
            release_check,
            f"prerequisite request is {request_state}",
        )
    return BlockerDetail(
        target_id,
        "blocked",
        release_check,
        f"request is {request_state or 'Proposed'}",
    )


def _evaluate_blocker(
    graph: LoadedGraph, target_id: str, release_check: str
) -> BlockerDetail:
    target = graph.nodes.get(target_id)
    if target is None:
        return BlockerDetail(
            target_id, "unknown", release_check, "missing external record"
        )
    if target.kind == "task":
        return _evaluate_task_blocker(target_id, target.state, release_check)
    if target.kind == "question" and target.question is not None:
        if target.question.status == "answered":
            return BlockerDetail(
                target_id,
                "verify_release",
                release_check,
                "question answered; verify release",
            )
        return BlockerDetail(
            target_id,
            "blocked",
            release_check,
            f"open question ({target.question.route})",
        )
    if target.kind == "request":
        return _evaluate_request_blocker(target_id, target.request_state, release_check)
    return BlockerDetail(
        target_id, "verify_release", release_check, f"{target.kind}; verify release"
    )


def _to_actionable(
    node: GraphNode,
    req_state: str | None,
    blockers: tuple[BlockerDetail, ...],
) -> ActionableItem:
    return ActionableItem(
        id=node.id,
        kind=node.kind,
        location=node.location,
        doc_title=node.doc_title,
        state=node.state,
        request_state=req_state,
        check=node.check,
        blockers=blockers,
        filing_date=node.filing_date,
    )


def _task_bucket(statuses: set[str], req_token: str, *, include_proposed: bool) -> str:
    for status, bucket in (
        ("blocked", "blocked"),
        ("unknown", "unknown_readiness"),
        ("reassess", "needs_reassessment"),
    ):
        if status in statuses:
            return bucket
    if not include_proposed and req_token in PROPOSED_REQUEST_STATES:
        return "waiting_acceptance"
    return "ready_pending_release_check" if "verify_release" in statuses else "ready"


def _classify_task(
    graph: LoadedGraph,
    node: GraphNode,
    *,
    include_proposed: bool,
) -> tuple[str, ActionableItem] | None:
    req_state = effective_request_state(graph, node)
    req_token = request_state_token(req_state)
    if req_token in DONE_REQUEST_STATES:
        return None
    blockers = tuple(
        _evaluate_blocker(graph, blk.target, blk.release_check)
        for blk in node.links.blocked_by
    )
    item = _to_actionable(node, req_state, blockers)
    if req_token in CANCELLED_REQUEST_STATES:
        return "needs_reassessment", item
    bucket = _task_bucket(
        {blk.status for blk in blockers},
        req_token,
        include_proposed=include_proposed,
    )
    return bucket, item


def _classify_request(
    graph: LoadedGraph, node: GraphNode
) -> tuple[str, ActionableItem] | None:
    req_state = node.request_state or "Proposed"
    req_token = request_state_token(req_state)
    if req_token in CLOSED_REQUEST_STATES:
        return None
    blockers = tuple(
        _evaluate_blocker(graph, blk.target, blk.release_check)
        for blk in node.links.blocked_by
    )
    item = _to_actionable(node, req_state, blockers)
    statuses = {blk.status for blk in blockers}
    if statuses & {"blocked", "unknown", "reassess"}:
        return "blocked_requests", item
    if req_token in PROPOSED_REQUEST_STATES:
        return "proposed_requests", item
    return "ready_requests", item


def compute_readiness(
    graph: LoadedGraph, *, include_proposed: bool = False
) -> ReadyReport:
    """Classify tasks and requests by blocker status and acceptance state."""
    buckets: dict[str, list[ActionableItem]] = {
        name: []
        for name in (
            "ready",
            "ready_pending_release_check",
            "blocked",
            "needs_reassessment",
            "unknown_readiness",
            "waiting_acceptance",
            "in_progress",
            "ready_requests",
            "proposed_requests",
            "blocked_requests",
        )
    }
    for node_id in sorted(graph.nodes):
        node = graph.nodes[node_id]
        if node.kind == "task" and node.state == "in_progress":
            buckets["in_progress"].append(
                _to_actionable(node, effective_request_state(graph, node), ())
            )
        elif node.kind == "task" and node.state == "open":
            classified_task = _classify_task(
                graph, node, include_proposed=include_proposed
            )
            if classified_task is not None:
                buckets[classified_task[0]].append(classified_task[1])
        elif node.kind == "request":
            classified = _classify_request(graph, node)
            if classified is not None:
                buckets[classified[0]].append(classified[1])

    return ReadyReport(
        ready=tuple(buckets["ready"]),
        ready_pending_release_check=tuple(buckets["ready_pending_release_check"]),
        blocked=tuple(buckets["blocked"]),
        needs_reassessment=tuple(buckets["needs_reassessment"]),
        unknown_readiness=tuple(buckets["unknown_readiness"]),
        waiting_acceptance=tuple(buckets["waiting_acceptance"]),
        in_progress=tuple(buckets["in_progress"]),
        ready_requests=tuple(buckets["ready_requests"]),
        proposed_requests=tuple(buckets["proposed_requests"]),
        blocked_requests=tuple(buckets["blocked_requests"]),
    )


def collect_questions(
    graph: LoadedGraph, *, include_answered: bool = False
) -> QuestionsReport:
    """Group question nodes by route for 'what needs me?' triage."""
    blocked_by_question: dict[str, list[str]] = {}
    for node_id in sorted(graph.nodes):
        for blocker in graph.nodes[node_id].links.blocked_by:
            blocked_by_question.setdefault(blocker.target, []).append(node_id)

    groups: dict[str, list[QuestionItem]] = {
        "human_decides": [],
        "assume_pending_override": [],
        "agent_investigates": [],
        "answered": [],
    }
    for node_id in sorted(graph.nodes):
        node = graph.nodes[node_id]
        if node.kind != "question" or node.question is None:
            continue
        q = node.question
        item = QuestionItem(
            id=node.id,
            location=node.location,
            prompt=q.prompt,
            route=q.route,
            status=q.status,
            affects=q.affects,
            blocking=tuple(blocked_by_question.get(node.id, ())),
            assumption=q.assumption,
            escalate_when=q.escalate_when,
            answer=q.answer,
            answered_by=q.answered_by,
            evidence=q.evidence,
        )
        if q.status == "answered":
            if include_answered:
                groups["answered"].append(item)
        else:
            groups[q.route].append(item)

    return QuestionsReport(
        human_decides=tuple(groups["human_decides"]),
        assume_pending_override=tuple(groups["assume_pending_override"]),
        agent_investigates=tuple(groups["agent_investigates"]),
        answered=tuple(groups["answered"]),
    )


def _is_open_request(node: GraphNode) -> bool:
    return (
        node.kind == "request"
        and request_state_token(node.request_state) not in CLOSED_REQUEST_STATES
    )


def _request_in_progress(graph: LoadedGraph, request_id: str) -> bool:
    return any(
        node.kind == "task"
        and node.state == "in_progress"
        and node.links.part_of == request_id
        for node in graph.nodes.values()
    )


def _stale_request(graph: LoadedGraph, node: GraphNode) -> StaleRequest:
    loop = node.loop
    return StaleRequest(
        id=node.id,
        location=node.location,
        filing_date=node.filing_date,
        request_state=node.request_state,
        outcome_signal=None if loop is None else loop.outcome_signal,
        originates_from=node.links.originates_from,
        part_of=node.links.part_of,
        in_progress=_request_in_progress(graph, node.id),
    )


def stale_requests(graph: LoadedGraph) -> tuple[StaleRequest, ...]:
    """Return open requests as plain stale-pass records."""
    opens = tuple(node for node in graph.nodes.values() if _is_open_request(node))
    return tuple(_stale_request(graph, node) for node in opens)
