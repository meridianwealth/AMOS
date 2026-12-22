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

import os
from dataclasses import dataclass
from typing import Mapping, Optional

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
    """Standing verdict per upper-cased key, ratification superseding screen.

    *Dated note, 2026-11-19 (F03 / CL-846, session A2):* this function used to
    say it re-implemented `instrument_screening._read`'s rule; it did not (it
    kept the LATEST ratification, that one the FIRST), and it skipped an
    unparsable line silently. It now CALLS the register owner's one read-only
    fold, `instrument_screening.standing`, which never appends, so a lookup
    still cannot write."""
    from adaptive_apex.compliance import instrument_screening
    return instrument_screening.standing(path)


def listings_of(root: str, run_on: str = "") -> frozenset:
    """Every listing the merged universe holds at `root`, upper-cased: the set a
    bare register key is judged against (`resolve`'s `listings`, CL-1441).

    Read once per (root, run_on) and kept on the function, so a sweep asks the
    universe loader once a day, not once a cell. A universe that cannot be read
    gives the EMPTY set, and `resolve` then judges against the register's own
    keys alone (its documented default), never against nothing silently: the
    caller's detail still names any refused bare read."""
    cache = listings_of.__dict__.setdefault("_cache", {})
    key = (str(root), str(run_on))
    if key not in cache:
        try:
            from adaptive_apex.prospecting.universe_files import load_universe
            uni = load_universe(root)
            out = set()
            for members in (uni.get("classes") or uni).values():
                if isinstance(members, list):
                    out.update(str(m["symbol"]).strip().upper() for m in members
                               if isinstance(m, dict) and m.get("symbol"))
            got = frozenset(out)
        except Exception:                                   # noqa: BLE001
            got = frozenset()
        if len(cache) > 8:
            cache.clear()
        cache[key] = got
    return cache[key]


def resolve(instrument: str, spec: Mapping, *, register: Mapping,
            research_only: bool = False,
            listings: "Optional[Iterable[str]]" = None) -> Screening:
    """The instrument's screening status: its own register row, else its
    universe string.

    *F03 / CL-1441 (session A8, 2026-12-22; RULED by Hussain, "yes", ledger
    addendum 1863):* a BARE register key (`SPY`, `ISUS`) is read for a
    suffixed listing only when that listing is the ONE listing of its base the
    reader can see: `listings` (the caller's universe) together with the
    register's own suffixed keys. Before this, `SU`'s row would have screened
    both Schneider Electric (SU.PA) and Suncor (SU.TO). Where two or more
    listings share the base, the bare row is not read: the listing's own
    universe string answers, else NO_RECORD (held WAITING ON SCREENING), and
    the detail names the bare key and the namesakes so the hold says what to
    screen. Research: research/R-F03-11-bare-key-and-fx-session.md."""
    sym = str(instrument).strip().upper()
    keys = [sym]
    refused = ""
    if "." in sym:
        base = sym.split(".")[0]
        seen = {str(x).strip().upper() for x in (listings or ())}
        seen.update(str(k).strip().upper() for k in register if "." in str(k))
        seen.add(sym)
        namesakes = sorted(x for x in seen if "." in x and x.split(".")[0] == base)
        if len(namesakes) <= 1:
            keys.append(base)
        elif base in register:
            refused = (f"; bare register key {base} not read: "
                       f"{', '.join(namesakes)} share its base (CL-1441)")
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
                                  if research_only else "no screening string"))
                     + refused)
