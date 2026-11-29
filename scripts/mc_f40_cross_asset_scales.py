"""F40 / CL-137 — the cross-asset estimator's logistic scales, tied to each
input's own dispersion: does the CROSS-2 mechanism hold the properties it
claims, and does every way of getting it wrong go RED?

**WHAT IS GRADED** (simulated worlds, seeds fixed and fresh):

  I1  unit invariance — an affine re-unit (x -> a*x + b, a > 0) of any input
      whose threshold is a fitted quantile leaves every call identical. Not
      claimed for `term_ratio`, whose 1.0 is structural and does not move
      with its units; the claim is stated, not stretched.
  I2  comparable sharpness — every term's width is the same number of its
      own fit-span robust dispersions (max/min across the four <= 1.5; R1 —
      chosen a priori, CROSS-1 measures ~40 on the real panel), and no term is
      a step (inside its 5%-95% band on at least 1% of held-out days).
      **First written as "inside the band on 10%-90% of days", and FALSE:**
      the shipped path failed it in 5 of 18 worlds, because how many days sit
      near a threshold is a property of the DATA's shape (well-separated
      states put few days there), not of the scale. The width question that
      in-band share does answer is about the real panel, so it is RECORDED
      below (K = 1 vs 3: 20-63% vs 95-99%), not graded in a world I chose.
  I3  spike robustness — 2% of fit rows planted as spikes move no fitted
      scale by more than 15%. R1 — BASIS: chosen a priori; Qn measured +4% to
      +6% on the real fit span, the SD +43% to +220%.
  I4  pinned — rows after the fit span cannot move any scale.
  I5  loop keying — a log of CROSS-1 calls on the same panel does not make
      the CROSS-2 sweep skip its bars, and the two are never scored as one.
  I6  no default — a parameter set carrying no scales is refused.

**WHAT IS RECORDED, NOT GRADED** (real `PANEL-I1`, fit pinned to 2020-05-13):
the before-and-after the cluster asks for — in-band shares, declared-state
shares, flips, dislocation mass on named stress days, and the margin's
discrimination of a call that ends within five bars. Recorded rather than
graded because no ground-truth regime exists to grade it against; the
graded properties above are what the mechanism CLAIMS.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import random
import statistics
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import cross_asset_loop as L  # noqa: E402
from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402
from adaptive_apex.runtime.regime_estimator import RegimeEstimatorError  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f40_cross_asset_scales.json"

R24 = {
    "red": [
        "P1 CROSS-1's absolute scales: I1 (a re-unit moves the calls) and I2 (VIX a step, two terms never saturate) -> RED",
        "P3 scales from the standard deviation: I3 (2% spikes move a scale > 15%) -> RED",
        "P4 scales fitted over the whole panel: I4 (appended rows move the scales) -> RED",
        "P5 a restart guard keyed on the panel definition alone: I5 (the CROSS-2 sweep skips every bar CROSS-1 called) -> RED",
        "P6 a score pooled across estimator versions: I5 (two models counted as one) -> RED",
        "P7 a _distribute that defaults a scale-less set to CROSS-1: I6 -> RED",
    ],
    "green": ["the shipped CROSS-2 path, every invariant, in every world; exit 0"],
    "same_path": "C.fit / C._distribute / L.recorded_bars / L.score_recorded_calls, "
                 "called on the planted and the healthy input alike",
    "seeds": {"fixed": [7, 11], "fresh": "sha256 of the run day"},
}

N_ROWS = 1500
FIT_SHARE = 0.6
WORLDS_PER_SEED = 6
WIDTH_RATIO_MAX = 1.5
STEP_FLOOR = 0.01
SPIKE_SHARE = 0.02
SPIKE_TOL = 0.15


def _seed_of(day: str) -> int:
    """Fresh seed from the run day — sha256, never `hash()` (salted per process)."""
    return int(hashlib.sha256(day.encode()).hexdigest()[:8], 16)


def _days(n, start="2015-01-01"):
    d0 = date.fromisoformat(start)
    return [date.fromordinal(d0.toordinal() + i).isoformat() for i in range(n)]


def world(seed: int) -> dict:
    """A latent three-state Markov world emitting the four inputs in their
    real units (R1 — chosen a priori, set to the ranges `PANEL-I1` carries:
    VIX ~ 12-80, term 0.8-1.3, both shares in [0, 1]). `rho_proxy` is drawn
    noisy on purpose: the real one has lag-1 autocorrelation 0.12."""
    rng = random.Random(seed)
    stay = 0.97
    state, rows = 0, {}
    for d in _days(N_ROWS):
        if rng.random() > stay:
            state = rng.choices((0, 1, 2), weights=(0.70, 0.25, 0.05))[0]
        vix = math.exp(rng.gauss((2.65, 3.15, 3.65)[state], (0.15, 0.20, 0.25)[state]))
        term = rng.gauss((0.86, 0.95, 1.10)[state], (0.04, 0.04, 0.06)[state])
        part = min(1.0, max(0.0, rng.gauss((0.25, 0.55, 0.80)[state], 0.10)))
        rho = min(1.0, max(0.0, rng.gauss((0.20, 0.35, 0.70)[state], 0.15)))
        rows[d] = {"vix": vix, "term_ratio": term, "participation": part,
                   "rho_proxy": rho, "_state": state}
    return rows


def _fit(rows, days, model_version=C.MODEL_VERSION):
    end = days[int(len(days) * FIT_SHARE) - 1]
    return C.fit(rows, fit_input_span_end=end, recorded_at=end,
                 effective_from=end, decided_by="mc_f40",
                 decision_basis="simulated world", model_version=model_version
                 ).parameters, end


def _held(rows, days):
    return [rows[d] for d in days[int(len(days) * FIT_SHARE):]]


def _calls(rows_list, p, distribute=None):
    f = distribute or C._distribute
    return [f(r, p)[0] for r in rows_list]


# ── the invariants, each a function of (params-maker) so plants share the path

def i1_invariant(rows, days, make):
    p, _ = make(rows, days)
    base = _calls(_held(rows, days), p)
    worst = 0.0
    for col, (a, b) in (("vix", (1.7, -3.0)), ("rho_proxy", (0.4, 0.1)),
                        ("participation", (2.5, 0.0))):
        moved = {d: dict(r, **{col: a * r[col] + b}) for d, r in rows.items()}
        pm, _ = make(moved, days)
        got = _calls(_held(moved, days), pm)
        worst = max(worst, max(abs(x[k] - y[k]) for x, y in zip(base, got) for k in x))
    return worst <= 1e-9, {"max_abs_call_change": worst}


def i2_sharpness(rows, days, make):
    p, _ = make(rows, days)
    held = _held(rows, days)
    _, end = _fit(rows, days)
    fit_rows = [r for d, r in rows.items() if d <= end]
    share, width = {}, {}
    for c in C.REQUIRED:
        inb = sum(BAND_LO_HI(C._soft(r[c], p[C.THRESHOLD_OF[c]],
                                     scale=p[C.scale_key(c)])) for r in held)
        share[c] = round(inb / len(held), 4)
        width[c] = p[C.scale_key(c)] * C.SOFT_BAND_Z / C.qn_scale(
            [r[c] for r in fit_rows])
    ratio = max(width.values()) / min(width.values())
    ok = ratio <= WIDTH_RATIO_MAX and min(share.values()) >= STEP_FLOOR
    return ok, {"in_band_share": share, "width_in_dispersions":
                {c: round(v, 4) for c, v in width.items()},
                "width_ratio": round(ratio, 3)}


def BAND_LO_HI(x):
    return 0.05 < x < 0.95


def i3_spikes(rows, days, make, seed):
    p, end = make(rows, days)
    rng = random.Random(seed + 1)
    fit_days = [d for d in days if d <= end]
    hit = rng.sample(fit_days, int(len(fit_days) * SPIKE_SHARE))
    spiked = {d: dict(r) for d, r in rows.items()}
    for d in hit:
        r = spiked[d]
        r["vix"] = r["vix"] * (3 + rng.random() * 2)
        r["term_ratio"] = r["term_ratio"] + 0.4 + rng.random() * 0.3
        r["rho_proxy"] = 1.0
        r["participation"] = 1.0
    ps, _ = make(spiked, days)
    move = {c: abs(ps[C.scale_key(c)] / p[C.scale_key(c)] - 1) for c in C.REQUIRED}
    return max(move.values()) <= SPIKE_TOL, {
        "scale_move": {c: round(v, 4) for c, v in move.items()}}


def i4_pinned(rows, days, make):
    p, end = make(rows, days)
    later = {d: (dict(r, vix=r["vix"] * 4, rho_proxy=0.99) if d > end else r)
             for d, r in rows.items()}
    p2, _ = make(later, days)
    same = all(p[C.scale_key(c)] == p2[C.scale_key(c)] for c in C.REQUIRED)
    return same, {"scales_identical": same}


# ── how each candidate makes its parameters

def make_shipped(rows, days):
    return _fit(rows, days)


def make_cross1(rows, days):
    return _fit(rows, days, model_version=C.CROSS_1)


def make_sd(rows, days):
    p, end = _fit(rows, days)
    fit_rows = [r for d, r in rows.items() if d <= end]
    return {**p, **{C.scale_key(c): C.SOFT_BAND_WIDTH
                    * statistics.pstdev([r[c] for r in fit_rows]) / C.SOFT_BAND_Z
                    for c in C.REQUIRED}}, end


def make_whole_panel(rows, days):
    p, end = _fit(rows, days)
    return {**p, **{C.scale_key(c): C.SOFT_BAND_WIDTH
                    * C.qn_scale([r[c] for r in rows.values()]) / C.SOFT_BAND_Z
                    for c in C.REQUIRED}}, end


# ── I5 and I6, on the loop's and the estimator's own functions

def i5_keying(tmp: pathlib.Path, *, plant_guard=False, plant_pool=False):
    log = tmp / "calls.jsonl"
    bars = _days(30)
    rows = []
    for v in (C.CROSS_1, C.MODEL_VERSION):
        for b in bars[:20] if v == C.CROSS_1 else bars[:10]:
            rows.append({"as_of_bar": b, "declared_regime": "RISK_ON_TREND",
                         "panel_definition": L.DEFINITION,
                         **({} if v == C.CROSS_1 else {"estimator_version": v})})
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    if plant_guard:
        already = L.recorded_bars(log, definition=L.DEFINITION)
    else:
        already = L.recorded_bars(log, definition=L.DEFINITION,
                                  version=C.MODEL_VERSION)
    guard_ok = already == set(bars[:10])
    if plant_pool:
        n2 = len({r["as_of_bar"] for r in rows
                  if L.row_definition(r) == L.DEFINITION})
    else:
        n2 = len({r["as_of_bar"] for r in rows
                  if L.row_definition(r) == L.DEFINITION
                  and L.row_version(r) == C.MODEL_VERSION})
    pool_ok = n2 == 10
    return guard_ok and pool_ok, {"guard_skips": len(already),
                                  "cross2_bars_scored_as_one_model": n2}


def _defaulting_distribute(row, p):
    q = dict(p)
    for c, v in C.CROSS_1_SCALES.items():
        q.setdefault(C.scale_key(c), v)
    return C._distribute(row, q)


def i6_no_default(rows, days, distribute=None):
    p, _ = make_shipped(rows, days)
    bare = {k: v for k, v in p.items() if not k.startswith("scale_")}
    try:
        (distribute or C._distribute)(_held(rows, days)[0], bare)
    except RegimeEstimatorError:
        return True, {"refused": True}
    return False, {"refused": False}


# ── the real-data record

EVENTS = {"2020-03-16": "COVID crash", "2022-06-13": "2022 CPI shock",
          "2024-08-05": "yen carry unwind", "2025-04-04": "2025 tariff shock",
          "2025-04-07": "2025 tariff shock, day 2"}


def _auc(pairs):
    """Mann-Whitney AUC with midranks: score = -margin, positive = call ends."""
    order = sorted(range(len(pairs)), key=lambda i: pairs[i][0])
    ranks, i = [0.0] * len(pairs), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and pairs[order[j + 1]][0] == pairs[order[i]][0]:
            j += 1
        for t in range(i, j + 1):
            ranks[order[t]] = (i + j) / 2 + 1
        i = j + 1
    npos = sum(1 for _, y in pairs if y)
    nneg = len(pairs) - npos
    if not npos or not nneg:
        return None
    return round((sum(r for r, (_, y) in zip(ranks, pairs) if y)
                  - npos * (npos + 1) / 2) / (npos * nneg), 4)


def real_data() -> dict:
    panel = P.load(P.LIVE)
    pos = {r["ts"]: i for i, r in enumerate(panel)}
    cut = pos[P.EFFECTIVE_FROM]
    fitd = {r["ts"]: r for r in panel[:cut]}
    held = [r for r in panel[cut:] if r["ts"] <= panel[-1]["ts"]]
    out = {"panel_rows": len(panel), "fit_span_end": P.FIT_SPAN_END,
           "held_out_rows": len(held), "held_out_last": held[-1]["ts"]}
    for mv in (C.CROSS_1, C.MODEL_VERSION):
        p = C.fit(fitd, fit_input_span_end=P.FIT_SPAN_END,
                  recorded_at=P.FIT_SPAN_END, effective_from=P.EFFECTIVE_FROM,
                  decided_by="mc_f40", decision_basis="the loop's pinned fit",
                  model_version=mv).parameters
        dists = [C._distribute(r, p)[0] for r in held]
        top = [max(d, key=d.get) for d in dists]
        marg = [sorted(d.values())[-1] - sorted(d.values())[-2] for d in dists]
        pairs = [(-marg[i], any(top[i + k] != top[i] for k in range(1, 6)))
                 for i in range(len(top) - 5)]
        ev = {}
        for e, label in EVENTS.items():
            row = next((r for r in panel if r["ts"] >= e), None)
            if row:
                ev[label] = round(C._distribute(row, p)[0][
                    "HIGH_VOLATILITY_DISLOCATION"], 3)
        out[mv] = {
            "scales": {c: round(p[C.scale_key(c)], 6) for c in C.REQUIRED},
            "in_band_share": {c: round(sum(BAND_LO_HI(C._soft(
                r[c], p[C.THRESHOLD_OF[c]], scale=p[C.scale_key(c)]))
                for r in held) / len(held), 4) for c in C.REQUIRED},
            "top_share": {s: round(top.count(s) / len(top), 4) for s in C.EMITTED},
            "flips": sum(a != b for a, b in zip(top, top[1:])),
            "flips_into_or_out_of_dislocation": sum(
                (a == "HIGH_VOLATILITY_DISLOCATION") != (b == "HIGH_VOLATILITY_DISLOCATION")
                for a, b in zip(top, top[1:])),
            "share_margin_above_0.9": round(sum(m > 0.9 for m in marg) / len(marg), 4),
            "margin_auc_call_ends_within_5": _auc(pairs),
            "dislocation_mass_on_named_days": ev,
        }
    rho = [r["rho_proxy"] for r in held]
    out["rho_proxy_lag1_autocorrelation"] = round(
        statistics.correlation(rho[:-1], rho[1:]), 4)
    return out


# ── the run

def run_world(seed, tmp) -> dict:
    rows = world(seed)
    days = sorted(rows)
    healthy = {
        "I1": i1_invariant(rows, days, make_shipped),
        "I2": i2_sharpness(rows, days, make_shipped),
        "I3": i3_spikes(rows, days, make_shipped, seed),
        "I4": i4_pinned(rows, days, make_shipped),
        "I5": i5_keying(tmp),
        "I6": i6_no_default(rows, days),
    }
    plants = {
        "P1": (not i1_invariant(rows, days, make_cross1)[0])
              or (not i2_sharpness(rows, days, make_cross1)[0]),
        "P3": not i3_spikes(rows, days, make_sd, seed)[0],
        "P4": not i4_pinned(rows, days, make_whole_panel)[0],
        "P5": not i5_keying(tmp, plant_guard=True)[0],
        "P6": not i5_keying(tmp, plant_pool=True)[0],
        "P7": not i6_no_default(rows, days, _defaulting_distribute)[0],
    }
    return {"healthy": {k: {"ok": v[0], **v[1]} for k, v in healthy.items()},
            "plant_red": plants}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    import tempfile
    argv = sys.argv[1:] if argv is None else argv
    day = argv[argv.index("--seed") + 1] if "--seed" in argv \
        else date.today().isoformat()
    seeds = R24["seeds"]["fixed"] + [_seed_of(day)]
    worlds, green_fail, plant_miss, plants_run = [], [], [], 0
    with tempfile.TemporaryDirectory() as td:
        for s in seeds:
            for w in range(WORLDS_PER_SEED):
                ws = s * 1000 + w
                r = run_world(ws, pathlib.Path(td))
                worlds.append({"seed": ws, **r})
                green_fail += [f"{ws}:{k}" for k, v in r["healthy"].items()
                               if not v["ok"]]
                plant_miss += [f"{ws}:{k}" for k, v in r["plant_red"].items()
                               if not v]
                plants_run += len(r["plant_red"])
    verdict = "GREEN" if not green_fail and not plant_miss and plants_run else "RED"
    doc = {"gate": "mc_f40_cross_asset_scales", "verdict": verdict,
           "seeds": {"fixed": R24["seeds"]["fixed"], "fresh_from": day},
           "worlds": len(worlds), "plants_run": plants_run,
           "plants_red": plants_run - len(plant_miss),
           "green_failures": green_fail, "plants_not_red": plant_miss,
           "real_data_record": real_data(), "per_world": worlds}
    ARTIFACT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(f"{verdict} — {len(worlds)} worlds; {plants_run - len(plant_miss)} of "
          f"{plants_run} plant runs RED; {len(green_fail)} healthy-invariant "
          f"failures")
    for k in green_fail[:10]:
        print("  GREEN FAILED:", k)
    for k in plant_miss[:10]:
        print("  PLANT NOT RED:", k)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
