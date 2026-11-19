"""F04 `SHAPE-MAP-COVERAGE` — the gate on the shipped map, cap and scope.

Every invariant runs the SHIPPED modules (`research/shape_family_map.py`,
`research/spawn.py`, `research/theme_variants.py`, `research/family_scope.py`,
`research/known_knowns.py`, `scripts/run_specifications.py`'s two new rules,
`scripts/loop_background.py`'s `f04_gate` and `f04_prior_looks`) on the
estate's own stores and cached series. Nothing here writes a live store: the
spawn pool is a temporary file and parks are captured, not written.

  I1  MAP-2 COVERAGE (CL-30): every family the loop runs has a shape, a theme
      and a bias; every `KU_HYPS` shape equals the map's (the ruled R4 (a)
      resolution); a spawn of each family through `spawn()` files the RULE's
      family in the pool. Version 1's shape-only binding is MEASURED beside it
      (10 of the 16 pre-F04 families mis-filed) and never claimed fixed by
      the map alone.
  I2  REAL PASSES: every live pass row re-binds, through `bind_rule` and its
      own family's declared shape, to the family `bg_passes` and the tester
      registry already carry; under version 1 the four measured disagreements
      (S-BG-10924, -7903, -12567, -10696) reproduce.
  I3  THEME CAP (CL-44, CL-31): the census of the loop's families, the
      loader REFUSING a three-variant pair and an undated admission, and the
      real progress store's (instrument, interval) cells counted per theme
      before (every family) and after (the plan).
  I4  SCOPE (CL-11, CL-23): over the real universe at every hunted interval,
      each F04 family runs only where its mechanism and data apply; nothing
      intraday; a stale feed parks with the feed named.
  I5  CAUSALITY: the VRP and low-volatility positions up to bar t do not move
      when every bar after t is perturbed (real SPUS closes, the live VIX, the
      real PASS panel); the low-volatility peers are single companies only.
  I6  PAIR SELECTION (pre-registered, `artifacts/f04_shape_map_2026-10-13/
      preregistration.md`, sha1 in `prereg_sha1.txt`): P0..P3 on 51 real
      series, D-I6 applied as written.
  I7  PRIOR LOOKS (CL-11 (4)): the library's earlier looks are found where the
      library looked (S147, S276, S114 among hunted cells) and are zero
      everywhere else.
  I8  DETERMINISM: the result digest is identical across two runs.

Usage: py -3.14 scripts/mc_f04_shape_map.py [--seed N] [--plant NAME] [--write]
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import random
import statistics as st
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))
os.chdir(REPO)

import yaml                                                   # noqa: E402

import loop_background as lb                                  # noqa: E402
from adaptive_apex.research import family_scope as fs         # noqa: E402
from adaptive_apex.research import known_knowns as kk         # noqa: E402
from adaptive_apex.research import screening_stage as ss      # noqa: E402
from adaptive_apex.research import shape_family_map as sfm    # noqa: E402
from adaptive_apex.research import theme_variants as tv       # noqa: E402
from adaptive_apex.research.spawn import spawn                # noqa: E402
from adaptive_apex.research.trial_registry import read        # noqa: E402

rs = lb.rs

R24 = {
    "red": [
        "--plant shape_only: spawning without the rule's family mis-files 10 of 16 (I1)",
        "--plant cap_off: a plan that runs every family breaks the cap census (I3)",
        "--plant universe_wide: a scope that admits every cell breaks I4",
        "--plant leak: the VRP rule reading the SAME day's VIX moves a past position (I5)",
        "--plant no_prior: prior library looks counted as zero breaks I7",
    ],
    "green": [
        "I1-I8 the shipped modules on the same stores, series and seeds",
    ],
    "same_path": ("each plant swaps exactly one shipped function for its defective "
                  "twin on the same stores and series; everything else is shared"),
    "seeds": {"fixed": [20261013, 41], "fresh": "the run day's ordinal"},
}

OUT = os.path.join(REPO, "artifacts", "f04_shape_map_2026-10-13")
PRE_F04 = [f for e, f in lb.EFFECTS if f not in fs.F04_FAMILIES]
ALL = [f for _, f in lb.EFFECTS]


def _rows(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if ln:
                try:
                    yield json.loads(ln)
                except ValueError:
                    continue


def _shape_of_effect(eff, fam):
    if eff == "faber_sma":
        return "ma_cross"
    if eff in lb.KU_HYPS:
        return lb.KU_HYPS[eff][0]
    return kk.by_name(eff).shape


# ------------------------------------------------------------------ I1
def i1_map(plant):
    out, ok = {}, True
    missing = [f for f in ALL if f not in sfm.FAMILY_SHAPE
               or f not in sfm.FAMILY_THEME]
    out["families_without_shape_or_theme"] = missing
    ok &= not missing
    ku_disagree = {e: (v[0], sfm.FAMILY_SHAPE.get(f))
                   for e, f in lb.EFFECTS if e in lb.KU_HYPS
                   for v in [lb.KU_HYPS[e]] if v[0] != sfm.FAMILY_SHAPE.get(f)}
    out["ku_hyps_vs_map"] = ku_disagree
    ok &= not ku_disagree
    out["bias"] = {f: sfm.bias_of(f) for f in ALL}
    ok &= all(v != sfm.BY_RULE for v in out["bias"].values())
    pool = os.path.join(tempfile.mkdtemp(prefix="f04_"), "pool.jsonl")
    e = {k: "x" for k in ("E9_entry", "E10_exit", "E11_holding",
                          "E12_lookback", "E13_sizing", "E14_benchmark")}
    filed, v1_wrong = {}, []
    for i, (eff, fam) in enumerate(lb.EFFECTS):
        shape = _shape_of_effect(eff, fam)
        try:
            s = spawn(pool, strategy_id=f"T{i}", spawned_on="2026-10-13",
                      shape=shape, convention_cutoff="2026-08-25",
                      instrument="X", bar_size="1d", origin="lab-found",
                      origin_reference="gate", mechanism_stated=True,
                      route="harness",      # F05 (creation_route)
                      e_fields=e, family=None if plant == "shape_only" else fam)
            filed[fam] = s.binding.family
        except sfm.SpecSilent:
            # version 1's answer for a rule on `threshold`: never spawned at
            # all -- a mis-filing of its own kind, counted, never a crash
            filed[fam] = "SPEC SILENT"
        if fam in PRE_F04 and sfm.SHAPE_TO_FAMILY.get(shape) != fam:
            v1_wrong.append(fam)
    pool_fam = {t.strategy_id: t.family for t in read(pool)}
    out["spawn_files_rule_family"] = sum(filed[f] == f for f in ALL)
    out["pool_rows_agree"] = sum(pool_fam.get(f"T{i}") == f
                                 for i, (_, f) in enumerate(lb.EFFECTS))
    out["v1_misfiled_pre_f04"] = sorted(v1_wrong)
    ok &= out["spawn_files_rule_family"] == len(ALL) == out["pool_rows_agree"]
    ok &= len(v1_wrong) == 10
    out["n_families"] = len(ALL)
    return ok, out


# ------------------------------------------------------------------ I2
def i2_passes():
    passes = list(_rows("data/loop_state/bg_passes.jsonl"))
    reg = {r.get("strategy_id"): r.get("family")
           for r in _rows("data/tester/registry.jsonl")}
    eff_of = {f: e for e, f in lb.EFFECTS}
    agree, v1_disagree, n = 0, [], 0
    for r in passes:
        fam = r.get("family")
        if fam not in eff_of:
            continue
        n += 1
        shape = _shape_of_effect(eff_of[fam], fam)
        b = sfm.bind_rule(shape, family=fam, convention_cutoff="2026-08-25")
        sid = r.get("strategy_id") or r.get("sid")
        agree += b.family == fam and reg.get(sid, fam) == fam
        if sfm.SHAPE_TO_FAMILY[shape] != fam:
            v1_disagree.append(sid)
    named = {"S-BG-10924", "S-BG-7903", "S-BG-12567", "S-BG-10696"}
    out = {"passes": n, "v2_agree": agree, "v1_disagree": sorted(v1_disagree),
           "named_four_reproduce": sorted(named & set(v1_disagree))}
    ok = n > 0 and agree == n and named <= set(v1_disagree)
    return ok, out


# ------------------------------------------------------------------ I3
def i3_cap(plant):
    plan = tv.load(REPO)
    if plant == "cap_off":
        plan = tv.ThemePlan(cap=2, first_pass={
            th: tuple(f for f in ALL if sfm.FAMILY_THEME[f] == th)
            for th in sfm.THEMES}, admissions=())
    census = plan.census(ALL)
    out, ok = {"census": census}, True
    per_theme = {}
    for th, v in census.items():
        adm = {a.family for a in plan.admissions if a.theme == th}
        first = [f for f in v["run"] if f not in adm]
        per_theme[th] = len(first)
        ok &= len(first) <= tv.RULED_CAP
    out["first_pass_per_theme"] = per_theme
    refusals = 0
    for bad in ({"cap": 3, "first_pass": {}},
                {"cap": 2, "first_pass": {"momentum": ["ts_momentum", "breakout", "macd"]}},
                {"cap": 2, "first_pass": {}, "admissions": [
                    {"family": "macd", "theme": "momentum", "ruling": "x",
                     "tests": "y"}]},
                {"cap": 2, "first_pass": {"momentum": ["stretch_reversion"]}}):
        try:
            tv.from_mapping(bad)
        except tv.ThemeCapMisuse:
            refusals += 1
    out["loader_refusals"] = f"{refusals} of 4"
    ok &= refusals == 4
    cells = set()
    for r in _rows("data/loop_state/bg_progress.jsonl"):
        parts = str(r.get("cell", "")).split("|")
        if len(parts) >= 2:
            iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
            cells.add((parts[0], iv))
    before, after = {}, {}
    for th in sfm.THEMES:
        fams = [f for f in PRE_F04 if sfm.FAMILY_THEME[f] == th]
        if not fams:
            continue
        before[th] = len(fams)
        after[th] = sum(plan.allowed(f).allowed for f in fams)
    out["instrument_interval_cells"] = len(cells)
    out["pre_f04_variants_per_cell_before"] = before
    out["pre_f04_variants_per_cell_after"] = after
    out["pre_f04_cells_per_sweep_before"] = len(cells) * sum(before.values())
    out["pre_f04_cells_per_sweep_after"] = len(cells) * sum(after.values())
    return ok, out


# ------------------------------------------------------------------ I4
def _scope_ctx():
    u = yaml.safe_load(open("config/instrument_universe.yaml", encoding="utf-8"))
    reg = ss.read_register(ss.REGISTER)
    peers = fs.pass_equities(u, reg)
    ctx = fs.ScopeContext(root=REPO, pass_equities=peers, aux=rs.load_aux(),
                          vix=fs.live_vix(REPO))
    return u, ctx


def _intraday_oracle():
    """CL-579 (F118, 2026-11-09, session adaptive-apex-oneclick-prod-21): the
    sub-day family's bound, read INDEPENDENTLY of `family_scope.decide` from the
    ruled scope file `config/intraday_scope.yaml` (R-CL517-1, ledger addendum
    1056): a symbol is in scope when an `admitted` class's suffix matches and its
    base is not excluded, or when an `admitted_on_measured_spread` class lists it
    by name. Every other class (`declared_second`, an unlisted one) is out. I4
    treated every non-daily cell of every F04 family as a leak, so the ruled
    15m FX cells read RED on every run since CL-517."""
    import yaml
    with open(os.path.join(REPO, "config", "intraday_scope.yaml"), encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    classes = doc.get("classes") or []

    def inside(up):
        base = up.split(".")[0][:3]
        for c in classes:
            m, st = c.get("match") or {}, c.get("state")
            if not up.endswith(str(m.get("suffix", "")).upper()):
                continue
            if "base" in m and base not in m["base"]:
                continue
            if base in (m.get("exclude_base") or []):
                continue
            if st == "admitted":
                return True
            if st == "admitted_on_measured_spread":
                return up in {str(n).upper() for n in c.get("measured_spread_names") or []}
            return False
        return False
    return inside


def _admitted_oracle():
    """CL-884 (F74, 2026-11-19, session A6): the rule programme's ADMITTED cells, read
    INDEPENDENTLY of `family_scope.decide` from the ruled record `config/rule_programme.yaml`
    (a family's `state: ADMITTED` entry with its `markets` and `intervals`). CL-777 wave 3
    admitted abnormal_fall_fx on fx 1d AND 8h (pre-registration d1ade388); I4 held every
    non-intraday family to 1d, so the ruled 8h cells read as a leak on every run since.
    Returns {family: (intervals, markets)}; a family with no ADMITTED entry is absent and
    keeps the 1d bound."""
    import yaml
    with open(os.path.join(REPO, "config", "rule_programme.yaml"), encoding="utf-8") as fh:
        doc = yaml.safe_load(fh) or {}
    out = {}
    for c in doc["candidates"]:
        if c.get("state") == "ADMITTED":          # two ADMITTED entries of one family: the union
            ivs, mkts = out.get(c["family"], ((), ()))
            out[c["family"]] = (tuple(dict.fromkeys(ivs + tuple(str(i) for i in c["intervals"]))),
                                tuple(dict.fromkeys(mkts + tuple(str(m) for m in c["markets"]))))
    return out


def i4_scope(plant):
    u, ctx = _scope_ctx()
    if plant == "universe_wide":
        ctx.decide = lambda family, sym, interval, data_date: fs.Scope(True, "planted")
    syms = sorted({s["symbol"] for v in u.values() for s in v})
    ivs = ("15m", "1h", "4h", "8h", "1d")
    in_intraday = _intraday_oracle()
    admitted = _admitted_oracle()
    runs, parks, bad = {}, {}, []
    for fam in fs.F04_FAMILIES:
        for sym in syms:
            for iv in ivs:
                sc = ctx.decide(fam, sym, iv, "2026-10-12")
                if sc.applies:
                    runs.setdefault(fam, []).append(f"{sym}@{iv}")
                    up = sym.upper()
                    if fam in fs.INTRADAY_FAMILIES:     # CL-579: its ruled bound, not the daily one
                        if iv not in fs.INTRADAY_INTERVALS or not in_intraday(up):
                            bad.append(f"{fam}:{sym}@{iv}")
                        continue
                    adm_ivs, adm_mkts = admitted.get(fam, (("1d",), ()))   # CL-884: the ruled admission's intervals
                    wrong = (iv not in adm_ivs
                             or ("fx" in adm_mkts and not up.endswith(".FOREX"))
                             or (fam == "aux_trend" and not up.startswith("BTC-USD"))
                             or (fam == "lead_lag" and (not up.endswith(".CC") or up.startswith("BTC-USD")))
                             or (fam == "aux_extreme" and not up.endswith(".US"))
                             or (fam == "vrp_timing" and up not in fs.VRP_INDEX)
                             or (fam == "low_vol_rank" and sym not in ctx.pass_equities))
                    if wrong:
                        bad.append(f"{fam}:{sym}@{iv}")
                elif sc.stale_feed:
                    parks.setdefault(fam, set()).add(sc.stale_feed[0].split(".")[0])
    out = {"runs": {k: len(v) for k, v in sorted(runs.items())},
           "out_of_mechanism": bad[:20], "n_out_of_mechanism": len(bad),
           "stale_feeds": {k: sorted(v) for k, v in sorted(parks.items())},
           "feed_last": ctx.feed_last}
    ok = not bad
    return ok, out


# ------------------------------------------------------------------ I5
def i5_causal(plant, rng):
    s = fs.read_closes(os.path.join(REPO, "data", "cache", "SPUS_US_daily.csv"))
    vix = fs.live_vix(REPO)
    rs.register_aux("vix", vix)
    p = rs.GRIDS["vrp_timing"][1]
    orig_before = rs._aux_before
    if plant == "leak":
        rs._aux_before = lambda name, d, aux: rs._aux_at(name, d, aux)
    try:
        def positions(series):
            rs._VRP_CACHE.clear()
            pos, out = 0, []
            for i in range(rs.WARMUP, len(series)):
                pos = rs.r_vrp_timing(series, i, p, pos)
                out.append(1 if pos else 0)
            return out
        base = positions(s)
        # The information a decision at the close of bar t may NOT use is
        # everything published after that close: the VIX dated t itself (it
        # closes at 16:15 ET) and every later bar. TWO DRAFTS OF THIS CHECK
        # READ GREEN AGAINST THE LEAK PLANT: perturbing only LATER dates
        # cannot see a same-day read, and a handful of random cuts almost
        # never lands on a DECISION -- the position is held 63 bars and is
        # in the market 86% of the time. So the audit is per decision: at
        # EVERY bar where the rule decides from flat, the VIX dated that bar
        # (and everything after) is tripled, and the decision must not move.
        rs._VRP_CACHE.clear()
        rs.register_aux("vix", vix)
        flat_bars = [rs.WARMUP + j for j in range(1, len(base))
                     if base[j - 1] == 0]
        moved = 0
        for t in flat_bars:
            d_t = s[t][0]
            rs.register_aux("vix", {d: (v * 3.0 if d >= d_t else v)
                                    for d, v in vix.items()})
            got = 1 if rs.r_vrp_timing(s, t, p, 0) else 0
            moved += got != base[t - rs.WARMUP]
        rs.register_aux("vix", vix)
        vrp_moved = moved
        decisions = len(flat_bars)
    finally:
        rs._aux_before = orig_before
    # low-volatility panel: perturb every peer's future, the past membership holds
    _u, ctx = _scope_ctx()
    series = {x: fs.read_closes(os.path.join(REPO, "data", "cache",
                                             f"{fs._stem(x)}_daily.csv"))
              for x in ctx.pass_equities}
    series = {k: v for k, v in series.items() if v}
    m0 = fs.low_vol_membership(series, n=252, q=0.2)
    cut_d = "2025-06-30"
    pert = {k: [(d, val * (math.exp(rng.gauss(0, 0.2)) if d > cut_d else 1.0))
                for d, val in v] for k, v in series.items()}
    m1 = fs.low_vol_membership(pert, n=252, q=0.2)
    lv_moved = sum(m0[k].get(d) != m1[k].get(d) for k in m0 for d in m0[k]
                   if d <= cut_d)
    funds = [x for x in ctx.pass_equities
             if x.split(".")[0] in ("GLD", "BAR", "CEF", "GLTR", "HLAL", "SPUS")]
    out = {"vrp_decisions_audited": decisions,
           "vrp_positions_moved_by_future": vrp_moved,
           "low_vol_membership_moved_by_future": lv_moved,
           "funds_in_peer_set": funds, "peers": len(ctx.pass_equities),
           "vrp_in_market_share": round(sum(base) / max(len(base), 1), 3)}
    return (decisions > 0 and vrp_moved == 0 and lv_moved == 0
            and not funds), out


# ------------------------------------------------------------------ I6
# F118 / R-F118-2 (ledger addendum 936): martingale_dca left the reversal
# theme by the ratified ruling of addendum 797; the constant is re-pointed to
# that ruling as its own act, the invariant and the plants unchanged.
THEMES6 = {"momentum": ["ts_momentum", "breakout", "ma_cross", "ma_crossover",
                        "macd", "hull_ma", "bollinger_squeeze", "vcp"],
           "reversal": ["stretch_reversion", "rsi_reversion", "stoch_rsi",
                        "log_corridor", "divergence", "dead_cat"]}
SEED6, REPS6, D6 = 20261013, 200, 0.10


def _var_series(s, fam):
    fn = rs.SINGLE[fam]
    c = rs.GRIDS[fam][1]
    pos, r, inm = 0, [], []
    for i in range(rs.WARMUP, len(s)):
        r.append(math.log(s[i][1] / s[i - 1][1]))
        inm.append(1 if pos else 0)
        pos = fn(s, i, c, pos)
    return r, inm


def _corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    return 0.0 if va <= 0 or vb <= 0 else \
        sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def _zq(alpha):
    lo, hi = 0.0, 10.0
    for _ in range(80):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > alpha:
            lo = m
        else:
            hi = m
    return lo


def _pick(policy, theme, V):
    fams = THEMES6[theme]
    anchor = fams[0]
    if policy == "P0":
        return list(fams)
    if policy == "P1":
        return fams[:2]
    n = len(V[anchor][0])
    dv = int(n * 0.7)

    def dev_ret(f):
        r, m = V[f]
        return [r[i] * m[i] for i in range(dv)]
    a = dev_ret(anchor)
    expo_a = sum(V[anchor][1][:dv]) / dv
    cands = []
    for f in fams[1:]:
        e = sum(V[f][1][:dv]) / dv
        if policy == "P3" and e < 0.5 * expo_a:
            continue
        cands.append((_corr(a, dev_ret(f)), f))
    return [anchor, min(cands)[1]] if cands else fams[:2]


def i6_pairs():
    import numpy as np
    files = random.Random(SEED6).sample(sorted(glob.glob("data/cache/*_daily.csv")), 60)
    data = []
    for p in files:
        s = fs.read_closes(p)
        if len(s) < rs.WARMUP + 756:
            continue
        s = s[-3000:]
        data.append({t: {f: _var_series(s, f) for f in fams}
                     for t, fams in THEMES6.items()})
    res = {}
    for theme in THEMES6:
        for pol in ("P0", "P1", "P2", "P3"):
            fw = pw1 = pw2 = sp = nn = 0
            pc = []
            for k_i, V0 in enumerate(data):
                V = V0[theme]
                chosen = _pick(pol, theme, V)
                z = _zq(1 - 0.95 ** (1 / len(chosen)))
                n = len(V[chosen[0]][0])
                dv = int(n * 0.7)
                if len(chosen) == 2:
                    pc.append(_corr([V[chosen[0]][0][i] * V[chosen[0]][1][i] for i in range(n)],
                                    [V[chosen[1]][0][i] * V[chosen[1]][1][i] for i in range(n)]))
                rng = np.random.default_rng(SEED6 + 1000 * k_i + len(theme))
                prep = {}
                for f in chosen:
                    r = np.array(V[f][0][dv:])
                    m = np.array(V[f][1][dv:], dtype=bool)
                    full = r[m]
                    prep[f] = ((r - full.mean()) if full.size >= 10 else None, m,
                               float(full.std()) if full.size >= 10 else 0.0)
                edges = rng.integers(0, len(THEMES6[theme]), REPS6)
                idx = rng.integers(0, n - dv, (REPS6, n - dv))
                hit = np.zeros((REPS6, 3), dtype=bool)
                for f, (base, m, sd) in prep.items():
                    if base is None or sd <= 0:
                        continue
                    mm = m[idx]
                    cnt = mm.sum(1)
                    okc = cnt >= 10
                    b = np.where(mm, base[idx], 0.0)
                    s1, s2 = b.sum(1), (b * b).sum(1)
                    fi = THEMES6[theme].index(f)
                    for w in range(3):
                        add = np.full(REPS6, D6 * sd if w == 2 else 0.0)
                        if w == 1:
                            add = np.where(edges == fi, D6 * sd, 0.0)
                        c = np.maximum(cnt, 1)
                        mu = (s1 + add * cnt) / c
                        ex2 = (s2 + 2 * add * s1 + add * add * cnt) / c
                        var = np.maximum(ex2 - mu * mu, 1e-24)
                        hit[:, w] |= okc & (mu / np.sqrt(var / c) > z)
                fw += int(hit[:, 0].sum())
                pw1 += int(hit[:, 1].sum())
                pw2 += int(hit[:, 2].sum())
                sp += sum(THEMES6[theme][e] in chosen for e in edges)
                nn += REPS6
            res[f"{theme}/{pol}"] = {
                "fwer": round(fw / nn, 4), "power_W1": round(pw1 / nn, 4),
                "power_W2": round(pw2 / nn, 4),
                "edge_spawned_W1": round(sp / nn, 4),
                "pair_corr": round(sum(pc) / len(pc), 3) if pc else None,
                "n": nn}

    def se(p, n):
        return math.sqrt(max(p * (1 - p), 1e-12) / n)
    decision = {}
    for pol in ("P2", "P3"):
        qual = True
        for theme in THEMES6:
            a, b = res[f"{theme}/{pol}"], res[f"{theme}/P1"]
            qual &= a["fwer"] <= 0.05 + 2 * se(0.05, a["n"])
            qual &= a["power_W1"] >= b["power_W1"] - 2 * se(b["power_W1"], b["n"])
            qual &= a["power_W2"] >= b["power_W2"] - 2 * se(b["power_W2"], b["n"])
            qual &= (a["pair_corr"] or 1) < (b["pair_corr"] or 1)
        decision[pol] = qual
    adopted = ("P3" if decision["P3"] else "P2" if decision["P2"] else "P1")
    out = {"series": len(data), "result": res, "qualifies": decision,
           "adopted": adopted}
    # The shipped plan must equal the adopted policy's pair.
    # 2026-10-15 (addendum 725): CL-254 RULED the cap 8 (Hussain, addendum 723),
    # so the shipped plan is P0 — every hunted variant — with D-I6's adopted
    # pair FIRST in each list. The pair question this invariant decided is
    # now the ORDER of the first two, held as before; at the retired cap of 2
    # the original comparison applies unchanged.
    plan = tv.load(REPO)
    if tv.RULED_CAP >= len(THEMES6["momentum"]):
        shipped_ok = (list(plan.first_pass["momentum"]) == THEMES6["momentum"]
                      and list(plan.first_pass["short_term_reversal"]) == THEMES6["reversal"])
        out["shipped_policy"] = "P0 (cap %d, addendum 723)" % tv.RULED_CAP
    else:
        shipped_ok = (list(plan.first_pass["momentum"]) == THEMES6["momentum"][:2]
                      and list(plan.first_pass["short_term_reversal"]) == THEMES6["reversal"][:2])
        out["shipped_policy"] = "P1"
    out["shipped_is_adopted"] = shipped_ok and adopted == "P1"
    return out["shipped_is_adopted"], out


# ------------------------------------------------------------------ I7
def i7_prior(plant):
    table = fs.prior_library_looks(REPO)
    if plant == "no_prior":
        table = {}
    want = {("lead_lag", "ETH-USD.CC"): 6, ("aux_trend", "BTC-USD.CC"): 3,
            ("aux_extreme", "GLD.US"): 6}
    got = {f"{f}|{s}": fs.prior_looks_for(table, f, s) for (f, s) in want}
    zero = {f"{f}|{s}": fs.prior_looks_for(table, f, s)
            for f, s in (("lead_lag", "SOL-USD.CC"), ("macd", "ETH-USD.CC"),
                         ("aux_extreme", "AAPL.US"), ("volume_spike", "BTC-USD.CC"))}
    ok = all(got[f"{f}|{s}"] == n for (f, s), n in want.items()) and \
        not any(zero.values())
    return ok, {"found": got, "zero_elsewhere": zero,
                "library_looks_total": sum(n for v in table.values() for _, n in v)}


def run(seed, plant):
    rng = random.Random(seed)
    res, ok = {}, {}
    ok["I1"], res["I1"] = i1_map(plant)
    ok["I2"], res["I2"] = i2_passes()
    ok["I3"], res["I3"] = i3_cap(plant)
    ok["I4"], res["I4"] = i4_scope(plant)
    ok["I5"], res["I5"] = i5_causal(plant, rng)
    ok["I6"], res["I6"] = i6_pairs()
    ok["I7"], res["I7"] = i7_prior(plant)
    with open(os.path.join(OUT, "prereg_sha1.txt"), encoding="utf-8") as fh:
        res["prereg_sha1"] = fh.read().strip()
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant)
    blob = json.dumps(res, sort_keys=True, default=str)
    ok2, res2 = run(a.seed, a.plant)
    ok["I8"] = blob == json.dumps(res2, sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)} invariants; "
          f"plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        os.makedirs(OUT, exist_ok=True)
        from adaptive_apex.governance import gate_report  # F66 second fold (CL-232/CL-235): a re-run never replaces the record
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest,
                                             "result": res}, indent=1, sort_keys=True, default=str),
                                 os.path.join(OUT, f"result_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
