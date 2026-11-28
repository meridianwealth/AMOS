r"""kappa — what a marketable order REALLY paid, over what the visible book said.

F10 `LOOP-COST-INPUT`, fault CL-223 (2026-10-15). Read
`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §4 before trusting any figure
this module produces: its biases are listed there and repeated on every
record it writes.

THE GAP, NAMED (R3)
===================
Creation charges a Kraken cell the TOUCH round trip, a declared LOWER BOUND
(`R-CL216-2`), because the one recorded book read showed a USD 5,000 order
walking past the touch on 92 of 105 pairs, and charging that visible walk was
REFUTED by its own break-test (`R-CL216-3`): if the true cost is kappa times
the visible walk, kappa 0.5 or below kills real economic cells. **No store
measured kappa, so the bound could not move either way.** The literature does
not fix the sign of kappa - 1 for Kraken minors: icebergs and hidden size say
below one (Frey & Sandas 2017; Kraken's own level3 docs exclude *"Hidden
quantity of iceberg orders"*), quote fading and layering say above one (van
Kervel 2015; Fabre & Challet 2025). Only a measurement decides.

WHAT IS MEASURED
================
Kraken's public tape reports, per fill, the price, the volume, a sub-second
venue time, the TAKER's side and the TAKER's order type (`maker_fill_replay`
settled whose side the flag is, from the WebSocket v2 docs). One taker order
that walks the book shows as a RUN of fills: consecutive trade ids, one side,
one timestamp. For each such run the realised walk is the fill VWAP against
the FIRST fill's price; the visible walk is `depth_to_fill_bps` of the same
notional against the last book snapshot taken BEFORE the run. kappa is their
ratio, and it is INFORMATIVE only where the snapshot said the order would
walk past the touch at all (predicted > 0).

A fill whose quantity exceeds what the snapshot displayed at that price is
direct evidence of hidden size, counted separately (`hidden_evidence`).

WHAT THE RECORD CARRIES, SO A READER CANNOT MISREAD IT
=====================================================
Every row names: the taker order type (a marketable LIMIT truncates its own
walk at its limit price, which biases kappa DOWN — censoring, recorded and
never dropped), the snapshot's age at the run (staleness mixes in fade, which
biases kappa UP, and replenishment, which biases it DOWN; the net direction is
NOT resolved — on 2026-10-15/16 the clean medians by age were non-monotone,
0.23 / 0.85 / 0.40 under 0.5 s / 0.5-1 s / 1-2 s, and two runs' medians of
0.32 and 0.97 sit inside the sampling spread of a BIMODAL ratio that piles up
at 0 and at 1), the venue clock offset the staleness was
computed under, and whether the run's grouping was by exact timestamp (two
takers in one microsecond merge; Kraken itself warns against grouping by
message). The summary reports kappa's seeded bootstrap LOWER 95% bound, which
is the figure `R-CL216-3` re-opens on (`mc_cl216_cost_notional_basis
--kappa-floor`), and never a point estimate alone.

STATED LIMIT, measured 2026-10-15 before this was built: on minor pairs a
USD 5,000 market order essentially never occurs (ACA-USD: 21 market trades in
247 hours, median USD 19), so kappa there cannot be observed at the creation
notional and a figure measured on majors carries to minors ONLY as a declared
assumption. The reader says which pairs it holds samples for.

DETERMINISM: pure functions of the supplied tape and snapshots; the bootstrap
is seeded; the collector (scripts/measure_kraken_kappa.py) is the only thing
that reads a clock, and it writes what it read.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.execution.per_instrument_cost import depth_to_fill_bps
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: Where the collector appends one row per taker run. Append-only.
KAPPA_STORE = os.path.join("data", "health", "kraken_kappa_samples.jsonl")

#: A snapshot older than this at the run is not "the book just before it".
#: A PRIORI: twice the collector's default poll spacing; the staleness is
#: recorded on every row so a reader can tighten it.
MAX_SNAPSHOT_AGE_S = 15.0

#: The fewest informative runs from which a lower bound is reported at all.
#: A PRIORI: below this a bootstrap quantile is a resample of a handful.
MIN_INFORMATIVE = 20

#: THE CLEAN SUBSET — the one definition (CL-306, 2026-10-17). A run is CLEAN
#: when its first fill sat within `CLEAN_TOUCH_TOL_BPS` of the snapshot's
#: touch (the book had not moved) AND the snapshot was under `CLEAN_MAX_AGE_S`
#: old at the run. Both figures are the research note's own rule
#: (`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §4: "first fill at the
#: snapshot touch, snapshot under 2 s"), which `R-CL223-1` (ratified, ledger
#: addendum 758) stands on: n = 110, median 0.74, lower 95% bound 0.35 over
#: both runs. The F10 gate used to restate this filter with `r.get(k) or 9`,
#: which turns an EXACT-touch distance of 0.0 into 9 bps and dropped 106 of
#: the 110 - the gate then read n = 4 with no bound and passed vacuously.
#: Read this function; never restate the rule.
#: STATED LIMIT, measured 2026-10-17 on the live store: the tolerance is not
#: innocuous - at 0.5 bps (n = 172) the median falls to 0.18 and at 0.25
#: (n = 32) to 0.0, because the ratio is bimodal and the off-touch rows pile
#: at 0 (hidden size, fade). The DECISION R-CL223-1 keys on (lower bound
#: below 0.5, so the touch charge stands) is the same at every tolerance
#: tried; the FIGURE is the 0.05 bps rule's.
CLEAN_TOUCH_TOL_BPS = 0.05
CLEAN_MAX_AGE_S = 2.0


def newest_run_on(rows: Sequence[dict]) -> Optional[str]:
    """The newest `run_on` the store carries, or None - the date a pooled
    figure is AS OF (CL-311: the collector is a standing loop since
    2026-10-17; before that the bound was a two-day figure read as current)."""
    days = sorted(str(r.get("run_on")) for r in rows if r.get("run_on"))
    return days[-1] if days else None


def _num(r: dict, key: str):
    """A recorded number, or None — never `or <default>`: 0.0 is a value."""
    v = r.get(key)
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def clean_subset(rows: Sequence[dict], *, touch_tol_bps: float = CLEAN_TOUCH_TOL_BPS,
                 max_age_s: float = CLEAN_MAX_AGE_S) -> List[dict]:
    """The informative runs whose first fill sat within `touch_tol_bps` of the
    snapshot touch and whose snapshot was under `max_age_s` old. A row with
    either field absent is NOT clean (it cannot be shown to be); a row whose
    distance is exactly 0.0 IS (it is the cleanest there is)."""
    out = []
    for r in rows:
        if not r.get("informative") or r.get("kappa") is None:
            continue
        d = _num(r, "first_fill_vs_touch_bps")
        a = _num(r, "snapshot_age_s")
        if d is None or a is None:
            continue
        if abs(d) < touch_tol_bps and a < max_age_s:
            out.append(r)
    return out


class KappaMisuse(ValueError):
    """A caller error — never raised for an absent measurement."""


@dataclass(frozen=True)
class Fill:
    price: float
    volume: float
    ts: float            # venue time, seconds
    side: str            # "b" or "s" — the TAKER's side
    ord_type: str        # "m" or "l" — the TAKER's order type
    trade_id: int


def parse_tape(rows: Iterable[Sequence]) -> List[Fill]:
    """Kraken REST `Trades` rows → fills. The row shape is the venue's own:
    [price, volume, time, side, ord_type, misc, trade_id]."""
    out = []
    for r in rows:
        if len(r) < 7:
            raise KappaMisuse(f"a Trades row needs 7 fields, got {len(r)}: {r!r}")
        out.append(Fill(float(r[0]), float(r[1]), float(r[2]), str(r[3]),
                        str(r[4]), int(r[6])))
    return out


@dataclass
class Run:
    """One taker order's fills, grouped by consecutive id + side + timestamp."""
    fills: List[Fill] = field(default_factory=list)

    @property
    def side(self) -> str:
        return self.fills[0].side

    @property
    def ord_type(self) -> str:
        return self.fills[0].ord_type

    @property
    def ts(self) -> float:
        return self.fills[0].ts

    @property
    def notional_usd(self) -> float:
        return sum(f.price * f.volume for f in self.fills)

    @property
    def first_price(self) -> float:
        return self.fills[0].price

    @property
    def vwap(self) -> float:
        q = sum(f.volume for f in self.fills)
        return self.notional_usd / q if q > 0 else float("nan")

    @property
    def realised_beyond_first_bps(self) -> float:
        """The walk the taker actually paid past its first fill, in bps,
        positive when it walked AGAINST itself on either side."""
        r = (self.vwap / self.first_price - 1.0) * 1e4
        return r if self.side == "b" else -r


def group_runs(fills: Sequence[Fill]) -> List[Run]:
    """Consecutive ids, same side, same ord_type, identical timestamp.

    Exact-timestamp grouping is the venue's own resolution; its two known
    failure modes (two takers in one instant merge, one taker split across
    instants) are recorded in the summary as a stated limit, not corrected.
    """
    runs: List[Run] = []
    for f in sorted(fills, key=lambda x: x.trade_id):
        if (runs and runs[-1].fills[-1].trade_id + 1 == f.trade_id
                and runs[-1].side == f.side and runs[-1].ord_type == f.ord_type
                and runs[-1].ts == f.ts):
            runs[-1].fills.append(f)
        else:
            runs.append(Run([f]))
    return runs


def snapshot_before(snapshots: Sequence[dict], ts: float) -> Optional[dict]:
    """The newest snapshot whose venue-time stamp is at or before `ts`.
    `snapshots` carry `ts_venue` (the collector's wall time plus the measured
    venue offset)."""
    best = None
    for s in snapshots:
        if s["ts_venue"] <= ts and (best is None or s["ts_venue"] > best["ts_venue"]):
            best = s
    return best


def kappa_for_run(run: Run, snap: dict, *, max_age_s: float = MAX_SNAPSHOT_AGE_S) -> dict:
    """One record: realised walk, visible walk, their ratio where defined."""
    levels = snap["asks"] if run.side == "b" else snap["bids"]
    age = run.ts - snap["ts_venue"]
    rec = {"ts": run.ts, "side": run.side, "ord_type": run.ord_type,
           "fills": len(run.fills), "notional_usd": round(run.notional_usd, 4),
           "first_price": run.first_price, "vwap": run.vwap,
           "realised_beyond_first_bps": round(run.realised_beyond_first_bps, 6),
           "snapshot_age_s": round(age, 3), "snapshot_ts_venue": snap["ts_venue"]}
    if age < 0 or age > max_age_s:
        rec.update({"kappa": None, "informative": False,
                    "reason": f"snapshot age {age:.1f}s outside [0, {max_age_s}]"})
        return rec
    pred = depth_to_fill_bps(levels=levels, notional_usd=run.notional_usd,
                             side="BUY" if run.side == "b" else "SELL")
    touch = float(levels[0][0])
    rec["snapshot_touch"] = touch
    rec["first_fill_vs_touch_bps"] = round(
        ((run.first_price / touch - 1.0) * 1e4) * (1 if run.side == "b" else -1), 6)
    # hidden-size evidence: more volume filled at the first price than the
    # snapshot displayed there
    shown = sum(float(s) for p, s in levels if abs(float(p) - run.first_price) < 1e-12)
    filled_at_first = sum(f.volume for f in run.fills if abs(f.price - run.first_price) < 1e-12)
    rec["hidden_evidence"] = bool(shown > 0 and filled_at_first > shown * (1 + 1e-9))
    if not pred.get("filled"):
        rec.update({"kappa": None, "informative": False,
                    "predicted_beyond_touch_bps": None,
                    "reason": "the snapshot could not absorb this size"})
        return rec
    p = float(pred["impact_beyond_touch_bps"])
    rec["predicted_beyond_touch_bps"] = round(p, 6)
    if p <= 1e-9:
        rec.update({"kappa": None, "informative": False,
                    "reason": "fits at the touch in the snapshot: no walk to compare"})
        return rec
    rec.update({"kappa": run.realised_beyond_first_bps / p, "informative": True,
                "reason": ""})
    return rec


def summarise(rows: Sequence[dict], *, seed: int, pair_key: str = "pair",
              n_boot: int = 2000) -> dict:
    """Per pair and pooled: informative n, median kappa, seeded bootstrap
    LOWER 95% bound of the median, censoring and staleness shares. A pair with
    fewer than `MIN_INFORMATIVE` informative runs reports no bound."""
    rng = random.Random(seed)
    by: Dict[str, List[dict]] = {}
    for r in rows:
        by.setdefault(str(r.get(pair_key)), []).append(r)
    by["__pooled__"] = list(rows)
    out = {}
    for k, rs in by.items():
        inf = [r for r in rs if r.get("informative") and r.get("kappa") is not None
               and math.isfinite(float(r["kappa"]))]
        ks = [float(r["kappa"]) for r in inf]
        e = {"runs": len(rs), "informative": len(ks),
             "market_order_share": (sum(1 for r in rs if r.get("ord_type") == "m")
                                    / len(rs)) if rs else None,
             "limit_censored_share": (sum(1 for r in inf if r.get("ord_type") == "l")
                                      / len(inf)) if inf else None,
             "hidden_evidence_runs": sum(1 for r in rs if r.get("hidden_evidence")),
             "median_snapshot_age_s": (statistics.median(
                 [float(r["snapshot_age_s"]) for r in inf]) if inf else None),
             "kappa_median": statistics.median(ks) if ks else None,
             "kappa_lower95": None, "kappa_upper95": None,
             "informative_notional_median_usd": (statistics.median(
                 [float(r["notional_usd"]) for r in inf]) if inf else None),
             "informative_notional_max_usd": (max(float(r["notional_usd"]) for r in inf)
                                              if inf else None)}
        if len(ks) >= MIN_INFORMATIVE:
            meds = sorted(statistics.median(rng.choices(ks, k=len(ks)))
                          for _ in range(n_boot))
            e["kappa_lower95"] = meds[int(0.05 * (n_boot - 1))]
            e["kappa_upper95"] = meds[int(0.95 * (n_boot - 1))]
        else:
            e["bound_reason"] = (f"{len(ks)} informative runs < {MIN_INFORMATIVE}: "
                                 "no bound is reported")
        out[k] = e
    out["basis"] = (
        "kappa = realised walk beyond the FIRST fill / visible walk beyond the "
        "touch predicted from the last book snapshot before the run, per taker "
        "run (consecutive ids, one side, one timestamp). Informative only where "
        "the snapshot predicted a walk. Lower bound = seeded bootstrap 5% "
        "quantile of the median. KNOWN BIASES: marketable LIMIT runs truncate "
        "at their limit (kappa DOWN); takers choose deep books (DOWN); "
        "snapshot staleness mixes fade (UP) with replenishment (DOWN), net "
        "direction unresolved - read the clean subset, never the pooled figure, "
        "and never one run's median: the ratio is bimodal at 0 and 1; exact-timestamp "
        "grouping can merge two takers or split one. A figure here is about "
        "the pairs listed and the sizes observed, never about a pair with no "
        "runs or a size no run reached.")
    return out


def read_store(path: str = KAPPA_STORE) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def kappa_floor(rows: Sequence[dict], *, seed: int = 20261015) -> Optional[float]:
    """The pooled lower 95% bound OF THE CLEAN SUBSET, or None where the store
    cannot give one. This is the figure `R-CL216-3` named as what re-opens the
    charge.

    CL-433 (2026-10-28): the subset is taken HERE. Before this, a caller that
    handed the raw store got the bound of every informative run, stale and
    off-touch ones included, and on the live store of 2026-10-28 that read 0.0
    against the clean 0.832: a silent P1. `clean_subset` is idempotent, so a
    caller that already passes the clean subset gets the same figure."""
    s = summarise(clean_subset(rows), seed=seed)
    return s["__pooled__"]["kappa_lower95"]


def pair_floors(rows: Sequence[dict], *, seed: int = 20261015) -> Dict[str, dict]:
    """Per pair: the clean subset's informative n, median and lower 95% bound
    (None below `MIN_INFORMATIVE`). The figures the per-pair charge decision
    (`WALK_CHARGE`) was read from, and what its re-run reads again."""
    s = summarise(clean_subset(rows), seed=seed)
    return {k: {"n": v["informative"], "median": v["kappa_median"],
                "lower95": v["kappa_lower95"]}
            for k, v in s.items() if k not in ("__pooled__", "basis")}


# ───────────────────────────────── the per-pair walk charge (CL-433, ruled)

#: How much of the one recorded book read's buy-side walk at the creation
#: notional a design adds to the TOUCH round trip (`R-CL216-3`'s three
#: designs: P1 the touch alone, P3 half the walk, P2 the whole walk).
WALK_DESIGN_FRACTION = {"P1": 0.0, "P3": 0.5, "P2": 1.0}

#: The run day and seed the declared decisions below were read at. A charge
#: never follows the live store: the pooled bound moved from 0.8814 to 0.832
#: in one day, so the decision is re-run deliberately and re-declared here by
#: a dated commit, the way a registry schedule changes.
#: Re-declared 2026-10-29 at the CL-455 pin (the gate reads the store as of
#: `KAPPA_AS_OF` in `scripts/mc_cl216_cost_notional_basis.py`; the two move
#: together, by one dated act). Was 2026-10-28.
WALK_CHARGE_RUN_ON = "2026-10-29"
WALK_CHARGE_SEED = 20261015

#: CL-433, RULED by Hussain — ledger addendum 965 and its dated note of
#: 2026-10-28 ("yes"): the Kraken creation charge of a touch block is decided
#: PER INSTRUMENT from its own pooled clean lower bound by R-CL216-3's rule;
#: P1 wherever no bound exists. DERIVED FROM DATA: `pair_floors` on the live
#: kappa store (36,351 rows, 712 clean) at `WALK_CHARGE_RUN_ON`, reproduced by
#: session prod-e0 to the digit of prod-07's hand-over; the rule's decisions by
#: `scripts/mc_cl216_cost_notional_basis.py` `monte_carlo` at each floor
#: (registered worlds 54; break worlds 0.25, 0.5, 0.8814, 1.0142, 1.0249).
#:
#: * BTC-USD: P3 AS RULED. The rule read P2 on "0 of 0" until BTC's own break
#:   world (1.0142) was registered (4861bd09); it now reads P2 on a
#:   registered world (54 of 54, 27 of 27, worst keep 0.9563). That reading is
#:   PRESENTED, never applied: the charge stays P3 until Hussain rules.
#:   RE-DECLARED 2026-10-29 (RULED by Hussain, "yes", the dated note of
#:   2026-10-29 under ledger addendum 965): the bound drifted to 1.02483
#:   (n 302) above 1.0142; a third break world at 1.0249 was registered first
#:   (4212a469), and the re-run reads P2 again (P2 break worlds 36 of 36, P3
#:   9 of 9; gate GREEN 10 of 10, sha1 c89c4d5d04cb). The tier is unchanged;
#:   BTC's own `run_on` dates its reading, the other pairs' stay at
#:   `WALK_CHARGE_RUN_ON`.
#:   ~~BTC's own `run_on`~~ (struck 2026-10-29, same day: the whole table is
#:   now read at 2026-10-29, so BTC's key was dropped and `run_on` stays only
#:   as the reader's fallback.)
#: RE-DECLARED 2026-10-29 (Hussain, in session to prod-e0, "i want you to
#: finish it"): ETH-USD and SOL-USD at the same pin. Store as of 2026-10-29:
#: 38,304 rows, 740 clean. Re-run tiers unchanged: ETH P3 (P2 break worlds
#: 106 of 108, P3 36 of 36), SOL P1 (P2 break 122 of 180, P3 50 of 54); gate
#: GREEN, sha1 cd9f5ff55d8f.
#: * ETH-USD: P3 (P2 fails 2 of 54 break worlds, worst keep 0.9496; P3 27 of 27).
#: * SOL-USD: P1, with its bound beside it. STATED LIMIT: 46% of SOL's clean
#:   runs read kappa < 0.05, so its median sits on the boundary of a bimodal
#:   ratio and the bootstrap lower bound collapses to ~0 (the sample median is
#:   not consistent there). At ANY floor above 0.25 the rule decides P3, so
#:   SOL is one statistic-choice from P3; the ruled statistic is the bound.
#: Every other instrument: no bound (ALGO 2 runs, PAXG 1), P1.
WALK_CHARGE: Dict[str, dict] = {
    "BTC-USD": {"design": "P3", "n": 302, "median": 1.1246, "lower95": 1.02483,
                "rule_reads": "P2", "ruled": "P3 pending: the rule's P2 on its "
                "registered break world 1.0249 is presented, not applied"},
    "ETH-USD": {"design": "P3", "n": 283, "median": 0.8054, "lower95": 0.69554,
                "rule_reads": "P3", "ruled": "P3"},
    "SOL-USD": {"design": "P1", "n": 152, "median": 0.3104, "lower95": 0.0,
                "rule_reads": "P1", "ruled": "P1, its bound 0.0 stated: a "
                "floor, not a measurement of SOL's cost"},
}

#: The gap every instrument without a declared decision carries (965's
#: reading, verbatim in substance).
WALK_UNOBSERVED = ("walk UNOBSERVED at the creation notional: no kappa bound "
                   "for this instrument (R-CL223-1 forbids carrying a major's "
                   "kappa to it), so P1 - the touch alone, a LOWER BOUND")


def walk_decision(instrument: Optional[str]) -> dict:
    """The declared walk-charge decision for a Kraken instrument (venue
    spelling, e.g. `ETH-USD`): its design, the fraction of the walk it adds,
    and the sentence naming the bound that decided it. Never reads the store."""
    key = str(instrument or "")
    d = WALK_CHARGE.get(key)
    if d is None:
        return {"instrument": key, "design": "P1", "fraction": 0.0,
                "lower95": None, "why": WALK_UNOBSERVED}
    why = (f"{d['design']} by R-CL216-3 at {key}'s own clean kappa lower 95% "
           f"bound {d['lower95']:.4f} (n {d['n']}, median {d['median']:.4f}, "
           f"run day {d.get('run_on', WALK_CHARGE_RUN_ON)}; ledger addendum 965, dated note of "
           f"2026-10-28): {d['ruled']}")
    return {"instrument": key, "design": d["design"],
            "fraction": WALK_DESIGN_FRACTION[d["design"]],
            "lower95": d["lower95"], "why": why}


def walk_charge_line() -> str:
    """One clause for the nightly COST DRIFT line: the bound that decided
    each declared instrument, and the default for every other."""
    parts = [f"{k} {d['design']} at lower95 {d['lower95']:.4f} (n {d['n']}"
             + (f", run day {d['run_on']}" if "run_on" in d else "") + ")"
             + (f", rule reads {d['rule_reads']} - presented" if
                d["rule_reads"] != d["design"] else "")
             for k, d in sorted(WALK_CHARGE.items())]
    return ("KRAKEN WALK CHARGE (CL-433, addendum 965, as of "
            f"{WALK_CHARGE_RUN_ON}): " + "; ".join(parts)
            + "; every other Kraken touch block P1 (walk UNOBSERVED)")


# ─────────────────────────────── the drift watch (CL-456, RULED in addendum 988)
#
# THE GAP, NAMED (R3). Since CL-455 the gate reads the kappa store AS OF
# `KAPPA_AS_OF` (`scripts/mc_cl216_cost_notional_basis.py`), and `WALK_CHARGE`
# above is declared at `WALK_CHARGE_RUN_ON`. Both are pinned by ruling, so a
# growing store no longer turns the gate RED. But nothing then read how far
# the live store had moved from the declared figures. ETH's declared n and
# bound parted from the store with no tier change and nothing on record, and
# a session found it only by reading by hand (fault CL-456; ledger addendum
# 988's LEFTOVERS). This reader RECORDS that distance and never blocks. It is
# a clause on the nightly COST DRIFT line, never a gate and never a charge.
#
# WHAT IT SAYS THAT A BARE DELTA CANNOT: WHEN THE RE-RUN UNDER ADDENDUM 953 IS
# DUE. R-CL216-3's decision (`monte_carlo` in the gate) reads the kappa floor
# ONLY through which registered worlds sit at or above it: the break worlds
# `k >= floor` and the P3 worlds `k in (1.0,) + KAPPAS, k >= floor`. The
# venue-measured inputs are fixed by the gate's own `AS_OF`, so the rule's
# reading is CONSTANT while the floor stays inside one bracket of registered
# worlds. A drift inside the bracket cannot change the reading. A crossing
# means the reading MAY change, so the deliberate re-run is due: the act 953
# and 988 rule (move the pin, register a world first where the bound has left
# every world below it, re-run, re-declare). MEASURED 2026-11-03 (session
# prod-49, `monte_carlo` run at the pinned and the current floors): ETH moved
# 0.6955 -> 0.7222 inside its bracket and read P3 at both. BTC moved
# 1.0248 -> 0.9976, crossing two worlds (P3's 1.0 and the registered 1.0142),
# and the re-run still read P2. A crossing means "due", never "changed".
# `tests/test_cl456_walk_drift.py` pins the exactness on a cut-down rule.
#
# ~~The worlds are read from the gate's own `KAPPAS` literal by `ast`, never
# copied here: a second list would be the R-002 shape this programme exists
# to close.~~
# *(Struck 2026-11-03, CL-506: reading the gate by path named a script inside
# the loops' closure. The worlds are now a frozen copy below, held equal to
# the gate's literal by a test, so a second list exists and cannot drift.)*

#: The registered break worlds R-CL216-3's rule reads: a FROZEN COPY of the
#: gate's own `KAPPAS` literal, the pattern the gate uses for `RULED_WALK`.
#: ~~The gate that owns the registered worlds, read by path at run time.~~
#: *(Struck 2026-11-03, CL-506, same day as the build: naming the gate's
#: script path here put that script, and through `gate_report` every mc_
#: script, inside every standing loop's import closure — 208 files became
#: 929, found by prod-2f with `tests/test_git_env_census.py`. A library module
#: must name no script.)* The copy cannot drift silently:
#: `tests/test_cl456_walk_drift.py` reads the gate's literal by `ast` and
#: fails while the two differ, so a world registered in the gate (953's act)
#: must be registered here in the same commit.
REGISTERED_BREAK_WORLDS: Tuple[float, ...] = (0.5, 0.25, 0.8814, 1.0142, 1.0249)

#: P3's design always tests the kappa-1.0 world beside the registered ones
#: (the gate's `monte_carlo`: `for k in (1.0,) + KAPPAS if k >= kappa_floor`).
P3_EXTRA_WORLD = 1.0

RERUN_DUE = "RE-RUN DUE"
IN_BRACKET = "MOVED IN BRACKET"
UNCHANGED = "UNCHANGED"


def registered_break_worlds(path: Optional[str] = None) -> Tuple[float, ...]:
    """The registered worlds. With no `path`, the frozen copy
    `REGISTERED_BREAK_WORLDS` (what every caller in a loop reads, CL-506).
    With a `path`, that file's own `KAPPAS` literal, read by `ast` and never
    imported: the test's route to the gate, which pins the copy equal to it.
    Raises `ValueError`, naming the cause, where the literal cannot be read:
    an unread list is never replaced by a default."""
    if path is None:
        return REGISTERED_BREAK_WORLDS
    import ast
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "KAPPAS"):
            return tuple(float(v) for v in ast.literal_eval(node.value))
    raise ValueError(f"no KAPPAS literal in {path}: the registered worlds "
                     "cannot be read, so no bracket is stated")


def rule_bracket(floor: Optional[float],
                 worlds: Sequence[float]) -> Optional[Tuple[tuple, tuple]]:
    """The registered worlds R-CL216-3's rule reads at `floor`, exactly as the
    gate reads them: the floor rounded at the fourth place (`per_pair`), the
    break worlds at or above it, and the P3 worlds (1.0 and the registered
    ones) at or above it. None where there is no floor. Two floors with the
    same bracket get the same rule reading at the same venue inputs."""
    if floor is None:
        return None
    f = round(float(floor), 4)
    brk = tuple(sorted(k for k in worlds if k >= f))
    p3 = tuple(sorted(k for k in (P3_EXTRA_WORLD,) + tuple(worlds) if k >= f))
    return brk, p3


def rows_as_of(rows: Sequence[dict], as_of: str) -> List[dict]:
    """The store as of `as_of`: the rows whose `run_on` is on or before it
    (the gate's `kappa_rows` rule). A row with no `run_on` cannot be shown to
    be on or before it, so it is left out."""
    return [r for r in rows if r.get("run_on") and str(r["run_on"]) <= str(as_of)]


def walk_charge_drift(rows: Sequence[dict], *, as_of: str,
                      worlds: Sequence[float],
                      declared: Optional[Dict[str, dict]] = None,
                      declared_on: str = WALK_CHARGE_RUN_ON,
                      seed: int = WALK_CHARGE_SEED) -> List[dict]:
    """How far each declared walk-charge figure has moved since its run day,
    read from the store as of `as_of`. There is one entry per declared pair,
    and one per UNDECLARED pair whose own clean bound now exists (R-CL223-1: a
    pair is charged on its own bound, so a new bound is a decision nobody has
    run).

    `status` is one of:
    * UNCHANGED: the store reproduces the declared figures.
    * MOVED IN BRACKET: the figures moved, but the rule's reading cannot have.
    * RE-RUN DUE: the floor crossed a registered world, a declared pair lost
      its bound, or an undeclared pair gained one.

    `needs_world` is True where the floor sits above every registered world,
    so 953's order applies: register a world first. This reader only records;
    nothing reads it to decide."""
    declared = WALK_CHARGE if declared is None else declared
    now = pair_floors(rows_as_of(rows, as_of), seed=seed)
    gained = {k for k, v in now.items() if v.get("lower95") is not None}
    out: List[dict] = []
    for inst in sorted(set(declared) | gained):
        d = declared.get(inst)
        n = now.get(inst) or {"n": 0, "median": None, "lower95": None}
        lo_now = n["lower95"]
        e = {"instrument": inst, "as_of": str(as_of),
             "declared_on": d.get("run_on", declared_on) if d else None,
             "declared": ({"n": d["n"], "median": d["median"],
                           "lower95": d["lower95"], "design": d["design"],
                           "rule_reads": d.get("rule_reads")} if d else None),
             "now": {"n": n["n"], "median": n["median"], "lower95": lo_now},
             "crossed": [],
             "needs_world": bool(lo_now is not None and worlds
                                 and round(float(lo_now), 4) > max(worlds))}
        if d is None:
            e["status"] = RERUN_DUE
            e["why"] = ("a clean bound now exists for a pair with no declared "
                        "decision: R-CL216-3 has not been run at it")
        elif lo_now is None:
            e["status"] = RERUN_DUE
            e["why"] = ("the declared pair has no clean bound in the store as "
                        "of this date")
        elif rule_bracket(d["lower95"], worlds) != rule_bracket(lo_now, worlds):
            lo, hi = sorted((round(float(d["lower95"]), 4), round(float(lo_now), 4)))
            e["crossed"] = sorted(k for k in set(worlds) | {P3_EXTRA_WORLD}
                                  if lo < k <= hi)
            e["status"] = RERUN_DUE
            e["why"] = ("the floor crossed registered world(s) "
                        + ", ".join(str(k) for k in e["crossed"])
                        + ": the rule's reading may have changed")
        elif (n["n"] == d["n"]
              and round(float(lo_now), 5) == round(float(d["lower95"]), 5)):
            e["status"] = UNCHANGED
            e["why"] = "the store reproduces the declared figures"
        else:
            e["status"] = IN_BRACKET
            e["why"] = ("the figures moved inside one bracket of registered "
                        "worlds: the rule's reading cannot have changed")
        out.append(e)
    return out


def walk_drift_line(entries: Sequence[dict]) -> str:
    """One clause for the nightly COST DRIFT line (CL-456). Records only."""
    if not entries:
        return "KAPPA DRIFT (CL-456): no declared pair and no bound in the store"

    def fig(x):
        return "none" if x is None else f"{x:.4f}"

    parts = []
    for e in entries:
        d, n = e["declared"], e["now"]
        s = (f"{e['instrument']} n {d['n'] if d else '-'}->{n['n']}, lower95 "
             f"{fig(d['lower95']) if d else '-'}->{fig(n['lower95'])} {e['status']}")
        if e["status"] == RERUN_DUE:
            s += f" ({e['why']}" + ("; register a world above the bound first, "
                                    "addendum 953" if e["needs_world"] else "") + ")"
        parts.append(s)
    return (f"KAPPA DRIFT since the declared run day {WALK_CHARGE_RUN_ON}, store "
            f"as of {entries[0]['as_of']} (CL-456, records only; a re-run under "
            "addendum 953 is a deliberate act): " + "; ".join(parts))
