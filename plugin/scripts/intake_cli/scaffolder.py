"""Deterministic scaffolder for Intake feature-request and interview records."""

from __future__ import annotations

import datetime as dt
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from intake_cli.graph_loader import TEMPLATE_PATH

RecordLevel = Literal["I1", "I2"]

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NODE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*:[a-z0-9][a-z0-9-]*$")
_LEADING_COMMENT_RE = re.compile(r"\A(?:\s*<!--[\s\S]*?-->\s*)+")
_SESSION_LINE_RE = re.compile(r"^\s*-\s+\*\*Session:\*\*\s*(.+?)\s*$", re.IGNORECASE)
_LAST_VERIFIED_FM_RE = re.compile(
    r"^(last_verified:\s*)\d{4}-\d{2}-\d{2}(\s*)$", re.MULTILINE
)


class ScaffoldError(ValueError):
    """Raised when scaffolding inputs are invalid or would overwrite a file."""


@dataclass(frozen=True)
class FeatureRequestSpec:
    """Inputs for scaffolding one feature-request Markdown record."""

    repo_root: Path
    slug: str
    title: str
    date: str
    owner: str = "agent-practice"
    level: RecordLevel = "I1"
    priority: str = "Unranked"
    requester: str = "Owner intake"
    search_terms: str = ""
    interview_path: str | None = None
    node_id: str | None = None
    originates_from: tuple[str, ...] = ()
    intent_map_rel: str | None = "docs/context/intent-map.md"
    dry_run: bool = False


@dataclass(frozen=True)
class InterviewSpec:
    """Inputs for scaffolding one interview Markdown record."""

    repo_root: Path
    slug: str
    title: str
    scope: str
    date: str
    session: str = "-"
    next_step: str = "Continue gathering requirements and confirm proposed requests."
    interview_state: str = "In progress"
    search_terms: str = ""
    observation_ids: tuple[str, ...] = ()
    intent_map_rel: str | None = "docs/context/intent-map.md"
    dry_run: bool = False


@dataclass(frozen=True)
class ScaffoldResult:
    """Result of scaffolding one record and optionally linking the intent map."""

    record_path: Path
    node_ids: tuple[str, ...]
    intent_map_updated: bool
    intent_map_path: Path | None
    content: str


def _repo_prefix(repo_root: Path) -> str:
    if (repo_root / "family-repos.txt").is_file():
        return "intake"
    cleaned = re.sub(r"[^a-z0-9-]+", "-", repo_root.resolve().name.lower()).strip("-")
    return cleaned or "repo"


def _reject_multiline(name: str, value: str) -> None:
    if "\n" in value or "\r" in value:
        msg = f"{name} must be a single line"
        raise ScaffoldError(msg)


def _validate_common(slug: str, title: str, date: str) -> None:
    if not _SLUG_RE.fullmatch(slug):
        msg = f"slug must match [a-z0-9][a-z0-9-]*, got {slug!r}"
        raise ScaffoldError(msg)
    _reject_multiline("title", title)
    if not title.strip():
        msg = "title must not be empty"
        raise ScaffoldError(msg)
    if not _DATE_RE.fullmatch(date):
        msg = f"date must be YYYY-MM-DD, got {date!r}"
        raise ScaffoldError(msg)
    try:
        dt.date.fromisoformat(date)
    except ValueError as exc:
        msg = f"invalid calendar date {date!r}: {exc}"
        raise ScaffoldError(msg) from exc


def _validate_node_id(node_id: str) -> str:
    if not _NODE_ID_RE.fullmatch(node_id):
        msg = f"graph node id must match <repo>:<slug>, got {node_id!r}"
        raise ScaffoldError(msg)
    return node_id


def _validate_unique_ids(
    field_name: str, ids: tuple[str, ...], *, disallow: str | None = None
) -> tuple[str, ...]:
    validated = tuple(_validate_node_id(nid) for nid in ids)
    if len(set(validated)) != len(validated):
        msg = f"{field_name} contains duplicate node IDs"
        raise ScaffoldError(msg)
    if disallow is not None and disallow in validated:
        msg = f"{field_name} cannot self-link to {disallow}"
        raise ScaffoldError(msg)
    return validated


def _posix_rel(from_dir: Path, target: Path) -> str:
    try:
        return Path(os.path.relpath(target, start=from_dir)).as_posix()
    except ValueError as exc:
        msg = f"cannot compute relative path from {from_dir} to {target}: {exc}"
        raise ScaffoldError(msg) from exc


def strip_template_comments(raw: str) -> str:
    """Remove leading HTML comment blocks such as the ignore marker and instructions."""
    return _LEADING_COMMENT_RE.sub("", raw)


def check_session_lock(interview_path: Path) -> str | None:
    """Return the active Session value of an interview record, or None if released."""
    if not interview_path.is_file():
        return None
    for line in interview_path.read_text(encoding="utf-8").splitlines():
        matched = _SESSION_LINE_RE.match(line)
        if matched is not None:
            value = matched.group(1).strip()
            return None if value in {"", "-", "none", "None"} else value
    return None


def _update_intent_map(
    spec: FeatureRequestSpec | InterviewSpec,
    record_path: Path,
    label: str,
) -> tuple[bool, Path | None]:
    if spec.intent_map_rel is None:
        return False, None
    intent_path = spec.repo_root / spec.intent_map_rel
    if not intent_path.is_file():
        return False, None
    rel_link = _posix_rel(intent_path.parent, record_path)
    existing = intent_path.read_text(encoding="utf-8")
    if f"({rel_link})" in existing:
        return False, intent_path
    updated = _LAST_VERIFIED_FM_RE.sub(rf"\g<1>{spec.date}\g<2>", existing, count=1)
    bullet = f"- [{label}]({rel_link})\n"
    lines = updated.splitlines(keepends=True)
    insert_at = next(
        (idx for idx, line in enumerate(lines) if line.lstrip().startswith("- [")),
        len(lines),
    )
    if insert_at == len(lines) and lines and not lines[-1].endswith("\n"):
        lines[-1] = f"{lines[-1]}\n"
    lines.insert(insert_at, bullet)
    if not spec.dry_run:
        intent_path.write_text("".join(lines), encoding="utf-8")
    return True, intent_path


def _feature_request_template(repo_root: Path) -> str:
    local_template = repo_root / "docs/feature-requests/TEMPLATE.md"
    source = local_template if local_template.is_file() else TEMPLATE_PATH
    return strip_template_comments(source.read_text(encoding="utf-8"))


def _build_request_work_graph(node_id: str, originates_from: tuple[str, ...]) -> str:
    if originates_from:
        origin_lines = "\n".join(f"      - {oid}" for oid in originates_from)
        links_yaml = f"  links:\n    originates_from:\n{origin_lines}"
    else:
        links_yaml = "  links: {}"
    return (
        "\n## Work graph\n\n"
        "```yaml\n"
        f"- id: {node_id}\n"
        "  kind: request\n"
        f"{links_yaml}\n"
        "```\n"
    )


def scaffold_feature_request(spec: FeatureRequestSpec) -> ScaffoldResult:
    """Create a synced feature-request Markdown file and link it from intent-map."""
    _validate_common(spec.slug, spec.title, spec.date)
    for field_name, val in (
        ("owner", spec.owner),
        ("priority", spec.priority),
        ("requester", spec.requester),
        ("search_terms", spec.search_terms),
    ):
        _reject_multiline(field_name, val)
    prefix = _repo_prefix(spec.repo_root)
    node_id = _validate_node_id(
        spec.node_id if spec.node_id is not None else f"{prefix}:req-{spec.slug}"
    )
    origin_ids = _validate_unique_ids(
        "originates_from", spec.originates_from, disallow=node_id
    )
    target = spec.repo_root / "docs/feature-requests" / f"{spec.date}-{spec.slug}.md"
    if target.exists():
        msg = f"feature request already exists: {target}"
        raise ScaffoldError(msg)

    if spec.interview_path is not None:
        interview_abs = (
            Path(spec.interview_path)
            if Path(spec.interview_path).is_absolute()
            else spec.repo_root / spec.interview_path
        )
        rel_interview = _posix_rel(target.parent, interview_abs)
        relates_to = f"[Source interview]({rel_interview})"
    elif spec.intent_map_rel is not None:
        rel_intent = _posix_rel(target.parent, spec.repo_root / spec.intent_map_rel)
        relates_to = f"[Intent map]({rel_intent})"
    else:
        relates_to = "None"

    terms = spec.search_terms.strip() or spec.slug.replace("-", ", ")
    body = _feature_request_template(spec.repo_root)
    replacements = (
        ("Status: active", "status: active"),
        ("Owner: <owner>", f"owner: {spec.owner}"),
        ("Created: <YYYY-MM-DD>", f"created: {spec.date}"),
        ("Last verified: <YYYY-MM-DD>", f"last_verified: {spec.date}"),
        ("Kind: issue", "kind: issue"),
        ("Level: I1", f"level: {spec.level}"),
        ("# <One-line user need or capability request>", f"# {spec.title}"),
        ("- **Level:** I1", f"- **Level:** {spec.level}"),
        ("- **Last verified:** <YYYY-MM-DD>", f"- **Last verified:** {spec.date}"),
        (
            "- **Priority:** <High|Medium|Low> - <one phrase>",
            f"- **Priority:** {spec.priority}",
        ),
        (
            (
                "- **Requester / source:** "
                "<person, repo note, customer signal, agent observation>"
            ),
            f"- **Requester / source:** {spec.requester}",
        ),
        (
            (
                "- **Search terms:** "
                "<comma-separated user words, workflow names, component names>"
            ),
            f"- **Search terms:** {terms}",
        ),
        (
            "- **Relates to:** [<governed doc>](<relative/path.md>)",
            f"- **Relates to:** {relates_to}",
        ),
    )
    for old, new in replacements:
        body = body.replace(old, new, 1)

    content = body.rstrip() + "\n" + _build_request_work_graph(node_id, origin_ids)
    if not spec.dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    updated, intent_path = _update_intent_map(spec, target, spec.title)
    return ScaffoldResult(
        record_path=target,
        node_ids=(node_id,),
        intent_map_updated=updated,
        intent_map_path=intent_path,
        content=content,
    )


def scaffold_interview(spec: InterviewSpec) -> ScaffoldResult:
    """Create a synced interview Markdown file and link it from intent-map."""
    _validate_common(spec.slug, spec.title, spec.date)
    for field_name, val in (
        ("scope", spec.scope),
        ("session", spec.session),
        ("next_step", spec.next_step),
        ("interview_state", spec.interview_state),
        ("search_terms", spec.search_terms),
    ):
        _reject_multiline(field_name, val)
    if not spec.scope.strip():
        msg = "scope must not be empty"
        raise ScaffoldError(msg)
    prefix = _repo_prefix(spec.repo_root)
    obs_ids = (
        _validate_unique_ids("observation_ids", spec.observation_ids)
        if spec.observation_ids
        else (_validate_node_id(f"{prefix}:obs-{spec.slug}"),)
    )
    target = spec.repo_root / "docs/interviews" / f"{spec.date}-{spec.slug}.md"
    if target.exists():
        holder = check_session_lock(target)
        detail = f" (owned by session {holder!r})" if holder else ""
        msg = f"interview already exists: {target}{detail}"
        raise ScaffoldError(msg)

    terms = spec.search_terms.strip() or spec.slug.replace("-", ", ")
    obs_yaml = "\n".join(
        f"- id: {oid}\n  kind: observation\n  links: {{}}" for oid in obs_ids
    )
    content = (
        "---\n"
        "kind: issue\n"
        "status: active\n"
        f"last_verified: {spec.date}\n"
        "---\n\n"
        f"# {spec.title}\n\n"
        "## Agent Index\n\n"
        "- **Kind:** issue\n"
        "- **Status:** active\n"
        f"- **Last verified:** {spec.date}\n"
        "- **Request type:** Interview\n"
        f"- **Interview state:** {spec.interview_state}\n"
        f"- **Scope:** {spec.scope.strip()}\n"
        f"- **Session:** {spec.session.strip()}\n"
        f"- **Next step:** {spec.next_step.strip()}\n"
        f"- **Read when:** Reviewing or resuming the {spec.title} intake interview.\n"
        f"- **Search terms:** {terms}\n\n"
        "## Coverage\n\n"
        f"{spec.scope.strip()}\n\n"
        "## Wants\n\n"
        "1. <Capture the owner's raw words and observable outcome.>\n\n"
        "## Open questions\n\n"
        "None yet.\n\n"
        "## Related interviews\n\n"
        "None.\n\n"
        "## Log\n\n"
        f"- {spec.date}. Started interview record.\n\n"
        "## Work graph\n\n"
        "```yaml\n"
        f"{obs_yaml}\n"
        "```\n"
    )
    if not spec.dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    updated, intent_path = _update_intent_map(spec, target, f"{spec.title} interview")
    return ScaffoldResult(
        record_path=target,
        node_ids=obs_ids,
        intent_map_updated=updated,
        intent_map_path=intent_path,
        content=content,
    )
