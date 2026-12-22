"""Check work-graph YAML in this repo's Markdown, or dispatch CLI subcommands."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

from jsonschema import Draft202012Validator

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

if __package__:
    from .work_graph_scan import Scan
    from .work_graph_validate import check_block
else:
    from work_graph_scan import Scan
    from work_graph_validate import check_block

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "plugin/skills/collect-requirements/references/work-graph.md"
SCHEMA = REFERENCE.with_name("work-graph.schema.json")


def main(argv: Sequence[str] | None = None) -> int:
    """Run repo work-graph check, or delegate CLI subcommands to intake_cli."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        sys.path.insert(0, str(ROOT / "plugin/scripts"))
        cli = importlib.import_module("intake_cli.cli")
        return cast("Callable[[Sequence[str]], int]", cli.main)(args)
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    errors: list[str] = []
    seen: dict[str, str] = {}
    checked = 0
    for path in sorted({*ROOT.glob("docs/**/*.md"), *ROOT.glob("plugin/**/*.md")}):
        rel = path.relative_to(ROOT).as_posix()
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
