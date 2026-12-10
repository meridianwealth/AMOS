"""R-CL1265-1's gate (F20 / CL-1265): an off-machine dead-man, pinged by the watcher
while the notifier is fresh, replayed over the watcher's own cadence with plants.

    py -3.14 scripts/mc_cl1265_deadman.py --seed <fresh> [--cadence <watcher_cadence.jsonl>]

Pre-registered at 80d02f5b (research/R-CL1265-1-out-of-band-route-four-steps.md
section 4), committed alone after it. It CARRIES the mechanism (`should_ping`),
so the build can move it unchanged into the library; the receiver model is the
gate's own, standing in for a third party that is not built.

THE QUESTION. If the watcher pings an external receiver at each completed
cycle while the notifier heartbeat is fresh, does the receiver page on a dead
machine, a dead notifier, a dead watcher and a torn notifier heartbeat, and stay
silent on a healthy week and a blip under its grace? Reported beside it: R-a (a
sender on the host) under the same plants, and the page count over the record.

Reads the cadence IN MEMORY; plants edit the replay in memory; nothing is
written. No clock: every time is a cadence epoch. Seeded only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from typing import Callable, List, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {"plants": ["P-MACHINE", "P-NOTIFIER", "P-WATCHER", "P-TORN"],
       "twin": "T-HEALTHY",
       "red": ["P-MACHINE: the measured 2026-11-05 13:21Z watcher dark spell must page at grace 30 within period+grace+period of its start",
               "P-NOTIFIER: the notifier stale for 60 minutes from a seeded cycle, host and watcher up, must page within the bound",
               "P-WATCHER: the watcher's cycles removed for 60 minutes from a seeded point must page within the bound",
               "P-TORN: the notifier heartbeat unreadable for 60 minutes from a seeded cycle must page within the bound"],
       "green": ["T-HEALTHY: a seeded 7-day stretch with no cadence gap over 15 minutes, unplanted, must not page",
                 "T-SHORT: the notifier stale for 10 minutes from a seeded cycle (under the grace) must not page"],
       "same_path": "every arm replays the same cadence through the same should_ping() and the same receiver model, differing only in the plant",
       "seeds": {"fixed": [1265, 20261210], "fresh": "passed as --seed, distinct from 1265 and 20261210 (pre-registered at 80d02f5b)"}}

FIXED_SEEDS = (1265, 20261210)
#: the watcher's existing notifier bound (adaptive_apex/health/watcher.py ALERTS_HEARTBEAT_STALE_S), not a new number
STALE_S = 30 * 60
#: the watcher's cycle (scheduled task "AMOS Health Watcher", every 5 minutes)
PERIOD_S = 300
#: the receiver's grace the decision is read at (pre-registration 4.2); 15 and 60 are reported
DECIDE_GRACE_S = 30 * 60
REPORT_GRACES_S = (15 * 60, 30 * 60, 60 * 60)
PLANT_S = 60 * 60
BLIP_S = 10 * 60
MEASURED_SPELL_START = "2026-11-05T13:2"   # the measured spell's start, UTC minute prefix (section 1.1)


# ------------------------------------------------------------------ mechanism
def should_ping(cycle_completed: bool, notifier_heartbeat, at: float) -> bool:
    """True only when the watcher cycle completed AND the notifier heartbeat is a
    JSON object whose numeric `last_cycle_epoch` is no older than STALE_S at `at`.
    Absent (None), torn (a str standing for unparseable bytes), non-object or
    non-numeric reads False."""
    if not cycle_completed or not isinstance(notifier_heartbeat, dict):
        return False
    e = notifier_heartbeat.get("last_cycle_epoch")
    if isinstance(e, bool) or not isinstance(e, (int, float)):
        return False
    return (at - float(e)) <= STALE_S


# ------------------------------------------------------------- the world
def load_cadence(path: str) -> Tuple[List[float], str]:
    raw = open(path, "rb").read()
    eps = []
    for ln in raw.decode("utf-8", errors="replace").splitlines():
        try:
            e = json.loads(ln).get("epoch")
        except Exception:
            continue
        if isinstance(e, (int, float)) and e > 1767225600:    # after 2026-01-01: drops the 1970 seed row
            eps.append(float(e))
    eps.sort()
    return eps, hashlib.sha256(raw).hexdigest()[:16]


def receiver_pages(pings: Sequence[float], start: float, end: float, grace: float) -> List[float]:
    """The receiver model: pages once when no ping has arrived for PERIOD_S + grace,
    and again only after a ping has arrived. Returns page times."""
    pages, last, armed = [], start, True
    for p in list(pings) + [end]:
        due = last + PERIOD_S + grace
        if armed and p > due:
            pages.append(due)
            armed = False
        if p < end:
            last, armed = p, True
    return pages


def replay(cycles: Sequence[float], notifier_at: Callable[[float], object]) -> List[float]:
    """R-b on the host: at each completed watcher cycle, ping iff should_ping."""
    return [c for c in cycles if should_ping(True, notifier_at(c), c)]


def fresh_notifier(c: float):
    return {"last_cycle_epoch": c - 60.0}


def ra_sends(cycles: Sequence[float], stale_from: Optional[float]) -> List[float]:
    """R-a: a sender ON the host sends at a completed cycle once the notifier is 30 minutes stale."""
    if stale_from is None:
        return []
    return [c for c in cycles if c - stale_from >= STALE_S][:1]


def utc(e: float) -> str:
    import datetime as dt
    return dt.datetime.fromtimestamp(e, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------- the arms
def run_seed(eps: List[float], seed: int) -> dict:
    rng = random.Random(seed)
    out = {}
    bound = PERIOD_S + DECIDE_GRACE_S + PERIOD_S
    healthy_starts = [i for i in range(len(eps)) if i + 2100 < len(eps)
                      and max(b - a for a, b in zip(eps[i:i + 2016], eps[i + 1:i + 2017])) <= 15 * 60]

    # P-MACHINE: the measured spell, replayed from the cadence itself
    gaps = [(b - a, a, b) for a, b in zip(eps, eps[1:])]
    spell = [g for g in gaps if utc(g[1]).startswith(MEASURED_SPELL_START)]
    if spell:
        _, a, b = spell[0]
        win = [c for c in eps if a - 6 * 3600 <= c <= b + 3600]
        pages = receiver_pages(replay(win, fresh_notifier), win[0], win[-1], DECIDE_GRACE_S)
        hit = [p for p in pages if a <= p <= a + bound]
        out["P-MACHINE"] = {"red": bool(hit), "spell": [utc(a), utc(b)], "pages": [utc(p) for p in pages],
                            "ra_sends_during_spell": len([c for c in ra_sends(win, a) if a < c < b])}
    else:
        out["P-MACHINE"] = {"red": False, "why": "measured spell not found in the cadence"}

    def window():
        i = rng.choice(healthy_starts)
        return eps[i:i + 2016]                       # 2016 cycles = 7 days at 5 minutes

    # P-NOTIFIER and P-TORN: host and watcher up, the notifier stale / unreadable for an hour
    for name, bad in (("P-NOTIFIER", lambda c, s: {"last_cycle_epoch": s - 60.0}),
                      ("P-TORN", lambda c, s: "<torn>")):
        win = window()
        s = rng.choice(win[200:1800])
        f = (lambda c, s=s, bad=bad: bad(c, s) if s <= c < s + PLANT_S else fresh_notifier(c))
        pages = receiver_pages(replay(win, f), win[0], win[-1], DECIDE_GRACE_S)
        out[name] = {"red": any(s <= p <= s + bound for p in pages), "start": utc(s),
                     "pages": [utc(p) for p in pages]}

    # P-WATCHER: the watcher's cycles removed for an hour
    win = window()
    s = rng.choice(win[200:1800])
    cut = [c for c in win if not (s <= c < s + PLANT_S)]
    pages = receiver_pages(replay(cut, fresh_notifier), win[0], win[-1], DECIDE_GRACE_S)
    out["P-WATCHER"] = {"red": any(s <= p <= s + bound for p in pages), "start": utc(s),
                        "pages": [utc(p) for p in pages],
                        "ra_sends_during_outage": len([c for c in ra_sends(cut, s) if s <= c < s + PLANT_S])}

    # T-HEALTHY: a 7-day stretch, unplanted
    win = window()
    pages = receiver_pages(replay(win, fresh_notifier), win[0], win[-1], DECIDE_GRACE_S)
    out["T-HEALTHY"] = {"green": not pages, "from": utc(win[0]), "pages": [utc(p) for p in pages]}

    # T-SHORT: the notifier stale for 10 minutes (beyond its 30-minute bound, i.e. stamped 40 minutes old)
    win = window()
    s = rng.choice(win[200:1800])
    f = (lambda c, s=s: {"last_cycle_epoch": s - STALE_S - 60.0} if s <= c < s + BLIP_S else fresh_notifier(c))
    pages = receiver_pages(replay(win, f), win[0], win[-1], DECIDE_GRACE_S)
    out["T-SHORT"] = {"green": not pages, "start": utc(s), "pages": [utc(p) for p in pages]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cadence", default=os.path.join(
        r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod", "data", "health", "watcher_cadence.jsonl"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS}")
        return 2
    eps, sha = load_cadence(a.cadence)
    print(f"cadence {a.cadence} sha256 {sha} cycles {len(eps)} {utc(eps[0])} .. {utc(eps[-1])}")
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(eps, s) for s in seeds}
    ok = True
    for s in seeds:
        r = per[s]
        line = []
        for k in R24["plants"]:
            line.append(f"{k}={'RED' if r[k].get('red') else 'MISSED'}")
            ok &= bool(r[k].get("red"))
        for k in ("T-HEALTHY", "T-SHORT"):
            line.append(f"{k}={'GREEN' if r[k].get('green') else 'PAGED'}")
            ok &= bool(r[k].get("green"))
        print(f"seed {s}: " + " ".join(line))
    r0 = per[seeds[0]]
    print("R-a (host sender) sends during P-MACHINE's spell:", r0["P-MACHINE"].get("ra_sends_during_spell"),
          "| during P-WATCHER's outage:", r0["P-WATCHER"].get("ra_sends_during_outage"))
    whole = {}
    for g in REPORT_GRACES_S:
        pages = receiver_pages(replay(eps, fresh_notifier), eps[0], eps[-1], g)
        whole[g // 60] = [utc(p) for p in pages]
        print(f"whole record, grace {g // 60} min: {len(pages)} page(s) {whole[g // 60]}")
    verdict = "ADOPT R-b" if ok else "DO NOT ADOPT"
    print("VERDICT:", verdict)
    if a.out:
        rec = {"gate": "mc_cl1265_deadman", "prereg": "80d02f5b", "cadence_sha256": sha, "cycles": len(eps),
               "seeds": seeds, "per_seed": {str(k): v for k, v in per.items()},
               "whole_record_pages": {str(k): v for k, v in whole.items()}, "verdict": verdict}
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
