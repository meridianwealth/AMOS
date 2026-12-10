"""T0 — the shadow parity runner. The strategy must COMPUTE correctly
live: signals recomputed from fresh data must match the frozen spec bar
for bar, and yesterday's recorded signals must still be true today.

**WHAT PARITY MEANS HERE, AND WHY (design choice, traced):** in this
estate the creation loop and the runtime share one rule implementation,
so naively recomputing "both paths" would compare a function with
itself and prove nothing. The parity risks that are REAL are drift:

1. **Recipe drift** — the spec hash recomputed from the pool's spawn
   registration must equal the hash frozen at intake; and the runtime
   PARAMS (frozen into the T0 record on first sight, from the family
   convention the daemon spawned with) must equal the frozen copy —
   so a later edit to a convention table cannot silently re-parameterise
   a running strategy.
2. **Data revision** — the vendor restating a close flips yesterday's
   signal retroactively. Each run recomputes ~~the last K bars' signals~~
   every recorded signal (R-CL490-2, ledger addendum 1052: the vendor
   re-scales the whole history on a dividend, so a window cannot bound where
   a restatement lands; the domain the false-alarm bar holds over is declared
   on every row) and diffs them against the signals RECORDED on previous
   runs for the same dates; any flip is a parity defect (filed against the
   runner and the data, never the recipe — the recipe is frozen).
3. **The new bar's signal** is computed and recorded, extending the
   streak the promotion gate will read.

R-CL-19 binds: shadow is paper-from-spawn with NO capital and NO
learning weight — this module writes no running score and simulates no
fill; a parity streak is a correctness record, not a track record.

DETERMINISM: the data date is the series' own last bar; no clock in any
decision; identical data produces identical records.
"""

from __future__ import annotations

import contextlib
import json
import pathlib
import tempfile
from typing import Mapping, Optional, Sequence
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)
from adaptive_apex.governance.locked_append import open_append

REPO = pathlib.Path(__file__).resolve().parents[2]

#: How many trailing bars are re-checked against previously recorded
#: signals each run. ~~R1 — chosen a priori: vendor restatements land
#: within days; 30 bars covers a month of revisions while keeping the
#: check O(1) per strategy per day.~~ — basis STRUCK 2026-11-03 (CL-490,
#: R-CL490-1, ledger addendum 1029): the vendor's own documentation says
#: *"Every new dividend re-scales the whole history behind it"*
#: (research/R-F16-holder-restatement.md), so restatements do not land
#: within days. ~~The value stays 30 and the verdict still reads it, IN FORCE
#: pending Hussain's answer to ledger addendum 1050's finding~~ — answered by
#: R-CL490-2 (addendum 1052): the verdict no longer reads it; the value stays
#: 30, IN FORCE as the one-word revert's (`VERDICT_SCOPE = "window"`) and the
#: shadow reading's comparison point (item iv). R1 — the value F16 left, kept
#: a priori; it bounds nothing about where a restatement lands.
REVISION_WINDOW = 30

#: CL-490 (R-CL490-1, RULED by Hussain, ledger addendum 1029, option b):
#: which recorded signals the parity verdict T2's promotion gate reads
#: compares. "every_recorded" — every signal the record holds for the
#: strategy, on any date the recomputed series still carries; "window" — the
#: last `REVISION_WINDOW` bars. Built 2026-11-03 after CL-482 landed
#: (2abd1139); ~~NOT ADOPTED~~ (the false-alarm rate measured before adoption,
#: `scripts/mc_cl490_whole_window.py`, read 0.015 on one pre-registered seed
#: against the F16 gate's 0.01 bar, so it returned as a finding — ledger
#: addendum 1050) — ADOPTED 2026-11-03 by R-CL490-2 (RULED by Hussain, "yes",
#: ledger addendum 1052, option 1): every recorded signal, with the domain
#: below declared. "window" is the one-word revert.
VERDICT_SCOPE = "every_recorded"

VERDICT_SCOPES = ("every_recorded", "window")

#: R-CL490-2 (ledger addendum 1052, the basis): the verdict's false-alarm bar
#: of 0.01 is DECLARED to hold for prints whose tick is at most this many
#: basis points of price. 5 bp was chosen a priori at about 2.7x the live
#: estate's coarsest print (1.88 bp, ABBN.SW, measured 2026-11-03) and
#: confirmed on three fresh seeds (0 false alarms in 489 in-domain worlds,
#: `artifacts/mc_cl490_whole_window_confirm_2026-11-03.json`); every measured
#: false alarm sat at 9.5 bp or coarser. A leg coarser than it is NAMED on the
#: verdict's own row (`domain`), never scored silently.
VERDICT_DOMAIN_MAX_TICK_BP = 5.0

#: How many trailing closes the domain is read over: the print's decimals
#: (`holder_restatement.series_decimals`) and its coarsest relative tick, the
#: tick against the LOWEST close in the window. R1 — chosen a priori: about a
#: trading year, so a price that fell within the year is read at its low.
DOMAIN_WINDOW = 250


def verdict_domain(series: Sequence) -> dict:
    """Whether `series`' print lies inside R-CL490-2's declared domain.

    The tick is 10^-decimals of the print, read by the restatement reader's
    own `series_decimals` (one reader of a series' precision, never a second);
    its size is taken against the lowest close of the trailing window, so the
    coarsest relative tick of the window is what is judged."""
    from adaptive_apex.testing.holder_restatement import series_decimals
    vals = [float(v) for _, v in list(series)[-DOMAIN_WINDOW:] if float(v) > 0]
    if not vals:
        return {"tick_bp": None, "max_tick_bp": VERDICT_DOMAIN_MAX_TICK_BP,
                "in_domain": None, "basis": "R-CL490-2, ledger addendum 1052",
                "reason": "no positive close to read a tick against"}
    dp = series_decimals(vals)
    tick_bp = (10.0 ** -dp) / min(vals) * 1e4
    return {"tick_bp": round(tick_bp, 4), "decimals": dp,
            "max_tick_bp": VERDICT_DOMAIN_MAX_TICK_BP,
            "in_domain": tick_bp <= VERDICT_DOMAIN_MAX_TICK_BP,
            "basis": "R-CL490-2, ledger addendum 1052"}

#: research series per registry instrument, where they differ.
#:
#: `F57 ISUS-RESEARCH-PROXY` (fault CL-164, 2026-10-09). The entry was
#: R1-blank from commit `f5b446f` (2026-08-30) to this date. Its keys now say
#: what it is and what it is not; only `symbol` and `field` are read by a
#: fetch (`market_data.get_daily` reads `symbol`, `source`, `field`), so the
#: added keys move no series and no score.
#:
#: * `role` — "research_object": SPY.US is the series BH-ISUS-001 was JUDGED
#:   on ("buy and hold the S&P 500", S&P 1993-2026, addendum 130), so T0's
#:   question (does the rule compute) is asked of the object that passed.
#: * `trade_route` — the series of the instrument the account would HOLD:
#:   ISUS.LSE, priced in GBX, distributing twice a year (so adjusted_close,
#:   measured: the close-only cache drifts 1.2%/yr below it since 2016).
#:   `account_currency` GBP — basis: the cost registry's ISUS/ibkr v2
#:   schedule (a GBP 1.00 per-order minimum) and the GBP fill of 2026-08-05.
#: * `basis` — R1, in the same breath as the symbol.
#:
#: How far the research object and the trade route differ is MEASURED by
#: `adaptive_apex/testing/proxy_fidelity.py` (shadow, every tester cycle);
#: which one T1 scores on is ruling R-F57-1, HALT class 7, not decided here.
SERIES_SPEC = {"ISUS": {
    "symbol": "SPY.US", "field": "adjusted_close", "currency": "USD",
    "role": "research_object",
    "trade_route": {"symbol": "ISUS.LSE", "field": "adjusted_close",
                    "currency": "GBX", "account_currency": "GBP"},
    "basis": ("chosen 2026-08-30 with no stated basis (commit f5b446f, "
              "addendum 145); the basis it can have is that BH-ISUS-001 was "
              "judged on SPY.US (addendum 130). Not a faithful stand-in for "
              "the held instrument: weekly 2016-2026, ISUS.LSE adjusted vs "
              "SPY.US in GBP corr 0.82, beta 0.78, tracking error 9.4%/yr; "
              "in USD corr 0.70 - derived from data, research/"
              "R-F57-isus-research-proxy.md"),
    # F57 / CL-813, R-F57-1 option (H) "split by purpose", built PROVISIONAL
    # (2026-12-03, session A1; the four steps READY in research/
    # R-CL813-isus-proxy-experiments.md, step 4 MET at 2b8a7885; awaiting
    # Hussain's confirm or overturn through amos-assistant). T1's paper twin
    # SCORES on the trade route; T0 and the held book's co-movement keep
    # `symbol` above. Read by `scoring_spec`, nowhere else.
    "score_on": "trade_route",
}}


def research_symbol(instrument: str) -> tuple:
    """(symbol, declared) — the series a registry instrument is REPLAYED on.

    `F47 HELD-BOOK-SERIES-KEY` (fault CL-147, 2026-10-08). The ONE reader of
    the declaration above for a caller that only needs the symbol. Five
    consumers re-derive `SERIES_SPEC.get(inst, {}).get("symbol", inst)` by
    hand; `research/held_book.py` did not, so the held book looked ISUS up
    under its registry key, found nothing, and excluded an admitted member as
    an absence of data. `declared` is True exactly where the declaration
    substitutes another series, so a caller can SAY it stands on a proxy.

    It resolves the key and nothing else: whether SPY.US is a faithful
    stand-in for ISUS is the declaration's own question, and a lookup that
    quietly answered it would be a second owner of it."""
    spec = SERIES_SPEC.get(instrument)
    if spec:
        return spec["symbol"], True
    return instrument, False


def trade_route(instrument: str) -> Optional[dict]:
    """The series of the instrument the account would HOLD, where the
    declaration substitutes a research object for it; None otherwise.

    `F57` (fault CL-164, 2026-10-09). The one reader of `trade_route` beside
    the declaration, as `research_symbol` is for `symbol`. Returns a copy
    carrying the research object's symbol and currency too, so a caller
    comparing the two holds both from one read. An undeclared instrument IS
    its own trade route and needs no comparison, so it returns None rather
    than an identity pair that would read as a measured perfect fit."""
    spec = SERIES_SPEC.get(instrument)
    if not spec or not spec.get("trade_route"):
        return None
    out = dict(spec["trade_route"])
    out["research_symbol"] = spec["symbol"]
    out["research_field"] = spec.get("field")
    out["research_currency"] = spec.get("currency")
    return out


#: A price quoted in pence is one hundredth of the same price in pounds: a
#: unit, not a figure (the venue's own convention, as
#: `execution/account_conversion._SAME` and `execution/auction_capacity.TO_GBP`
#: already read it). Keyed by the trade route's `currency`.
_TO_ACCOUNT_UNIT = {"GBX": 0.01}


def held_series(instrument: str) -> tuple:
    """(symbol, to_account_unit) — the series of the instrument the account
    HOLDS, and the factor that turns one of its prices into the account's
    unit (pence -> pounds); (instrument, 1.0) where the instrument is its own
    series.

    F57 / CL-1343 (and CL-1361), R-CL1343-1 built PROVISIONAL 2026-12-10
    (session A1, research/R-CL1343-held-series.md). The one resolution for a
    reader that PRICES, SIZES or TIMES what the account holds: T2's decision
    bar and price, its share price and ADV, and the capital framework's
    per-instrument risk. Before it, each built a cache stem from the registry
    name, so ISUS read `ISUS_daily.csv`, a file no writer has ever made, and
    T2 held the leg at T1 on a missing file. The registry name is still the
    cost registry's key: a caller resolves the SERIES here and keeps the
    instrument for the cost dial.

    Not `scoring_spec`: that is which series T1 SCORES on, a research
    question ruled under R-F57-1 (H); this is which instrument the account
    holds, true whatever T1 scores on."""
    route = trade_route(instrument)
    if route:
        return route["symbol"], _TO_ACCOUNT_UNIT.get(route.get("currency"), 1.0)
    return instrument, 1.0


def scoring_spec(instrument: str) -> tuple:
    """(spec, tag) — the series T1's paper twin SCORES a daily leg on.

    F57 / CL-813, R-F57-1 option (H), built PROVISIONAL 2026-12-03 (research/
    R-CL813-isus-proxy-experiments.md). Where the declaration says
    `score_on: "trade_route"`, the spec is the trade route's (symbol, field,
    currency), handed to `get_daily` as the research spec was, and `tag` is
    the route's symbol: the engine writes it on every row it steps, so a leg
    whose tag changes is RE-BASED from admission (`testing/series_seam`).
    Otherwise `(series_spec(instrument), None)`: exactly what T1 read before.

    Why only T1 moves: the account EARNS the route, so a score is right only
    on the route (every other series has the wrong sign in one window in
    eight to one in five, E3); co-movement is right only on a US-close series
    (the London close biases tail correlation toward zero, E4), so
    `research_symbol`, which the held book and T0 read, is unchanged."""
    spec = SERIES_SPEC.get(instrument)
    if spec and spec.get("score_on") == "trade_route" and spec.get("trade_route"):
        r = spec["trade_route"]
        return ({"symbol": r["symbol"], "field": r.get("field"),
                 "currency": r.get("currency")}, r["symbol"])
    return series_spec(instrument), None


def series_spec(instrument: str) -> Optional[dict]:
    """A COPY of the whole declaration for `instrument` (symbol, field,
    currency, ...), or None where the instrument is its own research series.

    `F47`, fault CL-186 (folded onto L33; finished 2026-10-17 under ledger
    addendum 777). The two daily runners hand the declaration to `get_daily`
    whole, for its per-instrument field override — the one use
    `research_symbol` and `trade_route` do not cover — and read it by hand.
    This is their accessor: the same dict they read, copied so a caller can
    add `source` without writing into the declaration."""
    spec = SERIES_SPEC.get(instrument)
    return dict(spec) if spec else None


class ParityDefect(Exception):
    """The live computation and the frozen record disagree."""


def _rule_signals(family: str, params: Mapping,
                  series: Sequence) -> dict:
    """date -> position signal, via the SAME registered family rules the
    spec was judged with (wired, not duplicated — R-002).

    `F102` (fault CL-348, 2026-10-22): a STATION spec is REFUSED here, never
    rounded. This function's answer is a bit, and three replays read it as one
    (`held_book`'s *"if sig and not pos"*); handed p̄ they would have traded a
    0.3 position as fully in. A station's path is
    `averaged_position.position_path`, which a caller asks for by name."""
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station
    if is_station(params):
        raise ParityDefect(
            f"{family}: a station spec (params[{STATION_KEY!r}]) has a "
            "fractional position; _rule_signals returns a 0/1 signal and "
            "refuses rather than round it — use "
            "averaged_position.position_path")
    if family == "buy_and_hold":
        return {d: 1 for d, _ in series}
    import scripts.run_specifications as rs
    fn = rs.SINGLE[family]

    def _run():
        pos, out = 0, {}
        for i in range(rs.WARMUP, len(series)):
            pos = fn(_StepView(series, i), i, params, pos)
            out[series[i][0]] = int(bool(pos))
        return out

    # CL-486 (F125, 2026-11-11): an aux-fed rule reads the series the judge
    # REGISTERED for it, built by the same producers and named by its frozen
    # params (`family_scope.rule_inputs`). Absence is the runners' to refuse
    # (`forward_input_block`); here an input that exists is registered, and one
    # that does not leaves the rule as it always was.
    return with_inputs(family, [params], _run)


def with_inputs(family: str, points: Sequence, compute):
    """Register the aux inputs every point in `points` reads, run `compute()`,
    and return its answer — once the store is shown to still hold what was
    registered. `load_aux` renews the store when an aux file changes (F14),
    which drops a registered series, so a dropped input means `compute` read a
    different store: re-register and recompute once, then refuse. A family that
    reads no aux series registers nothing and runs as it always did. Used by
    `_rule_signals` (a point) and `averaged_position.station_positions` (every
    member)."""
    stored = {}
    for p in points:
        stored.update(_register_inputs(family, p))
    out = compute()
    if stored and not _inputs_survived(stored):
        stored = {}
        for p in points:
            stored.update(_register_inputs(family, p))
        out = compute()
        if not _inputs_survived(stored):
            raise ParityDefect(
                f"{family}: the registered aux inputs {sorted(stored)} were "
                "dropped from the rules' store twice while the rule ran (an aux "
                "file refreshed under it); no signal is recorded on a rule "
                "that read a different store from the one registered")
    return out


#: CL-486: where the forward reads the inputs from. None = the tree the rules
#: module lives in (`run_specifications.REPO`, whose `data/` a release
#: junctions onto the live tree) — the root the creation loop reads them from.
AUX_ROOT: Optional[str] = None


def _aux_root() -> str:
    if AUX_ROOT is not None:
        return AUX_ROOT
    import scripts.run_specifications as rs
    return str(rs.REPO)


@contextlib.contextmanager
def hermetic_aux():
    """F22 / CL-699, CL-700: the forward reads NO aux input for the duration —
    `AUX_ROOT` is a fresh, empty directory, restored on exit (the directory is
    removed with it, raise or not).

    **For a gate whose judged leg registers no aux input.** The forward
    registers a rule's inputs from `AUX_ROOT` before it recomputes; a gate's
    own judge (`station_doors.build` on its series) registers none. Beside the
    live tree, or any estate copy of it, the two legs of an aux-fed cell then
    read two different series, and the gate's verdict measures the store it
    sits beside rather than the code (measured: research/R-F22-cl698-cl700.md
    A2). Under this seam both legs read the same `run_specifications`
    aux store, so the gate reads the same in a bare worktree and in a close's
    estate copy.

    **Not for the forward itself.** The daily runners read the live root on
    purpose (CL-486: the forward reads what the judge registered). A gate that
    wants an aux-fed cell exercised against real inputs registers them on BOTH
    legs instead; this seam is the declared-hermetic case only. Yields the
    empty root."""
    global AUX_ROOT
    saved = AUX_ROOT
    with tempfile.TemporaryDirectory(prefix="aux_hermetic_") as empty:
        AUX_ROOT = empty
        try:
            yield empty
        finally:
            AUX_ROOT = saved


@contextlib.contextmanager
def bound_aux(root):
    """F230 / CL-1016: for the duration, every aux read goes to `root`: the
    rules' own `run_specifications.load_aux()` files (`aux_feeds.resolve(root,
    ...)`: root's live `data/aux` copy, else root's frozen original) AND the
    forward's input registration (`AUX_ROOT`). All of it is restored on exit,
    raise or not, and the module's aux caches are emptied on the way in and
    the way out, so no dict read under one root is served under the other.

    **For a read-only measurement run from a tree other than the one it names**
    (a worktree reading `--live <root>`). Outside it, `load_aux` resolves
    against the tree the rules module lives in, which in a worktree is the
    frozen `artifacts/*_raw.csv` originals: measured 2026-12-01, last rows
    2026-08-24/25 against the live copies' 2026-11-30 (CL-1016). The daily
    runners need none of this (a release's `data/` is the live tree's). The
    other half of `hermetic_aux`: that seam reads NO input, this one reads
    the named root's. LIMIT: `family_scope.live_vix` and `forward_peers`
    take their root from their callers and are not rebound here (no
    vrp_timing or low_vol_rank cell is in the record CL-1016 measured)."""
    import scripts.run_specifications as rs
    from adaptive_apex.data_vendors import aux_feeds as af
    global AUX_ROOT
    r = str(root)
    saved = (AUX_ROOT, rs._aux_paths, rs._AUX, rs._AUX_STAMP, dict(rs._VRP_CACHE))
    names = ("onchain", "breadth", "etf_volume", "leader_prices")

    def _clear():
        rs._AUX, rs._AUX_STAMP = {}, ()
        rs._VRP_CACHE.clear()

    AUX_ROOT = r
    rs._aux_paths = lambda: tuple(pathlib.Path(af.resolve(r, n)) for n in names)
    _clear()
    try:
        yield r
    finally:
        _clear()
        AUX_ROOT, rs._aux_paths, rs._AUX, rs._AUX_STAMP, vrp = saved
        rs._VRP_CACHE.update(vrp)


def _inputs(family: str, params: Mapping):
    from adaptive_apex.research import family_scope as fs
    if family not in fs.AUX_FED_FAMILIES:
        return ()
    import scripts.run_specifications as rs
    return fs.rule_inputs(family, params, root=_aux_root(), aux=rs.load_aux())


def _register_inputs(family: str, params: Mapping) -> dict:
    from adaptive_apex.research import family_scope as fs
    import scripts.run_specifications as rs
    return fs.register_rule_inputs(rs, _inputs(family, params))


def _inputs_survived(stored: Mapping) -> bool:
    import scripts.run_specifications as rs
    aux = rs.load_aux()
    # an input read back as None was dropped between its registration and
    # the read-back itself: never a survival
    return all(obj is not None and aux.get(name) is obj
               for name, obj in stored.items())


def forward_input_block(family: str, params: Mapping,
                        series: Sequence) -> Optional[str]:
    """CL-486 (R-CL486-3): why a forward leg of `family` may not be stepped on
    `series`, or None. A rule input that is absent, or older than the scope's
    `STALE_DAYS` against the series' newest bar, would replay as a held or
    flat position — a QUIET period that is really a missing input. Both daily
    runners read this BEFORE the step and block the leg by name, the way an
    unreachable series is blocked. Never raises: an unreadable input is a
    block naming why."""
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station
    if family not in fs.AUX_FED_FAMILIES:
        return None
    series = list(series)
    if not series:
        return None
    # a station's members each read their own inputs (an lvrank window each)
    points = (list((params or {})[STATION_KEY].get("member_params") or [])
              if is_station(params) else [params])
    why = None
    try:
        for p in points:
            why = fs.input_block(_inputs(family, p), str(series[-1][0]))
            if why:
                break
    except Exception as exc:                            # noqa: BLE001
        why = f"rule inputs unreadable: {type(exc).__name__}: {exc}"[:300]
    return f"rule input: {why}" if why else None


def forward_inputs(family: str, params: Mapping) -> tuple:
    """CL-663 (R-CL486-2 as RULED): every aux input a forward leg of `family`
    reads under `params` — a station's members each read their own — as
    `family_scope.RuleInput`s, de-duplicated by name. Built by the same call
    the freshness block reads (`_inputs`), so the consumed-inputs record holds
    exactly what the step consumed. Empty for a family that reads none."""
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station
    if family not in fs.AUX_FED_FAMILIES:
        return ()
    points = (list((params or {})[STATION_KEY].get("member_params") or [])
              if is_station(params) else [params])
    seen, out = set(), []
    for p in points:
        for x in _inputs(family, p):
            if x.name not in seen:
                seen.add(x.name)
                out.append(x)
    return tuple(out)


def frozen_index(frozen_path) -> dict:
    """leg key -> its `t0_frozen` row. Read once per run by the T1 runner, which
    holds a leg whose runtime params differ from the pin (CL-663)."""
    return {r["strategy_id"]: r for r in _read_jsonl(frozen_path)
            if r.get("strategy_id")}


def _read_jsonl(path) -> list:
    p = pathlib.Path(path)
    if not p.exists():
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(p)


def _append(path, row) -> None:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def freeze_params(frozen_path, strategy_id: str, family: str,
                  instrument: str, params: Mapping,
                  spec_hash: str) -> Mapping:
    """First sight freezes; every later call COMPARES and refuses drift.

    The convention table a strategy was spawned from may change later —
    the frozen copy is what the strategy IS, and a mismatch is a parity
    defect, not an update."""
    for row in _read_jsonl(frozen_path):
        if row["strategy_id"] == strategy_id:
            if row["params"] != dict(params) or \
                    row["spec_hash"] != spec_hash:
                raise ParityDefect(
                    f"{strategy_id}: runtime spec drifted from the "
                    f"frozen copy (frozen {row['params']}/"
                    f"{row['spec_hash']}, offered {dict(params)}/"
                    f"{spec_hash}). The recipe is frozen; the defect is "
                    "filed against the runner and its inputs.")
            return row
    row = {"strategy_id": strategy_id, "family": family,
           "instrument": instrument, "params": dict(params),
           "spec_hash": spec_hash}
    _append(frozen_path, row)
    return row


def run_parity(parity_path, frozen_path, *, strategy_id: str,
               family: str, instrument: str, params: Mapping,
               spec_hash: str, series: Sequence,
               lessons_path=None, run_on: str = None,
               tail_exclusion: Optional[Mapping] = None,
               input_rewrites: Optional[Sequence[Mapping]] = None) -> dict:
    """One strategy's parity run on one series snapshot.

    `input_rewrites` (CL-663, R-CL486-2 as RULED) is
    `consumed_inputs.rewrites` for this leg's aux inputs: every consumed input
    date whose value now differs from the value first consumed. Carried onto
    the row, so a flip T0 calls a data revision can be read against the input
    that moved (the peer set, VIX) rather than only the price. Shadow: it
    changes no verdict. Omitted when empty, so every other row is unchanged.

    `tail_exclusion` (CL-482, 2026-11-03) is `forward_series.ForwardSeries.
    record()` for the series in hand: R-TB-4's exclusion of the incomplete
    newest bar, carried onto the row so it is visible rather than silent. The
    runner passes the KEPT bars as `series`; this function never slices.
    Omitted when None, so every row on disk before it reads unchanged."""
    frozen = freeze_params(frozen_path, strategy_id, family, instrument,
                           params, spec_hash)
    # F102 (CL-348): a station's signal is p̄, the judged object's own
    # averaged position, bar for bar (`averaged_position.station_positions`
    # calls the shipped station arithmetic). The flip compare below is exact:
    # the same members on the same bars give the same float, and JSON
    # round-trips a float exactly, so a recorded p̄ that differs on
    # recomputation is a restatement as surely as a flipped bit is.
    from adaptive_apex.testing.averaged_position import (
        is_station, station_positions)
    if is_station(frozen["params"]):
        signals = station_positions(frozen["family"], frozen["params"], series)
    else:
        signals = _rule_signals(frozen["family"], frozen["params"], series)
    if not signals:
        raise ParityDefect(f"{strategy_id}: the rule produced no "
                           "signals — nothing to be in parity with")
    dates = sorted(signals)
    data_date = dates[-1]

    # data-revision check: recorded history must still be true today
    _own = [r for r in _read_jsonl(parity_path)
            if r["strategy_id"] == strategy_id]
    prior = {r["data_date"]: r["signal"] for r in _own}
    #: the newest ROW per data date, same last-wins convention as `prior`
    #: and as c34's own ordering. Needed because a supersede must compare
    #: against the recorded VERDICT, not only the recorded signal.
    prior_rows = {r["data_date"]: r for r in _own}
    if VERDICT_SCOPE not in VERDICT_SCOPES:
        raise ParityDefect(f"VERDICT_SCOPE {VERDICT_SCOPE!r} is not one of "
                           f"{VERDICT_SCOPES}")
    # CL-490 (R-CL490-1): every recorded date the recomputed series still
    # carries, unless the one-word revert restores the retired window.
    checked = (dates[-REVISION_WINDOW:] if VERDICT_SCOPE == "window"
               else sorted(d for d in prior if d in signals))
    flips = []
    for d in checked:
        if d in prior and prior[d] != signals[d]:
            flips.append({"date": d, "recorded": prior[d],
                          "recomputed": signals[d]})
    verdict = "PARITY_OK" if not flips else "DEFECT_DATA_REVISION"
    if flips and lessons_path is not None:
        # F20 (2026-09-28) filed this through the shared dedupe rule, which
        # works: every id minted since reads REAL once and SEEN after.
        #
        # F32b (2026-10-01): the ID IS KEYED ON THE FLIPPED DATE. Keyed on
        # the run day it minted a NEW id every cycle, and the dedupe could
        # not collapse ids that are genuinely different - measured, 427
        # data_revision rows across 15 ids for ONE flip on 2026-09-11, one
        # of them filed 88 times. One revision event is now ONE lesson
        # however many cycles run, and a second revision on a different
        # date gets its own lesson rather than being averaged into a count.
        #
        # THE LESSON'S `date` STAYS THE DETECTION DATE and is deliberately
        # NOT moved back to the flip date. `lesson_resolution` closes a
        # data_revision lesson on a parity row whose `data_date` is AFTER
        # the lesson's, and the revision window is REVISION_WINDOW bars, so
        # a flip discovered late would be closed by PARITY_OK rows written
        # before anyone noticed it. The id carries the identity; the date
        # carries when the estate learned.
        from adaptive_apex.testing.lesson_filing import file_lesson
        for flip in flips:
            file_lesson(str(lessons_path), {
                "lesson_id": f"T0-PARITY-{strategy_id}-{flip['date']}",
                "kind": "REAL", "date": data_date,
                "flipped_on": flip["date"],
                "source": "t0_parity (filed against the runner and the "
                          "data, never the recipe)",
                "strategy_id": strategy_id, "cause": "data_revision",
                "statement": (f"[REAL] {strategy_id}: the recorded signal "
                              f"for {flip['date']} flipped on recomputation "
                              f"({flip['recorded']} -> {flip['recomputed']}); "
                              f"{len(flips)} flipped "
                              + (f"inside the {REVISION_WINDOW}-bar window"
                                 if VERDICT_SCOPE == "window" else
                                 f"across the {len(checked)} recorded "
                                 "signal(s) checked")
                              + f" as of {data_date}")[:400]},
                on=run_on or data_date)
    existing = prior_rows.get(data_date)
    row = {"strategy_id": strategy_id, "data_date": data_date,
           "signal": signals[data_date], "spec_hash": spec_hash,
           "verdict": verdict, "flips": flips}
    # R-CL490-2 (addendum 1052): the verdict's declared print domain, on the
    # verdict's own row, so a leg outside it is NAMED, never scored silently.
    domain = verdict_domain(series)
    row["domain"] = domain
    if tail_exclusion is not None:
        row["tail_exclusion"] = dict(tail_exclusion)
    if input_rewrites:
        row["input_rewrites"] = [dict(r) for r in input_rewrites][:50]
    if run_on:
        # WHEN THE CHECK RAN, as distinct from which data it covered. The
        # row carried only `data_date`, which conflated the two: a parity
        # verdict is a statement about a RUN, not about a bar.
        row["checked_on"] = str(run_on)
    if existing is None:
        _append(parity_path, row)
    elif str(existing.get("verdict")) != str(verdict):
        # A LATER RUN REACHED A DIFFERENT VERDICT for a date already on the
        # ledger — normally because a re-base changed what the recorded
        # history says, so the flip this row was filed for no longer
        # exists. Appended, never edited (the ledger is append-only and the
        # stale verdict stays true of the day it was reached).
        #
        # THE SIGNAL IS CARRIED OVER UNCHANGED, DELIBERATELY. `signal` is
        # the point-in-time record of what the rule produced when this date
        # was the newest bar, and the flip detection compares against it.
        # Rewriting it here would let every vendor restatement heal itself
        # on the next run and would erase the evidence that one happened.
        row["signal"] = existing.get("signal")
        row["supersedes"] = {
            "previous_verdict": existing.get("verdict"),
            "previous_checked_on": existing.get("checked_on"),
            "signal_carried_over": existing.get("signal"),
            "why": ("a later parity run on the same data date reached a "
                    "different verdict; the signal is the point-in-time "
                    "record and is never rewritten here — only "
                    "scripts/t0_rebase.py changes a recorded signal, and "
                    "that is an operator act"),
        }
        _append(parity_path, row)
    # An IDENTICAL verdict appends nothing, so re-running inside a day never
    # stacks duplicates — which is what the original guard was protecting
    # and what this keeps.
    streak = sum(1 for r in _read_jsonl(parity_path)
                 if r["strategy_id"] == strategy_id
                 and r["verdict"] == "PARITY_OK")
    return {"strategy_id": strategy_id, "data_date": data_date,
            "signal": signals[data_date], "verdict": verdict,
            "flips": flips, "parity_streak": streak, "domain": domain}
