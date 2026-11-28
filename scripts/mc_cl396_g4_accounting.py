r"""F02 / CL-396: g4's accounting of the held book (pre-registered).

    py -3.14 scripts/mc_cl396_g4_accounting.py                 # every seed, print
    py -3.14 scripts/mc_cl396_g4_accounting.py --out DIR       # also the records
    py -3.14 scripts/mc_cl396_g4_accounting.py --seeds 7 --worlds 40   # quick

Pre-registered in `artifacts/mc_cl396_g4_accounting/preregistration.md`; its
SHA-1 (`prereg_sha1.txt`) was written before any code of the build or this
gate. The gate checks the sha before it runs and refuses on a mismatch.

`judge.g4_correlation_to_book` skipped a held-book member it could form no
pair with: fewer than 60 shared dates, or a flat leg on the overlap. The
member was in `book_size`, in neither count, never named. The build accounts
every member once, names each unmeasured one with its cause, and records the
unmeasured share of the book's WEIGHT and the worst-case interval for the
whole-book mean. Arms D0 (HEAD's code, read from commit a40c895d), D1 (count
only), D2 (the build) and D3 (the contrary, imputing a thin member from its
short overlap's full-sample Pearson) are run on the same worlds.

Deterministic: every world draws from `random.Random` seeded by integers
only (never `hash()` of a string, which Python randomises per process).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import random
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.git_env import scrubbed          # noqa: E402
from adaptive_apex.research import judge as J                  # noqa: E402
from adaptive_apex.research.tail_correlation import tail_correlations  # noqa: E402
from adaptive_apex.stats.alignment import pearson              # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl396_g4_accounting"
PREREG = FOLDER / "preregistration.md"
HEAD_COMMIT = "a40c895d"
SEEDS = (20261026, 7, 396)
WORLDS = 300
N_DAYS = 3000
CRASH_P = 0.05
R24 = {
    "red": ["P-drop: HEAD's skip (D0) breaks I1 on S1, S2 and S3",
            "P-onecause: every no-pair member reported thin_tail breaks I4",
            "P-countshare: the share by COUNT breaks I2 on unequal weights",
            "P-collision: a member named 'candidate' is skipped by D0"],
    "green": ["the twin: S1 with no thin member, D0/D1/D2 agree and I1 holds",
              "I1-I4, I6, I7 under the build on every seed"],
    "same_path": "g4_correlation_to_book over the same worlds; each plant patches one "
                 "helper of the build, or runs HEAD's own function",
    "seeds": {"fixed": [20261026, 7], "fresh": "396, fixed in the pre-registration"},
}


# --------------------------------------------------------------------------
# arms
# --------------------------------------------------------------------------

def head_judge():
    """HEAD's judge module, compiled from commit a40c895d (D0)."""
    src = subprocess.run(["git", "show", f"{HEAD_COMMIT}:adaptive_apex/research/judge.py"],
                         cwd=str(REPO), env=scrubbed(), check=True,
                         capture_output=True).stdout.decode("utf-8")
    mod = types.ModuleType("judge_head_a40c895d")
    mod.__file__ = "judge_head_a40c895d.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def d0_gap(head, cand, book):
    """book_size - measured - unmeasured on HEAD's code, measured by re-forming
    every pair the way HEAD does (the record itself carries no measured count)."""
    rec = head.g4_correlation_to_book(cand, held_book=book)
    measured = 0
    for name, r, _ in book:
        ps = tail_correlations({"candidate": dict(cand), name: dict(r)})
        if ps and not ps[0].unmeasured:
            measured += 1
    return rec.book_size - measured - rec.unmeasured_pairs, rec


def d3_point(cand, book):
    """The contrary arm: a no-pair member imputed from the full-sample Pearson
    on whatever overlap exists (2 or more dates), averaged in at its weight."""
    acc = tot = 0.0
    for name, r, w in book:
        ps = tail_correlations({"candidate": dict(cand), name: dict(r)})
        if ps and not ps[0].unmeasured:
            acc += w * ps[0].correlation
            tot += w
            continue
        if ps:
            continue                                  # a thin TAIL stays out
        shared = sorted(set(cand) & set(r))
        rho = pearson([cand[d] for d in shared], [r[d] for d in shared]) if len(shared) >= 2 else None
        if rho is not None:
            acc += w * rho
            tot += w
    return acc / tot if tot else None


# --------------------------------------------------------------------------
# worlds
# --------------------------------------------------------------------------

def _dates(n):
    base = dt.date(2010, 1, 4).toordinal()
    return [dt.date.fromordinal(base + i).isoformat() for i in range(n)]


def _member(rng, cand_z, crash, rho):
    return [rho * z + math.sqrt(1 - rho * rho) * rng.gauss(0, 1) + k
            for z, k in zip(cand_z, crash)]


def world(seed, scenario, i, thin_p_override=None):
    """One world: candidate, book, and each member's counterfactual series."""
    rng = random.Random(seed * 1_000_003 + scenario * 10_007 + i)
    dates = _dates(N_DAYS)
    crash = [-3.0 if rng.random() < CRASH_P else 0.0 for _ in dates]
    z = [rng.gauss(0, 1) for _ in dates]
    cand = {d: (zz + k) * 0.01 for d, zz, k in zip(dates, z, crash)}
    m = rng.randint(4, 8)
    book, cf, planted = [], {}, {}
    for j in range(m):
        name = f"M{j}"
        rho = rng.uniform(-0.2, 0.9)
        full = {d: v * 0.01 for d, v in zip(dates, _member(rng, z, crash, rho))}
        w = math.exp(rng.gauss(0, 0.75))
        cf[name] = full
        kind = "long"
        if scenario == 3:
            kind = ("calendar", "thin_overlap", "degenerate", "long")[j] if j < 4 else "long"
        else:
            p = 0.3 if scenario == 1 else 0.15 + 0.5 * max(rho, 0.0)
            if thin_p_override is not None:
                p = thin_p_override
            if rng.random() < p:
                kind = "thin_overlap"
        if kind == "long":
            series = full
        elif kind == "thin_overlap":
            k = rng.randint(10, 59)
            start = rng.randint(0, N_DAYS - k)
            series = {d: full[d] for d in dates[start:start + k]}
        elif kind == "degenerate":
            series = {d: 0.0 for d in dates}
        else:                                          # calendar: 4 bars a day
            series = {}
            for d in dates:
                for h in (0, 6, 12, 18):
                    series[f"{d} {h:02d}:00"] = full[d] / 4.0
        planted[name] = kind
        book.append((name, series, w))
    return cand, book, cf, planted


def full_information(cand, book, cf):
    """The weighted mean of every member's raw tail estimate on its 3,000-date
    counterfactual — the reference I5 and the contrary arm are scored against."""
    acc = tot = 0.0
    for name, _, w in book:
        (p,) = tail_correlations({"candidate": cand, name: cf[name]})
        if p.tail_correlation is not None:
            acc += w * p.tail_correlation
            tot += w
    return acc / tot if tot else None


def bounded_reference(cand, book, cf, rec):
    """The value D2's interval claims to bound: measured members at their
    estimates, unmeasured ones at their counterfactual raw tail estimate (0
    where even that is undefined — a flat member; any value in [-1, 1] is)."""
    gone = {u.name for u in rec.unmeasured_members}
    acc = 0.0
    W = sum(w for _, _, w in book)
    for name, r, w in book:
        if name in gone:
            (p,) = tail_correlations({"candidate": cand, name: cf[name]})
            acc += w * (p.tail_correlation if p.tail_correlation is not None else 0.0)
        else:
            (p,) = tail_correlations({"candidate": cand, name: dict(r)})
            acc += w * p.correlation
    return acc / W


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------

def _ranks(x):
    order = sorted(range(len(x)), key=lambda i: (x[i], i))
    r = [0.0] * len(x)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and x[order[j + 1]] == x[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(x, y):
    return pearson(_ranks(x), _ranks(y))


def perm_p(x, y, rng, n=2000):
    obs = spearman(x, y)
    if obs is None:
        return None, None
    y2, hits = list(y), 0
    for _ in range(n):
        rng.shuffle(y2)
        s = spearman(x, y2)
        if s is not None and s >= obs:
            hits += 1
    return obs, (hits + 1) / (n + 1)


def paired_boot(a, b, rng, n=2000):
    """95% interval of RMSE(a) - RMSE(b) over worlds, paired."""
    k = len(a)
    diffs = []
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        ra = math.sqrt(sum(a[i] ** 2 for i in idx) / k)
        rb = math.sqrt(sum(b[i] ** 2 for i in idx) / k)
        diffs.append(ra - rb)
    diffs.sort()
    return diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


# --------------------------------------------------------------------------
# one seed
# --------------------------------------------------------------------------

def run_seed(seed, worlds, head):
    out = {"seed": seed, "worlds_per_scenario": worlds}
    inv = {}
    # I1 / I2 / I3 / D0's gap, per scenario
    for sc in (1, 2, 3):
        i1_fail = i2_fail = i3_fail = d0_broke = 0
        err0, err3, shares, abs_err = [], [], [], []
        cause_ok = cause_n = 0
        for i in range(worlds):
            cand, book, cf, planted = world(seed, sc, i)
            rec = J.g4_correlation_to_book(cand, held_book=book)
            if rec.measured_pairs + rec.unmeasured_pairs != rec.book_size or \
                    len(rec.unmeasured_members) != rec.unmeasured_pairs:
                i1_fail += 1
            lo, hi = rec.correlation_bounds
            ref = bounded_reference(cand, book, cf, rec)
            if not (lo - 1e-12 <= ref <= hi + 1e-12):
                i2_fail += 1
            gap, rec0 = d0_gap(head, cand, book)
            if gap != 0:
                d0_broke += 1
            if rec0.correlation_to_book is not None and (
                    rec.correlation_to_book is None
                    or abs(rec.correlation_to_book - rec0.correlation_to_book) > 1e-12):
                i3_fail += 1
            if sc == 3:
                causes = {u.name: u.cause for u in rec.unmeasured_members}
                for name, kind in planted.items():
                    if kind != "long":
                        cause_n += 1
                        cause_ok += causes.get(name) == kind
            fi = full_information(cand, book, cf)
            if sc in (1, 2) and fi is not None and rec.correlation_to_book is not None:
                p3 = d3_point(cand, book)
                err0.append(rec.correlation_to_book - fi)
                err3.append((p3 if p3 is not None else rec.correlation_to_book) - fi)
                shares.append(rec.unmeasured_weight_share)
                abs_err.append(abs(rec.correlation_to_book - fi))
        row = {"I1_failures": i1_fail, "I2_failures": i2_fail, "I3_failures": i3_fail,
               "D0_worlds_with_gap": d0_broke}
        if sc == 3:
            row["I4_causes_correct"] = [cause_ok, cause_n]
        if sc in (1, 2):
            rng = random.Random(seed * 31 + sc)
            r0 = math.sqrt(sum(e * e for e in err0) / len(err0))
            r3 = math.sqrt(sum(e * e for e in err3) / len(err3))
            lo_b, hi_b = paired_boot(err3, err0, rng)
            row["contrary"] = {"rmse_D0_point": round(r0, 6), "rmse_D3_point": round(r3, 6),
                               "D3_minus_D0_95ci": [round(lo_b, 6), round(hi_b, 6)],
                               "material": (lo_b > 0 or hi_b < 0) and abs(r3 - r0) >= 0.02,
                               "worlds": len(err0)}
            if sc == 2:
                rho_s, p = perm_p(shares, abs_err, random.Random(seed * 37))
                row["I5"] = {"spearman_share_vs_abs_error": round(rho_s, 6) if rho_s is not None else None,
                             "perm_p_one_sided": round(p, 6) if p is not None else None,
                             "holds": rho_s is not None and rho_s > 0 and p < 0.01}
        out[f"S{sc}"] = row
    inv["I1"] = all(out[f"S{s}"]["I1_failures"] == 0 for s in (1, 2, 3))
    inv["I2"] = all(out[f"S{s}"]["I2_failures"] == 0 for s in (1, 2, 3))
    inv["I3"] = all(out[f"S{s}"]["I3_failures"] == 0 for s in (1, 2, 3))
    c = out["S3"]["I4_causes_correct"]
    inv["I4"] = c[0] == c[1] and c[1] > 0
    out["invariants"] = inv

    # plants
    plants = {}
    plants["P-drop"] = all(out[f"S{s}"]["D0_worlds_with_gap"] > 0 for s in (1, 2, 3))
    orig_cause, orig_bounds = J._no_pair_cause, J._share_and_bounds
    try:
        J._no_pair_cause = lambda c, r: ("thin_tail", len(set(c) & set(r)))
        bad = 0
        for i in range(min(worlds, 30)):
            cand, book, cf, planted = world(seed, 3, i)
            rec = J.g4_correlation_to_book(cand, held_book=book)
            causes = {u.name: u.cause for u in rec.unmeasured_members}
            bad += any(causes.get(n) != k for n, k in planted.items() if k != "long")
        plants["P-onecause"] = bad > 0
    finally:
        J._no_pair_cause = orig_cause
    try:
        bad = 0
        for i in range(min(worlds, 60)):
            cand, book, cf, planted = world(seed, 1, i)
            n_all = len(book)

            def by_count(acc, missing, book_w, n_all=n_all):
                share = len(missing) / n_all
                return share, ((acc - share * book_w) / book_w,
                               (acc + share * book_w) / book_w)
            J._share_and_bounds = by_count
            rec = J.g4_correlation_to_book(cand, held_book=book)
            J._share_and_bounds = orig_bounds
            lo, hi = rec.correlation_bounds
            ref = bounded_reference(cand, book, cf, rec)
            # the plant is caught where the reference falls outside, or where the
            # recorded share differs from the true weight share
            true_share = sum(u.weight for u in rec.unmeasured_members) / sum(w for *_, w in book)
            bad += (not (lo - 1e-12 <= ref <= hi + 1e-12)) or abs(rec.unmeasured_weight_share - true_share) > 1e-9
        plants["P-countshare"] = bad > 0
    finally:
        J._share_and_bounds = orig_bounds
    cand, book, cf, _ = world(seed, 1, 0, thin_p_override=0.0)
    coll = [("candidate", book[0][1], book[0][2])] + book[1:]
    g0, _r0 = d0_gap(head, cand, coll)
    r2 = J.g4_correlation_to_book(cand, held_book=coll)
    # D0 forms no pair for the collided member, so it is in neither count;
    # the build measures it like any other long member
    plants["P-collision"] = g0 > 0 and r2.measured_pairs == r2.book_size
    out["plants_red"] = plants

    # twin: no thin member — D0, D1, D2 agree, I1 holds on all three
    twin_ok = True
    for i in range(min(worlds, 40)):
        cand, book, cf, _ = world(seed, 1, i, thin_p_override=0.0)
        rec = J.g4_correlation_to_book(cand, held_book=book)
        gap, rec0 = d0_gap(head, cand, book)
        d1_unmeasured = rec.unmeasured_pairs              # D1 = the build's count, no cause
        twin_ok &= (gap == 0 and rec.measured_pairs + d1_unmeasured == rec.book_size
                    and rec0.unmeasured_pairs == d1_unmeasured
                    and abs((rec0.correlation_to_book or 0) - (rec.correlation_to_book or 0)) < 1e-12)
    out["twin_green"] = twin_ok
    return out


def live_leg():
    """I6: read-only, on the live held book and a real cached intraday series."""
    from adaptive_apex.research import held_book as hb
    from adaptive_apex.runtime.durable_replace import read_shared_text
    book, _ = hb.load_held_book(REPO)
    if not book:
        return {"state": "SKIPPED", "reason": "the live held book is empty"}
    path = REPO / "data" / "cache" / "005930_KO_1h.csv"
    lines = read_shared_text(str(path)).splitlines()[1:]
    rows = [(l.split(",")[0], float(l.split(",")[1])) for l in lines if l.strip()]
    cand = {d1: c1 / c0 - 1.0 for (_, c0), (d1, c1) in zip(rows[-801:-1], rows[-800:])}
    rec = J.g4_correlation_to_book(cand, held_book=book)
    # 2026-10-27, F02 / CL-409 (prod-49): an intraday candidate handed no
    # member clocks now reads `clock` (it is folded onto each member's days
    # and held without a clock); before CL-409 it read `calendar`. This leg
    # pins CL-396's accounting, which is the same under either cause.
    intraday_ok = (rec.measured_pairs == 0 and rec.unmeasured_pairs == rec.book_size
                   and all(u.cause in ("calendar", "clock") for u in rec.unmeasured_members)
                   and abs(rec.unmeasured_weight_share - 1.0) < 1e-12)
    loo = {}
    for sid, rets, _ in book:
        others = [(n, r, w) for n, r, w in book if n != sid]
        if not others or sum(w for *_, w in others) <= 0:
            continue
        r = J.g4_correlation_to_book(rets, held_book=others)
        loo[sid] = {"book_size": r.book_size, "measured": r.measured_pairs,
                    "unmeasured": [[u.name, u.cause] for u in r.unmeasured_members],
                    "share": round(r.unmeasured_weight_share, 6)}
    loo_ok = all(v["measured"] + len(v["unmeasured"]) == v["book_size"] for v in loo.values())
    return {"state": "RAN", "members": len(book),
            "intraday": {"series": "005930_KO_1h.csv (last 800 bars)",
                         "book_size": rec.book_size, "unmeasured": rec.unmeasured_pairs,
                         "causes": sorted({u.cause for u in rec.unmeasured_members}),
                         "share": rec.unmeasured_weight_share, "holds": intraday_ok},
            "leave_one_out": loo, "holds": intraday_ok and loo_ok}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    # Line endings normalised: the sha was declared on the LF bytes as written,
    # and a checkout, worktree or release export may write CRLF (autocrlf).
    # Hashing raw bytes refused the gate in a clean HEAD worktree (2026-10-26).
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    head = head_judge()
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results, verdicts = {}, []
    for s in seeds:
        r1 = run_seed(s, a.worlds, head)
        r2 = run_seed(s, a.worlds, head)                    # I7: the same seed, again
        r1["I7_deterministic"] = json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
        results[s] = r1
        ok = (all(r1["invariants"].values()) and all(r1["plants_red"].values())
              and r1["twin_green"] and r1["I7_deterministic"])
        verdicts.append(ok)
        print(f"seed {s}: invariants {r1['invariants']} plants {r1['plants_red']} "
              f"twin {r1['twin_green']} I7 {r1['I7_deterministic']}")
        print(f"   S2 I5 {r1['S2']['I5']}  contrary S1 {r1['S1']['contrary']}  S2 {r1['S2']['contrary']}")
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
    live_ok = live.get("holds", False) if live["state"] == "RAN" else a.no_live
    n_plants = sum(len(r["plants_red"]) for r in results.values())
    n_red = sum(sum(r["plants_red"].values()) for r in results.values())
    verdict = "GREEN" if all(verdicts) and live_ok else "RED"
    print(f"live leg: {json.dumps(live)[:600]}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s); {n_plants} plants RAN, {n_red} RED; "
          f"live leg {live['state']}; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in results.items():
            rec = {"prereg_sha1": sha, "head_commit": HEAD_COMMIT, "result": r,
                   "live_leg": live, "verdict": verdict}
            write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
