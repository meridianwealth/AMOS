r"""How far is the CURRENT milestone? Each done-measure read from its own record, with its date.

F53 / CL-154. Research note `research/R-F53-milestone-score.md`.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
The goal contract (`data/health/goal_contract.json`, version 5, ratified by
Hussain 2026-09-11, addendum 262) names the current milestone — Stage-1 exit,
`M5.stage1_exit` — with seven done-measures and a negative clause.
`checkers/double_loop.py` `done_measure_findings` reads them only to check the
TEMPLATE (plural, negative clause, firewalled). **Nothing computed whether any
measure is met.** In that absence the distance to the milestone was answered
from a ledger sentence — addendum 288's *"0 of 7 met"*, itself cited to *"chat
evidence"* with no per-measure record behind it.

WHAT THIS DOES
==============
For each measure the contract carries, a READER keyed on the measure's own
text reads the record that holds its evidence, AS OF `run_on` (rows dated
after it are not seen), and returns one of three states:

  MET         a declared criterion is satisfied on admissible evidence
  NOT_MET     a criterion was EVALUATED on admissible evidence and failed
  UNMEASURED  anything else — always with a reason class and the distance:
              NO_INSTRUMENT, NO_RECORD, BELOW_FLOOR, AWAITING_HORIZON,
              NO_OCCASION, STALE, POSTDATES_RUN, READER_ERROR

**UNMEASURED never converts to NOT_MET and never counts.** R4 clause (c): a
declared gap explains the ABSENCE of a measurement, never the value of one.
The assurance-case literature calls the same state UNDEVELOPED (Denney, Pai &
Whiteside 2015, grade A); the DoD readiness guidebook names it a rating that
*"cannot be assigned"* (2025, grade B).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
============================================
- It separates a measured failure from an absent measurement. CL-154 asks only
  that the measures be scored; a scorer that read every absence as a fail
  would have reproduced "0 of 7" and hidden that six of the seven are not
  failing but UNMEASURED.
- It carries a SHELF LIFE: a reading whose record is older than
  `SHELF_LIFE_DAYS` is not carried as current (DoD: *"TRAs are snapshots"*).
- It refuses lookahead: a historical `run_on` sees only rows dated on or
  before it, and a snapshot store dated after it reads `POSTDATES_RUN`.
- It is NON-COMPENSATORY and prints no tally. The milestone line is words —
  exit evidence COMPLETE or INCOMPLETE — never "N of 7" (Kujawski 2010:
  *"multiplying ordinal scale is not an 'admissible transformation'"*; the
  v10 master's posture ruling: *"no overall single number exists"*).
- It audits ITSELF against the contract: a measure with no reader, a reader
  with no measure, or a negative-clause fragment nothing enforces makes the
  receipt AMBER — the scorer drifting from the contract is the defect it can
  raise. The distance itself never colours the receipt (Sethi & Iqbal 2008:
  repeated strict gate criteria cause learning failure; this reports, it does
  not gate).

WHAT IT DOES NOT DO
===================
Declare the stage exited — that is Hussain's (§41's evidence, his act). Gate,
refuse, freeze or feed anything: the readout is a VERIFICATION reading behind
the claim/measurement firewall (Campbell 1979, grade A), and
`tests/test_f53_milestone_score.py` derives every reader of this module and
its store and refuses any outside the declared set.

THE MET CRITERIA ARE FIXED BEFORE THE FIRST SCORING (Nosek et al. 2018, A).
Measure 4's is M14's own (vault `05-build/milestone-plan.md`). Those for
measures 2, 3 and 7 are R-F53-3, derived from ratified text and SELF-RESOLVED,
PROVISIONAL until Hussain confirms. Measures 1, 5 and 6 have none: §42 makes
their success criteria the owner's pre-registration, and no §42 instrument
exists. `CRITERIA_VERSION` rides on every history row so a change of criterion
is visible rather than silent.

*Dated note, 2026-11-17 (F53 / CL-746, session A10):* the sentence above,
"Measures 1, 5 and 6 have none ... no §42 instrument exists", was true when
written and is false since 2026-11-16: Hussain pre-registered all three
(ledger notes 334496a8, e58697b6, 45e874a0, a3de973a, 3aba9aa8, 513b23c6).
They are read through `health/s42_instruments.py` (CRITERIA_VERSION 3).
Engineering's choices in them (P1-P5) are provisional; research note
`research/R-F53-cl740-745-746-747.md` §C.

DETERMINISM: no clock; `run_on` is threaded. No randomness.
"""

from __future__ import annotations

import glob
import json
import math
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .ledger import CheckReceipt
from adaptive_apex.governance.locked_append import open_append

QUESTION = "HC.milestone.stage_exit"
CONTRACT_REL = os.path.join("data", "health", "goal_contract.json")
HISTORY_REL = os.path.join("data", "health", "milestone_scores.jsonl")

#: Bumped whenever a reader's criterion changes. Every history row carries it,
#: so a reading under a new criterion is never pooled with one under the old.
#:
#: *Dated note, 2026-11-17 (F53 / CL-745, session A10):* d6118f40 (2026-11-16)
#: changed measure 3's criterion to R-F53-3 (b) and left this at 1, which is
#: the pooling its own comment forbids. The bump was a hand act with nothing to
#: catch its omission, so the constant is now CHECKED: `criteria_fingerprint`
#: hashes every reader's own criterion text, `CRITERIA_FINGERPRINTS` pins the
#: hash each version was landed with, and `score` reads AMBER when the two
#: disagree. Version 2 = R-F53-3 (b) for measure 3 and Rule A (CL-740) for
#: measure 7. MEASURED on the live store before landing: the newest history row
#: is 2026-11-13, so no row was written under (b) carrying version 1.
#: ~~CRITERIA_VERSION = 2~~ *(2026-11-17, F53 / CL-746: version 3 = the three ruled §42
#: criteria for measures 1, 5 and 6, read by `health/s42_instruments.py`.)*
#: ~~CRITERIA_VERSION = 3~~ *(2026-12-21, F53 hand #7 / R-CL1182-1, PROVISIONAL, session A1: version 4 = S1-6
#: prices paper excess at T-R8's paper-to-live rate, research/R-F53-7-stage1-asks.md §3.4.)*
#: ~~CRITERIA_VERSION = 4~~ *(2026-12-22, F53 hand #8, session A10: version 5 = S1-1 read by R-CL1159-1 O5h,
#: RULED by Hussain, ledger addendum 1845 item (15), "yes"; research/R-F53-7-stage1-asks.md §3.3 and §7.)*
CRITERIA_VERSION = 5

#: version -> the 16-hex criteria fingerprint it was landed with. Version 1
#: predates the fingerprint and is not reproducible from this module. A new
#: criterion text is a new version and a new entry here, in the same act.
CRITERIA_FINGERPRINTS: Dict[int, str] = {
    2: "21a3712ab2045d2a",
    3: "25e2d634784f0790",   # CL-746: S1-1, S1-5, S1-6 read as ruled
    4: "2f9d0c0cdbd5cfb9",   # R-CL1182-1 (PROVISIONAL): S1-6 at T-R8's paper-to-live rate
    5: "663883dd1f894c33",   # R-CL1159-1 (RULED, addendum 1845): S1-1 read by O5h, 12 looks
}

#: R-F53-2, CHOSEN A PRIORI: one quarter. The DoD guidebook's experts put a
#: readiness rating's shelf life at 1 to 6 months; a quarter is the same
#: cadence as `testing/g3_resolution.py`'s 63-period horizon. Self-resolved,
#: provisional until Hussain confirms.
SHELF_LIFE_DAYS = 90

MET, NOT_MET, UNMEASURED = "MET", "NOT_MET", "UNMEASURED"
STATES = (MET, NOT_MET, UNMEASURED)
REASONS = ("NO_INSTRUMENT", "NO_RECORD", "BELOW_FLOOR", "AWAITING_HORIZON",
           "NO_OCCASION", "STALE", "POSTDATES_RUN", "READER_ERROR",
           # dated 2026-11-17 (F32 / R-CL733-1, RULED S4, ledger 0ba0a135):
           # Rule A withheld because proposals whose series stopped could tip it
           "STOPPED_SERIES")

#: §27's evidence modes, weakest first, plus SHADOW (D7: computed, never
#: applied) placed below PAPER. "not on simulation/replay evidence alone"
#: binds at the milestone: at least one MET must rest on PAPER or better.
MODES = ("SIMULATION", "REPLAY", "SHADOW", "PAPER", "MICRO_LIVE",
         "CONTROLLED", "SCALED")
PAPER_OR_BETTER = frozenset(MODES[MODES.index("PAPER"):])

# Stores each reader consults. Constants owned by the writers are imported
# inside the readers, so a moved store moves here with it.
PREDICTIONS_REL = os.path.join("data", "loop_state", "bg_predictions.jsonl")
TELEMETRY_REL = os.path.join("data", "tester", "telemetry.jsonl")
PASSES_REL = os.path.join("data", "loop_state", "bg_passes.jsonl")
G3_RECORD_REL = os.path.join("data", "forward", "g3_resolutions.jsonl")
T2_STATUS_REL = os.path.join("data", "tester", "t2_status.json")
GATE_RUN_GLOB = os.path.join("artifacts", "gate", "m14_gate_run_*.json")
#: F53 / CL-747: the scheduled re-run's store (`scenarios/gate_refresh.py`).
GATE_REFRESH_GLOB = os.path.join("data", "gate", "m14_gate_run_*.json")

#: T-R7: *"promote only on the full gate"*. The T2 states a strategy reaches
#: only after the paper gate passed (`scripts/t2_live_run.py`).
PROMOTED_STATES = frozenset({"READY_AWAITING_LIVE_FLAG", "PARITY_OK",
                             "LIVE_ORDER_SUBMITTED"})

#: D7 §4's two Stage-1 adaptation classes, verbatim (vault
#: `03-decisions/D7-shadow-adaptation.md`), and the record that generates
#: proposals in each. A class with no generator reads NO_INSTRUMENT.
D7_STAGE1_CLASSES = (
    "Regime thresholds, volatility-conditioned sizing, signal decay",
    "Universe and eligibility responses",
)

def proposal_generators() -> Dict[str, str]:
    """D7 Stage-1 class -> the record its live proposal generator writes.

    ~~Measured 2026-10-08: outside the scenario harness the only emitter is
    `research/shadow_proposals.py`, which raises the UNIVERSE response alone
    (its docstring: *"Only the universe response (which arms to hunt) is
    raised, because only that is graded Stage-1 by D7"*). The first class has
    no generator. Add the record here when one is built.~~

    *Dated correction, 2026-10-09 (F59, fault CL-168):* the first class now
    HAS a generator — `research/regime_proposals.py`, the live
    calm/volatile boundary `filtered_labels`' `vol_quantile`, with a
    Markov-corrected unconditional-coverage occasion and both forecast heads
    scorable from market data. The 2026-10-08 measurement above was accurate
    on its own date; what changed is the estate, not the reading. Each class
    keeps its OWN record: sharing one would make a universe sweep read as
    regime evidence.
    """
    from adaptive_apex.research.regime_proposals import (
        RECORD_REL as REGIME_REL)
    from adaptive_apex.research.shadow_proposals import RECORD_REL
    return {D7_STAGE1_CLASSES[0]: REGIME_REL,
            D7_STAGE1_CLASSES[1]: RECORD_REL}


#: The §42 instrument (a pre-registered comparison against the current
#: process, no-action and a simple baseline). None: it does not exist —
#: `data/health/findings.jsonl` F-VAULT-ARCH-S42, *"cited by no code, no test
#: and no register package"*. Set when it is built, and its reader with it.
#: ~~None~~ *(2026-11-17, F53 / CL-746: built, the three readers with it.)*
S42_INSTRUMENT: Optional[str] = "adaptive_apex/health/s42_instruments.py"

#: M14's ground-truth set (>= 300 labelled positives). None: not built
#: (ledger, M14 status: *"Ground-truth set, ≥300 labelled positives. NOT DONE."*).
GROUND_TRUTH_INSTRUMENT: Optional[str] = None


@dataclass(frozen=True)
class Reading:
    measure: str                 #: the contract's text, verbatim
    state: str                   #: one of STATES
    reason: str                  #: a REASONS entry, "FAILED", or "MET"
    mode: Optional[str]          #: evidence mode, one of MODES, or None
    as_of: Optional[str]         #: the RECORD's own date, never run_on
    sources: Tuple[str, ...]
    criterion: str               #: what MET requires, with its basis
    detail: str                  #: one plain sentence, the distance in it
    last: Optional[str] = None   #: the reading a STALE row would have carried

    def __post_init__(self) -> None:
        if self.state not in STATES:
            raise ValueError(f"state {self.state!r} is not one of {STATES}")
        if self.state == UNMEASURED and self.reason not in REASONS:
            raise ValueError(f"UNMEASURED needs a reason class, got {self.reason!r}")
        if self.mode is not None and self.mode not in MODES:
            raise ValueError(f"mode {self.mode!r} is not one of {MODES}")


@dataclass(frozen=True)
class MilestoneScore:
    run_on: str
    milestone: str
    contract_version: int
    readings: Tuple[Reading, ...]
    integrity: Tuple[str, ...]   #: scorer-vs-contract defects; empty when sound
    criteria_version: int = CRITERIA_VERSION

    @property
    def exit_evidence_complete(self) -> bool:
        """Non-compensatory: every measure MET, and at least one MET resting
        on paper-or-better evidence (the negative clause's mode rule)."""
        # F53 / CL-1220 (2026-12-21, A1): a scorer out of step with its contract cannot certify an exit.
        return (bool(self.readings)
                and not self.integrity
                and all(r.state == MET for r in self.readings)
                and any(r.mode in PAPER_OR_BETTER for r in self.readings))

    def verdict_words(self) -> str:
        if self.exit_evidence_complete:
            return (f"{self.milestone}: exit evidence COMPLETE on the record — "
                    "declaring the exit is Hussain's")
        return f"{self.milestone}: exit evidence INCOMPLETE"


# --------------------------------------------------------------------------
# Small readers of the records. Dates are ISO strings; comparison is lexical.
# --------------------------------------------------------------------------

#: F53 / CL-1275 (2026-12-21, A1): path -> rows `_jsonl` could not parse during the current `score`; `score`
#: resets it and names every entry as an integrity finding, so a torn row never shortens a reading in silence.
_SKIPPED: Dict[str, int] = {}


def _jsonl(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    _SKIPPED[path] = _SKIPPED.get(path, 0) + 1
                    continue
    return out


def _age_days(as_of: str, run_on: str) -> int:
    return (date.fromisoformat(run_on[:10]) - date.fromisoformat(as_of[:10])).days


def _day(as_of) -> Optional[date]:
    """The record's day, or None when `as_of` is not an ISO date (CL-1277)."""
    try:
        return date.fromisoformat(str(as_of)[:10])
    except ValueError:
        return None


def _stale(reading: Reading, run_on: str) -> Reading:
    """A reading whose record is past its shelf life is carried as STALE,
    with the reading it would have been beside it.

    F53 hand #7 (2026-12-21, A1): a record that is not current evidence on `run_on` reads UNMEASURED, never
    its state: one dated AFTER run_on (CL-1221, POSTDATES_RUN), an undated MET (CL-1221: the one reading the
    exit verdict could rest on), and an as_of that is not a date (CL-1277: before, `_age_days` raised and the
    whole receipt read ERROR "goal contract unreadable")."""
    if reading.state == UNMEASURED:
        return reading
    if reading.as_of is None:
        if reading.state != MET:
            return reading
        return Reading(reading.measure, UNMEASURED, "NO_RECORD", reading.mode, None, reading.sources,
                       reading.criterion, "the MET carries no record date, so it cannot be current evidence",
                       last=f"{reading.state}: {reading.detail}")
    if _day(reading.as_of) is None:
        return Reading(reading.measure, UNMEASURED, "NO_RECORD", reading.mode, reading.as_of, reading.sources,
                       reading.criterion, f"the record's as_of {reading.as_of!r} is not a date",
                       last=f"{reading.state}: {reading.detail}")
    age = _age_days(reading.as_of, run_on)
    if age < 0:
        return Reading(reading.measure, UNMEASURED, "POSTDATES_RUN", reading.mode, reading.as_of,
                       reading.sources, reading.criterion,
                       f"record dated {reading.as_of} is after the scoring date {run_on[:10]}",
                       last=f"{reading.state}: {reading.detail}")
    if age <= SHELF_LIFE_DAYS:
        return reading
    return Reading(reading.measure, UNMEASURED, "STALE", reading.mode,
                   reading.as_of, reading.sources, reading.criterion,
                   f"record dated {reading.as_of} is {age} days old, past the "
                   f"{SHELF_LIFE_DAYS}-day shelf life",
                   last=f"{reading.state}: {reading.detail}")


def _no_instrument(measure: str, what: str, criterion: str) -> Reading:
    return Reading(measure, UNMEASURED, "NO_INSTRUMENT", None, None, (),
                   criterion, what)


# --------------------------------------------------------------------------
# The readers — one per measure, keyed on the measure's own text.
# --------------------------------------------------------------------------

_S42 = ("§42: \"Pre-register the user problem, decision, baseline, expected "
        "value and success/failure criteria\" — the criterion is the owner's "
        "pre-registration, none exists")


# ~~read_value_proposition, read_reliance and read_continuation returned
# _no_instrument(...) whatever the stores held, under the criterion _S42 ("none
# exists").~~ *(Struck 2026-11-17, F53 / CL-746, session A10: Hussain
# pre-registered all three on 2026-11-16, ledger notes 334496a8, e58697b6,
# 45e874a0, a3de973a, 3aba9aa8 and 513b23c6. Each reader below reads its ruled
# criterion through `health/s42_instruments.py`; research note
# research/R-F53-cl740-745-746-747.md §C.)*

T1_STATE_REL = os.path.join("data", "tester", "t1_state.jsonl")
REGISTRY_REL = os.path.join("data", "tester", "registry.jsonl")
RELEASE_ACTS_REL = os.path.join("data", "governance", "release_acts.jsonl")

_S11 = ("334496a8 + e58697b6 (RULED): the net return of the paper book over a "
        "pre-registered 63-period window against cash and equal-weight "
        "buy-and-hold of the same instruments; MET when the lower 95% bound of "
        "the net excess over the better of the two is above 0. Window from the "
        "first book date after 2026-11-16, bound mean - Z_95 sd/sqrt(n) with ties "
        "kept, void legs out (P1-P3, provisional)")
#: F53 hand #8 (2026-12-22, session A10): R-CL1159-1 RULED, ledger addendum 1845 item (15), "yes". S1-1 is read
#: by O5h, so its criterion text is O5h's; the window rule's text above is kept as `_S11_WINDOW` (the OFF branch)
#: and `_S11` is rebound, which moves the criteria fingerprint and so CRITERIA_VERSION (CL-745).
_S11_WINDOW = _S11
_S11 = ("334496a8 + e58697b6 (RULED), read by R-CL1159-1 O5h (RULED 2026-12-22, addendum 1845): the net return "
        "of the paper book against cash and equal-weight buy-and-hold of the same instruments, read "
        "group-sequentially: one look per complete 63-period window, up to 12 looks; at each look the HAC t "
        "(Newey-West, Bartlett lag floor(4 (n/100)^(2/9))) of the mean net excess over the better of the two on "
        "ALL data so far; MET at the first look whose t exceeds 2.3863155126879425 (Pocock, 5% over 12 looks), "
        "NOT_MET only at look 12, UNMEASURED before. Window from the first book date after 2026-11-16, void legs "
        "out (P1-P3, provisional)")
_S15 = ("45e874a0 + a3de973a (RULED): in each of capital, adoption and rulings, "
        ">= 80% of recommendations acted on without override and a median <= 2 "
        "days to decide, over S1-1's window; activates once S1-1 has one window. "
        "Per class, an unread answer never an accept, time read only from a "
        "dated ask (P4, provisional)")
_S16 = ("3aba9aa8 + 513b23c6 (RULED): the lower bound of S1-1's monthly "
        "improvement over the better comparator, at the deployed capital, must "
        "exceed the running cost (GBP 100 a month, rate 0, a dated input); a "
        "zero-edge book is NOT_MET at any cost. Capital is the venue book's GBP "
        "equity (P5, provisional); paper excess is priced at T-R8's paper-to-live "
        "rate, t1_paper.PAPER_WEIGHT (R-CL1182-1, PROVISIONAL)")


def _cache_name(symbol: str) -> str:
    from adaptive_apex.data_vendors.market_data import cache_path
    return cache_path(symbol, "1d").name


def _closes(root: str, symbol: str, run_on: str) -> Optional[Dict[str, float]]:
    """The cached daily closes of `symbol` dated on or before `run_on`, read as
    one pair (CL-359). None when the cache holds no file: never fetched here."""
    from adaptive_apex.data_vendors.market_data import read_pair
    p = os.path.join(root, "data", "cache", _cache_name(symbol))
    if not os.path.exists(p):
        return None
    out: Dict[str, float] = {}
    for line in read_pair(p).text.splitlines()[1:]:
        parts = line.strip().split(",")
        if len(parts) >= 2 and parts[0][:10] <= run_on[:10]:
            try:
                out[parts[0][:10]] = float(parts[1])
            except ValueError:
                continue
    return out


def consumed_index(root: str) -> Dict[str, list]:
    """The consumed-bar store's rows by series key, read once per S1-1 read."""
    from adaptive_apex.testing.holder_restatement import STORE_CONSUMED
    idx: Dict[str, list] = {}
    for r in _jsonl(os.path.join(root, STORE_CONSUMED)):
        idx.setdefault(str(r.get("series", "")), []).append(r)
    return idx


def _screened_bars(root: str, symbols, run_on: str, idx: Mapping[str, list]) -> set:
    """F18 / CL-1128, R-CL1112-1: the dates of `symbols`' first-consumed daily bars that the forward
    print rule (`series/print_repair.screened_dates`) screens, read from the consumed-bar store, the
    cached daily history and the CACHED 1h file only (never fetched). An unreadable input screens
    nothing and the leg is read as before: the screen never invents a data error."""
    from adaptive_apex.research.outlier_policy import load_policy
    from adaptive_apex.series import print_repair as PR
    out = set()
    try:
        policy = load_policy(root)
    except Exception:                                   # noqa: BLE001
        return out
    for sym in symbols:
        rows = [r for r in idx.get(f"{sym}|1d", []) if str(r.get("date", ""))[:10] <= run_on[:10]]
        if not rows:
            continue
        hist = _closes(root, sym, run_on) or {}
        h1 = {}
        try:
            from adaptive_apex.data_vendors.market_data import cache_path, read_pair
            p = os.path.join(root, "data", "cache", cache_path(sym, "1h").name)
            if os.path.exists(p):
                h1 = PR.day_returns([tuple(ln.split(",")[:2]) for ln in
                                     read_pair(p).text.splitlines()[1:] if "," in ln])
        except Exception:                               # noqa: BLE001
            h1 = {}
        out |= set(PR.screened_dates(rows, sorted(hist.items()), policy, h1))
    return out


def _scored_symbol(instrument: str) -> str:
    """The series T1 SCORES a leg on, so its comparator stands on the same series. F53 / CL-1193 (2026-12-22,
    A1): since F57 / CL-813 a declaration carrying `score_on` re-bases the leg onto its trade route
    (`t0_parity.scoring_spec`), while this reader kept `research_symbol`, so BH-ISUS-001's ISUS.LSE (GBX) leg
    was compared with SPY.US (USD). Without `score_on` the two agree and nothing moves."""
    from adaptive_apex.testing.t0_parity import research_symbol, scoring_spec
    tag = scoring_spec(instrument)[1]
    return str(tag) if tag else research_symbol(instrument)[0]


def s1_1_windows(root: str, run_on: str):
    """(complete windows, book dates counted, legs left out with why). Points
    dated after `run_on` are not seen."""
    ws, n, out, _, _ = s1_1_book(root, run_on)
    return ws, n, out


def _window_gaps(gaps: Mapping[str, Sequence[str]], w) -> List[str]:
    """The leg-dates inside window `w` the book left out (CL-1337), as 'leg date' strings."""
    return [f"{sid} {d}" for d, sids in gaps.items() if w.start <= d <= w.end for sid in sids]


def _partial(measure: str, w, missing: Sequence[str], criterion: str, sources) -> Reading:
    """F53 / CL-1337 (2026-12-22, A1): a window whose book left out a leg-date is not the book's window, so it
    reads neither MET nor NOT_MET: the survivors are not the book (the dossier's fixture read +10% where the
    book lost 5%)."""
    return Reading(measure, UNMEASURED, "NO_RECORD", None, w.end, sources, criterion,
                   f"window {w.start}..{w.end}: the book left out {len(missing)} leg-date(s) whose "
                   f"comparator has no close, or only a stale one (R-CL1503-1) ({', '.join(list(missing)[:4])}), "
                   "so the survivors are not the "
                   "book and the window is not read (CL-1337)")


def s1_1_book(root: str, run_on: str):
    """(complete windows, book dates counted, legs left out with why, {date: [legs]} the book left out). A leg
    with no cached series leaves every one of its return dates out, so it is a gap too (CL-1337)."""
    from adaptive_apex.health import s42_instruments as S
    from adaptive_apex.testing.forward_exposure import bar_path, bar_returns
    from adaptive_apex.testing.forward_holds import voided
    state = []
    for r in _jsonl(os.path.join(root, T1_STATE_REL)):
        be = r.get("bar_equity")
        if isinstance(be, list):
            r = dict(r, bar_equity=[x for x in be if isinstance(x, (list, tuple))
                                    and len(x) == 2 and str(x[0])[:10] <= run_on[:10]])
        elif str(r.get("last_date", ""))[:10] > run_on[:10]:
            continue
        state.append(r)
    void = voided(root)
    consumed = consumed_index(root)
    legs, comps, out = {}, {}, []
    for reg in _jsonl(os.path.join(root, REGISTRY_REL)):
        sid = str(reg.get("strategy_id", ""))
        if not sid or sid in void or sid in legs:
            continue
        rets = bar_returns(state, sid)
        if not rets:
            continue
        syms = list(reg.get("instruments") or []) or [reg.get("instrument")]
        # the series T1 replays the leg on (F47 / CL-147's one reader), never the registry key
        series = [_closes(root, _scored_symbol(str(s)), run_on) for s in syms if s]
        if not series or any(c is None for c in series):
            out.append(f"{sid} (no cached series)")
            legs[sid], comps[sid] = rets, {}
            continue
        bdates = [d for d, _ in bar_path(state, sid)]
        comp = S.leg_comparator_returns(bdates, series)
        # F357 / CL-1503 (R-CL1503-1, PROVISIONAL): a comparator close dated on or before the leg's previous bar is
        # stale; the date left the comparator above, so book_gaps refuses the window, and the count is named here.
        stale = S.stale_comparator_dates(bdates, series)
        if stale:
            ds_ = sorted(stale)
            out.append(f"{sid} ({len(ds_)} leg-date(s) on a stale comparator close, R-CL1503-1: "
                       f"{', '.join(f'{d} carried {stale[d]}' for d in ds_[:4])})")
        # F18 / CL-1128, R-CL1112-1 (PROVISIONAL, ledger note 0766b79b): a bar the forward print
        # rule flags on the value the paper stage first consumed, unconfirmed by the 1h record,
        # leaves BOTH sides of the book with the leg's next date; the count is named.
        bad = _screened_bars(root, [_scored_symbol(str(x)) for x in syms if x], run_on, consumed)
        rets, comp, dropped = S.screen_leg(rets, comp, bad)
        if dropped:
            out.append(f"{sid} ({len(dropped)} leg-date(s) screened as a print, R-CL1112-1: "
                       f"{', '.join(dropped[:4])})")
        legs[sid] = rets
        comps[sid] = comp
    ser = S.book_series(legs, comps)
    return S.windows(ser), len(ser), out, S.book_gaps(legs, comps), ser


def _awaiting(measure: str, n: int, criterion: str, what: str) -> Reading:
    from adaptive_apex.health import s42_instruments as S
    return Reading(measure, UNMEASURED, "AWAITING_HORIZON", None, None,
                   (T1_STATE_REL,), criterion,
                   f"{what}{n} of {S.WINDOW} book dates after "
                   f"{S.WINDOW_START_AFTER} recorded")


def read_value_proposition(root: str, run_on: str, measure: str) -> Reading:
    from adaptive_apex.health import s42_instruments as S
    ws, n, left, gaps, ser = s1_1_book(root, run_on)
    # F53 hand #8 (2026-12-22, A10): the criterion a reading carries is the rule that read it, O5h when switched
    # on (RULED, addendum 1845 item 15) and the window rule only on the OFF branch.
    crit = _S11 if S.S11_GROUP_SEQUENTIAL else _S11_WINDOW
    if not ws:
        return _awaiting(measure, n, crit, "")
    w = ws[-1]
    note = f"; left out: {', '.join(left)}" if left else ""
    if S.S11_GROUP_SEQUENTIAL:
        # R-CL1159-1, RULED 2026-12-22 (addendum 1845 item 15): the cumulative rule is S1-1's verdict. It reads the
        # first min(complete windows, 12) x 63 periods; a gap anywhere in THOSE data refuses it as it refuses a
        # window (CL-1337), and a gap after look 12 cannot move a verdict already fixed at look 12.
        span = ser[:min(len(ser) // S.WINDOW, S.GS_LOOKS) * S.WINDOW]
        miss = [f"{sid} {d}" for d, sids in gaps.items() if span and span[0][0] <= d <= span[-1][0] for sid in sids]
        if miss:
            return _partial(measure, w, miss, crit, (T1_STATE_REL, REGISTRY_REL, "data/cache"))
        st, det = S.group_sequential(ser)
        return Reading(measure, st, MET if st == MET else ("FAILED" if st == NOT_MET else "AWAITING_HORIZON"),
                       "PAPER" if st != UNMEASURED else None, span[-1][0], (T1_STATE_REL, REGISTRY_REL, "data/cache"),
                       crit, f"{det}{note}; {_witness_note(root)}")
    if _window_gaps(gaps, w):
        return _partial(measure, w, _window_gaps(gaps, w), crit, (T1_STATE_REL, REGISTRY_REL, "data/cache"))
    detail = (f"window {w.start}..{w.end} ({w.n} periods): book {w.book_mean:+.5f}, "
              f"buy-and-hold {w.hold_mean:+.5f}, cash 0 a period; excess over "
              f"{w.better} {w.excess_mean:+.5f}, lower 95% {w.lower:+.5f}{note}; "
              f"{_witness_note(root)}")
    return Reading(measure, MET if w.met else NOT_MET, MET if w.met else "FAILED",
                   "PAPER", w.end, (T1_STATE_REL, REGISTRY_REL, "data/cache"),
                   crit, detail)


def s42_decisions(root: str, run_on: str):
    """His decisions in the three ruled classes, decided on or before
    `run_on`: rulings and capital from the register's ruled rows
    (`earned_authority.decisions_from_vault`; capital is HALT class 1 by its
    keyword, grade D), adoption from the release chain's adopt and rollback
    acts, each read with `earned_authority.answer_kind`."""
    from adaptive_apex.governance import earned_authority as EA
    from adaptive_apex.health import s42_instruments as S
    out = []
    for d in EA.decisions_from_vault():
        if d.day and d.day <= run_on[:10]:
            k = "capital" if 1 in EA.halt_classes_of(d.text) else "rulings"
            out.append(S.Decision(k, d.id, d.day, EA.answer_kind(d.his_words)))
    # F53 / CL-1157 (2026-12-22, A1): S1-5 counts HIS decisions, so one per authority, the first act that
    # stood on it (a re-adopt under ADD-1325 after an accidental rollback is not a second ruling), and an act
    # whose authority is FREE_TEXT ("a name is not an authority", adopt_authority) is no decision of his.
    from adaptive_apex.governance.adopt_authority import FREE_TEXT
    seen = set()
    for r in _jsonl(os.path.join(root, RELEASE_ACTS_REL)):
        if r.get("kind") in ("release_adopt", "release_rollback") and str(r.get("t", ""))[:10] <= run_on[:10]:
            ev = r.get("event") or {}
            auth = ev.get("authority") or {}
            tok = str(auth.get("token") or "")
            if not tok or auth.get("status") == FREE_TEXT or tok in seen:
                continue
            seen.add(tok)
            out.append(S.Decision("adoption", str(ev.get("release_id", "")), str(r["t"])[:10],
                                  EA.answer_kind(auth.get("quote") or "")))
    return out


def read_reliance(root: str, run_on: str, measure: str) -> Reading:
    from adaptive_apex.health import s42_instruments as S
    ws, n, _, gaps, _ = s1_1_book(root, run_on)
    if not ws:
        return _awaiting(measure, n, _S15, "activates once S1-1 has one window: ")
    if _window_gaps(gaps, ws[-1]):
        return _partial(measure, ws[-1], _window_gaps(gaps, ws[-1]), _S15, (T1_STATE_REL, RELEASE_ACTS_REL))
    rel = S.reliance(s42_decisions(root, run_on), S.read_asks(root, run_on), ws[-1])
    reason = rel.state if rel.state != UNMEASURED else "NO_RECORD"
    return Reading(measure, rel.state, "FAILED" if rel.state == NOT_MET else reason, None,
                   ws[-1].end, (RELEASE_ACTS_REL, S.ASKS_REL, "vault register"), _S15, rel.detail)


def read_continuation(root: str, run_on: str, measure: str) -> Reading:
    from adaptive_apex.health import s42_instruments as S
    ws, n, _, gaps, _ = s1_1_book(root, run_on)
    if not ws:
        return _awaiting(measure, n, _S16, "")
    w = ws[-1]
    if _window_gaps(gaps, w):
        return _partial(measure, w, _window_gaps(gaps, w), _S16, (T1_STATE_REL, T2_STATUS_REL))
    equity, why, eq_on = None, "no T2 status record", None
    # F357 / CL-1502: the dated equity record first, read INSIDE the window (testing/venue_equity_record); the
    # overwritten snapshot only when the record holds no row inside it, said by name below.
    from adaptive_apex.testing.venue_equity_record import RECORD_REL, window_equity
    rec_eq, rec_on, rec_why = window_equity(root, w.start, w.end)
    st = os.path.join(root, T2_STATUS_REL)
    if rec_on is not None:
        equity, why, eq_on = rec_eq, rec_why, rec_on
    elif os.path.exists(st):
        with open(st, encoding="utf-8") as fh:
            doc = json.load(fh)
        eq_on = str(doc.get("as_of", ""))[:10] or None
        if eq_on is None:
            why = "the T2 status is undated"
        elif eq_on <= run_on[:10]:
            equity, why = _venue_equity(doc)
        else:
            why = f"the T2 status is dated {eq_on}, after the run day"
    c = S.continuation(w, equity_gbp=equity, cost=S.cost_on(S.read_costs(root), w.end))
    if equity is None:
        c = S.Continuation(c.state, f"{c.detail} ({why})", c.improvement_low_gbp, c.cost_gbp)
    elif c.improvement_low_gbp is not None:
        # F53 / CL-1173 and CL-1122 (2026-12-22, A1): what the pound figure stands on, said beside it. The
        # equity is ONE snapshot (t2_status.json is overwritten each run), so a window is priced at the
        # capital of the snapshot's day, not the capital it held; and the excess is the unit-size paper
        # excess, so the pounds are a projection, never a P&L recorded at the deployed size.
        on = (f"equity read {eq_on} from the dated record, inside the window ({RECORD_REL})"
              if rec_on is not None else
              f"equity read {eq_on}, inside the window" if w.start <= eq_on <= w.end
              else f"equity read {eq_on}, NOT the window's own capital: {rec_why}")
        c = S.Continuation(c.state, f"{c.detail}; {on}; the pounds are the unit-size paper excess projected "
                                    "onto that equity, not a P&L at the deployed size (CL-1122)",
                           c.improvement_low_gbp, c.cost_gbp)
    reason = "FAILED" if c.state == NOT_MET else (MET if c.state == MET else "NO_RECORD")
    return Reading(measure, c.state, reason, "PAPER" if c.state != UNMEASURED else None,
                   w.end, (T1_STATE_REL, T2_STATUS_REL, RECORD_REL, S.COST_REL), _S16,
                   f"{c.detail}; {_witness_note(root)}")


def _venue_equity(doc: Mapping) -> Tuple[Optional[float], str]:
    """S1-6's venue equity: the sum over EVERY venue book in the T2 status, or None with the venues that carry
    no finite equity named. F53 / CL-1126 (2026-12-21, A1): the sum used to keep only the measured books, so an
    UNMEASURED IBKR book dropped out and an IBKR-only book was priced at Kraken's equity."""
    book = (doc.get("framework") or {}).get("book") or {}
    vals, missing = [], []
    for venue, v in sorted(book.items()):
        x = ((v or {}).get("reading") or {}).get("equity_gbp")
        if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x):
            vals.append(float(x))
        else:
            missing.append(str(venue))
    if not book:
        return None, "the T2 status carries no venue book"
    if missing:
        return None, f"venue book(s) {', '.join(missing)} carry no measured equity"
    return sum(vals), ""


def _witness_note(root: str) -> str:
    """F14 / CL-1217 V0, V2c (PROVISIONAL): the common-mode declaration a reading of S1-1's window carries,
    with the broker cross-checks the estate's `root` has recorded (`witness_cross`)."""
    from adaptive_apex.data_vendors.witnesses import book_declaration
    return book_declaration(root)


def read_prl_trail(root: str, run_on: str, measure: str) -> Reading:
    """§25: a run without a prediction registered before it is NOT
    ADMISSIBLE. R-F53-3 (provisional): MET when no resolved creation
    prediction lacks a prior registration AND every paper strategy past the
    g3 horizon carries a resolution row, at least one."""
    from adaptive_apex.testing.g3_resolution import HORIZON_PERIODS
    crit = ("R-F53-3 (provisional): 0 resolved creation predictions without a "
            "prior registration (§25), and every paper strategy past the "
            f"{HORIZON_PERIODS}-period g3 horizon resolved, at least one")
    preds = [r for r in _jsonl(os.path.join(root, PREDICTIONS_REL))
             if str(r.get("run_on", "")) <= run_on]
    resolved = [r for r in preds if r.get("kind") == "resolved"]
    sources = (PREDICTIONS_REL, TELEMETRY_REL, G3_RECORD_REL)
    if not resolved:
        return Reading(measure, UNMEASURED, "NO_RECORD", None, None, sources,
                       crit, "no resolved creation prediction on or before "
                       f"{run_on}")
    # CL-1277: only DATED rows date the reading (str(None) sorted above every date and read as 'None').
    as_of = max((str(r["run_on"]) for r in preds if r.get("run_on")), default=None)
    inadmissible = [r for r in resolved if r.get("registered_before_run") is not True]
    if inadmissible:
        return Reading(measure, NOT_MET, "FAILED", "REPLAY", as_of, sources,
                       crit, f"{len(inadmissible)} of {len(resolved)} resolved "
                       "creation predictions carry no prior registration — "
                       "inadmissible under §25")
    # The paper half: `g3_resolution.step`'s own reduction — DISTINCT
    # period_end dates per strategy, never a row count.
    ends: Dict[str, set] = {}
    for r in _jsonl(os.path.join(root, TELEMETRY_REL)):
        if r.get("shape") == "period" and str(r.get("period_end", "")) <= run_on:
            ends.setdefault(str(r.get("strategy_id")), set()).add(str(r.get("period_end")))
    # Only a strategy whose pass row the g3 ledger REGISTERS can be due: a
    # hand-admitted baseline has no pass row, and (F127 / CL-495) a
    # hold-premium pass has a row but no `g3`. Counting either as due would
    # manufacture a permanent NOT_MET. The predicate is the ledger's own
    # (`g3_resolution.registers`), never a second copy of it; what it leaves
    # out with paper periods is named in the reading.
    from adaptive_apex.testing.g3_resolution import registers
    pass_rows = [r for r in _jsonl(os.path.join(root, PASSES_REL))
                 if r.get("strategy_id") and str(r.get("run_on", "")) <= run_on]
    predicted = {str(r.get("strategy_id")) for r in pass_rows if registers(r)}
    left_out: Dict[str, str] = {}
    for r in pass_rows:
        sid = str(r.get("strategy_id"))
        if sid not in predicted and sid in ends:
            left_out[sid] = str(r.get("route") or "route unrecorded")
    counts = {k: len(v) for k, v in ends.items() if k in predicted}
    due = sorted(k for k, n in counts.items() if n >= HORIZON_PERIODS)
    replay_note = (f"replay half admissible: {len(resolved)} resolved, every one "
                   "registered before its run")
    if left_out:
        by_route: Dict[str, int] = {}
        for rt in left_out.values():
            by_route[rt] = by_route.get(rt, 0) + 1
        replay_note += (f"; {len(left_out)} paper strategies with a pass row carry "
                        "no registrable g3 prediction and are never counted as due ("
                        + ", ".join(f"{k} {n}" for k, n in sorted(by_route.items()))
                        + ")")
    if not due:
        lead = max(counts.items(), key=lambda kv: (kv[1], kv[0])) if counts else None
        dist = (f"furthest paper strategy {lead[0]} at {lead[1]} of "
                f"{HORIZON_PERIODS} periods") if lead else "no paper periods yet"
        return Reading(measure, UNMEASURED, "AWAITING_HORIZON", "REPLAY", as_of,
                       sources, crit, f"{replay_note}; paper half awaits its "
                       f"first g3 horizon — {dist}")
    # F53 / CL-1347 (2026-12-22, A1): a resolution counts only when it is DATED on or before run_on; an
    # undated row is not evidence known at the scoring date ('' sorted below every date and counted).
    g3_rows = _jsonl(os.path.join(root, G3_RECORD_REL))
    resolved_ids = {str(r.get("prediction_id")) for r in g3_rows
                    if _day(r.get("resolved_at")) is not None and str(r["resolved_at"])[:10] <= run_on[:10]}
    undated = sorted({str(r.get("prediction_id")) for r in g3_rows if _day(r.get("resolved_at")) is None})
    if undated:
        replay_note += (f"; {len(undated)} g3 resolution row(s) carry no resolved_at and are not counted "
                        f"({', '.join(undated[:4])})")
    missing = [s for s in due if s not in resolved_ids]
    if missing:
        return Reading(measure, NOT_MET, "FAILED", "PAPER", as_of, sources, crit,
                       f"{replay_note}; {len(missing)} of {len(due)} paper "
                       f"strategies past the horizon carry no resolution: "
                       f"{', '.join(missing[:6])}")
    return Reading(measure, MET, "MET", "PAPER", as_of, sources, crit,
                   f"{replay_note}; all {len(due)} paper strategies past the "
                   "horizon resolved")


def tr3_floor() -> int:
    """T-R3's fill floor, the one `promotion_judge.shortfall_ci_gate`
    applies (*"n < 30"*). Pinned by a test that runs the gate either side of
    it, so this cannot drift from the gate."""
    return 30


def _admissible_for_repeatable(pass_row: Optional[dict]) -> Optional[str]:
    """R-F53-3 (b): None when this member counts toward measure 3, else why
    not. A member counts only when the creation HUNT found it: a creation pass
    row whose route is not a nomination (`creation_route.NOMINATION_ROUTES`)
    and which carries a g3 prediction (`g3_resolution.registers`, the one owner
    of that predicate)."""
    from adaptive_apex.research.creation_route import NOMINATION_ROUTES
    from adaptive_apex.testing.g3_resolution import registers
    if pass_row is None:
        return "no creation pass"
    route = str(pass_row.get("route") or "")
    if route in NOMINATION_ROUTES:
        return route
    if not registers(pass_row):
        return "no g3 prediction"
    return None


def read_repeatable_paper(root: str, run_on: str, measure: str) -> Reading:
    """A family+venue pool at or above T-R3's floor (pooled per T-R12) holding
    a strategy promoted past T1 by the full gate (T-R7). Below the floor the
    gate cannot evaluate — UNMEASURED.

    ~~R-F53-3 (provisional)~~ *(struck 2026-11-16, F128 / CL-694, session A4:)*
    **R-F53-3 (b), RULED by Hussain 2026-11-16** (ledger note "R-F53-3 RULED
    (b)"): *"buy and hold shouldnt count as 30 strategy threshold was for
    system finding edge through our gates and testings 30 times"*. Only members
    the creation hunt found count (`_admissible_for_repeatable`). A pool that
    holds any excluded member is re-counted from its admissible members' own
    fills, because T2's `pooled_n` includes the excluded members' fills. Built
    with CL-694, which prices the 32 hold-route strategies and so would have
    carried the buy_and_hold pool past the floor on no tested returns."""
    floor = tr3_floor()
    crit = (f"R-F53-3 (b), RULED 2026-11-16: a family+venue pool with pooled "
            f"paper n >= {floor} (T-R3, pooled per T-R12) holding a strategy "
            "promoted past T1 by the full gate (T-R7), counting only members "
            "the creation hunt found (a non-nomination creation pass carrying "
            "a g3 prediction)")
    path = os.path.join(root, T2_STATUS_REL)
    if not os.path.exists(path):
        return Reading(measure, UNMEASURED, "NO_RECORD", None, None,
                       (T2_STATUS_REL,), crit, "no T2 status record")
    with open(path, encoding="utf-8") as fh:
        t2 = json.load(fh)
    as_of = str(t2.get("as_of", ""))
    if not as_of or as_of > run_on:
        return Reading(measure, UNMEASURED, "POSTDATES_RUN", None, as_of or None,
                       (T2_STATUS_REL, PASSES_REL), crit, f"the T2 status is a "
                       f"snapshot dated {as_of or 'undated'}; it cannot say what "
                       f"was true on {run_on}")
    pass_of: Dict[str, dict] = {}
    for r in _jsonl(os.path.join(root, PASSES_REL)):
        if r.get("strategy_id") and str(r.get("run_on", "")) <= run_on:
            pass_of[str(r["strategy_id"])] = r
    pooled: Dict[str, int] = {}
    own: Dict[str, int] = {}
    own_best: Tuple[int, str] = (0, "")
    mixed: set = set()
    promoted: Dict[str, List[str]] = {}
    excluded: Dict[str, int] = {}
    for sid, s in (t2.get("status") or {}).items():
        pool = s.get("pool") or {}
        key = "|".join(map(str, pool.get("pool_key") or [])) or f"(own) {sid}"
        why = _admissible_for_repeatable(pass_of.get(str(sid)))
        if why is not None:
            excluded[why] = excluded.get(why, 0) + 1
            mixed.add(key)
            continue
        n = int(pool.get("pooled_n") or s.get("n_fills") or 0)
        pooled[key] = max(pooled.get(key, 0), n)
        own[key] = own.get(key, 0) + int(s.get("n_fills") or 0)
        own_best = max(own_best, (int(s.get("n_fills") or 0), str(sid)))
        if s.get("state") in PROMOTED_STATES:
            promoted.setdefault(key, []).append(sid)
    pools = {k: (own[k] if k in mixed else n) for k, n in pooled.items()}
    left_out = (f"; {sum(excluded.values())} excluded by R-F53-3 (b) ("
                + ", ".join(f"{k}: {v}" for k, v in sorted(excluded.items()))
                + ")") if excluded else ""
    sources = (T2_STATUS_REL, PASSES_REL)
    if not pools:
        return Reading(measure, UNMEASURED, "BELOW_FLOOR" if excluded else "NO_RECORD",
                       "PAPER", as_of, sources, crit,
                       "no counted strategy in the paper book" + left_out)
    at_floor = sorted(k for k, n in pools.items() if n >= floor)
    lead = max(pools.items(), key=lambda kv: (kv[1], kv[0]))
    # F53 / CL-1125, R-CL1125-1 (PROVISIONAL, research/R-F53-7-stage1-asks.md §3.2): promotion past T1 is the T2
    # gate's, whose condition (c) applies containment.FLOOR_N to the strategy's OWN fills, so the binding
    # distance is the leading strategy's own count, said beside the pooled one; no criterion moves.
    from adaptive_apex.testing.containment import FLOOR_N
    binding = (f"; binding: T2 condition (c) needs {FLOOR_N} of a strategy's own fills, highest own n "
               f"{own_best[0]} of {FLOOR_N}" + (f" ({own_best[1]})" if own_best[1] else "")
               + " (R-CL1125-1, PROVISIONAL)")
    left_out = binding + left_out
    if not at_floor:
        return Reading(measure, UNMEASURED, "BELOW_FLOOR", "PAPER", as_of,
                       sources, crit, f"largest pooled paper n is "
                       f"{lead[1]} of {floor} ({lead[0]}"
                       + (", re-counted from its counted members' own fills"
                          if lead[0] in mixed else "")
                       + f"); below the floor the gate cannot evaluate{left_out}")
    won = sorted(k for k in at_floor if promoted.get(k))
    if won:
        return Reading(measure, MET, "MET", "PAPER", as_of, sources,
                       crit, f"pool {won[0]} at n {pools[won[0]]} holds "
                       f"{', '.join(promoted[won[0]])} past T1{left_out}")
    return Reading(measure, NOT_MET, "FAILED", "PAPER", as_of, sources,
                   crit, f"{len(at_floor)} pool(s) at the floor "
                   f"({', '.join(at_floor[:4])}) and no strategy in them passed "
                   f"the full gate{left_out}")


_GATE_DATE = re.compile(r"m14_gate_run_(\d{4}-\d{2}-\d{2})\.json$")


def read_stage1_gate(root: str, run_on: str, measure: str) -> Reading:
    """M14's definition of done IS the §46 gate verdict, on a ground-truth
    set of >= 300 labelled positives. Ratified plan, not this build's.

    Reads the gate's VERDICT and its stated reasons, and computes and cites
    no figure of its own: §46.7 forbids any point estimate being cited as
    partial evidence (addendum 41), and `tests/test_46_7_not_satisfiable.py`
    refuses any callable named for one. This was first named for the measure
    and that sentinel read it — correctly by its rule — as such a callable."""
    crit = ("M14 (vault 05-build/milestone-plan.md): the §46 gate scorer's "
            "verdict passed, against a >= 300-labelled-positive ground truth")
    runs = []
    # CL-747: a hand run (artifacts/gate) and a scheduled one (data/gate) are
    # the same script's output, seeded; the newest date wins, and on a tie
    # `max` takes the larger path (data/gate), the same run's twin.
    for g in (GATE_RUN_GLOB, GATE_REFRESH_GLOB):
        for p in glob.glob(os.path.join(root, g)):
            m = _GATE_DATE.search(p.replace("\\", "/"))
            if m and m.group(1) <= run_on:
                runs.append((m.group(1), p))
    if not runs:
        return Reading(measure, UNMEASURED, "NO_RECORD", None, None,
                       (GATE_RUN_GLOB, GATE_REFRESH_GLOB), crit,
                       f"no gate run on or before {run_on}")
    as_of, path = max(runs)
    rel = os.path.relpath(path, root).replace("\\", "/")
    with open(path, encoding="utf-8") as fh:
        gate = (json.load(fh).get("gate") or {})
    # F311 / CL-1360 (2026-12-24, A1): ARCH-06 section 39 T10, Fix 4 section 4.2 - a stored run that
    # states a raw count without its effective count and basis is INVALID, not a verdict: it raises,
    # and `score` turns that into READER_ERROR with an integrity line naming this file. Never MET.
    from adaptive_apex.governance.effective_sample import require_effective_sample
    from adaptive_apex.scenarios.gate_artifact import GATE_BASIS_KEYS
    require_effective_sample(gate, where=rel, basis_keys=GATE_BASIS_KEYS)
    if gate.get("passed") is not True:
        reasons = "; ".join(str(x) for x in (gate.get("reasons") or [])) or "no reason recorded"
        return Reading(measure, NOT_MET, "FAILED", "SIMULATION", as_of, (rel,),
                       crit, f"gate run {as_of} did not pass: {reasons}")
    if GROUND_TRUTH_INSTRUMENT is None:
        # R-CL1123-1 (PROVISIONAL, research/R-F53-7-stage1-asks.md §3.1): §46.7's own words, not "no store".
        return Reading(measure, UNMEASURED, "NO_INSTRUMENT", "SIMULATION",
                       as_of, (rel,), crit, f"gate run {as_of} passed; §46.7 is NOT "
                       "SATISFIABLE by the registered breadth-thrust detector (no universe "
                       "reaches 300 effective positives: scripts/size_ground_truth_operating_point.py), "
                       "a finding about the detector; M14 needs a detector that can reach the floor")
    return Reading(measure, MET, "MET", "SIMULATION", as_of, (rel,), crit,
                   f"gate run {as_of} passed")


#: Rule A's floor, RULED (ledger note 03c8f3b0): 5 is the smallest number of
#: occasions at which a one-sided sign test can reach 0.05 (0.5**5 = 0.031).
RULE_A_MIN_OCCASIONS = 5

WIN, LOSS, TIE = "win", "loss", "tie"


def sign_test_p(losses: int, wins: int) -> float:
    """One-sided exact sign test: P(X >= losses), X ~ Bin(losses + wins, 1/2).
    Ties are dropped before it, as the test requires."""
    from math import comb
    n = losses + wins
    if n == 0:
        return 1.0
    return sum(comb(n, k) for k in range(losses, n + 1)) / 2.0 ** n


def regime_claim(raised: Mapping, resolved: Mapping) -> Tuple[Optional[str], str]:
    """Rule A on a REGIME proposal: its own claim is that the proposed
    `vol_quantile` brings the tail share nearer the declared share than the
    current value does, on the SAME labelled bars after its last input
    (`regime_proposals._score` scores both heads on exactly those bars). The
    target is the declared share — `restoring_quantile`'s own target. Returns
    (WIN | LOSS | TIE, why) or (None, why) when the claim was not scored."""
    sc = resolved.get("scores") or {}
    nc, ia = sc.get("no_change") or {}, sc.get("if_applied") or {}
    if nc.get("actual_share") is None or ia.get("actual_share") is None:
        return None, "a head was not scored (INCONCLUSIVE)"
    try:
        target = float(raised["declared_share"])
    except (KeyError, TypeError, ValueError):
        return None, "the raised row carries no declared share"
    gain = abs(float(nc["actual_share"]) - target) - abs(float(ia["actual_share"]) - target)
    if gain > 1e-12:
        return WIN, ""
    if gain < -1e-12:
        return LOSS, ""
    return TIE, ""


def universe_claim(raised: Mapping, resolved: Mapping) -> Tuple[Optional[str], str]:
    """Rule A on a UNIVERSE proposal: its own claim is `if_applied` — passes
    at or above the no-change median floor once applied. It counts only when
    it CAN fail: a floor of 0 cannot (Rule A names it), and an unapplied
    proposal is UNRESOLVABLE (`shadow_proposals`' own class)."""
    ia = ((resolved.get("scores") or {}).get("if_applied")) or {}
    floor = ia.get("passes_floor",
                   ((raised.get("forecasts") or {}).get("if_applied") or {}).get("passes_floor"))
    if ia.get("class") not in ("AS_EXPECTED", "WORSE"):
        return None, f"claim {ia.get('class') or 'unscored'}"
    if not floor or int(floor) <= 0:
        return None, "passes_floor 0 cannot fail"
    return (WIN if ia["class"] == "AS_EXPECTED" else LOSS), ""


def _class_ticks(cls_index: int):
    """Each class's own calendar tick, from the module that owns it."""
    if cls_index == 0:
        from adaptive_apex.research.regime_proposals import tick_of
    else:
        from adaptive_apex.research.shadow_proposals import tick_of
    return tick_of


def class_countable() -> tuple:
    """Each D7 Stage-1 class's rule for "can this due proposal's claim count,
    whatever its outcome?", in `D7_STAGE1_CLASSES` order (F53 / CL-825).
    Regime: None, as both heads are scored whatever a human does. Universe:
    `shadow_proposals.claim_can_count`, the resolver's own applied-in-time
    test."""
    from adaptive_apex.research.shadow_proposals import claim_can_count
    return (None, claim_can_count)


def rule_a_class(rows: Sequence[Mapping], run_on: str, *,
                 claim: Callable[[Mapping, Mapping], Tuple[Optional[str], str]],
                 tick_of: Callable[[str], int],
                 alpha: Optional[float] = None,
                 countable: Optional[Callable[[Mapping, Sequence[Mapping]], bool]] = None
                 ) -> dict:
    """Rule A on ONE D7 class's record, as of `run_on`. Pure.

    Returns {"state", "reason", "as_of", "detail"} — state MET / NOT_MET /
    UNMEASURED with a REASONS class. The ruled clauses, each in order:
    every proposal past its horizon resolved; only a claim that can fail
    counts; one sweep date is one occasion (the mean of its outcomes, by
    sign); at least RULE_A_MIN_OCCASIONS; NOT_MET when the proposals lose to
    the current value significantly often at KC4_SIGNIFICANCE_LEVEL.
    Freshness is read by the caller on the class's own `as_of`.

    *Dated addition, 2026-11-17 (F32 / R-CL733-1, RULED S4 by Hussain,
    ledger 0ba0a135; session A4):* "every proposal past its horizon
    resolved" is BOUNDED. A due proposal still unresolved once `run_on`'s
    tick reaches `horizon_tick + horizon_bars` (its own window length past
    its horizon) is STOPPED: its series never covered the window (the vendor
    stopped, or the instrument left the universe). Before this, one stopped
    proposal held the class at AWAITING_HORIZON for ever. Read in order:
    NOT_MET on the OBSERVED proposals alone; AWAITING_HORIZON while any due
    proposal is still inside its bound; BELOW_FLOOR on observed occasions
    only; MET only if Rule A still holds with every stopped proposal counted
    a LOSS in its own sweep date's occasion; otherwise UNMEASURED
    `STOPPED_SERIES`, naming them. "Stopped" is a reading, never a written
    resolution: a proposal that later resolves counts on its real outcome. A
    raised row without `horizon_bars` is never bounded (fail closed: it
    waits, as before). Stated limit, carried with the ruling: under a steady
    flow at a 10% stop rate this reads UNMEASURED in about 78% of fair worlds
    (research/R-CL733-1-defer-four-step.md, results 7d45fd94).

    *Dated addition, 2026-12-02 (F53 / CL-825, built PROVISIONAL on
    R-CL825-2, RULED by Hussain, "yes", ledger addendum 1540; session A12):*
    any open due proposal used to hold the class at AWAITING_HORIZON, about
    78% of fair worlds under a steady flow and 3 of 16 nights on the stores.
    Now, after NOT_MET on the observed alone: a due proposal whose claim
    cannot count whatever its outcome (`countable`, the class's own rule,
    False) is not waited on and is NAMED; BELOW_FLOOR is read before the
    wait (the floor counts observed occasions only); MET only if Rule A still
    holds with EVERY remaining due open proposal, in-wait and stopped, counted
    a LOSS in its own sweep date's occasion (S4 extended); otherwise
    UNMEASURED, AWAITING_HORIZON while an in-wait one could tip it, else
    STOPPED_SERIES. `countable` None excludes nothing. Gate:
    scripts/mc_cl825_rule_a_open_proposals.py (re-registration bc67dec3,
    results 8ba53c0d: no MET contradicted by the complete record at its
    date). Stated limit, carried with the build: in worse worlds about three
    in five of ANY early MET, before this change too, is overturned once the
    whole record is in; this reader adds 1.1 to 2.4 points to that, per MET
    (research/R-F53-CL825-CL828-rule-a-reader-and-gate.md section 8, X2)."""
    if alpha is None:
        from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
        alpha = KC4_SIGNIFICANCE_LEVEL
    rows = [r for r in rows if str(r.get("run_on", "")) <= run_on]
    if not rows:
        return {"state": UNMEASURED, "reason": "NO_RECORD", "as_of": None,
                "detail": f"no record on or before {run_on}"}
    as_of = max(str(r.get("run_on")) for r in rows)
    raised = {r["proposal_id"]: r for r in rows
              if r.get("kind") == "raised" and r.get("proposal_id")}
    resolved = {r["proposal_id"]: r for r in rows
                if r.get("kind") == "resolved" and r.get("proposal_id")}
    if not raised:
        n = sum(1 for r in rows if r.get("kind") == "considered")
        return {"state": UNMEASURED, "reason": "NO_OCCASION", "as_of": as_of,
                "detail": f"0 raised in {n} sweeps considered"}
    now = tick_of(run_on)
    due_open = sorted(pid for pid, r in raised.items()
                      if pid not in resolved and int(r.get("horizon_tick") or 0) <= now)
    occasions: Dict[str, List[float]] = {}
    uncounted: Dict[str, int] = {}
    for pid, res in resolved.items():
        if pid not in raised:
            continue
        out, why = claim(raised[pid], res)
        if out is None:
            uncounted[why] = uncounted.get(why, 0) + 1
            continue
        day = str(raised[pid].get("run_on", ""))[:10]
        occasions.setdefault(day, []).append({WIN: 1.0, LOSS: -1.0, TIE: 0.0}[out])
    signs = [sum(v) / len(v) for v in occasions.values()]
    wins = sum(1 for s in signs if s > 0)
    losses = sum(1 for s in signs if s < 0)
    p = sign_test_p(losses, wins)
    tally = (f"{len(raised)} raised, {len(resolved)} resolved; {len(signs)} "
             f"occasion(s) counted ({wins} won, {losses} lost against the "
             f"current value)"
             + ("; not counted: " + ", ".join(f"{k} {v}" for k, v in sorted(uncounted.items()))
                if uncounted else ""))
    if len(signs) >= RULE_A_MIN_OCCASIONS and p < alpha:
        return {"state": NOT_MET, "reason": "FAILED", "as_of": as_of,
                "detail": f"{tally}; worse than the current value, sign test "
                          f"p {p:.4f} < {alpha}"}
    # CL-825 (R-CL825-2, RULED; built PROVISIONAL): a due proposal whose claim
    # cannot count whatever its outcome is not waited on, and is named.
    excluded: List[str] = []
    if countable is not None:
        excluded = [pid for pid in due_open if not countable(raised[pid], rows)]
        due_open = [pid for pid in due_open if pid not in excluded]
    not_waited = (f"; {len(excluded)} due whose claim cannot count whatever its "
                  f"outcome (not applied by hand by its horizon), so not waited "
                  f"on: {', '.join(excluded[:4])}" if excluded else "")
    # S4 (R-CL733-1): a due proposal unresolved H past its horizon is stopped.
    stopped = [pid for pid in due_open
               if int(raised[pid].get("horizon_bars") or 0) > 0
               and now >= int(raised[pid]["horizon_tick"]) + int(raised[pid]["horizon_bars"])]
    waiting = [pid for pid in due_open if pid not in stopped]
    # CL-825: the floor is read before the wait. It counts observed occasions
    # only, so no outcome of an open proposal can lift a class past it.
    if len(signs) < RULE_A_MIN_OCCASIONS:
        return {"state": UNMEASURED, "reason": "BELOW_FLOOR", "as_of": as_of,
                "detail": f"{tally}; {len(signs)} of {RULE_A_MIN_OCCASIONS} occasions"
                          + (f" (not counting {len(due_open)} due and open: "
                             f"{', '.join(due_open[:4])}"
                             + (f", of which {len(stopped)} stopped" if stopped else "")
                             + ")" if due_open else "") + not_waited}
    if not due_open:
        return {"state": MET, "reason": "MET", "as_of": as_of,
                "detail": f"{tally}; not significantly worse (sign test p {p:.4f})"
                          + not_waited}
    # S4 extended by CL-825: MET only if Rule A still holds with EVERY due open
    # proposal, in-wait and stopped, counted a LOSS in its own sweep date's
    # occasion; otherwise withheld, naming what could tip it.
    worst: Dict[str, List[float]] = {k: list(v) for k, v in occasions.items()}
    for pid in due_open:
        worst.setdefault(str(raised[pid].get("run_on", ""))[:10], []).append(-1.0)
    w_signs = [sum(v) / len(v) for v in worst.values()]
    w_wins = sum(1 for s in w_signs if s > 0)
    w_losses = sum(1 for s in w_signs if s < 0)
    w_p = sign_test_p(w_losses, w_wins)
    named = ((f"{len(waiting)} past the horizon and not resolved: "
              f"{', '.join(waiting[:4])}" if waiting else "")
             + ("; " if waiting and stopped else "")
             + (f"{len(stopped)} stopped (unresolved {', '.join(stopped[:4])} at "
                f"least their window length past the horizon)" if stopped else "")
             + f"; worst case {w_wins} won, {w_losses} lost, sign test p {w_p:.4f} "
               f"(each open one counted a LOSS)")
    if w_p < alpha:
        return {"state": UNMEASURED,
                "reason": "AWAITING_HORIZON" if waiting else "STOPPED_SERIES",
                "as_of": as_of,
                "detail": f"{tally}; {named} < {alpha}: the open proposals could "
                          f"tip Rule A, so MET is withheld" + not_waited}
    return {"state": MET, "reason": "MET", "as_of": as_of,
            "detail": f"{tally}; not significantly worse (sign test p {p:.4f}); "
                      f"{named}, still not significantly worse" + not_waited}

def read_adaptation_record(root: str, run_on: str, measure: str) -> Reading:
    """~~R-F53-3 (provisional): at least one SCORED proposal in each of D7
    §4's two Stage-1 classes.~~ *(struck 2026-11-17, F53 / CL-740, session
    A10:)* **Rule A, RULED by Hussain 2026-11-16** (ledger note 03c8f3b0,
    "yes but we need to make s1-7 scorable as well"). The struck reader
    counted the NO-CHANGE head's `n_scored`, not the proposal's own claim, had
    no NOT_MET path, and took `as_of` across both classes. Now each class is
    read by `rule_a_class` on its own claim (`regime_claim`,
    `universe_claim`), with its own freshness on the shelf life. Stated limit,
    carried with the ruling: Rule A proves the loop HONEST, not skilled; Rule B
    (a sign test of a win rate above one half) is registered for G6-4."""
    from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
    crit = ("Rule A, RULED 2026-11-16 (ledger 03c8f3b0), in each of D7 §4's "
            "Stage-1 classes (" + "; ".join(D7_STAGE1_CLASSES) + "): only a "
            "proposal's own claim that can fail counts, scored on bars after "
            "its last input against the current value on the same target; "
            "every proposal past its horizon resolved; each class fresh within "
            f"{SHELF_LIFE_DAYS} days; one sweep date is one occasion; at least "
            f"{RULE_A_MIN_OCCASIONS} occasions per class; NOT_MET when "
            "significantly worse than the current value (one-sided sign test "
            f"at {KC4_SIGNIFICANCE_LEVEL})")
    claims = (regime_claim, universe_claim)
    countables = class_countable()
    parts: List[str] = []
    states: List[Tuple[str, str]] = []
    dates: List[str] = []
    sources: List[str] = []
    for i, cls in enumerate(D7_STAGE1_CLASSES):
        rel = proposal_generators().get(cls)
        if rel is None:
            parts.append(f"'{cls}': no proposal generator")
            states.append((UNMEASURED, "NO_INSTRUMENT"))
            continue
        sources.append(rel)
        got = rule_a_class(_jsonl(os.path.join(root, rel)), run_on,
                           claim=claims[i], tick_of=_class_ticks(i),
                           countable=countables[i])
        if got["as_of"] and _age_days(got["as_of"], run_on) > SHELF_LIFE_DAYS:
            got = {"state": UNMEASURED, "reason": "STALE", "as_of": got["as_of"],
                   "detail": f"newest row {got['as_of']} is past the "
                             f"{SHELF_LIFE_DAYS}-day shelf life (was: "
                             f"{got['state']}: {got['detail']})"}
        if got["as_of"]:
            dates.append(got["as_of"])
        parts.append(f"'{cls}': {got['state'] if got['state'] != UNMEASURED else got['reason']}"
                     f" — {got['detail']}")
        states.append((got["state"], got["reason"]))
    # The binding date is the OLDEST class's: the reading is no fresher than
    # its stalest half (the struck reader took the newest, across both).
    as_of = min(dates, default=None)
    sources_t = tuple(dict.fromkeys(sources))
    text = "; ".join(parts)
    if any(s == NOT_MET for s, _ in states):
        return Reading(measure, NOT_MET, "FAILED", "SHADOW", as_of, sources_t, crit, text)
    if all(s == MET for s, _ in states):
        return Reading(measure, MET, "MET", "SHADOW", as_of, sources_t, crit, text)
    order = ("NO_INSTRUMENT", "NO_RECORD", "STALE", "NO_OCCASION",
             "STOPPED_SERIES", "AWAITING_HORIZON", "BELOW_FLOOR")
    reason = min((r for s, r in states if s == UNMEASURED), key=order.index)
    # A class-level STALE is already in the reading; the whole-reading shelf
    # check in `_stale` passes UNMEASURED through untouched.
    return Reading(measure, UNMEASURED, reason, "SHADOW", as_of, sources_t, crit, text)


Reader = Callable[[str, str, str], Reading]

#: Measure key (its text up to the first " (", lower-cased) -> reader. The key
#: is the contract's own words: a measure re-worded by the governance route
#: reads NO_INSTRUMENT and the receipt goes AMBER until a reader is mapped.
READERS: Dict[str, Reader] = {
    "principal value proposition supported": read_value_proposition,
    "complete evidence and prl trail": read_prl_trail,
    "repeatable paper outcome": read_repeatable_paper,
    "precision and value-weighted recall gates passed": read_stage1_gate,
    "user reliance or adoption signal": read_reliance,
    "continuation economics credible": read_continuation,
    # First keyed as "scored adaptation-proposal record" — this scorer's own
    # integrity audit read it AMBER on the first live run (no reader for the
    # contract's wording, an orphan reader beside it). Kept as a note: it is
    # the drift the audit exists to catch, caught on its author.
    "scored adaptation-proposal record for the testable classes": read_adaptation_record,
}

#: Each fragment of the negative clause -> where it is enforced. A fragment
#: the contract carries that no entry matches is an integrity finding.
CLAUSE_ENFORCEMENT: Dict[str, str] = {
    "simulation/replay evidence alone": "milestone mode rule: COMPLETE needs a MET on PAPER or better",
    "recall gates waived": "measure 4's reader admits only a gate run whose verdict passed; no waiver path exists",
    # ~~"measures 1, 5 and 6 read NO_INSTRUMENT until the §42 instrument exists"~~ (CL-746, 2026-11-17)
    "baseline comparison": "measure 1 is MET only on a lower 95% bound above 0 against cash and "
                           "equal-weight buy-and-hold; 5 and 6 activate only on measure 1's window (CL-746)",
    "adaptation record missing": "measure 7 requires Rule A met in each D7 Stage-1 class (CL-740)",
}


def criteria_fingerprint(readers: Optional[Dict[str, Reader]] = None) -> str:
    """16 hex of sha256 over every reader's own criterion text (CL-745).

    Each reader is run on an EMPTY directory, where every one returns its
    criterion with an absence reading, so the hash depends on the criteria
    alone and never on a store. A changed criterion moves it."""
    import hashlib
    import tempfile
    readers = READERS if readers is None else readers
    with tempfile.TemporaryDirectory() as empty:
        crits = {k: fn(empty, "2000-01-01", k).criterion
                 for k, fn in sorted(readers.items())}
    blob = json.dumps(crits, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def measure_key(text: str) -> str:
    return text.split(" (", 1)[0].strip().lower()


def current_milestone(versions: Sequence[dict],
                      run_on: Optional[str] = None) -> Tuple[int, Optional[dict]]:
    """The newest RATIFIED contract version and its current milestone: the
    stage-scoped milestone line not marked completed.

    F53 / CL-1276 (2026-12-21, A1): with `run_on`, only a version dated on or before it is in force, so a
    re-score of a past date reads the contract as it stood then, not today's."""
    for v in reversed(list(versions)):
        if not v.get("ratified_by") or v.get("provisional") is True:
            continue
        if run_on is not None and str(v.get("version_date", ""))[:10] > run_on[:10]:
            continue
        for line in v.get("lines", []):
            if (str(line.get("line_id", "")).startswith("M")
                    and line.get("scope") == "stage"
                    and line.get("completed") is not True):
                return int(v.get("version", 0)), line
        return int(v.get("version", 0)), None
    return 0, None


def score(root: str, run_on: str,
          readers: Optional[Dict[str, Reader]] = None) -> MilestoneScore:
    readers = READERS if readers is None else readers
    path = os.path.join(root, CONTRACT_REL)
    with open(path, encoding="utf-8") as fh:
        versions = json.load(fh)
    version, line = current_milestone(versions, run_on)
    _SKIPPED.clear()
    if line is None:
        return MilestoneScore(run_on, "(none)", version, (),
                              ("no ratified contract version names a current "
                               "stage milestone",))
    integrity: List[str] = []
    readings: List[Reading] = []
    seen = set()
    for text in line.get("done_measures") or []:
        key = measure_key(text)
        seen.add(key)
        fn = readers.get(key)
        if fn is None:
            integrity.append(f"no reader for measure '{text}'")
            readings.append(_no_instrument(text, "this scorer has no reader for "
                                           "the measure's current wording", "—"))
            continue
        try:
            r = fn(root, run_on, text)
        except Exception as exc:  # a broken reader is a reading, not a crash
            integrity.append(f"reader for '{key}' raised {type(exc).__name__}")
            r = Reading(text, UNMEASURED, "READER_ERROR", None, None, (), "—",
                        f"reader raised {type(exc).__name__}: {exc}")
        if r.as_of is not None and _day(r.as_of) is None:
            integrity.append(f"reader for '{key}' gave as_of {r.as_of!r}, not a date (CL-1277)")
        readings.append(_stale(r, run_on))
    for path, n in sorted(_SKIPPED.items()):
        integrity.append(f"{n} unparsable row(s) skipped in {os.path.relpath(path, root)} (CL-1275)")
    _SKIPPED.clear()
    for key in sorted(set(readers) - seen):
        integrity.append(f"reader '{key}' has no measure in contract v{version}")
    if readers is READERS:
        fp = criteria_fingerprint()
        if CRITERIA_FINGERPRINTS.get(CRITERIA_VERSION) != fp:
            integrity.append(
                f"criteria changed without a version: fingerprint {fp} is not "
                f"the one criteria v{CRITERIA_VERSION} was landed with "
                f"({CRITERIA_FINGERPRINTS.get(CRITERIA_VERSION)}); bump "
                "CRITERIA_VERSION and pin the new fingerprint (CL-745)")
    clause = str(line.get("negative_clause", ""))
    frags = [f.strip() for f in re.split(r",\s*not\s+|:\s*not\s+", clause)[1:] if f.strip()]
    for frag in frags:
        if not any(k in frag for k in CLAUSE_ENFORCEMENT):
            integrity.append(f"negative-clause fragment not enforced: '{frag}'")
    return MilestoneScore(run_on, str(line.get("line_id")), version,
                          tuple(readings), tuple(integrity))


# --------------------------------------------------------------------------
# The record, the receipt, the plain-words rows.
# --------------------------------------------------------------------------

def rows(ms: MilestoneScore) -> List[str]:
    """One line per measure; never a count of them."""
    out = []
    for i, r in enumerate(ms.readings, 1):
        tag = r.state if r.state != UNMEASURED else f"UNMEASURED ({r.reason})"
        when = (f" [record {r.as_of}" + (f", {r.mode}" if r.mode else "") + "]"
                if r.as_of else "")
        out.append(f"{i} {measure_key(r.measure)}: {tag}{when} — {r.detail}")
    return out


def history_row(ms: MilestoneScore) -> dict:
    return {"run_on": ms.run_on, "milestone": ms.milestone,
            "contract_version": ms.contract_version,
            "criteria_version": ms.criteria_version,
            "criteria_fingerprint": CRITERIA_FINGERPRINTS.get(ms.criteria_version),
            "exit_evidence_complete": ms.exit_evidence_complete,
            "integrity": list(ms.integrity),
            "readings": [asdict(r) for r in ms.readings]}


def append_history(root: str, ms: MilestoneScore) -> bool:
    """Append-only, idempotent per (run_on, criteria_version). Returns True
    when a row was written."""
    path = os.path.join(root, HISTORY_REL)
    for r in _jsonl(path):
        if r.get("run_on") == ms.run_on and r.get("criteria_version") == ms.criteria_version:
            return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(history_row(ms), ensure_ascii=False, sort_keys=True) + "\n")
    return True


def receipt_from(ms: MilestoneScore, shadow: bool = False) -> CheckReceipt:
    """GREEN when every measure has a reader and every clause fragment is
    enforced — the SCORER is sound. The distance never colours it."""
    outcome = "AMBER" if ms.integrity else "GREEN"
    head = ms.verdict_words()
    if ms.integrity:
        head = "scorer out of step with the contract: " + "; ".join(ms.integrity) + " || " + head
    detail = head + " || " + " | ".join(rows(ms))
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, "
                                      "so not raised; it would read AMBER: " + detail)
    return CheckReceipt(
        run_on=ms.run_on, checker="DOUBLE_LOOP", component_no=49,
        component_label="Two-lane cadence", question_id=QUESTION,
        outcome=outcome, seed=None,
        inputs_note=(f"{CONTRACT_REL} v{ms.contract_version} {ms.milestone}; "
                     "each measure's own record as of run_on; criteria "
                     f"v{ms.criteria_version}"),
        detail=detail)


def milestone_receipt(run_on: str, root: str = ".", shadow: bool = False,
                      write: bool = True) -> Tuple[CheckReceipt, MilestoneScore]:
    try:
        ms = score(root, run_on)
    except (OSError, ValueError) as exc:
        # The contract itself unreadable: an ERROR receipt, never a crash that
        # takes the rest of the nightly with it, and never a distance.
        ms = MilestoneScore(run_on, "(unreadable)", 0, (),
                            (f"goal contract unreadable: {type(exc).__name__}: {exc}",))
        return CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=49,
            component_label="Two-lane cadence", question_id=QUESTION,
            outcome="ERROR", seed=None, inputs_note=CONTRACT_REL,
            detail=ms.integrity[0]), ms
    if write:
        append_history(root, ms)
    return receipt_from(ms, shadow), ms
