"""F65 / CL-203 gate — the regime-proposal occasion's SIZE under persistent and
long-memory volatility, at the live labeller.

Pre-registration: `artifacts/mc_f65_occasion_size/preregistration.md`, written
before this gate's deciding run; its SHA-1 (LF bytes) is the first token of
`prereg_sha1.txt` beside it, and the gate refuses to run against any other.

THE QUESTION. `regime_proposals.coverage_test` divides Kupiec's LR by a
two-state Markov inflation (1+rho)/(1-rho) read off the hit sequence. On the
live labeller (a 1,008-bar threshold sample) the realised share of a healthy
world is held near the declared share by the labeller's own construction, so
its spread is SMALLER than the hits' persistence implies — a dependence at lags
near the labeller's depth that no per-world autocorrelation estimator sees in
~2,700 bars. The candidate scale re-labels block-bootstrapped returns through
the same labeller, so the labeller's own anchoring is in the null.

MODES
  --decide   the pre-registered deciding run: arms A0 (Markov), A1 (bootstrap,
             mean block 252), A2 (mean block 504), all scored on the SAME worlds.
             DECIDED 2026-10-30: A0 stands, no arm passes (`decide.json`).
  (default)  the standing gate, pre-registration amendment 1: J1 the live
             statistic's size on the DATA-LIKE worlds (the estate's own series
             read d 0.27-0.57 by GPH; F59's Markov world reads 0.07), J2 the
             gate can see CL-203's over-size on the retired labeller, three
             plants that must turn J1 RED, the twin GREEN, and the live series'
             memory recorded. The Markov cell is reported as a LIMIT.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

FOLDER = REPO / "artifacts" / "mc_f65_occasion_size"
PREREG = FOLDER / "preregistration.md"

N = 3000
BASE = 0.045
DECLARED = 0.30
KINDS = ("MARKOV", "AR0.97", "AR0.985", "FD0.35")
DRIFTS = (-0.0001, -0.0002, -0.0004)
POWER_KINDS = ("MARKOV", "AR0.985")
DECIDE_SEED = 6500000
WORLDS = 200
K = 99
BLOCKS = {"A1": 252, "A2": 504}
SIZE_BAND = (0.01, 0.10)          # F59's ruled band (mc_f59_regime_proposals.SIZE_BAND)
POOLED_BAND = (0.025, 0.075)


# ------------------------------------------------------------------ worlds
def _sv_ar1(rng, phi, eta=0.11):
    sd0 = eta / math.sqrt(1 - phi ** 2)
    h = np.zeros(N)
    e = rng.standard_normal(N)
    h[0] = rng.standard_normal() * sd0
    for i in range(1, N):
        h[i] = phi * h[i - 1] + eta * e[i]
    return h, sd0


def _sv_frac(rng, d, sd_target=0.6, burn=4000):
    k = np.arange(1, burn + N)
    psi = np.concatenate([[1.0], np.cumprod((k - 1 + d) / k)])
    e = rng.standard_normal(burn + N)
    x = np.convolve(e, psi)[:burn + N][burn:]
    return x / x.std() * sd_target, sd_target


def closes(kind: str, seed: int, drift: float = 0.0) -> list:
    """A daily close series of N bars; `drift` scales the volatility level
    geometrically per bar (F59's power worlds)."""
    if kind == "MARKOV":
        import mc_f59_regime_proposals as G
        px = np.array([r["close"] for r in G.world(seed)], float)
        r = np.diff(np.log(px))
    else:
        rng = np.random.default_rng(seed)
        h, sd0 = (_sv_ar1(rng, float(kind[2:])) if kind.startswith("AR")
                  else _sv_frac(rng, float(kind[2:])))
        z = rng.standard_t(5, N) / math.sqrt(5 / 3)
        r = (np.exp(h - sd0 ** 2 / 2) * BASE * z)[1:]
    r = r * (1.0 + drift) ** np.arange(len(r))
    return list(100.0 * np.exp(np.concatenate([[0.0], np.cumsum(r)])))


def as_series(px) -> list:
    return [{"ts": f"D{k:05d}", "close": float(p)} for k, p in enumerate(px)]


# ------------------------------------------------------------------- arms
def stationary_bootstrap(rng, r, B):
    """Politis and Romano (1994): blocks of geometric length, mean B, wrapped."""
    n = len(r)
    idx = np.empty(n, int)
    t = 0
    while t < n:
        L = int(rng.geometric(1.0 / B))
        s0 = int(rng.integers(n))
        k = min(L, n - t)
        idx[t:t + k] = (s0 + np.arange(k)) % n
        t += k
    return r[idx]


def boot_sd(RP, px, B, labeller, seed):
    r = np.diff(np.log(np.asarray(px, float)))
    rng = np.random.default_rng([int(seed), 65, int(B)])
    shares = []
    for _ in range(K):
        pb = 100.0 * np.exp(np.concatenate([[0.0], np.cumsum(stationary_bootstrap(rng, r, B))]))
        _, hb = RP.hit_sequence(as_series(pb), 1.0 - DECLARED, labeller=labeller)
        shares.append(sum(hb) / len(hb))
    return float(np.std(shares, ddof=1))


def score_world(args):
    kind, seed, labeller, drift = args
    from adaptive_apex.research import regime_proposals as RP
    px = closes(kind, seed, drift)
    _, h = RP.hit_sequence(as_series(px), 1.0 - DECLARED, labeller=labeller)
    cov = RP.coverage_test(h, DECLARED)
    if cov.get("adjusted_lr") is None:
        return None
    crit = cov["critical_value"]
    share = cov["realised_share"]
    out = {"share": share, "A0": bool(cov["significant"])}
    for arm, B in BLOCKS.items():
        sd = boot_sd(RP, px, B, labeller, seed)
        out[arm] = bool(sd > 0 and ((share - DECLARED) / sd) ** 2 > crit)
        out[arm + "_sd"] = sd
    return out


# --------------------------------------------------------------- decision
def cells():
    out = [(k, lab, 0.0) for k in KINDS for lab in ("live", "FILTERED-1")]
    out += [(k, "live", d) for k in POWER_KINDS for d in DRIFTS]
    return out


def run_decide(workers: int) -> dict:
    res = {}
    with ProcessPoolExecutor(workers) as ex:
        for kind, lab, d in cells():
            args = [(kind, DECIDE_SEED + i, None if lab == "live" else lab, d) for i in range(WORLDS)]
            rows = [x for x in ex.map(score_world, args) if x]
            sh = np.array([x["share"] for x in rows])
            cell = {"worlds": len(rows), "mean_share": round(float(sh.mean()), 4),
                    "share_sd": round(float(sh.std(ddof=1)), 4)}
            for arm in ("A0", *BLOCKS):
                cell[arm] = round(float(np.mean([x[arm] for x in rows])), 4)
            for arm in BLOCKS:
                cell[arm + "_sd_median"] = round(float(np.median([x[arm + "_sd"] for x in rows])), 4)
            # paired difference of each arm from A0 on the same worlds
            for arm in BLOCKS:
                dif = np.array([int(x[arm]) - int(x["A0"]) for x in rows])
                cell[arm + "_minus_A0_se"] = round(float(dif.std(ddof=1) / math.sqrt(len(dif))), 4)
            key = f"{kind}/{lab}/{d:+.4f}"
            res[key] = cell
            print(key, json.dumps(cell), flush=True)
    return res


def decide(res: dict) -> dict:
    """The pre-registered rule, applied mechanically."""
    healthy_live = [k for k in res if k.endswith("/live/+0.0000")]
    power = [k for k in res if "/live/" in k and not k.endswith("+0.0000")]
    verdict = {}
    for arm in ("A0", *BLOCKS):
        rates = [res[k][arm] for k in healthy_live]
        pooled = float(np.mean(rates))
        in_band = all(SIZE_BAND[0] <= r <= SIZE_BAND[1] for r in rates)
        pooled_ok = POOLED_BAND[0] <= pooled <= POOLED_BAND[1]
        power_ok = True
        if arm != "A0":
            for k in power:
                se = res[k][arm + "_minus_A0_se"] or 0.0
                if res[k][arm] < res[k]["A0"] - 2 * se:
                    power_ok = False
        worst = max(abs(r - 0.05) for r in rates)
        verdict[arm] = {"rates": rates, "pooled": round(pooled, 4), "in_band": in_band,
                        "pooled_ok": pooled_ok, "power_ok": power_ok,
                        "passes": bool(in_band and pooled_ok and power_ok),
                        "worst_distance": round(worst, 4)}
    chosen = "A0"
    if not verdict["A0"]["passes"]:
        passing = [a for a in BLOCKS if verdict[a]["passes"]]
        if passing:
            se_tie = math.sqrt(0.05 * 0.95 / WORLDS)
            best = min(verdict[a]["worst_distance"] for a in passing)
            near = [a for a in passing if verdict[a]["worst_distance"] <= best + se_tie]
            chosen = "A1" if "A1" in near else near[0]
    return {"arms": verdict, "chosen": chosen,
            "why": ("A0 passes the size rule: it stands" if verdict["A0"]["passes"] else
                    f"A0 fails the size rule; {chosen} chosen" if chosen != "A0" else
                    "A0 fails and no arm passes: A0 stands, and the finding is the limit")}


# ------------------------------------------------- the standing gate (amendment 1)
DATA_LIKE = ("AR0.97", "AR0.985", "FD0.35")
GATE_SEED = 6600000
CELL_MAX, POOLED_MAX, SIGHT_MIN = SIZE_BAND[1], POOLED_BAND[1], 0.10
PLANTS = ("uncorrected", "unbounded", "bootstrap")
PLANT = None

#: R-24 (addendum 549): the plants that must alarm, the twin that must stay quiet
#: on the same worlds, fixed seeds and one fresh.
R24 = {
    "red": ["uncorrected: the raw Kupiec LR, no serial-dependence correction",
            "unbounded: the retired FILTERED-1 labeller substituted on the live cells "
            "(CL-203's over-size)",
            "bootstrap: the relabelled stationary bootstrap A1 the deciding run refused"],
    "green": ["the live statistic, A0 at the live labeller, on the same data-like worlds"],
    "seeds": {"fixed": [GATE_SEED], "fresh": "--seed with the run day's ordinal"},
}


def gate_world(args):
    """One world's rejections under the twin (A0 at the live labeller) and each
    plant's substituted statistic, all on the same closes."""
    kind, seed, plants = args
    from adaptive_apex.research import regime_proposals as RP
    px = closes(kind, seed)
    _, h = RP.hit_sequence(as_series(px), 1.0 - DECLARED)
    cov = RP.coverage_test(h, DECLARED)
    if cov.get("adjusted_lr") is None:
        return None
    crit = cov["critical_value"]
    out = {"twin": bool(cov["significant"])}
    if "uncorrected" in plants:
        out["uncorrected"] = bool(cov["kupiec_lr"] > crit)
    if "unbounded" in plants or kind == "AR0.985":
        _, hu = RP.hit_sequence(as_series(px), 1.0 - DECLARED, labeller="FILTERED-1")
        cu = RP.coverage_test(hu, DECLARED)
        out["unbounded"] = bool(cu.get("significant"))
    if "bootstrap" in plants:
        sd = boot_sd(RP, px, BLOCKS["A1"], None, seed)
        out["bootstrap"] = bool(sd > 0 and ((cov["realised_share"] - DECLARED) / sd) ** 2 > crit)
    return out


def j1(rates: dict) -> bool:
    return (all(r <= CELL_MAX for r in rates.values())
            and float(np.mean(list(rates.values()))) <= POOLED_MAX)


def run_gate(workers: int, worlds: int, plants=PLANTS, seed: int = GATE_SEED) -> dict:
    per = {}
    with ProcessPoolExecutor(workers) as ex:
        for kind in DATA_LIKE + ("MARKOV",):
            rows = [x for x in ex.map(gate_world, [(kind, seed + i, plants) for i in range(worlds)]) if x]
            per[kind] = {k: round(float(np.mean([x[k] for x in rows if k in x])), 4)
                         for k in rows[0]} | {"worlds": len(rows)}
            print(kind, json.dumps(per[kind]), flush=True)
    twin = {k: per[k]["twin"] for k in DATA_LIKE}
    inv = {"J1": j1(twin), "J2": per["AR0.985"]["unbounded"] > SIGHT_MIN}
    plants_red = {p: not j1({k: per[k][p] for k in DATA_LIKE}) for p in plants}
    return {"cells": per, "invariants": inv, "plants_red": plants_red,
            "limit_markov_twin": per["MARKOV"]["twin"]}


def live_memory(run_on=None, rr=None) -> dict:
    """J3, recorded: the estate's own series' long-memory estimate.

    F74 / CL-832 (session A6, 2026-11-18): CL-733 (36fc351c) made the sweep's reader
    `series_for(instruments, run_on)`, returning `load_series`'s {"series", "missing", "readings"}.
    This leg still called `series_for(universe)` and unpacked a pair, so it read FAILED (TypeError) at
    every close. It now threads the run's date and reads the new shape; with no date it is FAILED,
    named, and never a clock read (S8). `rr` is a test seam for the sweep module."""
    if not run_on:
        return {"state": "FAILED", "why": "no --run-on: the live leg reads the series as of a date"}
    try:
        if rr is None:
            import run_regime_proposals as rr
        got = rr.series_for(rr.universe(), run_on)
        ser, missing = got["series"], got["missing"]
        out = {i: round(gph([b["close"] for b in s][-N:]), 3) for i, s in sorted(ser.items())}
        return {"state": "RAN", "d_gph": out, "missing": missing}
    except Exception as exc:                                  # named, never silent
        return {"state": "FAILED", "why": f"{type(exc).__name__}: {exc}"[:300]}


def gph(px, power: float = 0.5) -> float:
    """Geweke and Porter-Hudak (1983) on log squared returns, m = n^power."""
    r = np.diff(np.log(np.asarray(px, float)))
    x = np.log(r ** 2 + 1e-12)
    x = x - x.mean()
    n = len(x)
    m = int(n ** power)
    lam = 2 * math.pi * np.arange(1, m + 1) / n
    per = np.abs(np.fft.fft(x)[1:m + 1]) ** 2 / (2 * math.pi * n)
    return float(-np.polyfit(np.log(4 * np.sin(lam / 2) ** 2), np.log(per), 1)[0])


def _prereg_sha() -> str:
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        raise SystemExit(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
    return sha


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decide", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--no-live", action="store_true")
    ap.add_argument("--seed", type=int, default=GATE_SEED)
    # F74 / CL-832: the live leg's date, threaded (S8); the close passes it to a gate that declares it
    ap.add_argument("--run-on", default=None)
    a = ap.parse_args(argv)
    sha = _prereg_sha()
    if a.decide:
        res = run_decide(a.workers)
        dec = decide(res)
        print("DECISION", json.dumps(dec))
        if a.out:
            from adaptive_apex.governance.gate_report import write_record
            write_record(json.dumps({"prereg_sha1": sha, "cells": res, "decision": dec},
                                    indent=1, sort_keys=True) + "\n",
                         pathlib.Path(a.out) / "decide.json")
        return 0
    g = run_gate(a.workers, a.worlds, seed=a.seed)
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_memory(a.run_on)
    ok = (all(g["invariants"].values()) and all(g["plants_red"].values())
          and live["state"] in ("RAN", "SKIPPED"))
    verdict = "GREEN" if ok else "RED"
    print(f"invariants {g['invariants']} plants RED {g['plants_red']}")
    print(f"LIMIT (reported, not decisive): MARKOV twin rate {g['limit_markov_twin']}")
    print(f"live leg: {json.dumps(live)}")
    print(f"VERDICT {verdict}: {a.worlds} worlds a cell; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_sha1": sha, "gate": g, "live": live,
                                 "verdict": verdict, "worlds": a.worlds},
                                indent=1, sort_keys=True) + "\n",
                     pathlib.Path(a.out) / "gate.json")
    return 0 if ok else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
