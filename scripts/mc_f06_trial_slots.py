"""F06 TRIAL-REGISTRY-BLANK-SLOTS — the break test and decision gate (CL-55, CL-78, CL-200).

THE DEFECT. `Trial.regime_label` and `Trial.cluster_id` were carried on every row of
`data/trials/kc4_pool.jsonl` and filled on none (168,075 rows, 2026-10-09), and the judge
dropped the clustering method R-CL-18 requires logged (0 of 5,463 judged rows).

WHAT THIS GATE DECIDES, AND HOW.

  REAL  The regime composition of the judge's REAL development windows: the hub's own
        `filtered_labels` and `boundary_for_dated` over the cached series of the most-judged
        cells. DERIVED FROM DATA — this is the measurement the label's design rests on.
  D1    WHICH regime label. A null world calibrated to REAL's run length and shares; K
        trials, each a no-edge strategy over a window; a reader claims "edge in regime R"
        from the best R-slice among the slices it examined, deflated (Bonferroni) by the
        number of trials the registry says looked at R. Three label semantics are
        compared — the state in force on the window's last bar (AS-OF), the window's
        majority state (DOMINANT), and the window's composition (COMPOSITION, the build).
        Only a semantic that counts every slice examined holds the family-wise error at
        or below its nominal level; the others are the uncounted-trials error.
  C     The cluster id. Planted latent-cluster grids through the REAL `cluster_trials`;
        `assign_cluster_ids` must give every member one id, its distinct ids must equal
        the partition's `effective_trials`, and two runs must write identical ids.
  J     The regime join's refusals and round trip, through the REAL `join_regime_label`.
  READER  (CL-766) D1's reader's OWN size, apart from any label's count: every slice p-value the
        reader produced in D1, against an exact binomial bound at `READER_LEVELS`. D1's FWER reads
        the reader's size and the label's count together; this leg reads the reader alone, on tens
        of thousands of slices per seed where FWER has 300 worlds, so an oversized reader is named
        as the reader and never read as a label's undercount.

PLANTS (each must go RED, i.e. be caught):
  P1  AS-OF labels in D1 — family-wise error above nominal.
  P2  a "one family = one cluster" writer — distinct ids differ from effective_trials.
  P3  a cluster id at REGISTRATION — `register` refuses it.
  P4  the clustering method logged as REQUESTED on a nominal fallback — differs from
      `cluster_method` (CL-200).
  P5  a hindsight-marked label — `join_regime_label` refuses it.
  P7  (CL-766) the naive pooled member-day reader in a world whose members share a date
      factor — the READER leg must name it oversized.
TWINS (each must stay quiet): COMPOSITION in D1 at or below nominal; the real ONC writer; D1's
own reader on the READER leg; the per-date reader on P7's world (same draws).

Run:  py -3.14 scripts/mc_f06_trial_slots.py [--seeds 7 11] [--run-on YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import os
import random
import statistics as st
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import trial_registry as tr                     # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated                 # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials           # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels           # noqa: E402

R24 = {
    "red": ["AS-OF labels: family-wise error above nominal in the calibrated null world (P1)",
            "a one-family-one-cluster writer: distinct ids differ from effective_trials (P2)",
            "a cluster id at registration: register refuses (P3)",
            "the requested method logged on a nominal fallback (P4)",
            "a hindsight-marked label: join_regime_label refuses (P5)",
            "the REAL loop with the variants' cluster dropped at resolution (P6)",
            "the naive pooled member-day reader with a shared date factor: READER leg oversized (P7)"],
    "green": ["COMPOSITION labels: family-wise error at or below nominal on the same worlds (D1)",
              "the real ONC partition through assign_cluster_ids: exact and deterministic (C)",
              "the REAL loop vs HEAD on the L13 seeded estate: only the intended fields move, "
              "and every slot is filled and consistent (E)",
              "D1's own reader on the READER leg, and the per-date reader on P7's world (READER)"],
    "same_path": ("D1's plant and twin read the SAME simulated trials and the same reader; they "
                  "differ only in which label semantic sets the count. C's plant and twin take "
                  "the same real cluster_trials partition and differ only in the writer"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

#: Fewest bars before a regime slice counts as examined. R1 — primary source:
#: `adaptive_apex/research/regime_performance.py` MIN_SLICE_ROWS (30).
MIN_SLICE = 30
#: Nominal family-wise level. R1 — chosen a priori, the conventional 5%.
ALPHA = 0.05
#: REAL leg: cells read (most-judged first) and the bar cap per series. R1 — chosen a
#: priori for runtime; the cap SHORTENS windows, so it can only understate how many
#: regimes a window holds — the conservative direction for this measurement.
REAL_CELLS, REAL_CAP = 40, 40000
#: D1: trials per world, window length, worlds per seed. R1 — chosen a priori; the
#: window (500 bars) is far SHORTER than any real development window measured (REAL),
#: so it is the case most favourable to a one-state label.
D1_TRIALS, D1_WINDOW, D1_SERIES, D1_WORLDS = 60, 500, 6000, 300
#: C: planted grids. R1 — chosen a priori around the judge's real grids (2-18 variants).
#: C_BARS must put at least `tail_correlation.MIN_TAIL_OBSERVATIONS` (60) bars in the
#: lower tail at `LOWER_TAIL_QUANTILE` (0.10), so at least 600. THIS GATE'S OWN DEFECT,
#: KEPT AS A NOTE: the first version used 500 bars, every pair read UNMEASURED (50 tail
#: bars), the clusterer correctly fell back to the nominal count, and recovery read an
#: adjusted Rand index of exactly 0.0 — a world below the ruled minimum, not a fault in
#: ONC. 1,000 bars is still far below every real development window measured (REAL).
C_GRID, C_BARS, C_WORLDS = 12, 1000, 24
#: READER leg (CL-766). The levels a slice p-value is read at, and the gate's own false-RED
#: budget per reading, split evenly over the levels (one-sided exact binomial upper tail).
#: R1 — chosen a priori: 0.05 and 0.01 are the conventional levels, 0.001 the deepest at which
#: one seed's ~47,000 D1 slices still expect ~47 rejections (the Bonferroni level D1 applies,
#: ~2e-4, would expect ~9 and has little power, stated as the leg's limit); 0.001 overall keeps
#: an exactly sized reader's false RED to at most one reading in a thousand.
READER_LEVELS, READER_GATE = (0.05, 0.01, 0.001), 0.001
#: P7's world: slices, dates per slice, members, the shared date factor's weight. R1 — chosen a
#: priori to match CL-758's basket world (M = 8; rho 0.5 is its middle case); 60 dates x 8
#: members = 480 member-days per slice, above MIN_SLICE either way it is read.
P7_SLICES, P7_DATES, P7_MEMBERS, P7_RHO = 1500, 60, 8, 0.5


def _cache_path(sym: str, iv: str) -> Path:
    return REPO / "data" / "cache" / f"{sym.replace('.', '_')}_{ {'1d': 'daily'}.get(iv, iv)}.csv"


def real_windows() -> dict:
    """REAL: composition of the judge's development windows, on its own labeller."""
    cells = collections.Counter()
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        p = REPO / "data" / "loop_state" / f
        if p.exists():
            for line in p.open(encoding="utf-8"):
                if line.strip():
                    r = json.loads(line)
                    cells[(r["instrument"], r.get("interval", "1d"))] += 1
    out = []
    for (sym, iv), _n in sorted(cells.items(), key=lambda x: (-x[1], x[0]))[:REAL_CELLS]:
        p = _cache_path(sym, iv)
        if not p.exists():
            continue
        rows = [(d, float(v)) for d, v in csv.reader(p.open()) if d != "date" and v]
        rows = rows[-REAL_CAP:]
        lab = filtered_labels([{"ts": d, "close": v} for d, v in rows])
        dates = [d for d, _ in rows if d in lab]
        if len(dates) < 2 * MIN_SLICE:
            continue
        dev = dates[:boundary_for_dated([(d, 0.0) for d in dates]).index]
        comp = tr.parse_regime_label(tr.join_regime_label(lab, dev))
        runs = sum(1 for a, b in zip(dev, dev[1:]) if lab[a][0] != lab[b][0]) + 1
        out.append({"cell": f"{sym} {iv}", "dev_bars": len(dev), "asof": lab[dev[-1]][0],
                    "composition": comp, "mean_run": len(dev) / runs})
    if not out:
        return {"cells": 0}
    shares = collections.defaultdict(list)
    for o in out:
        for s, n in o["composition"].items():
            shares[s].append(n / o["dev_bars"])
    return {
        "cells": len(out),
        "all_three_states_ge_min_slice": sum(
            1 for o in out if sum(n >= MIN_SLICE for n in o["composition"].values()) >= 3),
        "asof_share_median": st.median(o["composition"][o["asof"]] / o["dev_bars"] for o in out),
        "asof_share_min": min(o["composition"][o["asof"]] / o["dev_bars"] for o in out),
        "mean_run_bars_median": st.median(o["mean_run"] for o in out),
        "dev_bars_median": st.median(o["dev_bars"] for o in out),
        "state_share_mean": {s: sum(v) / len(out) for s, v in sorted(shares.items())},
        "examples": [{k: o[k] for k in ("cell", "dev_bars", "asof")} for o in out[:5]],
    }


def _regime_path(rng: random.Random, n: int, shares: dict, mean_run: float) -> list:
    """A persistent regime chain: run lengths geometric at `mean_run`, states drawn at
    the measured shares (a semi-Markov path — enough for counting, which is all D1 uses)."""
    states, weights = list(shares), [shares[s] for s in shares]
    out = []
    while len(out) < n:
        s = rng.choices(states, weights)[0]
        run = 1 + int(rng.expovariate(1.0 / max(mean_run - 1, 1e-9)))
        out.extend([s] * run)
    return out[:n]


def _t_stat(xs) -> float:
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m / math.sqrt(v / n) if v > 0 else 0.0


def _p_one_sided(t: float, n: int) -> float:
    """Exact Student-t upper-tail p-value on n-1 degrees of freedom.

    THIS GATE'S OWN DEFECT, KEPT AS A NOTE: the first reader compared t-statistics to a
    NORMAL quantile. At the Bonferroni level here (~3e-4) a 30-bar slice's t(29) tail is
    about three times the normal's (P(t29 > 3.45) = 0.00087 against 0.00028), so the
    COMPOSITION twin read 0.067-0.083 against a 5% nominal — the small-N-per-cell error
    in the READER, not a miscount. The reader must be honest for the count to be tested."""
    from scipy.stats import t as student_t
    return float(student_t.sf(t, n - 1))


def reader_size(pvalues, levels=None, gate: float = None) -> dict:
    """READER leg (CL-766): does a reader reject at its nominal rate, read on its own p-values?

    Under a null world an exactly sized reader's p-values satisfy P(p <= a) <= a at every level a.
    At each level the share rejected is held to an exact one-sided binomial bound: the leg fails
    when P(Binomial(n, a) >= k) falls below the gate's budget split over the levels. An EMPTY
    reading fails: no p-values is no measurement of size, never a measurement of zero."""
    from scipy.stats import binom
    levels = READER_LEVELS if levels is None else tuple(levels)
    gate = READER_GATE if gate is None else gate
    ps = list(pvalues)
    n = len(ps)
    out = {"n": n, "gate": gate, "levels": {}}
    if n == 0:
        out["ok"] = False
        return out
    ok = True
    for a in levels:
        k = sum(1 for p in ps if p <= a)
        tail = float(binom.sf(k - 1, n, a))
        hold = tail >= gate / len(levels)
        ok = ok and hold
        out["levels"][str(a)] = {"rejected": k, "share": k / n, "tail_p": tail, "holds": hold}
    out["ok"] = ok
    return out


def reader_size_plant(seed: int) -> dict:
    """P7 (CL-766): two readers on ONE world whose members share a date factor.

    Each slice is P7_DATES dates x P7_MEMBERS members of a no-edge position (one sign per date,
    shared by every member, as in CL-758's basket world). The naive reader pools member-days as if
    independent (exact in CL-758's no-dependence world); the per-date reader sums each date's
    members first (the Fama-MacBeth form `mc_cl758_dependence` uses). Same draws for both. The
    world asserts its own precondition, a mean pairwise member correlation above rho / 2; without
    it the plant could not be constructed, and the check says so rather than reading a verdict."""
    import numpy as np
    ng = np.random.default_rng(seed * 1000 + 766)
    naive, per_date, corr = [], [], []
    for j in range(P7_SLICES):
        f = ng.standard_normal(P7_DATES)
        e = ng.standard_normal((P7_MEMBERS, P7_DATES))
        x = math.sqrt(P7_RHO) * f[None, :] + math.sqrt(1 - P7_RHO) * e
        x = x * np.where(ng.random(P7_DATES) < 0.5, 1.0, -1.0)[None, :]
        pooled = x.ravel().tolist()
        naive.append(_p_one_sided(_t_stat(pooled), len(pooled)))
        y = x.sum(0).tolist()
        per_date.append(_p_one_sided(_t_stat(y), len(y)))
        if j < 50:
            c = np.corrcoef(x)
            corr.append(float(c[np.triu_indices(P7_MEMBERS, 1)].mean()))
    mean_corr = sum(corr) / len(corr)
    return {"seed": seed, "rho": P7_RHO, "mean_pair_corr": mean_corr,
            "world_has_dependence": mean_corr > P7_RHO / 2,
            "naive": reader_size(naive), "per_date": reader_size(per_date)}


def d1_label_semantics(seed: int, shares: dict, mean_run: float) -> dict:
    """FWER of a per-regime best-slice claim, under each label semantic's count, and the READER
    leg (CL-766): the size of the reader itself, on every slice p-value it produced here."""
    rng = random.Random(seed)
    vol = {s: (0.6 if s.startswith("LOW") else 1.5) for s in shares}
    hits = {"AS-OF": 0, "DOMINANT": 0, "COMPOSITION": 0}
    undercount = {"AS-OF": [], "DOMINANT": []}
    every_p = []
    for _w in range(D1_WORLDS):
        path = _regime_path(rng, D1_SERIES, shares, mean_run)
        mkt = [rng.gauss(0.0, vol[s]) for s in path]
        slices = collections.defaultdict(list)     # regime -> [p-value of each examined slice]
        counts = {k: collections.Counter() for k in hits}
        for _k in range(D1_TRIALS):
            end = rng.randrange(D1_WINDOW, D1_SERIES)
            idx = range(end - D1_WINDOW, end)
            pos, on = [], rng.random() < 0.5
            for _i in idx:                         # a persistent on/off rule, no edge
                if rng.random() < 0.05:
                    on = not on
                pos.append(1.0 if on else -1.0)
            labels = {str(i): (path[i], "FILTERED") for i in idx}
            label = tr.join_regime_label(labels, [str(i) for i in idx])
            comp = tr.parse_regime_label(label)
            for s in tr.regimes_examined(label, minimum_bars=MIN_SLICE):
                sl = [p * mkt[i] for p, i in zip(pos, idx) if path[i] == s]
                slices[s].append(_p_one_sided(_t_stat(sl), len(sl)))
                counts["COMPOSITION"][s] += 1
            counts["AS-OF"][path[end - 1]] += 1
            counts["DOMINANT"][max(comp, key=lambda k: (comp[k], k))] += 1
        for ps in slices.values():
            every_p.extend(ps)
        for sem in hits:
            claimed = False
            for s, ps in slices.items():
                m = max(counts[sem][s], 1)
                if min(ps) <= ALPHA / (m * len(shares)):
                    claimed = True
            hits[sem] += claimed
        for sem in undercount:
            for s, ts in slices.items():
                undercount[sem].append(len(ts) / max(counts[sem][s], 1))
    fwer = {k: v / D1_WORLDS for k, v in hits.items()}
    se = math.sqrt(ALPHA * (1 - ALPHA) / D1_WORLDS)
    return {"worlds": D1_WORLDS, "fwer": fwer, "mc_se_at_nominal": se,
            "looks_per_counted_look_median": {k: st.median(v) for k, v in undercount.items()},
            "reader_size": reader_size(every_p)}


def _planted_grid(rng, k_true: int, rho_w: float, rho_b: float) -> tuple:
    """G variants in k_true latent blocs; Student-t(4) shocks; dev-window returns."""
    members = [f"v{i:02d}" for i in range(C_GRID)]
    bloc = {m: i % k_true for i, m in enumerate(members)}
    def t4():
        return rng.gauss(0, 1) / math.sqrt(sum(rng.gauss(0, 1) ** 2 for _ in range(4)) / 4)
    series = {m: {} for m in members}
    for t in range(C_BARS):
        g = t4()
        f = [t4() for _ in range(k_true)]
        for m in members:
            e = t4()
            x = (math.sqrt(rho_b) * g + math.sqrt(max(rho_w - rho_b, 0)) * f[bloc[m]]
                 + math.sqrt(max(1 - rho_w, 0)) * e)
            series[m][f"d{t:04d}"] = 0.01 * x
    return series, bloc


def _ari(a: dict, b: dict) -> float:
    """Adjusted Rand index between two labelings of the same members."""
    keys = sorted(a)
    n = len(keys)
    cont = collections.Counter((a[k], b[k]) for k in keys)
    ra, rb = collections.Counter(a[k] for k in keys), collections.Counter(b[k] for k in keys)
    c2 = lambda x: x * (x - 1) / 2
    idx = sum(c2(v) for v in cont.values())
    ea, eb = sum(c2(v) for v in ra.values()), sum(c2(v) for v in rb.values())
    exp = ea * eb / c2(n)
    mx = (ea + eb) / 2
    return (idx - exp) / (mx - exp) if mx != exp else 1.0


def c_cluster_ids(seed: int) -> dict:
    rng = random.Random(seed)
    exact, determ, worlds, ari, fam_wrong, partitioned = 0, 0, 0, [], 0, 0
    for w in range(C_WORLDS):
        k_true = (2, 3, 4)[w % 3]
        series, truth = _planted_grid(rng, k_true, rho_w=0.8, rho_b=0.1)
        cl = cluster_trials(series)
        partitioned += tr.cluster_method(cl) == "ONC"
        ids = tr.assign_cluster_ids(cl, scope=f"BG-S-PLANT-{w}")
        ids2 = tr.assign_cluster_ids(cluster_trials(series), scope=f"BG-S-PLANT-{w}")
        worlds += 1
        parsed = {m: tr.parse_cluster_id(i) for m, i in ids.items()}
        ok = (set(ids) == set(series) and len(set(ids.values())) == cl.effective_trials
              and all(p[3] == cl.effective_trials for p in parsed.values()))
        exact += ok
        determ += ids == ids2
        ari.append(_ari({m: p[2] for m, p in parsed.items()}, truth))
        # P2 twin-path plant: the a-priori bucket, one id for the whole family grid
        family_ids = {m: f"ONC:BG-S-PLANT-{w}:1/1" for m in series}
        fam_wrong += len(set(family_ids.values())) != cl.effective_trials
    return {"worlds": worlds, "partitioned_by_onc": partitioned,
            "exact": exact, "deterministic": determ,
            "ari_median": st.median(ari), "ari_min": min(ari),
            "P2_family_writer_caught": fam_wrong}


def plants_p3_p4_p5() -> dict:
    out = {}
    with tempfile.TemporaryDirectory() as d:
        pool = Path(d) / "pool.jsonl"
        try:
            tr.register(pool, tr.Trial(trial_id="T", date="2026-10-09",
                                       trial_type=tr.TrialType.SWEEP_VARIANT,
                                       basis="planted registration carrying a cluster id",
                                       cluster_id="ONC:BG-X:1/2"))
            out["P3_cluster_at_registration_refused"] = False
        except tr.TrialRegistryMisuse:
            out["P3_cluster_at_registration_refused"] = True
    small = cluster_trials({"a": {"d1": 0.1, "d2": 0.2}, "b": {"d1": 0.0, "d2": 0.1},
                            "c": {"d1": 0.3, "d2": -0.1}})
    out["P4_requested_method"] = small.method
    out["P4_method_ran"] = tr.cluster_method(small)
    out["P4_caught"] = small.method != tr.cluster_method(small)
    try:
        tr.join_regime_label({"d1": ("LOW_VOLATILITY_RANGE", "HINDSIGHT")}, ["d1"])
        out["P5_hindsight_refused"] = False
    except tr.TrialRegistryMisuse:
        out["P5_hindsight_refused"] = True
    try:
        tr.join_regime_label({"d1": ("LOW_VOLATILITY_RANGE", "FILTERED")}, ["d1", "d2"])
        out["J_missing_label_refused"] = False
    except tr.TrialRegistryMisuse:
        out["J_missing_label_refused"] = True
    lab = {"d1": ("VOLATILE_DRAWDOWN", "FILTERED"), "d2": ("LOW_VOLATILITY_RANGE", "FILTERED")}
    s1, s2 = tr.join_regime_label(lab, ["d1", "d2"]), tr.join_regime_label(lab, ["d2", "d1"])
    out["J_round_trip"] = (s1 == s2 and tr.parse_regime_label(s1)
                           == {"LOW_VOLATILITY_RANGE": 1, "VOLATILE_DRAWDOWN": 1})
    return out


#: E: the fields this build INTENDS to change, by ledger. Everything else the real
#: loop writes must be identical to HEAD's on the same seeded estate.
POOL_SLOTS = ("regime_label", "cluster_id")
JUDGED_KEYS = ("clustering_method", "cluster_id")
LABELLED_TYPES = ("episode", "sweep variant", "pilot adjustment", "held-out batch")
#: E's plant: the variants' measured cluster dropped at resolution.
E_PLANT = ("cluster_id=cluster_of.get(key))", ")")


def _e_run(src_a: str, seed: int) -> tuple:
    """The REAL loop, HEAD and AFTER, on the L13 harness's seeded estate.

    Reuses `scripts/mc_loop_stage_noop.py`'s own world, driver and side-by-side
    loading (BERT's design, grade A in R-CL19), and never its `main`, which
    writes that gate's artifact."""
    import shutil
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_loop_stage_noop as nz
    src_b = nz.head_source()
    tmp = Path(tempfile.mkdtemp(prefix="mc_f06_"))
    bodies = ({}, {})
    try:
        rb, ra = tmp / "v0", tmp / "v1"       # equal-length roots: see nz.run_one
        mods = (nz.load_module(src_b, "lb_f06_before", rb),
                nz.load_module(src_a, "lb_f06_after", ra))
        for mode, cont in (("one", False), ("con", True)):
            for i, (mod, root) in enumerate(zip(mods, (rb, ra))):
                nz.build_world(root / mode, seed)
                got = nz.drive(mod, root / mode, seed, continuous=cont)
                for k, v in got["bodies"].items():
                    bodies[i][f"{mode}:{k}"] = v
    finally:
        for name in ("lb_f06_before", "lb_f06_after"):
            sys.modules.pop(name, None)
        shutil.rmtree(tmp, ignore_errors=True)
    return bodies


def _rows(lines):
    return [json.loads(x) for x in lines if x.strip()]


def _is_hold(ident) -> bool:
    from adaptive_apex.research.judgement_record import HOLD_PREFIX
    return str(ident or "").startswith(HOLD_PREFIX)


def _is_hold_nomination(row) -> bool:
    """F06 / CL-738: a hold-route judged batch in the pool: an episode whose id carries
    `judgement_record.HOLD_PREFIX` and is not a screen (`premium_stage`'s `HOLD-SCREEN-` look)."""
    tid = str(row.get("trial_id") or "")
    return (row.get("trial_type") == "episode" and _is_hold(tid)
            and not tid.startswith("HOLD-SCREEN-"))


def label_verdict(regs) -> dict:
    """F06's regime_label on registered trials, read on non-hold registrations only.

    *Dated note, 2026-11-16 (F118 / CL-612 follow-on, session A7; RULED by Hussain, "yes", option (a),
    via amos-assistant, ledger note under the newest addendum):* hold-route registrations (trial ids starting
    `judgement_record.HOLD_PREFIX`) carry no regime label; they are EXCLUDED BY NAME, listed and counted, the
    same as the judged rows' cluster keys (`judged_verdict`). A non-hold registration without a label stays
    RED. CL-738 gives hold rows both slots and removes both exclusions.

    *Dated note, 2026-11-17 (F06 / CL-738, session A8; the follow-up the same ruling named):* ~~hold-route
    registrations ... are EXCLUDED BY NAME~~. `premium_stage` now joins F06's label on every hold screen
    (its development window) and every single-name nomination (its held window), so the exclusion is
    REMOVED: every registration counts, and a hold registration without a label reads RED like any other.
    The key `hold_registrations_excluded` is kept, always empty, so a reader of an older run's output and
    of this one reads the same field."""
    return {"labelled": sum(1 for r in regs if r.get("regime_label")), "label_targets": len(regs),
            "hold_registrations_excluded": []}


def judged_verdict(judged, batch_cluster) -> dict:
    """F06's keys on the judged rows, read on held-out creation-search rows only.

    *Dated note, 2026-11-16 (F118 / CL-612, session A7; RULED by Hussain, "yes", option (b), ledger note
    e0f96f52 under addendum 1256):* ~~every judged row~~. The loop also judges hold-route rows (a buy-and-hold
    of one instrument, batch ids starting `judgement_record.HOLD_PREFIX`), and these carry no F06 cluster
    keys. They are EXCLUDED BY NAME, never skipped silently: each run lists and counts them. Any OTHER judged
    row without the keys still reads inconsistent. Hold rows carrying F06's keys is the follow-up build,
    CL-738 (F06-TRIAL-REGISTRY-BLANK-SLOTS); when it lands, this exclusion is removed.

    *Dated note, 2026-11-17 (F06 / CL-738, session A8):* ~~These are EXCLUDED BY NAME~~. It landed: a hold
    judged row carries F06's keys (`premium_stage`, a one-member partition, `NOMINAL:<trial id>:1/1`) and its
    nomination is resolved with the same id, which `e_real_loop` reads into `batch_cluster` beside the timing
    batches. Every judged row is now read the one way; `hold_rows_excluded` is kept, always empty.
    """
    rest = list(judged)

    def keyed(j):
        cid = j.get("cluster_id")
        return (j.get("clustering_method") in ("ONC", "hierarchical", "NOMINAL")
                and cid is not None and cid == batch_cluster.get(j.get("batch_id"))
                and j.get("effective_trials", 0) >= max(tr.parse_cluster_id(cid)[3], 2))

    return {"judged_rows": len(rest),
            "judged_consistent": bool(rest) and all(keyed(j) for j in rest),
            "judged_unkeyed": sorted(str(j.get("batch_id")) for j in rest if not keyed(j)),
            "hold_rows_excluded": []}


def e_real_loop(seed: int, plant: bool = False) -> dict:
    src_a = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    if plant:
        assert src_a.count(E_PLANT[0]) == 1, "E plant site moved"
        src_a = src_a.replace(*E_PLANT)
    before, after = _e_run(src_a, seed)
    diffs, out = [], {"ledgers": len(before)}
    for rel in sorted(set(before) | set(after)):
        b, a = before.get(rel, []), after.get(rel, [])
        if rel.endswith("kc4_pool.jsonl"):
            # BOTH sides are stripped. THIS GATE'S OWN DEFECT, KEPT AS A NOTE: the
            # harness loads only `loop_background.py` from HEAD; the library
            # writers (`pilot_test`, `spawn`, `trial_registry`) are the WORKING
            # TREE's on both sides, so HEAD's pilot rows already carry labels.
            # Stripping the AFTER side alone read that as a difference. So E
            # proves the HUB's change; the library writers are proved by
            # `tests/test_f06_trial_slots.py`.
            ra = _rows(a)
            strip = lambda rows: [{**r, **{k: None for k in POOL_SLOTS}} for r in rows]
            key = lambda r: json.dumps(r, sort_keys=True)
            if sorted(map(key, strip(_rows(b)))) != sorted(map(key, strip(ra))):
                diffs.append(f"{rel}: pool rows differ beyond the two slots")
            seq = lambda rows: {t: [r["event"] for r in rows if r["trial_id"] == t]
                                for t in {r["trial_id"] for r in rows}}
            if seq(_rows(b)) != seq(ra):
                diffs.append(f"{rel}: a trial's event order changed")
            out.setdefault("pool", []).append(ra)
        elif rel.endswith(("bg_failures.jsonl", "bg_passes.jsonl")):
            ra = _rows(a)
            # F118 / CL-612 (session A7, 2026-11-16): BOTH sides stripped, as the
            # pool branch above already does and for its reason. Once F06 landed,
            # HEAD's loop writes the two keys too, so stripping the AFTER side
            # alone read them as a difference on one code (measured: the ONLY
            # differing keys were cluster_id and clustering_method). Every other
            # field is still compared exactly; the keys' own consistency is read
            # from the AFTER rows below.
            nokeys = lambda rows: [{k: v for k, v in r.items() if k not in JUDGED_KEYS}
                                   for r in rows]
            if nokeys(_rows(b)) != nokeys(ra):
                diffs.append(f"{rel}: judged rows differ beyond the two keys")
            out.setdefault("judged", []).extend(ra)
        elif b != a:
            diffs.append(f"{rel}: differs")
    out["unintended_diffs"] = diffs
    # The AFTER pool, read back: filled, parseable, consistent per batch.
    regs = [r for p in out.get("pool", []) for r in p
            if r["event"] == "REGISTERED" and r["trial_type"] in LABELLED_TYPES]
    out.update(label_verdict(regs))
    for r in regs:
        if r["regime_label"]:
            tr.parse_regime_label(r["regime_label"])
    # F06 / CL-738: a hold NOMINATION is the hold route's judged batch (an episode, judged on its holdout,
    # its id the judged row's `batch_id`), so it is read with the timing batches: clustered, scoped, and
    # the source of its judged row's key. A hold SCREEN is a look with no partition, as a timing screen is.
    res = [r for p in out.get("pool", []) for r in p if r["event"] == "RESOLVED"
           and (r["trial_type"] in ("sweep variant", "held-out batch") or _is_hold_nomination(r))]
    by_scope = collections.defaultdict(set)
    unclustered = 0
    for r in res:
        if r["cluster_id"]:
            by_scope[tr.parse_cluster_id(r["cluster_id"])[1]].add(r["cluster_id"])
        else:
            unclustered += 1
    out["resolved_judge_trials"], out["unclustered"] = len(res), unclustered
    out["hold_nominations_read"] = sum(1 for r in res if _is_hold_nomination(r))
    out["scopes_consistent"] = all(
        len(ids) == tr.parse_cluster_id(next(iter(ids)))[3] for ids in by_scope.values())
    batch_cluster = {r["trial_id"]: r["cluster_id"] for r in res
                     if r["trial_type"] == "held-out batch" or _is_hold_nomination(r)}
    out.update(judged_verdict(out.get("judged", []), batch_cluster))
    out.pop("pool", None)
    out.pop("judged", None)
    return out


#: D1's calibration, PINNED. R1 — DERIVED FROM DATA: this gate's REAL leg, run
#: 2026-10-09 18:18 on the 20 most-judged cells with a readable cache, under the
#: labeller FILTERED-1 (the unbounded threshold): state shares 0.709 / 0.145 / 0.146,
#: median regime run 19.1 bars. THIS GATE'S OWN DEFECT, KEPT AS A NOTE: the first
#: version fed D1 from the LIVE REAL leg, and two runs minutes apart disagreed
#: (COMPOSITION 0.047 vs 0.040 on seed 7). The inputs had moved between them: a peer's
#: F60 change (CL-171, addendum 679) replaced the labeller with FILTERED-2 at 18:18:43,
#: between the two runs, and the live loop writes the judged stores and caches the leg
#: reads. *(First written as "because the live loop had written the stores" — the
#: labeller change was found afterwards, by timestamp; both move REAL, and which moved
#: it more was not separated.)* A seeded experiment on moving inputs is not
#: deterministic either way. REAL is still measured and printed every run, under
#: whatever labeller is current; it no longer moves the decision.
D1_SHARES = {"LOW_VOLATILITY_RANGE": 0.709, "VOLATILE_ADVANCE": 0.145,
             "VOLATILE_DRAWDOWN": 0.146}
D1_MEAN_RUN = 19.1


def run(seeds, run_on: str) -> dict:
    real = real_windows()
    shares, mean_run = D1_SHARES, D1_MEAN_RUN
    res = {"run_on": run_on, "seeds": list(seeds), "real": real, "d1": {}, "c": {}}
    for s in seeds:
        res["d1"][str(s)] = d1_label_semantics(s, shares, mean_run)
        res["c"][str(s)] = c_cluster_ids(s)
    res["plants"] = plants_p3_p4_p5()
    res["e"] = e_real_loop(seeds[0])
    res["e_plant"] = e_real_loop(seeds[0], plant=True)
    res["reader_plant"] = reader_size_plant(seeds[0])
    return res


def verdict(res: dict) -> tuple:
    checks = []
    for s, d in res["d1"].items():
        tol = 2 * d["mc_se_at_nominal"]
        checks.append((f"D1 twin COMPOSITION seed {s} fwer {d['fwer']['COMPOSITION']:.3f} <= "
                       f"{ALPHA}+2se", d["fwer"]["COMPOSITION"] <= ALPHA + tol))
        checks.append((f"P1 plant AS-OF seed {s} fwer {d['fwer']['AS-OF']:.3f} > {ALPHA}+2se",
                       d["fwer"]["AS-OF"] > ALPHA + tol))
        rs = d["reader_size"]
        checks.append((f"D1 reader size seed {s}: {rs['n']} slice p-values, "
                       + ", ".join(f"{a} -> {v['share']:.5f}" for a, v in rs["levels"].items())
                       + f" (exact binomial, gate {READER_GATE})", rs["ok"]))
    for s, c in res["c"].items():
        checks.append((f"C twin seed {s}: exact {c['exact']}/{c['worlds']}, deterministic "
                       f"{c['deterministic']}/{c['worlds']}, partitioned by ONC "
                       f"{c['partitioned_by_onc']}/{c['worlds']} (a fallback world would "
                       "make 'exact' vacuous)",
                       c["exact"] == c["worlds"] == c["deterministic"]
                       == c["partitioned_by_onc"]))
        checks.append((f"P2 plant seed {s}: family writer caught {c['P2_family_writer_caught']}"
                       f"/{c['worlds']}", c["P2_family_writer_caught"] == c["worlds"]))
    p = res["plants"]
    checks += [("P3 cluster id at registration refused", p["P3_cluster_at_registration_refused"]),
               (f"P4 requested {p['P4_requested_method']!r} vs ran {p['P4_method_ran']!r}",
                p["P4_caught"]),
               ("P5 hindsight label refused", p["P5_hindsight_refused"]),
               ("J missing label refused", p["J_missing_label_refused"]),
               ("J canonical round trip, order-free", p["J_round_trip"])]
    e, ep = res["e"], res["e_plant"]
    checks.append((f"E twin: the REAL loop vs HEAD on {e['ledgers']} ledgers — unintended "
                   f"differences {e['unintended_diffs'] or 'none'}",
                   not e["unintended_diffs"]))
    checks.append((f"E twin: labels on {e['labelled']}/{e['label_targets']} registered "
                   f"trials; clusters on {e['resolved_judge_trials'] - e['unclustered']}/"
                   f"{e['resolved_judge_trials']} resolved judge trials (hold nominations among them "
                   f"{e.get('hold_nominations_read', 0)}); scopes consistent "
                   f"{e['scopes_consistent']}; {e['judged_rows']} judged row(s) consistent "
                   f"{e['judged_consistent']}"
                   + (f" (not keyed: {e['judged_unkeyed']})" if e['judged_unkeyed'] else "")
                   + (f"; {len(e['hold_registrations_excluded'])} hold-route registration(s) NOT checked for "
                      f"F06's regime label, by ruling CL-612, until CL-738 gives them one: "
                      f"{e['hold_registrations_excluded']}" if e['hold_registrations_excluded'] else "")
                   + (f"; {len(e['hold_rows_excluded'])} hold-route judged row(s) NOT checked for F06's "
                      f"cluster keys, by ruling CL-612, until CL-738 gives them the keys: "
                      f"{e['hold_rows_excluded']}" if e['hold_rows_excluded'] else ""),
                   e["label_targets"] > 0 and e["labelled"] == e["label_targets"]
                   and e["resolved_judge_trials"] > 0 and e["unclustered"] == 0
                   and e["scopes_consistent"] and e["judged_consistent"]))
    checks.append((f"P6 plant: variants resolved without their cluster — unclustered "
                   f"{ep['unclustered']}, scopes consistent {ep['scopes_consistent']}",
                   ep["unclustered"] > 0 or not ep["scopes_consistent"]))
    rp = res["reader_plant"]
    checks.append((f"P7 plant: naive pooled member-day reader, shared date factor rho {P7_RHO} "
                   f"(mean pair corr {rp.get('mean_pair_corr', float('nan')):.2f}): READER leg "
                   f"names it oversized {not rp['naive']['ok']}",
                   rp["world_has_dependence"] and not rp["naive"]["ok"]))
    checks.append((f"D1 reader twin per-date on P7's world: sized {rp['per_date']['ok']}",
                   rp["world_has_dependence"] and rp["per_date"]["ok"]))
    if res["real"].get("cells"):
        r = res["real"]
        checks.append((f"REAL measured on {r['cells']} cells (all three states >= {MIN_SLICE} bars "
                       f"in {r['all_three_states_ge_min_slice']})", True))
    ok = all(c for _, c in checks)
    return ok, checks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=R24["seeds"]["fixed"])
    ap.add_argument("--run-on", default=None,
                    help="the run day; also the fresh seed (YYYYMMDD) when --fresh")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    import datetime as _dt
    run_on = a.run_on or _dt.date.today().isoformat()
    seeds = list(a.seeds) + ([int(run_on.replace("-", ""))] if a.fresh else [])
    res = run(seeds, run_on)
    ok, checks = verdict(res)
    n_plants = sum(1 for name, _ in checks if name.startswith("P"))
    for name, c in checks:
        print(f"  {'ok ' if c else 'XX '} {name}")
    print(json.dumps({"real": res["real"], "d1": res["d1"], "c": res["c"]}, indent=1,
                     default=str)[:4000])
    word = "GREEN" if ok else "RED"
    print(f"{word}: {len(checks)} checks, {n_plants} plant checks ran, seeds {seeds}")
    if a.write:
        out = REPO / "artifacts" / "f06_trial_slots" / f"{run_on}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({**res, "verdict": word,
                                   "checks": [[n, bool(c)] for n, c in checks]},
                                  indent=1, default=str), encoding="utf-8")
        print(f"wrote {out.relative_to(REPO)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
