"""F49 / CL-149 gate: the cross-asset co-movement input is a WINDOW, and the
window is the one the evidence chose.

WHAT IS GRADED (planted worlds with a KNOWN state)
===================================================
A one-factor world r_i = b_i f + e_i whose factor share of variance switches
between a calm and a co-moving state (persistent Markov chain), with
clustered volatility (GARCH(1,1)), Student-t(4) factor shocks, and SHOCK days:
inside the calm state, one day's factor return drawn at several standard
deviations while the state does NOT change — the August-2024 shape, where one
day moved together inside a market that had been moving apart. Eight world
variants (`VARIANTS`) are the break test of the choice: idiosyncratic volatility
that does or does not track the factor's, larger shocks, a narrower gap between
the states, short states, a thin cross-section, idiosyncratic dispersion days,
and no shocks at all.

Every check runs the SHIPPED code — `cross_asset_panel.derive_i2`, `validate`,
`i2_path_for`, `sync_i2`, the loop's `load_panel` and `recorded_bars` — on the
planted and the healthy input alike.

  I1 DISCRIMINATION   at a threshold fixed so 5% of calm, non-shock days in
                      the first half fire (Basseville & Nikiforov's criterion:
                      power at a fixed false-alarm rate), the shipped statistic
                      is above it on MORE co-moving days in the second half
                      than the same-day ratio — POOLED over a seed's eight
                      worlds, as I2 is. Each world's counts are RECORDED in the
                      artifact, not graded (CL-582).
  I2 FORM             at the CONSUMER'S threshold — the 0.80 quantile over the
                      fit half, which is where `cross_asset_regime.fit` puts
                      `rho_high` — and POOLED over a seed's eight worlds, it
                      fires on FEWER shock days than a ratio of sums over the
                      same window. Graded per seed, not per world.
  I3 DERIVATION       an I2 document whose `rho_proxy` is anything but the
                      trailing mean of `rho_day` is refused by `validate`,
                      though every value is inside its range.
  I4 WARM-UP          the first RHO_WINDOW - 1 days are DROPPED, never averaged
                      over fewer days under the same name.
  I5 POINT-IN-TIME    appending later rows never moves an earlier value, AND
                      the newest day of any prefix has a value computed from
                      that prefix alone — a reader can emit today.
  I6 KEYING           the loop refuses an I1 document, and the I2 sweep is not
                      skipped as "already recorded" by I1 calls on the log.
  I7 REDIRECT         a redirected I1 never writes I2 into the real data folder.

WHAT IS RECORDED, NOT GRADED (the real panel, fit pinned to 2020-05-13)
=======================================================================
`real_data()`: lag-1 autocorrelation of the co-movement input on I1 and I2,
DISLOCATION flips and blips under CROSS-2 on each, the named stress events,
and the BEFORE-AND-AFTER on the calls the loop has recorded — the I1 / CROSS-2
calls on the live log against the calls I2 / CROSS-2 makes on the same bars.
TWO OF THIS GATE'S OWN FIRST INVARIANTS WERE FALSE, found by running it:
  * I2 first compared shock-firing at a FIXED 5% false-alarm rate, per world.
    That is a different claim from the one measured (the 80th percentile), and
    with ~9 shock days a world it is noise: the shipped statistic fired less
    in 11 of 21 worlds, equally in 5, more in 5. Restated at the consumer's
    threshold and pooled per seed (57-78 shock days), where it was measured.
  * I5 first asked only that earlier values not move on append; a centred
    window that drops its last two days passes that by construction (P5 was
    not RED in 24 of 24 worlds). Point-in-time also means today is emittable.
  * I1 was graded per WORLD (CL-582, found by a fresh seed: 2026-11-06's world
    2084593852001, `idio_const`). Across 302 run-day seeds the shipped input
    beats the same-day ratio in every variant at the median, but a single world
    (~14 co-moving spells in its test half) loses on 30 of 2,416 worlds, and 30
    of 302 run days carried at least one: a gate reading red one day in ten on
    a healthy input. Restated pooled per seed (0 of 300 red), and given a
    plant that is not red by identity: P8, the input read 40 rows stale.
    `research/R-CL582-f49-i1-per-world.md` carries the sweep.

The selection evidence itself (14 candidates, the fit-span forecast table, the
pre-registered rule) is `research/R-F49-windowed-rho.md`; this gate does not
re-select, and changes nothing about the rule.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import random
import statistics as st
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f49_windowed_rho.json"

R24 = {
    "red": [
        "P1 the same-day ratio (window 1): I1 pooled per seed (no more power than itself at a fixed false-alarm rate) -> RED",
        "P2 a ratio of sums over the same window: I2 (fires on at least as many single-day shocks) -> RED",
        "P3 an I2 document carrying the ratio of sums under the I2 identity: I3 -> RED",
        "P4 a warm-up averaged over fewer days: I4 -> RED",
        "P5 a centred window (reads two days ahead): I5 -> RED",
        "P6 a restart guard keyed on PANEL-I1: I6 (the I2 sweep skips every I1 bar) -> RED",
        "P7 an I2 path pinned to the module default: I7 (a redirected I1 writes the real folder) -> RED",
        "P8 the shipped statistic read STALE_ROWS rows late: I1 pooled per seed (power falls to about the false-alarm rate) -> RED",
    ],
    "green": ["the shipped derive_i2 / validate / sync_i2 / loop path, every invariant, in every world; exit 0"],
    "same_path": "P.derive_i2 / P.validate / P.i2_path_for / L.load_panel / L.recorded_bars, "
                 "called on the planted and the healthy input alike",
    "seeds": {"fixed": [7, 11], "fresh": "sha256 of the run day"},
}

#: Calm-state false-alarm rate the thresholds are fixed at. R1 — chosen a
#: priori: the conventional 5% size; the comparison is power AT a fixed size.
FALSE_ALARM = 0.05
#: P8's lag. R1 — chosen a priori: longer than a mean co-moving spell (~25
#: days, `world`'s p_HL), so a stale read cannot see the current state; then
#: derived from data, CL-582's sweep: pooled-per-seed I1 RED on 102 of 102
#: seeds at 40 rows (97 of 102 at 10, 102 of 102 at 20).
STALE_ROWS = 40
T_DAYS = 3000
N_NAMES = 120

#: The break-test worlds. R1 — chosen a priori to vary each assumption the
#: base world makes; the same eight the selection was break-tested on.
VARIANTS = {
    "base": {}, "idio_const": {"idio_tracks_vol": False}, "shock6": {"shock_sd": 6.0},
    "narrow_gap": {"rho_L": 0.25, "rho_H": 0.40},
    "short_states": {"p_HL": 1 / 8, "p_LH": 1 / 40}, "thin": {"N": 60},
    "dispersion_days": {"idio_spike_p": 0.05}, "no_shocks": {"shock_p": 0.0},
}


def _seed_of(day: str) -> int:
    """Fresh seed from the run day — sha256, never `hash()` (salted per process)."""
    return int(hashlib.sha256(day.encode()).hexdigest()[:8], 16)


def world(seed, *, T=T_DAYS, N=N_NAMES, rho_L=0.20, rho_H=0.50, p_LH=1 / 80,
          p_HL=1 / 25, shock_p=1 / 120, idio_tracks_vol=True, shock_sd=4.0,
          idio_spike_p=0.0) -> dict:
    """Daily (mean r)^2 and mean(r^2) with the latent state and shock flags.

    R1 — every parameter chosen a priori, stated in the default: a calm factor
    share of 0.20 and a co-moving one of 0.50; calm spells ~80 days, co-moving
    ~25; GARCH(1,1) 0.05 / 0.10 / 0.85 (a conventional daily persistence of
    0.95); a shock day in ~1 of 120 calm days at 4 sd.
    """
    g = random.Random(seed)
    s, h = 0, 1.0
    b = [g.uniform(0.7, 1.3) for _ in range(N)]
    out = {"state": [], "shock": [], "f2": [], "msq": []}
    for t in range(T):
        if s == 0 and g.random() < p_LH:
            s = 1
        elif s == 1 and g.random() < p_HL:
            s = 0
        rho = rho_H if s else rho_L
        chi = sum(g.gauss(0, 1) ** 2 for _ in range(4)) / 4
        z = g.gauss(0, 1) / math.sqrt(chi) * math.sqrt(0.5)       # t(4), unit variance
        h = 0.05 + 0.10 * z * z + 0.85 * h if t else 1.0
        shock = s == 0 and g.random() < shock_p
        fz = (shock_sd if g.random() < 0.5 else -shock_sd) if shock else z * math.sqrt(h)
        burst = 3.0 if g.random() < idio_spike_p else 1.0
        isd = math.sqrt(1 - rho) * (math.sqrt(h) if idio_tracks_vol else 1.0) * burst
        rets = [bi * math.sqrt(rho) * fz + isd * g.gauss(0, 1) for bi in b]
        mu = sum(rets) / N
        out["f2"].append(mu * mu)
        out["msq"].append(sum(r * r for r in rets) / N)
        out["state"].append(s)
        out["shock"].append(shock)
    return out


def _days(n, start="2012-01-02"):
    d0 = date.fromordinal(date.fromisoformat(start).toordinal())
    return [date.fromordinal(d0.toordinal() + i).isoformat() for i in range(n)]


def i1_rows(w) -> dict:
    """The world as PANEL-I1 rows: `rho_proxy` is the same-day ratio."""
    # The other three columns are constants inside their declared ranges: the
    # contract checks every column, and only `rho_proxy` is under test here.
    return {d: {"rho_proxy": f / m, "vix": 20.0, "term_ratio": 0.9,
                "participation": 0.5}
            for d, f, m in zip(_days(len(w["f2"])), w["f2"], w["msq"])}


def ratio_of_sums(w, window=P.RHO_WINDOW) -> dict:
    """P2's statistic: sum of (mean r)^2 over sum of mean(r^2), same window."""
    days, out = _days(len(w["f2"])), {}
    for i in range(window - 1, len(days)):
        out[days[i]] = (math.fsum(w["f2"][i - window + 1:i + 1])
                        / math.fsum(w["msq"][i - window + 1:i + 1]))
    return out


def shock_fire_at_consumer_threshold(series: dict, w) -> tuple:
    """(shock days firing, shock days) in the second half, at the 0.80
    quantile of the series over the first half — `rho_high`'s rule."""
    days = _days(len(w["f2"]))
    half = len(days) // 2
    fit = sorted(series[d] for d in days[:half] if d in series)
    thr = fit[int(0.80 * len(fit))]
    sh = [series[d] > thr for i, d in enumerate(days) if i >= half and w["shock"][i]]
    return sum(sh), len(sh)


def power_and_shock_fire(series: dict, w) -> tuple:
    """(power on co-moving days, share of shock days firing) at a threshold
    fixed so FALSE_ALARM of calm non-shock days in the FIRST half fire."""
    days = _days(len(w["f2"]))
    half = len(days) // 2
    calm = sorted(series[d] for i, d in enumerate(days[:half])
                  if d in series and not w["state"][i] and not w["shock"][i])
    thr = calm[int((1 - FALSE_ALARM) * len(calm))]
    hi = [series[d] > thr for i, d in enumerate(days) if i >= half and w["state"][i]]
    sh = [series[d] > thr for i, d in enumerate(days) if i >= half and w["shock"][i]]
    return (sum(hi) / len(hi) if hi else 0.0, sum(sh) / len(sh) if sh else None)


# ------------------------------------------------------------- the plants

def derive_shipped(rows):
    return {d: r["rho_proxy"] for d, r in P.derive_i2(rows).items()}


def derive_same_day(rows):
    return {d: r["rho_proxy"] for d, r in rows.items()}


def derive_partial_warmup(rows, window=P.RHO_WINDOW):
    days, out = sorted(rows), {}
    for i, d in enumerate(days):
        lo = max(0, i - window + 1)
        out[d] = dict(rows[d], rho_day=rows[d]["rho_proxy"],
                      rho_proxy=math.fsum(rows[days[k]]["rho_proxy"]
                                          for k in range(lo, i + 1)) / (i + 1 - lo))
    return out


def derive_centred(rows, window=P.RHO_WINDOW):
    days, out, half = sorted(rows), {}, window // 2
    for i in range(half, len(days) - half):
        out[days[i]] = dict(rows[days[i]], rho_day=rows[days[i]]["rho_proxy"],
                            rho_proxy=math.fsum(rows[days[k]]["rho_proxy"]
                                                for k in range(i - half, i + half + 1)) / window)
    return out


# ------------------------------------------------------------ the invariants

def derive_stale(rows, lag=STALE_ROWS):
    """P8: the shipped statistic, read `lag` rows late."""
    ship = derive_shipped(rows)
    days = sorted(ship)
    return {days[i]: ship[days[i - lag]] for i in range(lag, len(days))}


def discrimination_counts(w, rows, make) -> dict:
    """One world's contribution to I1: co-moving days in the second half above
    the fixed-false-alarm threshold, for the statistic under test and for the
    same-day ratio. Recorded per world; graded only pooled (CL-582)."""
    p_ship, _ = power_and_shock_fire(make(rows), w)
    p_day, _ = power_and_shock_fire(derive_same_day(rows), w)
    half = len(w["state"]) // 2
    n = sum(w["state"][half:])
    return {"hits": round(p_ship * n), "same_day_hits": round(p_day * n), "comoving_days": n,
            "power": round(p_ship, 3), "same_day": round(p_day, 3)}


def inv_discrimination(counts: list) -> dict:
    """I1 over a seed's worlds, pooled: more co-moving days above the threshold
    than the same-day ratio. Vacuous (and said) with no co-moving day."""
    hits = sum(c["hits"] for c in counts)
    day = sum(c["same_day_hits"] for c in counts)
    n = sum(c["comoving_days"] for c in counts)
    if not n:
        return {"ok": True, "vacuous": "no co-moving days in this seed's worlds"}
    return {"ok": hits > day, "hits": hits, "same_day_hits": day, "comoving_days": n,
            "worlds_behind": sum(c["hits"] <= c["same_day_hits"] for c in counts)}


def form_counts(w, rows, make) -> dict:
    """One world's contribution to I2: shock days firing for the statistic
    under test and for the ratio of sums, at the consumer's threshold."""
    a, n = shock_fire_at_consumer_threshold(make(rows), w)
    b, _ = shock_fire_at_consumer_threshold(ratio_of_sums(w), w)
    return {"fire": a, "ratio_of_sums_fire": b, "shock_days": n}


def inv_form(counts: list) -> dict:
    """I2 over a seed's worlds, pooled. Vacuous (and said) with no shock day."""
    fire = sum(c["fire"] for c in counts)
    ros = sum(c["ratio_of_sums_fire"] for c in counts)
    n = sum(c["shock_days"] for c in counts)
    if not n:
        return {"ok": True, "vacuous": "no shock days in this seed's worlds"}
    return {"ok": fire < ros, "fire": fire, "ratio_of_sums_fire": ros, "shock_days": n}


def inv_derivation(rows, plant_ros=False, w=None) -> dict:
    i2 = P.derive_i2(rows)
    if plant_ros:
        ros = ratio_of_sums(w)
        i2 = {d: dict(r, rho_proxy=ros[d]) for d, r in i2.items()}
    doc = P.document(i2, built_through=max(i2), definition=P.DEFINITION_I2)
    try:
        P.validate(doc, P.DEFINITION_I2)
        return {"ok": not plant_ros, "refused": False}
    except P.PanelContractBroken:
        return {"ok": plant_ros, "refused": True}


def inv_warmup(rows, derive=P.derive_i2) -> dict:
    days = sorted(rows)
    got = derive(rows)
    return {"ok": sorted(got) == days[P.RHO_WINDOW - 1:], "rows": len(got)}


def inv_point_in_time(rows, derive=P.derive_i2) -> dict:
    days = sorted(rows)
    cut = days[: len(days) // 2]
    early = derive({d: rows[d] for d in cut})
    full = derive(rows)
    moved = [d for d in early
             if d not in full or abs(early[d]["rho_proxy"] - full[d]["rho_proxy"]) > 0.0]
    today = cut[-1] in early
    return {"ok": not moved and bool(early) and today, "moved": len(moved),
            "newest_day_emittable": today}


def inv_keying(tmp: pathlib.Path, *, plant_guard=False) -> dict:
    import cross_asset_loop as L
    hist = {d: r for d, r in list(P.frozen_history().items())[:400]}
    i1 = tmp / "keying_i1.json"
    P.write_document(P.document(hist, built_through=max(hist)), i1)
    try:
        L.load_panel(i1)
        refused = False
    except P.PanelContractBroken:
        refused = True
    log = tmp / "keying_log.jsonl"
    log.write_text("".join(json.dumps({"as_of_bar": d, "declared_regime": "RISK_ON_TREND",
                                       "panel_definition": P.DEFINITION,
                                       "estimator_version": C.MODEL_VERSION}) + "\n"
                           for d in sorted(hist)[:50]), encoding="utf-8")
    key = P.DEFINITION if plant_guard else L.DEFINITION
    skipped = L.recorded_bars(log, definition=key, version=C.MODEL_VERSION)
    return {"ok": refused and not skipped, "i1_refused": refused, "skipped": len(skipped)}


def inv_redirect(tmp: pathlib.Path, *, plant_default=False) -> dict:
    live = tmp / "redirect" / "panel.json"
    target = P.LIVE_I2 if plant_default else P.i2_path_for(live)
    inside = tmp in target.parents
    # Recorded relative to the temp root, so the artifact is byte-identical on
    # re-run (the first version recorded the random temp-directory name).
    shown = "<tmp>/" + target.relative_to(tmp).as_posix() if inside \
        else target.relative_to(REPO).as_posix()
    return {"ok": target != P.LIVE_I2 and inside, "target": shown}


def run_world(seed, variant, tmp) -> dict:
    w = world(seed, **VARIANTS[variant])
    rows = i1_rows(w)
    healthy = {
        "I3": inv_derivation(rows),
        "I4": inv_warmup(rows),
        "I5": inv_point_in_time(rows),
        "I6": inv_keying(tmp),
        "I7": inv_redirect(tmp),
    }
    plants = {
        "P3": inv_derivation(rows, plant_ros=True, w=w),
        "P4": inv_warmup(rows, derive_partial_warmup),
        "P5": inv_point_in_time(rows, derive_centred),
        "P6": inv_keying(tmp, plant_guard=True),
        "P7": inv_redirect(tmp, plant_default=True),
    }
    # P3 is RED when the doc is refused, so its `ok` flags the refusal; every
    # other plant is RED when its invariant FAILS. A vacuous P2 (no shock days)
    # cannot be RED and is not counted as run.
    red = {}
    for k, v in plants.items():
        if v.get("vacuous"):
            continue
        red[k] = v["refused"] if k == "P3" else not v["ok"]
    # I1 and its plants P1 / P8 are graded per SEED, pooled (CL-582); a
    # world carries only its counts.
    return {"variant": variant, "healthy": healthy, "plant_red": red, "plants": plants,
            "discrimination": {"I1": discrimination_counts(w, rows, derive_shipped),
                               "P1": discrimination_counts(w, rows, derive_same_day),
                               "P8": discrimination_counts(w, rows, derive_stale)},
            "form": form_counts(w, rows, derive_shipped),
            "form_plant": form_counts(w, rows, lambda r: ratio_of_sums(w))}


# ------------------------------------------------- the real panel, recorded

def _flips(tops):
    tot = sum(a != b for a, b in zip(tops, tops[1:]))
    dis = sum(a != b and "HIGH_VOLATILITY_DISLOCATION" in (a, b) for a, b in zip(tops, tops[1:]))
    blip = sum(tops[i] != tops[i - 1] and tops[i - 1] == tops[i + 1]
               for i in range(1, len(tops) - 1))
    return {"total": tot, "dislocation": dis, "blips": blip,
            "dislocation_share": round(sum(t == "HIGH_VOLATILITY_DISLOCATION" for t in tops)
                                       / len(tops), 4)}


def _ac1(xs):
    m = st.fmean(xs)
    v = math.fsum((x - m) ** 2 for x in xs)
    return round(math.fsum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, len(xs))) / v, 3)


EVENTS = ("2011-08-08", "2015-08-24", "2018-02-05", "2018-12-24", "2020-03-09",
          "2024-08-05", "2025-04-04")


def real_data() -> dict:
    """The live I1 panel and its I2 derivation under CROSS-2, fit pinned."""
    if not P.LIVE.exists():
        return {"absent": f"{P.LIVE} not on this machine"}
    i1 = {r["ts"]: {k: v for k, v in r.items() if k != "ts"} for r in P.load(P.LIVE)}
    i2 = P.derive_i2(i1)
    out = {"i1_rows": len(i1), "i2_rows": len(i2), "built_through": max(i1),
           "fit_span_end": P.FIT_SPAN_END, "rho_window": P.RHO_WINDOW}
    calls = {}
    for name, panel in ((P.DEFINITION, i1), (P.DEFINITION_I2, i2)):
        p = C.fit(panel, fit_input_span_end=P.FIT_SPAN_END, recorded_at=P.FIT_SPAN_END,
                  effective_from=P.EFFECTIVE_FROM, decided_by="mc_f49",
                  decision_basis="the loop's pinned fit").parameters
        held = [d for d in sorted(panel) if d >= P.EFFECTIVE_FROM]
        dists = {d: C._distribute(panel[d], p)[0] for d in sorted(panel)}
        tops = {d: max(v, key=v.get) for d, v in dists.items()}
        calls[name] = tops
        ev = {}
        days = sorted(panel)
        for e in EVENTS:
            i = next(k for k, d in enumerate(days) if d >= e)
            mass = [round(dists[days[k]]["HIGH_VOLATILITY_DISLOCATION"], 2) for k in range(i, i + 4)]
            ev[e] = {"first_four_days": mass,
                     "lag_to_half": next((k for k, m in enumerate(mass) if m >= 0.5), None)}
        out[name] = {"rho_proxy_lag1_held_out": _ac1([panel[d]["rho_proxy"] for d in held]),
                     "held_out_rows": len(held), "flips_held_out": _flips([tops[d] for d in held]),
                     "named_events": ev}
    # BEFORE AND AFTER on the RECORDED calls: what the loop wrote under I1 /
    # CROSS-2, against what I2 / CROSS-2 declares on the same bars. The
    # recompute of I1 is checked against the record first, so the comparison
    # is of the record and not of this script's reading of it.
    log = REPO / "data" / "loop_state" / "cross_asset_regime_calls.jsonl"
    rec = {}
    if log.exists():
        for line in log.open(encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("as_of_bar") \
                    and r.get("panel_definition") == P.DEFINITION \
                    and r.get("estimator_version") == C.MODEL_VERSION:
                rec[r["as_of_bar"]] = r["declared_regime"]
    bars = sorted(b for b in rec if b in calls[P.DEFINITION_I2])
    agree_i1 = sum(rec[b] == calls[P.DEFINITION][b] for b in bars)
    changed = [b for b in bars if rec[b] != calls[P.DEFINITION_I2][b]]
    trans = {}
    for b in changed:
        k = f"{rec[b]} -> {calls[P.DEFINITION_I2][b]}"
        trans[k] = trans.get(k, 0) + 1
    out["recorded_calls"] = {
        "log_rows_i1_cross2": len(rec), "bars_compared": len(bars),
        "recompute_reproduces_record": f"{agree_i1} of {len(bars)}",
        "declared_regime_changed_under_i2": len(changed),
        "transitions": dict(sorted(trans.items())),
        "recorded_flips": _flips([rec[b] for b in bars]) if bars else None,
        "i2_flips_same_bars": _flips([calls[P.DEFINITION_I2][b] for b in bars]) if bars else None,
    }
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    import tempfile
    argv = sys.argv[1:] if argv is None else argv
    day = argv[argv.index("--seed") + 1] if "--seed" in argv else date.today().isoformat()
    seeds = R24["seeds"]["fixed"] + [_seed_of(day)]
    worlds, green_fail, plant_miss, plants_run, seed_rows = [], [], [], 0, []
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        for s in seeds:
            form, form_plant, disc = [], [], {"I1": [], "P1": [], "P8": []}
            for k, variant in enumerate(VARIANTS):
                ws = s * 1000 + k
                r = run_world(ws, variant, tmp)
                form.append(r["form"])
                form_plant.append(r["form_plant"])
                for key in disc:
                    disc[key].append(r["discrimination"][key])
                worlds.append({"seed": ws, "variant": variant, "healthy": r["healthy"],
                               "plant_red": r["plant_red"],
                               "I1_recorded": r["discrimination"]["I1"]})
                green_fail += [f"{ws}/{variant}:{k2}" for k2, v in r["healthy"].items()
                               if not v["ok"]]
                plant_miss += [f"{ws}/{variant}:{k2}" for k2, v in r["plant_red"].items()
                               if not v]
                plants_run += len(r["plant_red"])
            # I2 and P2 are graded per SEED, pooled over its eight worlds.
            i2, p2 = inv_form(form), inv_form(form_plant)
            # I1 and its plants likewise (CL-582).
            i1 = inv_discrimination(disc["I1"])
            p1, p8 = inv_discrimination(disc["P1"]), inv_discrimination(disc["P8"])
            seed_rows.append({"seed": s, "I1": i1, "P1": p1, "P8": p8, "I2": i2, "P2": p2})
            if not i1["ok"]:
                green_fail.append(f"seed {s}:I1")
            for name, pv in (("P1", p1), ("P8", p8)):
                if pv.get("vacuous"):
                    continue
                plants_run += 1
                if pv["ok"]:
                    plant_miss.append(f"seed {s}:{name}")
            if not i2["ok"]:
                green_fail.append(f"seed {s}:I2")
            if not p2.get("vacuous"):
                plants_run += 1
                if p2["ok"]:
                    plant_miss.append(f"seed {s}:P2")
    verdict = "GREEN" if not green_fail and not plant_miss and plants_run else "RED"
    doc = {"gate": "mc_f49_windowed_rho", "verdict": verdict,
           "seeds": {"fixed": R24["seeds"]["fixed"], "fresh_from": day},
           "worlds": len(worlds), "plants_run": plants_run,
           "plants_red": plants_run - len(plant_miss),
           "green_failures": green_fail, "plants_not_red": plant_miss,
           "per_seed_form": seed_rows,
           "real_data_record": real_data(), "per_world": worlds}
    ARTIFACT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{verdict} — {len(worlds)} worlds; {plants_run - len(plant_miss)} of "
          f"{plants_run} plant runs RED; {len(green_fail)} healthy-invariant failures")
    for k in green_fail[:10]:
        print("  GREEN FAILED:", k)
    for k in plant_miss[:10]:
        print("  PLANT NOT RED:", k)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
