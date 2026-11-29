r"""MC gate for `G14 CP-PENDING-EXPIRY`: a stale order is dropped, a fresh one is not.

    python scripts/mc_pending_expiry.py [--worlds 800] [--seed 20260926]
    python scripts/mc_pending_expiry.py --plant-no-expiry
    python scripts/mc_pending_expiry.py --plant-expire-always
    python scripts/mc_pending_expiry.py --plant-wall-clock

WHY A GATE, AND WHY THE THIRD PLANT IS THE POINT
==================================================
`--plant-wall-clock` is the implementation a careful reader would reach for —
*"expire if more than one interval of wall-clock has passed"* — and it is WRONG.
It drops every Monday fill of every daily equity strategy, because Friday to
Monday is three calendar days and one bar. The paper book is 100% daily and holds
equities and fx crosses, so that plant breaks real fills, and it must go RED.

The gate draws resumptions of four shapes and checks the two directions
separately, because the failure modes are opposite: expiring too little loses
money silently, and expiring too much stops the engine.

INVARIANTS
============
  I1  CONTIGUOUS resumption: a decision carried across an adjacent bar STILL
      FILLS, on that bar
  I2  ROLLING WINDOW that drops the decision bar: the stale order does NOT fill
      on the bar it would have filled on, and the expiry is RECORDED with the
      dates
  I3  the engine keeps working after an expiry — a FRESH decision at the resumed
      bar fills one bar later. **The observable is "no fill on THAT bar", never
      "no fills at all"**, and asserting the latter would push a reader to
      weaken the guard
  I4  a resumption with NO pending decision never records an expiry
  I5  a weekend-shaped gap IN THE SERIES still fills — three calendar days, one
      bar

PLANTS — each must go RED
==========================
  --plant-no-expiry     the defect as it stood: the stale order fills
  --plant-expire-always any carried decision is dropped, so contiguous
                        resumptions stop filling
  --plant-wall-clock    the plausible wrong fix, described above
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.testing import t1_paper as tp                     # noqa: E402

FAMILY = "buy_and_hold"


def _series(dates):
    return [(d, 100.0 * (1 + i * 0.013)) for i, d in enumerate(dates)]


def _daily(n, start):
    return [(start + dt.timedelta(days=i)).isoformat() for i in range(n)]


def _weekdays(n, start):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _intraday(n, start, hours):
    return [(start + dt.timedelta(hours=hours * i)).isoformat()
            for i in range(n)]


def world(rng: random.Random) -> dict:
    start = dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(300))
    shape = rng.choice(["contiguous", "rolling", "weekend", "no_pending"])
    if shape == "weekend":
        ds = _weekdays(8, start)
    elif rng.random() < 0.4:
        ds = _intraday(12, dt.datetime.combine(start, dt.time()),
                       rng.choice([1, 4, 8]))
    else:
        ds = _daily(12, start)
    return {"dates": ds, "shape": shape}


def run(worlds: int, seed: int, tmp: Path) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {k: 0 for k in ("contiguous", "rolling", "weekend", "no_pending",
                              "expiries", "fresh_fills")}

    for n in range(worlds):
        w = world(rng)
        ds, shape = w["dates"], w["shape"]
        d = tmp / f"w{n}"
        d.mkdir()
        state, tel = str(d / "s.jsonl"), str(d / "t.jsonl")

        def step(series_dates):
            return tp.step_paper(state, tel, strategy_id="S", family=FAMILY,
                                 instrument="BTC-USD", params={},
                                 series=_series(series_dates),
                                 cost_side=80.0 / 1e4, start_after=ds[0])

        first = step(ds[:2])
        counted[shape] += 1

        if shape == "no_pending":
            # run to completion first, so nothing is pending
            full = step(ds)
            if full["pending"] is not None:
                continue
            again = step(ds + _daily(2, dt.date.fromisoformat(ds[-1][:10])
                                     + dt.timedelta(days=30)))
            if "pending_expired" in again:
                fails["I4"].append((shape, "expiry with nothing pending"))
            continue

        if first["pending"] is None:
            continue

        if shape in ("contiguous", "weekend"):
            second = step(ds[:3])
            key = "I1" if shape == "contiguous" else "I5"
            if "pending_expired" in second:
                fails[key].append((shape, "a fresh decision was expired"))
            if not any(t["date"] == ds[2] for t in second["trades"]):
                fails[key].append((shape, "the adjacent bar did not fill",
                                   [t["date"] for t in second["trades"]]))
            continue

        # rolling: the window no longer contains the decision bar
        cut = rng.randrange(3, 6)
        resumed = step(ds[cut:cut + 4])
        if "pending_expired" not in resumed:
            fails["I2"].append((shape, "no expiry recorded", ds[1], ds[cut]))
            continue
        counted["expiries"] += 1
        exp = resumed["pending_expired"]
        if exp["decided_after"] != ds[1] or exp["would_execute_on"] != ds[cut]:
            fails["I2"].append(("dates wrong", exp.get("decided_after"),
                                exp.get("would_execute_on")))
        if any(t["date"] == ds[cut] for t in resumed["trades"]):
            fails["I2"].append(("the stale order FILLED", ds[cut]))
        # ---- I3: the engine keeps working
        if resumed["trades"]:
            counted["fresh_fills"] += 1
            if resumed["trades"][0]["date"] != ds[cut + 1]:
                fails["I3"].append(("the fresh fill is misdated",
                                    resumed["trades"][0]["date"], ds[cut + 1]))

    if counted["expiries"] == 0:
        fails["I2"].append(("no expiry was ever exercised",))
    if counted["fresh_fills"] == 0:
        fails["I3"].append(("the engine never filled after an expiry",))
    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=800)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-no-expiry", action="store_true")
    ap.add_argument("--plant-expire-always", action="store_true")
    ap.add_argument("--plant-wall-clock", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_no_expiry or a.plant_expire_always or a.plant_wall_clock:
        import re
        src = Path("adaptive_apex/testing/t1_paper.py").read_text(encoding="utf-8")
        if a.plant_no_expiry:
            planted.append("no-expiry")
            src = src.replace(
                "if last is None or last not in closes or prev_in_series != last:",
                "if False:")
        if a.plant_expire_always:
            planted.append("expire-always")
            src = src.replace(
                "if last is None or last not in closes or prev_in_series != last:",
                "if True:")
        if a.plant_wall_clock:
            planted.append("wall-clock")
            src = src.replace(
                "if last is None or last not in closes or prev_in_series != last:",
                "if last is None or _wall_clock_stale(last, d):")
            src = src.replace(
                "def step_paper(",
                "def _wall_clock_stale(last, d):\n"
                "    '''The plausible wrong fix: more than one DAY of wall clock.'''\n"
                "    a = str(last)[:10]\n"
                "    b = str(d)[:10]\n"
                "    import datetime as _d\n"
                "    try:\n"
                "        return (_d.date.fromisoformat(b)\n"
                "                - _d.date.fromisoformat(a)).days > 1\n"
                "    except ValueError:\n"
                "        return False\n\n\n"
                "def step_paper(", 1)
        mod = {"__name__": "planted_t1_paper", "__file__":
               str(Path("adaptive_apex/testing/t1_paper.py").resolve())}
        exec(compile(src, "planted_t1_paper", "exec"), mod)   # noqa: S102
        for name in ("step_paper", "PaperMisuse"):
            setattr(tp, name, mod[name])
        assert re.search(r"step_paper", src)

    with tempfile.TemporaryDirectory() as td:
        r = run(a.worlds, a.seed, Path(td))

    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC pending expiry — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  shapes: {c['contiguous']} contiguous, {c['rolling']} rolling, "
          f"{c['weekend']} weekend, {c['no_pending']} nothing-pending")
    print(f"  {c['expiries']} expiries exercised, {c['fresh_fills']} fresh "
          f"fills after one")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
