"""Load and validate work-graph YAML blocks across one or more repositories."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypeGuard, cast

import yaml
from intake_loop import LoopContract, contract_from_lines
from jsonschema import Draft202012Validator

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from jsonschema import ValidationError

NodeKind = Literal["observation", "request", "rule", "criterion", "task", "question"]
TaskState = Literal["open", "in_progress", "done", "cancelled"]
QuestionRoute = Literal[
    "agent_investigates", "assume_pending_override", "human_decides"
]
QuestionStatus = Literal["open", "answered"]
AnsweredBy = Literal["agent", "human"]

_NODE_KINDS: dict[str, NodeKind] = {
    "observation": "observation",
    "request": "request",
    "rule": "rule",
    "criterion": "criterion",
    "task": "task",
    "question": "question",
}
_TASK_STATES: dict[str, TaskState] = {
    "open": "open",
    "in_progress": "in_progress",
    "done": "done",
    "cancelled": "cancelled",
}
_ROUTES: dict[str, QuestionRoute] = {
    "agent_investigates": "agent_investigates",
    "assume_pending_override": "assume_pending_override",
    "human_decides": "human_decides",
}
_Q_STATUSES: dict[str, QuestionStatus] = {"open": "open", "answered": "answered"}
_ANSWERED_BY: dict[str, AnsweredBy] = {"agent": "agent", "human": "human"}

_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_REQUEST_STATE_RE = re.compile(
    r"^\s*-\s+\*\*Request state:\*\*\s*(.+?)\s*$", re.IGNORECASE
)
_CREATED_RE = re.compile(r"^created:\s*(.*)$", re.IGNORECASE)
_DATE_CAPTURE = r"(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})"
_CREATED_DATE_RE = re.compile(rf"""^(['"]?){_DATE_CAPTURE}\1(?:\s+#.*)?\s*$""")
_DATED_FILENAME_RE = re.compile(rf"^{_DATE_CAPTURE}-")
_YAML_LANGS = frozenset({"yaml", "yml"})
_FAMILY_PARTS = 2

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = (
    PLUGIN_ROOT / "skills/collect-requirements/references/work-graph.schema.json"
)
TEMPLATE_PATH = (
    PLUGIN_ROOT / "skills/collect-requirements/references/feature-request.md"
)


@dataclass(frozen=True)
class Blocker:
    """One prerequisite edge with its observable release check."""

    target: str
    release_check: str


@dataclass(frozen=True)
class QuestionInfo:
    """Structured metadata for a question node."""

    prompt: str
    route: QuestionRoute
    status: QuestionStatus
    affects: tuple[str, ...]
    assumption: str | None = None
    escalate_when: str | None = None
    answer: str | None = None
    answered_by: AnsweredBy | None = None
    evidence: str | None = None


@dataclass(frozen=True)
class NodeLinks:
    """Directed links owned by one work-graph node."""

    part_of: str | None = None
    governed_by: tuple[str, ...] = ()
    originates_from: tuple[str, ...] = ()
    blocked_by: tuple[Blocker, ...] = ()


@dataclass(frozen=True)
class GraphNode:
    """One validated work-graph node and its owning Markdown location."""

    id: str
    kind: NodeKind
    links: NodeLinks
    repo: str
    rel_path: str
    line: int
    state: TaskState | None = None
    check: str | None = None
    question: QuestionInfo | None = None
    doc_title: str = ""
    request_state: str | None = None
    filing_date: str | None = None
    loop: LoopContract | None = None

    @property
    def location(self) -> str:
        """Return repo-qualified path and line number."""
        return f"{self.repo}:{self.rel_path}:{self.line}"


@dataclass(frozen=True)
class RepoTarget:
    """One repository root to scan for work-graph documents."""

    name: str
    root: Path


@dataclass(frozen=True)
class LoadedGraph:
    """All nodes, errors, and warnings loaded across the target repositories."""

    repos: tuple[RepoTarget, ...]
    nodes: dict[str, GraphNode]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    block_count: int


@dataclass(frozen=True)
class _DocScan:
    title: str
    request_state: str | None
    blocks: tuple[tuple[int, str], ...]
    errors: tuple[str, ...]
    filing_date: str | None
    loop: LoopContract | None = None


@dataclass(frozen=True)
class _BlockSource:
    repo: str
    rel_path: str
    line: int
    where: str
    doc_scan: _DocScan


@dataclass
class _MarkdownScanner:
    label: str
    all_fences: bool
    title: str = ""
    request_state: str | None = None
    blocks: list[tuple[int, str]] = field(default_factory=list[tuple[int, str]])
    errors: list[str] = field(default_factory=list[str])
    open_fence: tuple[str, str, int] | None = None
    fence_lines: list[str] = field(default_factory=list[str])
    wg_heading: tuple[int, int] | None = None
    wg_blocks: int = 0
    in_agent_index: bool = False
    in_frontmatter: bool = False
    created: str | None = None
    in_loop: bool = False
    loop_lines: list[str] = field(default_factory=list[str])
    loop: LoopContract | None = None

    def _close_loop(self) -> None:
        if self.in_loop and self.loop is None:
            parsed = contract_from_lines(self.loop_lines)
            if parsed is not None:
                self.loop = parsed
        self.in_loop = False
        self.loop_lines = []

    def _close_wg(self) -> None:
        if self.wg_heading is not None and self.wg_blocks == 0:
            self.errors.append(
                f"{self.label}:{self.wg_heading[0]}: Work graph has no YAML block"
            )
        self.wg_heading = None
        self.wg_blocks = 0

    def _handle_fence_line(self, line: str) -> None:
        if self.open_fence is None:
            return
        marker, lang, start_line = self.open_fence
        if not _fence_closes(line, marker):
            self.fence_lines.append(line)
            return
        self.open_fence = None
        if lang in _YAML_LANGS and (self.all_fences or self.wg_heading is not None):
            self.blocks.append((start_line, "\n".join(self.fence_lines)))
            if self.wg_heading is not None:
                self.wg_blocks += 1

    def _handle_heading(self, lineno: int, level: int, heading_text: str) -> None:
        self._close_loop()
        if level == 1 and not self.title:
            self.title = heading_text
        if self.wg_heading is not None and level <= self.wg_heading[1]:
            self._close_wg()
        normalized = heading_text.strip("*_ ").lower()
        if normalized == "work graph":
            self.wg_heading = (lineno, level)
            self.wg_blocks = 0
        self.in_agent_index = normalized == "agent index"
        if normalized == "loop contract":
            self.in_loop = True

    def _handle_frontmatter(self, line: str) -> None:
        if line.strip() in {"---", "..."}:
            self.in_frontmatter = False
        elif self.created is None and (created := _CREATED_RE.match(line)):
            self.created = created.group(1)

    def _process_line(self, lineno: int, line: str) -> None:
        if lineno == 1 and line.strip() == "---":
            self.in_frontmatter = True
            return
        if self.in_frontmatter:
            self._handle_frontmatter(line)
            return
        if self.open_fence is not None:
            self._handle_fence_line(line)
            return
        fence_match = _FENCE_RE.match(line)
        if fence_match is not None:
            marker, info = fence_match.groups()
            if not (marker.startswith("`") and "`" in info):
                lang = info.split(maxsplit=1)[0].lower() if info.strip() else ""
                self.open_fence = (marker, lang, lineno)
                self.fence_lines = []
            return
        heading = _HEADING_RE.match(line)
        if heading is not None:
            self._handle_heading(
                lineno, len(heading.group(1)), heading.group(2).strip()
            )
            return
        if self.in_loop:
            self.loop_lines.append(line)
            return
        if self.in_agent_index and self.request_state is None:
            state_match = _REQUEST_STATE_RE.match(line)
            if state_match is not None:
                self.request_state = state_match.group(1).strip()

    def scan(self, path: Path) -> _DocScan:
        """Scan one Markdown file and return extracted YAML blocks and metadata."""
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            self._process_line(lineno, line)
        if self.open_fence is not None:
            self.errors.append(
                f"{self.label}:{self.open_fence[2]}: fence is never closed"
            )
        self._close_wg()
        self._close_loop()
        date_match = (
            _DATED_FILENAME_RE.match(path.name)
            if self.created is None
            else _CREATED_DATE_RE.fullmatch(self.created)
        )
        return _DocScan(
            self.title,
            self.request_state,
            tuple(self.blocks),
            tuple(self.errors),
            _iso_date(date_match["date"]) if date_match else None,
            self.loop,
        )


def _iso_date(value: str) -> str | None:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def _fence_closes(line: str, marker: str) -> bool:
    matched = _FENCE_RE.match(line)
    if matched is None or matched.group(2).strip():
        return False
    run = matched.group(1)
    return run[0] == marker[0] and len(run) >= len(marker)


def _is_obj_dict(val: object) -> TypeGuard[dict[object, object]]:
    return isinstance(val, dict)


def _is_obj_list(val: object) -> TypeGuard[list[object]]:
    return isinstance(val, list)


def _to_str_dict(raw: object) -> dict[str, object] | None:
    if not _is_obj_dict(raw):
        return None
    return {str(key): value for key, value in raw.items()}


def _str_tuple(raw: object) -> tuple[str, ...]:
    if not _is_obj_list(raw):
        return ()
    return tuple(val for val in raw if isinstance(val, str))


def _opt_str(mapping: dict[str, object], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) else None


def _parse_blockers(raw: object) -> tuple[Blocker, ...]:
    if not _is_obj_list(raw):
        return ()
    blockers: list[Blocker] = []
    for entry in raw:
        mapping = _to_str_dict(entry)
        if mapping is None:
            continue
        target = _opt_str(mapping, "target")
        release_check = _opt_str(mapping, "release_check")
        if target is not None and release_check is not None:
            blockers.append(Blocker(target=target, release_check=release_check))
    return tuple(blockers)


def _parse_question(raw: object) -> QuestionInfo | None:
    mapping = _to_str_dict(raw)
    if mapping is None:
        return None
    prompt = _opt_str(mapping, "prompt")
    route_raw = _opt_str(mapping, "route")
    status_raw = _opt_str(mapping, "status")
    if prompt is None or route_raw not in _ROUTES or status_raw not in _Q_STATUSES:
        return None
    answered_raw = _opt_str(mapping, "answered_by")
    answered_by = _ANSWERED_BY.get(answered_raw) if answered_raw is not None else None
    return QuestionInfo(
        prompt=prompt,
        route=_ROUTES[route_raw],
        status=_Q_STATUSES[status_raw],
        affects=_str_tuple(mapping.get("affects")),
        assumption=_opt_str(mapping, "assumption"),
        escalate_when=_opt_str(mapping, "escalate_when"),
        answer=_opt_str(mapping, "answer"),
        answered_by=answered_by,
        evidence=_opt_str(mapping, "evidence"),
    )


def _parse_node(raw: dict[str, object], source: _BlockSource) -> GraphNode | None:
    node_id = _opt_str(raw, "id")
    kind_raw = _opt_str(raw, "kind")
    if node_id is None or kind_raw not in _NODE_KINDS:
        return None
    links_map = _to_str_dict(raw.get("links")) or {}
    links = NodeLinks(
        part_of=_opt_str(links_map, "part_of"),
        governed_by=_str_tuple(links_map.get("governed_by")),
        originates_from=_str_tuple(links_map.get("originates_from")),
        blocked_by=_parse_blockers(links_map.get("blocked_by")),
    )
    state_raw = _opt_str(raw, "state")
    state = _TASK_STATES.get(state_raw) if state_raw is not None else None
    return GraphNode(
        id=node_id,
        kind=_NODE_KINDS[kind_raw],
        links=links,
        repo=source.repo,
        rel_path=source.rel_path,
        line=source.line,
        state=state,
        check=_opt_str(raw, "check"),
        question=_parse_question(raw.get("question")),
        doc_title=source.doc_scan.title,
        request_state=source.doc_scan.request_state,
        filing_date=source.doc_scan.filing_date if kind_raw == "request" else None,
        loop=source.doc_scan.loop,
    )


def _load_validator(schema_path: Path | None = None) -> Draft202012Validator:
    path = SCHEMA_PATH if schema_path is None else schema_path
    loaded: object = json.loads(path.read_text(encoding="utf-8"))
    schema = _to_str_dict(loaded)
    if schema is None:
        msg = f"work-graph schema must be a JSON object: {path}"
        raise TypeError(msg)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def parse_family_repos(family_file: Path) -> list[RepoTarget]:
    """Parse ``name path`` entries from a family-repos.txt file."""
    targets: list[RepoTarget] = []
    for raw_line in family_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) == _FAMILY_PARTS:
            targets.append(RepoTarget(name=parts[0], root=Path(parts[1])))
    return targets


def _parse_repo_spec(spec: str) -> RepoTarget:
    if "=" in spec:
        name, raw_path = spec.split("=", 1)
        path = Path(raw_path).resolve()
        return RepoTarget(name=name.strip() or path.name, root=path)
    path = Path(spec).resolve()
    return RepoTarget(name=path.name, root=path)


def _collect_family_targets(
    family_file: Path,
    cwd: Path,
    seen_roots: set[Path],
) -> tuple[list[RepoTarget], list[str], list[str]]:
    if not family_file.is_file():
        return [], [f"family repos file not found: {family_file}"], []
    targets: list[RepoTarget] = []
    warnings: list[str] = []
    resolved_cwd = cwd.resolve()
    resolved_family = family_file.resolve()
    cwd_family = (resolved_cwd / "family-repos.txt").resolve()
    is_cwd_family = cwd_family.is_file() and resolved_family == cwd_family
    for entry in parse_family_repos(family_file):
        raw_root = (
            entry.root
            if entry.root.is_absolute()
            else resolved_family.parent / entry.root
        )
        resolved = raw_root.resolve()
        if is_cwd_family and (
            entry.name == "intake" or resolved.name == "agent-practice-intake"
        ):
            resolved = resolved_cwd
        if not resolved.is_dir():
            warnings.append(f"skipped missing family repo {entry.name}: {entry.root}")
            continue
        if resolved not in seen_roots:
            seen_roots.add(resolved)
            targets.append(RepoTarget(name=entry.name, root=resolved))
    return targets, [], warnings


def resolve_repos(
    repo_specs: Sequence[str],
    family_file: Path | None,
    cwd: Path,
) -> tuple[list[RepoTarget], list[str], list[str]]:
    """Resolve target repositories from CLI args, family-repos.txt, or cwd."""
    errors: list[str] = []
    warnings: list[str] = []
    targets: list[RepoTarget] = []
    seen_roots: set[Path] = set()

    for spec in repo_specs:
        target = _parse_repo_spec(spec)
        if not target.root.is_dir():
            errors.append(f"repository directory not found: {target.root}")
        elif target.root not in seen_roots:
            seen_roots.add(target.root)
            targets.append(target)

    if family_file is not None:
        fam_targets, fam_errors, fam_warnings = _collect_family_targets(
            family_file, cwd, seen_roots
        )
        targets.extend(fam_targets)
        errors.extend(fam_errors)
        warnings.extend(fam_warnings)

    if not repo_specs and family_file is None:
        resolved_cwd = cwd.resolve()
        name = (
            "intake"
            if (resolved_cwd / "family-repos.txt").is_file()
            else resolved_cwd.name
        )
        targets.append(RepoTarget(name=name, root=resolved_cwd))

    return targets, errors, warnings


def _record_parsed_nodes(
    parsed: list[object],
    source: _BlockSource,
    *,
    schema_valid: bool,
    seen: dict[str, str],
    nodes: dict[str, GraphNode],
) -> list[str]:
    errors: list[str] = []
    for entry in parsed:
        mapping = _to_str_dict(entry)
        node_id = None if mapping is None else _opt_str(mapping, "id")
        if mapping is None or node_id is None:
            continue
        if node_id in seen:
            errors.append(
                f"{source.where}: {node_id} is already defined at {seen[node_id]}"
            )
            continue
        seen[node_id] = source.where
        if schema_valid and (built := _parse_node(mapping, source)) is not None:
            nodes[node_id] = built
    return errors


def _validate_and_collect_block(
    source: _BlockSource,
    text: str,
    validator: Draft202012Validator,
    seen: dict[str, str],
    nodes: dict[str, GraphNode],
) -> list[str]:
    try:
        parsed: object = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"{source.where}: YAML does not parse: {exc}"]

    iter_errors = cast(
        "Callable[[object], Iterator[ValidationError]]", validator.iter_errors
    )
    errors = [
        f"{source.where}: {'/'.join(map(str, err.absolute_path)) or '(root)'}: "
        f"{err.message}"
        for err in iter_errors(parsed)
    ]
    if _is_obj_list(parsed):
        errors.extend(
            _record_parsed_nodes(
                parsed, source, schema_valid=not errors, seen=seen, nodes=nodes
            )
        )
    return errors


def load_graph(
    repos: Sequence[RepoTarget],
    *,
    schema_path: Path | None = None,
    include_paths: Sequence[str] = ("docs/**/*.md",),
    warnings: Sequence[str] = (),
) -> LoadedGraph:
    """Scan Markdown files across ``repos`` and return a validated graph."""
    validator = _load_validator(schema_path)
    nodes: dict[str, GraphNode] = {}
    seen: dict[str, str] = {}
    errors: list[str] = []
    block_count = 0

    for target in repos:
        md_files = sorted({p for glob in include_paths for p in target.root.glob(glob)})
        for path in md_files:
            if not path.is_file():
                continue
            rel = path.relative_to(target.root).as_posix()
            label = f"{target.name}:{rel}"
            doc_scan = _MarkdownScanner(label=label, all_fences=False).scan(path)
            errors.extend(doc_scan.errors)
            for line, text in doc_scan.blocks:
                block_count += 1
                source = _BlockSource(
                    repo=target.name,
                    rel_path=rel,
                    line=line,
                    where=f"{label}:{line}",
                    doc_scan=doc_scan,
                )
                errors.extend(
                    _validate_and_collect_block(source, text, validator, seen, nodes)
                )

    return LoadedGraph(
        repos=tuple(repos),
        nodes=nodes,
        errors=tuple(errors),
        warnings=tuple(warnings),
        block_count=block_count,
    )
