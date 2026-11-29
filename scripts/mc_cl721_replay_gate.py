r"""MC gate for CL-721 (F01): should the point-in-time replay DECIDE a creation pass? (A7's §5.3 replay gate)

    py -3.14 scripts/mc_cl721_replay_gate.py [--worlds 240] [--seed N]

PRE-REGISTERED (fixed before the first run; research/R-CL721-replay-record-wiring.md, "the owed simulation").
CL-721 was RULED "a" by Hussain (ledger 98402954): record first, and decide only once the owed simulations show it
should. This is the simulation for the one deciding use A7 proposed: "a pass also needs the paper-engine holdout Sharpe
to clear the judge's bar".

WORLDS. Each world is 1,200 daily bars from one PROCESS:
  * NULL      iid returns, no drift;
  * TREND     regime drift mu in {0.0008, 0.0015} (`mc_pit_replay`'s trend shape), traded by ts_momentum;
  * REVERT    log-price AR(1) around a slow walk, phi in {0.1, 0.3, 0.6, 0.9}, traded by stretch_reversion. At low phi
              the reversion completes inside one bar, so the backtest's same-bar fill captures more of it than the live
              engine's one-bar delay does: an edge the backtest convention overstates.
  ORACLE, which no policy sees: the live-engine Sharpe of the same family and candidate on ONE 30,000-bar path of the
  same process (cached per process), through the shipped `pit_replay.replay_window`. ABOVE = oracle >= B (the strategy
  really clears the judge's bar on the engine it would trade on); BELOW = oracle < B.

POLICIES, on the world's holdout (its last 25%, the judge's split), bar B = 0.5 annualised Sharpe (chosen a priori: a
round middle of the judged passes' backtest Sharpes, 0.43-1.03, A7 section 2, never fitted here):
  JUDGE      pass if the backtest's holdout Sharpe >= B (the convention the creation judge scores);
  GATE       pass if JUDGE AND the replay's paper-engine holdout Sharpe >= B (A7 section 5.3).

CLAUSES:
  G1  materiality where it matters: among BELOW worlds that JUDGE passes, GATE refuses at least half, and the refused
      share exceeds 2 standard errors above zero;
  G2  cost: among ABOVE worlds that JUDGE passes, GATE keeps at least 0.80 of them (reported with its se);

  AMENDED BEFORE THE COUNTED RUN, 2026-11-16, stated rather than hidden. A 24-world smoke run on seed 1 (trial 1,
  recorded in the note) found the first truth classes nearly empty: the engine flips the SIGN of almost no edge of these
  families (the six real passes also kept their sign, A7 section 2); it moves the LEVEL. So TRADEABLE (oracle >= 0.3) and
  UNTRADEABLE (oracle <= 0) became ABOVE and BELOW the bar B; the oracle path went from 8,000 to 30,000 bars (its smoke
  values were noisy: NULL read 0.14); and phi 0.1 was added to REVERT. B, 0.80 and one half did not move.
  G3  GATE's pass rate on NULL worlds is no higher than JUDGE's;
  G4  fixed seeds 7211 and 7212, and a fresh seed, agree on G1-G3.
  PLANT: GATE with the replay reading the backtest's own figure (the gate cannot see anything new), which must read RED
  on G1. R24 below.

Exit 0 when G1-G3 hold on every seed run; 1 otherwise (named); 2 on misuse. No clock and no live store is read.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                          # noqa: E402
from adaptive_apex.research import pit_replay as pr              # noqa: E402

R24 = {
    "red": ["plant: the replay reads the backtest's own figure (G1 RED)"],
    "green": ["GATE on the shipped replay_window"],
    "same_path": "run_specifications.single_returns / pit_replay.replay_window (step_paper)",
    "seeds": {"fixed": [7211, 7212], "fresh": "--seed"},
}
N_WORLD, N_ORACLE, B, COST_SIDE = 1200, 30000, 0.5, 0.0005
PROCESSES = ([("NULL", "ts_momentum", 0.0)]
             + [("TREND", "ts_momentum", mu) for mu in (0.0008, 0.0015)]
             + [("REVERT", "stretch_reversion", phi) for phi in (0.1, 0.3, 0.6, 0.9)])


def _path(rng, kind, p, n):
    out, px = [], 100.0
    if kind in ("NULL", "TREND"):
        k, d = 0, 1
        for i in range(n):
            mu = 0.0
            if kind == "TREND":
                if k == 0:
                    d, k = (1 if rng.random() < 0.65 else -1), rng.randint(80, 200)
                k -= 1
                mu = p * d
            px *= 1 + rng.gauss(mu, 0.012)
            out.append((f"D{i:05d}", px))
        return out
    walk, x = 0.0, 0.0
    for i in range(n):
        walk += rng.gauss(0.0, 0.004)
        x = p * x + rng.gauss(0.0, 0.012)
        out.append((f"D{i:05d}", 100.0 * math.exp(walk + x)))
    return out


def _sharpe(r):
    r = [v for v in r if v is not None]
    if len(r) < 2:
        return None
    m = sum(r) / len(r)
    v = sum((x - m) ** 2 for x in r) / (len(r) - 1)
    return (m / math.sqrt(v)) * math.sqrt(252) if v > 0 else None


def _positions(fam, series, cand):
    fn, pos, out = rs.SINGLE[fam], 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, cand, pos)
        out.append(pos)
    return out


def _both(fam, series, td, tag):
    """(backtest holdout Sharpe, paper-engine holdout Sharpe) on the 75/25 split."""
    cand = dict(rs.GRIDS[fam][1])
    net = rs.single_returns({"X": series}, fam, cand, 2 * COST_SIDE)
    dev_n = int(len(net) * 0.75)
    bt = _sharpe(net[dev_n:])
    adm = pr.admissibility(None, first_look_on=None)
    r = pr.replay_window(strategy_id=tag, family=fam, instrument="X", candidate=cand,
                         candidate_basis="pre-registered", series=series, dev_n=dev_n,
                         cost_side=COST_SIDE, positions=_positions(fam, series, cand),
                         regime_labels={}, admissibility=adm, replay_store_dir=td)
    return bt, r.paper_sharpe


def oracles(seed):
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for kind, fam, p in PROCESSES:
            rng = random.Random(f"oracle|{seed}|{kind}|{p}")
            out[(kind, p)] = _both(fam, _path(rng, kind, p, N_ORACLE), td, f"O-{kind}-{p}")[1]
    return out


def run(worlds, seed, plant=False):
    orc = oracles(seed)
    rng = random.Random(seed)
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for w in range(worlds):
            kind, fam, p = PROCESSES[w % len(PROCESSES)]
            series = _path(rng, kind, p, N_WORLD)
            bt, pp = _both(fam, series, td, f"W{seed}-{w}")
            if plant:
                pp = bt
            o = orc[(kind, p)]
            judge = bt is not None and bt >= B
            gate = judge and pp is not None and pp >= B
            rows.append(dict(kind=kind, p=p, oracle=o, judge=judge, gate=gate,
                             tradeable=o is not None and o >= B,
                             untradeable=o is None or o < B))
    return orc, rows


def _rate(xs):
    n = len(xs)
    if not n:
        return float("nan"), float("nan"), 0
    k = sum(xs)
    q = k / n
    return q, math.sqrt(q * (1 - q) / n), n


def judge(rows):
    unt = [r for r in rows if r["untradeable"] and r["judge"]]
    tra = [r for r in rows if r["tradeable"] and r["judge"]]
    nul = [r for r in rows if r["kind"] == "NULL"]
    refused, se1, n1 = _rate([not r["gate"] for r in unt])
    kept, se2, n2 = _rate([r["gate"] for r in tra])
    jn, _, _ = _rate([r["judge"] for r in nul])
    gn, _, _ = _rate([r["gate"] for r in nul])
    fails = []
    if not (n1 and refused >= 0.5 and refused > 2 * se1):
        fails.append(f"G1 refused {refused:.3f} (se {se1:.3f}, n {n1}) of BELOW judge passes")
    if not (n2 and kept >= 0.80):
        fails.append(f"G2 kept {kept:.3f} (se {se2:.3f}, n {n2}) of ABOVE judge passes")
    if not gn <= jn:
        fails.append(f"G3 null pass {gn:.3f} > judge {jn:.3f}")
    return dict(refused=(refused, se1, n1), kept=(kept, se2, n2), null=(jn, gn)), fails


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=240)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    all_fail = []
    for seed in seeds:
        orc, rows = run(a.worlds, seed)
        print(f"SEED {seed}: oracle paper-engine Sharpe per process: "
              + ", ".join(f"{k}{'' if p == 0 else f'({p})'} {v:.2f}" for (k, p), v in orc.items()))
        by = {}
        for r in rows:
            by.setdefault((r["kind"], r["p"]), []).append(r)
        for k, rs_ in sorted(by.items()):
            print(f"  {k[0]:6s} {k[1]!s:6s} n {len(rs_):3d}  judge passes {sum(r['judge'] for r in rs_):3d}"
                  f"  gate passes {sum(r['gate'] for r in rs_):3d}")
        res, fails = judge(rows)
        print(f"  G1 BELOW judge passes refused by the gate {res['refused'][0]:.3f} (se {res['refused'][1]:.3f}, "
              f"n {res['refused'][2]})")
        print(f"  G2 ABOVE judge passes kept by the gate {res['kept'][0]:.3f} (se {res['kept'][1]:.3f}, "
              f"n {res['kept'][2]})")
        print(f"  G3 null pass rate judge {res['null'][0]:.3f}, gate {res['null'][1]:.3f}")
        print("  " + ("PASS" if not fails else "FAIL: " + "; ".join(fails)))
        all_fail += [f"seed {seed}: {f}" for f in fails]
        _, prow = run(a.worlds, seed, plant=True)
        pres, pfails = judge(prow)
        red = any(f.startswith("G1") for f in pfails)
        print(f"  PLANT (replay reads the backtest's figure): G1 {'RED (as it must)' if red else 'GREEN - the plant does not bite'}")
        if not red:
            all_fail.append(f"seed {seed}: plant did not read RED")
    print("PASS" if not all_fail else "FAIL: " + " | ".join(all_fail))
    return 0 if not all_fail else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
