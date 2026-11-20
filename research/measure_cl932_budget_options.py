"""CL-932 step 1 (F118, session A7, 2026-11-20): each option for the nightly smoke test's budget,
broken alone on the store that records the test's run times. Read-only; prints to stdout.

    py -3.14 research/measure_cl932_budget_options.py [DURATIONS_JSONL]

The store is `data/governance/test_durations.jsonl` (written by `tools/suite_time.py`). A row's seconds
for `tests/test_health_nightly_smoke.py` are the WHOLE test: the estate copy, the private clone and the
nightly. The budget bounds the nightly alone. The script reports both the whole-test figure and an
estimate of the nightly, with the copy and the clone taken out at a fixed OVERHEAD_S. That figure was
measured on 2026-11-20 (research/R-CL909-nightly-smoke-budget.md): the copy plus clone took 27-31 s
unlinked and 73-92 s against the live stores. Which layout a row ran in is not recorded, so 90 s is used,
the larger, which makes the nightly estimate low and a budget's exceedance count a FLOOR.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
import time
from collections import defaultdict

KEY = "tests/test_health_nightly_smoke.py"
DEFAULT = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/test_durations.jsonl"
#: chosen a priori from the 2026-11-20 measurements above (copy + clone, live-store layout, 73-92 s)
OVERHEAD_S = 90.0
BUDGET_NOW = 1105.0
#: the build that cut the nightly (CL-909), landed 2026-11-20T13:41:15Z. A row is post-fix when its
#: commit CONTAINS this one (git merge-base --is-ancestor), never by its time: rows after the landing
#: still come from trees on older commits. A row's commit is its tree's HEAD, so a run over uncommitted
#: edits is labelled by the commit under them (A7's own focused run of the fix, 354 s at de73cbb7).
FIX = "27ace47f"


def rows(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if KEY not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            f = (r.get("files") or {}).get(KEY)
            if not f or f.get("s") is None:
                continue
            out.append({"t": float(r["t"]), "s": float(f["s"]), "tests": r.get("tests"),
                        "workers": r.get("workers"), "commit": (r.get("commit") or "")[:8]})
    out.sort(key=lambda x: x["t"])
    return out


def day(t):
    return time.strftime("%Y-%m-%d", time.gmtime(t))


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def main(path):
    rs = rows(path)
    import subprocess
    has = {}
    for c in {r["commit"] for r in rs}:
        k = subprocess.run(["git", "merge-base", "--is-ancestor", FIX, c], capture_output=True).returncode
        has[c] = {0: True, 1: False}.get(k)          # None: the commit is not in this repository
    unknown = [r for r in rs if has[r["commit"]] is None]
    pre = [r for r in rs if has[r["commit"]] is False and r["s"] > 120]   # <120 s rows are skips/errors (38-40 s seen)
    post = [r for r in rs if has[r["commit"]] is True and r["s"] > 120]
    print(f"rows whose commit this repository does not hold (left out): {len(unknown)}")
    print(f"rows for the test: {len(rs)}; pre-fix kept {len(pre)}; post-fix kept {len(post)}; "
          f"dropped under 120 s: {sum(1 for r in rs if r['s'] <= 120)}")
    print(f"post-fix = the row's commit contains {FIX}; OVERHEAD_S {OVERHEAD_S}")

    # --- the spread a single run is drawn from (what O1 and O2 multiply)
    print("\n== within-day spread, pre-fix (whole test s): day n min med max max/min")
    by = defaultdict(list)
    for r in pre:
        by[day(r["t"])].append(r["s"])
    ratios = []
    for d in sorted(by):
        v = by[d]
        if len(v) >= 3:
            ratios.append(max(v) / min(v))
        print(f"  {d} {len(v):3d} {min(v):6.0f} {statistics.median(v):6.0f} {max(v):6.0f} {max(v) / min(v):5.2f}")
    print(f"  max/min across days with n>=3: median {statistics.median(ratios):.2f}, max {max(ratios):.2f}")

    # --- O1: keep 1105 s. How often did the nightly part exceed it?
    nightly = [r["s"] - OVERHEAD_S for r in pre]
    over = [r for r in pre if r["s"] - OVERHEAD_S > BUDGET_NOW]
    print(f"\n== O1 keep {BUDGET_NOW:.0f} s: pre-fix rows whose nightly estimate exceeds it: {len(over)} of {len(pre)}"
          f" ({100 * len(over) / len(pre):.1f}%), all on: {sorted({day(r['t']) for r in over})}")
    print(f"   (a row reaching the budget would be cut near it: max row {max(r['s'] for r in pre):.0f} s)")

    # --- O2: 3x one solo run. The base depends on which run is drawn.
    print("\n== O2 3x one run: the budget each day's fastest / median / slowest row would set (nightly part)")
    for d in sorted(by):
        v = [x - OVERHEAD_S for x in by[d]]
        if len(v) >= 3:
            print(f"  {d}: 3x fastest {3 * min(v):6.0f}  3x median {3 * statistics.median(v):6.0f}  "
                  f"3x slowest {3 * max(v):6.0f}")
    print("   post-fix, one solo run each (R-CL909, nightly subprocess): unlinked 351 s -> 1053 s; "
          "live stores 606 s -> 1817 s")

    # --- O3: a budget from the distribution of past runs (Berndt et al. 2024 shape: mean + k*sd,
    #     k from Cantelli's one-sided bound for a stated tail probability)
    print("\n== O3 distribution-based: mean + k*sd of the nightly estimate, Cantelli k = sqrt((1-p)/p)")
    for label, sample in (("pre-fix, all days", nightly),
                          ("pre-fix, 11-19 and 11-20", [r["s"] - OVERHEAD_S for r in pre
                                                         if day(r["t"]) >= "2026-11-19"])):
        m, sd = statistics.mean(sample), statistics.stdev(sample)
        for p in (0.05, 0.01):
            k = math.sqrt((1 - p) / p)
            print(f"  {label}: n {len(sample)}, mean {m:.0f}, sd {sd:.0f}; p={p}: k {k:.2f} -> {m + k * sd:.0f} s"
                  f"; empirical share over it {sum(1 for x in sample if x > m + k * sd) / len(sample):.3f}")
    if post:
        v = [r["s"] - OVERHEAD_S for r in post]
        print(f"  post-fix rows: {len(v)} (min {min(v):.0f}, median {statistics.median(v):.0f}, max {max(v):.0f})"
              f" -- too few to fit a distribution" if len(v) < 30 else "")
    else:
        print("  post-fix rows: 0. The distribution this option needs does not exist yet.")
    # how many rows does each day give, i.e. how soon would a post-fix sample of 30 exist
    per_day = [len(by[d]) for d in sorted(by)]
    print(f"  rows per day pre-fix: median {statistics.median(per_day):.0f}, min {min(per_day)}, max {max(per_day)}")

    # --- O4: keep 1105 s and cut the nightly. What run time would 3x need?
    print(f"\n== O4 cut the nightly: 3x within {BUDGET_NOW:.0f} s needs a nightly of {BUDGET_NOW / 3:.0f} s;"
          " live-store layout now 606 s, so 238 s more must go (R-CL909 profile: import_closure 175 s,"
          " spec requirements 101 s, capability light pass ~110 s, all measured on the UNFIXED run)")

    # --- O5: one hang guard (the close's per-test deadline) and no subprocess budget
    return_to_step1(pre)
    print("\n== O5 the subprocess bound becomes the hang guard only (R-CL720: the close's per-test DEADLINE_S 3600 s):"
          f" max pre-fix row {max(r['s'] for r in pre):.0f} s is {max(r['s'] for r in pre) / 3600:.2f} of it")


def tolhurst_bound(n: int, lam: float) -> float:
    """Berndt et al. 2024, equation 1 (Tolhurst's sample form of Cantelli): an upper bound on
    P(T - mean >= lam * Qn) for the next run, given n past runs. Valid for integer n >= 2, lam > 1."""
    k2 = n * lam * lam / (n - 1 + lam * lam)
    return math.floor((n + 1) / (k2 + 1)) / (n + 1)


def tolhurst_budget(sample, p):
    """The smallest budget mean + lam*Qn whose Tolhurst bound is <= p, with Qn^2 = (n+1)/n * Sn^2.
    Sn is the sample sd with n-1 (statistics.stdev); the paper does not say which, so this is stated."""
    n = len(sample)
    m, sd = statistics.mean(sample), statistics.stdev(sample)
    qn = math.sqrt((n + 1) / n) * sd
    lam = 1.0001
    if p < 1.0 / (n + 1):           # the bound's floor is 1/(n+1): a tail rarer than that is unreachable
        return float("nan"), float("nan")
    while tolhurst_bound(n, lam) > p:
        lam += 0.01
    return m + lam * qn, lam


def lag1(xs):
    m = statistics.mean(xs)
    num = sum((a - m) * (b - m) for a, b in zip(xs, xs[1:]))
    den = sum((a - m) ** 2 for a in xs)
    return num / den if den else float("nan")


def return_to_step1(pre):
    """Added 2026-11-20 by R-CL932's return to step 1 (step 2 found O3's method wrong, and O6)."""
    print("\n== RETURN TO STEP 1 (after step 2)")
    seq = [r["s"] - OVERHEAD_S for r in pre]                  # time order
    n = len(seq)
    print(f"  i.i.d. check, lag-1 autocorrelation of the nightly estimates in time order: {lag1(seq):.3f}"
          f" (n {n}; about +-{2 / math.sqrt(n):.3f} is the 2-se band of a white series)")
    by = defaultdict(list)
    for r in pre:
        by[day(r["t"])].append(r["s"] - OVERHEAD_S)
    days = sorted(d for d in by if len(by[d]) >= 3)
    meds = [statistics.median(by[d]) for d in days]
    print(f"  day medians in order (n>=3 days): {[round(x) for x in meds]}")
    print(f"  the day median moved {min(meds):.0f} to {max(meds):.0f} s across {len(days)} days")
    print("  O3 (Tolhurst, Berndt eq. 1), by sample:")
    for label, sample in (("all days", seq),
                          ("11-19 and 11-20", by["2026-11-19"] + by["2026-11-20"]),
                          ("11-14 (one quiet day)", by["2026-11-14"])):
        for p_ in (0.05, 0.01):
            b, lam = tolhurst_budget(sample, p_)
            print(f"    {label}: n {len(sample)}, p {p_}: lam {lam:.2f} -> {b:.0f} s")
    print("  O3 out of sample: fit on each day's rows, score the NEXT day's rows (p = 0.05):")
    for d0, d1 in zip(days, days[1:]):
        if len(by[d0]) >= 5:
            b, _ = tolhurst_budget(by[d0], 0.05)
            if math.isnan(b):
                print(f"    fit {d0} (n {len(by[d0])}) -> unreachable at p 0.05 (needs n >= 20); {d1} not scored")
                continue
            over = sum(1 for x in by[d1] if x > b)
            print(f"    fit {d0} (n {len(by[d0])}) -> {b:.0f} s; {d1}: {over} of {len(by[d1])} over")
    print("  O6 (Berndt's cap, 2x the highest recorded run), out of sample, by the rows BEFORE each day:")
    seen = []
    for d in days:
        if seen:
            cap = 2 * max(seen)
            over = sum(1 for x in by[d] if x > cap)
            print(f"    {d}: cap {cap:.0f} s from {len(seen)} earlier rows; {over} of {len(by[d])} over")
        seen.extend(by[d])
    print("  O6 at the post-fix single runs (R-CL909): 2x 351 = 702 s unlinked; 2x 606 = 1212 s live layout")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
