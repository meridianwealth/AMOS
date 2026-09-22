"""BREAK-TEST of the BROKER-PAPER TWIN proposal (2026-09-22, ledger
addendum 330). Hussain: "break test this method and compare it with the
best in class paper trading method ... see if this is the right approach
or if there is a better API we can purchase which can help us stay lean
by design or can improve our paper trading."

THE PROPOSAL UNDER TEST (mine, stated the turn before): run the same
decision through the deterministic twin AND through an IBKR paper
account, and treat the gap between the two fills as the implementation-
shortfall measurement the estate has no data for.

WHAT THE VENDORS ACTUALLY DO (read 2026-09-22, cited in the addendum):
IBKR paper "fills are simulated from the top of the book, no deep book
access" and fill at the displayed bid/ask; corporate actions such as
dividends and splits are NOT processed in paper accounts; API limit
orders are sometimes filled better than the limit. Alpaca paper is the
same top-of-book simulation on real-time quotes, free, no gateway.
NautilusTrader (open source) is the best-in-class reference: L1/L2/L3
books, configurable fill models WITH QUEUE POSITION, latency models,
deterministic and reproducible.

ARMS, PRE-REGISTERED (written before the first run):
  A. OBSERVATION RATE. Per instrument per week: paired broker-paper
     fills (from the estate's own measured trade rate) vs spread
     observations from the quote sampler already committed (addendum
     326). The proposal is the better instrument for cost only if it
     yields MORE observations. Pre-registered expectation: it does not.
  B. POWER. Weeks of paired fills needed to detect a GAP_BPS difference
     in execution cost at 95% confidence and 80% power, given the
     paired dispersion. Pre-registered bar: a channel that needs more
     than HORIZON_WEEKS to answer cannot inform this decision, and the
     proposal fails on its own stated purpose.
  C. THE CORPORATE-ACTION CONFOUND, ON REAL DATA. Our feed is
     adjusted_close (returns correct for dividends and splits); the
     broker's paper account does not process them. So the two lanes
     diverge for a reason that is not execution. Measured on the
     estate's own tester instruments over the last WINDOW bars: the
     per-event divergence between close and adjusted_close. Pre-
     registered bar: if the typical event exceeds GAP_BPS, the
     comparison is confounded by an effect larger than its signal.
  D. UNIQUE INFORMATION. Enumerate, mechanically, what a broker paper
     fill measures that the estate does not already hold: commission
     (the what-if preview gives it at any size, instantly), spread (the
     quote sampler gives it), slippage beyond the quote and queue
     position (the vendors' own documentation says their simulators
     fill AT the displayed quote from the top of book, so they model
     neither). Pre-registered expectation: the unique contribution is
     the order-path behaviours (rejection, partial fill, tick rounding,
     session hours), not any price measurement.
  E. REPLAY. The twin is deterministic and was re-run many times today;
     a broker-paper lane is single-pass wall-clock and can never be
     re-run on the same data. Recorded as the asymmetry it is.
VERDICT: the proposal survives only if A, B and C all favour it. Any one
of them against it refutes it as a MEASUREMENT channel (it may still be
justified as an operational drill, which arm D scores).
Artifact: artifacts/break_broker_paper_twin.json.
"""
from __future__ import annotations

import csv
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: The gap the channel exists to measure, bps of a round trip. A priori,
#: UNRULED: the difference between our declared 5.51 bps/side equity
#: interim and a plausible measured figure is of this order.
GAP_BPS = 5.0
#: Paired dispersion, bps: the variation of (actual fill cost - modelled
#: fill cost) trade to trade. A priori, UNRULED, taken as the order of
#: the measured intraday spread on a liquid name (Roll-15m, AMD 21 bps).
PAIRED_SD_BPS = 15.0
#: The horizon inside which an answer is useful, weeks.
HORIZON_WEEKS = 26
#: The quote sampler's committed default: samples per run, runs per week.
SAMPLER_SAMPLES = 30
SAMPLER_RUNS_PER_WEEK = 5
WINDOW = 250


def measured_trade_rate() -> dict:
    """The estate's own T1 trade rate: trade rows and twin-days on the
    record, not an assumption."""
    tel = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/telemetry.jsonl"),
                                       encoding="utf-8") if l.strip()]
    trades = [r for r in tel if r.get("fills")]
    st = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/t1_state.jsonl"),
                                      encoding="utf-8") if l.strip()]
    days = sorted({r["last_date"] for r in st if r.get("last_date")})
    twins = len({r["strategy_id"] for r in st})
    import datetime as dt
    span_days = (dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[0])).days or 1
    weeks = span_days / 7.0
    return {"trade_rows": len(trades), "twins": twins, "first": days[0], "last": days[-1],
            "weeks": round(weeks, 2),
            "trades_per_week_book": round(len(trades) / weeks, 3),
            "trades_per_week_per_twin": round(len(trades) / weeks / twins, 4)}


def arm_a(rate: dict) -> dict:
    per_twin = rate["trades_per_week_per_twin"]
    sampler = SAMPLER_SAMPLES * SAMPLER_RUNS_PER_WEEK
    ratio = sampler / per_twin if per_twin else float("inf")
    return {"ok": per_twin > sampler,
            "broker_paired_fills_per_instrument_per_week": per_twin,
            "sampler_spread_observations_per_instrument_per_week": sampler,
            "sampler_advantage_ratio": round(ratio, 1),
            "reading": ("the quote sampler yields ~%.0fx more observations about the "
                        "same quantity, for one API call per sample and no order path"
                        % ratio)}


def arm_b(rate: dict) -> dict:
    # paired t-test sample size, two-sided 95%, 80% power
    n = ((1.959963985 + 0.8416212336) ** 2) * (PAIRED_SD_BPS / GAP_BPS) ** 2
    n = math.ceil(n)
    per_week_book = rate["trades_per_week_book"]
    per_week_twin = rate["trades_per_week_per_twin"]
    weeks_book = n / per_week_book if per_week_book else float("inf")
    weeks_twin = n / per_week_twin if per_week_twin else float("inf")
    return {"ok": weeks_book <= HORIZON_WEEKS,
            "paired_fills_needed": n, "gap_bps": GAP_BPS, "paired_sd_bps": PAIRED_SD_BPS,
            "weeks_pooled_across_book": round(weeks_book, 1),
            "weeks_per_instrument": round(weeks_twin, 1),
            "horizon_weeks": HORIZON_WEEKS,
            "reading": ("pooling across instruments mixes venues, spreads and sizes, so the "
                        "per-instrument figure is the honest one")}


def arm_c() -> dict:
    """Real data: how far apart are close and adjusted_close, and how big
    is a single adjustment event, for the instruments the tester holds."""
    reg = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/registry.jsonl"),
                                       encoding="utf-8") if l.strip()]
    out, events = {}, []
    for s in reg:
        inst = s["instrument"]
        safe = inst.replace("/", "-").replace(".", "_")
        p = os.path.join(ROOT, "data/cache", f"{safe}_ohlcv.csv")
        if not os.path.exists(p):
            out[inst] = {"ohlcv": "absent"}
            continue
        rows = list(csv.DictReader(open(p, encoding="utf-8")))[-WINDOW:]
        ratios = []
        for r in rows:
            try:
                c, a = float(r["close"]), float(r["adjusted_close"])
            except (KeyError, ValueError):
                continue
            if c > 0 and a > 0:
                ratios.append(a / c)
        if len(ratios) < 3:
            out[inst] = {"ohlcv": "too few bars"}
            continue
        # an ADJUSTMENT EVENT is a day on which the factor changes
        steps = [abs(ratios[i] / ratios[i - 1] - 1) * 1e4 for i in range(1, len(ratios))]
        evt = [x for x in steps if x > 1.0]      # > 1 bp: a real event, not float noise
        out[inst] = {"bars": len(ratios), "factor_first": round(ratios[0], 6),
                     "factor_last": round(ratios[-1], 6),
                     "total_drift_bps": round(abs(ratios[-1] / ratios[0] - 1) * 1e4, 1),
                     "adjustment_events": len(evt),
                     "median_event_bps": round(statistics.median(evt), 1) if evt else 0.0,
                     "max_event_bps": round(max(evt), 1) if evt else 0.0}
        events.extend(evt)
    med = round(statistics.median(events), 1) if events else 0.0
    return {"ok": med <= GAP_BPS, "instruments": out,
            "adjustment_events_total": len(events), "median_event_bps": med,
            "max_event_bps": round(max(events), 1) if events else 0.0,
            "reading": ("the broker's paper account does not process dividends or splits; "
                        "our feed does. every event of this size enters the lane gap as a "
                        "non-execution difference")}


def arm_d() -> dict:
    channels = {
        "commission per side at a stated size": {
            "already_held_by": "what-if order preview (addendum 326)",
            "broker_paper_adds": "nothing: the preview returns the broker's own figure "
                                 "instantly, at any size, without waiting for a trade"},
        "bid-ask spread": {
            "already_held_by": "quote sampler (addendum 326) and the venue snapshot",
            "broker_paper_adds": "nothing material: the simulator fills AT the displayed "
                                 "quote, so a fill reveals the same quote the sampler reads"},
        "slippage beyond the quote": {
            "already_held_by": "nothing",
            "broker_paper_adds": "nothing: documented to fill from the top of the book at "
                                 "the displayed price, so it models no slippage at all"},
        "queue position / passive fill probability": {
            "already_held_by": "nothing",
            "broker_paper_adds": "nothing: no deep book access, no queue model"},
        "market impact": {
            "already_held_by": "nothing (the registry's coefficient is 0.0, declared)",
            "broker_paper_adds": "nothing: no impact simulated"},
        "order-path behaviour (reject, partial, tick rounding, hours, corporate actions)": {
            "already_held_by": "nothing",
            "broker_paper_adds": "THIS is its unique contribution, and it is operational "
                                 "rehearsal rather than price measurement"},
    }
    unique_price = [k for k, v in channels.items()
                    if v["already_held_by"] == "nothing" and "THIS" in v["broker_paper_adds"]]
    return {"ok": False if len(unique_price) == 0 else True,
            "channels": channels,
            "unique_contribution": "order-path behaviour only",
            "reading": "every PRICE quantity is either already measured more cheaply or not "
                       "modelled by the broker's simulator either"}


def arm_e() -> dict:
    return {"twin": "deterministic, replayable, re-run on demand (the suite re-ran it "
                    "many times today)",
            "broker_paper": "single pass, wall-clock, never re-runnable on the same data",
            "reading": "a defect found next month can be re-measured on the twin and "
                       "cannot be re-measured on the broker lane"}


def main() -> int:
    rate = measured_trade_rate()
    rep = {"measured_trade_rate": rate, "gap_bps": GAP_BPS}
    rep["A_observation_rate"] = arm_a(rate)
    rep["B_power"] = arm_b(rate)
    rep["C_corporate_action_confound"] = arm_c()
    rep["D_unique_information"] = arm_d()
    rep["E_replay"] = arm_e()
    favours = {"A": rep["A_observation_rate"]["ok"], "B": rep["B_power"]["ok"],
               "C": rep["C_corporate_action_confound"]["ok"]}
    rep["proposal_survives_as_measurement_channel"] = all(favours.values())
    rep["favours"] = favours
    rep["verdict"] = ("REFUTED as a measurement channel; justified only as an operational "
                      "drill" if not all(favours.values()) else "SURVIVES")
    with open(os.path.join(ROOT, "artifacts", "break_broker_paper_twin.json"), "w",
              encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    slim = {k: (v if k not in ("C_corporate_action_confound", "D_unique_information")
                else {kk: vv for kk, vv in v.items() if kk not in ("instruments", "channels")})
            for k, v in rep.items()}
    print(json.dumps(slim, indent=1, default=float))
    print("\nper-instrument adjustment drift:")
    for inst, d in rep["C_corporate_action_confound"]["instruments"].items():
        print(" ", inst, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
