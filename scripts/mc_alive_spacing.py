"""MC gate for the liveness check — register `I08 HC-ALIVE-ORDER`, ruling R-6b.

    py -3.14 scripts/mc_alive_spacing.py [--worlds 200] [--seed N]
    py -3.14 scripts/mc_alive_spacing.py --plant-record-the-open-gap   # must go RED
    py -3.14 scripts/mc_alive_spacing.py --plant-no-quiet-rule         # must go RED

THE CLAIM UNDER TEST. The liveness baseline holds the spacing between a
store's writes; tonight's age — the open gap — is judged against the limit of
those spacings and is never recorded. The worlds are run through the
PRODUCTION code (`AliveBaselines.observe` and `check_alive`), not a model of
it.

THE WORLDS. A store is written on its own clock — every day with jitter, or
at irregular gaps (exponential, mean three days) — and looked at once a
night, one night in five late by up to 0.6 day. Some worlds stall: the writer
stops for thirty or forty days and resumes. One world is a store that is
never written at all.

THE INVARIANTS.
  I1  daily writer, healthy: at most 1.0 alarm per 100 nights after warm-up.
      Basis: chosen a priori — the storm budget (H31, three a week) spread
      over about twenty liveness stages is 2 per 100 stage-nights; half of it.
      Measured when this was written: 0.00.
  I2  irregular writer, healthy: at most HALF the alarms the as-built rule
      (record the age, then judge) raises on the same worlds. Basis: derived
      from data — 2.5 against 10.8 per 100 nights.
  I3  every stall is alarmed, and from its first alarm on at least 95% of the
      stall's remaining nights.
  I4  a stall does not move its own limit: the deadline on the stall's last
      night equals the deadline on its first.
  I5  a row store never seen written says so (AMBER) by its twentieth quiet
      look instead of reading UNMEASURED for ever.

WHAT THE PLANTS DO. `--plant-record-the-open-gap` records each night's age
into the baseline as well — the rule as it was built before 2026-10-02 — and
must break I4 (and I2). `--plant-no-quiet-rule` blinds the quiet-look count
and must break I5.

No wall clock: every time in a world is the world's own.
"""

from __future__ import annotations

import argparse
import os
import random
import statistics
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


#: R-24 (addendum 549): the two directions this gate tests, machine-readable.
R24 = {
    "red": ["--plant-record-the-open-gap: records each night's age as an observation; must break I4 and I2",
            "--plant-no-quiet-rule: blinds the quiet-look count; must break I3"],
    "green": ["I1 daily writer, healthy: at most 1.0 alarm per 100 nights after warm-up",
              "I2 irregular writer, healthy: at most half the alarms of the as-built rule"],
    "same_path": "the alive baseline's spacing rule over the same simulated writer",
    "seeds": {"fixed": [20261002], "fresh": "--seed <an unseen integer>, recorded in the ratchet when run"},
}


from adaptive_apex.health.checkers.alive import (                  # noqa: E402

    BASELINE_FLOOR, PROVISIONAL_FLOOR, XMR_CONSTANT, AliveBaselines,
    StageObservation, check_alive)

WARM = 30
ALARM = ("AMBER", "RED")


def world(rng, kind, days, stall=None, late=0.2):
    """[(time of the look in days, age in days)] for one store."""
    t_write = -rng.random()
    nxt = t_write + (1.0 if kind == "daily" else rng.expovariate(1 / 3.0) + 0.2)
    out = []
    for day in range(days):
        look = day + 0.1 + (rng.uniform(0, 0.6) if rng.random() < late else 0.0)
        while nxt <= look:
            if not (stall and stall[0] <= nxt < stall[0] + stall[1]):
                t_write = nxt
            nxt += ((1.0 + rng.uniform(-0.3, 0.3)) if kind == "daily"
                    else rng.expovariate(1 / 3.0) + 0.2)
        out.append((look, look - t_write))
    return out


def production(looks, root, record_the_open_gap=False):
    """Run one world through the real check. [(alarmed, deadline)]"""
    b = AliveBaselines(root=root, read_only=True)
    out = []
    for i, (look, age) in enumerate(looks):
        obs = StageObservation(f"night-{i}", "sim.store", age_ticks=age,
                               queue_len=0, heartbeat_age=age,
                               observed_at=look * 86400.0)
        receipt, _ = check_alive(obs, b, 1, "simulated store")
        out.append((receipt.outcome in ALARM, b.deadline("sim.store")))
        if record_the_open_gap:
            b.record("sim.store", age)
    return out


def as_built(looks):
    """The rule before 2026-10-02: record the age, then judge. Alarms only."""
    xs, out = [], []
    for _look, age in looks:
        xs.append(age)
        lim = None
        if len(xs) >= PROVISIONAL_FLOOR:
            mr = statistics.fmean(abs(b - a) for a, b in zip(xs, xs[1:]))
            lim = None if mr == 0 else statistics.fmean(xs) + XMR_CONSTANT * mr
        out.append(lim is not None and age > lim)
    return out


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--plant-record-the-open-gap", action="store_true")
    ap.add_argument("--plant-no-quiet-rule", action="store_true")
    a = ap.parse_args()
    planted = a.plant_record_the_open_gap or a.plant_no_quiet_rule
    tag = "(PLANTED) " if planted else ""
    if a.plant_no_quiet_rule:
        AliveBaselines.quiet_looks = lambda self, stage: 0

    rng = random.Random(a.seed)
    broke = []
    with tempfile.TemporaryDirectory(prefix="mc_alive_") as root:
        def run(looks):
            return production(looks, root, a.plant_record_the_open_gap)

        # I1 — daily, healthy.
        n = d = 0
        for _ in range(a.worlds):
            res = run(world(rng, "daily", 150))
            n += sum(1 for al, _l in res[WARM:] if al)
            d += len(res) - WARM
        i1 = 100.0 * n / d
        if i1 > 1.0:
            broke.append(f"I1 daily healthy: {i1:.2f} alarms per 100 nights (> 1.0)")

        # I2 — irregular, healthy, against the as-built rule on the same worlds.
        n = n_old = d = 0
        for _ in range(a.worlds):
            looks = world(rng, "irregular", 300)
            res = run(looks)
            n += sum(1 for al, _l in res[WARM:] if al)
            n_old += sum(1 for al in as_built(looks)[WARM:] if al)
            d += len(res) - WARM
        i2, i2_old = 100.0 * n / d, 100.0 * n_old / d
        if i2 > 0.5 * i2_old:
            broke.append(f"I2 irregular healthy: {i2:.2f} alarms per 100 nights "
                         f"against {i2_old:.2f} as built (not under half)")

        # I3, I4 — stalls.
        caught = moved = thin = 0
        delays = []
        cases = (("daily", 150, (80, 30)), ("irregular", 300, (150, 40)))
        for kind, days, stall in cases:
            for _ in range(a.worlds):
                res = run(world(rng, kind, days, stall))
                s0, s1 = stall[0], stall[0] + stall[1]
                hits = [i for i in range(s0, s1) if res[i][0]]
                if hits:
                    caught += 1
                    delays.append(hits[0] - s0)
                    if len(hits) / (s1 - hits[0]) < 0.95:
                        thin += 1
                    # the limit on the stall's last night against the night
                    # it was first alarmed: no write happened in between
                    if res[s1 - 1][1] != res[hits[0]][1]:
                        moved += 1
        total = len(cases) * a.worlds
        if caught < total:
            broke.append(f"I3 stalls: {caught} of {total} alarmed")
        if thin:
            broke.append(f"I3 stalls: {thin} alarmed on under 95% of their nights")
        if moved:
            broke.append(f"I4 the limit moved during {moved} of {caught} stalls")

        # I5 — a row store never seen written.
        looks = [(day + 0.1, day + 5.1) for day in range(BASELINE_FLOOR + 5)]
        res = run(looks)
        if not any(al for al, _l in res[:BASELINE_FLOOR + 1]):
            broke.append("I5 a store never seen written read UNMEASURED through "
                         f"{BASELINE_FLOOR + 1} looks")

    if broke:
        print(f"MC {tag}RED — seed {a.seed}, {a.worlds} worlds: "
              + "; ".join(broke))
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 daily "
          f"{i1:.2f} alarms per 100 nights; I2 irregular {i2:.2f} against "
          f"{i2_old:.2f} as built; I3 {caught} of {total} stalls alarmed, mean "
          f"delay {statistics.fmean(delays):.1f} days; I4 no stall moved its "
          "own limit; I5 a store never written says so")
    return 0


if __name__ == "__main__":
    sys.exit(main())
