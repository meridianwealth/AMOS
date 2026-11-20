"""CL-927 (F205): is every SYMBOL disagreement refused at the boundary, and
is an agreeing pair left exactly where it was?

The other half of `scripts/mc_cl800_venue_identity.py`, and built on it: the
event fields, the decision moments, the screening dates and `end_of` are that
gate's own (one owner of the worlds). Here the venue pair always agrees and
the SYMBOL pair is drawn. `RuntimePipeline._symbol_identity_halt` is asked
right after the venue guard; cost and compliance resolve on the instrument's
symbol while source health, the halt register, sizing and every result read
the event's.

Each world runs through the SHIPPED pipeline and, when the pair agrees,
through a twin whose symbol guard never fires. A fresh pipeline per run.

Usage:  py -3.14 scripts/mc_cl927_symbol_identity.py [--reps 400] [--seed N] [--no-write]
        add --plant-none | --plant-casefold | --plant-cost-only
Writes `artifacts/mc_cl927_symbol_identity.json`. Exit 0 GREEN, 1 RED; under
a plant, exit 0 when the plant read RED.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.runtime.pipeline import RuntimePipeline  # noqa: E402
import mc_cl800_venue_identity as venue_gate  # noqa: E402

R24 = {
    "red": [
        "--plant-none: the symbol guard never fires, the shipped state before CL-927 - a BTC-USD instrument beside an ETH-USD event is judged and priced as one and halted, sized and recorded as the other",
        "--plant-casefold: the guard compares case-folded - BTC-USD beside btc-usd passes, and the registries downstream key on the exact string",
        "--plant-cost-only: the guard sits before cost alone - source health, the halt register and compliance have already read a pair that disagrees",
    ],
    "green": [
        "I1 every disagreeing world (unequal, absent or empty on either side) is SKIPPED at SYMBOL_IDENTITY with NO_TRADE, a reason naming both symbols, and nothing judged or priced; none raises",
        "I2 every agreeing world ends exactly where the guardless twin ends: the same stage, status, action and reasons, or the same exception",
        "I3 the draw is not vacuous: each disagreement kind is drawn, and the agreeing worlds reach at least three distinct ends, at least one judged by compliance and returned",
    ],
    "same_path": "plants and twins run the same RuntimePipeline on the same world; each plant changes only _symbol_identity_halt, and cost-only also where its answer is applied",
    "seeds": {"fixed": [927, 4377], "fresh": "the run day"},
}

ART = os.path.join(REPO, "artifacts", "mc_cl927_symbol_identity.json")

#: (symbol, its venue, asset class, instrument type): two the registries
#: hold, and two they do not, so agreeing worlds reach more than one end.
INSTRUMENTS = (
    ("BTC-USD", "kraken", "crypto", "spot"),
    ("ISUS", "ibkr", "equity", "etf"),
    ("ETH-USD", "kraken", "crypto", "spot"),
    ("NOT-LISTED-USD", "kraken", "crypto", "spot"),
)
ABSENT = ("", None)
KINDS = ("unequal_registered", "unlisted_event", "case_only", "missing_key",
         "absent_side", "both_absent")


class _NoGuard(RuntimePipeline):
    @staticmethod
    def _symbol_identity_halt(instrument, symbol):
        return None


class _Casefold(RuntimePipeline):
    @staticmethod
    def _symbol_identity_halt(instrument, symbol):
        a = getattr(instrument, "symbol", None)
        if (isinstance(a, str) and a and isinstance(symbol, str)
                and a.lower() == symbol.lower()):
            return None
        return RuntimePipeline._symbol_identity_halt(instrument, symbol)


class _CostOnly(_NoGuard):
    def process_market_event(self, instrument, market_event):
        result = super().process_market_event(instrument, market_event)
        halt = RuntimePipeline._symbol_identity_halt(
            instrument, market_event.get("symbol"))
        if halt is not None and result.cost is not None:
            return dataclasses.replace(
                result, status="SKIPPED", stage="SYMBOL_IDENTITY", cost=None,
                intent=None)
        return result


PLANTS = {"": RuntimePipeline, "none": _NoGuard, "casefold": _Casefold,
          "cost_only": _CostOnly}


def draw(rng: random.Random) -> dict:
    """One world: the venue gate's own world with its venue pair made to
    agree, then a symbol pair drawn. Half agree."""
    world = venue_gate.draw(rng)
    spec_s, venue, klass, itype = rng.choice(INSTRUMENTS)
    event = world["event"]
    event["venue"] = venue
    kind = "agree" if rng.random() < 0.5 else rng.choice(KINDS)
    if kind == "agree":
        event["symbol"] = spec_s
    elif kind == "unequal_registered":
        spec_s = rng.choice(("BTC-USD", "ETH-USD"))
        event["symbol"] = "ETH-USD" if spec_s == "BTC-USD" else "BTC-USD"
    elif kind == "unlisted_event":
        event["symbol"] = rng.choice(
            [s for s in ("DOGE-USD", "XYZ", "BTC-USD.CC") if s != spec_s])
    elif kind == "case_only":
        spec_s, event["symbol"] = rng.choice(
            (("BTC-USD", "btc-usd"), ("btc-usd", "BTC-USD"),
             ("ISUS", "Isus"), ("ETH-USD", "Eth-Usd")))
    elif kind == "missing_key":
        event.pop("symbol", None)
    elif kind == "absent_side":
        if rng.random() < 0.5:
            event["symbol"] = rng.choice(ABSENT)
        else:
            event["symbol"], spec_s = spec_s, rng.choice(ABSENT)
    else:
        spec_s = rng.choice(ABSENT)
        event["symbol"] = rng.choice(ABSENT)
    world["kind"] = kind
    world["instrument"] = dict(symbol=spec_s, venue=venue, asset_class=klass,
                               instrument_type=itype, sharia_approved=True)
    return world


def refused_cleanly(end: dict, world: dict) -> bool:
    want = (f"SYMBOL_IDENTITY:spec={world['instrument']['symbol']}"
            f":event={world['event'].get('symbol')}")
    return (end.get("stage") == "SYMBOL_IDENTITY"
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
        end = venue_gate.end_of(cls, world)
        if world["kind"] == "agree":
            twin = venue_gate.end_of(_NoGuard, world)
            key = end.get("stage") or f"RAISE:{end.get('raised')}"
            ends[key] = ends.get(key, 0) + 1
            judged += bool(end.get("judged"))
            if end != twin or end.get("stage") == "SYMBOL_IDENTITY":
                i2.append({"world": world, "end": end, "twin": twin})
        elif not refused_cleanly(end, world):
            i1.append({"world": world, "end": end})
    return {"kinds": kinds, "agreeing_ends": ends, "I1_breaks": i1,
            "I2_breaks": i2, "judged_and_returned": judged}


def judge(res: dict) -> dict:
    out = {
        "I1": not res["I1_breaks"],
        "I2": not res["I2_breaks"],
        "I3": (all(res["kinds"][k] > 0 for k in KINDS)
               and len(res["agreeing_ends"]) >= 3
               and res["judged_and_returned"] > 0),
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
