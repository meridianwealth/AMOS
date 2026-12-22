"""Asset access for the tester — class, cost and series resolution per
(instrument, interval), with BLOCKED as a first-class outcome.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Operator directive 2026-09-03:
the tester loop must trade all timeframes, all asset classes, and
multi-asset strategies — with data blockers CLASSIFIED as blocked, never
crashed on and never silently daily-stepped. What the system did in its
absence: both runners hardwired `get_daily`, the intake carried no
interval, and an intraday or FX pass would have been paper-stepped
against DAILY bars — the wrong series, silently.

THREE RESOLUTIONS, EACH FAIL-CLOSED
====================================
* **Class** from the instrument's vendor suffix (.CC crypto, .FOREX fx,
  .COMM commodity, .US and exchange-suffixed tickers equity). An
  unresolvable suffix is BLOCKED("class unresolved"), never guessed —
  the class picks the cost schedule, and a guessed class is a guessed
  fee.
* **Cost** per class from the tester's DECLARED side costs. Equity,
  crypto and fx (2026-09-11, the registered fx-cross interims) carry
  measured/registered interims today; commodity is BLOCKED("cost
  schedule absent") — the cost registry's own rule (no default, no
  nearest match, no silent zero) applied to paper: a paper fill charged
  an invented fee is an invented result.
* **Series** via the timeframe-agnostic `get_bars` (addendum 162): 1d
  everywhere; intraday native for crypto; non-crypto intraday is
  BLOCKED("vendor: EODHD intraday plan") — the same one-branch unlock
  the creation loop already carries.

A BLOCKED strategy stays IN the pipeline: the runners record it in the
blocked snapshot each cycle with its reason, and it starts stepping the
day its blocker lifts — no re-admission, no code change.

DETERMINISM: pure resolution; fetch dates threaded by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from adaptive_apex.data_vendors.market_data import (
    IntradayUnavailable,
    MarketDataMisuse,
    get_bars,
)

#: Declared side costs per class — R1: equity 5.51bps/side is the
#: measured IBKR interim (t1_paper's own constant); crypto 80bps/side the
#: registered Kraken figure. commodity carries NONE: no registered schedule
#: exists, and the registry's no-silent-zero rule reaches paper.
#:
#: **fx is DERIVED, not written down** — `G19 CP-FX-CLASSCOST` (2026-10-01,
#: addendum 490). ~~fx 29.45bps/side is the WIDEST of the three registered
#: fx-cross interim schedules (MXNZAR: 0.20 commission + 29.25 Corwin-Schultz
#: spread, 2026-09-11)~~ — that definition was right and the LITERAL froze on
#: the day it was written, while three re-registrations moved underneath it:
#:
#:      2026-09-11 written    widest MXNZAR 29.25 + 0.20 = 29.45   correct
#:      2026-09-26 G16        MXNZAR -> 6.00                       stale
#:      2026-09-29 G17        CHFZAR -> 1.309                      stale
#:      2026-10-01 G18        CHFSGD -> 0.5522 synthetic           stale
#:
#: By 2026-10-01 the widest OPEN cross is MXNZAR at 6.200 bps/side, so the
#: literal overstated by **4.75x by its own definition** — charged to every fx
#: strategy in the paper book. The row's DoD asked that it *"follow the three
#: crosses mechanically, because that is what its own definition says it is"*,
#: so it now does: recomputing the literal by hand would simply be stale again
#: at the next cross.
#:
#: The CONSERVATIVE direction is kept deliberately — still the WIDEST open
#: cross and not a mean, because a class figure that understated the worst cross
#: would admit cells the per-cross truth refuses. crypto and equity stay literal
#: because their definitions cite ONE figure each, not a reduction over a set.


class FxClassCostAbsent(RuntimeError):
    """No open fx cross is registered, so the fx class has no cost.

    Raised rather than defaulted: an fx class with nothing priced is a
    condition to report, never a cost of zero (`G19`, the registry's
    no-silent-zero rule reaching paper).
    """


def widest_open_fx_side_cost_bps(registry=None) -> float:
    """The widest OPEN fx cross's side cost, in bps — the fx class figure.

    Open means `effective_to is None`: a closed schedule describes a period the
    estate has left, and including it would hold the class cost at a superseded
    cross's width forever.

    `F12` (2026-10-16, addendum 767's registration act): an fx cross is one
    whose schedule DECLARES `asset_class == "fx"`, no longer one whose id
    contains the vendor suffix `FOREX`. The suffix was a spelling proxy that
    held while every `.FOREX` row was a currency pair; `XAUUSD.FOREX` is spot
    gold, registered that day with `asset_class="commodity"`, and on the old
    proxy its side cost (1.50 + 6.48 bps) would have become the fx class
    figure charged to every fx paper strategy — a gold figure moving four
    currency strategies' charges by +29%. The invariant is unchanged: the
    class figure IS the widest open fx cross.

    `F95` (2026-10-20, CL-332 and CL-345). TWO THINGS THIS FIGURE IS NOT,
    read before raising either as a defect:

    * **It carries no per-order minimum, by design.** IBKR's USD 2.00 a side
      is a fixed fee, and ruling 737's condition 2 puts it in T2, which
      restates every paper fill with the deployed size's flat
      (`framework_deployment.restate`); a paper figure that also carried it
      would charge it twice (CL-332, measured: refused at condition (c)
      wherever the minimum binds). The figure is notional-free because paper
      has no notional; the judged charge has one.
    * **It is not the registry's per-side rate.** It sums the FULL spread,
      where ruling R2 and the registry charge half a side (CL-345), and it
      takes the WIDEST open cross for every fx strategy. Both over-charge,
      the conservative direction, and both are G10 `CP-PAPER-SIG`'s to
      replace with each instrument's registry rate as of the fill's day —
      sequenced by ruling 737, not changed here.
    """
    if registry is None:
        from adaptive_apex.execution.cost_registry import build_default_registry
        registry = build_default_registry()
    sides = [(s.spread_bps + s.commission_bps, s.instrument_id)
             for s in registry.schedules
             if s.asset_class == "fx" and s.effective_to is None]
    if not sides:
        raise FxClassCostAbsent(
            "no OPEN fx cross is registered, so the fx class side cost cannot "
            "be derived; an fx class with nothing priced is a condition, not a "
            "cost of zero")
    return max(sides)[0]


SIDE_COST_BY_CLASS = {"equity": 5.51 / 1e4, "crypto": 80.0 / 1e4,
                      "fx": widest_open_fx_side_cost_bps() / 1e4}

INTERVALS_OK = ("15m", "1h", "4h", "8h", "1d")


@dataclass(frozen=True)
class Blocked:
    """A classified blocker — the pipeline holds the strategy, states
    why, and re-tries every cycle for free."""
    reason: str


_REGISTERED_CLASSES: Optional[dict] = None


def registered_classes(*, registry=None) -> dict:
    """instrument_id -> the class its own cost schedule DECLARES.

    `G13 CP-ASSET-CLASS`. Built from `build_default_registry()`, which is pure
    code rather than I/O, and cached because it cannot change within a process.
    A registry may be injected for a test or for a config-declared schedule;
    `config/cost_schedules.yaml` ships empty, so nothing is missing today and
    that limitation is stated rather than hidden.

    A schedule that declares no class is skipped rather than guessed at.
    """
    global _REGISTERED_CLASSES
    if registry is not None:
        return {s.instrument_id: s.asset_class for s in registry.schedules
                if s.asset_class}
    if _REGISTERED_CLASSES is None:
        from adaptive_apex.execution.cost_registry import build_default_registry
        _REGISTERED_CLASSES = {
            s.instrument_id: s.asset_class
            for s in build_default_registry().schedules if s.asset_class}
    return _REGISTERED_CLASSES


#: ISO 4217's precious-metal codes (Table A.1: XAU, XAG, XPT, XPD) — the base
#: of a vendor `.FOREX` symbol that is a METAL quoted in a currency, not a
#: currency pair. `F12` / CL-301, 2026-10-16.
SPOT_METAL_ISO_CODES = frozenset({"XAU", "XAG", "XPT", "XPD"})


def class_from_suffix(instrument: str) -> Optional[str]:
    """The vendor-suffix parse, unchanged, for an instrument nobody has priced.

    Kept and named, because it is what classifies the 120 targeted instruments
    the registry does not cover (addendum 436). It is a fallback and not the
    authority: a suffix is a spelling, and class is a property of the asset.
    """
    inst = (instrument or "").upper()
    if inst.endswith(".CC"):
        return "crypto"
    if inst.endswith(".FOREX"):
        # `F12` / CL-301 (2026-10-16): the vendor spells spot metals as
        # `.FOREX` pairs (XAUUSD.FOREX ...), and config/instrument_universe.yaml
        # declares those four rows `commodity`. A metal is not a currency: the
        # base code is one of ISO 4217's precious-metal "X" codes (XAU gold,
        # XAG silver, XPT platinum, XPD palladium — PRIMARY, ISO 4217 Table
        # A.1), which no currency pair carries. Measured before the change: the
        # parse read all four `fx`, so a metal with no schedule was priced at
        # the fx class's side cost and the commodity block in
        # `data_vendors/witnesses.py` never reached it.
        if inst[:3] in SPOT_METAL_ISO_CODES:
            return "commodity"
        return "fx"
    if inst.endswith(".COMM"):
        return "commodity"
    if "." in inst:  # exchange-suffixed ticker (.US, .LSE, ...)
        return "equity"
    return None  # unresolvable — the caller blocks, never guesses


#: F90 / CL-1512 (2026-12-22): the suffixes on which the universe's `commodity:`
#: key DECLARES a class. `.FOREX` (and an unsuffixed symbol, and `.COMM`) are
#: spot spellings: the vendor spells a spot metal as a currency pair, so the
#: suffix cannot tell a metal from a currency and the universe can. An
#: exchange-suffixed row (`USO.US commodity: wti_crude`) or a `.CC` row is a
#: venue-traded SECURITY or token whose key names its EXPOSURE; it pays its
#: venue's fee, and the key does not reclass it. Measured on the hand file
#: 2026-12-22: 4 `.FOREX` rows and 7 `.US` fund rows carry the key.
_SPOT_SPELLINGS = frozenset({"fx", "commodity", None})

_HAND_COMMODITIES: dict = {}


def universe_commodities(*, root=None) -> Tuple[dict, Optional[str]]:
    """`({symbol: commodity}, error)` — every row of the HAND universe file
    (`config/instrument_universe.yaml`, located by `universe_files.hand_path`)
    that carries a `commodity:` key, and None, or `({}, reason)` when the file
    cannot be read.

    The hand file alone, and that is exact: the two machine-written universe
    files are built from fixed row literals that carry no `commodity:` key
    (`creation_universe_sync.build_synced_universe`, `catalogue_discovery`;
    pinned by `tests/test_cl1512_metal_class_from_universe.py`), and a hand
    entry wins any collision in `universe_files.load_universe`. `root` defaults
    to the tree THIS code runs from (`live_root.root_of`): a release reads the
    hand file its own commit froze, which is what the release model says the
    hand file is. Cached per root and re-read when the file's mtime changes —
    a hand edit is a commit, and a long-lived loop sees it without a restart.
    """
    from adaptive_apex.prospecting.universe_files import hand_path
    try:
        if root is None:
            from adaptive_apex.governance.live_root import root_of
            root = root_of(__file__)
        path = hand_path(root)
        stamp = path.stat().st_mtime_ns
    except (OSError, LookupError) as exc:
        return {}, f"hand universe unread ({exc})"
    key = str(path)
    hit = _HAND_COMMODITIES.get(key)
    if hit is not None and hit[0] == stamp:
        return hit[1], None
    try:
        import yaml
        with open(path, encoding="utf-8") as fh:
            hand = yaml.safe_load(fh) or {}
    except Exception as exc:                       # a torn or invalid file
        return {}, f"hand universe unread ({path}: {exc})"
    decl = _commodity_rows(hand)
    _HAND_COMMODITIES[key] = (stamp, decl)
    return decl, None


def _commodity_rows(universe) -> dict:
    out: dict = {}
    for rows in (universe or {}).values():
        if not isinstance(rows, list):
            continue
        for r in rows:
            if isinstance(r, dict) and r.get("symbol") and r.get("commodity"):
                out.setdefault(str(r["symbol"]).strip(), str(r["commodity"]))
    return out


def class_basis(instrument: str, *, registry=None, universe=None,
                root=None) -> Tuple[Optional[str], Optional[str]]:
    """`(class, basis)` — the class and WHICH OWNER decided it, in order:

      * `"schedule"` — the instrument's registered cost schedule declares it;
      * `"universe"` — the universe's `commodity:` key on a SPOT spelling
        (`_SPOT_SPELLINGS`) declares it a commodity (F90 / CL-1512);
      * `"iso4217"` — the base is an ISO 4217 precious-metal code
        (`SPOT_METAL_ISO_CODES`), the fallback for a metal the universe does
        not list;
      * `"suffix"` — the vendor-suffix parse;
      * `(None, None)` — none can say; the caller blocks.

    `universe` injects a parsed universe (class -> rows, the shape of
    `config/instrument_universe.yaml`); otherwise the hand file under `root`
    (default: this code's own tree) is read through `universe_commodities`. An
    unreadable hand file leaves the code list and the parse to answer, which is
    exactly the answer before CL-1512; it never blocks a class the parse can
    give.
    """
    inst = (instrument or "").strip()
    declared = registered_classes(registry=registry).get(inst)
    if declared:
        return declared, "schedule"
    by_suffix = class_from_suffix(inst)
    if by_suffix in _SPOT_SPELLINGS:
        decl = (_commodity_rows(universe) if universe is not None
                else universe_commodities(root=root)[0])
        if inst in decl:
            return "commodity", "universe"
    if by_suffix is None:
        return None, None
    up = inst.upper()
    if (by_suffix == "commodity" and up.endswith(".FOREX")
            and up[:3] in SPOT_METAL_ISO_CODES):
        return by_suffix, "iso4217"
    return by_suffix, "suffix"


def asset_class_of(instrument: str, *, registry=None, universe=None,
                   root=None) -> Optional[str]:
    """The instrument's class: **its SCHEDULE first, then the universe's
    declared commodity (F90 / CL-1512), then the suffix parse** —
    `class_basis` names which one answered.

    `G13 CP-ASSET-CLASS` (2026-09-26, ledger addendum 438). Measured before the
    change: the estate held two classifiers of different arity and they disagree
    on live paper instruments.

      * `scripts/t1_paper_run.py` carried a TWO-way ternary, `"crypto" if
        inst.endswith(".CC") else "equity"`, so the three registered fx crosses
        in the paper book were charged EQUITY at 5.51 bps/side against fx's
        29.45 — a **5.34x under-charge across four strategy slots**, measured off
        `data/tester/registry.jsonl`.
      * the four-way suffix parse is right about those and returns **None for
        `ISUS`**, which carries no suffix, so it would BLOCK an instrument the
        registry has priced since 2026-07-31.

    Neither can be right on its own, because **class is a property of the
    instrument and not of the spelling of its ticker.** So a registered schedule
    is the authority and the suffix is the fallback. An instrument that is
    neither registered nor suffixed still returns None and the caller still
    blocks — *"a guessed class is a guessed fee"*, unchanged.

    F90 / CL-1512 (2026-12-22): ISO 4217 codes four metals and no other
    commodity (List One, published 2026-09-17), so a spot commodity the
    universe declares off that list classed `fx`. The universe's own
    `commodity:` key now decides on a spot spelling, and the code list stays
    as the fallback for a metal the universe does not list.
    """
    return class_basis(instrument, registry=registry, universe=universe,
                       root=root)[0]


#: F90 / CL-301, RULED by Hussain (ledger addendum 831,
#: verbatim "yes"): a spot metal pays its OWN registered schedule in paper; a
#: metal without one stays blocked. The rate terms are size-invariant, so the
#: dial is asked at a nominal USD 1,000 and only its rates are read.
_RATE_NOTIONAL_USD = 1000.0


def commodity_side_cost(instrument: str, *, on: str):
    """`(side cost as a fraction, None)` from the instrument's OWN registered
    schedule, or `(None, reason)` when the registry holds none for it.

    Read through T2's own oracle (`testing/cost_dial.resolve_cost_dial`), so
    paper and T2 price a metal from ONE resolution. The side charged is the
    LARGER of the schedule's buy and sell rates, the conservative choice. No
    class figure stands in for a metal that has no schedule: that would
    charge silver a number measured on gold."""
    from adaptive_apex.testing.cost_dial import resolve_cost_dial, CostDial
    dial = resolve_cost_dial(instrument=instrument, on=on,
                             notional_usd=_RATE_NOTIONAL_USD)
    if not isinstance(dial, CostDial):
        return None, (f"cost schedule absent for commodity {instrument!r} "
                      f"({dial.reason}); the registry's no-default rule reaches "
                      f"paper: a spot metal pays its own schedule and one "
                      f"without a schedule stays blocked (CL-301, RULED in "
                      f"addendum 831) - unblock: register a dated schedule for "
                      f"this instrument")
    return max(dial.buy_rate_bps, dial.sell_rate_bps) / 1e4, None


def resolve_access(instrument: str, interval: str, *, fetched_on: str):
    """(asset_class, cost_side, series) or Blocked. The single door both
    runners use, so a blocker is classified once, identically, in T0 and
    T1."""
    if interval not in INTERVALS_OK:
        return Blocked(f"interval {interval!r} not in {INTERVALS_OK} — "
                       "a bar size the estate has not ruled is not "
                       "stepped, it is refused")
    cls = asset_class_of(instrument)
    if cls is None:
        return Blocked(f"class unresolved for {instrument!r} — a guessed "
                       "class is a guessed fee")
    cost = SIDE_COST_BY_CLASS.get(cls)
    if cost is None and cls == "commodity":
        # F90 / CL-301 (RULED): a commodity is priced by ITS OWN schedule,
        # never by a class figure; the class table above is untouched.
        cost, why = commodity_side_cost(instrument, on=fetched_on)
        if cost is None:
            return Blocked(why)
    if cost is None:
        return Blocked(f"cost schedule absent for class {cls!r} — no "
                       "registered side cost; the registry's no-default "
                       "rule reaches paper (unblock: measure and register "
                       "the schedule)")
    try:
        series = get_bars({"symbol": instrument, "source": "eodhd"},
                          interval=interval, fetched_on=fetched_on)
    except IntradayUnavailable as exc:
        return Blocked(f"vendor: {str(exc)[:160]}")
    except MarketDataMisuse as exc:
        return Blocked(f"data: {str(exc)[:160]}")
    return cls, cost, series


def legs_of(registry_row: dict) -> Tuple[str, ...]:
    """A strategy's instruments: the multi-asset list where one exists,
    else the single instrument. Order preserved — leg identity is
    positional in the telemetry key."""
    legs = registry_row.get("instruments")
    if legs:
        return tuple(legs)
    return (registry_row["instrument"],)


def leg_key(strategy_id: str, instrument: str,
            legs: Sequence[str]) -> str:
    """Per-leg state/telemetry key. Single-leg strategies keep their bare
    id — the running book's rows stay valid; multi-leg strategies key
    each leg `sid::instrument` (R-CL-26: per-instrument running scores
    beside the aggregate).

    F16 / CL-1058: the grammar, and every reader of it, now live in
    `testing/leg_keys.py`; this delegates so the writer and the readers can
    never name two separators again."""
    from adaptive_apex.testing.leg_keys import leg_key as _leg_key
    return _leg_key(strategy_id, instrument, legs)
