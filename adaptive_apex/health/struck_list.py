r"""The do-not-re-propose table, machine-readable.

`HC-41`. The pin: **"the do-not-re-propose table becomes machine-readable."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the struck list is vault PROSE. Verified:
`grep -rl` across `adaptive_apex/health/` finds nothing that reads it, and
there is no machine-readable form to read.

**What the system does today in its absence**, in `HC-39f`'s own words:
*"the checker would re-file a finding for something deliberately killed, and
under 39e escalate it to boiling."*

**THE REGISTER'S BLOCKED-ON IS INVERTED, AND IT IS RECORDED RATHER THAN
ROUTED AROUND.** `HC-41` is listed as blocked on `HC-39f`, but the ratchet
`HC-39f` describes has to READ this list — the dependency runs the other
way. Per the sequence rule an undeclared dependency is written into the row
and the row re-positioned; that is done, and this is built first.

WHAT CANNOT BE DONE MECHANICALLY, SAID PLAINLY
================================================
**A finding cannot be matched to a struck entry from prose.** The entries
describe PROPOSALS — *"Depth estimator from volume and volatility"* — and a
finding carries a symptom. Matching one to the other is precisely the
language judgement `REG-35e`'s break-test refuted, where a keyword gate was
silent on all six real cases.

So matching is **DECLARED, never inferred**, and the declaration is empty
today. `unmapped()` returns every entry that can therefore annotate nothing,
and the report prints it. **An entry that cannot match anything is visible
rather than quietly inert** — which is the difference between this and the
suppression filter `HC-39f` ruled out.

BASIS DEFAULTS TO REASONED, WHICH IS THE FAIL-SAFE DIRECTION
==============================================================
`HC-39f`'s pin: *"reasoned-only entries reopen on lighter recurrence than
measured."* Basis is a declared property of the mapping and is **not sniffed
from the Why text** — a number in a sentence is not proof the refutation was
measured. An undeclared entry defaults to REASONED, so it reopens on the
LIGHTER evidence. The hazard being guarded against is a wrong refutation
becoming permanent, so the default leans toward re-examining.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from adaptive_apex.governance.vault_path import vault_root as _vault_root  # noqa: E402
DEFAULT_VAULT = _vault_root()          # F100: the one resolver

#: The one file and the one table, declared exactly. Same discipline as
#: `governance/id_registry.py`: a header that no longer matches RAISES
#: rather than returning an empty list, because a silent empty parse reports
#: "nothing is struck" and reads exactly like a clean estate.
STRUCK_SOURCE = ("05-build", "cost-and-paper-build-order.md")
STRUCK_HEADER = ("Item", "Why", "From")

#: How a refutation was reached. DECLARED per entry, never read out of the
#: Why prose.
BASES = ("MEASURED", "REASONED")


class StruckListUnreadable(RuntimeError):
    """The table is absent or reshaped. Never silently empty."""


@dataclass(frozen=True)
class StruckEntry:
    """One refuted proposal, as a record."""

    item: str
    why: str
    source: str
    line: int

    @property
    def key(self) -> str:
        """A stable handle for the entry, derived from its Item text.

        The TEXT is the entry's identity because the table has no id
        column, so this is a handle for referring to a row — never a
        matcher for findings. `slug` is normalised only enough to survive
        whitespace and emphasis.
        """
        text = re.sub(r"[*`~]", "", self.item).strip().lower()
        return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60]


#: DECLARED matches: struck entry key -> (defect keys it covers, basis).
#: **EMPTY TODAY, AND THAT IS THE HONEST STATE.** Populating it is a
#: judgement about what a refutation covers, which is a person's act; every
#: unmapped entry is reported by `unmapped()` rather than left inert.
DECLARED_MATCHES: Dict[str, Tuple[Tuple[str, ...], str]] = {}


def _cells(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def load(vault: Optional[Path] = None) -> List[StruckEntry]:
    """Every struck entry. Raises if the table is missing or reshaped."""
    root = vault or DEFAULT_VAULT
    path = root.joinpath(*STRUCK_SOURCE)
    if not path.is_file():
        raise StruckListUnreadable(
            f"{path} not found — the struck list cannot be read, which is "
            "NOT the same as nothing being struck")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out: List[StruckEntry] = []
    found_header = False
    n = 0
    while n < len(lines):
        if not lines[n].lstrip().startswith("|"):
            n += 1
            continue
        if tuple(_cells(lines[n])) != STRUCK_HEADER:
            n += 1
            continue
        found_header = True
        n += 1
        if n < len(lines) and re.fullmatch(r"\|[\s:|-]+\|?", lines[n].strip()):
            n += 1
        while n < len(lines) and lines[n].lstrip().startswith("|"):
            cells = _cells(lines[n])
            if len(cells) >= 3 and cells[0]:
                out.append(StruckEntry(item=cells[0], why=cells[1],
                                       source=cells[2], line=n + 1))
            n += 1
        break
    if not found_header:
        raise StruckListUnreadable(
            f"no table headed {STRUCK_HEADER!r} in {path} — the struck "
            "list's shape changed and this parser must be re-read against "
            "it, not deleted")
    return out


def basis_of(entry: StruckEntry) -> str:
    """MEASURED or REASONED — from the DECLARATION, never from the prose.

    A number appearing in a Why sentence is not proof the refutation was
    measured, and reading it as one would hand the stricter reopen
    threshold to whichever entry happened to quote a figure.
    """
    declared = DECLARED_MATCHES.get(entry.key)
    return declared[1] if declared else "REASONED"


def defect_keys_for(entry: StruckEntry) -> Tuple[str, ...]:
    declared = DECLARED_MATCHES.get(entry.key)
    return declared[0] if declared else ()


def unmapped(entries: Optional[List[StruckEntry]] = None,
             vault: Optional[Path] = None) -> List[StruckEntry]:
    """Entries that can annotate nothing, because nothing is declared.

    Reported, never hidden. An inert entry that looks live is the failure
    this whole row exists to prevent, one level up.
    """
    rows = entries if entries is not None else load(vault)
    return [e for e in rows if not defect_keys_for(e)]


def entry_for_defect(defect_key: str,
                     entries: Optional[List[StruckEntry]] = None,
                     vault: Optional[Path] = None) -> Optional[StruckEntry]:
    """The struck entry covering this defect key, or None.

    Only a DECLARED match counts. None means "nothing declares this
    struck", which is different from "this was never struck" — and the
    report says which by printing `unmapped()` beside it.
    """
    for entry in (entries if entries is not None else load(vault)):
        if defect_key in defect_keys_for(entry):
            return entry
    return None


def struck_line(vault: Optional[Path] = None) -> str:
    """The report's own words, including what it cannot do."""
    try:
        rows = load(vault)
    except StruckListUnreadable as exc:
        return f"STRUCK LIST (HC-41): UNREADABLE — {exc}"
    blind = unmapped(rows)
    return (f"STRUCK LIST (HC-41): {len(rows)} refuted proposal(s) read; "
            f"{len(rows) - len(blind)} mapped to defect keys, {len(blind)} "
            "UNMAPPED and therefore matching nothing. Matching is declared, "
            "never inferred from prose — an unmapped entry annotates no "
            "finding and is listed here rather than left inert.")
