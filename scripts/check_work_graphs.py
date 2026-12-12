"""Check work-graph YAML in this repo's Markdown against the bundled schema.

Checks Markdown under docs/ and plugin/, asks the scanner for in-scope YAML fences, and
asks the validator for schema errors, duplicate IDs and self-links.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .work_graph_scan import Scan
    from .work_graph_validate import check_block
else:
    from work_graph_scan import Scan
    from work_graph_validate import check_block

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "plugin/skills/collect-requirements/references/work-graph.md"
SCHEMA = REFERENCE.with_name("work-graph.schema.json")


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
