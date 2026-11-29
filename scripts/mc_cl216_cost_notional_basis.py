"""MC gate for `CL-216` and `CL-217` (cluster F10-LOOP-COST-INPUT, fold of
2026-10-13; research note `research/R-CL216-CL217-cost-notional-and-grids.md`).

WHAT IT CHECKS, ON THE LIVE MEASURED STORE AT FIVE SIZES
=======================================================
I1 FIGURE_NOTIONAL_TRUE  a venue-measured block's `figure_notional_usd` is the
                         row's own stated notional, a size its own map holds,
                         or None for a touch figure — never the answered size
                         where the row does not support it (CL-216 clause 1).
I2 MAP_READ              where the row's by-notional map holds the answered
                         size, the block publishes exactly that entry
                         (CL-216 clause 2).
I3 TOUCH_LOWER_BOUND     every touch figure is declared a LOWER BOUND, in the
                         field and in the basis a judged row inherits.
I4 CARRY_FROM_FIGURE     `cell_cost.block_round_trip` lands an fx block on its
                         own map where the map holds the size, and a block
                         answering for another size is carried from where its
                         figure was MEASURED (CL-216 clause 3).
I5 TOUCH_NOT_CHARGED     at the creation notional a touch block is charged its
                         touch figure — the walk is never added (R-CL216-3) —
                         unless its instrument's DECLARED walk decision charges
                         a share of it (re-pointed 2026-10-28, CL-433, below).
I6 CHARGE_RULE           the pre-registered Monte Carlo below decides P1, and
                         the code implements the decision it reaches.
                         RE-POINTED 2026-10-28 by R-F118-2's route (addendum
                         936) to the ruling that made it stale: ledger addendum
                         965 and its dated note of 2026-10-28 (CL-433, "yes") -
                         the decision is PER INSTRUMENT. For each declared pair
                         the rule is run at that pair's OWN live clean lower
                         bound (`kappa_estimate.pair_floors`) and must read the
                         declared `rule_reads`; a pair whose rule now reads
                         another design is RED until the decision is re-run and
                         re-declared by a dated commit (the alarm CL-433 found
                         missing: the charge stood on a decision nothing
                         re-ran). The pooled run at `--kappa-floor` is recorded
                         beside it and no longer decides.
I10 WALK_BY_PAIR         on each live touch block relabelled as each declared
                         instrument, the creation charge is the touch plus the
                         ruled design's share of the one-read walk.
I7 GRID_JOIN             the measurement grid contains every coverage size and
                         both decision notionals; every live fx map holds the
                         block notional (CL-217).
I8 VERDICT_NEUTRAL       every live block's creation charge equals HEAD's rule
                         (frozen below) — this fold moves no charge today.
I9 NO_POINT_AS_BAND      no block, at any size, claims R6 without a figure AND a
                         resolved width — a size-resolved MEASURED figure must
                         never turn a point into a band (G08; asked for by the
                         CL-207 session, whose I6 guards PRICED blocks only).

THE MONTE CARLO, AND ITS RULE, FIXED BEFORE IT WAS RUN
=====================================================
Should a touch block be charged P1 (the touch figure, declared a lower bound),
P2 (plus the one-read buy-side walk at USD 5,000) or P3 (plus half of it)?
Rule — R-F10-1's own criterion, reused: adopt P2 only if, in EVERY calibrated
world, it keeps >= 95% of the economic cells AND funds fewer uneconomic cells
than P1. Worlds: per-read log-dispersion sigma 0.56 (DERIVED FROM DATA: 97
pairs read twice on 2026-10-01, USD 5,000), 1.0 (the same, USD 1,000) and 1.5
(chosen a priori: BTC's top of book ranged 89x over four days, addendum 535);
the sell side's mean walk a x the buy side's, a in 0.5 / 1 / 2 (the sell side
is UNMEASURED); two edge priors (uniform on [0, 3 x true]; 60% null). Then the
BREAK TEST the opposing literature supplies (Obizhaeva & Wang 2013 resilience;
Kraken's iceberg orders): the true walk is kappa x the visible one, kappa 0.5
and 0.25. P3's 0.5 is a third design, counted. Recorded: P2 passes all 54
registered worlds and fails the break test; P3 fails 4 of 27 — P1 is adopted.
A store measuring kappa would re-open this, and the gate takes `--kappa-floor`
so that measurement can be fed in.

BREAK WORLD REGISTERED BEFORE THE RE-RUN (2026-10-28, F10 / CL-433; RULED by
Hussain, ledger addendum 953: keep the charge and register a break world above
the new bound before re-running the decision). The standing collector's pooled
clean kappa lower 95% bound reached 0.8814 (n 663, pooled 3,420, run day
2026-10-27), and `--kappa-floor 0.8814` drops BOTH registered break worlds,
so the rule would decide on "0 of 0". One break world is registered at kappa
0.8814 itself - DERIVED FROM DATA: the harshest kappa the measurement still
admits at its own 95% level, the world P2 must survive if the bound is right.
It is registered here, in a commit before any run reads it at that floor
(`artifacts/cl433_break_world_registration_2026-10-28.md` carries the
prediction); at the default floor 0 it is one more break world beside 0.5 and
0.25, which already decide P1, so the default verdict cannot move.

SECOND BREAK WORLD REGISTERED BEFORE A RE-RUN COULD DECIDE P2 FOR BTC
(2026-10-28, F10 / CL-433; RULED by Hussain, the dated note of 2026-10-28
under ledger addendum 965: the charge is decided per instrument from its own
pooled clean lower bound, and BTC is P3 "pending a break world above 1.014,
which you register before any re-run that could decide P2 for it"). BTC-USD's
own clean lower 95% bound is 1.01417 (n 290, run day 2026-10-28, seed
20261015), above every world registered so far, so `--kappa-floor` at it ran
on "0 of 0" break worlds AND "0 of 0" P3 worlds. One break world is registered
at kappa 1.0142 - DERIVED FROM DATA: BTC's own bound rounded UP at the fourth
place, the harshest kappa BTC's measurement admits. Registered in a commit
before any run at a floor above 0.8814 reads it
(`artifacts/cl433_btc_break_world_registration_2026-10-28.md` carries the
prediction). At every lower floor it is one more world, and a world can only
add a failure.

THIRD BREAK WORLD REGISTERED BEFORE A RE-RUN READS IT (2026-10-29, F10 /
CL-433; RULED by Hussain, "yes", the dated note of 2026-10-29 under ledger
addendum 965). BTC-USD's own clean lower 95% bound moved to 1.024832 (n 302,
re-measured 2026-10-29), above 1.0142, so I6 read BTC VACUOUS and STALE by
953's own rule. One break world is registered at kappa 1.0249 - DERIVED FROM
DATA: the bound rounded UP at the fourth place. Registered in a commit before
any run reads it (`artifacts/cl433_btc_third_break_world_registration_2026-10-29.md`
carries the prediction). The recurrence itself is a drafted fault awaiting a
section 46.3 shape ruling, not this registration's.

THE KAPPA STORE IS READ AS OF A PINNED DATE (2026-10-29, F10 / CL-455; a
section 46.3 repair, its own act and never with a build, R3; RULED by Hussain
in session, option (B), "recommendation taken"). I6 read each pair's bound from
the WHOLE growing store against a fixed world set, so every upward drift read
VACUOUS and RED with no change to the code it gates - three times in two days
(0.8814, 1.0142, 1.0249). It now reads the rows whose `run_on` is on or before
`KAPPA_AS_OF`, exactly as CL-443 pinned `scripts/mc_f10_cost_input.py` to its
own date. The pin moves only by its own act, with WALK_CHARGE re-declared at
the new date and a world registered first where the new bound needs one. No
criterion changed: the rule, the worlds and the STALE test are as before. The
plant `pin-dropped` appends rows dated after the pin (BTC's clean runs at 1.5x
kappa) and reads without the pin -> I6 RED (VACUOUS); the healthy run reads
the same store pinned. STATED LIMIT: the collector runs one cycle a day, so a
pin on the current day is fixed only once that day ends; a restart that runs a
second cycle the same day moves it until midnight UTC.

R1: SIZES are the coverage grid plus the creation notional (cost_coverage,
cell_cost). CELLS 100,000 per world, chosen a priori (a 95% keep-rate is read
to +-0.14 pp at that n). Seeds fixed below.

Usage: py -3.14 scripts/mc_cl216_cost_notional_basis.py [--seed N]
       [--plant-...] [--all-plants] [--record PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import random
import sys
from datetime import date

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution import kappa_estimate as ke  # noqa: E402
from adaptive_apex.execution import per_instrument_cost as pic  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.prospecting import cost_coverage as cc  # noqa: E402
from adaptive_apex.research import cell_cost as cl  # noqa: E402

R24 = {
    "red": ["--plant-default-notional: the answered size written as the figure's (HEAD) -> I1, I3",
            "--plant-map-ignored: the row's by-notional map dropped -> I2",
            "--plant-carry-from-answered: HEAD's carry from the answered size -> I4",
            "--plant-walk-charged: the one-read walk added to the charge -> I5",
            "--plant-lower-bound-dropped: the touch figure published as exact -> I3",
            "--plant-grid-drift: the measurement grid reverted to HEAD's -> I7",
            "--plant-r6-without-width: a measured figure claims R6 with no width -> I9",
            "--plant-p3-everywhere: every instrument charged P3, minors included -> I5",
            "--plant-majors-unpriced: the declared walk decisions dropped -> I10",
            "--plant-decision-stale: ETH's declared rule reading made P1 -> I6",
            "--plant-floor-above-worlds: every live floor lifted past every registered world -> I6 (VACUOUS)",
            "--plant-pin-dropped: rows dated after KAPPA_AS_OF appended and the store read unpinned -> I6 (VACUOUS)"],
    "green": ["the as-built blocks over the same live store at the same five sizes, and the "
              "same Monte Carlo worlds and the per-pair kappa floors: 10 of 10 invariants hold"],
    "same_path": "each plant wraps the SAME publish/carry functions the healthy run calls, on the same rows",
    "seeds": {"fixed": [20261013, 1, 7], "fresh": "--seed <the run day>"},
}

AS_OF = date(2026, 10, 12)
STORE = os.path.join(REPO, "data", "health", "per_instrument_cost.jsonl")
SIZES = (100.0, 1_000.0, 5_000.0, 10_000.0, 100_000.0)
SEEDS = (20261013, 1, 7)
SIGMAS = (0.56, 1.0, 1.5)
ASYM = (0.5, 1.0, 2.0)
KAPPAS = (0.5, 0.25, 0.8814, 1.0142, 1.0249)  # 0.8814, 1.0142, 1.0249: CL-433's registered break worlds (docstring)
CELLS = 100_000
ARTIFACT = os.path.join("artifacts", "cl216_cost_notional_basis_2026-10-13",
                        "result.json")
PLANTS = ("default-notional", "map-ignored", "carry-from-answered",
          "walk-charged", "lower-bound-dropped", "grid-drift",
          "r6-without-width", "p3-everywhere", "majors-unpriced",
          "decision-stale", "floor-above-worlds", "pin-dropped")


def load_rows():
    out = []
    with open(STORE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def _targets(idx):
    return [{"instrument": i, "venue": v,
             "asset_class": r.get("asset_class") or "crypto"}
            for (i, v), r in sorted(idx.items())]


def _map(row):
    m = row.get("round_trip_bps_by_notional")
    return {float(k): float(v) for k, v in m.items()} if isinstance(m, dict) else {}


def head_carry(block, kind, *, as_of, notional_usd=cl.CREATION_NOTIONAL_USD):
    """HEAD's rule, frozen verbatim in substance (cell_cost at 60a1c3e):
    re-price fx from `notional_usd or BLOCK_NOTIONAL_USD`, read no map."""
    rt = float(block["round_trip"])
    at = float(block.get("notional_usd") or cc.BLOCK_NOTIONAL_USD)
    if kind != "fx" or abs(at - float(notional_usd)) < 1e-9:
        return rt, ""
    sym = str(block.get("instrument") or "FX.FOREX")
    day = cl._day(as_of)
    spread = rt * 1e4 - cl._fx_commission_floor_bps(sym, day, at)
    return (cl._fx_commission_floor_bps(sym, day, float(notional_usd))
            + max(spread, 0.0)) / 1e4, "rebased"


# ------------------------------------------------------------------ plants

@contextlib.contextmanager
def planted(name):
    saved = (cc.cost_block, cc._measured_size_basis, cl.block_round_trip,
             pic.SIZE_GRID_USD, cl.walk_decision, dict(ke.WALK_CHARGE))
    orig_block, orig_basis, orig_carry = saved[0], saved[1], saved[2]
    try:
        if name == "default-notional":
            def blk(c, *, notional_usd=cc.BLOCK_NOTIONAL_USD):
                b = orig_block(c, notional_usd=notional_usd)
                if b["source"] == cc.VENUE_MEASUREMENT and b["round_trip"] is not None:
                    b["figure_notional_usd"] = float(notional_usd)
                    b["notional_basis"] = cc.MEASURED_AT_NOTIONAL
                    b["round_trip_is_lower_bound"] = False
                return b
            cc.cost_block = blk
        elif name == "lower-bound-dropped":
            def blk(c, *, notional_usd=cc.BLOCK_NOTIONAL_USD):
                b = orig_block(c, notional_usd=notional_usd)
                b["round_trip_is_lower_bound"] = False
                b["basis"] = b["basis"].replace("LOWER BOUND", "exact figure")
                return b
            cc.cost_block = blk
        elif name == "map-ignored":
            def basis(m):
                d = orig_basis(m)
                d["measured_round_trip_by_notional"] = None
                return d
            cc._measured_size_basis = basis
        elif name == "carry-from-answered":
            cl.block_round_trip = head_carry
        elif name == "walk-charged":
            def carry(block, kind, *, as_of, notional_usd=cl.CREATION_NOTIONAL_USD):
                rt, note = orig_carry(block, kind, as_of=as_of, notional_usd=notional_usd)
                snap = cl._map_at(block.get("touch_profile"), notional_usd, raw=True)
                if block.get("round_trip_is_lower_bound") and snap and snap.get("walk_bps"):
                    rt += snap["walk_bps"] / 1e4
                return rt, note
            cl.block_round_trip = carry
        elif name == "r6-without-width":
            def blk(c, *, notional_usd=cc.BLOCK_NOTIONAL_USD):
                b = orig_block(c, notional_usd=notional_usd)
                if b["source"] == cc.VENUE_MEASUREMENT and b["round_trip"] is not None:
                    b["can_answer_r6"] = True
                return b
            cc.cost_block = blk
        elif name == "grid-drift":
            pic.SIZE_GRID_USD = (33.0, 1_000.0, 5_000.0, 25_000.0, 100_000.0)
        elif name == "p3-everywhere":
            def every(inst):
                return dict(ke.walk_decision("ETH-USD"), instrument=str(inst))
            cl.walk_decision = every
        elif name == "majors-unpriced":
            ke.WALK_CHARGE.clear()
        elif name == "decision-stale":
            ke.WALK_CHARGE["ETH-USD"] = dict(ke.WALK_CHARGE["ETH-USD"],
                                             rule_reads="P1")
        elif name in ("floor-above-worlds", "pin-dropped"):
            pass                     # applied in run(), where the floors are read
        elif name:
            raise SystemExit(f"unknown plant {name}")
        yield
    finally:
        (cc.cost_block, cc._measured_size_basis, cl.block_round_trip,
         pic.SIZE_GRID_USD, cl.walk_decision, kept) = saved
        ke.WALK_CHARGE.clear()
        ke.WALK_CHARGE.update(kept)


# ------------------------------------------------------------- invariants

def invariants(rows):
    idx = cc.measured_index(rows, as_of=AS_OF)
    targets = _targets(idx)
    by_size = {n: cc.publish_cost_blocks(targets, as_of=AS_OF, notional_usd=n,
                                         measured_rows=rows) for n in SIZES}
    res = {}
    bad1 = bad2 = bad3 = 0
    seen1 = seen2 = seen3 = 0
    for n, blocks in by_size.items():
        for key, b in blocks.items():
            if b["source"] != cc.VENUE_MEASUREMENT:
                continue
            row = idx[key]
            stated = cc._finite(row.get("notional_usd"))
            mp = _map(row)
            fig, basis = b["figure_notional_usd"], b["notional_basis"]
            seen1 += 1
            ok = ((basis == cc.MEASURED_AT_NOTIONAL and fig == n
                   and (n in mp or stated == n) and b["round_trip"] is not None)
                  or (basis == cc.MEASURED_ELSEWHERE and fig == stated
                      and stated is not None and b["round_trip"] is None)
                  or (basis == cc.TOUCH_NO_NOTIONAL and fig is None
                      and stated is None))
            bad1 += not ok
            if n in mp and row.get("all_in_round_trip_bps") is not None:
                seen2 += 1
                bad2 += not (b["round_trip_bps"] is not None
                             and abs(b["round_trip_bps"] - mp[n]) < 1e-9)
            if stated is None and not mp:
                seen3 += 1
                bad3 += not (b["round_trip_is_lower_bound"] is True
                             and "LOWER BOUND" in b["basis"])
    res["I1_figure_notional_true"] = (bad1 == 0 and seen1 > 0, f"{seen1} measured blocks over 5 sizes; {bad1} misdeclared")
    res["I2_map_read"] = (bad2 == 0 and seen2 > 0, f"{seen2} (block, size) cells the row's map holds; {bad2} not read")
    seen9 = bad9 = 0
    for n, blocks in by_size.items():
        for _key, b in blocks.items():
            seen9 += 1
            if b["can_answer_r6"]:
                bad9 += not (b["round_trip"] is not None
                             and b["width_bps"] is not None)
    res["I9_no_point_as_band"] = (bad9 == 0 and seen9 > 0, f"{seen9} blocks over 5 sizes; {bad9} claim R6 without a figure and a width")
    res["I3_touch_lower_bound"] = (bad3 == 0 and seen3 > 0, f"{seen3} touch blocks; {bad3} not declared a lower bound")

    # I4 — the carry, on every live fx block published at the block notional
    b1000 = by_size[cc.BLOCK_NOTIONAL_USD]
    seen4 = bad4 = 0
    for key, b in sorted(b1000.items()):
        if b["source"] != cc.VENUE_MEASUREMENT or b["round_trip"] is None:
            continue
        if cl.cost_kind(key[0]) != "fx":
            continue
        mp = _map(idx[key])
        answered_elsewhere = dict(b, notional_usd=10_000.0)
        for n in (5_000.0, 10_000.0, 100_000.0, 1_000_000.0):
            got = cl.block_round_trip(b, "fx", as_of=AS_OF, notional_usd=n)[0] * 1e4
            alt = cl.block_round_trip(answered_elsewhere, "fx", as_of=AS_OF,
                                      notional_usd=n)[0] * 1e4
            seen4 += 1
            want = mp.get(n, got)
            bad4 += not (abs(got - want) < 1e-6 and abs(alt - got) < 1e-6)
    res["I4_carry_from_figure"] = (bad4 == 0 and seen4 > 0, f"{seen4} fx carries (map where held; same result when the block answers for another size); {bad4} wrong")

    # I5 + I8 — the charge at the creation notional
    seen5 = bad5 = seen8 = bad8 = 0
    for key, b in sorted(b1000.items()):
        if b["source"] != cc.VENUE_MEASUREMENT or b["round_trip"] is None:
            continue
        kind = cl.cost_kind(key[0])
        got, note = cl.block_round_trip(b, kind, as_of=AS_OF)
        if b["round_trip_is_lower_bound"]:
            seen5 += 1
            # CL-433: the share of the walk the instrument's RULED decision
            # charges (0 for every instrument without a bound).
            want = b["round_trip"] + _walk_share(b)
            bad5 += not (abs(got - want) < 1e-12 and "LOWER BOUND" in note)
        head = head_carry(b, kind, as_of=AS_OF)[0]
        seen8 += 1
        bad8 += abs(got - head) > 1e-9
    res["I5_touch_not_charged"] = (bad5 == 0 and seen5 > 0, f"{seen5} touch blocks carried to USD {cl.CREATION_NOTIONAL_USD:,.0f}; {bad5} charged other than the touch figure")
    res["I8_verdict_neutral"] = (bad8 == 0 and seen8 > 0, f"{seen8} live blocks; {bad8} charged differently from HEAD's rule")

    # I10 — each ruled instrument's decision, on every live touch block
    seen10 = bad10 = 0
    for key, b in sorted(b1000.items()):
        if (b["source"] != cc.VENUE_MEASUREMENT or b["round_trip"] is None
                or not b["round_trip_is_lower_bound"]):
            continue
        snap = cl._map_at(b.get("touch_profile"), cl.CREATION_NOTIONAL_USD, raw=True)
        if not (snap and snap.get("filled") and snap.get("walk_bps")):
            continue
        for inst, d in sorted(RULED_WALK.items()):
            seen10 += 1
            rb = dict(b, instrument=inst, venue="kraken")
            got = cl.block_round_trip(rb, "crypto", as_of=AS_OF)[0]
            want = b["round_trip"] + (ke.WALK_DESIGN_FRACTION[d]
                                      * max(float(snap["walk_bps"]), 0.0)) / 1e4
            bad10 += abs(got - want) > 1e-12
    res["I10_walk_by_pair"] = (bad10 == 0 and seen10 > 0, f"{seen10} (live touch block, ruled instrument) charges; {bad10} not the touch plus the ruled share of the walk (addendum 965)")

    # I7 — the grids
    meas, cov = set(pic.SIZE_GRID_USD), set(cc.SIZE_GRID_USD)
    need = cov | {cc.BLOCK_NOTIONAL_USD, cl.CREATION_NOTIONAL_USD}
    fx_maps = [set(_map(r)) for r in idx.values() if _map(r)]
    fx_ok = all(cc.BLOCK_NOTIONAL_USD in s for s in fx_maps)
    res["I7_grid_join"] = (need <= meas and cc.BLOCK_NOTIONAL_USD in cov and fx_ok,
                           f"missing from the measurement grid: {sorted(need - meas)}; "
                           f"{len(fx_maps)} live fx maps hold the block notional: {fx_ok}")
    return res


#: CL-433's RULED designs (ledger addendum 965, dated note of 2026-10-28),
#: frozen HERE so a change to the code's declared table is seen (I10).
RULED_WALK = {"BTC-USD": "P3", "ETH-USD": "P3", "SOL-USD": "P1"}

#: Added to every live floor before the rule is run; 0.0 in every healthy run.
#: The plant `floor-above-worlds` sets it to lift a floor past every world.
FLOOR_NUDGE = 0.0

#: CL-455 (option B, RULED 2026-10-29): the kappa store as of this date - the
#: rows whose `run_on` is on or before it. Re-pinned only by its own act.
KAPPA_AS_OF = "2026-10-29"
#: The plant `pin-dropped` sets it, and appends rows dated after the pin.
PIN_DROPPED = False


def kappa_rows(as_of=KAPPA_AS_OF):
    """The kappa store as of `as_of` (CL-455): rows with no `run_on` cannot be
    shown to be on or before it and are left out."""
    rows = ke.read_store(os.path.join(REPO, ke.KAPPA_STORE))
    if PIN_DROPPED:
        late = [dict(r, kappa=float(r["kappa"]) * 1.5, run_on="9999-12-31")
                for r in ke.clean_subset(rows) if r.get("pair") == "BTC-USD"]
        return rows + late
    return [r for r in rows if r.get("run_on") and str(r["run_on"]) <= as_of]


def _walk_share(b):
    """The share of the one-read walk a touch block's instrument is charged at
    the creation notional by its RULED decision (a round-trip fraction)."""
    if str(b.get("venue") or "").lower() != "kraken":
        return 0.0
    snap = cl._map_at(b.get("touch_profile"), cl.CREATION_NOTIONAL_USD, raw=True)
    walk = snap.get("walk_bps") if isinstance(snap, dict) and snap.get("filled") else None
    frac = ke.WALK_DESIGN_FRACTION[RULED_WALK.get(str(b.get("instrument")), "P1")]
    return frac * max(float(walk), 0.0) / 1e4 if (frac and walk is not None) else 0.0


# ------------------------------------------------------------ Monte Carlo

def _instruments(rows):
    idx = cc.measured_index(rows, as_of=AS_OF)
    out = []
    for _k, r in sorted(idx.items()):
        for p in r.get("profile") or []:
            if p.get("notional_usd") == cl.CREATION_NOTIONAL_USD and p.get("filled"):
                out.append((float(r["all_in_round_trip_bps"]),
                            max(float(p["impact_beyond_touch_bps"]), 0.0)))
    return out


def _world(inst, *, sigma, a, prior, seed, kappa=1.0, k0=1.0):
    rng = random.Random(seed)
    e = ek1 = ek2 = u = uf1 = uf2 = 0
    for _ in range(CELLS):
        t, m = inst[rng.randrange(len(inst))]
        truth = t + kappa * m * (1 + a)
        if prior == "U":
            g = rng.uniform(0, 3 * truth)
        else:
            g = (rng.uniform(0, truth) if rng.random() < 0.6
                 else rng.uniform(truth, 3 * truth))
        draw = m * math.exp(sigma * rng.gauss(0, 1) - sigma * sigma / 2)
        p1, p2 = g > t, g > t + k0 * draw
        if g > truth:
            e += 1; ek1 += p1; ek2 += p2
        else:
            u += 1; uf1 += p1; uf2 += p2
    return {"keep_p1": ek1 / e, "keep_alt": ek2 / e, "fund_p1": uf1 / u,
            "fund_alt": uf2 / u}


def monte_carlo(rows, seeds, kappa_floor):
    inst = _instruments(rows)
    ok = lambda w: w["keep_alt"] >= 0.95 and w["fund_alt"] < w["fund_p1"]  # noqa: E731
    reg = [(s, a, p, sd, _world(inst, sigma=s, a=a, prior=p, seed=sd))
           for s in SIGMAS for a in ASYM for p in ("U", "N60") for sd in seeds]
    brk = [(k, s, a, sd, _world(inst, sigma=s, a=a, prior="U", seed=sd, kappa=k))
           for k in KAPPAS if k >= kappa_floor for s in SIGMAS for a in ASYM
           for sd in seeds]
    p3 = [(k, s, a, _world(inst, sigma=s, a=a, prior="U", seed=seeds[0],
                           kappa=k, k0=0.5))
          for k in (1.0,) + KAPPAS if k >= kappa_floor for s in SIGMAS for a in ASYM]
    p2_reg = sum(ok(w) for *_x, w in reg)
    p2_brk = sum(ok(w) for *_x, w in brk)
    p3_ok = sum(ok(w) for *_x, w in p3)
    p2_adopt = p2_reg == len(reg) and p2_brk == len(brk)
    p3_adopt = p3_ok == len(p3)
    decision = "P2" if p2_adopt else ("P3" if p3_adopt else "P1")
    worst_brk = min((w["keep_alt"] for *_x, w in brk), default=None)
    return {"instruments": len(inst), "cells_per_world": CELLS,
            "p2_registered_worlds_passed": f"{p2_reg} of {len(reg)}",
            "p2_break_worlds_passed": f"{p2_brk} of {len(brk)}",
            "p2_worst_keep_under_break": worst_brk,
            "p3_worlds_passed": f"{p3_ok} of {len(p3)}",
            "designs_tried": 3, "decision": decision}


def per_pair(rows, seeds, mc_cache):
    """R-CL216-3's rule at each ruled pair's OWN live clean lower bound
    (CL-433, addendum 965), cached by floor so a plant re-runs no world.
    The store is read as of `KAPPA_AS_OF` (CL-455)."""
    floors = ke.pair_floors(kappa_rows())
    out = {}
    for inst in sorted(RULED_WALK):
        lo = (floors.get(inst) or {}).get("lower95")
        if lo is None:
            out[inst] = {"floor": None, "decision": None}
            continue
        f = round(float(lo), 4) + FLOOR_NUDGE
        if ("floor", f) not in mc_cache:
            mc_cache[("floor", f)] = monte_carlo(rows, seeds, f)
        mc = mc_cache[("floor", f)]
        # Addendum 953 refused a decision on "0 of 0" break worlds; a floor
        # above every registered world reads VACUOUS, never the design the
        # empty test would adopt, so the pair goes STALE (RED) until a world
        # at or above its bound is registered.
        vacuous = (mc["p2_break_worlds_passed"].endswith(" of 0")
                   or mc["p3_worlds_passed"].endswith(" of 0"))
        out[inst] = {"floor": f, "n": floors[inst]["n"],
                     "decision": "VACUOUS" if vacuous else mc["decision"],
                     "p2_break": mc["p2_break_worlds_passed"],
                     "p3": mc["p3_worlds_passed"]}
    return out


def run(plant, seeds, kappa_floor, mc_cache):
    global FLOOR_NUDGE, PIN_DROPPED
    rows = load_rows()
    if plant in ("floor-above-worlds", "pin-dropped"):
        # read the per-pair decision INSIDE this plant, never from the cache
        if plant == "floor-above-worlds":
            FLOOR_NUDGE = 10.0
        else:
            PIN_DROPPED = True
        try:
            pairs = per_pair(rows, seeds, {})
        finally:
            FLOOR_NUDGE = 0.0
            PIN_DROPPED = False
    else:
        if "pairs" not in mc_cache:
            mc_cache["pairs"] = per_pair(rows, seeds, mc_cache)
        pairs = mc_cache["pairs"]
    with planted(plant):
        res = invariants(rows)
        # read INSIDE the planted block, so a plant on the table is seen
        declared = {k: d.get("rule_reads") for k, d in ke.WALK_CHARGE.items()}
    stale = sorted(k for k in RULED_WALK
                   if pairs[k]["decision"] is None
                   or declared.get(k) != pairs[k]["decision"])
    if "mc" not in mc_cache:
        mc_cache["mc"] = monte_carlo(rows, seeds, kappa_floor)
    mc = mc_cache["mc"]
    # RE-POINTED 2026-10-28 (R-F118-2's route, addendum 936) to ledger
    # addendum 965 and its dated note of 2026-10-28: the decision is per
    # instrument; the pooled run is recorded and no longer decides.
    res["I6_charge_rule"] = (
        not stale and res["I5_touch_not_charged"][0] and res["I10_walk_by_pair"][0],
        f"per pair at its own clean bound, store as of {KAPPA_AS_OF}: " + "; ".join(
            f"{k} floor {v['floor']} -> {v['decision']} (declared rule reading "
            f"{declared.get(k)}, charged {RULED_WALK[k]})" for k, v in sorted(pairs.items()))
        + (f"; STALE, re-run and re-declare: {stale}" if stale else "")
        + f"; pooled floor {kappa_floor} -> {mc['decision']} (recorded, not deciding)")
    return res, dict(mc, per_pair=pairs)


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None,
                    help="a FRESH seed, added to the fixed three")
    ap.add_argument("--kappa-floor", type=float, default=0.0,
                    help="drop break-test worlds below a MEASURED kappa")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--record", default=None)
    args = ap.parse_args()
    if not os.path.exists(STORE):
        print(f"UNMEASURED: the live store {STORE} is absent (live stores are "
              "out of git since F58); this gate reads it and refuses without it")
        return 2
    seeds = SEEDS + ((args.seed,) if args.seed is not None else ())
    cache = {}
    chosen = [p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))]
    if chosen:
        res, _mc = run(chosen[0], seeds, args.kappa_floor, cache)
        red = [k for k, (ok, _w) in res.items() if not ok]
        print(f"PLANT {chosen[0]}: " + ("RED (plant seen) " + str(red) if red
                                        else "GREEN — PLANT MISSED"))
        return 1 if red else 0

    res, mc = run(None, seeds, args.kappa_floor, cache)
    plants = {}
    if args.all_plants:
        for p in PLANTS:
            pr, _ = run(p, seeds, args.kappa_floor, cache)
            plants[p] = sorted(k for k, (ok, _w) in pr.items() if not ok)
    green = all(ok for ok, _w in res.values())
    plants_ok = all(plants.values()) if plants else True
    record = {"gate": "mc_cl216_cost_notional_basis", "as_of": AS_OF.isoformat(),
              "seeds": list(seeds), "invariants": {k: {"holds": ok, "what": w}
                                                    for k, (ok, w) in sorted(res.items())},
              "monte_carlo": mc, "plants": plants}
    text = json.dumps(record, indent=1, sort_keys=True)
    digest = hashlib.sha1(text.encode()).hexdigest()[:12]
    for k, (ok, w) in sorted(res.items()):
        print(f"  {'OK  ' if ok else 'FAIL'} {k}: {w}")
    print("  MC:", json.dumps(mc, sort_keys=True))
    for p, red in plants.items():
        print(f"  PLANT {p:22s} {'RED (plant seen) ' + str(red) if red else 'GREEN — PLANT MISSED'}")
    out = gate_report.write_record(text, args.record or ARTIFACT) if args.seed is None else None
    n_inv = len(res)
    held = sum(ok for ok, _w in res.values())
    verdict = ("GREEN" if green and plants_ok else "RED")
    print(f"{verdict}: {held} of {n_inv} invariants hold; "
          + (f"{sum(bool(v) for v in plants.values())} of {len(plants)} plants RED "
             f"with {len(plants)} of {len(PLANTS)} plants actually RUN"
             if plants else "plants not run (use --all-plants)")
          + f"; sha1 {digest}" + (f"; record {out}" if out else ""))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
