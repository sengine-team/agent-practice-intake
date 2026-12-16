"""Loop-contract fields, recovery checks, and stale close-or-merge proposals.

This module does not load files or import the work-graph package. Callers pass
plain records in and render the returned text.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    import argparse
    from collections.abc import Callable, Sequence

_LOOP_FIELD_RE = re.compile(
    r"^[ \t]*-[ \t]+\*\*([^*]+):\*\*[ \t]*(.*?)\s*$",
    re.IGNORECASE,
)
_UNSET_LOOP_RE = re.compile(r"^(?:none|n/a|optional|-|<[^>\n]+>)$", re.IGNORECASE)
_LOOP_LABELS: dict[str, str] = {
    "outcome signal": "outcome_signal",
    "proxy": "proxy",
    "proxy-break check": "proxy_break_check",
    "tolerance": "tolerance",
    "observe window": "observe_window",
    "pause on": "pause_on",
    "recovery": "recovery",
}
_RECOVERY_REQUIRED_REV = 2


@dataclass(frozen=True)
class LoopContract:
    """Outcome signal, proxy, and optional trial policy from one request."""

    outcome_signal: str | None = None
    proxy: str | None = None
    proxy_break_check: str | None = None
    tolerance: str | None = None
    observe_window: str | None = None
    pause_on: str | None = None
    recovery: str | None = None

    def pairs(self) -> tuple[tuple[str, str], ...]:
        """Return filled fields in template order."""
        raw = (
            ("outcome_signal", self.outcome_signal),
            ("proxy", self.proxy),
            ("proxy_break_check", self.proxy_break_check),
            ("tolerance", self.tolerance),
            ("observe_window", self.observe_window),
            ("pause_on", self.pause_on),
            ("recovery", self.recovery),
        )
        return tuple((key, value) for key, value in raw if value)

    @staticmethod
    def from_fields(found: dict[str, str]) -> LoopContract | None:
        """Build a contract from filled field names. An empty map is unset."""
        if not found:
            return None
        return LoopContract(
            outcome_signal=found.get("outcome_signal"),
            proxy=found.get("proxy"),
            proxy_break_check=found.get("proxy_break_check"),
            tolerance=found.get("tolerance"),
            observe_window=found.get("observe_window"),
            pause_on=found.get("pause_on"),
            recovery=found.get("recovery"),
        )


def contract_from_lines(lines: Sequence[str]) -> LoopContract | None:
    """Join wrapped bullets, then drop placeholders and none.

    The caller has already skipped fenced lines. A blank line, the next bullet,
    or the end of ``lines`` ends a value.
    """
    found: dict[str, str] = {}
    label: str | None = None
    chunks: list[str] = []

    def flush() -> None:
        nonlocal label, chunks
        if label is not None:
            key = _LOOP_LABELS.get(label.strip().lower())
            value = " ".join(" ".join(chunks).split())
            if key is not None and value and _UNSET_LOOP_RE.fullmatch(value) is None:
                found.setdefault(key, value)
        label = None
        chunks = []

    for line in lines:
        field_match = _LOOP_FIELD_RE.match(line)
        if field_match is not None:
            flush()
            label = field_match.group(1)
            chunks = [field_match.group(2)]
        elif not line.strip():
            flush()
        elif label is not None:
            chunks.append(line.strip())
    flush()
    return LoopContract.from_fields(found)


def merge_loops(loops: Sequence[LoopContract]) -> LoopContract | None:
    """Nearest contract wins per field. Earlier items beat later ones."""
    found: dict[str, str] = {}
    for loop in loops:
        for key, value in loop.pairs():
            found.setdefault(key, value)
    return LoopContract.from_fields(found)


def collapse_field(text: str) -> str:
    """Collapse whitespace without cutting the value to a title width."""
    return " ".join(text.replace("|", "/").replace("`", "'").split())


def loop_suffix(loop: LoopContract | None) -> str:
    """Return the unit-mapping suffix for filled loop fields."""
    if loop is None:
        return ""
    parts = tuple(f"{key}: {collapse_field(value)}" for key, value in loop.pairs())
    if not parts:
        return ""
    return "; " + "; ".join(parts)


def missing_recovery(rev: int, loop: LoopContract | None) -> bool:
    """Recovery text is required when irreversibility is 2 or more."""
    if rev < _RECOVERY_REQUIRED_REV:
        return False
    return loop is None or not loop.recovery


@dataclass(frozen=True)
class StaleRequest:
    """One open request the stale pass may close or merge."""

    id: str
    location: str
    filing_date: str | None
    request_state: str | None
    outcome_signal: str | None
    originates_from: tuple[str, ...]
    part_of: str | None
    in_progress: bool


@dataclass(frozen=True)
class StaleDisposition:
    """One proposed close or merge for an open request past the age window."""

    id: str
    location: str
    filing_date: str
    age_days: int
    request_state: str | None
    action: Literal["close", "merge"]
    into: str | None
    reason: str
    in_progress: bool


@dataclass(frozen=True)
class StaleReport:
    """Age-based stale proposals. Undated open requests are listed, not aged."""

    as_of: str
    max_age_days: int
    proposals: tuple[StaleDisposition, ...]
    undated: tuple[str, ...]


def _link_reason(stale: StaleRequest, other: StaleRequest) -> str | None:
    left = stale.outcome_signal
    right = other.outcome_signal
    if left and right and left.casefold() == right.casefold():
        return "same outcome signal"
    if other.id in stale.originates_from or stale.id in other.originates_from:
        return "originates_from link"
    if stale.part_of == other.id or other.part_of == stale.id:
        return "part_of link"
    return None


def _is_newer(stale: StaleRequest, other: StaleRequest) -> bool:
    if other.filing_date is None or stale.filing_date is None:
        return False
    return other.filing_date > stale.filing_date


def _survivor(
    stale: StaleRequest, opens: Sequence[StaleRequest]
) -> tuple[StaleRequest, str] | None:
    best: tuple[str, str, StaleRequest, str] | None = None
    for other in opens:
        if other.id == stale.id:
            continue
        reason = _link_reason(stale, other)
        if reason is None or not _is_newer(stale, other):
            continue
        filed = other.filing_date or ""
        if best is None or filed > best[0] or (filed == best[0] and other.id < best[1]):
            best = (filed, other.id, other, reason)
    if best is None:
        return None
    return best[2], best[3]


def stale_dispositions(
    requests: Sequence[StaleRequest], *, as_of: date, max_age_days: int
) -> StaleReport:
    """Propose close or merge for open requests older than ``max_age_days``.

    A request filed exactly ``max_age_days`` ago stays. A same-day linked request
    is not a newer merge target. Missing filing dates are listed in ``undated``
    and are not guessed. The report does not edit records.
    """
    if max_age_days < 0:
        msg = f"max_age_days must be >= 0, got {max_age_days}"
        raise ValueError(msg)
    proposals: list[StaleDisposition] = []
    undated: list[str] = []
    for node in sorted(requests, key=lambda item: item.id):
        if node.filing_date is None:
            undated.append(node.id)
            continue
        age = (as_of - date.fromisoformat(node.filing_date)).days
        if age <= max_age_days:
            continue
        survivor = _survivor(node, requests)
        into = survivor[0].id if survivor is not None else None
        reason = (
            survivor[1]
            if survivor is not None
            else f"open for {age} days with no newer linked request"
        )
        proposals.append(
            StaleDisposition(
                id=node.id,
                location=node.location,
                filing_date=node.filing_date,
                age_days=age,
                request_state=node.request_state,
                action="merge" if into is not None else "close",
                into=into,
                reason=reason,
                in_progress=node.in_progress,
            )
        )
    return StaleReport(
        as_of=as_of.isoformat(),
        max_age_days=max_age_days,
        proposals=tuple(proposals),
        undated=tuple(undated),
    )


def _print_stale(report: StaleReport) -> None:
    print(
        f"Stale backlog (as_of {report.as_of}, older than {report.max_age_days} days):"
    )
    if report.proposals:
        for item in report.proposals:
            target = f" into `{item.into}`" if item.into else ""
            flag = " [IN PROGRESS]" if item.in_progress else ""
            print(
                f"- `{item.id}` ({item.location}, filed {item.filing_date}, "
                f"age {item.age_days}d): {item.action}{target}{flag} - {item.reason}"
            )
    else:
        print("None.")
    if report.undated:
        print("Undated open requests (not aged): " + ", ".join(report.undated))


def run_stale_cli(
    requests: Sequence[StaleRequest],
    *,
    as_of_text: str,
    max_age_days: int,
    as_json: bool,
) -> int:
    """Print stale proposals. Return 1 when the date or window is invalid."""
    try:
        as_of = date.fromisoformat(as_of_text)
    except ValueError:
        print(f"invalid --as-of date: {as_of_text}", file=sys.stderr)
        return 1
    if max_age_days < 0:
        print("max-age-days must be >= 0", file=sys.stderr)
        return 1
    try:
        report = stale_dispositions(requests, as_of=as_of, max_age_days=max_age_days)
    except ValueError as exc:
        print(f"stale error: {exc}", file=sys.stderr)
        return 1
    if as_json:
        print(json.dumps(asdict(report), indent=2))
    else:
        _print_stale(report)
    return 0


def add_stale_parser(
    add_parser: Callable[..., argparse.ArgumentParser],
    add_repo_args: Callable[[argparse.ArgumentParser], None],
    today_iso: Callable[[], str],
    handler: Callable[[argparse.Namespace], int],
) -> None:
    """Register the stale subcommand on an existing parser."""
    stale_p = add_parser(
        "stale",
        help="Propose close or merge for open requests past the filing-date window.",
    )
    add_repo_args(stale_p)
    stale_p.add_argument("--max-age-days", type=int, default=90)
    stale_p.add_argument(
        "--as-of",
        default=today_iso(),
        help="ISO date the age is measured from (default today, UTC).",
    )
    stale_p.set_defaults(handler=handler)
