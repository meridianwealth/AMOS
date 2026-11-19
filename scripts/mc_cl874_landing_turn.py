"""MC gate for F232 / CL-874: does a LANDING TURN end commit starvation?

THE QUESTION. `tools/safe_commit.py` plans against the working line's head,
runs its checks for W seconds, then lands by compare-and-swap; a peer landing
inside W refuses it ("MOVED") and the caller starts over. Measured on this
tree 2026-11-19 (research/R-CL874-commit-starvation.md section "Measured"):
landings arrive ~45/h at peak, and W is ~55 s for a .py commit (census 43 s,
imports 10 s) and ~62 s for a ledger addendum (the plan's untrimmed difflib
count 55 s). Under that, the chance that W passes with no peer landing is
exp(-rate*W), and every retry pays W again: a long commit can lose
indefinitely.

POLICIES SIMULATED, on ONE arrival stream per seed (common random numbers):
  P0  today: optimistic check, CAS; MOVED -> the caller re-runs the whole
      check (a retry loop by hand).
  P1  turn only: the optimistic check, then the cross-session turn; inside
      the turn a moved head re-runs the check (same W), then lands.
  P2  turn + shrink: as P1, with the shrunk check (per-file
      census, trimmed line count), so a re-check inside the turn is short.
  P3  pessimistic (THE BUILD): take the turn first and hold it across the
      whole (shrunk) check; no optimistic pass.
  P3u as P3 with today's unshrunk check: is the shrink load-bearing?

Every commit is a "ready to land" event of one class; its W is drawn around
the class's measured mean. A turn is FIFO among waiters here; the real OS
lock is not FIFO, which `--unfair` models (a random waiter wins).

Run: py -3.14 scripts/mc_cl874_landing_turn.py [--seed N ...] [--plant-p0]
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import random
import sys

R24 = {
    "red": [
        "--plant-p0: today's route (optimistic check, CAS, retry from scratch) on the "
        "measured stream; I3 RED: the ledger class lands at its first run in at most "
        "half of attempts, and some commit needs 5 or more runs.",
    ],
    "green": [
        "P3 (the turn held through the shrunk check) on the SAME arrival stream: every commit lands in one "
        "run (I1), the turn wait p99 stays within budget at 1x and 3x load (I2).",
    ],
    "same_path": (
        "One simulate() over one arrival stream per seed and one class mix; the plant and "
        "the twin differ only in the landing policy (P0 vs P3) and the check windows the "
        "policy implies."),
    "seeds": {
        "fixed": [874, 20261119],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: Class mix and windows. Provenance: the mix is DERIVED FROM DATA (the working
#: line's 154 landings of 2026-11-19 00:00-14:40Z: 38 ledger, 71 .py, 45 other);
#: windows "before" are MEASURED on this tree (scratchpad profiler, the route's
#: own functions on blob-only plans: plan 1.1-1.4 s + census 42.7-43.7 s + imports
#: 9.7-10.0 s for a .py commit; plan 58.6 s + ledger proof 3.1 s for a ledger
#: addendum) plus ~4 s interpreter start and git reads (chosen a priori); "after"
#: are the PRE-REGISTERED expectations of the shrink, re-measured after the build.
CLASSES = {
    #          share   W before   W after
    "ledger": (38 / 154, 66.0, 10.0),
    "py":     (71 / 154, 58.0, 16.0),
    "other":  (45 / 154, 6.0, 5.0),
}
#: Peak landing rate, DERIVED FROM DATA: 45 landings in the 12:00Z hour of
#: 2026-11-19 (33-34 in the other busy hours).
RATE_PER_H = 45.0
#: Chosen a priori: a W varies run to run; a uniform +/-30% band around the
#: mean covers the two profiler runs (1-2% apart) with a wide margin.
JITTER = 0.30
#: Chosen a priori: the simulated day, long enough for ~400 commits at peak.
HORIZON_S = 9 * 3600.0
#: Budgets for I2, chosen a priori: a session should be told within a minute at
#: today's peak, and within two minutes at three times it.
I2_BUDGET = {1.0: 60.0, 3.0: 120.0}


def stream(seed: int, mult: float):
    rng = random.Random(seed)
    lam = RATE_PER_H * mult / 3600.0
    t, out = 0.0, []
    names = list(CLASSES)
    weights = [CLASSES[n][0] for n in names]
    while True:
        t += rng.expovariate(lam)
        if t > HORIZON_S:
            return out
        c = rng.choices(names, weights)[0]
        out.append((t, c, rng.random(), rng.random(), rng.random()))


def _w(c: str, u: float, after: bool) -> float:
    base = CLASSES[c][2 if after else 1]
    return base * (1 - JITTER + 2 * JITTER * u)


def simulate(events, policy: str, *, unfair: bool = False, seed: int = 0):
    """Discrete-event simulation of one policy over one arrival stream.
    Returns per-commit (class, runs, latency, turn_wait)."""
    rng = random.Random(seed ^ 0x5EED)
    shrink = policy in ("P2", "P3")
    pess = policy in ("P3", "P3u")
    landings = []            # times the branch moved
    # P0: each commit is a sequence of runs; a run starting at s with window w
    # succeeds iff no landing in (s, s+w]. Processed in event time order.
    heap = []                # (time, seq, kind, payload)
    seq = 0
    res = {}
    turn_free_at = 0.0
    waiters = []             # (arrival_at_turn, idx)
    turn_busy = False

    def push(t, kind, payload):
        nonlocal seq
        heapq.heappush(heap, (t, seq, kind, payload))
        seq += 1

    for i, (t, c, u1, u2, u3) in enumerate(events):
        res[i] = {"class": c, "runs": 0, "start": t, "end": None, "wait": 0.0}
        if pess:
            push(t, "want_turn", (i, t))
        else:
            push(t, "run", (i, t))

    def landed_between(a, b):
        return any(a < x <= b for x in landings)

    last_move = [0.0]

    def start_turn_holder(now, i):
        nonlocal turn_busy
        turn_busy = True
        r = res[i]
        c = r["class"]
        if pess:
            hold = _w(c, events[i][3], shrink)
            r["runs"] += 1
        else:
            moved = last_move[0] > r["checked_at"]
            hold = _w(c, events[i][3], shrink) if moved else 0.2
            if moved:
                r["runs"] += 1
        push(now + hold, "land_in_turn", (i,))

    while heap:
        now, _, kind, payload = heapq.heappop(heap)
        if kind == "run":
            i, s = payload
            r = res[i]
            r["runs"] += 1
            w = _w(r["class"], events[i][2] if r["runs"] == 1 else rng.random(), False)
            push(s + w, "check_done", (i, s))
        elif kind == "check_done":
            i, s = payload
            r = res[i]
            if policy == "P0":
                if landed_between(s, now):
                    r["refused"] = r.get("refused", 0) + 1
                    push(now, "run", (i, now))          # MOVED: start over
                else:
                    landings.append(now)
                    last_move[0] = now
                    r["end"] = now
            else:
                r["checked_at"] = s                     # the head the check read
                push(now, "want_turn", (i, now))
        elif kind == "want_turn":
            i, at = payload
            res[i]["turn_asked"] = now
            if pess:
                res[i]["checked_at"] = now
            if not turn_busy:
                start_turn_holder(now, i)
            else:
                waiters.append(i)
        elif kind == "land_in_turn":
            (i,) = payload
            r = res[i]
            landings.append(now)
            last_move[0] = now
            r["end"] = now
            turn_busy = False
            if waiters:
                k = rng.randrange(len(waiters)) if unfair else 0
                j = waiters.pop(k)
                res[j]["wait"] = now - res[j]["turn_asked"]
                if pess:
                    res[j]["checked_at"] = now
                start_turn_holder(now, j)
    return res


def summarise(res):
    def q(xs, p):
        xs = sorted(xs)
        return xs[min(len(xs) - 1, int(math.ceil(p * len(xs))) - 1)] if xs else 0.0
    out = {"n": len(res)}
    done = [r for r in res.values() if r["end"] is not None]
    out["landed"] = len(done)
    for c in CLASSES:
        rs = [r for r in done if r["class"] == c]
        if not rs:
            continue
        out[c] = {
            "first_run_share": round(sum(r["runs"] == 1 for r in rs) / len(rs), 3),
            "max_runs": max(r["runs"] for r in rs),
            "latency_p99_s": round(q([r["end"] - r["start"] for r in rs], 0.99), 1),
            "latency_max_s": round(max(r["end"] - r["start"] for r in rs), 1),
        }
    out["refused_to_caller"] = sum(r.get("refused", 0) for r in done)
    out["turn_wait_p99_s"] = round(q([r["wait"] for r in done], 0.99), 1)
    return out


def run(seed: int, plant_p0: bool, unfair: bool):
    verdict = {"seed": seed, "unfair": unfair}
    ok = True
    for mult in (1.0, 3.0):
        ev = stream(seed, mult)
        row = {}
        for pol in ("P0", "P1", "P2", "P3", "P3u"):
            row[pol] = summarise(simulate(ev, pol, unfair=unfair, seed=seed))
        verdict[f"x{mult:g}"] = row
        p3 = row["P3"]
        # I1: under the turn every commit lands in ONE run, none refused back to
        # its caller
        i1 = (p3["landed"] == p3["n"] and p3["refused_to_caller"] == 0
              and all(p3[c]["max_runs"] == 1 for c in CLASSES if c in p3))
        # I2: the turn wait p99 within budget
        i2 = p3["turn_wait_p99_s"] <= I2_BUDGET[mult]
        verdict[f"x{mult:g}"]["I1"] = i1
        verdict[f"x{mult:g}"]["I2"] = i2
        ok &= i1 and i2
    p0 = verdict["x1"]["P0"]
    i3 = p0["ledger"]["first_run_share"] <= 0.5 and max(
        p0[c]["max_runs"] for c in CLASSES if c in p0) >= 5
    verdict["I3_plant_red"] = i3
    if plant_p0:
        verdict["PASS"] = i3
    else:
        verdict["PASS"] = ok and i3
    return verdict


def replay(n: int, repo: str = None) -> int:
    """I4 and I5, pre-registered: on the newest `n` working-line commits that
    touch `.py` (and not `gate_report`), the per-file census must refuse
    exactly what the whole-tree census refuses, and the trimmed `lost_lines`
    is compared with the untrimmed one, every disagreement printed."""
    import collections
    import difflib
    import pathlib
    root = repo or str(pathlib.Path(__file__).resolve().parents[1])
    sys.path.insert(0, root)
    from adaptive_apex.governance import commit_guard as CG
    from adaptive_apex.governance import safe_commit as SC

    def full_census(expected, planned):          # the census as it stood before CL-874
        head_src = CG._tree_sources(root, expected)
        head_gr = CG.show(root, expected, CG.GATE_REPORT)
        new_src = dict(head_src)
        for p_, t in planned.items():
            if p_.endswith(".py") and not p_.startswith(CG._OUT_OF_SCOPE):
                if t is None:
                    new_src.pop(p_, None)
                else:
                    new_src[p_] = t
        before = CG._violations(CG._load_gate_report(head_gr, root), head_src, root)
        after = CG._violations(CG._load_gate_report(head_gr, root), new_src, root)
        ran = ("in_place_writers", "ran", "")
        if (ran in before) != (ran in after):
            before = {v for v in before if v[0] != "in_place_writers"}
            after = {v for v in after if v[0] != "in_place_writers"}
        before.discard(ran)
        after.discard(ran)
        return sorted(after - before)

    def untrimmed_lost(base, head, new):         # lost_lines as it stood before CL-874
        if head is None or base == head:
            return []
        b, h = (base or "").splitlines(), head.splitlines()
        added = collections.Counter()
        for tag, _a, _b, j1, j2 in difflib.SequenceMatcher(None, b, h, autojunk=False).get_opcodes():
            if tag in ("insert", "replace"):
                added.update(ln for ln in h[j1:j2] if ln.strip())
        have = collections.Counter((new or "").splitlines())
        return [ln for ln, k in added.items() if have[ln] < k]

    shas = SC.git(root, "log", "--format=%H", "-n", "400", "m14/kc4-spa-and-library-backtesting",
                  "--", "*.py").stdout.split()
    done = i4_bad = i5_diff = 0
    for c in shas:
        names = SC.git(root, "diff-tree", "--no-commit-id", "-r", "--name-only", f"{c}^", c).stdout.split()
        if CG.GATE_REPORT in names or not CG.census_relevant(names):
            continue
        planned = {p_: CG.show(root, c, p_) for p_ in names if p_.endswith(".py")}
        per_file = CG.census_regressions(root, f"{c}^", planned)
        whole = full_census(f"{c}^", planned)
        per_file_keys = sorted((r.split(":", 1)[0], "new" if ": a NEW " in r else "stale")
                               for r in per_file)
        whole_keys = sorted((name, kind) for _c, kind, name in whole)
        same = per_file_keys == whole_keys
        i4_bad += not same
        for p_ in names:
            if not p_.endswith(".py"):
                continue
            b_, h_, n_ = CG.show(root, f"{c}^^", p_), CG.show(root, f"{c}^", p_), CG.show(root, c, p_)
            t, u = sorted(SC.lost_lines(b_, h_, n_)), sorted(untrimmed_lost(b_, h_, n_))
            if t != u:
                i5_diff += 1
                print(json.dumps({"I5_disagree": c[:9], "path": p_, "trimmed_only": [x for x in t if x not in u][:3],
                                  "untrimmed_only": [x for x in u if x not in t][:3]}))
        print(json.dumps({"commit": c[:9], "files": len(names), "per_file": per_file_keys,
                          "whole": whole_keys, "I4_same": same}), flush=True)
        done += 1
        if done >= n:
            break
    print(json.dumps({"replayed": done, "I4_disagreements": i4_bad, "I5_disagreements": i5_diff}))
    return 0 if (done >= n and i4_bad == 0) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-p0", action="store_true")
    ap.add_argument("--unfair", action="store_true")
    ap.add_argument("--replay", type=int, help="I4/I5: replay the newest N .py commits")
    a = ap.parse_args(argv)
    if a.replay:
        return replay(a.replay)
    seeds = a.seed or R24["seeds"]["fixed"]
    allok = True
    for s in seeds:
        for unfair in ((False, True) if not a.unfair else (True,)):
            v = run(s, a.plant_p0, unfair)
            print(json.dumps(v, sort_keys=True))
            allok &= v["PASS"]
    print("PASS" if allok else "FAIL")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
