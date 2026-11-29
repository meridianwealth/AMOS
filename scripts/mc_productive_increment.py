"""MC gate for F34 (ledger addendum 482, 2026-10-01): the PRODUCTIVE
chart measures the INCREMENT of a running total, not its level, and a row
count counts the STORE, not the loader's read limit.

Random worlds - a store filling at a random rate PER CALENDAR DAY with
random noise, sometimes stopping dead part-way, observed on a random
subset of those days (a missed night) with occasional same-day re-runs,
as a CUMULATIVE or a STATE_SIZE metric - and six invariants:

  I1  a monotone level charted as a LEVEL alarms and never recovers (the
      shipped defect, reproduced each world); the SAME series charted as
      an INCREMENT, while the fill rate is stationary, does not;
  I2  no verdict prints a band it does not have: where the accumulated
      moving range is exactly zero, the detail must not read "outside
      3-sigma" or "inside [", and must state that basis;
  I3  a CUMULATIVE store that stops filling ALARMS by the STARVATION_RUN
      -th zero observation and the alarm says STARVING; a STATE_SIZE
      holding steady NEVER alarms for being steady;
  I4  the increment is PER DAY - every increment measured across a gap
      lies inside the range of the underlying DAILY steps, which it
      cannot if the difference is not divided by the days it spans;
  I5  the level baseline is not migrated: it is unchanged after the
      replay, and the increment series holds exactly one point per
      observation after the first, never the level baseline's length;
  I6  a row count equals the store's true size whatever the loader's
      read limit (fabric_ledger.jsonl held 49,589 rows against a 20,000
      limit and kc4_pool.jsonl 153,485 against 60,000).

Plants, each removing ONE mechanism:
  --plant-level            route cumulative metrics back to the level
                           chart             -> RED on I1
  --plant-no-starvation    remove the absolute zero-fill rule
                                             -> RED on I3
  --plant-migrate          seed the increment baseline by differencing
                           the stored levels -> RED on I5
  --plant-no-day-norm      stop dividing by elapsed days
                                             -> RED on I4
  --plant-claim-band       print a 3-sigma band when mR-bar is 0
                                             -> RED on I2
  --plant-truncated-count  count through the truncating loader
                                             -> RED on I6

Usage: python scripts/mc_productive_increment.py [--worlds 400]
       [--seed 20261001] [--plant-...]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import monitors as M            # noqa: E402
from adaptive_apex.health.checkers import productive as P  # noqa: E402

AMBER, GREEN, SKIPPED = M.AMBER, M.GREEN, M.SKIPPED
STATION = "c37.telemetry_rows"


def _ctx(root):
    hr = os.path.join(root, "health")
    os.makedirs(hr, exist_ok=True)
    return M.MonitorContext(run_on="2026-09-01", now=1.8e9, root=root,
                            health_root=hr)


def world(rng):
    """A store filling at a rate PER CALENDAR DAY, an optional dead stop,
    and the subset of those days the checker actually ran on.

    The steps are per calendar day, never per observation, so a gapped
    replay and a daily replay describe the SAME underlying process — which
    is what makes I4's comparison mean anything. The first spelling of
    this world generated one step per observation and spread the same
    levels over more calendar days, so the gapped per-day rate was
    genuinely halved and the gate went RED on its own construction. The
    gate saying so is the reason this comment exists.
    """
    rate = rng.choice([2, 14, 90, 300, 780])
    # noise MAY be zero, and the store MAY be static from the first day.
    # Both are needed or the CONSTANT-series path is never reached and the
    # --plant-claim-band plant creates no hole: it went GREEN on its first
    # spelling for exactly that reason, which is why these two shapes are
    # generated deliberately rather than left to chance.
    noise = int(rate * rng.choice([0.0, 0.0, 0.05, 0.2]))
    span = rng.randint(14, 32)
    if rng.random() < 0.12:
        stop_at = 0                      # static for the whole window
    elif rng.random() < 0.45:
        stop_at = rng.randint(6, span - 1)
    else:
        stop_at = None
    kind = M.CUMULATIVE if rng.random() < 0.6 else M.STATE_SIZE
    steps = [0 if (stop_at is not None and i >= stop_at)
             else max(0, rate + rng.randint(-noise, noise))
             for i in range(span)]
    base = dt.date(2026, 9, 1)
    levels, lvl = [], float(rng.randint(0, 5000))
    for s in steps:
        lvl += s
        levels.append(lvl)
    run_idx = [0] + [i for i in range(1, span) if rng.random() > 0.12]
    return dict(levels=levels, days=[base + dt.timedelta(days=i)
                                     for i in range(span)],
                steps=steps, kind=kind, stop_at=stop_at, rate=rate,
                noise=noise, run_idx=run_idx, span=span)


def _replay(ctx, w, idx, *, same_day_reruns=False):
    """Replay the levels at the calendar-day indices ``idx``."""
    out = []
    fill = w["kind"] == M.CUMULATIVE
    for i in idx:
        ctx.run_on = w["days"][i].isoformat()
        out.append(ctx.chart_increment(STATION, w["levels"][i],
                                       expects_fill=fill))
        if same_day_reruns:
            ctx.chart_increment(STATION, w["levels"][i], expects_fill=fill)
    return out


def check(rng, w):
    bad = []
    levels, kind, run_idx = w["levels"], w["kind"], w["run_idx"]
    observed = [levels[i] for i in run_idx]

    # ---- I1a: the level chart's forever-alarm, reproduced ---------------
    if w["stop_at"] is None and w["rate"] > 0:
        alarms = [P.judge(observed[:i], observed[i]).is_alarm
                  for i in range(P.PROVISIONAL_FLOOR, len(observed))]
        if not any(alarms):
            bad.append("I1 the level chart never alarmed on a growing total")
        elif not all(alarms[alarms.index(True):]):
            bad.append("I1 the level alarm recovered; the shipped defect "
                       "was not reproduced")

    # ---- I5: the level baseline is not migrated or touched -------------
    # Its own replay, against a store PRE-SEEDED with the shipped level
    # series. The I2/I3/I1b checks below must NOT share it: a pre-seeded
    # level baseline already contains every point, so a level chart judged
    # against it reads in-control and masks the very defect I1 pins.
    with tempfile.TemporaryDirectory() as root:
        ctx = _ctx(root)
        ctx._charts[STATION] = list(levels)
        _replay(ctx, w, run_idx)
        if ctx._charts[STATION] != list(levels):
            bad.append("I5 the level baseline was modified")
        n_incr = len(ctx._charts.get(STATION + "_per_day", []))
        if n_incr != len(run_idx) - 1:
            bad.append(f"I5 increment series holds {n_incr}, expected "
                       f"{len(run_idx) - 1} observed increments")

    with tempfile.TemporaryDirectory() as root:
        ctx = _ctx(root)
        res = _replay(ctx, w, run_idx, same_day_reruns=rng.random() < 0.3)

        # ---- I2: never a band that does not exist ----------------------
        for outcome, detail in res:
            if "mR-bar is 0" in detail and ("outside 3-sigma" in detail
                                            or "inside [" in detail):
                bad.append("I2 a 3-sigma band printed with mR-bar 0")
                break
            if ("CONSTANT" in detail
                    and "no dispersion estimate" not in detail
                    and "no band exists" not in detail):
                bad.append("I2 a constant series without its stated basis")
                break

        # ---- I3: starvation, and the state-size control ----------------
        if w["stop_at"] is not None:
            # an increment reads zero only when its PREVIOUS observation
            # was already past the stop
            zpos = [j for j in range(1, len(run_idx))
                    if run_idx[j - 1] >= w["stop_at"]]
            if zpos:
                tail = res[min(zpos):]
                fired = [k for k, (o, d) in enumerate(tail)
                         if o == AMBER and "STARVING" in d]
                if kind == M.CUMULATIVE and len(tail) >= P.STARVATION_RUN:
                    if not fired:
                        bad.append("I3 a dead cumulative store never "
                                   f"alarmed over {len(tail)} zero days")
                    elif fired[0] > P.STARVATION_RUN - 1:
                        bad.append(f"I3 starvation took {fired[0] + 1} zero "
                                   f"observations, past {P.STARVATION_RUN}")
                if kind == M.STATE_SIZE and fired:
                    bad.append("I3 a STATE_SIZE holding steady read as "
                               "STARVING")

        # ---- I1b: a stationary fill rate stays in control --------------
        if w["stop_at"] is None and w["noise"] <= max(1, w["rate"] // 10):
            late = res[P.PROVISIONAL_FLOOR + 2:]
            if late and all(o == AMBER for o, _ in late):
                bad.append("I1 the increment chart alarmed on EVERY late "
                           "point of a stationary fill rate")

    # ---- I4: the increment is per-day ----------------------------------
    daily = w["steps"][1:]
    if daily:
        lo, hi = min(daily), max(daily)
        with tempfile.TemporaryDirectory() as root:
            ctx = _ctx(root)
            _replay(ctx, w, run_idx)
            got = list(ctx._charts.get(STATION + "_per_day", []))
        off = [x for x in got if x < lo - 1e-9 or x > hi + 1e-9]
        if off:
            bad.append(f"I4 increment {off[0]} outside the daily step range "
                       f"[{lo}, {hi}] — not divided by the days it spans")

    # ---- I6: a count is the store, not the read limit -------------------
    with tempfile.TemporaryDirectory() as root:
        rel = "data/trials/kc4_pool.jsonl"
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        n_rows = 20000 + rng.randint(1, 300)
        with open(p, "w", encoding="utf-8") as fh:
            for i in range(n_rows):
                fh.write(json.dumps({"i": i, "event": "REGISTERED"}) + "\n")
        got = M.WIRINGS[20].metric(_ctx(root))
        if got is None or got[1] != float(n_rows):
            bad.append(f"I6 kc4_rows read {got} for a {n_rows}-row store")
    return bad


def _plant(a):
    if a.plant_level:
        M.MonitorContext.chart_increment = (
            lambda self, station, level, *, expects_fill:
            self.chart_point(station, level))
    if a.plant_no_starvation:
        M.trailing_zero_run = lambda xs: 0
    if a.plant_migrate:
        _orig = M.MonitorContext.chart_increment

        def seeded(self, station, level, *, expects_fill):
            k = f"__last_level__{station}_per_day"
            if k not in self._charts:
                lv = self._charts.get(station) or []
                self._charts[f"{station}_per_day"] = [
                    float(y - x) for x, y in zip(lv, lv[1:])]
                self._charts[k] = [level, self.run_on]
            return _orig(self, station, level, expects_fill=expects_fill)
        M.MonitorContext.chart_increment = seeded
    if a.plant_no_day_norm:
        _orig_db = M._days_between
        M._days_between = lambda x, y: (1 if _orig_db(x, y) > 0 else 0)
    if a.plant_claim_band:
        _orig_phrase = M.MonitorContext._phrase

        def phrase(station, v, suffix=""):
            if v.state in (P.HELD, P.CHANGED):
                # the plant: report the degenerate interval [c, c] as a
                # 3-sigma band, which is what the shipped code did
                if v.state == P.CHANGED:
                    return AMBER, (f"{station}: {v.value:.4g} outside "
                                   f"3-sigma [{v.centre:.4g}, "
                                   f"{v.centre:.4g}] (mR-bar is 0){suffix}")
                return GREEN, (f"{station}: {v.value:.4g} inside "
                               f"[{v.centre:.4g}, {v.centre:.4g}] "
                               f"(mR-bar is 0){suffix}")
            return _orig_phrase(station, v, suffix)
        M.MonitorContext._phrase = staticmethod(phrase)
    if a.plant_truncated_count:
        M.MonitorContext.count_rows = (
            lambda self, rel, where=None, where_key="":
            (None if self.jsonl(rel) is None else
             sum(1 for r in self.jsonl(rel) if where is None or where(r))))


PLANTS = ("level", "no_starvation", "migrate", "no_day_norm", "claim_band",
          "truncated_count")


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261001)
    for f in PLANTS:
        ap.add_argument(f"--plant-{f.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    planted = [f for f in PLANTS if getattr(a, f"plant_{f}")]
    _plant(a)
    rng = random.Random(a.seed)
    red, first, invs = 0, None, {}
    for i in range(a.worlds):
        w = world(rng)
        try:
            bad = check(rng, w)
        except Exception as exc:                      # a plant may crash
            bad = [f"raised {type(exc).__name__}: {exc}"]
        if bad:
            red += 1
            for b in bad:
                invs[b.split()[0]] = invs.get(b.split()[0], 0) + 1
            if first is None:
                first = (i, bad[:2])
    tag = "PLANTED " if planted else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an "
              f"invariant {sorted(invs.items())}; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 the level "
          f"alarms forever and the increment does not, I2 no band claimed "
          f"without one, I3 a dead store starves by the "
          f"{P.STARVATION_RUN}th zero and a steady size never does, I4 "
          f"per-day across gaps, I5 the level baseline unchanged and "
          f"unmigrated, I6 counts are the store not the read limit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
