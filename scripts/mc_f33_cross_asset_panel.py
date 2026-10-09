"""F33 / CL-130 gate — one cross-asset panel, produced, contract-checked, fit pinned.

THREE SECTIONS, each answering a different question:

1. **PLANTS.** Ten defects of the class CL-130 is, each planted on the real
   path with a healthy twin that differs only by being healthy. A plant must
   go RED (the mechanism refuses or the defect is visible); its twin must stay
   GREEN. The verdict names how many plants actually RAN.

2. **SIMULATION — does the research claim hold in our own world?** A
   one-factor market with a planted stress regime (factor variance up, beta
   dispersion constant). For each world: the AUC with which each `rho_proxy`
   definition separates stress days from calm ones. Christie & Huang (1995)
   and Pollet & Wilson (2010) predict the variance ratio separates (AUC > 0.5)
   and negated raw dispersion anti-separates (AUC < 0.5). A one-factor model
   is an ASSUMPTION, stated; the gate measures the mechanism, not the market.

3. **REAL DATA.** The estimator fitted the loop's way on each panel: the
   held-out top-state shares, the `together` term's range, and the
   dislocation mass on named stress days. Recorded, not graded — it is the
   before/after the addendum reports.

Usage:
    python scripts/mc_f33_cross_asset_panel.py            # writes the artifact
    python scripts/mc_f33_cross_asset_panel.py --no-write
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402

OUT = REPO / "artifacts" / "mc_f33_cross_asset_panel.json"

R24 = {
    "red": ["P1 retired CSV read as a panel", "P2 VIX in decimals",
            "P3 negated dispersion as rho", "P4 another definition id",
            "P5 fit on 60% of a growing panel", "P6 bar-only restart guard",
            "P7 scorer pooling two definitions", "P8 non-reproducing seam",
            "P9 fetch-day bar emitted", "P10 thin cross-section ends silently"],
    "green": ["each plant's twin: the produced, conforming, pinned path"],
    "same_path": "validate / C.fit / recorded_bars / score_recorded_calls / "
                 "extend, called on the planted and the healthy input alike",
    "seeds": {"fixed": [7, 11], "fresh": "sha256 of the run day"},
}

#: Named stress days for the real-data table. R1 — chosen a priori: widely
#: documented US equity stress episodes inside the frozen history's span.
EVENTS = {"2011-08-08": "US downgrade", "2015-08-24": "China devaluation",
          "2018-02-05": "Volmageddon", "2018-12-24": "Dec-2018 selloff",
          "2020-03-16": "COVID crash", "2022-06-13": "2022 CPI shock",
          "2024-08-05": "yen carry unwind"}


def _seed_of(day: str) -> int:
    """Fresh seed from the run day — sha256, never `hash()` (salted per
    process; the L09 gate paid for that)."""
    return int(hashlib.sha256(day.encode()).hexdigest()[:8], 16)


def _days(n, start="2024-01-01"):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(seed, n_names=80, n_days=330):
    rng = random.Random(seed)
    days = _days(n_days)
    prices = {}
    for k in range(n_names):
        px, s = 100.0, {}
        for d in days:
            px *= 1.0 + rng.gauss(0.0003, 0.012)
            s[d] = px
        prices[f"N{k:03d}"] = s
    vix = {d: 15.0 + 5.0 * rng.random() for d in days}
    vxv = {d: vix[d] * (1.02 + 0.1 * rng.random()) for d in days}
    names = sorted(prices)
    return days, prices, (lambda d: names), vix, vxv


def _refused(fn) -> bool:
    try:
        fn()
    except P.PanelContractBroken:
        return True
    return False


# --------------------------------------------------------------- 1. plants

def plants(seed: int) -> list:
    import cross_asset_loop as L
    out = []

    def rec(name, red, green, detail=""):
        out.append({"plant": name, "seed": seed, "red": bool(red),
                    "twin_green": bool(green), "detail": detail})

    csv_rows = {r["ts"]: {k: float(v) for k, v in r.items() if k != "ts"}
                for r in csv.DictReader(P.RETIRED_PROXY_CSV.open(encoding="utf-8"))}
    hist = P.frozen_history()
    good = P.document(hist, built_through=max(hist))
    rec("P1 retired CSV read as a panel",
        _refused(lambda: P.validate(csv_rows)), not _refused(lambda: P.validate(good)))

    rng = random.Random(seed)
    day = rng.choice(sorted(hist))

    def with_row(change):
        h = {d: dict(r) for d, r in hist.items()}
        change(h[day])
        return P.document(h, built_through=max(h))
    rec("P2 VIX in decimals",
        _refused(lambda: P.validate(with_row(lambda r: r.update(vix=r["vix"] / 100)))),
        not _refused(lambda: P.validate(with_row(lambda r: None))), day)
    rec("P3 negated dispersion as rho",
        _refused(lambda: P.validate(with_row(lambda r: r.update(rho_proxy=-0.0089)))),
        not _refused(lambda: P.validate(with_row(lambda r: None))), day)
    other = dict(good, definition="PANEL-R0")
    rec("P4 another definition id",
        _refused(lambda: P.validate(other)), not _refused(lambda: P.validate(good)))

    # P5: the old rule refits on 60% of whatever exists; the panel grows.
    ds = sorted(hist)
    grown = dict(hist)
    last = dt.date.fromisoformat(ds[-1])
    for k in range(1, 1 + rng.randint(40, 120)):
        grown[(last + dt.timedelta(days=k)).isoformat()] = dict(hist[ds[-1 - k % 50]])

    def fit_old(panel):
        d = sorted(panel)
        cut = int(len(d) * 0.6)
        return C.fit({x: panel[x] for x in d[:cut]}, fit_input_span_end=d[cut - 1],
                     recorded_at=d[cut - 1], effective_from=d[cut],
                     decided_by="gate", decision_basis="plant").parameters

    def fit_pinned(panel):
        return C.fit(panel, fit_input_span_end=P.FIT_SPAN_END,
                     recorded_at=P.FIT_SPAN_END, effective_from=P.EFFECTIVE_FROM,
                     decided_by="gate", decision_basis="twin").parameters
    rec("P5 fit on 60% of a growing panel",
        fit_old(hist) != fit_old(grown), fit_pinned(hist) == fit_pinned(grown),
        f"{len(grown) - len(hist)} days appended")

    with tempfile.TemporaryDirectory() as td:
        log = pathlib.Path(td) / "calls.jsonl"
        bars = rng.sample(ds[-400:], 30)
        log.write_text("".join(json.dumps({"as_of_bar": b, "declared_regime":
                                           "RISK_ON_TREND", "fragility": {"x": 1}}) + "\n"
                               for b in bars), encoding="utf-8")
        old = L.recorded_bars(log)
        new = L.recorded_bars(log, definition=L.DEFINITION)
        rec("P6 bar-only restart guard", len(old) == 30, len(new) == 0,
            "legacy rows read as the new definition's when keyed on the bar")

    legacy = [{"as_of_bar": d, "declared_regime": "RISK_ON_TREND",
               "fragility": {"p_exit_within_5": 0.2, "basis": "MODEL"},
               "forecast_5": {"candidate": {"RISK_ON_TREND": 1.0},
                              "climatology": {"RISK_ON_TREND": 1.0}}}
              for d in ds[-40:]]
    rec("P7 scorer pooling two definitions",
        L.score_recorded_calls(legacy)["n_scored"] > 0,
        L.score_recorded_calls(legacy, definition=L.DEFINITION)["n_scored"] == 0)

    days, prices, members, vix, vxv = _world(seed)
    h = P.compute_rows(prices, members, days[:300], vix=vix, vxv=vxv, curve={})
    noisy = {t: {d: v * (1 + rng.gauss(0, 0.02)) for d, v in s.items()}
             for t, s in prices.items()}
    bad = P.extend(h, prices=noisy, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    ok = P.extend(h, prices=prices, members_on=members, vix=vix, vxv=vxv,
                  curve={}, fetched_on=days[-1])
    rec("P8 non-reproducing seam", bool(bad["refused"]) and bad["added"] == 0,
        ok["refused"] is None and ok["added"] > 0)

    k = rng.randint(305, 325)
    r9 = P.extend(h, prices=prices, members_on=members, vix=vix, vxv=vxv,
                  curve={}, fetched_on=days[k])
    rec("P9 fetch-day bar emitted",
        days[k] in {d for d in prices[next(iter(prices))] if d <= days[k]},
        days[k] not in r9["rows"] and r9["built_through"] == days[k - 1],
        "the plant is that a bar dated the fetch day EXISTS in the series")

    cut = rng.randint(303, 320)
    thin = {t: (dict(s) if i < 40 else {d: v for d, v in s.items() if d < days[cut]})
            for i, (t, s) in enumerate(sorted(prices.items()))}
    r10 = P.extend(h, prices=thin, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    silent = P.compute_rows(thin, members, days[cut - 1:cut + 1], vix=vix,
                            vxv=vxv, curve={})
    rec("P10 thin cross-section ends silently", days[cut] not in silent,
        bool(r10.get("stopped")) and r10["built_through"] == days[cut - 1])
    return out


# ----------------------------------------------------------- 2. simulation

def _auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def simulate(seed: int, worlds: int = 40, names: int = 200, days: int = 250,
             idio_stress: float = 1.5) -> dict:
    """One-factor world: r_i = beta_i * f + e_i. In stress, factor vol x3 and
    idiosyncratic vol x1.5 — correlation rises, as Pollet & Wilson document.
    R1 — the multipliers are CHOSEN A PRIORI to make stress a correlation
    event, which is what the state claims to detect; the gate tests whether
    each statistic SEES that, not whether markets look like this.

    `idio_stress` is the idiosyncratic-vol multiplier in stress. At 1.5 the
    dispersion result is driven largely by that assumption (dispersion across
    200 names is close to the idiosyncratic std), so the gate ALSO runs 1.0 —
    idiosyncratic vol unchanged — where dispersion can move only through the
    beta channel. The claim is accepted only if it holds in both."""
    rng = random.Random(seed)
    a_i, a_r = [], []
    for _ in range(worlds):
        betas = [rng.gauss(1.0, 0.35) for _ in range(names)]
        stress = [False] * days
        s = rng.randint(30, days - 60)
        for j in range(s, s + rng.randint(15, 40)):
            stress[j] = True
        ri, rr = [], []
        for j in range(days):
            fv, ev = (0.03, 0.02 * idio_stress) if stress[j] else (0.01, 0.02)
            f = rng.gauss(0, fv)
            rets = [b * f + rng.gauss(0, ev) for b in betas]
            k = len(rets)
            m = sum(rets) / k
            msq = sum(x * x for x in rets) / k
            ri.append(m * m / msq if msq > 0 else 0.0)
            rr.append(-math.sqrt(max(msq - m * m, 0.0)))
        a_i.append(_auc(ri, stress))
        a_r.append(_auc(rr, stress))
    a_i.sort()
    a_r.sort()
    return {"seed": seed, "worlds": worlds, "idio_stress": idio_stress,
            "variance_ratio_auc_median": a_i[len(a_i) // 2],
            "variance_ratio_auc_min": a_i[0],
            "negated_dispersion_auc_median": a_r[len(a_r) // 2],
            "negated_dispersion_auc_max": a_r[-1]}


# ------------------------------------------------------------ 3. real data

def real_data() -> dict:
    csvp = {r["ts"]: {k: float(v) for k, v in r.items() if k != "ts"}
            for r in csv.DictReader(P.RETIRED_PROXY_CSV.open(encoding="utf-8"))}
    out = {}
    for name, panel in (("retired_csv", csvp), (P.DEFINITION, P.frozen_history())):
        ds = sorted(panel)
        cut = int(len(ds) * 0.6)
        # PINNED to CROSS-1 by F40 (CL-137, 2026-10-08): this table is the
        # evidence addendum 638 cites (DISLOCATION 33.1% vs 1.0%), measured on
        # CROSS-1's absolute scales, and it stays reproducible as such — the
        # same reason this fold kept `mc_f11_regime_modules.py` on the retired
        # record. The CROSS-2 table is `mc_f40_cross_asset_scales.py`'s.
        p = C.fit(panel, fit_input_span_end=ds[cut - 1], recorded_at=ds[cut - 1],
                  effective_from=ds[cut], decided_by="gate",
                  decision_basis="the loop's own 60% rule",
                  model_version=C.CROSS_1).parameters
        held, top, together = ds[cut:], {}, []
        for d in held:
            dist, _ = C._distribute(panel[d], p)
            t = max(dist, key=dist.get)
            top[t] = top.get(t, 0) + 1
            together.append(C._soft(panel[d]["rho_proxy"], p["rho_high"], scale=0.30))
        together.sort()
        ev = {}
        for e, label in EVENTS.items():
            near = [d for d in ds if d >= e][:1]
            if near:
                dist, _ = C._distribute(panel[near[0]], p)
                ev[label] = round(dist["HIGH_VOLATILITY_DISLOCATION"], 3)
        out[name] = {"rows": len(ds), "fit_span_end": ds[cut - 1],
                     "held_out_top_share": {k: round(v / len(held), 4)
                                            for k, v in sorted(top.items())},
                     "together_p5_p95": [round(together[len(together) // 20], 3),
                                         round(together[-len(together) // 20], 3)],
                     "dislocation_mass_on_named_days": ev}
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    run_day = dt.date.today().isoformat()      # the fresh seed's source only
    seeds = list(R24["seeds"]["fixed"]) + [_seed_of(run_day)]
    rows = [r for s in seeds for r in plants(s)]
    sims = [simulate(s, idio_stress=m) for s in seeds for m in (1.5, 1.0)]
    real = real_data()
    ran = len(rows)
    reds = sum(r["red"] for r in rows)
    greens = sum(r["twin_green"] for r in rows)
    sim_ok = all(s["variance_ratio_auc_median"] > 0.5 > s["negated_dispersion_auc_median"]
                 for s in sims)
    green = ran > 0 and reds == ran and greens == ran and sim_ok
    verdict = (f"{'GREEN' if green else 'RED'} — {reds} of {ran} plant runs RED, "
               f"{greens} of {ran} twins GREEN, over {len(seeds)} seeds; "
               f"simulation {'confirms' if sim_ok else 'DOES NOT confirm'} the "
               "variance ratio separates stress and negated dispersion anti-separates")
    for r in rows:
        if not (r["red"] and r["twin_green"]):
            print(f"  !! {r['plant']} seed {r['seed']}: red={r['red']} "
                  f"twin_green={r['twin_green']} {r['detail']}")
    print(verdict)
    for s in sims:
        print(f"  sim seed {s['seed']} idio x{s['idio_stress']}: variance ratio AUC median "
              f"{s['variance_ratio_auc_median']:.3f} (min {s['variance_ratio_auc_min']:.3f}); "
              f"negated dispersion median {s['negated_dispersion_auc_median']:.3f} "
              f"(max {s['negated_dispersion_auc_max']:.3f})")
    for k, v in real.items():
        print(f"  {k}: held-out top-state {v['held_out_top_share']}, together "
              f"p5..p95 {v['together_p5_p95']}")
    if "--no-write" not in argv:
        OUT.write_text(json.dumps({"verdict": verdict, "seeds": seeds,
                                   "fixed_seed_rows": [r for r in rows
                                                       if r["seed"] in R24["seeds"]["fixed"]],
                                   "fresh_seed_rows": [r for r in rows
                                                       if r["seed"] not in R24["seeds"]["fixed"]],
                                   "simulation": sims, "real_data": real},
                                  indent=1, sort_keys=True), encoding="utf-8")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
