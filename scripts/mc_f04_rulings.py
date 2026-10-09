"""BREAK-TEST the two F04 rulings before they reach Hussain: CL-11 and CL-23.

CL-11: four implemented non-price families (aux_trend, aux_extreme,
volume_spike, lead_lag) are unreachable from the hunt. The triage reads this
as "raise the §51.1(a) gap".
CL-23: three of the eight published effects in the known-knowns inventory
(carry, low_volatility, volatility_risk_premium) can never spawn. The triage
reads this as "admit VRP, carry and low-vol routes".

The pre-registration was written and hashed BEFORE this script fetched or
measured anything: `artifacts/f04_rulings_2026-10-09/preregistration.md`, with
its sha1 in `prereg_sha1.txt` and carried in `result.json`. Every decision
line (D-P3 .. D-P6) is the pre-registration's own and is not moved here.

PARTS (in `result.json`, one key each)
  P1 reconcile  what the code actually holds: hunted vs library families, the
                inventory's reachability through the map, instrument-baked grid
                parameters, aux-series staleness (CL-10)
  P2 prior      earlier looks at each candidate route in the KC4 pool, and
                whether a family-keyed count can see them
  P3 selection  seeded MC: admission chosen by observed library yield, then
                re-looked on correlated data. The false-pass rate.
  P4 dilution   seeded MC with the REAL `look_ledger.step_up` / `harmonic`:
                what each admission scenario does to one phase's BHY control
  P5 vrp        replication of Bollerslev-Tauchen-Zhou on FRED VIXCLS and the
                estate's SPY daily cache (ONE look, declared)
  P6 carry      KMPV carry on the estate's USD pairs, split into SPOT and
                INTEREST components (two looks, TS and XS, declared)
  P7 milestone  measure 3's OWN record (data/tester/t2_status.json), never the readout

READ-ONLY with respect to the estate: it writes only under
`artifacts/f04_rulings_2026-10-09/`. `--fetch` is the only network step. It
writes the inputs and their sha256 once, and every later run reads those
files and nothing else. Deterministic: draws come from
numpy.random.default_rng(SEED + offset) and no wall clock is read. Two runs
must be byte-identical (`--out` selects the file, so a run2 can be compared).

R1 PROVENANCE of every figure set here, stated where it is set.

Usage:
    py -3.14 scripts/mc_f04_rulings.py --fetch
    py -3.14 scripts/mc_f04_rulings.py --on 2026-10-09
    py -3.14 scripts/mc_f04_rulings.py --on 2026-10-09 --out result_run2.json
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import math
import pathlib
import re
import sys
import urllib.request
from collections import Counter

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import known_knowns                       # noqa: E402
from adaptive_apex.research import shape_family_map as sfm            # noqa: E402
from adaptive_apex.research.look_ledger import harmonic, step_up       # noqa: E402

OUT = REPO / "artifacts" / "f04_rulings_2026-10-09"
INPUTS = OUT / "inputs"
PREREG = OUT / "preregistration.md"

#: R1: chosen a priori, the date of the act. All later seeds derive from it.
SEED = 20261009

#: R1: primary source cited. FRED series ids are the publisher's own.
#: IR3TIB01xxM156N is the OECD 3-month interbank rate in percent p.a.,
#: monthly. Singapore has no such series on FRED (probed 2026-10-09; HTML
#: returned), so USDSGD is a stated gap.
RATE_CODES = ("US", "AU", "CA", "CH", "EZ", "GB", "JP", "MX", "NO", "NZ",
              "SE", "ZA")
#: The currency each rate code prices, and the estate's USD-based pair for it.
CCY_OF = {"AU": "AUD", "CA": "CAD", "CH": "CHF", "EZ": "EUR", "GB": "GBP",
          "JP": "JPY", "MX": "MXN", "NO": "NOK", "NZ": "NZD", "SE": "SEK",
          "ZA": "ZAR"}

NON_PRICE = ("aux_trend", "aux_extreme", "volume_spike", "lead_lag")
CL23_EFFECTS = ("carry", "low_volatility", "volatility_risk_premium")


# ---------------------------------------------------------------- utilities

def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def read_series(path: pathlib.Path) -> dict:
    """date -> float from a two-column `date,value` csv. Blank or '.' is absent."""
    out = {}
    with path.open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for row in rd:
            if len(row) < 2 or row[1] in ("", "."):
                continue
            try:
                out[row[0]] = float(row[1])
            except ValueError:
                continue
    return out


def ols(x, y):
    """Slope, its classical t, R^2 and n for y = a + b x. Non-overlapping use."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    n = len(x)
    if n < 10:
        return {"n": n, "beta": None, "t": None, "r2": None}
    xm, ym = x.mean(), y.mean()
    sxx = ((x - xm) ** 2).sum()
    b = ((x - xm) * (y - ym)).sum() / sxx
    a = ym - b * xm
    e = y - a - b * x
    s2 = (e ** 2).sum() / (n - 2)
    t = b / math.sqrt(s2 / sxx)
    r2 = 1 - (e ** 2).sum() / ((y - ym) ** 2).sum()
    return {"n": n, "beta": round(float(b), 6), "t": round(float(t), 3),
            "r2": round(float(r2), 4)}


def nw_t(x, lags):
    """Newey-West t of a mean. R1: Newey & West (1987), Bartlett weights."""
    x = np.asarray(x, float)
    n = len(x)
    mu = x.mean()
    e = x - mu
    v = (e @ e) / n
    for k in range(1, lags + 1):
        w = 1 - k / (lags + 1)
        v += 2 * w * (e[k:] @ e[:-k]) / n
    return float(mu / math.sqrt(v / n)) if v > 0 else None


def stationary_bootstrap_ci(x, *, block, reps, rng):
    """95% CI of the mean by Politis-Romano (1994) stationary bootstrap."""
    x = np.asarray(x, float)
    n = len(x)
    p = 1.0 / block
    means = np.empty(reps)
    for r in range(reps):
        idx = np.empty(n, dtype=int)
        i = rng.integers(n)
        for j in range(n):
            if j and rng.random() < p:
                i = rng.integers(n)
            idx[j] = i
            i = (i + 1) % n
        means[r] = x[idx].mean()
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


# ---------------------------------------------------------------- --fetch

def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:          # noqa: S310
        return r.read()


def fetch() -> None:
    """Fetch the inputs once and record their sha256. The ONLY network step.

    It applies the fred_adapter's own refusal by hand: a series whose first
    observation falls more than 400 days after the requested start is
    recorded as truncated, so a short series cannot be passed off as full
    history.
    The adapter is not used because its KNOWN_SERIES whitelist would need an
    edit, and this act writes new files only.
    """
    INPUTS.mkdir(parents=True, exist_ok=True)
    manifest = {"fetched_series": {}, "probes": {}}
    want = {"VIXCLS": "1990-01-01"}
    for c in RATE_CODES:
        want[f"IR3TIB01{c}M156N"] = "1990-01-01"
    for sid, start in want.items():
        raw = _get("https://fred.stlouisfed.org/graph/fredgraph.csv"
                   f"?id={sid}&cosd={start}").decode("utf-8")
        rows = list(csv.reader(io.StringIO(raw)))
        if not rows or len(rows[0]) < 2:
            manifest["fetched_series"][sid] = {"error": "not a csv"}
            continue
        path = INPUTS / f"{sid}.csv"
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write("date,value\n")
            for r in rows[1:]:
                if len(r) >= 2:
                    fh.write(f"{r[0]},{r[1]}\n")
        ser = read_series(path)
        first = min(ser) if ser else None
        manifest["fetched_series"][sid] = {
            "requested_start": start, "first": first,
            "last": max(ser) if ser else None, "n": len(ser),
            "starts_late": bool(first and first > "1991-02-04"),
            "sha256": sha256(path)}
    # DVOL: availability only (one week), never measured (prereg "Not measured").
    try:
        raw = _get("https://www.deribit.com/api/v2/public/"
                   "get_volatility_index_data?currency=BTC"
                   "&start_timestamp=1617235200000&end_timestamp=1617840000000"
                   "&resolution=1D")
        d = json.loads(raw)
        manifest["probes"]["deribit_dvol_btc"] = {
            "available": bool(d.get("result", {}).get("data")),
            "rows_in_probe_week": len(d.get("result", {}).get("data", [])),
            "probe_window": "2021-04-01..2021-04-08",
            "note": "public endpoint, no key; history begins 2021-03 per "
                    "the venue (grade B, venue documentation)"}
    except Exception as exc:                                   # noqa: BLE001
        manifest["probes"]["deribit_dvol_btc"] = {"available": False,
                                                  "error": str(exc)[:200]}
    (INPUTS / "inputs_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=1)[:3000])


# ---------------------------------------------------------------- P1

def _literal(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def p1_reconcile(on: str) -> dict:
    """What the code holds. AST-read for loop_background: importing it would
    start the loop's own module-level work. run_specifications is imported
    the same way the KK queue script imports it."""
    import scripts.run_specifications as rs
    lb = ast.parse((REPO / "scripts" / "loop_background.py").read_text(
        encoding="utf-8"))
    effects = _literal(lb, "EFFECTS")
    ku = _literal(lb, "KU_HYPS")
    hunted = [f for _, f in effects]
    single = sorted(rs.SINGLE)
    unreachable = sorted(set(single) - set(hunted))
    # instrument-baked grid parameters: a param whose value names a series,
    # a ticker or a leader is a cell that only means something on ONE asset.
    baked = {}
    for fam in NON_PRICE:
        grid, cand = rs.GRIDS[fam]
        keys = {k: cand[k] for k in ("series", "ticker", "leader") if k in cand}
        baked[fam] = keys
    # the inventory's route through the map
    inv = []
    for e in known_knowns.INVENTORY:
        fam = sfm.SHAPE_TO_FAMILY.get(e.shape)
        reach = ("SPEC_SILENT (no convention)" if fam in sfm.NO_CONVENTION_FAMILIES
                 else "hunted" if fam in hunted
                 else "two-leg rotation, library evaluate() only; walked once "
                      "by scripts/loop_kk_queue.py" if fam == "ratio"
                 else "basket weighting, library evaluate() only, never SINGLE"
                 if fam in ("vol_target", "low_vol", "xs_momentum")
                 else "not hunted")
        inv.append({"effect": e.name, "shape": e.shape, "family": fam,
                    "grade": e.grade, "reach": reach,
                    "citation": e.citation[:90]})
    # the published low-vol effect is a RANKING; the map sends it to vol_target
    lowvol_mismatch = {
        "inventory_shape": known_knowns.by_name("low_volatility").shape,
        "map_family": sfm.SHAPE_TO_FAMILY["inverse_volatility"],
        "library_ranking_family_exists": "low_vol" in rs.GRIDS,
        "low_vol_in_E15a_eleven": False,
        "reading": "vol_target is inverse-vol WEIGHTING (Checklist E15a #7, "
                   "chosen a priori); the low-volatility anomaly (Ang et al. "
                   "2006, Baker-Bradley-Wurgler 2011, Frazzini-Pedersen 2014) "
                   "is a cross-sectional RANKING; the library's ranking rule "
                   "is xs_low_vol (family low_vol), not in E15a's eleven"}
    # aux staleness (CL-10)
    stale = {}
    for name in ("onchain_series_raw", "breadth_series_raw",
                 "etf_volume_raw", "leader_prices_raw"):
        p = REPO / "artifacts" / f"{name}.csv"
        last = None
        if p.exists():
            with p.open(encoding="utf-8") as fh:
                for row in csv.reader(fh):
                    if row and re.match(r"\d{4}-\d{2}-\d{2}$", row[0]):
                        last = row[0]
        from datetime import date
        age = ((date.fromisoformat(on) - date.fromisoformat(last)).days
               if last else None)
        stale[name] = {"last": last, "days_stale_at_run_date": age}
    e15a_eleven = ["breakout", "ma_cross", "ts_momentum", "xs_momentum",
                   "stretch_reversion", "rsi_reversion", "vol_target",
                   "seasonality", "ratio", "threshold_macro", "event"]
    return {
        "hunted_families": hunted,
        "hunted_count": len(hunted),
        "library_single_families": single,
        "single_not_hunted": unreachable,
        "non_price_confirmed_unreachable": [f for f in NON_PRICE
                                            if f in unreachable],
        "ku_hyps_shapes": {k: v[0] for k, v in ku.items()},
        "instrument_baked_candidates": baked,
        "inventory_reach": inv,
        "low_vol_mapping": lowvol_mismatch,
        "aux_staleness": stale,
        "e15a_eleven_from_checklist": e15a_eleven,
        "hunted_not_in_e15a": [f for f in hunted if f not in e15a_eleven],
        "map_version": sfm.MAP_VERSION,
    }


# ---------------------------------------------------------------- P2

#: Library strategies per candidate route, from
#: data/specifications/section_e_library_2026-08-25.json (read live below).
ROUTE_FAMILIES = ("aux_trend", "aux_extreme", "volume_spike", "lead_lag",
                  "low_vol", "vol_target", "ratio", "threshold_macro")


def p2_prior_looks() -> dict:
    spec = json.loads((REPO / "data" / "specifications"
                       / "section_e_library_2026-08-25.json").read_text(
                           encoding="utf-8"))
    by_fam = {}
    for s in spec["specifications"]:
        txt = json.dumps(s)
        for f in ROUTE_FAMILIES:
            if f'"{f}"' in txt:
                by_fam.setdefault(f, set()).add(s.get("id") or s.get("strategy_id"))
    ids = {sid for v in by_fam.values() for sid in v if sid}
    pool_rows = {}
    screens = []
    for line in (REPO / "data" / "trials" / "kc4_pool.jsonl").open(
            encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        sid = r.get("strategy_id")
        if sid in ids and str(r.get("event", "")).startswith("REGISTERED"):
            pool_rows.setdefault(sid, []).append(
                {"trial_id": r.get("trial_id"), "family": r.get("family"),
                 "retrospective": r.get("retrospective")})
        tid = str(r.get("trial_id", ""))
        if tid.startswith("SCREEN-") and r.get("event") == "RESOLVED" and \
                re.search(r"carry|low_volatility|volatility_risk_premium",
                          str(r.get("basis", "")) + str(r.get("result_summary", ""))):
            screens.append({"trial_id": tid,
                            "summary": str(r.get("result_summary"))[:160]})
    # each library strategy's own KC4 decomposition (last post_test row)
    kc4 = {}
    for sid in sorted(ids):
        p = REPO / "data" / "backtests" / sid.lower() / "post_test.jsonl"
        if not p.exists():
            continue
        m = {}
        for line in p.open(encoding="utf-8"):
            if line.strip():
                m.update(json.loads(line).get("measured") or {})
        s = str(m.get("spa_decomposition") or "")
        mm = re.search(r"statistic ([0-9.]+) vs the 95% critical value ([0-9.]+)", s)
        k = re.search(r"\bk=(\d+)", s)
        kc4[sid] = {"spa_stat": float(mm.group(1)) if mm else None,
                    "crit95": float(mm.group(2)) if mm else None,
                    "configs_k": int(k.group(1)) if k else None}
    rows = [x for v in pool_rows.values() for x in v]
    return {
        "library_strategies_by_route": {f: sorted(v) for f, v in by_fam.items()},
        "pool_rows": pool_rows,
        "pool_rows_total": len(rows),
        "pool_rows_with_family_null": sum(1 for x in rows if x["family"] is None),
        "configs_looked_at_but_registered_as_one_row":
            sum((kc4[s]["configs_k"] or 1) for s in kc4) - len(kc4),
        "kc4_decomposition": kc4,
        "kk_screens_on_cl23_effects": screens,
        "reading": "every library look at these routes is in the pool as ONE "
                   "retrospective episode with family=null, while the sweep "
                   "behind it tried k configurations. A family-keyed count "
                   "(cluster_trials, any per-family k_eff) sees none of them",
    }


# ---------------------------------------------------------------- P3

def p3_selection(reps: int = 20000) -> dict:
    """Null world. K library configs, z_k ~ N(0,1), with configs correlated
    0.5 inside the sweep. R1: a priori. Neighbouring parameter values on one
    rule share most of their positions; S098's own sweep is 9 configs on one
    basket. Admit if max z >= the yield line. The hunt's re-look is
    z' = rho * z_best + sqrt(1-rho^2) * e, i.e. the same history read again
    by the pre-registered candidate. Report P(z' >= 1.645), the one-sided 5%
    false pass, given admission, against the 0.05 nominal."""
    rng = np.random.default_rng(SEED + 3)
    out = []
    for k in (4, 9):
        for line in (1.0, 1.645):
            for rho in (0.5, 0.8, 0.95):
                common = rng.standard_normal(reps)
                z = (math.sqrt(0.5) * common[:, None]
                     + math.sqrt(0.5) * rng.standard_normal((reps, k)))
                best = z.max(axis=1)
                adm = best >= line
                e = rng.standard_normal(reps)
                zr = rho * best + math.sqrt(1 - rho * rho) * e
                fp = float((zr[adm] >= 1.645).mean()) if adm.any() else None
                out.append({"k_configs": k, "yield_line_z": line, "rho": rho,
                            "admitted_share": round(float(adm.mean()), 4),
                            "relook_false_pass": round(fp, 4) if fp is not None else None,
                            "nominal": 0.05})
    worst_08 = max(r["relook_false_pass"] for r in out if r["rho"] >= 0.8)
    return {"rows": out, "max_false_pass_at_rho_ge_0.8": worst_08,
            "decision_D_P3": ("ADMIT BY MECHANISM AND DATA ONLY; prior looks "
                              "enter k_eff" if worst_08 > 0.10 else
                              "yield-based admission harmless at these sizes")}


# ---------------------------------------------------------------- P4

def _phase_m_from_pool() -> dict:
    reg = {}
    scored = set()
    for line in (REPO / "data" / "trials" / "kc4_pool.jsonl").open(
            encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        t = str(r.get("trial_id", ""))
        if not t.startswith("SCREEN-"):
            continue
        if str(r.get("event", "")).startswith("REGISTERED"):
            reg[t] = str(r.get("date", ""))
        elif r.get("event") == "RESOLVED" and re.match(
                r"^\s*p=", str(r.get("result_summary") or "")):
            scored.add(t)
    q3 = [t for t, d in reg.items() if "2026-07-01" <= d[:10] <= "2026-09-30"]
    q4 = [t for t, d in reg.items() if d[:10] >= "2026-10-01"]
    return {"q3_looks": len(q3), "q3_scored": len(set(q3) & scored),
            "q4_looks_to_date": len(q4), "q4_scored": len(set(q4) & scored)}


def p4_dilution(reps: int = 1000) -> dict:
    """One phase under BHY (q 0.05), the REAL step_up and harmonic.

    m_base: Q3 2026's screen looks, from the pool. Every look is treated as
    SCORED (p ~ U(0,1) under the null). That is the generous case. Today 0
    looks carry a p-value (`q3_scored`), so the BHY verdict is empty whatever
    is admitted. The sim answers the question for the day screens carry p.

    T = 10 existing true edges. R1: estate measured, the 23 bg_passes over
    the loop's lifetime, scaled to one phase, about 10. Effect delta in
    {3, 4, 5} z-units, chosen a priori to span weak to strong.

    Added cells per scenario (R1: counted from the hunted universe in
    data/prospecting/bucket_cut_v1.json, 84 crypto / 81 US / 18 FX / 2 LSE
    = 185, at 5 intervals):
      S1 universe-wide: 4 x 185 x 5 = 3,700 cells. Mechanism-bearing ones
         are the S2 set; the rest are null by construction.
      S2 restricted (mechanism and data): lead_lag on 82 crypto alts x 5 =
         410; volume_spike on the 165 instruments with their own volume x 5
         = 825; aux_extreme on 81 US x 1d = 81; aux_trend on BTC and WBTC x
         1d = 2. Total 1,318.
      S3 = S2 plus CL-23: VRP on 3 cells (SPY proxy 1d, BTC and ETH 1d with
         DVOL), TS carry on 14 currency pairs x 1d, the low-vol basket on 2
         classes x 5 intervals = 10. Total +27.
    True-edge rate on mechanism-bearing new cells: the estate's measured
    pass yield, 23 / 20,179 = 0.00114 (D grade, bg_progress and bg_passes).
    A sensitivity runs at x5.
    """
    rng = np.random.default_rng(SEED + 4)
    meta = _phase_m_from_pool()
    m_base = meta["q3_looks"]
    T = 10
    q = 0.05
    adds = {"S0": (0, 0), "S1": (3700, 1318), "S2": (1318, 1318),
            "S3": (1345, 1345)}
    erfc = np.vectorize(math.erfc)
    rows = []
    for mult in (1, 5):
        pi = 0.00114 * mult
        for delta in (3.0, 4.0, 5.0):
            acc = {sc: [0.0, 0.0, 0.0] for sc in adds}
            for _ in range(reps):
                # COMMON RANDOM NUMBERS: one base phase per rep, shared by
                # every scenario, so a difference between scenarios is the
                # admission's and not the draw's.
                p_base = np.concatenate([
                    0.5 * erfc(rng.normal(delta, 1.0, T) / math.sqrt(2)),
                    rng.random(m_base - T)])
                n_true_mech = rng.binomial(1345, pi)
                z_new = rng.normal(delta, 1.0, n_true_mech)
                p_true_pool = 0.5 * erfc(z_new / math.sqrt(2)) if n_true_mech                     else np.empty(0)
                p_null_pool = rng.random(3700)
                # mechanism cells: S2 owns the first 1,318 of the 1,345; a
                # true new edge is placed uniformly over the mechanism cells
                pos = rng.permutation(1345)[:n_true_mech]
                for sc, (n_add, n_mech) in adds.items():
                    t_here = [k for k, ps in enumerate(pos) if ps < n_mech]
                    p_new_true = p_true_pool[t_here] if t_here else np.empty(0)
                    n_null = n_add - len(t_here)
                    p = np.concatenate([p_base[:T], p_new_true, p_base[T:],
                                        p_null_pool[:n_null]])
                    rej, _thr = step_up(p.tolist(), q=q, c=harmonic(len(p)))
                    rej = np.asarray(rej, dtype=int)
                    o = int((rej < T).sum())
                    nt = int(((rej >= T) & (rej < T + len(t_here))).sum())
                    false = len(rej) - o - nt
                    acc[sc][0] += o
                    acc[sc][1] += nt
                    acc[sc][2] += (false / len(rej)) if len(rej) else 0.0
            for sc, (n_add, _n_mech) in adds.items():
                o, nt, f = acc[sc]
                rows.append({"edge_rate_multiple": mult, "delta": delta,
                             "scenario": sc, "m": m_base + n_add,
                             "c_m": round(harmonic(m_base + n_add), 3),
                             "existing_edges_found": round(o / reps, 3),
                             "new_edges_found": round(nt / reps, 3),
                             "total_true": round((o + nt) / reps, 3),
                             "mean_fdp": round(f / reps, 4)})
    return {"phase_counts_from_pool": meta, "m_base": m_base, "T": T,
            "reps": reps, "rows": rows}


# ---------------------------------------------------------------- P5

def p5_vrp() -> dict:
    vix = read_series(INPUTS / "VIXCLS.csv")
    spy = read_series(REPO / "data" / "cache" / "SPY_US_daily.csv")
    dates = sorted(d for d in spy if d in vix)
    px = np.array([spy[d] for d in dates])
    r = np.diff(np.log(px))
    # align: r[i] is the return INTO dates[i+1]
    rv = np.full(len(dates), np.nan)
    for i in range(21, len(dates)):
        rv[i] = (r[i - 21:i] ** 2).sum() * 1e4          # %^2 per month
    iv = np.array([vix[d] ** 2 / 12.0 for d in dates])   # %^2 per month
    vrp = iv - rv
    h = 63
    xs, ys, ds = [], [], []
    i = 21
    while i + h < len(dates):
        xs.append(vrp[i])
        ys.append(math.log(px[i + h] / px[i]))
        ds.append(dates[i])
        i += h
    full = ols(xs, ys)
    mid = ds[len(ds) // 2]
    a = [k for k, d in enumerate(ds) if d < mid]
    b = [k for k, d in enumerate(ds) if d >= mid]
    first = ols([xs[k] for k in a], [ys[k] for k in a])
    second = ols([xs[k] for k in b], [ys[k] for k in b])
    replicates = bool(full["beta"] and full["beta"] > 0 and full["t"] > 2
                      and first["beta"] and first["beta"] > 0
                      and second["beta"] and second["beta"] > 0)
    # 21-day horizon, reading only
    xs21, ys21 = [], []
    i = 21
    while i + 21 < len(dates):
        xs21.append(vrp[i])
        ys21.append(math.log(px[i + 21] / px[i]))
        i += 21
    return {"sample": [dates[0], dates[-1]], "n_days": len(dates),
            "rv_basis": "sum of 21 squared daily log returns x 1e4 (BTZ use "
                        "5-minute RV; coarser, stated)",
            "returns_basis": "SPY adjusted close log return; no risk-free "
                             "deduction (stated)",
            "h63_full": full, "h63_first_half": first,
            "h63_second_half": second, "split_date": mid,
            "h21_full_reading_only": ols(xs21, ys21),
            "decision_D_P5": ("VRP may enter KK (published sign replicates "
                              "in both halves)" if replicates else
                              "VRP does NOT meet the KK line on SPY: KU at most"),
            "looks_spent": 1}


# ---------------------------------------------------------------- P6

def _month_ends(ser: dict) -> dict:
    out = {}
    for d in sorted(ser):
        out[d[:7]] = ser[d]
    return out


def p6_carry() -> dict:
    rates = {}
    for c in RATE_CODES:
        p = INPUTS / f"IR3TIB01{c}M156N.csv"
        if p.exists():
            rates[c] = {d[:7]: v for d, v in read_series(p).items()}
    fx = {}
    for c, ccy in CCY_OF.items():
        p = REPO / "data" / "cache" / f"USD{ccy}_FOREX_daily.csv"
        if p.exists():
            fx[c] = _month_ends(read_series(p))
    months = sorted(set().union(*[set(v) for v in fx.values()]))

    def prev(mo, k=1):
        y, m = int(mo[:4]), int(mo[5:7])
        m -= k
        while m <= 0:
            m += 12
            y -= 1
        return f"{y:04d}-{m:02d}"

    ts_spot, ts_int, xs_spot, xs_int = [], [], [], []
    ts_months = []
    for t in months[1:-1]:
        nxt = months[months.index(t) + 1]
        lag = prev(t)                          # PIT: rate of month t-1
        us = rates["US"].get(lag)
        if us is None:
            continue
        legs = []
        for c in fx:
            rc = rates.get(c, {}).get(lag)
            s0, s1 = fx[c].get(t), fx[c].get(nxt)
            if rc is None or s0 is None or s1 is None or s0 <= 0:
                continue
            spot_ccy = -math.log(s1 / s0)       # holding the foreign ccy vs USD
            carry = (rc - us) / 100.0 / 12.0    # monthly interest differential
            legs.append((carry, spot_ccy))
        if len(legs) < 6:
            continue
        # time-series carry, equal-weight over pairs: hold the higher yielder
        sp = [(1 if c > 0 else -1) * s for c, s in legs]
        it = [abs(c) for c, _ in legs]
        ts_spot.append(float(np.mean(sp)))
        ts_int.append(float(np.mean(it)))
        ts_months.append(t)
        # cross-sectional, long-only vs USD: hold the top-3 yielders, USD as
        # the funding numeraire. The interest leg is their carry over USD.
        top = sorted(legs, key=lambda x: -x[0])[:3]
        xs_spot.append(float(np.mean([s for _, s in top])))
        xs_int.append(float(np.mean([c for c, _ in top])))
    rng = np.random.default_rng(SEED + 6)

    def summ(x):
        x = np.asarray(x)
        lo, hi = stationary_bootstrap_ci(x, block=6, reps=4000, rng=rng)
        return {"n_months": len(x), "ann_mean": round(float(x.mean() * 12), 5),
                "ann_ci95": [round(lo * 12, 5), round(hi * 12, 5)],
                "nw_t_lag3": round(nw_t(x, 3), 3)}

    out = {"sample": [ts_months[0], ts_months[-1]] if ts_months else None,
           "pairs": sorted(CCY_OF[c] for c in fx),
           "gaps": ["SGD: no IR3TIB01 series on FRED",
                    "EZ and GB rates end 2026-01 on FRED; later months drop "
                    "those legs",
                    "CHF rates begin 1999-07, JPY 2002-04, MX 1997-01: legs "
                    "enter when their rate exists"],
           "ts_spot_component": summ(ts_spot),
           "ts_interest_component": summ(ts_int),
           "ts_total": summ(np.asarray(ts_spot) + np.asarray(ts_int)),
           "xs_top3_spot_component": summ(xs_spot),
           "xs_top3_interest_component": summ(xs_int),
           "xs_top3_total": summ(np.asarray(xs_spot) + np.asarray(xs_int)),
           "looks_spent": 2}
    lb_ts = out["ts_spot_component"]["ann_ci95"][0]
    lb_xs = out["xs_top3_spot_component"]["ann_ci95"][0]
    out["decision_D_P6"] = (
        "NO measurable premium survives swap-free: carry NOT admitted as KK"
        if (lb_ts <= 0 and lb_xs <= 0) else
        "a spot-only component survives in at least one form (KU candidate, "
        "his Sharia call)")
    return out


# ---------------------------------------------------------------- P7

def p7_milestone(on: str) -> dict:
    """The milestone, read from each relevant measure's OWN record, never
    from the scorer's readout. The F53 firewall
    (tests/test_f53_milestone_score.py) forbids an undeclared reader of the
    readout, because a done-measure reading that reaches a loop is a
    Goodhart surface. The one measure a route could ever reach is
    "repeatable paper outcome", whose own record is the T2 status (the same
    source the scorer reads). It is read here directly, with the floor
    stated as T-R3's 30 fills."""
    path = REPO / "data" / "tester" / "t2_status.json"
    if not path.exists():
        return {"t2_status": "absent"}
    t2 = json.loads(path.read_text(encoding="utf-8"))
    pools = {}
    for sid, st in (t2.get("status") or {}).items():
        pool = st.get("pool") or {}
        key = "|".join(map(str, pool.get("pool_key") or [])) or f"(own) {sid}"
        n = int(pool.get("pooled_n") or st.get("n_fills") or 0)
        pools[key] = max(pools.get(key, 0), n)
    lead = max(pools.items(), key=lambda kv: (kv[1], kv[0])) if pools else None
    return {"source": "data/tester/t2_status.json (measure 3's own record)",
            "as_of": t2.get("as_of"),
            "largest_pool": list(lead) if lead else None,
            "floor_T_R3": 30,
            "strategies_in_book": len(t2.get("status") or {}),
            "reading": "an admission adds cells to the hunt. A family enters "
                       "this record only through pass, then paper, then "
                       "matured fills, so on the day of admission no paper "
                       "pool moves. A new family also starts its own "
                       "family+venue pool at n=0, so it cannot lift the "
                       "leading pool toward 30"}


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--on", default="2026-10-09")
    ap.add_argument("--out", default="result.json")
    ap.add_argument("--part", default="all")
    args = ap.parse_args()
    if args.fetch:
        fetch()
        return
    manifest = json.loads((INPUTS / "inputs_manifest.json").read_text(
        encoding="utf-8"))
    for sid, rec in manifest["fetched_series"].items():
        p = INPUTS / f"{sid}.csv"
        if "sha256" in rec and sha256(p) != rec["sha256"]:
            raise SystemExit(f"{sid}: input changed since --fetch")
    result = {"run_on": args.on, "seed": SEED,
              "prereg_sha1": (OUT / "prereg_sha1.txt").read_text(
                  encoding="utf-8").strip(),
              "inputs_manifest": manifest}
    parts = {"P1_reconcile": lambda: p1_reconcile(args.on),
             "P2_prior_looks": p2_prior_looks,
             "P3_selection": p3_selection,
             "P4_dilution": p4_dilution,
             "P5_vrp": p5_vrp,
             "P6_carry": p6_carry,
             "P7_milestone": lambda: p7_milestone(args.on)}
    for k, fn in parts.items():
        if args.part in ("all", k):
            result[k] = fn()
            print(k, "done", flush=True)
    (OUT / args.out).write_text(json.dumps(result, indent=1, sort_keys=True),
                                encoding="utf-8")
    print("wrote", OUT / args.out)


if __name__ == "__main__":
    main()
