"""The specification ensemble — average the variants, never pick the best.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's node: *"run the family's
fixed variant set on this instrument/bar size; average them into the single
entry/hold/exit carried forward; never pick the best"*, with triple-barrier
exits — *"k x recent volatility (Yang-Zhang on OHLC; Rogers-Satchell for 24/7
markets) + time barrier"*. Neither the averaging nor the barrier existed, and
the volatility estimators it names existed nowhere in the repo until
`stats/volatility` (this act).

WHY AVERAGE, IN ONE MEASURED SENTENCE
======================================
Picking the best of N variants is one more selection the deflation has to
price — R-CL-06 rules the sweep *"consumed as ensemble, never a pick"* — and
the estate's own within-family measurement (addendum 99) put median
within-family correlation at 0.729: variants are mostly one bet, so their
average keeps the family's signal while the SPREAD between them (timing luck)
partially cancels. ~~The average is taken over the variant RETURN streams,
which for the estate's long-only single-instrument rules is identical to
averaging their positions.~~ *(Struck 2026-10-20, fault CL-326, RULED by
Hussain in ledger addendum 814: true GROSS and false NET of cost. Averaging
net streams averages every member's charge, which is the mean member
turnover; the spec's station carries ONE averaged position forward and pays
c/2 · |Δp̄| on its changes, never more — two members turning in opposite
directions on one bar net out and pay nothing. 803 measured the difference
at +0.027 Sharpe at registered costs, +0.113 on BTC.)*

THE STATION, AS RULED (addendum 814) — `ensemble`
==================================================
`ensemble` takes every member's POSITION path (0/1 for the estate's long/flat
families), averages it into p̄, and returns the station's net stream with
`run_specifications.single_returns`' own alignment: the bar's log return is
earned on the position held the bar before, and a change costs c/2 per unit
of change. On a one-member station the stream IS `single_returns` (the
gate's S0); gross it IS the average of the members' gross streams (S1); net
it is never charged more than the average of net streams (S2).

The merge (`merge_members`): members whose GROSS development-span returns
correlate at or above `MERGE_LINE` are one bet. Ruled: the line 0.95, read on
the development span (addendum 814; 803 §6 measured the holdout's merge set a
quarter of the development span's, Jaccard 0.24, with the Fisher standard
error of ρ at the line 0.001–0.002, so the instability is non-stationarity and
the holdout must not be read). Linkage is COMPLETE (R-F12-B1, provisional):
every pair inside a merged member is at or above the line, so no merged member
holds a pair the line would not merge. A merged member's trial count is the
number of distinct `trial_clustering` clusters its members occupy
(`bet_trial_counts`, ruled 814). The average weights each MEMBER equally — the
object 803 measured and Hussain ruled — unless the build's pre-registered
challenger (one weight per merged member) earned adoption; `WEIGHTING` says
which, and `research/R-F12-station-build.md` §0 fixed the rule before the
measurement.

THE STATION'S RETURN AND CHARGE, AS RE-RULED 2026-11-17 (F12)
==============================================================
*Dated note, 2026-11-17 (session A8, F12-ENSEMBLE-STATION).* Two clauses
above are superseded by ruling, and kept as written for the record:

* **CL-362, RATIFIED (ledger 8e7c4dc9, "yes" to R-CL362-1 (a)):** the station
  earns the CONSTANT-MIX return ``ln(1 + p̄ · (e^r − 1))`` on the bar, not
  ``p̄ · r``. Identical at p̄ ∈ {0, 1} (computed exactly there, so a 0/1 path
  is ``single_returns`` bit for bit); between them the old form was biased by
  about ``½ p̄(1 − p̄)σ²`` a bar, a stream no book earns (Booth & Fama 1992;
  Merton 1969; measured on 135 cells, research/R-F12-station-four-step.md §8).
* **CL-361, RATIFIED (ledger 3070381a, "yes" to R-CL361-1 (a+)), replacing
  814's "c/2 x the change ... and never more":** each change d of p̄ is ONE
  order of value ``|d| x E``, E the station's OWN running equity at the start
  of the bar (the creation notional compounded by its own net stream, never
  the book's and never this bar's), charged at the cost the charge resolves
  for that order's own value (`charge.fraction`). A registry-priced cell
  resolves the registry per order (`cell_cost.RegistryCharge`; a two-point
  decomposition failed R8 and is not used). A cost with no size structure
  (`ProportionalCharge`, every cell the registry cannot price) charges
  ``c/2 · |d|`` exactly, which is the old arithmetic. With E frozen at the
  notional the charge is (a) (I6); it reads only past bars (I7).
* **The ruin floor** (`RUIN_FLOOR`) is part of (a+) as pre-registered and
  ratified (research/R-F12-station-four-step.md §9.1): an equity-dependent
  charge on a vanishing equity is undefined, so at or below the floor the
  station books the loss to the floor and earns nothing after.

`average_streams` keeps the old arithmetic — the mean of member return
streams — because 803 and the 772 table measured it and their records must
reproduce. It is not the station: net of cost it overcharges (CL-326).

WHAT "NEVER PICK THE BEST" MEANS MECHANICALLY
==============================================
`ensemble()` takes every variant's position path and has NO parameter for
weights, ranks or scores (its `weighting` chooses between two STRUCTURAL
rules — per member or per merged member — neither of which reads a return). Equal weight is not a modelling choice here — it is
the absence of the selection the rule forbids, and any performance-aware
weighting would be the pick re-entering through arithmetic.

Variants must be the family's PRE-REGISTERED set: the caller passes what the
grid produced, and a subset is refused unless every omission carries a reason
(a variant that failed to produce a series is a fact; a variant quietly
dropped is a pick).

THE TRIPLE BARRIER
===================
`triple_barrier_exit` answers, for one entry bar: which comes first — the
upper barrier at `entry * (1 + k*sigma)`, the lower at `entry * (1 -
k*sigma)`, or the time barrier at `max_hold` bars. `sigma` is the per-bar
volatility from the caller's estimator (`yang_zhang` for session markets,
`rogers_satchell` for 24/7 — the policy the ensemble's own rule states),
converted to the horizon by sqrt(time). Barriers are checked against the
bar's HIGH and LOW — an intra-bar breach exits intra-bar; checking closes
only would miss precisely the moves the barrier exists to catch. Where both
barriers are breached in the SAME bar the exit is recorded as AMBIGUOUS and
the LOWER barrier's outcome is taken — the conservative reading, since
resolving it optimistically would flatter every backtest that contains a
volatile bar.

DETERMINISM
===========
No clock, no randomness, no I/O. Same inputs, same ensemble.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence


class EnsembleMisuse(Exception):
    """The ensemble was asked to do something its rule forbids."""


@dataclass(frozen=True)
class EnsembleResult:
    """The single carried-forward stream, and what went into it."""

    #: date -> averaged return across the variant set.
    returns: dict
    variant_count: int
    #: Variants that produced no usable series, each with its reason —
    #: omissions are facts, never picks.
    omitted: tuple
    #: Dates on which fewer than all variants had a value; the average there
    #: is over the present ones, and the count says how many.
    partial_dates: int


@dataclass(frozen=True)
class BarrierExit:
    """Which barrier fired first for one entry."""

    exit_index: int
    #: "upper" | "lower" | "time"
    barrier: str
    #: True where upper and lower were both breached in the exit bar; the
    #: lower barrier's outcome was taken (the conservative reading).
    ambiguous: bool


def average_streams(variant_returns: Mapping, *,
                    omitted: Mapping = ()) -> EnsembleResult:
    """The mean of the variants' dated return streams — NOT the station.

    This was `ensemble` until 2026-10-20 (CL-326). Gross it equals the
    station; net of cost it charges the MEAN member turnover, which overstates
    the station's cost wherever members turn in opposite directions on one bar.
    Kept because the 772 table and the 803 measurement read this arithmetic and
    their records must reproduce; a new net figure comes from `ensemble`.

    `variant_returns` maps variant id -> {date: return}. `omitted` maps
    variant id -> reason, for grid points that produced nothing; supplying
    the reasons is what distinguishes an honest gap from a quiet pick.
    """
    if not variant_returns:
        raise EnsembleMisuse(
            "an ensemble of nothing is not a strategy; if every variant "
            "failed, the family cannot run here and the data gate's remedy "
            "routes apply")
    if len(variant_returns) == 1 and not omitted:
        raise EnsembleMisuse(
            "one variant with nothing omitted is not an ensemble — either "
            "the family's sweep has one point (state that via `omitted` "
            "reasons upstream) or the caller pre-picked, which is the "
            "selection this rule exists to forbid")
    all_dates = sorted({d for series in variant_returns.values()
                        for d in series})
    if not all_dates:
        raise EnsembleMisuse("every variant series is empty")
    averaged = {}
    partial = 0
    n = len(variant_returns)
    for d in all_dates:
        present = [series[d] for series in variant_returns.values()
                   if d in series]
        if len(present) < n:
            partial += 1
        averaged[d] = sum(present) / len(present)
    return EnsembleResult(
        returns=averaged, variant_count=n,
        omitted=tuple(sorted((k, v) for k, v in dict(omitted).items())),
        partial_dates=partial)


#: CL-51's merge line. RULED 2026-10-19 (ledger addendum 814, "yes,
#: recommendation taken"): 0.95, Carver's figure (*Systematic Trading*, 2015:
#: avoid any two variations correlated above 95%; grade B, chosen a priori),
#: read on the DEVELOPMENT span of GROSS returns. Break-tested against its
#: neighbours in `research/R-F12-registered-costs.md` §6.
MERGE_LINE = 0.95

#: The linkages `merge_members` knows. COMPLETE is the station's (R-F12-B1,
#: provisional): every pair inside a merged member is at or above the line.
#: SINGLE (803's union-find) is kept to MEASURE how often it would chain a
#: pair below the line — never to merge.
LINKAGES = ("complete", "single")

#: How the average weights its members. "members": each grid member equally —
#: the object 803 measured (A*) and Hussain ruled (R-F12-4, option A).
#: "bets": each merged member equally, its members sharing that weight — the
#: pre-registered challenger (R-F12-B2), adopted only by the rule fixed in
#: `research/R-F12-station-build.md` §0.1 before the measurement.
WEIGHTINGS = ("members", "bets")
WEIGHTING = "members"

#: CL-362 (RATIFIED, ledger 8e7c4dc9): the station's return form, carried on
#: the judged object so two Sharpes from two forms are never compared blind
#: (research/R-F12-station-open-rows.md §10's pre-mortem).
RETURN_FORM = "constant_mix"

#: CL-361 (a+), RATIFIED with the option (ledger 3070381a): the station is
#: ruined at 0.1% of its starting equity. Chosen a priori in the harness the
#: ruling was measured on (research/R-F12-station-four-step.md §1 and §9.1:
#: "the ruin floor applies to E as it does to the book (0.1% of N)"). Read
#: only where the charge depends on equity; it decides no pass by itself (a
#: station there has lost 99.9%).
RUIN_FLOOR = 1e-3


class ProportionalCharge:
    """A cost with no size structure: per side, half the round trip of the
    order's value. ``fraction`` is ``round_trip/2 · |d|`` exactly — the
    arithmetic the station used before (a+) — because an order's cost that is
    proportional to its value is the same fraction of equity at any equity."""

    kind = "proportional"
    equity_dependent = False

    def __init__(self, round_trip: float):
        if round_trip < 0:
            raise EnsembleMisuse("a negative cost is a rebate nobody registered")
        self.round_trip = float(round_trip)
        self._half = self.round_trip / 2.0

    def fraction(self, d: float, equity_multiple: float) -> float:
        return self._half * abs(d)

    def record(self) -> dict:
        return {"kind": self.kind, "round_trip": self.round_trip}

    # A value: two stations charged the same rate are the same station
    # (`Station` is a frozen dataclass compared field by field).
    def __eq__(self, other) -> bool:
        return (isinstance(other, ProportionalCharge)
                and other.round_trip == self.round_trip)

    def __hash__(self) -> int:
        return hash((self.kind, self.round_trip))


def constant_mix(p: float, r: float) -> float:
    """CL-362: the log return of a constant mix holding fraction ``p`` of a
    bar whose log return is ``r``. Exact at 0 and 1 (no rounding), so a 0/1
    path earns exactly its log return."""
    if p == 0:
        return 0.0
    if p == 1:
        return r
    return math.log1p(p * math.expm1(r))


def charged(gross: Sequence[float], changes: Sequence[float], charge) -> tuple:
    """The station's net stream: bar i earns ``gross[i]`` and pays for the
    change ``changes[i]`` filled in it, at the station's equity at the START
    of bar i (CL-361 (a+)). Returns ``(net, ruined_at)``; ``ruined_at`` is the
    index of the bar the floor was reached on, or None."""
    net, m, ruined_at = [], 1.0, None
    log_floor = math.log(RUIN_FLOOR)
    log_m = 0.0
    for i, (g, d) in enumerate(zip(gross, changes)):
        if ruined_at is not None:
            net.append(0.0)
            continue
        c = charge.fraction(d, m) if d else 0.0
        x = g - c
        if charge.equity_dependent and log_m + x <= log_floor:
            net.append(log_floor - log_m)
            ruined_at = i
            continue
        net.append(x)
        log_m += x
        m = math.exp(log_m)
    return tuple(net), ruined_at


@dataclass(frozen=True)
class Station:
    """The averaged rule the station carries forward, on its scored dates.

    `positions[i]` is p̄ DECIDED on `dates[i]`; `net[i]` and `gross[i]` are
    what the station EARNS on `dates[i]`: the bar's log return times
    `positions[i-1]` (flat before the first date), less c/2 · |Δp̄| — exactly
    `run_specifications.single_returns`' alignment.

    *(2026-11-17, F12:)* the bar's return is now the constant mix of
    `positions[i-1]` (CL-362) and the change is charged by `charge` at the
    station's running equity (CL-361 (a+)); see the module's re-ruled
    section."""

    dates: tuple
    positions: tuple
    net: tuple
    gross: tuple
    cost: float
    members: tuple
    bets: tuple
    weights: Mapping
    weighting: str
    omitted: tuple
    #: CL-361 (a+): what each change was charged at (`ProportionalCharge` or
    #: `cell_cost.RegistryCharge`); None reads as proportional at `cost`.
    charge: object = None
    #: CL-362: the return form the stream was computed in.
    return_form: str = RETURN_FORM
    #: the index of the bar the ruin floor was reached on, or None
    ruined_at: Optional[int] = None
    #: F199 Part 2: the span the merge READ and the line it merged at, as BUILT
    #: (`station_doors.build`), so the record states the build, not a constant
    merge_window: str = "development"
    merge_line: float = MERGE_LINE

    def turnover(self, upto: Optional[int] = None) -> float:
        """Σ|Δp̄| over the first `upto` dates (all by default), from flat."""
        end = len(self.positions) if upto is None else upto
        prev, total = 0.0, 0.0
        for p in self.positions[:end]:
            total += abs(p - prev)
            prev = p
        return total

    def round_trips_per_bar(self, upto: Optional[int] = None) -> float:
        """Turnover / 2 per bar: for a one-member station, completed round
        trips per bar — the unit the pilot's `trips` and the cost door use."""
        end = len(self.positions) if upto is None else upto
        return self.turnover(end) / 2.0 / end if end else 0.0

    def record(self) -> dict:
        """What the judged row carries about the object it judged."""
        return {
            "kind": "station",
            "members": list(self.members),
            "bets": [list(b) for b in self.bets],
            "merged_bets": sum(1 for b in self.bets if len(b) > 1),
            "weighting": self.weighting,
            "merge_line": self.merge_line,
            "merge_window": self.merge_window,
            "linkage": "complete",
            "cost": self.cost,
            "omitted": [list(o) for o in self.omitted],
            # F12 (CL-361 (a+), CL-362 (a), ratified 2026-11-17)
            "return_form": self.return_form,
            "charge": (self.charge.record() if self.charge is not None
                       else ProportionalCharge(self.cost).record()),
            "ruined_at": self.ruined_at,
        }


def _corr(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """Pearson ρ, or None where it is undefined (a constant series, or fewer
    than three points) — an undefined ρ never merges anything."""
    n = len(x)
    if n != len(y) or n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx = sum((a - mx) ** 2 for a in x)
    sy = sum((b - my) ** 2 for b in y)
    if sx <= 0 or sy <= 0:
        return None
    return sxy / math.sqrt(sx * sy)


def merge_members(gross_dev: Mapping[str, Sequence[float]], *,
                  line: float = MERGE_LINE,
                  linkage: str = "complete") -> tuple:
    """The merged members (bets): a tuple of sorted key tuples, sorted.

    `gross_dev` maps member key -> its GROSS returns on the development span
    (the caller cuts the span; this reads nothing else, which is what keeps
    the holdout unread). Agglomerative and deterministic: at each step the
    two groups with the strongest link at or above `line` merge, ties going to
    the first pair in sorted order. COMPLETE linkage's link is the weakest
    pair across the two groups; SINGLE's is the strongest."""
    if linkage not in LINKAGES:
        raise EnsembleMisuse(f"linkage {linkage!r} is not one of {LINKAGES}")
    keys = sorted(gross_dev)
    lengths = {len(gross_dev[k]) for k in keys}
    if len(lengths) > 1:
        raise EnsembleMisuse(
            "the members' development spans differ in length; a correlation "
            "across different bars is not a correlation")
    rho = {}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            rho[(a, b)] = _corr(gross_dev[a], gross_dev[b])

    def link(g1, g2):
        vals = [rho[(a, b) if a < b else (b, a)] for a in g1 for b in g2]
        if linkage == "complete":
            return None if any(v is None for v in vals) else min(vals)
        vals = [v for v in vals if v is not None]
        return max(vals) if vals else None

    groups = [(k,) for k in keys]
    while True:
        best = None
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                v = link(groups[i], groups[j])
                if v is not None and v >= line and (best is None or v > best[0]):
                    best = (v, i, j)
        if best is None:
            break
        _, i, j = best
        merged = tuple(sorted(groups[i] + groups[j]))
        groups = sorted([g for k, g in enumerate(groups) if k not in (i, j)]
                        + [merged])
    return tuple(groups)


def ensemble(member_positions: Mapping[str, Sequence], *,
             dates: Sequence, logret: Sequence[float], cost: float,
             bets: Optional[Sequence[Sequence[str]]] = None,
             weighting: str = WEIGHTING,
             omitted: Mapping = (), charge=None) -> Station:
    """THE STATION: one averaged position carried forward (CL-326, ruled).

    `charge` (CL-361 (a+)) prices each change of p̄ as one order; without it
    the cost has no size structure and is `ProportionalCharge(cost)`. The
    return is the constant mix (CL-362).

    `member_positions` maps member key -> its position on each of `dates`
    (truthy = long, as `single_returns` reads `held`); `logret[i]` is the bar
    log return ON `dates[i]`. `bets` is the merged partition of the members
    (`merge_members`); without it every member is its own bet. `omitted` maps
    a grid point that produced nothing to its reason, as before — a quiet drop
    is a pick."""
    if not member_positions:
        raise EnsembleMisuse(
            "an ensemble of nothing is not a strategy; if every variant "
            "failed, the family cannot run here and the data gate's remedy "
            "routes apply")
    if len(member_positions) == 1 and not omitted:
        raise EnsembleMisuse(
            "one variant with nothing omitted is not an ensemble — either "
            "the family's sweep has one point (state that via `omitted` "
            "reasons upstream) or the caller pre-picked, which is the "
            "selection this rule exists to forbid")
    if weighting not in WEIGHTINGS:
        raise EnsembleMisuse(f"weighting {weighting!r} is not one of {WEIGHTINGS}")
    if cost < 0:
        raise EnsembleMisuse("a negative cost is a rebate nobody registered")
    n = len(dates)
    if len(logret) != n:
        raise EnsembleMisuse("logret and dates differ in length")
    members = tuple(sorted(member_positions))
    for k in members:
        if len(member_positions[k]) != n:
            raise EnsembleMisuse(f"member {k!r}: {len(member_positions[k])} "
                                 f"positions for {n} dates")
    if bets is None:
        bets = tuple((k,) for k in members)
    bets = tuple(sorted(tuple(sorted(b)) for b in bets))
    flat = [k for b in bets for k in b]
    if sorted(flat) != list(members):
        raise EnsembleMisuse(
            "the bets are not a partition of the members: every member must "
            "sit in exactly one merged member")
    if weighting == "members":
        weights = {k: 1.0 / len(members) for k in members}
    else:
        weights = {k: 1.0 / (len(bets) * len(b)) for b in bets for k in b}
    if charge is None:
        charge = ProportionalCharge(cost)
    pbar, changes, gross = [], [], []
    prev = 0.0
    for i in range(n):
        p = sum(weights[k] for k in members if member_positions[k][i])
        gross.append(constant_mix(prev, logret[i]))
        changes.append(p - prev)
        pbar.append(p)
        prev = p
    net, ruined_at = charged(gross, changes, charge)
    return Station(
        dates=tuple(dates), positions=tuple(pbar), net=net,
        gross=tuple(gross), cost=cost, members=members, bets=bets,
        weights=dict(weights), weighting=weighting,
        omitted=tuple(sorted((k, v) for k, v in dict(omitted).items())),
        charge=charge, ruined_at=ruined_at)


def bet_trial_counts(bets: Sequence[Sequence[str]],
                     cluster_of: Mapping[str, object]) -> tuple:
    """Each merged member's trial count: the number of distinct clusters its
    members occupy under the ruled clustering (R-CL-23, `trial_clustering`;
    ruled for merged members in addendum 814). Returns (bet, clusters, count)
    per bet. A member with no cluster is refused by name — a count taken over
    a member the clustering never saw would be a guess."""
    out = []
    for b in bets:
        missing = [k for k in b if k not in cluster_of]
        if missing:
            raise EnsembleMisuse(
                f"members {missing} have no cluster; the merged member's trial "
                "count is the clusters its members occupy, which needs every one")
        clusters = tuple(sorted({str(cluster_of[k]) for k in b}))
        out.append((tuple(b), clusters, len(clusters)))
    return tuple(out)


def triple_barrier_exit(bars: Sequence, *, entry_index: int,
                        per_bar_variance: float, k: float,
                        max_hold: int) -> Optional[BarrierExit]:
    """First barrier hit after entering at `entry_index`'s close.

    `bars` are (O, H, L, C). `per_bar_variance` comes from the caller's
    estimator; the horizon scaling is sqrt(bars-held), so the barrier widens
    as the trade ages — a fixed-width barrier would be tightest exactly when
    the position has had longest to drift. Returns None where the series ends
    before any barrier is reached (an OPEN trade, which the caller must not
    count as a completed one).
    """
    if per_bar_variance < 0:
        raise EnsembleMisuse("a negative variance is not a variance")
    if k <= 0:
        raise EnsembleMisuse(
            f"k={k}: a non-positive barrier multiple means the trade exits "
            "at entry, which is a rule that never holds anything")
    if max_hold < 1:
        raise EnsembleMisuse(f"max_hold={max_hold} bars holds nothing")
    if not 0 <= entry_index < len(bars):
        raise EnsembleMisuse("entry index outside the series")
    entry = bars[entry_index][3]
    sigma = math.sqrt(per_bar_variance)
    for held in range(1, max_hold + 1):
        i = entry_index + held
        if i >= len(bars):
            return None
        width = k * sigma * math.sqrt(held) * entry
        upper, lower = entry + width, entry - width
        _o, high, low, _c = bars[i]
        hit_upper = high >= upper
        hit_lower = low <= lower
        if hit_upper and hit_lower:
            return BarrierExit(exit_index=i, barrier="lower", ambiguous=True)
        if hit_lower:
            return BarrierExit(exit_index=i, barrier="lower", ambiguous=False)
        if hit_upper:
            return BarrierExit(exit_index=i, barrier="upper", ambiguous=False)
    return BarrierExit(exit_index=entry_index + max_hold, barrier="time",
                       ambiguous=False)
