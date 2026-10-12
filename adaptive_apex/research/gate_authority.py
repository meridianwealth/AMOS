"""May this data-gate check REFUSE, or only record? — one answer, from one file.

F03 (CL-39 sub-ruling 1, ledger addendum 665, Hussain "yes", 2026-10-09):

    *"station 1 ... moves from record-only to GATING, one check at a time.
    Each check runs in SHADOW and may refuse only once (i) its planted-fault
    evidence is on record with zero false alarms on clean series, (ii) every
    pass it would refuse has been judged one by one, and (iii) its threshold
    is registered before use."*

THE GAP, NAMED (R3). Station 1 had no notion of a check's authority: every
check in `research/data_gate.py` was either HARD (and then the loop ignored
the whole verdict, `"use": "recorded, gates nothing here"`) or a WAIVER. The
loop's real refusals were inline literals no record described. This module is
the one place a check's state is read, and the state is a DECLARATION in
`config/data_gate_checks.yaml` that carries its own three pieces of evidence.

WHAT IT DOES THAT A FLAG WOULD NOT. A `state: GATING` line is not enough to
gate: the loader refuses a GATING check whose `evidence` lacks any of the
three conditions, or whose clean false-alarm count is not zero, and reads it
as SHADOW with the reason. So promoting a check is an edit that must carry its
evidence in the same act, and demoting is one word. An UNKNOWN check name is a
misuse, never a default: the gate cannot ask about a check nobody registered.

INTERVAL SCOPE. A line measured on daily data is evidence about daily data.
Each check names the intervals its evidence covers; at any other interval it
records (the frozen-feed line of 5 flat bars says nothing about a 15-minute
alt coin, where five equal prints are ordinary).

DETERMINISM. Reads one file; no clock, no randomness.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Tuple

CONFIG = os.path.join("config", "data_gate_checks.yaml")

SHADOW = "SHADOW"
GATING = "GATING"
KINDS = ("DEFECT", "SHORTFALL")
#: The three conditions the ruling names, as evidence keys.
EVIDENCE_KEYS = ("plants", "clean_false_alarms", "passes_adjudicated",
                 "registered")
ALL_INTERVALS = "all"


class GateAuthorityMisuse(Exception):
    """A check was asked about that nobody registered, or the file is malformed."""


@dataclass(frozen=True)
class CheckSpec:
    name: str
    kind: str
    line: Optional[float]
    compare: str            # "above" refuses value > line; "below" value < line
    declared_state: str
    intervals: Tuple[str, ...]
    evidence: Mapping
    basis: str
    gap: str                # the remedy class the refusal routes to

    def evidence_missing(self) -> Tuple[str, ...]:
        miss = []
        for k in EVIDENCE_KEYS:
            v = self.evidence.get(k)
            if v is None or (isinstance(v, str) and not v.strip()):
                miss.append(k)
        if self.evidence.get("clean_false_alarms") not in (None, 0, "0"):
            miss.append("clean_false_alarms is not zero")
        return tuple(miss)

    def covers(self, interval: str) -> bool:
        return ALL_INTERVALS in self.intervals or interval in self.intervals

    def state_at(self, interval: str) -> Tuple[str, str]:
        """(state, reason). GATING only when declared, evidenced and in scope."""
        if self.declared_state != GATING:
            return SHADOW, "declared SHADOW"
        miss = self.evidence_missing()
        if miss:
            return SHADOW, ("declared GATING but the ruling's evidence is "
                            f"incomplete: {', '.join(miss)}")
        if not self.covers(interval):
            return SHADOW, (f"evidence covers {list(self.intervals)}, "
                            f"not {interval}")
        return GATING, "evidence on record (addendum 665 sub-ruling 1)"

    def breaches(self, value: Optional[float]) -> Optional[bool]:
        """True / False, or None when there is no line or no measurement."""
        if value is None or self.line is None:
            return None
        return value > self.line if self.compare == "above" else value < self.line


@dataclass(frozen=True)
class Registry:
    checks: Mapping[str, CheckSpec]
    registered_on: str
    sha1: str

    def spec(self, name: str) -> CheckSpec:
        try:
            return self.checks[name]
        except KeyError:
            raise GateAuthorityMisuse(
                f"no check {name!r} in {CONFIG}: a check nobody registered "
                "cannot be asked about, and is never defaulted") from None


def _parse(text: str) -> Dict:
    import yaml
    doc = yaml.safe_load(text) or {}
    if not isinstance(doc.get("checks"), dict) or not doc.get("registered_on"):
        raise GateAuthorityMisuse(f"{CONFIG}: needs `registered_on` and `checks`")
    return doc


def load(root: str = ".", text: Optional[str] = None) -> Registry:
    if text is None:
        with open(os.path.join(root, CONFIG), encoding="utf-8") as fh:
            text = fh.read()
    doc = _parse(text)
    checks = {}
    for name, c in doc["checks"].items():
        kind = c.get("kind")
        if kind not in KINDS:
            raise GateAuthorityMisuse(f"{name}: kind {kind!r} not in {KINDS}")
        state = c.get("state", SHADOW)
        if state not in (SHADOW, GATING):
            raise GateAuthorityMisuse(f"{name}: state {state!r}")
        if not str(c.get("basis", "")).strip():
            raise GateAuthorityMisuse(f"{name}: no basis (R1 — never blank)")
        ivs = c.get("intervals") or []
        if isinstance(ivs, str):
            ivs = [ivs]
        checks[name] = CheckSpec(
            name=name, kind=kind,
            line=(None if c.get("line") is None else float(c["line"])),
            compare=c.get("compare", "above"), declared_state=state,
            intervals=tuple(str(i) for i in ivs),
            evidence=dict(c.get("evidence") or {}),
            basis=str(c["basis"]), gap=str(c.get("gap", "")))
    return Registry(checks=checks, registered_on=str(doc["registered_on"]),
                    sha1=hashlib.sha1(text.encode("utf-8")).hexdigest()[:12])
