"""Walk one Markdown file and collect YAML fences that are in scope.

A fence counts when the file is the work-graph reference, or when it sits
inside a heading named "Work graph". An unclosed fence and a Work graph
section with no YAML block are reported on the scan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def closes(match: re.Match[str] | None, marker: str) -> bool:
    """Return whether a fence line closes the fence opened with marker."""
    if match is None or match.group(2).strip():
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
                marker, info = match.groups()
                if marker.startswith("`") and "`" in info:
                    continue
                lang = info.split(maxsplit=1)[0].lower() if info.strip() else ""
                self.fence = (marker, lang, number)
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
