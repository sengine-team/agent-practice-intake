"""Check work-graph YAML in this repo's Markdown against the bundled schema.

Checks every fenced YAML block under a heading named "Work graph", plus every
YAML block in the work-graph reference. Reports YAML that does not parse,
schema errors, a "Work graph" section with no YAML block, an unclosed fence,
IDs defined twice and links from a node to itself.

It does not resolve links to other nodes or detect cycles. Most links name
records in other repos, which this script cannot read.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import yaml
from jsonschema import Draft202012Validator, ValidationError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "plugin/skills/collect-requirements/references/work-graph.md"
SCHEMA = REFERENCE.with_name("work-graph.schema.json")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([^\s`]*)")


def closes(match: re.Match[str] | None, marker: str) -> bool:
    """Return whether a fence line closes the fence opened with marker."""
    if match is None or match.group(2):
        return False
    run = match.group(1)
    return run[0] == marker[0] and len(run) >= len(marker)


@dataclass
class Scan:
    """Walk one Markdown file, collecting YAML fences in scope and problems."""

    rel: Path
    everywhere: bool
    blocks: list[tuple[int, str]] = field(default_factory=list[tuple[int, str]])
    errors: list[str] = field(default_factory=list[str])
    # The open "Work graph" section: heading line, level, YAML blocks seen.
    section: list[int] | None = None
    # The open fence: marker, language, start line.
    fence: tuple[str, str, int] | None = None
    body: list[str] = field(default_factory=list[str])

    def run(self, path: Path) -> Scan:
        """Scan every line of path, then report anything left open."""
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            match = FENCE.match(line)
            if self.fence is not None:
                self.inside_fence(line, match)
            elif match:
                self.fence = (match.group(1), match.group(2).lower(), number)
                self.body = []
            elif heading := HEADING.match(line):
                self.at_heading(number, len(heading.group(1)), heading.group(2))
        if self.fence is not None:
            self.errors.append(f"{self.rel}:{self.fence[2]}: fence is never closed")
        self.end_section()
        return self

    def inside_fence(self, line: str, match: re.Match[str] | None) -> None:
        """Add a line to the open fence, or close it and keep a YAML block."""
        if self.fence is None:
            return
        marker, lang, start = self.fence
        if not closes(match, marker):
            self.body.append(line)
            return
        self.fence = None
        if lang in {"yaml", "yml"} and (self.everywhere or self.section):
            self.blocks.append((start, "\n".join(self.body)))
            if self.section:
                self.section[2] += 1

    def at_heading(self, number: int, level: int, text: str) -> None:
        """End a Work graph section at a peer heading; start one at its own."""
        if self.section and level <= self.section[1]:
            self.end_section()
        if text.strip("*_ ").lower() == "work graph":
            self.section = [number, level, 0]

    def end_section(self) -> None:
        """Report a Work graph section that held no YAML block, and close it."""
        if self.section and self.section[2] == 0:
            line = self.section[0]
            self.errors.append(f"{self.rel}:{line}: Work graph has no YAML block")
        self.section = None


def linked_ids(node: dict[str, Any]) -> list[str]:
    """Return every ID a valid node links to, including question.affects."""
    links = cast("dict[str, Any]", node.get("links") or {})
    ids: list[str] = []
    if isinstance(part_of := links.get("part_of"), str):
        ids.append(part_of)
    for key in ("governed_by", "originates_from"):
        ids.extend(cast("list[str]", links.get(key) or []))
    blockers = cast("list[dict[str, str]]", links.get("blocked_by") or [])
    ids.extend(blocker["target"] for blocker in blockers)
    question = cast("dict[str, Any]", node.get("question") or {})
    ids.extend(cast("list[str]", question.get("affects") or []))
    return ids


def record_ids(where: str, nodes: object, seen: dict[str, str]) -> list[str]:
    """Record each string ID in a parsed block; report IDs seen before."""
    errors: list[str] = []
    for node in cast("list[object]", nodes) if isinstance(nodes, list) else []:
        if not isinstance(node, dict):
            continue
        node_id = cast("dict[str, object]", node).get("id")
        if not isinstance(node_id, str):
            continue
        if node_id in seen:
            errors.append(f"{where}: {node_id} is already defined at {seen[node_id]}")
        seen.setdefault(node_id, where)
    return errors


def check_block(
    where: str, text: str, validator: Draft202012Validator, seen: dict[str, str]
) -> list[str]:
    """Validate one YAML block and record its node IDs in seen."""
    try:
        nodes: object = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"{where}: YAML does not parse: {exc}"]
    # The stub's second overload is partly untyped; name the one this call uses.
    iter_errors = cast(
        "Callable[[object], Iterator[ValidationError]]", validator.iter_errors
    )
    errors = [
        f"{where}: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}"
        for e in iter_errors(nodes)
    ]
    schema_valid = not errors
    errors += record_ids(where, nodes, seen)
    if schema_valid:
        for node in cast("list[dict[str, Any]]", nodes):
            if node["id"] in linked_ids(node):
                errors.append(f"{where}: {node['id']} links to itself")
    return errors


def main() -> int:
    """Check every work graph and report the result."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    sources = sorted({*ROOT.glob("docs/**/*.md"), *ROOT.glob("plugin/**/*.md")})
    errors: list[str] = []
    seen: dict[str, str] = {}
    checked = 0
    for path in sources:
        rel = path.relative_to(ROOT)
        found = Scan(rel, everywhere=path == REFERENCE).run(path)
        errors += found.errors
        for line, text in found.blocks:
            checked += 1
            errors += check_block(f"{rel}:{line}", text, validator, seen)
    if checked == 0:
        errors.append(f"no YAML block found; expected the example in {REFERENCE}")
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"work graphs: {checked} block(s), {len(seen)} node(s) valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
