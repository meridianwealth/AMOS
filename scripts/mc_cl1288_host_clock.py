"""MC gate, F298 / CL-1288: does `health/host_clock.py` page a host clock beyond tolerance, stay quiet inside it,
outvote a falseticker, and bound the offset at an audited instant — on the SHIPPED path?

Every world runs through the shipped `host_clock.observe` (a simulated server set behind an injected transport),
`host_clock.assess` and `host_clock.bound_at`; a plant changes one thing about the policy or the world.

THE WORLD (chosen a priori; the measured anchor is research/R-CL1288-host-clock.md section 4): 30 days of hourly
samples; the host drifts at a rate drawn from +-[10, 150] ms/h (measured 15-63 ms/h on 2026-12-24); Windows Time
syncs (offset to ~0) as a Poisson process with a mean gap drawn from [3, 48] h and, in a third of worlds, a dead
spell of 2-5 days with no sync (the trigger-start service not triggered); four servers, each reply's delay drawn
from [10, 120] ms with an asymmetric-path error up to half its delay, each down with p 0.05 and, in falseticker
worlds, ONE server wrong by 2-60 s on 30 % of its replies.

INVARIANTS
  I1 detection: of the samples whose TRUE |offset| exceeds tolerance + 0.05 s, >= 0.99 page P1 when MEASURED.
  I2 quiet: of the samples whose TRUE |offset| is under tolerance - 0.05 s, <= 0.01 page P1.
  I3 bound: of audited instants that `bound_at` bounds, >= 0.99 have bound_s >= the TRUE |offset| at that instant.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import struct
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from adaptive_apex.health import host_clock as HCK  # noqa: E402

R24 = {
    "red": [
        "--plant-mean: the reading is the MEAN of the usable replies, not the median. I2 RED in falseticker worlds "
        "- one wrong server pages a healthy clock, which proves the median (RFC 5905's majority) is load-bearing.",
        "--plant-one-server: MIN_SERVERS = 1 and only the first server is asked. I2 RED - a falseticker alone "
        "decides, which proves the three-source floor is load-bearing.",
        "--plant-no-drift-term: bound_at's bound is the larger bracketing |offset| alone, without the record's "
        "drift rate over the gap. I3 RED - the bound misses the drift between samples, which proves the rate "
        "term is load-bearing.",
    ],
    "green": [
        "the shipped policy (median, MIN_SERVERS 3, bound with the drift term) over the same pre-drawn worlds; "
        "three invariants.",
    ],
    "same_path": (
        "Every arm runs the shipped observe/assess/bound_at over the same pre-drawn worlds (seeded per world); a "
        "plant swaps one function or constant of the module for the run."),
    "seeds": {
        "fixed": [1288, 20261224],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

TOL = HCK.TOLERANCE_S
DAYS = 30
EPOCH = 2208988800
T0 = 1_800_000_000.0


def world(rng: random.Random, falseticker: bool) -> dict:
    rate = rng.choice((-1, 1)) * rng.uniform(0.010, 0.150) / 3600.0
    gap_h = rng.uniform(3, 48)
    dead = None
    if rng.random() < 1 / 3:
        s = rng.uniform(0, DAYS - 5) * 86400
        dead = (s, s + rng.uniform(2, 5) * 86400)
    syncs, t = [], 0.0
    while t < DAYS * 86400:
        t += rng.expovariate(1.0 / (gap_h * 3600))
        if not (dead and dead[0] <= t <= dead[1]):
            syncs.append(t)
    return {"rate": rate, "syncs": syncs, "falseticker": falseticker, "seed": rng.randrange(2 ** 31)}


def true_offset(w: dict, t: float) -> float:
    """Server minus host (the module's sign): the host drifts at `rate`; a sync sets the offset to ~0."""
    last = max((s for s in w["syncs"] if s <= t), default=0.0)
    return w["rate"] * (t - last)


def transport_for(w: dict, t_rel: float, rng: random.Random):
    off_true = true_offset(w, t_rel)

    def send(host, packet, timeout_s):
        idx = HCK.SERVERS.index(host) if host in HCK.SERVERS else 0
        if rng.random() < 0.05:
            raise OSError("timed out")
        delay = rng.uniform(0.010, 0.120)
        asym = rng.uniform(-delay / 2, delay / 2)
        err = 0.0
        if w["falseticker"] and idx == 0 and rng.random() < 0.30:
            err = rng.choice((-1, 1)) * rng.uniform(2, 60)
        sec, frac = struct.unpack_from("!II", packet, 40)
        t0 = sec - EPOCH + frac / 2 ** 32
        srv = t0 + delay / 2 + off_true + asym + err
        out = bytearray(48)
        out[0] = (0 << 6) | (4 << 3) | 4
        out[1] = 2
        out[24:32] = packet[40:48]
        for o in (32, 40):
            struct.pack_into("!II", out, o, int(srv) + EPOCH, int((srv % 1) * 2 ** 32))
        send.delay = delay
        return bytes(out)
    send.delay = 0.02
    return send


class HostClock:
    def __init__(self, at, tr):
        self.at, self.tr, self.n = at, tr, 0

    def __call__(self):
        v = self.at + (self.tr.delay if self.n % 2 else 0.0)
        self.n += 1
        return v


def run_world(w: dict, plant: str, root: str) -> dict:
    rng = random.Random(w["seed"])
    rows, pages_hi, n_hi, pages_lo, n_lo = [], 0, 0, 0, 0
    servers = HCK.SERVERS[:1] if plant == "one-server" else HCK.SERVERS
    for h in range(DAYS * 24):
        t_rel = h * 3600.0
        at = T0 + t_rel
        tr = transport_for(w, t_rel, rng)
        row = HCK.observe(root, now=at, clock=HostClock(at, tr), rows=rows, servers=servers, transport=tr, write=False)
        rows.append(row)
        res = HCK.assess(rows[-200:], now=at)
        truth = abs(true_offset(w, t_rel))
        paged = res.get("tier") == HCK.P1
        if truth > TOL + 0.05 and row["state"] == HCK.MEASURED:
            n_hi += 1; pages_hi += paged
        elif truth < TOL - 0.05:
            n_lo += 1; pages_lo += paged
    n_b, sound = 0, 0
    for _ in range(200):
        t_rel = rng.uniform(0, (DAYS * 24 - 1) * 3600)
        b = HCK.bound_at(rows, T0 + t_rel)
        if b["bounded"]:
            bound = max(abs(b["before"][1]), abs(b["after"][1])) if plant == "no-drift-term" else b["bound_s"]
            n_b += 1; sound += bound + 1e-9 >= abs(true_offset(w, t_rel))
    return {"pages_hi": pages_hi, "n_hi": n_hi, "pages_lo": pages_lo, "n_lo": n_lo, "n_b": n_b, "sound": sound}


def run(seed: int, plant: str, n_worlds: int) -> dict:
    orig_combine, orig_min = HCK.combine, HCK.MIN_SERVERS
    if plant == "mean":
        def mean_combine(replies):
            votes = [float(r["offset_s"]) for r in replies if HCK.usable(r) is None]
            if not votes:
                return {"state": HCK.UNMEASURED, "offset_s": None, "n": 0}
            return {"state": HCK.MEASURED if len(votes) >= HCK.MIN_SERVERS else HCK.THIN,
                    "offset_s": round(sum(votes) / len(votes), 4), "n": len(votes)}
        HCK.combine = mean_combine
    if plant == "one-server":
        HCK.MIN_SERVERS = 1
    try:
        rng = random.Random(seed)
        tot = {"pages_hi": 0, "n_hi": 0, "pages_lo": 0, "n_lo": 0, "n_b": 0, "sound": 0}
        with tempfile.TemporaryDirectory() as root:
            for i in range(n_worlds):
                w = world(rng, falseticker=(i % 2 == 1))
                for k, v in run_world(w, plant, root).items():
                    tot[k] += v
    finally:
        HCK.combine, HCK.MIN_SERVERS = orig_combine, orig_min
    i1 = tot["pages_hi"] / tot["n_hi"] if tot["n_hi"] else float("nan")
    i2 = tot["pages_lo"] / tot["n_lo"] if tot["n_lo"] else float("nan")
    i3 = tot["sound"] / tot["n_b"] if tot["n_b"] else float("nan")
    verdict = {"I1": (not math.isnan(i1)) and i1 >= 0.99, "I2": (not math.isnan(i2)) and i2 <= 0.01,
               "I3": (not math.isnan(i3)) and i3 >= 0.99}
    return {"seed": seed, "plant": plant or "none", "worlds": n_worlds, **tot,
            "I1_detect": round(i1, 4), "I2_false_page": round(i2, 5), "I3_bound_sound": round(i3, 4),
            "verdict": {k: ("GREEN" if v else "RED") for k, v in verdict.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=24)
    ap.add_argument("--plant-mean", action="store_true")
    ap.add_argument("--plant-one-server", action="store_true")
    ap.add_argument("--plant-no-drift-term", action="store_true")
    a = ap.parse_args(argv)
    plant = "mean" if a.plant_mean else "one-server" if a.plant_one_server else "no-drift-term" if a.plant_no_drift_term else ""
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    out = [run(s, plant, a.worlds) for s in seeds]
    for r in out:
        print(json.dumps(r, sort_keys=True))
    green = all(v == "GREEN" for r in out for v in r["verdict"].values())
    print("GATE", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
