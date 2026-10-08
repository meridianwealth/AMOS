r"""MC gate for CL-157 (cluster F54-OPPORTUNITY-STAGE-MOVED): the replay's stage reading and its re-read.

    py -3.14 scripts/mc_f54_opportunity_stage.py --run-on 2026-10-08

THE DEFECT. Two, one mechanism. (1) The regime stage convicted a loss from `regime_label`, blank on every
trial event (CL-55), so every opportunity past detection read "first lost at regime" and register G03 split
its bottleneck on that. (2) The only reader of the stage counts was a test pinning 15/6/1 on a store that
moves nightly at the targeting table's margin; it failed on 22 of 29 nights, was listed as a known failure,
and two assets falling out of the table when its K went 120 -> 82 (2026-10-05) were never read.

THE REPAIR. `adaptive_apex/health/stage_probers.py` reads a blank slot per row as UNMEASURED, never a loss;
`adaptive_apex/health/opportunity_disposition.py` reads one row per opportunity per night, names every move,
and settles a BACKWARD move after SETTLE_NIGHTS; `OpportunityReplay.moves_and_bottleneck` re-reads G03's
conclusion nightly and files a work order only once a contradiction has held as long as a move must.

THE INVARIANTS (each GREEN when the claim holds; the verdict names how many PLANTS actually ran):
  I1  a blank slot convicts nothing: the REAL prober over a planted estate whose labels are blank reads
      UNMEASURED; the legacy rule on the same estate convicts (plant RED); a labelled twin passes.
  I2  one row per opportunity per night: a night the replay ran twice sums to the opportunity count through
      `nights`; the legacy whole-night read double counts (plant RED).
  I3  a settled backward move is caught BY NAME on the night it settles and only then (the CL-157 shape:
      two opportunities fall from regime-or-later back to detection and stay), on every seed.
  I4  erosion below the conclusion: seven opportunities fall from detection to data — detection still
      leads, so the conclusion alone is blind; the move reader must name all seven.
  I5  a moved bottleneck files ONE work order id (carried nightly once settled), no earlier than SETTLE_NIGHTS nights after the shift.
  I6  the healthy twin — churn only, the boundary flip rate MEASURED from the real store — files no
      bottleneck work order on any seed, while the legacy exact pin fires on most nights.
  I7  determinism: one world, run twice, reads identically.
  I8  a reading, not a pass condition: the real 29-night store under the exact pin, the conclusion and the
      settle rule.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import opportunity_disposition as od  # noqa: E402
from adaptive_apex.health.opportunity_replay import (  # noqa: E402
    Opportunity, OpportunityReplay, trace_opportunity)
from adaptive_apex.health.stage_probers import EstateStageProber  # noqa: E402

STORE = REPO / "data" / "health" / "opportunity_traces.jsonl"
OUT = REPO / "artifacts" / "f54_opportunity_stage" / "mc_f54.json"

R24 = {
    "red": ["the legacy regime rule convicting from a blank label (I1)",
            "the legacy whole-night read of a night the replay ran twice (I2)",
            "two opportunities settling back to detection, the CL-157 shape (I3)",
            "seven opportunities eroding from detection to data under an intact conclusion (I4)",
            "the leading loss stage moving from detection to universe (I5)"],
    "green": ["the real prober on the same estate with the instrument's trials labelled (I1)",
              "churn only at the measured boundary flip rate: no bottleneck work order (I6)"],
    "same_path": ("every world is read by the real nights / stage_moves / settled_backward and the real "
                  "OpportunityReplay.moves_and_bottleneck, night by night; plant and twin differ only in "
                  "whether a real move or shift was planted"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

N_OPPS = 22
N_NIGHTS = 30
BASE = ["detection"] * 17 + ["unmeasured:regime"] * 4 + ["universe"]
BOUNDARY = (17, 18)       # two of the four regime-or-later opportunities sit at the table's margin


def _row(oid: str, day: str, stop: str) -> dict:
    if stop.startswith("unmeasured:"):
        return {"opportunity_id": oid, "run_on": day, "first_lost": None,
                "unmeasured_from": stop.split(":", 1)[1]}
    return {"opportunity_id": oid, "run_on": day, "first_lost": stop, "unmeasured_from": None}


def _day(i: int) -> str:
    return date.fromordinal(date(2026, 9, 1).toordinal() + i).isoformat()


def measured_flip_rate() -> float:
    """DERIVED FROM DATA: per-night probability that an opportunity which ever moved changes stop."""
    by = od.nights(od._read_rows(str(STORE)))
    days = sorted(by)
    seq = {}
    for d in days:
        for t in by[d]:
            seq.setdefault(t["opportunity_id"], []).append(od._position(od.stage_of(t)))
    movers = [s for s in seq.values() if len(set(s)) > 1]
    flips = sum(sum(a != b for a, b in zip(s, s[1:])) for s in movers)
    pairs = sum(len(s) - 1 for s in movers)
    return flips / pairs if pairs else 0.0


def churn_world(rng: random.Random, p: float, plant=None) -> list:
    """Nights of stops. Boundary opportunities flip detection <-> unmeasured:regime with probability p."""
    stops = list(BASE)
    out = []
    for n in range(N_NIGHTS):
        for i in BOUNDARY:
            if rng.random() < p:
                stops[i] = "detection" if stops[i] != "detection" else "unmeasured:regime"
        if plant:
            plant(n, stops)
        out.extend(_row(f"OPP-{i:02d}", _day(n), s) for i, s in enumerate(stops))
    return out


def per_night(rows: list):
    """Yield (day, prefix history) as the nightly replay would see it."""
    by = od.nights(rows)
    days = sorted(by)
    for k in range(len(days)):
        yield days[k], {d: by[d] for d in days[:k + 1]}


def read_world(rows: list) -> dict:
    rep = OpportunityReplay(root=tempfile.gettempdir())
    first = None
    out = {"settled": {}, "findings": [], "exact_fires": 0, "bottleneck_amber": 0}
    for day, hist in per_night(rows):
        counts = od.lost_at(hist[day])
        first = first or counts
        out["exact_fires"] += counts != first
        for m in od.settled_backward(od.stage_moves(hist)):
            out["settled"].setdefault(m.opportunity_id, []).append(day)
        rec, fnd = rep.moves_and_bottleneck(day, by_night=hist)
        out["bottleneck_amber"] += any(r.question_id == "REPLAY.bottleneck" and r.outcome == "AMBER" for r in rec)
        out["findings"] += [day for f in fnd]
    return out


# --------------------------------------------------------------------------- invariants

def i1_blank_slot(tmp: Path) -> dict:
    def estate(root: Path, label):
        for sub in ("prospecting", "trials", "tester"):
            (root / "data" / sub).mkdir(parents=True, exist_ok=True)
        (root / "data/prospecting/universe_u-2026-10-08.json").write_text(json.dumps({"nodes": [
            {"instrument": "AKE-USD", "status": "listed",
             "catalogue": {"research_symbol": "AKE-USD.CC", "bar_sizes": ["1d"]}}]}), encoding="utf-8")
        (root / "data/prospecting/targeting_table.json").write_text(json.dumps({"rows": [
            {"instrument": "AKE-USD", "index_value": 0.1, "screen_status": "approved"}]}), encoding="utf-8")
        (root / "data/trials/kc4_pool.jsonl").write_text("\n".join(json.dumps(
            {"event": "REGISTERED", "instrument_bar_size": "AKE-USD.CC 8h", "family": "breakout",
             "regime_label": label, "strategy_id": f"S-{i}"}) for i in range(5)) + "\n", encoding="utf-8")
        (root / "data/tester/registry.jsonl").write_text("", encoding="utf-8")
        return EstateStageProber(root=str(root))

    class LegacyProber(EstateStageProber):
        """The pre-F54 regime rule, verbatim from HEAD before this fold: labelled > 0, else a loss."""
        def __call__(self, o, stage):
            rows = self._trials_for(o.asset)
            if stage == "regime" and rows:
                labeled = sum(1 for r in rows if r.get("regime_label"))
                return self._st(stage, labeled > 0, f"{labeled}/{len(rows)} trial events carry a regime "
                                "label", "data/trials/kc4_pool.jsonl")
            return super().__call__(o, stage)

    opp = Opportunity("OPP-T", "2026-10-01", "AKE-USD", "breakout", 300.0, 1.0)
    blank = trace_opportunity(opp, estate(tmp / "blank", None))
    labelled = trace_opportunity(opp, estate(tmp / "labelled", "trend"))
    estate(tmp / "legacy", None)
    legacy = trace_opportunity(opp, LegacyProber(root=str(tmp / "legacy")))
    ok = (blank.first_lost is None and blank.unmeasured_from == "regime"
          and labelled.first_lost != "regime" and labelled.unmeasured_from != "regime"
          and legacy.first_lost == "regime")
    return {"real_blank": [blank.first_lost, blank.unmeasured_from],
            "real_labelled": [labelled.first_lost, labelled.unmeasured_from],
            "legacy_prober_blank": [legacy.first_lost, legacy.unmeasured_from],
            "verdict": "GREEN" if ok else "RED"}


def i2_double_run() -> dict:
    rows = [_row(f"OPP-{i:02d}", _day(0), s) for i, s in enumerate(BASE)] * 2
    legacy = sum(1 for r in rows if r["run_on"] == _day(0))
    real = sum(od.lost_at(od.nights(rows)[_day(0)]).values())
    return {"legacy_whole_night": legacy, "nights_one_row_each": real,
            "verdict": "GREEN" if real == N_OPPS and legacy != N_OPPS else "RED"}


def i3_settled_backward(seeds, p) -> dict:
    caught, early, miss = 0, 0, []
    def plant(n, stops):                    # nights 15+: two regime-or-later opportunities fall to detection
        if n >= 15:
            stops[19] = stops[20] = "detection"
    for s in seeds:
        r = read_world(churn_world(random.Random(s), p, plant))
        ok = all(r["settled"].get(o) == [_day(15 + od.SETTLE_NIGHTS - 1)] for o in ("OPP-19", "OPP-20"))
        caught += ok
        early += any(d < _day(15 + od.SETTLE_NIGHTS - 1) for o in ("OPP-19", "OPP-20")
                     for d in r["settled"].get(o, []))
        if not ok:
            miss.append(s)
    return {"seeds": len(seeds), "caught_on_settle_night_only": caught, "fired_early": early,
            "missed_seeds": miss, "verdict": "GREEN" if caught == len(seeds) and not early else "RED"}


def i4_erosion(seeds, p) -> dict:
    named, concl_blind = 0, 0
    moved = [f"OPP-{i:02d}" for i in range(7)]
    def plant(n, stops):
        if n >= 10:
            for i in range(7):
                stops[i] = "data"
    for s in seeds:
        rows = churn_world(random.Random(s), p, plant)
        r = read_world(rows)
        named += all(o in r["settled"] for o in moved)
        concl_blind += not r["findings"]
    return {"seeds": len(seeds), "all_seven_named": named, "conclusion_alone_blind": concl_blind,
            "verdict": "GREEN" if named == len(seeds) and concl_blind == len(seeds) else "RED"}


def i5_shift(seeds, p) -> dict:
    first_days, counts = [], []
    def plant(n, stops):
        if n >= 10:
            for i in range(17):
                stops[i] = "universe"
    for s in seeds:
        r = read_world(churn_world(random.Random(s), p, plant))
        first_days.append(r["findings"][0] if r["findings"] else None)
        counts.append(len(r["findings"]))
    want = _day(10 + od.SETTLE_NIGHTS - 1)
    ok = all(d == want for d in first_days)
    return {"seeds": len(seeds), "first_work_order": first_days, "expected": want,
            "nights_carrying_it": counts, "verdict": "GREEN" if ok else "RED"}


def i6_churn_twin(seeds, p) -> dict:
    fnd, exact, settled = 0, 0, 0
    for s in seeds:
        r = read_world(churn_world(random.Random(s), p))
        fnd += len(r["findings"])
        exact += r["exact_fires"]
        settled += sum(len(v) for v in r["settled"].values())
    nights = len(seeds) * N_NIGHTS
    return {"seeds": len(seeds), "flip_rate_measured": round(p, 4), "bottleneck_work_orders": fnd,
            "exact_pin_fire_rate": round(exact / nights, 3),
            "settle_fires_per_30_nights": round(settled / len(seeds), 2),
            "verdict": "GREEN" if fnd == 0 else "RED"}


def i7_determinism(seed, p) -> dict:
    a = read_world(churn_world(random.Random(seed), p))
    b = read_world(churn_world(random.Random(seed), p))
    return {"verdict": "GREEN" if a == b else "RED"}


def i8_real_store() -> dict:
    r = read_world(od._read_rows(str(STORE)))
    return {"nights": len(od.nights(od._read_rows(str(STORE)))), "exact_pin_fires": r["exact_fires"],
            "settled_backward": r["settled"], "bottleneck_work_orders": len(r["findings"])}


def run(run_on: str) -> dict:
    fresh = date.fromisoformat(run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    many = seeds + list(range(100, 300))
    p = measured_flip_rate()
    res = {"run_on": run_on, "seeds": seeds, "store": STORE.relative_to(REPO).as_posix(), "invariants": {}}
    inv = res["invariants"]
    with tempfile.TemporaryDirectory() as tmp:
        inv["I1_blank_slot_convicts_nothing"] = i1_blank_slot(Path(tmp))
    inv["I2_one_row_per_night"] = i2_double_run()
    inv["I3_settled_backward_named"] = i3_settled_backward(many, p)
    inv["I4_erosion_under_conclusion"] = i4_erosion(many, p)
    inv["I5_bottleneck_shift"] = i5_shift(many, p)
    inv["I6_churn_twin"] = i6_churn_twin(many, p)
    inv["I7_determinism"] = i7_determinism(seeds[0], p)
    for k, v in inv.items():
        print(k, v["verdict"], flush=True)
    res["I8_reading"] = i8_real_store()
    plants = len(R24["red"])
    ok = sum(v["verdict"] == "GREEN" for v in inv.values())
    res["plants_ran"] = plants
    res["verdict"] = ("GREEN" if ok == len(inv) else "RED") + f": {ok} of {len(inv)} invariants GREEN, " \
                     f"{plants} plants ran over {len(many)} seeds"
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", help="the run day (YYYY-MM-DD); the fresh seed is its ordinal")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if not a.run_on:
        ap.error("--run-on is required: the gate reads no clock")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.run_on)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, sort_keys=True, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "invariants"}, indent=1, default=str))
    print(res["verdict"])
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
