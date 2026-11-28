"""CL-800 (F205): is every venue disagreement refused at the boundary, and is
an agreeing pair left exactly where it was?

`RuntimePipeline.process_market_event` is handed two venues. Compliance judges
`instrument.venue`; the session calendar, the halt register, the venue rules
and cost read the event's. Register row H2 (CP-VENUE-IDENTITY) rules that a
disagreement is REFUSED, naming both, and not resolved to either. The guard is
`RuntimePipeline._venue_identity_halt`, called right after COMPONENTS.

This gate draws (instrument venue, event venue) worlds from the venue strings
the code and its tests hold, on two instruments and a spread of decision
moments, and runs each world through the SHIPPED pipeline and through a twin
whose guard never fires. A fresh pipeline per run: the pipeline keeps a view
of the feed, and one world must not colour the next.

Usage:  py -3.14 scripts/mc_cl800_venue_identity.py [--reps 400] [--seed N] [--no-write]
        add --plant-none | --plant-casefold | --plant-cost-only
Writes `artifacts/mc_cl800_venue_identity.json`. Exit 0 GREEN, 1 RED; under a
plant, exit 0 when the plant read RED.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.compliance.universe import InstrumentSpec  # noqa: E402
from adaptive_apex.runtime.pipeline import RuntimePipeline  # noqa: E402

R24 = {
    "red": [
        "--plant-none: the guard never fires, the shipped state before CL-800 - a kraken instrument beside an ibkr event is judged on one venue and priced on the other",
        "--plant-casefold: the guard compares case-folded - KRX beside krx passes, and the registries downstream key on the exact string",
        "--plant-cost-only: the guard sits before cost alone, the register row's literal locus - the session calendar has already read a venue compliance never judged",
    ],
    "green": [
        "I1 every disagreeing world (unequal, absent or empty on either side) is SKIPPED at VENUE_IDENTITY with NO_TRADE, a reason naming both venues, and nothing judged or priced; none raises",
        "I2 every agreeing world ends exactly where the guardless twin ends: the same stage, status, action and reasons, or the same exception",
        "I3 the draw is not vacuous: each disagreement kind is drawn, and the agreeing worlds reach at least three distinct ends, and at least one is judged by compliance and returned",
    ],
    "same_path": "plants and twins run the same RuntimePipeline on the same world; each plant changes only _venue_identity_halt, and cost-only also where its answer is applied",
    "seeds": {"fixed": [800, 4472], "fresh": "the run day"},
}

ART = os.path.join(REPO, "artifacts", "mc_cl800_venue_identity.json")

#: The venue strings the code and its tests hold (research note, own
#: measurement): the two registered venues, two that no calendar knows, the
#: one upper/lower pair in code, a case variant of a registered venue, and
#: T1's old default.
VENUES = ("kraken", "ibkr", "coinbase", "binance", "krx", "KRX", "Kraken",
          "replay")
ABSENT = ("", None)
INSTRUMENTS = (
    dict(symbol="BTC-USD", asset_class="crypto", instrument_type="spot"),
    dict(symbol="ISUS", asset_class="equity", instrument_type="etf"),
)
MOMENTS = ("2026-06-15T08:00:00Z", "2026-06-15T14:00:00Z",
           "2026-08-10T14:30:00Z", "2026-08-15T14:30:00Z",
           "2026-10-05T15:00:00Z", "2026-10-05T03:00:00Z")
SCREENED = (None, _dt.date(2026, 8, 6), _dt.date(2026, 10, 1))
KINDS = ("unequal_registered", "unregistered_event", "case_only",
         "missing_key", "absent_side", "both_absent")


def _fold(v):
    return v.lower() if isinstance(v, str) else v


class _NoGuard(RuntimePipeline):
    @staticmethod
    def _venue_identity_halt(instrument, venue):
        return None


class _Casefold(RuntimePipeline):
    @staticmethod
    def _venue_identity_halt(instrument, venue):
        a, b = _fold(getattr(instrument, "venue", None)), _fold(venue)
        if isinstance(a, str) and a and a == b:
            return None
        return RuntimePipeline._venue_identity_halt(instrument, venue)


class _CostOnly(_NoGuard):
    """The guard applied where the register row first put it: at cost. Every
    stage ahead of cost runs on the pair as handed."""

    def process_market_event(self, instrument, market_event):
        result = super().process_market_event(instrument, market_event)
        halt = RuntimePipeline._venue_identity_halt(
            instrument, market_event.get("venue"))
        if halt is not None and result.cost is not None:
            import dataclasses
            return dataclasses.replace(
                result, status="SKIPPED", stage="VENUE_IDENTITY", cost=None,
                intent=None)
        return result


PLANTS = {"": RuntimePipeline, "none": _NoGuard, "casefold": _Casefold,
          "cost_only": _CostOnly}


def draw(rng: random.Random) -> dict:
    """One world. Half agree; the rest are spread over the disagreement kinds."""
    inst = dict(rng.choice(INSTRUMENTS))
    event = {
        "ts": rng.choice(MOMENTS), "symbol": inst["symbol"],
        "liquidity_role": "taker", "fees_bps": 10.0, "close_d": 105.0,
        "ema_50_d": 100.0, "ema_200_d": 92.0, "adx_14_d": 38.0,
        "atr_20_d": 2.5, "close_4h": 111.0, "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2, "true_range_4h": 1.8, "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0, "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    kind = "agree" if rng.random() < 0.5 else rng.choice(KINDS)
    spec_v = rng.choice(("kraken", "ibkr") if rng.random() < 0.7 else VENUES)
    if kind == "agree":
        event["venue"] = spec_v
    elif kind == "unequal_registered":
        spec_v = rng.choice(("kraken", "ibkr"))
        event["venue"] = "ibkr" if spec_v == "kraken" else "kraken"
    elif kind == "unregistered_event":
        event["venue"] = rng.choice([v for v in ("coinbase", "binance", "replay")
                                     if v != spec_v])
    elif kind == "case_only":
        spec_v, event["venue"] = rng.choice(
            (("kraken", "Kraken"), ("Kraken", "kraken"), ("krx", "KRX"),
             ("KRX", "krx"), ("ibkr", "IBKR")))
    elif kind == "missing_key":
        pass
    elif kind == "absent_side":
        if rng.random() < 0.5:
            event["venue"] = rng.choice(ABSENT)
        else:
            event["venue"], spec_v = spec_v, rng.choice(ABSENT)
    else:
        spec_v = rng.choice(ABSENT)
        event["venue"] = rng.choice(ABSENT)
    inst.update(venue=spec_v, sharia_approved=True)
    return {"kind": kind, "instrument": inst, "event": event,
            "screening_as_of": rng.choice(SCREENED)}


def end_of(cls, world: dict) -> dict:
    """Where one world ends in one pipeline: its stage and decision, or the
    exception it raised. A fresh pipeline and a fresh event each time."""
    spec = InstrumentSpec(**world["instrument"])
    try:
        r = cls(screening_as_of=world["screening_as_of"]).process_market_event(
            instrument=spec, market_event=dict(world["event"]))
    except Exception as exc:  # the raise IS the end being compared
        return {"raised": type(exc).__name__}
    return {"stage": r.stage, "status": r.status,
            "action": r.decision.action,
            "reasons": [str(x) for x in r.decision.reasons],
            "judged": r.compliance is not None, "priced": r.cost is not None,
            "session": r.session_state is not None}


def refused_cleanly(end: dict, world: dict) -> bool:
    want = (f"VENUE_IDENTITY:spec={world['instrument']['venue']}"
            f":event={world['event'].get('venue')}")
    return (end.get("stage") == "VENUE_IDENTITY"
            and end.get("status") == "SKIPPED"
            and end.get("action") == "NO_TRADE"
            and end.get("reasons") == [want]
            and not end["judged"] and not end["priced"]
            and not end["session"])


def run(reps: int, seed: int, plant: str) -> dict:
    rng = random.Random(seed)
    cls = PLANTS[plant]
    kinds = {k: 0 for k in ("agree",) + KINDS}
    i1, i2, ends, judged = [], [], {}, 0
    for _ in range(reps):
        world = draw(rng)
        kinds[world["kind"]] += 1
        end = end_of(cls, world)
        if world["kind"] == "agree":
            twin = end_of(_NoGuard, world)
            key = end.get("stage") or f"RAISE:{end.get('raised')}"
            ends[key] = ends.get(key, 0) + 1
            judged += bool(end.get("judged"))
            if end != twin or end.get("stage") == "VENUE_IDENTITY":
                i2.append({"world": world, "end": end, "twin": twin})
        elif not refused_cleanly(end, world):
            i1.append({"world": world, "end": end})
    return {"kinds": kinds, "agreeing_ends": ends, "I1_breaks": i1,
            "I2_breaks": i2,
            "past_compliance": judged}


def judge(res: dict) -> dict:
    out = {
        "I1": not res["I1_breaks"],
        "I2": not res["I2_breaks"],
        "I3": (all(res["kinds"][k] > 0 for k in KINDS)
               and len(res["agreeing_ends"]) >= 3
               and res["past_compliance"] > 0),
    }
    out["green"] = all(out.values())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true", help="seed from --run-day")
    ap.add_argument("--run-day", default=None, help="YYYY-MM-DD, threaded (S8)")
    ap.add_argument("--no-write", action="store_true")
    for p in ("none", "casefold", "cost-only"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p.replace("-", "_") for p in ("none", "casefold", "cost-only")
                  if getattr(a, f"plant_{p.replace('-', '_')}")), "")
    seed = a.seed
    if a.fresh:
        if not a.run_day:
            ap.error("--fresh needs --run-day")
        seed = int(_dt.date.fromisoformat(a.run_day).strftime("%Y%m%d"))
    res = run(a.reps, seed, plant)
    verdict = judge(res)
    shown = {**res, "I1_breaks": res["I1_breaks"][:6],
             "I2_breaks": res["I2_breaks"][:6],
             "I1_break_count": len(res["I1_breaks"]),
             "I2_break_count": len(res["I2_breaks"])}
    out = {"R24": R24, "seed": seed, "reps": a.reps, "plant": plant or None,
           "verdict": verdict, **shown}
    print(json.dumps({"seed": seed, "plant": plant or None, **verdict,
                      "kinds": res["kinds"],
                      "agreeing_ends": res["agreeing_ends"],
                      "I1_break_count": len(res["I1_breaks"]),
                      "I2_break_count": len(res["I2_breaks"])}, default=str))
    if not a.no_write and not plant:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, default=str), ART)
    if plant:
        return 0 if not verdict["green"] else 1
    return 0 if verdict["green"] else 1


if __name__ == "__main__":
    sys.exit(main())
