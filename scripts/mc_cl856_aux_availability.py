"""CL-856 / R-CL856-1 gate: the declared availability lag K of a PUBLISHED aux series (hash-rate).

Pre-registration: research/R-CL856-aux-availability-four-steps.md section 4 (commit 6cef2510),
written before this file existed. Nothing here changes a bar, a subset or a statistic.

    py -3.14 scripts/mc_cl856_aux_availability.py [--seed N] [--live ROOT] > research/R-CL856-1-gate/run_<sha>.json

Reads the live stores (bg_run.log, data/aux/onchain_series.csv, the BTC daily cache) and git
(b0bfc7f's frozen artifact); writes nothing but stdout. Deterministic for a given seed (S8: no
clock is read; the fresh seed is passed in).

RUN-2 FORM (pre-registration: the same note, section 6, commit 35f2b871, written before this form):

    py -3.14 scripts/mc_cl856_aux_availability.py --after-commit 41411a52 --seed N > research/R-CL856-1-gate/run2_<sha>.json

Only sightings logged strictly after that commit's committer time (read from git, UTC) count, so
run 1's 45 are out. Below the statistic's floor on the near-midnight subset it prints NOT YET with
the count and is not a run. The fresh seed must differ from both fixed seeds, or the gate refuses
(run 1's fault, CL-1004). B2 is section 6's: O0's near-midnight violation share ABOVE 0.50. ADOPT R
iff plants, B1 and B2 hold and K <= run 1's K (8, research/R-CL856-1-gate/run_ceadecff.json) + 2.
Without --after-commit the gate is run 1's form, unchanged.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.execution_delay import quantile_upper_bound  # noqa: E402
from adaptive_apex.runtime.publication_lag import min_observations  # noqa: E402

R24 = {
    "red": ["P1: 40 synthetic sightings at k = 3: K must read >= 3, R 0 violations, O0 40 of 40 violations",
            "B2 on the real store: O0 (read D at D's close) must violate on >= 90% of near-midnight sightings",
            "B2, run 2 (section 6, 35f2b871): O0 must violate on MORE THAN 50% of NEW near-midnight sightings"],
    "green": ["P1 twin: the same 40 sightings at k = 0: K reads 0 and O0 has no violation"],
    "negative": "P2: 10 sightings, below the statistic's floor: UNMEASURED and K = their maximum, never zero",
    "same_path": "plants and the live sightings go through the same `k_of`, `declared_k` and `violations`",
    "seeds": {"fixed": [856, 20261130], "fresh": "the run day, as --seed"},
}

Q, CONF = 0.90, 0.95
LIVE_FROM = dt.date(2026, 10, 19)
FROZEN_COMMIT = "b0bfc7f"
NEAR_HOUR = 6                      # aux_feeds.RETRY_AFTER_S / 3600, chosen a priori in section 3.3
B1_MAX, B2_MIN = 0.10, 0.90
B2_RUN2_ABOVE = 0.50               # section 6: the premise's own line, chosen a priori
RUN1_K, K_DRIFT = 8, 2             # run 1's K (run_ceadecff.json); section 6's one bootstrap step
PREREG_RUN1, PREREG_RUN2 = "6cef2510", "35f2b871"
BOOT = 1000
LINE = re.compile(r"feeds last hash-rate (\d{4}-\d\d-\d\d)")


def frozen_newest() -> str:
    text = subprocess.run(["git", "-C", str(REPO), "show", f"{FROZEN_COMMIT}:artifacts/onchain_series_raw.csv"],
                          capture_output=True, text=True, check=True).stdout
    last = ""
    for row in csv.reader(text.splitlines()[1:]):
        if len(row) > 1 and row[1]:
            last = row[0]
    return last


def read_sightings(live: Path):
    out = []
    with open(live / "data/loop_state/bg_run.log", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE.search(line)
            if m:
                out.append((dt.datetime.fromisoformat(line[:23]), dt.date.fromisoformat(m.group(1))))
    return out


def k_of(t: dt.datetime, n: dt.date) -> int:
    return ((t.date() - dt.timedelta(days=1)) - n).days


def declared_k(ks):
    """(K, state) for one subset: the 0.90-quantile 95% upper bound, or UNMEASURED and the maximum."""
    if not ks:
        return None, "EMPTY"
    if len(ks) < min_observations(Q, CONF):
        return max(ks), "UNMEASURED"
    return int(quantile_upper_bound(ks, Q, CONF)), "MEASURED"


def violations(ks, lag):
    """Reads at D* - lag whose date is after N, i.e. lag < k."""
    return sum(1 for k in ks if lag < k)


def plants():
    floor = min_observations(Q, CONF)
    p1 = [3] * 40
    k1, s1 = declared_k(p1)
    tw = [0] * 40
    kt, st = declared_k(tw)
    p2 = [0, 1, 1, 2, 0, 5, 1, 0, 3, 1]
    k2, s2 = declared_k(p2)
    res = {
        "floor": floor,
        "P1_red": {"K": k1, "state": s1, "R_violations": violations(p1, k1), "O0_violations": violations(p1, 0),
                   "holds": k1 >= 3 and violations(p1, k1) == 0 and violations(p1, 0) == 40},
        "P1_twin": {"K": kt, "state": st, "O0_violations": violations(tw, 0),
                    "holds": kt == 0 and violations(tw, 0) == 0},
        "P2": {"K": k2, "state": s2, "holds": s2 == "UNMEASURED" and k2 == max(p2)},
    }
    res["all_hold"] = all(v["holds"] for v in res.values() if isinstance(v, dict))
    return res


def m2_at(live: Path, K: int):
    import scripts.run_specifications as rs

    hr = {}
    with open(live / "data/aux/onchain_series.csv", encoding="utf-8") as fh:
        r = csv.reader(fh)
        h = next(r)
        i = h.index("hash-rate")
        for row in r:
            if len(row) > i and row[i]:
                hr[row[0]] = float(row[i])
    s = []
    with open(live / "data/cache/BTC-USD_CC_daily.csv", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            try:
                s.append((row[0][:10], float(row[1])))
            except (ValueError, IndexError):
                pass

    def run(series, n):
        rs._AUX.clear()
        rs._AUX["hash-rate"] = series
        rs._AUX_STAMP = ()
        pos, out = 0, []
        for j in range(len(s)):
            pos = rs.r_aux_trend(s, j, {"series": "hash-rate", "N": n}, pos)
            out.append(pos)
        return out

    def held(p):
        return sum(math.log(s[j][1] / s[j - 1][1]) for j in range(1, len(s)) if p[j - 1])

    lagged = {(dt.date.fromisoformat(d) + dt.timedelta(days=K)).isoformat(): v for d, v in hr.items()}
    out = {}
    for n in (63, 126, 252):
        a, b = run(hr, n), run(lagged, n)
        out[str(n)] = {"bars": len(s), "moved": sum(1 for x, y in zip(a, b) if bool(x) != bool(y)),
                       "held_logret_as_built": round(held(a), 4), "held_logret_at_K": round(held(b), 4)}
    return out


def commit_time(sha: str) -> dt.datetime:
    """The commit's committer time, naive UTC, read from git (the sightings' clock is UTC, 'Z')."""
    iso = subprocess.run(["git", "-C", str(REPO), "show", "-s", "--format=%cI", sha],
                         capture_output=True, text=True, check=True).stdout.strip()
    return dt.datetime.fromisoformat(iso).astimezone(dt.timezone.utc).replace(tzinfo=None)


def run2_verdict(plants_hold: bool, b1: bool, b2: bool, K: int) -> str:
    """Section 6's rule, in its order."""
    if not plants_hold:
        return "VOID"
    if not b2:
        return "NO ASK: B2 (run 2) failed, the premise did not reproduce out of sample"
    if not b1:
        return "NOT ADOPTED: B1 failed"
    if K > RUN1_K + K_DRIFT:
        return f"NOT ADOPTED: K {K} > run 1's K {RUN1_K} + {K_DRIFT}, the lag drifts"
    return "ADOPT R"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="the fresh seed (the run day)")
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--after-commit", default=None,
                    help="run 2: count only sightings logged strictly after this commit (section 6)")
    a = ap.parse_args(argv)
    run2 = a.after_commit is not None
    if run2 and a.seed in R24["seeds"]["fixed"]:
        print(f"REFUSED: fresh seed {a.seed} equals a fixed seed {R24['seeds']['fixed']}; "
              "it would collapse into it (section 6, CL-1004)", file=sys.stderr)
        return 2
    live = Path(a.live)
    pl = plants()
    frozen = frozen_newest()
    allrows = read_sightings(live)
    rows = [(t, n) for t, n in allrows if t.date() >= LIVE_FROM and n.isoformat() != frozen]
    after = None
    if run2:
        after = commit_time(a.after_commit)
        rows = [(t, n) for t, n in rows if t > after]
    ks = [k_of(t, n) for t, n in rows]
    near = [k_of(t, n) for t, n in rows if t.hour < NEAR_HOUR]
    if run2 and len(near) < min_observations(Q, CONF):
        print(json.dumps({
            "gate": "mc_cl856_aux_availability", "form": "run 2", "prereg": PREREG_RUN2,
            "after_commit": a.after_commit, "after_time_utc": after.isoformat(),
            "sightings": {"logged": len(allrows), "new": len(rows), "near_midnight": len(near)},
            "floor": min_observations(Q, CONF),
            "verdict": f"NOT YET: {len(near)} of {min_observations(Q, CONF)} new near-midnight sightings; not a run",
        }, indent=1))
        return 0
    k_all, s_all = declared_k(ks)
    k_near, s_near = declared_k(near)
    K = max(x for x in (k_all, k_near) if x is not None)
    opts = {"O0": 0, "O1": 1, "R": K}
    share = {o: {"all": violations(ks, lag) / len(ks), "near": violations(near, lag) / len(near) if near else None}
             for o, lag in opts.items()}
    b1 = share["R"]["all"] <= B1_MAX and share["R"]["near"] is not None and share["R"]["near"] <= B1_MAX
    if run2:
        b2 = share["O0"]["near"] is not None and share["O0"]["near"] > B2_RUN2_ABOVE
    else:
        b2 = share["O0"]["near"] is not None and share["O0"]["near"] >= B2_MIN
    boot = {}
    for seed in R24["seeds"]["fixed"] + [a.seed]:
        rng = random.Random(seed)
        same = 0
        for _ in range(BOOT):
            ra = [rng.choice(ks) for _ in ks]
            rn = [rng.choice(near) for _ in near] if near else []
            kk = max(x for x in (declared_k(ra)[0], declared_k(rn)[0]) if x is not None)
            same += kk == K
        boot[str(seed)] = same / BOOT
    if run2:
        verdict = run2_verdict(pl["all_hold"], b1, b2, K)
    else:
        verdict = ("VOID" if not pl["all_hold"] else
                   "NO ASK: B2 failed, the defect did not reproduce" if not b2 else
                   "NOT ADOPTED: B1 failed" if not b1 else "ADOPT R")
    rec = {
        "gate": "mc_cl856_aux_availability", "prereg": PREREG_RUN2 if run2 else PREREG_RUN1,
        "form": "run 2" if run2 else "run 1", "seed_fresh": a.seed,
        "after_commit": a.after_commit, "after_time_utc": after.isoformat() if after else None,
        "run1_K": RUN1_K if run2 else None,
        "plants": pl, "frozen_newest_excluded": frozen,
        "sightings": {"logged": len(allrows), "live": len(rows), "near_midnight": len(near),
                      "first": rows[0][0].isoformat() if rows else None,
                      "last": rows[-1][0].isoformat() if rows else None},
        "k_all": sorted(ks), "k_near": sorted(near),
        "K_all": [k_all, s_all], "K_near": [k_near, s_near], "K": K,
        "violation_share": share, "B1": b1, "B2": b2,
        "bootstrap_same_K": boot, "m2_at_K": m2_at(live, K), "verdict": verdict,
    }
    print(json.dumps(rec, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
