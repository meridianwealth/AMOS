"""Where each F04 family may be tried — mechanism and data, per cell (CL-11, CL-23).

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-11 (RULED 2026-10-12, ledger
addendum 665): the four implemented non-price families enter the hunt, *"each
tried only where its mechanism applies and its data exists — a leader paired
only with what it can plausibly lead, volume only where volume is reported —
never universe-wide"*, and *"a stale feed waits by CL-41's data-requirement
route with the data it needs written down"*. CL-23 (same sitting): the
volatility risk premium enters *"as a spot timing rule on an index"* and low
volatility *"as a long-only ranking over Sharia-PASS instruments"*. Nothing
scoped a family by instrument: every family ran on every cell
(`scripts/loop_background.py` `run_cell_pipeline`), and the library's
candidates bake one instrument in — `volume_spike` reads SPY's volume for any
instrument, `lead_lag` reads Bitcoin's price for USDSEK. Its break test
measured the cost: universe-wide admission cuts the existing families'
discoveries 0.358 -> 0.304, the scoped form to 0.343 (`artifacts/f04_rulings_2026-10-09/`).

WHAT IT DECIDES, PER (family, instrument, interval)
====================================================
* every F04 family runs at 1d ONLY — each reads a DAILY non-price series
  (hash rate, NYSE TRIN, the VIX, daily volume, a monthly-rebalanced
  ranking); on an intraday bar the rule's date lookup would read nothing and
  hold flat, a silent non-test.
* `aux_trend`     — Bitcoin only (blockchain.info serves BITCOIN hash rate).
* `lead_lag`      — a crypto follower, never Bitcoin itself; the leader is
  Bitcoin read from the ESTATE'S OWN maintained daily cache, not the frozen
  `artifacts/leader_prices_raw.csv`.
* `aux_extreme`   — a US-listed equity (TRIN is NYSE breadth).
* `volume_spike`  — the instrument's OWN volume (Gervais, Kaniel & Mingelgrin
  2001; Kaniel, Ozoguz & Starks 2012 define "high volume" against the stock's
  own history), read from its daily OHLCV companion; never another ticker's.
* `vrp_timing`    — a US equity index the screen PASSES (SPUS.US, HLAL.US,
  ISUS.LSE): the VIX is S&P 500 implied volatility. The rule reads the
  PREVIOUS day's VIX: the VIX closes 16:15 ET, after the US close, and after
  London's.
* `low_vol_rank`  — a single-company equity the screen PASSES, ranked against
  its PASS single-company peers with daily history; at least `MIN_PEERS`.
* `rsi2_trend` (CL-473, 2026-11-02) — daily, an equity only
  (`SWING_FAMILIES`). It reads closes only; no feed, so nothing parks.
* `intraday_momentum` (CL-517, 2026-11-03) — 15m only, on any venue whose
  trading day the estate owns (`INTRADAY_FAMILIES`); the cell's symbol and
  interval are injected, because the rule decides on its venue's day.

WHAT A STALE FEED DOES. A feed older than `STALE_DAYS` calendar days at the
cell's data date PARKS the cell under `data_gaps.AUX_FEED` with the feed and
its producer named (`creation_gate.park_aux`) — it is never run on a frozen
series, and never marked done, so it is asked again when the feed moves.

R1 PROVENANCE. `STALE_DAYS` 7: CHOSEN A PRIORI — a daily series misses at
most a weekend plus a holiday; a week is the first gap that cannot be a
calendar. `MIN_PEERS` 10: CHOSEN A PRIORI — a quintile of fewer than ten names
is one or two instruments, a coin toss rather than a ranking. The VRP index
list and the scopes are R-F04-6, self-resolved and PROVISIONAL.

DETERMINISM: the cell's data date is threaded in; no clock, no randomness.
"""

from __future__ import annotations

import csv
import math
import os
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Mapping, Optional, Tuple

from adaptive_apex.data_vendors.routing import CRYPTO, EQUITY, FX, asset_class_of
from adaptive_apex.research import rule_library as _rule_library

#: CL-473 (F04, 2026-11-02): the swing-horizon family, scoped here so the
#: loop's existing F04 path (the gate, the cross-rule pool, the withholding
#: when F04 is unavailable) carries them with no new branch.
#:   * daily only: the published rules are daily-bar rules, and the gap they
#:     close is the 1-to-10-DAY horizon on daily bars;
#:   * an EQUITY only (stocks and ETFs, any listing). The grade-A support for
#:     daily reversal is index autocorrelation turning negative after 2000,
#:     tied to indexing (Baltussen, van Bekkum & Da 2019, JFE). For the largest
#:     coins the grade-A evidence is daily MOMENTUM, not reversal (Zaremba et
#:     al. 2021, IRFA). FX technical edges are temporary and found in immature
#:     markets (Hsu, Taylor & Wang 2016, JIE). R-CL473-3, self-resolved and
#:     PROVISIONAL. A commodity ETF listed as an equity (GLD) is inside: the
#:     asset class is the vendor's, read and never guessed.
SWING_FAMILIES = ("rsi2_trend",)
#: CL-517 (F131, 2026-11-03): the first SUB-DAY family, scoped here for the
#: same reason the swing family is: the loop's F04 path carries its scope and
#: its injected parameters with no new branch.
#:   * 15m only. Its published windows are 30 minutes, and a hold shorter than
#:     two bars cannot be held at all (the decision after the entry is already
#:     the exit; `intraday_session.decision_roles` refuses it), so 1h, 4h and
#:     8h are out by construction, never by preference.
#:   * every instrument whose VENUE has a trading day the estate owns
#:     (`intraday_session.SessionClock`: an exchange session, the ruled FX day,
#:     the UTC day); any other suffix is refused, never given guessed hours.
#:   * which venue the family is HUNTED on is Hussain's (CL-517 ruling (a)),
#:     RULED 2026-11-03 (R-CL517-1, ledger addendum 1056): the IBKR FX pairs
#:     and US equities, the US names only on a measured quote spread, spot
#:     gold declared second. The scope is DATED DATA in
#:     `config/intraday_scope.yaml` (`research/intraday_scope.py`), never code.
INTRADAY_FAMILIES = ("intraday_momentum",)
INTRADAY_INTERVALS = ("15m",)
#: CL-570, CL-571 (R-CL570-1, R-CL571-1, ledger addenda 1083 and 1085): the families that read a finished
#: bar's open, high and low through `series/range_input.py`. EMPTY BY RULING: neither act admits a family.
#: Each owes its own dated admission under addendum 533 R2 and R3 and CL-254's bar, with the venue
#: comparison repeated on its own names, and `tests/test_cl570_range_input.py` holds that.
#: ~~EMPTY BY RULING~~ `nr7_close` is the first, by its own dated admission (CL-577, 2026-11-06): the venue
#: comparison on its own names reads 4.5% on equities and refused it on crypto (14.53% against 14.2%).
RANGE_FAMILIES = ("nr7_close",)
#: CL-577 (F142, R-CL577-1): the families the rule programme admitted, each scoped by its own entry in
#: `rule_library.ADMITTED_SCOPE`, riding the F04 path as the swing and intraday families do.
PROGRAMME_FAMILIES = _rule_library.ADMITTED
F04_FAMILIES = ("aux_trend", "lead_lag", "aux_extreme", "volume_spike",
                "vrp_timing", "low_vol_rank") + SWING_FAMILIES + INTRADAY_FAMILIES + PROGRAMME_FAMILIES
#: CL-576 (F142, R-CL576-1, self-resolved under R-CL577-1, provisional): which asset class a family is NOT hunted
#: on, whatever the F04 state could be built. Seasonality comes off FX: the sources on currencies read the turn of
#: the month LOWER (Kumar 2018; a TOM anomaly reversed in the rand, 2024), so the equity window has no sign to test
#: there, and 184 of the 717 FX quarters the clock reader can measure read a day off, 27 more mixed, which moves
#: this window by the day it is about. It stays on crypto as a counted test: Kumar 2022 (Managerial Finance) reads
#: it positive on three coins, 2015 to 2021, in an abstract. No judged pass stands on a removed cell.
OUT_OF_CLASS = {"seasonality": (FX,)}
#: F89 / CL-569 (R-F89-2, provisional): a calendar window is a DAILY bet, so its
#: family is hunted on daily bars only. On a true calendar window the sub-day
#: returns correlate 0.84 to 0.99 with the daily window on equities and crypto,
#: on the same two turns a month and about a fifth of the history: each sub-day
#: cell would be another look at one bet, not another bet. Derived from data,
#: `research/R-F89-seasonality-window.md`. Not an F04 family: it reads no feed,
#: and its other gates do not change.
DAILY_ONLY_FAMILIES = ("seasonality",)
STALE_DAYS = 7
MIN_PEERS = 10
VRP_INDEX = ("SPUS.US", "HLAL.US", "ISUS.LSE")
LEADER = "BTC-USD.CC"

#: The feed each family reads, and who produces it. ~~"none" is a finding:
#: the CSV was written once and nothing in the tree refreshes it.~~
#: *(Struck 2026-10-19, F14 / CL-10, CL-214: both feeds now have a producer,
#: `data_vendors/aux_feeds.py`, run at the creation loop's sweep start; it
#: writes under data/aux and leaves the artifacts originals frozen.)*
FEEDS = {
    "aux_trend": ("hash-rate", "data/aux/onchain_series.csv",
                  "data_vendors/aux_feeds.py (produce_onchain), at the "
                  "creation loop's sweep start"),
    "aux_extreme": ("trin", "data/aux/breadth_series.csv",
                    "data_vendors/aux_feeds.py (produce_breadth over "
                    "scripts/build_breadth_series.py), at the creation "
                    "loop's sweep start"),
    "vrp_timing": ("vix", "data/loop_state/cross_asset_panel.json",
                   "the cross-asset loop (scripts/cross_asset_loop.py), "
                   "under the daemon manager"),
}


def out_of_interval(family: str, interval: str) -> Optional[str]:
    """Why `family` may not run at `interval`, or None. Holds whether or not
    the F04 state could be built, because the bound is not an F04 rule."""
    if family in DAILY_ONLY_FAMILIES and interval != "1d":
        return (f"{family} is a daily calendar window (CL-569); a {interval} "
                "cell would be another look at the same bet")
    return None


def out_of_class(family: str, sym: str) -> Optional[str]:
    """Why `family` may not run on this asset class, or None (CL-576). Holds whether or not the F04 state could
    be built, as `out_of_interval` does."""
    cls = asset_class_of(sym)
    if cls in OUT_OF_CLASS.get(family, ()):
        return (f"{family} is not hunted on {cls} (CL-576): the sources on that market read the window's sign "
                "the other way, and its stamps sit a day off")
    return None


@dataclass(frozen=True)
class Scope:
    applies: bool
    reason: str
    params: Mapping = None            # overrides of the candidate's params
    stale_feed: Optional[Tuple[str, str, str, str]] = None   # name, last, path, producer


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days


def _stem(sym: str) -> str:
    return sym.replace("/", "-").replace(".", "_")


def read_closes(path: str) -> List[Tuple[str, float]]:
    out = []
    if not os.path.exists(path):
        return out
    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(path, "utf-8") as fh:
        for row in csv.reader(fh):
            if len(row) < 2:
                continue
            try:
                v = float(row[1])
            except ValueError:
                continue
            if v > 0:
                out.append((row[0][:10], v))
    return out


def read_volume(path: str) -> Dict[str, float]:
    out: Dict[str, float] = {}
    if not os.path.exists(path):
        return out
    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(path, "utf-8") as fh:
        rd = csv.DictReader(fh)
        for row in rd:
            try:
                v = float(row.get("volume") or 0)
            except ValueError:
                continue
            if v > 0:
                out[(row.get("date") or "")[:10]] = v
    return out


def low_vol_membership(series: Mapping[str, List[Tuple[str, float]]], *,
                       n: int, q: float) -> Dict[str, Dict[str, int]]:
    """CAUSAL bottom-quantile membership by trailing volatility.

    On each date, every instrument with at least `n` returns ending AT that
    date is ranked by the standard deviation of those `n` log returns; the
    lowest `max(1, floor(q * count))` read 1. A date with fewer than
    `MIN_PEERS` ranked instruments reads nothing (the rule holds). Uses only
    returns up to and including the date, and the rule ACTS at that close,
    earning from the next bar — the loop's own timing.
    """
    vols: Dict[str, Dict[str, float]] = {}
    for sym, s in series.items():
        r = [math.log(s[i][1] / s[i - 1][1]) for i in range(1, len(s))]
        if len(r) < n:
            continue
        c1 = c2 = 0.0
        out: Dict[str, float] = {}
        for i, x in enumerate(r):
            c1 += x
            c2 += x * x
            if i >= n:
                y = r[i - n]
                c1 -= y
                c2 -= y * y
            if i >= n - 1:
                var = max(c2 / n - (c1 / n) ** 2, 0.0)
                out[s[i + 1][0]] = math.sqrt(var)
        vols[sym] = out
    by_date: Dict[str, List[Tuple[float, str]]] = {}
    for sym, dv in vols.items():
        for d, v in dv.items():
            by_date.setdefault(d, []).append((v, sym))
    member: Dict[str, Dict[str, int]] = {s: {} for s in vols}
    for d, rows in by_date.items():
        if len(rows) < MIN_PEERS:
            continue
        rows.sort()
        k = max(1, int(q * len(rows)))
        low = {sym for _, sym in rows[:k]}
        for _, sym in rows:
            member[sym][d] = 1 if sym in low else 0
    return member


class ScopeContext:
    """Built once per sweep: the PASS peers, the feeds' last dates, and the
    series the rules read, registered into the library's auxiliary store."""

    def __init__(self, *, root: str, pass_equities: Tuple[str, ...],
                 aux: Mapping[str, Mapping[str, float]],
                 vix: Mapping[str, float]):
        self.root = root
        self.pass_equities = tuple(sorted(pass_equities))
        self.aux = aux
        self.vix = dict(vix)
        self.feed_last = {
            "hash-rate": max(aux.get("hash-rate", {}) or [""]),
            "trin": max(aux.get("trin", {}) or [""]),
            "vix": max(self.vix or [""]),
        }
        self._volume: Dict[str, Dict[str, float]] = {}
        self._leader: Optional[List[Tuple[str, float]]] = None
        self._lowvol: Dict[tuple, Dict[str, Dict[str, int]]] = {}

    # -- data the rules read -------------------------------------------------
    def leader_series(self) -> List[Tuple[str, float]]:
        if self._leader is None:
            self._leader = read_closes(os.path.join(
                self.root, "data", "cache", f"{_stem(LEADER)}_daily.csv"))
        return self._leader

    def volume(self, sym: str) -> Dict[str, float]:
        if sym not in self._volume:
            self._volume[sym] = read_volume(os.path.join(
                self.root, "data", "cache", f"{_stem(sym)}_ohlcv.csv"))
        return self._volume[sym]

    def low_vol_n(self, n: int, q: float) -> Dict[str, Dict[str, int]]:
        if (n, q) not in self._lowvol:
            series = {s: read_closes(os.path.join(
                self.root, "data", "cache", f"{_stem(s)}_daily.csv"))
                for s in self.pass_equities}
            self._lowvol[(n, q)] = low_vol_membership(
                {s: v for s, v in series.items() if v}, n=n, q=q)
        return self._lowvol[(n, q)]

    def intraday_scope(self):
        """CL-517: the sub-day family's venue scope, loaded once."""
        if getattr(self, "_intraday", None) is None:
            from adaptive_apex.research import intraday_scope as _isc
            self._intraday = _isc.load(self.root)
        return self._intraday

    # -- the decision ----------------------------------------------------------
    def decide(self, family: str, sym: str, interval: str,
               data_date: str) -> Scope:
        why = out_of_interval(family, interval)     # F89 / CL-569
        if why:
            return Scope(False, why)
        why = out_of_class(family, sym)     # CL-576
        if why:
            return Scope(False, why)
        if family not in F04_FAMILIES:
            return Scope(True, "not an F04 family: unscoped, as before")
        if family in INTRADAY_FAMILIES:
            if interval not in INTRADAY_INTERVALS:
                return Scope(False, f"{family} holds 30 minutes (CL-517): a "
                                    f"{interval} bar cannot carry a hold of two "
                                    "bars inside it")
            from adaptive_apex.research.intraday_session import SessionClock
            if SessionClock(sym).kind is None:
                return Scope(False, f"{family}: no trading day is owned for "
                                    f"{sym}'s venue (intraday_session)")
            # R-CL517-1 (ledger addendum 1056): the VENUE scope is dated data,
            # `config/intraday_scope.yaml`, read once per context
            state, why, _cls = self.intraday_scope().decide(sym)
            if state != "IN":
                return Scope(False, f"{family}: {why}")
            return Scope(True, f"{family}: a {interval} cell; {why}",
                         cell_params(family, sym, interval))
        if family in PROGRAMME_FAMILIES:    # CL-577: the rule's own admitted cells, then the input it reads
            why = _rule_library.pause_reason(family, data_date)    # CL-614: a paused family spends no look
            if why:
                return Scope(False, why)
            why = _rule_library.scope_refusal(family, asset_class_of(sym), sym, interval)
            if why:
                return Scope(False, why)
            if family not in RANGE_FAMILIES:
                return Scope(True, f"{family}: an admitted cell (R-CL577-1)",
                             cell_params(family, sym, interval))
        if family in RANGE_FAMILIES:
            from adaptive_apex.series import range_input as _ri
            verdict = _ri.scope(sym, interval)
            if not verdict.open:
                return Scope(False, f"{family}: {verdict.reason}")
            return Scope(True, f"{family}: {verdict.reason}",
                         cell_params(family, sym, interval))
        if family in SWING_FAMILIES:
            if interval != "1d":
                return Scope(False, f"{family} is a daily swing rule (CL-473); "
                                    f"not applicable at {interval}")
            if asset_class_of(sym) != EQUITY:
                return Scope(False, f"{family}: an equity only (R-CL473-3: "
                                    "daily reversal is an index-era equity "
                                    "effect; large coins show daily momentum)")
            return Scope(True, f"{family}: a daily equity cell")
        if interval != "1d":
            return Scope(False, f"{family} reads a daily non-price series; "
                                f"not applicable at {interval}")
        cls = asset_class_of(sym)
        if family == "aux_trend":
            if not sym.upper().startswith("BTC-USD"):
                return Scope(False, "aux_trend reads BITCOIN hash rate: "
                                    "Bitcoin only")
            return self._fresh(family, data_date, cell_params(family, sym, interval))
        if family == "lead_lag":
            if cls != CRYPTO or sym.upper().startswith("BTC-USD"):
                return Scope(False, "lead_lag: a crypto follower of Bitcoin "
                                    "only, never Bitcoin itself")
            lead = self.leader_series()
            last = lead[-1][0] if lead else ""
            if not last or _days(last, data_date) > STALE_DAYS:
                return Scope(False, "lead_lag leader stale", stale_feed=(
                    f"px.{LEADER}", last or "absent",
                    f"data/cache/{_stem(LEADER)}_daily.csv",
                    "the market-data cache (eodhd daily)"))
            return Scope(True, f"leader {LEADER} from the estate's cache",
                         cell_params(family, sym, interval))
        if family == "aux_extreme":
            if cls != EQUITY or not sym.upper().endswith(".US"):
                return Scope(False, "aux_extreme reads NYSE breadth (TRIN): "
                                    "US-listed equities only")
            return self._fresh(family, data_date, cell_params(family, sym, interval))
        if family == "volume_spike":
            vol = self.volume(sym)
            if not vol:
                return Scope(False, "volume_spike: no own daily volume "
                                    "reported for this instrument")
            last = max(vol)
            if _days(last, data_date) > STALE_DAYS:
                return Scope(False, "volume stale", stale_feed=(
                    f"vol.{sym}", last, f"data/cache/{_stem(sym)}_ohlcv.csv",
                    "data_vendors/aux_feeds.py (produce_own_volume) over the "
                    "market-data cache (eodhd OHLCV)"))
            return Scope(True, "own daily volume", cell_params(family, sym, interval))
        if family == "vrp_timing":
            if sym.upper() not in VRP_INDEX:
                return Scope(False, f"vrp_timing: a US equity index that "
                                    f"passes the screen only {VRP_INDEX}")
            return self._fresh(family, data_date, cell_params(family, sym, interval))
        if family == "low_vol_rank":
            if sym not in self.pass_equities:
                return Scope(False, "low_vol_rank: a Sharia-PASS equity only")
            if len(self.pass_equities) < MIN_PEERS:
                return Scope(False, f"low_vol_rank: {len(self.pass_equities)} "
                                    f"PASS peers < {MIN_PEERS}")
            return Scope(True, f"ranked among {len(self.pass_equities)} PASS "
                               "equities", cell_params(family, sym, interval))
        raise AssertionError(family)

    def _fresh(self, family: str, data_date: str, params) -> Scope:
        name, path, producer = FEEDS[family]
        last = self.feed_last.get(name) or ""
        if not last or _days(last, data_date) > STALE_DAYS:
            return Scope(False, f"{name} feed stale", stale_feed=(
                name, last or "absent", path, producer))
        return Scope(True, f"{name} current to {last}", params)


def pass_equities(universe: Mapping[str, list], register: Mapping) -> Tuple[str, ...]:
    """Every SINGLE-COMPANY equity in the merged universe the screen PASSES
    (screened, never 'compliant'), by `screening_stage.resolve` — the
    creation gate's own reading, so the two cannot disagree.

    A row is a single company when it carries a `sector`: the universe tags
    companies so and no fund. FUNDS ARE EXCLUDED because the anomaly is a
    cross-section of STOCKS (Ang et al. 2006; Baker-Bradley-Wurgler 2011):
    found by running it, a peer set with GLD, BAR and CEF in it ranks gold
    lowest on most dates and turns the rule into "hold gold"."""
    from adaptive_apex.research import screening_stage as ss
    out = []
    # CL-1441: a bare register key speaks for a listing only where it is the one
    # listing of its base in this universe
    listings = {str(s.get("symbol") or "").strip() for specs in universe.values()
                for s in (specs or ()) if isinstance(s, dict)}
    for specs in universe.values():
        for spec in specs or ():
            sym = str(spec.get("symbol") or "").strip()
            if not sym or asset_class_of(sym) != EQUITY or "sector" not in spec:
                continue
            if ss.resolve(sym, spec, register=register,
                          listings=listings).status == ss.PASS:
                out.append(sym)
    return tuple(sorted(set(out)))


def live_vix(root: str = None) -> Dict[str, float]:
    """VIX closes from the cross-asset panel the loop keeps current, read
    through the panel's OWN contract-checked reader
    (`runtime/cross_asset_panel.load`), never a second parse. A panel that
    fails its contract reads empty, and vrp_timing then parks as stale."""
    from adaptive_apex.runtime import cross_asset_panel as cap
    try:
        rows = cap.load() if root is None else cap.load(
            cap.pathlib.Path(root) / "data" / "loop_state"
            / "cross_asset_panel.json")
    except Exception:                                   # noqa: BLE001
        return {}
    out = {}
    for r in rows:
        try:
            out[str(r["ts"])[:10]] = float(r["vix"])
        except (KeyError, TypeError, ValueError):
            continue
    return out


_PRISTINE: Dict[str, tuple] = {}


def apply_grid(rs, family: str, params: Optional[Mapping]) -> None:
    """Scope a family's WHOLE grid to this cell, from a pristine copy.

    The judge reads `rs.GRIDS[family]` as the SPA model set and the deflation
    basis, so scoping only the candidate would leave its neighbours reading
    the library's baked instrument (SPY's volume, a frozen leader column) —
    a model set about another instrument. Every point gets the cell's
    overrides; `params` None restores the library's own grid. Always rebuilt
    from the pristine copy, so no cell can inherit another cell's scope.
    """
    if family not in _PRISTINE:
        grid, cand = rs.GRIDS[family]
        _PRISTINE[family] = ([dict(g) for g in grid], dict(cand))
    grid, cand = _PRISTINE[family]
    if not params:
        rs.GRIDS[family] = ([dict(g) for g in grid], dict(cand))
        return
    rs.GRIDS[family] = ([{**g, **params} for g in grid], {**cand, **params})


def scoped_candidate(rs, family: str, params: Optional[Mapping]) -> dict:
    """The candidate `apply_grid` WOULD set for `family` on a cell, read
    without setting it (CL-219: the judge's cross-rule pool asks for every
    other admitted rule's candidate while the current cell's scope is the one
    applied). Built from the pristine copy where one exists, because
    `rs.GRIDS[family]` may still hold the last cell's scope."""
    if family in _PRISTINE:
        cand = dict(_PRISTINE[family][1])
    else:
        cand = dict(rs.GRIDS[family][1])
    return {**cand, **dict(params)} if params else cand


def cell_convention(rs, family: str, sym: str, interval: str,
                    versions: Optional[Mapping] = None, on: Optional[str] = None):
    """The convention the cell (sym, interval) is JUDGED on: the version in force
    for `family` with the cell's scope (`cell_params`) merged into its candidate
    and every grid point. CL-671 (F17, 2026-11-12).

    The one creation-side answer read by every cell path in the loop (the judge's
    sweep grid, the cell's candidate, the cross-rule pool), and the same point the
    forward derives (`averaged_position.derived_params`), so intake's comparison
    holds at every version and not only at version 1. The book is read from the
    pristine copy where one exists, so a scope `apply_grid` left on `rs.GRIDS`
    for another cell cannot reach this one. Composes the two owners and copies
    neither: `cell_params` for the scope, `family_convention.convention` for the
    version.

    `on` (F17 / CL-1624): the run day, so the version is the one IN FORCE on it, the
    day the forward and the mechanism check read; None is the newest, as before."""
    from adaptive_apex.research import family_convention as fc
    if family in _PRISTINE:
        book = {family: _PRISTINE[family]}
    elif family in rs.GRIDS:
        book = {family: rs.GRIDS[family]}
    else:
        book = {}
    return fc.convention(family, book, versions, over=cell_params(family, sym, interval), on=on)


def scoped_grid(rs, family: str, params: Optional[Mapping]) -> List[dict]:
    """The grid `apply_grid` WOULD set for `family` on a cell, read without
    setting it — R-F08-2 limit (i) reads the earlier looks' effective breadth
    from it. From the pristine copy where one exists, like `scoped_candidate`."""
    grid = (_PRISTINE[family][0] if family in _PRISTINE
            else rs.GRIDS[family][0])
    return [{**g, **dict(params)} if params else dict(g) for g in grid]


def register_sweep_series(rs, ctx: "ScopeContext") -> Dict[str, int]:
    """Once per sweep: the live VIX, the cached leader, and the low-volatility
    panels for every grid window, into the rules' auxiliary store. Returns
    what was registered, for the sweep log."""
    out = {}
    if ctx.vix:
        rs.register_aux("vix", ctx.vix)
        out["vix"] = len(ctx.vix)
    lead = ctx.leader_series()
    if lead:
        rs.register_aux(f"px.{LEADER}", dict(lead))
        out[f"px.{LEADER}"] = len(lead)
    grid, _ = rs.GRIDS["low_vol_rank"] if "low_vol_rank" not in _PRISTINE         else _PRISTINE["low_vol_rank"]
    for n, q in sorted({(g["N"], g["q"]) for g in grid}):
        member = ctx.low_vol_n(n, q)
        for sym, m in member.items():
            rs.register_aux(f"lvrank.{sym}.{n}", m)
        out[f"lvrank.*.{n}"] = len(member)
    return out


#: CL-486 (F125, 2026-11-11): the families whose rule reads a series OTHER than
#: the price it trades, from the rules' auxiliary store. The first four read a
#: series the judge REGISTERS before judging (`register_sweep_series`, the gate's
#: per-cell volume); the last two read a column of the aux files `load_aux`
#: already holds, and are listed because the forward's freshness refusal covers
#: them too.
AUX_FED_FAMILIES = ("vrp_timing", "lead_lag", "low_vol_rank", "volume_spike",
                    "aux_trend", "aux_extreme")


def cell_params(family: str, sym: str, interval: str) -> Optional[dict]:
    """The overrides the scope injects into `family`'s candidate on the cell
    (sym, interval), or None for a family the scope does not parameterise.

    CL-486 (F125, 2026-11-11). ONE owner, read by `ScopeContext.decide` (the
    creation gate, which merges them through `apply_grid`) and by the forward
    stage (`averaged_position.forward_params`, through `scoped_candidate`), so a
    frozen strategy replays the point the judge ran and a later scope edit
    cannot reach one path and not the other — Breck et al. (2019)'s *"different
    code paths used for generation of training and serving data"*. A pure
    function of the cell: whether the cell is IN scope is `decide`'s question,
    never this one's."""
    if (family in INTRADAY_FAMILIES or family in PROGRAMME_FAMILIES
            or family in RANGE_FAMILIES):        # decide's own order
        return {"symbol": sym, "interval": interval}
    if family == "aux_trend":
        return {"series": "hash-rate"}
    if family == "aux_extreme":
        return {"series": "trin"}
    if family == "lead_lag":
        return {"leader": LEADER}
    if family in ("volume_spike", "low_vol_rank"):
        return {"ticker": sym}
    if family == "vrp_timing":
        return {}
    return None


@dataclass(frozen=True)
class RuleInput:
    """One auxiliary series a frozen rule reads: its store name, its rows (a
    date -> value map, or None for a file-fed column read as it stands), its
    newest date, and — when it could not be built — why, with its producer."""
    name: str
    rows: Optional[Mapping]
    last: str
    producer: str
    absent: Optional[str] = None
    register: bool = True


def forward_peers(root: str) -> Tuple[str, ...]:
    """The PASS single-company peers the low-volatility ranking is built over,
    from the same owners the creation loop reads: the merged universe
    (`prospecting/universe_files.load_universe`, the loop's own merge order)
    and the screening register (`screening_stage.read_register`). TODAY's set:
    for the dates the forward trades it is the point-in-time set; a change to
    an earlier date's membership is a restatement T0 names (R-CL486-2)."""
    from adaptive_apex.prospecting.universe_files import load_universe
    from adaptive_apex.research import screening_stage as ss
    try:
        register = ss.read_register(os.path.join(root, ss.REGISTER))
    except Exception:                                   # noqa: BLE001
        register = {}
    return pass_equities(load_universe(root), register)


def rule_inputs(family: str, params: Mapping, *, root: str,
                aux: Optional[Mapping] = None,
                peers: Optional[Tuple[str, ...]] = None) -> Tuple[RuleInput, ...]:
    """CL-486: the auxiliary series `family`'s rule reads under its FROZEN
    `params`, built by the producers the sweep uses (`ScopeContext`,
    `live_vix`), named by the params themselves — the ticker, the leader, the
    window — so the forward reads exactly what the judge registered for the
    cell. Never raises: an input that cannot be built is returned with
    `absent` set and its producer named. Empty for a family that reads no aux
    series. `aux` is the store as `load_aux` holds it (for the file-fed
    columns); `peers` overrides `forward_peers` (a test seam)."""
    if family not in AUX_FED_FAMILIES:
        return ()
    p = dict(params or {})
    ctx = ScopeContext(root=root, pass_equities=(), aux=aux or {}, vix={})
    out: List[RuleInput] = []

    def _input(name, rows, producer, register=True):
        rows = dict(rows or {})
        last = max(rows) if rows else ""
        out.append(RuleInput(name, rows if register else None, last, producer,
                             None if rows else "no rows", register))

    try:
        if family == "volume_spike":
            t = str(p.get("ticker") or "")
            _input(f"vol.{t}", ctx.volume(t) if t else {},
                   f"data/cache/{_stem(t)}_ohlcv.csv (the market-data cache, "
                   "eodhd OHLCV; aux_feeds.produce_own_volume)")
        elif family == "lead_lag":
            lead = str(p.get("leader") or "")
            rows = read_closes(os.path.join(root, "data", "cache",
                                            f"{_stem(lead)}_daily.csv")) if lead else []
            _input(f"px.{lead}", dict(rows),
                   f"data/cache/{_stem(lead)}_daily.csv (the market-data cache)")
        elif family == "vrp_timing":
            _input(str(p.get("vix", "vix")), live_vix(root),
                   FEEDS["vrp_timing"][1] + " (" + FEEDS["vrp_timing"][2] + ")")
        elif family == "low_vol_rank":
            t, n, q = str(p.get("ticker") or ""), p.get("N"), p.get("q")
            pe = tuple(sorted(peers if peers is not None else forward_peers(root)))
            if not t or n is None or q is None:
                rows = {}
            elif len(pe) < MIN_PEERS:
                out.append(RuleInput(f"lvrank.{t}.{n}", None, "", "the PASS peers",
                                     f"{len(pe)} PASS peers < {MIN_PEERS}"))
                return tuple(out)
            else:
                rows = ScopeContext(root=root, pass_equities=pe, aux={},
                                    vix={}).low_vol_n(n, q).get(t, {})
            _input(f"lvrank.{t}.{n}", rows,
                   "family_scope.low_vol_membership over the PASS peers' "
                   "cached daily closes")
        else:                                   # aux_trend, aux_extreme: file-fed
            name = str(p.get("series") or "")
            _input(name, (aux or {}).get(name, {}),
                   FEEDS[family][1] + " (" + FEEDS[family][2] + ")",
                   register=False)
    except Exception as exc:                            # noqa: BLE001
        out.append(RuleInput(f"{family}.inputs", None, "", "family_scope.rule_inputs",
                             f"unreadable: {type(exc).__name__}: {exc}"[:200]))
    return tuple(out)


def input_block(inputs, last_bar: str) -> Optional[str]:
    """Why a forward step on a series ending `last_bar` may not run, or None.

    An input that is absent, or whose newest date is more than `STALE_DAYS`
    calendar days before the series' newest bar, would make the rule hold its
    last reading or flat — a QUIET period that is really a missing input
    (CL-480's indistinguishable shape). The sweep PARKS such a cell; the
    forward BLOCKS the leg, named. `STALE_DAYS` is the scope's own bound, read,
    never a second number (R-CL486-3)."""
    for x in inputs:
        if x.absent:
            return f"{x.name} absent ({x.absent}); producer: {x.producer}"[:300]
        if last_bar and _days(x.last, last_bar) > STALE_DAYS:
            return (f"{x.name} stale: last {x.last}, series to {last_bar[:10]} "
                    f"(> {STALE_DAYS} days); producer: {x.producer}")[:300]
    return None


def register_rule_inputs(rs, inputs) -> Dict[str, object]:
    """Put each REGISTERED input into the rules' auxiliary store, exactly as the
    sweep does (`rs.register_aux`), and return the stored objects by name so a
    caller can check they survived (`load_aux` renews the store when an aux
    file changes, which would drop them)."""
    stored = {}
    for x in inputs:
        if x.register and x.rows:
            rs.register_aux(x.name, x.rows)
            stored[x.name] = rs.load_aux().get(x.name)
    return stored


#: ~~The library's specification file and its measured records — the two
#: owners of what the library LOOKED AT (instrument, family) and how many
#: configurations each look compared.~~ *(struck 2026-11-06, CL-575, R-CL575-1:
#: the library is retired and the looks are carried to one frozen record,
#: `research/library_retired.py`.)*


def prior_library_looks(root: str = ".") -> Dict[Tuple[str, str], List[Tuple[str, int]]]:
    """CL-11's ruled clause (4): *"every earlier look counts toward the
    multiple-testing bar"*. The library looked at some (family, instrument)
    pairs before the hunt admitted the family; those looks sit in the KC4
    pool as rows with NO family and NO instrument, so no family-keyed count
    can see them (`artifacts/f04_rulings_2026-10-09/` P2).

    Returned per (family, instrument stem): (strategy id, configurations
    compared), the count read from that strategy's own LAST post-test row
    (`measured.n_trials`, "counted from the trial series this run supplied,
    not declared"). A strategy with no record is counted as ONE look, never
    zero — an absence of the count is not a count of none.
    """
    # CL-575 (R-CL575-1): read from the frozen record, which keeps every family
    # so a later admission still finds its looks. A lost record RAISES
    # `library_retired.LibraryLooksLost`; before this it read as no looks.
    from adaptive_apex.research.library_retired import read_rows
    out: Dict[Tuple[str, str], List[Tuple[str, int]]] = {}
    for row in read_rows(root):
        fam = row["family"]
        if fam not in F04_FAMILIES:
            continue
        for name in row["instruments"]:
            out.setdefault((fam, name), []).append((row["strategy_id"], row["n_trials"]))
    return out


def prior_looks_for(table, family: str, sym: str) -> int:
    """Configurations the library already compared on this (family,
    instrument): what the cell's deflation count must carry."""
    stem = sym.upper().rsplit(".", 1)[0]
    return sum(n for _, n in table.get((family, stem), ()))
