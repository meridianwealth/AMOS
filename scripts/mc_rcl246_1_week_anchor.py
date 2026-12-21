r"""R-CL246-1 step 4 gate: does the day the week turns change the breadth screen leg's false-admission rate?

F76 / CL-246 (session A4, 2026-12-21). Pre-registered in `research/R-CL246-1-week-anchor-four-steps.md` section 4
(cae9d3bb) BEFORE this file existed; committed alone after it and run once as committed. Round 2 re-registered at
5b2873b1 (section 4b): windows within the store's last 26 weeks, 500 replicates, seeds 2462 and 24620.

    py -3.14 scripts/mc_rcl246_1_week_anchor.py [--record artifacts/mc_rcl246_1_week_anchor/run_2026-12-21_r2.json]

Worlds on the store's own look dates (`data/trials/kc4_pool.jsonl`, read-only through `governance.live_root`): a
13-week window drawn uniformly from the store's span less 13 weeks, its looks assigned uniformly to 20 families, a
reading on every day of the window, the leg read as shipped (`look_ledger.step_up`, q 0.15, c 1) over the looks the
option counts that day. The options' cuts are `research/cl246/step1_breaks.py` `mark`. Writes only with --record,
through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.live_root import live_root           # noqa: E402
from adaptive_apex.research.breadth_admission import look_date      # noqa: E402
from adaptive_apex.research.look_ledger import step_up              # noqa: E402

R24 = {
    "red": ["O4 (no mark, read daily): its NULL false-admission rate exceeds O1's by more than 0.02 at both seeds, "
            "so the gate can see the failure the ruling's 'read weekly' guards against"],
    "green": ["O2 (Saturday) and O3 (Sunday): each NULL false-admission rate within 0.02 of O1's (ISO Monday, shipped) "
              "at both seeds"],
    "same_path": ("every option reads the SAME replicate (the same window, the same family assignment, the same p "
                  "draws) through the same shipped BH call; options differ only in which looks a reading day counts"),
    "seeds": {"fixed": [2462], "fresh": [24620]},
}

Q, C = 0.15, 1.0
FAMILIES = 20
WEEKS = 13
REPS = 500
MATERIALITY = 0.02
OPTIONS = ("O1", "O2", "O3", "O4")


def _mark():
    spec = importlib.util.spec_from_file_location("_cl246_s1", REPO / "research" / "cl246" / "step1_breaks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.mark


def store_dates():
    pool = live_root(REPO) / "data" / "trials" / "kc4_pool.jsonl"
    out = []
    for line in pool.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        tid = str(r.get("trial_id") or "")
        if tid.startswith("SCREEN"):
            d = look_date(tid)
            if d:
                out.append(date.fromisoformat(d))
    return sorted(out)


def replicate(rng, dates, lo, hi, mark, alt):
    """One window. Returns {option: (null families admitted, null families, alt latency days or None)}."""
    # round 2 (5b2873b1): the first day lies in the 13 weeks ending 13 weeks before the store's last look date
    first = hi - timedelta(days=2 * WEEKS * 7)
    start = first + timedelta(days=rng.randrange(WEEKS * 7 + 1))
    end = start + timedelta(days=WEEKS * 7)
    looks = [d for d in dates if start <= d < end]
    real = 0 if alt else None
    fam = {f: [] for f in range(FAMILIES)}
    for d in looks:
        f = rng.randrange(FAMILIES)
        p = rng.betavariate(0.2, 1.0) if f == real else rng.random()
        fam[f].append((d, p))
    days = [start + timedelta(days=k) for k in range(1, WEEKS * 7 + 1)]
    res = {}
    for opt in OPTIONS:
        admitted, lat = 0, None
        for f, fl in fam.items():
            hit = None
            last = None
            for day in days:
                cut = mark(opt, day)
                if cut == last:
                    continue
                last = cut
                ps = [p for d, p in fl if d < cut]
                if ps and step_up(ps, q=Q, c=C)[0]:
                    hit = day
                    break
            if f == real:
                if hit is not None and fl:
                    lat = (hit - min(d for d, _ in fl)).days
            elif hit is not None:
                admitted += 1
        res[opt] = (admitted, FAMILIES - (1 if alt else 0), lat)
    return res, len(looks)


def run(seed, dates, mark):
    lo, hi = dates[0], dates[-1]
    out = {}
    for world in ("NULL", "ALT"):
        rng = random.Random(f"{seed}-{world}")
        adm = {o: 0 for o in OPTIONS}
        tot = {o: 0 for o in OPTIONS}
        lats = {o: [] for o in OPTIONS}
        nlooks = []
        for _ in range(REPS):
            res, n = replicate(rng, dates, lo, hi, mark, world == "ALT")
            nlooks.append(n)
            for o, (a, t, lat) in res.items():
                adm[o] += a
                tot[o] += t
                if lat is not None:
                    lats[o].append(lat)
        out[world] = {o: {"false_admission_rate": round(adm[o] / tot[o], 4),
                          "alt_median_latency_days": (statistics.median(lats[o]) if lats[o] else None),
                          "alt_admitted_share": round(len(lats[o]) / REPS, 4)} for o in OPTIONS}
        out[world]["window_looks_median"] = statistics.median(nlooks)
    return out


def verdict(by_seed):
    null = {s: r["NULL"] for s, r in by_seed.items()}
    plant = all(n["O4"]["false_admission_rate"] - n["O1"]["false_admission_rate"] > MATERIALITY
                for n in null.values())
    same = all(abs(n[o]["false_admission_rate"] - n["O1"]["false_admission_rate"]) <= MATERIALITY
               for n in null.values() for o in ("O2", "O3"))
    if not plant:
        return "PLANT FAILED: no verdict"
    return "CONFIRM O1" if same else "DO NOT CONFIRM: an anchored option moves the error; to Hussain with the table"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record")
    a = ap.parse_args()
    dates, mark = store_dates(), _mark()
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    by_seed = {str(s): run(s, dates, mark) for s in seeds}
    out = {"gate": "scripts/mc_rcl246_1_week_anchor.py", "prereg": "5b2873b1 (round 2 of cae9d3bb)", "R24": R24,
           "store_looks": len(dates), "store_first": dates[0].isoformat(), "store_last": dates[-1].isoformat(),
           "q": Q, "families": FAMILIES, "weeks": WEEKS, "reps": REPS, "materiality": MATERIALITY,
           "by_seed": by_seed, "verdict": verdict(by_seed)}
    text = json.dumps(out, indent=1)
    print(text)
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.record)


if __name__ == "__main__":
    main()
