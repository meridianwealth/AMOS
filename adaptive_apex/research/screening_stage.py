"""What an instrument's SCREENING STATUS allows, stage by stage.

F03 (CL-39 sub-ruling 2, ledger addendum 665, Hussain "yes", 2026-10-09),
ruled per status after he asked what happens to failed and unscreened ones:

    | Status              | Creation (research, backtest) | Testing (T1 paper, T2, live) |
    | PASS                | yes                           | yes                          |
    | FAIL                | no (no creation budget spent) | never                        |
    | NEEDS_LOOKTHROUGH   | yes                           | held until screened          |
    | UNREVIEWED_ADMITTED | yes                           | held until screened          |
    | NO_RECORD           | yes                           | held until screened          |

    *"'Held' means the pass is recorded as WAITING ON SCREENING and is not
    nominated. A screening request is filed to Hussain's task list (fix class
    I) ... The eligibility registry remains the deployment authority. The
    status reads 'screened', never 'compliant'."*

THE GAP, NAMED (R3). The loop fed `research/data_gate.evaluate` a CLASS
CONSTANT, `tradeable=(False if cls == "research_only" else True)`, and nothing
read even that (`"use": "recorded, gates nothing here"`); the 26 FAIL
instruments of the merged universe were hunted like any other, and an
unscreened pass reached the tester with nothing asking. Today this module is
the one reader of the status, from the two records that carry it.

TWO RECORDS, ONE PRECEDENCE. The merged universe row's `screening` string
(hand > synced > discovered, the loop's own merge), and the screening
register's LATEST verdict for the instrument
(`data/compliance/screening_register.jsonl`, a ratification superseding a
screen — `compliance/instrument_screening._read`, read here WITHOUT its
`screen()`, which appends on a miss). **The register, where it has a row,
wins**: it is the record of a screen that ran; the universe string is the
admission's description of one. The register keys are mixed (bare `SPY`,
suffixed `CEF.US`), so both spellings are tried.

PASS-CONDITIONAL. `PASS-ratified-spot-conditions` (the 28 fx pairs, addendum
137: conditions *"verified before any order path"*) reads PASS for creation and
testing; the conditions bind at the order path, which is not this module's.

WORDING. Every status this module emits says SCREENED; nothing here asserts
"compliant" (G1-CERT, `compliance/g1_cert.py`).

DETERMINISM. No clock, no randomness; the register is read, never written.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

PASS = "PASS"
FAIL = "FAIL"
NEEDS_LOOKTHROUGH = "NEEDS_LOOKTHROUGH"
UNREVIEWED_ADMITTED = "UNREVIEWED_ADMITTED"
NO_RECORD = "NO_RECORD"
STATUSES = (PASS, FAIL, NEEDS_LOOKTHROUGH, UNREVIEWED_ADMITTED, NO_RECORD)

REGISTER = os.path.join("data", "compliance", "screening_register.jsonl")

#: Testing-stage hold word, verbatim from the ruling.
WAITING_ON_SCREENING = "WAITING ON SCREENING"


@dataclass(frozen=True)
class Screening:
    instrument: str
    status: str
    source: str           # "register" | "universe" | "none"
    detail: str

    @property
    def creation_allowed(self) -> bool:
        return self.status != FAIL

    @property
    def testing_allowed(self) -> bool:
        return self.status == PASS

    @property
    def testing_held(self) -> bool:
        return self.status in (NEEDS_LOOKTHROUGH, UNREVIEWED_ADMITTED, NO_RECORD)

    def as_dict(self) -> dict:
        return {"instrument": self.instrument, "status": self.status,
                "source": self.source, "detail": self.detail[:200],
                "creation": "allowed" if self.creation_allowed else "refused",
                "testing": ("allowed" if self.testing_allowed else
                            WAITING_ON_SCREENING if self.testing_held
                            else "never"),
                "wording": "screened status, never a compliance claim"}


def classify_string(text: Optional[str], *, research_only: bool = False) -> str:
    """The universe row's free-text `screening` to a status. Precedence is
    the tiered-park break-test's (`scripts/mc_cl41_tiered_park.py`
    `screening_states`): no record, unreviewed, look-through, fail, pass."""
    s = str(text or "").strip()
    u = s.upper()
    if research_only and not s:
        return NO_RECORD
    if not s:
        return NO_RECORD
    if "UNREVIEWED" in u or "NO FUNCTION SCREEN" in u or "AUTO-ADMITTED" in u:
        return UNREVIEWED_ADMITTED
    if "NEEDS_LOOKTHROUGH" in u or "LOOKTHROUGH" in u or "LOOK-THROUGH" in u:
        return NEEDS_LOOKTHROUGH
    if "FAIL" in u:
        return FAIL
    if "PASS" in u:
        return PASS
    return NO_RECORD


def read_register(path: str) -> dict:
    """Latest verdict per upper-cased key, ratification superseding screen —
    `instrument_screening._read`'s rule, re-implemented read-only here so a
    lookup can never append."""
    out: dict = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            key = str(r.get("instrument", "")).strip().upper()
            if not key:
                continue
            if r.get("kind") == "ratification" or key not in out:
                out[key] = r
    return out


def resolve(instrument: str, spec: Mapping, *, register: Mapping,
            research_only: bool = False) -> Screening:
    sym = str(instrument).strip().upper()
    keys = (sym, sym.split(".")[0]) if "." in sym else (sym,)
    for k in keys:
        row = register.get(k)
        if row and str(row.get("verdict", "")).upper() in (PASS, FAIL,
                                                           NEEDS_LOOKTHROUGH):
            return Screening(instrument, str(row["verdict"]).upper(), "register",
                             f"register {k}: {row.get('basis', '')}")
    text = spec.get("screening") if spec else None
    status = classify_string(text, research_only=research_only)
    return Screening(instrument, status, "universe" if text else "none",
                     str(text or ("research_only, no screening record"
                                  if research_only else "no screening string")))
