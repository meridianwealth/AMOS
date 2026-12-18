"""THE GATE FOR R-CL1200-1 ROUTE (b) — O4 (two agreeing post-close fetches) against R0.

Pre-registered in `research/R-CL1200-1-finalisation-lag-four-steps.md` section 6
(commit 06048f78), and committed ALONE after it, before any run.

A deterministic replay: no randomness, and no clock. The admission date is a
pre-registered literal compared with the RECORD's own last `observed_at`,
never with the wall clock. It reads the live vintage ledgers and kept blocks
read-only through gate 03a26699's walk (`scripts/mc_cl1200_settle_lag.py`),
imported unchanged.

    py -3.14 scripts/mc_cl1200_o4_two_fetch.py <cache_dir> [--out artifacts/mc_cl1200_o4_two_fetch.json]

ORDER, as pre-registered. (1) Build the score set: newborn bars closing on or
after HELD_OUT_FROM, which gate 03a26699 never scored. (2) Count the deciding
input `o4_score_bars` with no outcome read, and write the o4e block
(`prereg_feasibility.require_inputs`). (3) Run the C1 plants on copies of the
score-set crypto bars. (4) Score real bars ONLY if the record reaches
ADMIT_AT; otherwise the verdict is WAITING and no real bar is scored.

Exit code 0 GREEN, 1 RED or BLIND, 3 WAITING, 2 misuse or infeasible.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl1200_settle_lag as base  # noqa: E402  gate 03a26699, unchanged
from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402

R24 = "R-CL1200-1 (b), pre-registration 06048f78"
UTC = dt.timezone.utc
#: Pre-registered: the day after the last bar gate 03a26699 scored.
HELD_OUT_FROM = dt.datetime(2026, 12, 11, tzinfo=UTC)
#: Pre-registered: 28 days after the first kept block (2026-12-03), ask (b).
ADMIT_AT = dt.datetime(2026, 12, 31, tzinfo=UTC)
#: Pre-registered, chosen a priori (section 6): the deciding input's minimum.
MIN_SCORE_BARS = 50
#: The classes decided (C2, C3) and the classes only reported.
DECIDED = ("crypto", "fx")
COUNTED = ("crypto", "fx", "us")
#: Pre-registered C3: one T1 run day.
C3_HOURS = 24.0
PLANT_HOURS = 40.0
PLANT_BP = 0.005


def post(bar):
    return [s for s in bar["sights"] if s[0] >= bar["close"]]


def load(cache: pathlib.Path):
    """({class: [newborn bar]}, the record's last observed_at)."""
    by, end = {}, None
    for ledger in sorted((cache / "vintages").glob("*_daily.jsonl")):
        w = base.walk(cache, ledger)
        if not w:
            continue
        stem, vint = w
        end = vint[-1][0] if end is None else max(end, vint[-1][0])
        by.setdefault(base.klass(stem), []).extend(base.bars_of(stem, vint))
    return by, end


def score_set(by):
    return {k: [b for b in bars if b["close"] >= HELD_OUT_FROM] for k, bars in by.items()}


def feasibility(scored):
    """The o4e block, from decision times only: bars with two post-close sightings."""
    per = {k: sum(1 for b in scored.get(k, []) if len(post(b)) >= 2) for k in COUNTED}
    count = min(per.values())
    blockrec = PF.require_inputs({"o4_score_bars": PF.times_entry(count, MIN_SCORE_BARS)})
    blockrec["per_class"] = per
    return blockrec


def plant(bars, which):
    """Copies with a planted vendor, keeping each bar's real sighting times."""
    out = []
    for b in bars:
        c, f = b["close"], b["final"]
        edge = c + dt.timedelta(hours=PLANT_HOURS)
        s, flip = [], 1
        for t, v, _ in b["sights"]:
            if t < c:
                s.append((t, v, False))
            elif t >= edge or which == "P2":
                s.append((t, f, False))
            elif which == "P3":
                s.append((t, f * (1 + flip * PLANT_BP), False))
                flip = -flip
            else:  # P1: stale, then corrected
                s.append((t, f * (1 + PLANT_BP), False))
        out.append({**b, "sights": s})
    return out


def c1(crypto):
    res = {}
    for p in ("P3", "P2", "P1"):
        bars = plant(crypto, p)
        early = 0
        for b in bars:
            got = base.consumed(b, "R4", None)
            if got is not None and got[0] < PLANT_HOURS:
                early += 1
        sc = base.score(bars, None)
        res[p] = {"R4": sc["R4"], "R0": sc["R0"], "R4_consumed_before_40h": early}
    p3, p2 = res["P3"], res["P2"]
    ok = (p3["R4_consumed_before_40h"] == 0 and p3["R4"]["revised"] == 0
          and p2["R4"]["revised"] == 0 and p3["R4"]["consumed"] > 0 and p2["R4"]["consumed"] > 0)
    return ok, res


def scored(scored_set):
    out = {}
    for k, bars in sorted(scored_set.items()):
        odd, even = base.split(bars, "fresh", None)
        out[k] = {"bars": len(bars), "all": base.score(bars, None),
                  "odd": base.score(odd, None), "even": base.score(even, None)}
    return out


def verdict(c1_ok, readings):
    if not c1_ok:
        return "BLIND", {}
    crit = {}
    for k in DECIDED:
        r = readings.get(k)
        if not r:
            crit[k] = {"C2": False, "C3": False, "why": "no score-set bars"}
            continue
        a = r["all"]
        r0, r4 = a["R0"]["revised_share"], a["R4"]["revised_share"]
        c2 = r0 is not None and r4 is not None and r4 <= r0 / 2
        for half in ("odd", "even"):
            h0, h4 = r[half]["R0"]["revised_share"], r[half]["R4"]["revised_share"]
            c2 = c2 and h0 is not None and h4 is not None and h4 <= h0
        d = a["R4"]["defer_h_median"]
        crit[k] = {"C2": bool(c2), "C3": d is not None and d <= C3_HOURS}
    green = all(v["C2"] and v["C3"] for v in crit.values())
    return ("GREEN" if green else "RED"), crit


def run(cache: pathlib.Path) -> dict:
    by, end = load(cache)
    sset = score_set(by)
    rec = {"R24": R24, "held_out_from": HELD_OUT_FROM.isoformat(),
           "admit_at": ADMIT_AT.isoformat(),
           "record_end": end.isoformat() if end else None}
    rec[PF.BLOCK] = feasibility(sset)          # before anything is scored
    c1_ok, plants = c1(sset.get("crypto", []))
    rec["C1"] = {"holds": c1_ok, "plants": plants}
    if end is None or end < ADMIT_AT:
        rec["verdict"] = "WAITING" if c1_ok else "BLIND"
        rec["why"] = (f"the record ends {rec['record_end']}, before the admission "
                      f"{ADMIT_AT.date()}; no real bar is scored")
        return rec
    readings = scored(sset)
    rec["readings"] = readings
    rec["verdict"], rec["criteria"] = verdict(c1_ok, readings)
    return rec


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    cache = pathlib.Path(argv[0])
    out = None
    if "--out" in argv:
        out = pathlib.Path(argv[argv.index("--out") + 1])
    try:
        rec = run(cache)
    except PF.Infeasible as e:
        rec = {"R24": R24, PF.BLOCK: e.block, "verdict": "INFEASIBLE", "why": str(e)}
    text = json.dumps(rec, indent=2, sort_keys=True, default=str)
    print(text)
    if out is not None:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", out)
    return {"GREEN": 0, "RED": 1, "BLIND": 1, "WAITING": 3}.get(rec["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
