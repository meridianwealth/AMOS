"""MC gate for F14 / CL-917: does naming a reused symbol as a vendor gap (A),
with the departed company's own series restored under a date test (AB), recover
the true point-in-time mean better than doing nothing, and does cutting every
removed member at its removal day (C) read worse, as it must?

Pre-registered in research/R-CL917-reused-symbols.md, section "Step 4a —
pre-registration (committed before the gate script exists)", commit 74844775,
before this file was written. Nothing here is a shipped rule: R-CL917-1 is an
ASK, and rule A and the date test are written out below exactly as that
section states them.

PLANTED WORLDS: 120 members, 1,500 trading days, seeded geometric walks
(drift 0.0003, volatility 0.02). 12 DEPART (drift -0.0005, own series ends;
symbol reused with probability 0.6 by a listing with drift +0.0010 starting 60
to 400 days later; the departed company served under the delisted code with
probability 0.8). 8 LEAVE THE INDEX and keep trading. 2 OLD-HOLDER TRAPS (a
delisted code holding an older company whose bars end before day 0).

ARMS: AS_IS, A, AB, C. Error = |arm - truth| per world, 400 worlds per seed.

  S1  mean error AB <= mean error AS_IS, every seed
  S2  mean error AB <= mean error A, every seed
  S3  the date test admits 0 old-holder series, every world
  S4  rule A recall 1.0 on planted reused symbols and 0 false on leavers
  S5  THE PLANT: mean error C > mean error AS_IS, every seed (else the gate is unsound)

REAL-DATA ARM (--real INPUT): F199's own measurement on AS_MEASURED, REUSED_OUT
and RESTORED, read against F199's own bar (0.10 Sharpe and its H1 readings).
The input is a frozen file of delisted-code series; this script never asks the
network.

Run: py -3.14 scripts/mc_cl917_reused_symbols.py [--seed N ...] [--out PATH]
     py -3.14 scripts/mc_cl917_reused_symbols.py --real INPUT.json --out PATH
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "C: every removed member cut at its removal day and given the delisting haircut; S5 needs its "
        "mean error ABOVE doing nothing, in every seed.",
        "AS_IS: joined by ticker, a reused symbol's member reads another listing; S1 needs AB no worse.",
    ],
    "green": [
        "AB on the same worlds: S1 no worse than AS_IS, S2 no worse than A, S3 no old-holder series "
        "admitted, S4 rule A exact, in every seed.",
    ],
    "same_path": (
        "One world, four arms: each arm computes the same statistic (mean member Sharpe with the "
        "delisting haircut on a series that ends early) from the cache that arm would leave. The "
        "real-data arm is F199's shipped measurement, unmodified, on three caches."),
    "seeds": {
        "fixed": [917, 1411],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: Every number below is the pre-registration's, section "Step 4a, the planted worlds".
N_MEMBERS, N_DAYS, WORLDS = 120, 1500, 400
DRIFT, VOL = 0.0003, 0.02
N_DEPART, DEPART_DRIFT, DEPART_LO, DEPART_HI = 12, -0.0005, 400, 1100
P_REUSED, REUSE_DRIFT, REUSE_GAP_LO, REUSE_GAP_HI = 0.6, 0.0010, 60, 400
P_SERVED_OLD = 0.8
N_LEAVE, N_TRAP = 8, 2
DELTA = -0.30                 # F199's pre-registered delisting haircut, read
MIN_BARS = 20                 # F199's MIN_BARS, read
DATE_TEST_CALENDAR_DAYS = 30  # aux_feeds.ALIVE_WITHIN_DAYS, read
DATE_TEST_TRADING_DAYS = int(DATE_TEST_CALENDAR_DAYS * 5 / 7)
BAR = 0.10                    # F199's pre-registered bar, read


def sharpe(returns, haircut: bool):
    r = np.array(returns, dtype=float)
    if len(r) < MIN_BARS:
        return None
    if haircut:
        r = r.copy()
        r[-1] = (1.0 + r[-1]) * (1.0 + DELTA) - 1.0
    sd = r.std(ddof=1)
    if not sd > 0:
        return None
    return float(r.mean() / sd * math.sqrt(252))


def rule_a(first_day, removed_day) -> bool:
    """A series that begins after its ticker's removal day is not the member's."""
    return removed_day is not None and first_day is not None and first_day > removed_day


def date_test(old, removed_day) -> bool:
    """Held as the member's only if it has a bar in the 30 calendar days up to
    and including the removal day."""
    if old is None or removed_day is None:
        return False
    first, last = old
    lo = removed_day - DATE_TEST_TRADING_DAYS
    return first <= removed_day and last >= lo


def world(rng):
    idx = rng.permutation(N_MEMBERS)
    depart = set(idx[:N_DEPART].tolist())
    leave = set(idx[N_DEPART:N_DEPART + N_LEAVE].tolist())
    trap = set(idx[N_DEPART + N_LEAVE:N_DEPART + N_LEAVE + N_TRAP].tolist())
    members = []
    for i in range(N_MEMBERS):
        drift = DEPART_DRIFT if i in depart else DRIFT
        own = rng.normal(drift, VOL, N_DAYS)
        m = {"own": own, "removed": None, "kind": "stay", "plain": (0, N_DAYS - 1, own),
             "old": None, "old_returns": None, "reused": False}
        if i in depart:
            d = int(rng.integers(DEPART_LO, DEPART_HI + 1))
            m.update(kind="depart", removed=d, own_end=d, plain=(0, d, own[:d + 1]))
            if rng.random() < P_REUSED:
                start = min(d + int(rng.integers(REUSE_GAP_LO, REUSE_GAP_HI + 1)), N_DAYS - 60)
                new = rng.normal(REUSE_DRIFT, VOL, N_DAYS - start)
                m.update(reused=True, plain=(start, N_DAYS - 1, new))
                if rng.random() < P_SERVED_OLD:
                    m.update(old=(0, d), old_returns=own[:d + 1])
        elif i in leave:
            m.update(kind="leave", removed=int(rng.integers(DEPART_LO, DEPART_HI + 1)))
        elif i in trap:
            m.update(kind="trap", old=(-300, -1), old_returns=rng.normal(DRIFT, VOL, 300))
        members.append(m)
    return members


def one_world(rng):
    ms = world(rng)
    truth, arms = [], {"AS_IS": [], "A": [], "AB": [], "C": []}
    recall_n = recall_hit = false_leave = admitted_old_holder = 0
    trap_as_if_removed = 0
    for m in ms:
        if m["kind"] == "depart":
            truth.append(sharpe(m["own"][:m["own_end"] + 1], True))
        else:
            truth.append(sharpe(m["own"], False))
        first, last, rets = m["plain"]
        ends_early = last < N_DAYS - 1
        arms["AS_IS"].append(sharpe(rets, ends_early))
        gap = rule_a(first, m["removed"])
        if m["reused"]:
            recall_n += 1
            recall_hit += int(gap)
        if m["kind"] == "leave" and gap:
            false_leave += 1
        arms["A"].append(None if gap else sharpe(rets, ends_early))
        if gap:
            if date_test(m["old"], m["removed"]):
                arms["AB"].append(sharpe(m["old_returns"], m["old"][1] < N_DAYS - 1))
            else:
                arms["AB"].append(None)
        else:
            arms["AB"].append(sharpe(rets, ends_early))
        if m["kind"] == "trap":
            admitted_old_holder += int(date_test(m["old"], m["removed"]))
            # NOT a pre-registered criterion: the same test as if the trap member had been
            # removed on a planted day, so the test is exercised and not only skipped.
            trap_as_if_removed += int(date_test(m["old"], int(rng.integers(DEPART_LO, DEPART_HI + 1))))
        if m["removed"] is None:
            arms["C"].append(sharpe(rets, ends_early))
        else:
            keep = [x for k, x in enumerate(rets) if first + k <= m["removed"]]
            arms["C"].append(sharpe(keep, True) if keep else None)

    def mean(xs):
        xs = [x for x in xs if x is not None]
        return float(np.mean(xs)) if xs else float("nan")
    t = mean(truth)
    return ({k: abs(mean(v) - t) for k, v in arms.items()},
            {"recall_n": recall_n, "recall_hit": recall_hit, "false_leave": false_leave,
             "admitted_old_holder": admitted_old_holder, "trap_as_if_removed": trap_as_if_removed})


def run(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    errs = {k: [] for k in ("AS_IS", "A", "AB", "C")}
    tot = {"recall_n": 0, "recall_hit": 0, "false_leave": 0, "admitted_old_holder": 0,
           "trap_as_if_removed": 0}
    for _ in range(WORLDS):
        e, c = one_world(rng)
        for k in errs:
            errs[k].append(e[k])
        for k in tot:
            tot[k] += c[k]
    me = {k: float(np.mean(v)) for k, v in errs.items()}
    v = {"seed": seed, "worlds": WORLDS, "mean_error": me, "counts": tot,
         "S1": me["AB"] <= me["AS_IS"], "S2": me["AB"] <= me["A"],
         "S3": tot["admitted_old_holder"] == 0,
         "S4": tot["recall_hit"] == tot["recall_n"] and tot["false_leave"] == 0,
         "S5_plant_red": me["C"] > me["AS_IS"],
         "not_preregistered": {"trap_as_if_removed_admitted": tot["trap_as_if_removed"]}}
    v["GATE_SOUND"] = v["S5_plant_red"]
    v["PASS"] = bool(v["GATE_SOUND"] and v["S1"] and v["S2"] and v["S3"] and v["S4"])
    return v


# -- the real-data arm ---------------------------------------------------------
def real(input_path: str) -> dict:
    sys.path.insert(0, str(REPO / "research"))
    import measure_cl917_options as O
    import measure_f199_cl58_survivorship as F
    raw = Path(input_path).read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    series_by, m = F.load()
    every = O.all_series()
    gone = O.removal_table(m)
    reused = sorted(t for t, last in gone.items() if t in every and every[t][0][0] > last)
    passed, failed, unserved = {}, {}, []
    for t in reused:
        bars = (doc["series"].get(t) or {})
        if not bars:
            unserved.append(t)
            continue
        days = sorted(bars)
        lo = (date.fromisoformat(gone[t]) - timedelta(days=DATE_TEST_CALENDAR_DAYS)).isoformat()
        if days[0] <= gone[t] and any(lo <= d <= gone[t] for d in days):
            passed[t] = sorted((d, float(v)) for d, v in bars.items() if v is not None and float(v) > 0)
        else:
            failed[t] = {"first": days[0], "last": days[-1], "removed": gone[t]}

    def head(res):
        d = f"S1|{F.DECISION_DELTA}"
        return {f: {"NOW_minus_PIT": float(r["NOW_minus_PIT"]), "PIT": float(r["PIT"]),
                    "ALIVE_minus_PIT": float(r["ALIVE_minus_PIT"]), "H1": r["H1"]}
                for f, r in res[d]["families"].items()}

    as_measured = head(F.analyse(F.measure(series_by, m)))
    out_set = {s: v for s, v in series_by.items() if s not in reused}
    reused_out = head(F.analyse(F.measure(out_set, m)))
    restored_set = dict(out_set)
    loadable = []
    for t, ser in passed.items():
        if len(ser) > F.WARM + 2:
            restored_set[t] = ser
            loadable.append(t)
    restored = head(F.analyse(F.measure(restored_set, m)))
    rec = json.loads((REPO / "artifacts" / "f199_cl58_survivorship" / "run1.json").read_text(encoding="utf-8"))
    rec_h = {f: float(r["NOW_minus_PIT"])
             for f, r in rec["results"][f"S1|{F.DECISION_DELTA}"]["families"].items()}
    reproduces = all(abs(rec_h[f] - as_measured[f]["NOW_minus_PIT"]) < 1e-12 for f in rec_h)
    moves = {f: {"NOW_minus_PIT": restored[f]["NOW_minus_PIT"] - as_measured[f]["NOW_minus_PIT"],
                 "PIT": restored[f]["PIT"] - as_measured[f]["PIT"],
                 "H1": f"{as_measured[f]['H1']} -> {restored[f]['H1']}",
                 "H1_changed": as_measured[f]["H1"] != restored[f]["H1"]} for f in as_measured}
    served = len(passed) + len(failed)
    moved = any(abs(r["NOW_minus_PIT"]) >= BAR or r["H1_changed"] for r in moves.values())
    return {"input": str(input_path), "input_sha256": hashlib.sha256(raw).hexdigest(),
            "reused": reused, "served": served, "date_test_passed": sorted(passed),
            "date_test_failed": failed, "unserved": unserved, "restored_loadable": sorted(loadable),
            "R1_at_least_half_pass": len(passed) * 2 >= served,
            "as_measured_reproduces_f199": reproduces,
            "AS_MEASURED": as_measured, "REUSED_OUT": reused_out, "RESTORED": restored,
            "moves_restored_minus_as_measured": moves, "bar": BAR,
            "reading": ("NOT READ: AS_MEASURED does not reproduce F199's record" if not reproduces else
                        "the ruled measurement MOVES: re-rule" if moved else
                        "confirm R-CL917-1 as an engineering correction of the cache")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--real")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.real:
        doc = {"prereg": "research/R-CL917-reused-symbols.md Step 4a (74844775)", "real": real(a.real)}
        ok = doc["real"]["as_measured_reproduces_f199"]
    else:
        runs = [run(s) for s in (a.seed or R24["seeds"]["fixed"])]
        doc = {"prereg": "research/R-CL917-reused-symbols.md Step 4a (74844775)", "r24": R24, "runs": runs}
        ok = all(v["PASS"] for v in runs)
    text = json.dumps(doc, indent=1, sort_keys=True, default=float)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text if not a.real else json.dumps({k: doc["real"][k] for k in (
        "served", "date_test_passed", "date_test_failed", "unserved", "restored_loadable",
        "R1_at_least_half_pass", "as_measured_reproduces_f199", "moves_restored_minus_as_measured",
        "reading")}, indent=1, default=float))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
