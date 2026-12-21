"""R-F02-1 step 4 gate: E2-4's oracle, E1' (the s51 amendment of R-CL1163-1) against E0.

Pre-registered at a45b51dd, research/R-F02-1-rulings-1163-1271.md section 4, BEFORE this file
existed. The world, the measures and the decision rule are that section's, unchanged.

Each world is HISTORICAL's two ISUS legs plus K instruments (1..4), each with n BUY fills (1..12)
against a 20 bp quote, every fill's divergence drawn from N(mu_i, sigma). TRUTH comes from the
generator: STRESSOR if some mu_i >= 6, NONE if every mu_i <= 0, otherwise AMBIGUOUS (not scored).
Each world runs through the real `apex_harness.e2_4`, with `execution_record.read_executions`
replaced in-process. Nothing in adaptive_apex/ is changed and no store is read or written.

Deterministic per seed. Prints every cell and writes the record through gate_report.write_record.
Run: py -3.14 scripts/mc_f02_e2_4_oracle.py [--out artifacts/f02_e2_4_oracle/gate_run.txt]
Exit 0 = ADOPT E1', 1 = DO NOT ADOPT.
"""
from __future__ import annotations

import argparse
import pathlib
import random
import sys
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import execution_record  # noqa: E402
from adaptive_apex.runtime.execution_quality import (  # noqa: E402
    EVENT_EFFECTIVE_SPREAD_DIVERGENCE, Execution, ExecutionQualityMonitor, Quote)
from adaptive_apex.scenarios import apex_harness, family_e  # noqa: E402

R24 = {"WORLDS": 4000, "SEEDS": (1163, 20261221), "K": (1, 4), "N": (1, 12),
       "SIGMAS": (1.0, 3.0, 6.0), "MUS": (-15.0, -8.0, -3.0, 0.0, 3.0, 6.0, 9.0, 15.0),
       "STRESSOR_MU": 6.0, "QUOTED_BPS": 20.0, "MID": 100.0,
       "D1_POOLED_RATIO": 0.5}

HIST = [(e, execution_record.HISTORICAL_SOURCE) for e in execution_record.HISTORICAL]


def fill(tag, symbol, div_bps):
    mid, q = R24["MID"], R24["QUOTED_BPS"]
    half = q / 2.0 / 1e4 * mid
    price = mid + (q + div_bps) / 2.0 / 1e4 * mid
    return (Execution(order_id=tag, symbol=symbol, venue="mc", side="BUY", price=price,
                      quantity=1.0, quote=Quote(bid=mid - half, ask=mid + half)), "mc")


def run(pairs):
    """(E0 passed, E1' passed) for one record."""
    with mock.patch.object(execution_record, "read_executions", lambda *a, **k: pairs):
        rec = apex_harness.e2_4()
    e0 = family_e.e2_4_oracle(rec).passed
    mon = ExecutionQualityMonitor()
    for e, _ in pairs:
        mon.observe(e)
    verdicts = {s: mon.check(s) for s in execution_record.symbols(pairs)}
    evented = {getattr(ev, "instrument", None) for ev in rec.events_of(EVENT_EFFECTIVE_SPREAD_DIVERGENCE)}
    e1 = any(v.worse_than_quoted and v.consistent and s in evented for s, v in verdicts.items())
    return e0, e1


def world(rng, i):
    sigma = rng.choice(R24["SIGMAS"])
    k = rng.randint(*R24["K"])
    pairs, mus, ns = list(HIST), [], []
    for j in range(k):
        mu, n = rng.choice(R24["MUS"]), rng.randint(*R24["N"])
        mus.append(mu); ns.append(n)
        pairs += [fill(f"w{i}i{j}f{m}", f"SYM{j}", rng.gauss(mu, sigma)) for m in range(n)]
    truth = ("STRESSOR" if max(mus) >= R24["STRESSOR_MU"]
             else "NONE" if max(mus) <= 0 else "AMBIGUOUS")
    nmax = max(ns)
    band = "n<=3" if nmax <= 3 else "n4-8" if nmax <= 8 else "n9-12"
    return pairs, truth, sigma, band


def plants():
    """D3: the step-1 worlds. Expected E1' verdicts are the pre-registration's."""
    f = lambda n, s, d: fill(f"P{n}{s}", s, d)
    cases = {
        "w2": ([f(1, "BTC-USD", -20.0)], False),
        "w4": ([f(1, "ISUS", 7.0)], False),
        "w8": ([f(i, "BTC-USD", -15.0) for i in range(3)], False),
        "w5": ([f(i, "BTC-USD", d) for i, d in enumerate((5.0, 6.0, 8.0))], True),
        "w6": ([f(i, "BTC-USD", d) for i, d in enumerate((5.0, 6.0, 8.0))]
               + [f(10 + i, "ETH-USD", d) for i, d in enumerate((-8.0, -7.0, -6.0))], True),
    }
    return {k: (run(HIST + extra)[1], want) for k, (extra, want) in cases.items()}


def one_seed(seed, lines):
    rng = random.Random(seed)
    cells = {}
    for i in range(R24["WORLDS"]):
        pairs, truth, sigma, band = world(rng, i)
        if truth == "AMBIGUOUS":
            continue
        e0, e1 = run(pairs)
        for key in ((truth, sigma, band), (truth, sigma, "all"), (truth, "all", "all")):
            c = cells.setdefault(key, [0, 0, 0])
            c[0] += 1; c[1] += e0; c[2] += e1
    lines.append(f"seed {seed}")
    for key in sorted(cells, key=str):
        n, p0, p1 = cells[key]
        lines.append(f"  {key[0]:8s} sigma={key[1]!s:4s} {key[2]:6s} n={n:5d}  "
                     f"E0 pass {p0 / n:.4f}  E1' pass {p1 / n:.4f}")
    d1_cells = all(cells[("NONE", s, "all")][2] <= cells[("NONE", s, "all")][1]
                   for s in R24["SIGMAS"] if ("NONE", s, "all") in cells)
    n0, p0, p1 = cells[("NONE", "all", "all")]
    d1_pooled = p1 / n0 <= R24["D1_POOLED_RATIO"] * (p0 / n0)
    lines.append(f"  D1 every sigma cell E1' FPR <= E0 FPR: {d1_cells}; pooled E1' FPR "
                 f"{p1 / n0:.4f} <= {R24['D1_POOLED_RATIO']} x E0 {p0 / n0:.4f}: {d1_pooled}")
    return d1_cells and d1_pooled


def live_record():
    """D2: today's live record, read as the harness reads it (HISTORICAL in a worktree)."""
    return run(execution_record.read_executions())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "artifacts" / "f02_e2_4_oracle" / "gate_run.txt"))
    a = ap.parse_args(argv)
    lines = ["R-F02-1 step 4 gate, pre-registration a45b51dd", f"R24 = {R24!r}"]
    d1 = all([one_seed(s, lines) for s in R24["SEEDS"]])
    e0, e1 = live_record()
    d2 = (not e0) and (not e1)
    lines.append(f"D2 live record: E0 {'PASS' if e0 else 'FAIL'}, E1' {'PASS' if e1 else 'FAIL'}: {d2}")
    p = plants()
    d3 = all(got == want for got, want in p.values())
    lines.append("D3 plants: " + ", ".join(f"{k} E1'={'PASS' if g else 'FAIL'} (want "
                                           f"{'PASS' if w else 'FAIL'})" for k, (g, w) in p.items())
                 + f": {d3}")
    verdict = "ADOPT E1'" if (d1 and d2 and d3) else "DO NOT ADOPT"
    lines.append(f"VERDICT: {verdict}")
    text = "\n".join(lines) + "\n"
    print(text, end="")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, a.out)
    return 0 if verdict.startswith("ADOPT") else 1


if __name__ == "__main__":
    sys.exit(main())
