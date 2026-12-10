"""R-CL1265-1's gate, run 2 (F20 / CL-1265): the same mechanism as run 1, each plant
held to the latency the design states.

    py -3.14 scripts/mc_cl1265_deadman_run2.py --seed <fresh> [--cadence <watcher_cadence.jsonl>]

Pre-registered at 91d105c5 (research/R-CL1265-1-out-of-band-route-four-steps.md
section 6), committed alone after it. `should_ping`, the receiver model and the
replay are IMPORTED from scripts/mc_cl1265_deadman.py (241affb8), unchanged.
Reads the cadence in memory; nothing is written but the record; no clock; seeded.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl1265_deadman as R1  # noqa: E402

R24 = {"plants": ["P-MACHINE", "P-NOTIFIER-90", "P-WATCHER", "P-TORN"],
       "twin": "T-HEALTHY",
       "red": ["P-MACHINE: the measured 2026-11-05 13:21Z dark spell must page within period+grace+period of its start",
               "P-NOTIFIER-90: the notifier stale for 90 minutes must page within STALE_S+period+grace+period of its start",
               "P-WATCHER: the watcher's cycles removed for 60 minutes must page within period+grace+period",
               "P-TORN: the notifier heartbeat unreadable for 60 minutes must page within period+grace+period"],
       "green": ["T-HEALTHY: a seeded 7-day stretch, unplanted, must not page",
                 "T-SHORT: the notifier stale for 10 minutes must not page",
                 "P-NOTIFIER-60: the notifier stale for 60 minutes (shorter than its stated latency) must not page"],
       "same_path": "every arm replays the same cadence through run 1's should_ping() and receiver model, differing only in the plant",
       "seeds": {"fixed": [1265, 20261210], "fresh": "passed as --seed, distinct from 1265, 20261210 and run 1's 48611 (pre-registered at 91d105c5)"}}

FIXED_SEEDS = (1265, 20261210)
USED_SEEDS = (48611,)
G = R1.DECIDE_GRACE_S
FAST = R1.PERIOD_S + G + R1.PERIOD_S                 # host, watcher, torn: pings stop at once
SLOW = R1.STALE_S + FAST                              # notifier stops advancing: fresh for STALE_S first


def run_seed(eps, seed: int) -> dict:
    rng = random.Random(seed)
    out = {}
    healthy = [i for i in range(len(eps)) if i + 2100 < len(eps)
               and max(b - a for a, b in zip(eps[i:i + 2016], eps[i + 1:i + 2017])) <= 15 * 60]

    def window():
        i = rng.choice(healthy)
        return eps[i:i + 2016]

    def first_page(pages, s, bound):
        hit = [p for p in pages if s <= p <= s + bound]
        return round((hit[0] - s) / 60.0, 1) if hit else None

    gaps = [(b - a, a, b) for a, b in zip(eps, eps[1:])]
    spell = [g for g in gaps if R1.utc(g[1]).startswith(R1.MEASURED_SPELL_START)]
    _, a, b = spell[0]
    win = [c for c in eps if a - 6 * 3600 <= c <= b + 3600]
    pages = R1.receiver_pages(R1.replay(win, R1.fresh_notifier), win[0], win[-1], G)
    lat = first_page(pages, a, FAST)
    out["P-MACHINE"] = {"red": lat is not None, "latency_min": lat}

    for name, length in (("P-NOTIFIER-90", 90 * 60), ("P-NOTIFIER-60", 60 * 60)):
        win = window()
        s = rng.choice(win[200:1700])
        f = (lambda c, s=s, L=length: {"last_cycle_epoch": s - 60.0} if s <= c < s + L else R1.fresh_notifier(c))
        pages = R1.receiver_pages(R1.replay(win, f), win[0], win[-1], G)
        lat = first_page(pages, s, SLOW)
        any_page = any(s <= p <= s + length + FAST for p in pages)
        out[name] = {"red": lat is not None, "paged": any_page, "latency_min": lat, "start": R1.utc(s)}

    win = window()
    s = rng.choice(win[200:1700])
    f = (lambda c, s=s: "<torn>" if s <= c < s + 3600 else R1.fresh_notifier(c))
    pages = R1.receiver_pages(R1.replay(win, f), win[0], win[-1], G)
    lat = first_page(pages, s, FAST)
    out["P-TORN"] = {"red": lat is not None, "latency_min": lat}

    win = window()
    s = rng.choice(win[200:1700])
    cut = [c for c in win if not (s <= c < s + 3600)]
    pages = R1.receiver_pages(R1.replay(cut, R1.fresh_notifier), win[0], win[-1], G)
    lat = first_page(pages, s, FAST)
    out["P-WATCHER"] = {"red": lat is not None, "latency_min": lat}

    win = window()
    pages = R1.receiver_pages(R1.replay(win, R1.fresh_notifier), win[0], win[-1], G)
    out["T-HEALTHY"] = {"green": not pages}

    win = window()
    s = rng.choice(win[200:1700])
    f = (lambda c, s=s: {"last_cycle_epoch": s - R1.STALE_S - 60.0} if s <= c < s + R1.BLIP_S else R1.fresh_notifier(c))
    pages = R1.receiver_pages(R1.replay(win, f), win[0], win[-1], G)
    out["T-SHORT"] = {"green": not pages}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cadence", default=os.path.join(
        r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod", "data", "health", "watcher_cadence.jsonl"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS + USED_SEEDS:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS + USED_SEEDS}")
        return 2
    eps, sha = R1.load_cadence(a.cadence)
    print(f"cadence sha256 {sha} cycles {len(eps)} {R1.utc(eps[0])} .. {R1.utc(eps[-1])}")
    print(f"stated latency: host/watcher/torn <= {FAST / 60:.0f} min; notifier <= {SLOW / 60:.0f} min (grace {G / 60:.0f})")
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(eps, s) for s in seeds}
    ok = True
    for s in seeds:
        r = per[s]
        cells = []
        for k in ("P-MACHINE", "P-NOTIFIER-90", "P-WATCHER", "P-TORN"):
            cells.append(f"{k}={'RED' if r[k]['red'] else 'MISSED'}({r[k]['latency_min']})")
            ok &= r[k]["red"]
        cells.append(f"P-NOTIFIER-60={'SILENT' if not r['P-NOTIFIER-60']['paged'] else 'PAGED'}")
        ok &= not r["P-NOTIFIER-60"]["paged"]
        for k in ("T-HEALTHY", "T-SHORT"):
            cells.append(f"{k}={'GREEN' if r[k]['green'] else 'PAGED'}")
            ok &= r[k]["green"]
        print(f"seed {s}: " + " ".join(cells))
    whole = {}
    for g in R1.REPORT_GRACES_S:
        pages = R1.receiver_pages(R1.replay(eps, R1.fresh_notifier), eps[0], eps[-1], g)
        whole[g // 60] = [R1.utc(p) for p in pages]
        print(f"whole record, grace {g // 60} min: {len(pages)} page(s) {whole[g // 60]}")
    verdict = "ADOPT R-b" if ok else "DO NOT ADOPT"
    print("VERDICT:", verdict)
    if a.out:
        rec = {"gate": "mc_cl1265_deadman_run2", "prereg": "91d105c5", "cadence_sha256": sha, "cycles": len(eps),
               "seeds": seeds, "per_seed": {str(k): v for k, v in per.items()},
               "whole_record_pages": {str(k): v for k, v in whole.items()}, "verdict": verdict}
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
