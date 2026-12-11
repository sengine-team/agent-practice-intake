"""Validate one work-graph YAML block.

Reports YAML that does not parse, schema errors, IDs defined twice and links
from a node to itself. It does not resolve links to other nodes or detect
cycles. Most links name records in other repos, which this check cannot read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import yaml

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from jsonschema import Draft202012Validator, ValidationError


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
