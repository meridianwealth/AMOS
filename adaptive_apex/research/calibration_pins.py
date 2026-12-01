"""Which BYTES a derived cost figure stood on, and how a check reads a figure
whose bytes moved (F10 / CL-1006, R-CL1006-1 part (C+S), built PROVISIONAL).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The registry's US-equity interim
figures (ATEYY.US 56.00 bps, AIQUY.US FLOOR_OR_CONSTANT at v1, 2026-09-22) are
DERIVED by `cell_cost.derive_us_equity` from a vendor's 15-minute closes inside
a closed window, and nothing recorded which bytes they stood on. The cache is
re-fetched whole (its sidecar: *"disposable cache of an API fetch"*), and
between 2026-11-13 and 2026-11-17 the bytes inside the closed window
[2025-09-22, 2026-09-22) moved: the same gate commit c1991be5 read GREEN on
2026-11-12 and RED on 2026-11-24 (`data/governance/gate_verdicts.jsonl`), and
ATEYY now derives 47.36. **What the system did in the gap's absence:** the
knowledge-and-bounds gate's I5 compared today's bytes to a figure of another
vintage and read FAIL, which is also exactly what it reads when the RULE moves.
A vendor revision and a rule change were one verdict, so the gate read RED
every night with no owner, and the next revision would land the same way,
undated.

**WHAT THIS MODULE DOES THAT THE CHECK DOES NOT REQUIRE.** It is the record of
a derived figure's VINTAGE, readable by anything that charges from a derived
figure, not only by I5: `window_fingerprint` is the identity of exactly the
rows the derivation consumed (`cell_cost.window_rows`, the one reader), and
`PINS` dates every vintage the estate has observed, so the next move is caught
on the day it is first read and named by its two digests. A pinned vintage
also keeps the RULE under test where the registered figure's own bytes are
gone: on the pinned bytes the rule must reproduce the pinned figure, so a rule
move still reads FAIL.

THE READING (pre-registered in research/R-CL1006-1-calibration-bytes-ask.md
section 5, gate scripts/mc_cl1006_calibration_bytes.py, policy CS):

* the series cannot be read: UNMEASURED, the file named (CL-1005).
* a pin WITH a digest:
    - the window's digest differs from the pin: STATE, both digests named. A
      vintage moved; never PASS (CL-424's ruled vocabulary, addendum 951:
      STATE is never PASS) and never FAIL (the rule was not shown to move).
    - the digest is the pin's and the figure reproduces: PASS.
    - the digest is the pin's and the figure does not reproduce: FAIL, the
      rule moved on unchanged bytes.
* a pin WITHOUT a digest (a registered vintage whose bytes nobody kept):
    - the figure reproduces: PASS.
    - it does not, and the pin cites a RECORDED observation that its vintage
      moved: STATE, the observation named. A code reading cannot recompute
      that observation; the citation is what the STATE stands on, and only a
      record names one.
    - otherwise: FAIL.

The window digest is WINDOW-EXACT, never per calendar year: the pre-registered
plant `year-block-pin` showed a per-year pin reads every healthy append inside
the window's last year as a move (I3 failed under it).

**PROVISIONAL.** Built under Hussain's standing rule that a ruling never parks
a build (provisional build route, `adaptive_apex/governance/provisional_build.py`);
R-CL1006-1 parts (1) K, (2) F and (3) C+S are his. Until he rules, I5 reads
STATE and the gate still exits RED: the release lane reads it FAIL, because a
gate-level STATE has no release reading of its own. The existing route for
that is `accepted_reds` (CL-474), whose entries are added only under a ruling
naming the clause, so R-CL1006-1 (3) carries that entry; nothing here adds it.
Part (2) F, the quote-sampling day, is his act and is not done here.

**IT RECORDS. IT DOES NOT REFUSE, AND IT RESTATES NOTHING.** No registered
figure moves (part (1) K, provisional): `cost_registry` is untouched.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple

from adaptive_apex.research import cell_cost as cl
from adaptive_apex.series import fingerprint as fpm

PASS, FAIL, STATE, UNMEASURED = "PASS", "FAIL", "STATE", "UNMEASURED"

#: A figure reproduces within this many bps: the gate's own I5 tolerance since
#: CL-224 (`scripts/mc_f10_cost_knowledge_and_bounds.py`, "within 0.01 bps"),
#: read here, never re-chosen.
REPRODUCE_BPS = 0.01

#: The recorded observation that the v1 vintage of the 15-minute closes moved,
#: the one thing the two unpinned v1 legs' STATE stands on. Measured, not
#: argued: the same gate commit gave two verdicts on two days, so the input
#: moved and not the rule (R-CL1006-1 note section 1.1, session A3, 2026-11-30).
V1_MOVED = ("same-commit discordance: gate commit c1991be5 read GREEN on 2026-11-12 and RED on "
            "2026-11-24 (data/governance/gate_verdicts.jsonl), window of the move "
            "2026-11-13 to 2026-11-17; research/R-CL1006-1-calibration-bytes-ask.md section 1.1")


@dataclass(frozen=True)
class Pin:
    symbol: str
    as_of: date                    #: the derivation's day; the window is [as_of - 365 d, as_of)
    case: str                      #: the case the derivation must assign
    spread: Optional[float]        #: the spread it must reproduce, or None where the case has none
    digest: Optional[str]          #: window-exact `fingerprint_rows` digest, or None: bytes not kept
    bars: Optional[int]            #: rows in the pinned window
    recorded_on: str               #: the day the vintage was read
    source: str                    #: what the figure is: the registry's v1, or an observation
    moved: Optional[str] = None    #: a recorded observation that this vintage moved (unpinned only)


#: The registered v1 figures, 2026-09-22 (the gate's own REGISTERED_US). Their
#: bytes were never kept, so none carries a digest; ATEYY and AIQUY carry the
#: recorded move. AIQUY's expectation is the gate's FLOOR_OR_CONSTANT, while the
#: registry carries 14.91: that contradiction (R4 a) is R-CL1006-1's question,
#: and this record does not answer it.
V1 = date(2026, 9, 22)
REGISTERED_V1: Tuple[Pin, ...] = (
    Pin("AMD.US", V1, "FLOOR_OR_CONSTANT", None, None, None, "2026-09-22", "registry v1"),
    Pin("CHRW.US", V1, "FLOOR_OR_CONSTANT", None, None, None, "2026-09-22", "registry v1"),
    Pin("ATEYY.US", V1, "THIN_ROLL", 56.00, None, None, "2026-09-22", "registry v1", V1_MOVED),
    Pin("AIQUY.US", V1, "FLOOR_OR_CONSTANT", None, None, None, "2026-09-22", "registry v1", V1_MOVED),
)

#: The vintages OBSERVED, each read on the live tree's cache by this module's
#: `observe` (derived from data: data/cache/<SYM>_US_15m.csv, the window
#: [2025-09-22, 2026-09-22)). An observation is not a registered figure and
#: charges nothing; it keeps the rule under test on bytes whose identity is
#: known, and dates the next move. Appended, never rewritten: a later
#: observation is a new row.
OBSERVED: Tuple[Pin, ...] = (
    # read 2026-12-01 by session A11 on the live tree (cache files written 2026-11-30),
    # equity_rt = the gate's CONSTANT_RT
    Pin("AMD.US", V1, "FLOOR_OR_CONSTANT", None, "009dd03433ca9f90", 6484, "2026-12-01", "observed"),
    Pin("CHRW.US", V1, "FLOOR_OR_CONSTANT", None, "f9c5d25556229ddf", 6478, "2026-12-01", "observed"),
    Pin("ATEYY.US", V1, "THIN_ROLL", 47.36, "71d1dc93e97c6d36", 4851, "2026-12-01", "observed"),
    Pin("AIQUY.US", V1, "THIN_ROLL", 15.38, "ed1e1bbd888e8fe2", 4319, "2026-12-01", "observed"),
)

PINS: Tuple[Pin, ...] = REGISTERED_V1 + OBSERVED


def window_fingerprint(symbol: str, as_of, cache_dir: Optional[str] = None):
    """The identity of the 15-minute rows the derivation consumes for `symbol`
    on `as_of` (its held instrument's file, `cell_cost.window_rows`), or None
    where it is not a US route or the window holds no row."""
    held = cl.us_route(symbol)
    if held is None:
        return None
    rows = cl.window_rows(cl._cache_file(held, "15m", cache_dir), cl._day(as_of), "value")
    return fpm.fingerprint_rows(rows) if rows else None


def reproduces(pin: Pin, derivation) -> bool:
    return (derivation is not None and derivation.case == pin.case
            and (pin.spread is None or (derivation.spread_bps is not None
                                        and abs(derivation.spread_bps - pin.spread) <= REPRODUCE_BPS)))


def read_leg(pin: Pin, derivation, fp) -> Tuple[str, str]:
    """(word, what) for one pinned figure against what the rule derives now on
    the bytes whose fingerprint is `fp`. The module docstring is the table."""
    # the registered legs keep the gate's own spelling since CL-1005 ("ATEYY.US@v1 ...")
    leg = (f"{pin.symbol}@v1" if pin.source == "registry v1"
           else f"{pin.symbol}@{pin.as_of.isoformat()} [{pin.source}]")
    if derivation is None:
        f = f"data/cache/{pin.symbol.replace('.', '_')}_15m.csv"
        return UNMEASURED, f"{leg} UNMEASURED (no readable 15-minute series, {f})"
    got = (derivation.case,
           round(derivation.spread_bps, 2) if derivation.spread_bps is not None else None)
    want = (pin.case, pin.spread)
    if fp is None:
        # a figure with no readable window cannot be dated, so it is never STATE:
        # fail closed unless it reproduces
        if reproduces(pin, derivation):
            return PASS, f"{leg} {got} (window bytes unread)"
        return FAIL, f"{leg} {got} MISS want {want} (window bytes unread: no vintage to name)"
    now = f"window digest {fp.digest} ({fp.bars} bars)"
    if pin.digest is not None:
        if fp.digest != pin.digest:
            return STATE, (f"{leg} STATE vintage moved: pinned {pin.digest} ({pin.bars} bars, read "
                           f"{pin.recorded_on}), now {now}; derives {got}, pinned {want}")
        if reproduces(pin, derivation):
            return PASS, f"{leg} {got} on the pinned bytes {pin.digest}"
        return FAIL, f"{leg} {got} MISS want {want} on UNCHANGED bytes {pin.digest}: the rule moved"
    if reproduces(pin, derivation):
        return PASS, f"{leg} {got} (unpinned; {now})"
    if pin.moved:
        return STATE, (f"{leg} STATE vintage moved, unpinned: derives {got}, registered {want}; "
                       f"move recorded: {pin.moved}; {now}")
    return FAIL, f"{leg} {got} MISS want {want}, unpinned and no recorded move ({now})"


def read_all(pins=PINS, *, derive=None, cache_dir: Optional[str] = None,
             equity_rt: float = 0.0):
    """[(word, what), ...] for every pin, deriving with `derive` (default
    `cell_cost.derive_us_equity`) on the cache at `cache_dir`."""
    derive = derive or cl.derive_us_equity
    out = []
    for p in pins:
        d = derive(p.symbol, as_of=p.as_of, equity_rt=equity_rt, cache_dir=cache_dir)
        out.append(read_leg(p, d, window_fingerprint(p.symbol, p.as_of, cache_dir)))
    return out


def verdict(words) -> str:
    """FAIL where any leg FAILs or is UNMEASURED, else STATE where any leg is
    STATE, else PASS. STATE is never PASS."""
    words = list(words)
    if any(w in (FAIL, UNMEASURED) for w in words):
        return FAIL
    return STATE if STATE in words else PASS


def observe(symbol: str, as_of, *, recorded_on: str, cache_dir: Optional[str] = None,
            equity_rt: float = 0.0) -> Optional[Pin]:
    """A new OBSERVED pin of what the rule derives on today's bytes, for a
    person to append to `OBSERVED` (this module never writes itself)."""
    d = cl.derive_us_equity(symbol, as_of=as_of, equity_rt=equity_rt, cache_dir=cache_dir)
    fp = window_fingerprint(symbol, as_of, cache_dir)
    if d is None or fp is None:
        return None
    return Pin(symbol, cl._day(as_of), d.case,
               round(d.spread_bps, 2) if d.spread_bps is not None else None,
               fp.digest, fp.bars, recorded_on, "observed")
