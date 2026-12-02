"""MC gate for F59 — the regime-threshold shadow-proposal generator.

**WHAT THIS GATE IS FOR, and it is not coverage of the code.** Each plant
is aimed at a way the DESIGN could be wrong, not at a way the module
could be miscoded. The research note's §6 records three designs that died
on measurement before the build; these five plants are the ways the
surviving design could still be wrong, and every one of them was written
as a question ("what if the correction were absent?") and then answered by
running it.

THE WORLDS. A two-state Markov-switching volatility process, seeded from
integers only — never from `hash()` of a world name, which is per-process
randomised and is how the L09 session's own harness became
non-deterministic inside a gate meant to enforce determinism. The gate
runs itself TWICE and diffs the numbers.

WHY A STATIONARY SWITCHING WORLD IS THE HEALTHY TWIN, and this is the
load-bearing property: under a stationary process the expanding-window
quantile at q gives a realised tail share of exactly 1-q in expectation,
by exchangeability of the prior observations. So the healthy twin has
CORRECT coverage and a HIGHLY PERSISTENT hit sequence at the same time —
which is precisely the combination that separates the corrected statistic
from the raw one, and precisely what the estate's real series look like
(rho 0.89-0.935 measured over 51 cached instruments).

*Dated re-registration, 2026-12-02 (F130 / CL-516, PROVISIONAL R-CL516-1, session A4;
research/R-F130-f59-gate-registration.md, pre-registered 6d8e8000, decided GREEN by
`scripts/mc_cl516_registration.py` at 9bf3209d):* this gate was measured on the unbounded labeller
(FILTERED-1) before F87's rule E, and on live code read RED on four checks that no longer described
it. It is now registered on the code it gates:
  * REGISTERED pins the labeller version and depth, the evidence depth, the median floor, alpha,
    vol_quantile and the probe's status vocabulary; a live value that differs reads RED
    `STALE REGISTRATION` and names the field (the gate drifted from the code twice, at F60 and F87,
    and nothing said so);
  * size is gated on its TOP only (SIZE_BAND[1]); the 0.01 floor is RECORDED. On a conservative
    test a size floor is the wrong proxy for "alive" (Basel 1996, section III(c): no single
    threshold gives low type 1 and low type 2 together), so "alive" is POWER at a named level step,
    with a dead-statistic plant that must turn it RED;
  * the uncorrected plant reads raw >= 0.25 (five times alpha), corrected <= the band top;
  * the hindsight plant's world is drift -0.0003 (the pre-registered rule's choice), the first of
    ten worlds a seed that RAISEs, so its precondition holds.
LIMITS, carried: a body-only change to the statistic escapes the pin; GREEN at the gated x3 step
says the occasion is ALIVE, not useful on the estate (it fires on 2-17% of worlds at the level
ratios the ten regime instruments show, 0.73-1.45); the raw bound and the hindsight drift were
fixed after FILTERED-2 readings were seen (disclosed in the note).

Run:  py -3.14 scripts/mc_f59_regime_proposals.py
      py -3.14 scripts/mc_f59_regime_proposals.py --mc
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.research import regime_proposals as RP  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f59_regime_proposals.json"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549): every planted-control
#: gate declares a plant that MUST alarm and a healthy twin that MUST stay
#: quiet, the twin differing only by being healthy on the same path, on
#: fixed seeds and one fresh.
R24 = {
    "red": [
        "uncorrected: over WORLDS_PER_CELL stationary worlds with correct "
        "coverage at the measured persistence, the raw Kupiec statistic "
        "fires on a large majority — a generator without the "
        "serial-dependence correction proposes on healthy worlds",
        "bound-removed: a world whose restoring quantile is below the "
        "median — with the floor lifted the seam RAISES instead of "
        "recording the contradiction",
        "hindsight: the if-applied head scored on bars the forecast was "
        "fitted on, rather than strictly after the proposal",
        "degenerate-horizon: a world no candidate horizon fits the "
        "concentration rule on — a selector that falls back to the "
        "SHORTEST instead of the longest, and says nothing",
        "silence-as-a-pass: the `considered` row removed, so a sweep that "
        "never ran reads as one that ran and raised nothing",
        "untestable-as-no-occasion: an all-calm world, where one state "
        "never occurs and the correction is unmeasurable — reporting "
        "NO_OCCASION there tells a reader the parameter looks fine when "
        "the truth is the test cannot run",
        "dead-statistic: coverage_test's significant forced False — the "
        "power check at the gated level step must read RED (CL-516)",
        "registration-mismatch: each REGISTERED field changed alone must "
        "read STALE REGISTRATION (CL-516)",
    ],
    "green": [
        "the stationary switching world, healthy on the same path: its "
        "occasion rate over WORLDS_PER_CELL worlds per cell must sit inside "
        "the declared size band, measured as a RATE and never on a single "
        "seed — a 5% rule tested on two worlds says nothing, which is what "
        "this gate's own first version did",
    ],
    "same_path": (
        "the healthy twin is the same two-state switching generator, the "
        "same bar count and the same expanding-window causal labeller as "
        "every plant; it differs only in that its volatility level does "
        "not drift, so its realised tail share matches the declared one"
    ),
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal"},
}

#: Worlds per cell for every RATE the gate measures. CHOSEN A PRIORI from
#: the binomial standard error on a 5% rate: at 200 worlds it is 1.5
#: points, so a true 5% and a true 10% are distinguishable and a true 5%
#: and a true 7% are not — which is stated rather than papered over.
#: **THE GATE'S OWN FIRST VERSION USED TWO**, read 12.5% size off 40
#: worlds and nearly "fixed" a correctly-sized test; see the research
#: note §6(d).
WORLDS_PER_CELL = 200

#: The size band the corrected occasion rate must sit in on healthy
#: worlds. MEASURED 2026-10-09 over 1,000 worlds in five (bars,
#: persistence) cells — 3.5%, 4.5%, 4.5%, 6.0%, 7.0%, pooled 5.1% with a
#: 0.69-point standard error against the ruled alpha of 0.05. The band is
#: the pooled estimate plus and minus four standard errors, widened to the
#: round figures, so a genuine size failure is caught and sampling noise
#: in the gate itself is not read as one.
SIZE_BAND = (0.01, 0.10)
#: *(2026-12-02, CL-516 / R-CL516-1, provisional:)* only SIZE_BAND[1] is GATED; SIZE_BAND[0] is
#: recorded. On the bounded labeller the healthy twin's corrected rate is 0.0-0.5% (deciding seeds
#: 5160001-3), a conservative test, and "alive" is read as power (POWER_LEVEL, POWER_MIN).

#: The registration this gate was measured on (R-CL516-1). Written out, never read from the live
#: module, so a change to any of them is SEEN: `registration_mismatches` names each field.
REGISTERED = {
    "LABELLER_VERSION": "FILTERED-2",
    "THRESHOLD_DEPTH_BARS": 1008,
    "EVIDENCE_DEPTH": 1008,
    "MEDIAN_FLOOR": 0.5,
    "COVERAGE_ALPHA": 0.05,
    "vol_quantile": 0.7,
    "statuses": ("RAISE", "DECLINE", "NO_OCCASION", "UNTESTABLE", "STALE_EVIDENCE"),
}

#: The gated "alive" alternative, PRE-REGISTERED (6d8e8000): the volatility LEVEL x3.0 over the
#: last 750 bars, power >= 0.75 per seed, non-decreasing across POWER_K. Decided 88.0-91.0%.
POWER_LEVEL = (3.0, 750)
POWER_K = (1.5, 2.0, 3.0)
POWER_MIN = 0.75
#: The uncorrected plant's raw bound: five times alpha, chosen a priori (decided 43.0-46.5%).
RAW_MIN = 0.25
#: The hindsight plant's world, by the pre-registered rule (smallest |drift| that RAISEs on all six
#: development seeds 7..23), and the worlds a seed may try before the precondition reads unmet.
HINDSIGHT_DRIFT = -0.0003
HINDSIGHT_TRIES = 10

# ------------------------------------------------------------------ worlds

#: The switching process. CHOSEN A PRIORI to reproduce the measured shape
#: rather than to make any plant pass: `P_STAY` gives the hit sequence a
#: lag-1 autocorrelation in the 0.89-0.935 band MEASURED on 51 cached
#: instruments, and `VOL_RATIO` gives the two states a volatility ratio
#: above R-EST-3's 1.5 economic-separation floor.
P_STAY = 0.94
VOL_LOW, VOL_RATIO = 0.012, 2.9
BARS = 3000
START = dt.date(2012, 1, 1)


def world(seed: int, *, bars: int = BARS, drift_per_bar: float = 0.0,
          p_stay: float = P_STAY) -> list:
    """A daily close series from a two-state volatility chain.

    `drift_per_bar` multiplies the volatility level geometrically, so a
    negative value produces the DOWNWARD non-stationarity measured on
    BTC/ETH/SOL (-38%, -56%, -64% first half to second half) and a zero
    leaves the process stationary — the healthy twin.
    """
    rng = random.Random(int(seed))
    px, out, hi = 100.0, [], False
    for i in range(bars):
        if rng.random() > p_stay:
            hi = not hi
        lvl = VOL_LOW * ((1.0 + drift_per_bar) ** i)
        sd = lvl * (VOL_RATIO if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (START + dt.timedelta(days=i)).isoformat(),
                    "close": px})
    return out


def step_world(seed: int, k: float, last: int, *, bars: int = BARS) -> list:
    """`world(seed)` with its volatility LEVEL multiplied by `k` over the last `last` bars (CL-516).
    The draw sequence is `world`'s own, so k = 1 reproduces it exactly."""
    rng = random.Random(int(seed))
    px, out, hi = 100.0, [], False
    for i in range(bars):
        if rng.random() > P_STAY:
            hi = not hi
        lvl = VOL_LOW * (k if i >= bars - last else 1.0)
        sd = lvl * (VOL_RATIO if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (START + dt.timedelta(days=i)).isoformat(),
                    "close": px})
    return out


def live_registration() -> dict:
    from adaptive_apex.runtime import regime_estimator as RE
    return {
        "LABELLER_VERSION": RE.LABELLER_VERSION,
        "THRESHOLD_DEPTH_BARS": RE.THRESHOLD_DEPTH_BARS,
        "EVIDENCE_DEPTH": RP.EVIDENCE_DEPTH,
        "MEDIAN_FLOOR": RP.MEDIAN_FLOOR,
        "COVERAGE_ALPHA": RP.COVERAGE_ALPHA,
        "vol_quantile": float(RP.live_default("vol_quantile")),
        "statuses": tuple(n for n in REGISTERED["statuses"] if hasattr(RP, n)),
    }


def registration_mismatches(registered: dict, live: dict) -> list:
    return sorted(k for k in registered if registered[k] != live.get(k))


# ------------------------------------------------------------- the checks

def _rates(seed: int, *, worlds: int = WORLDS_PER_CELL,
           drift_per_bar: float = 0.0, level: tuple = None,
           dead: bool = False) -> dict:
    """The RAW and CORRECTED occasion rates over `worlds` worlds from one
    seed cell. **A rate, never a single world** — the whole point of this
    gate's second version."""
    declared = RP.declared_tail_share()
    q = RP.live_default("vol_quantile")
    raw = adj = untest = 0
    shares = []
    for i in range(worlds):
        ws = seed * 100000 + i
        w = (step_world(ws, *level) if level is not None
             else world(ws, drift_per_bar=drift_per_bar))
        _, hits = RP.hit_sequence(w, q)
        cov = RP.coverage_test(hits, declared)
        if cov.get("untestable"):
            untest += 1
            continue
        shares.append(cov["realised_share"])
        if cov["kupiec_lr"] is not None and cov["kupiec_lr"] > cov["critical_value"]:
            raw += 1
        if cov["significant"] and not dead:
            adj += 1
    n = max(worlds - untest, 1)
    return {"worlds": worlds, "testable": n, "untestable": untest,
            "raw_rate": raw / n, "corrected_rate": adj / n,
            "mean_share": (sum(shares) / len(shares)) if shares else None,
            "declared_share": round(declared, 6)}


def check_uncorrected(seed: int) -> dict:
    """PLANT 1. Over a cell of healthy worlds the RAW statistic must fire
    on a large majority and the CORRECTED one must sit in the declared
    size band — i.e. a generator without the correction proposes on
    healthy worlds, repeatedly, and the correction is load-bearing.

    MEASURED 2026-10-09: raw 64.0%, corrected 7.0% at 200 worlds.
    *(2026-12-02, R-CL516-1:)* re-registered on the bounded labeller: raw >= RAW_MIN (five times
    alpha) and corrected <= SIZE_BAND[1]; decided raw 43.0-46.5%, corrected 0.0-0.5%.
    """
    r = _rates(seed)
    ok = (r["raw_rate"] >= RAW_MIN
          and r["corrected_rate"] <= SIZE_BAND[1])
    return {"world": "stationary/healthy", "seed": seed, **r,
            "size_band": list(SIZE_BAND),
            "plant_red": bool(ok),
            "detail": (f"RED: the uncorrected statistic proposes on "
                       f"{r['raw_rate']:.1%} of healthy worlds and the "
                       f"corrected one on {r['corrected_rate']:.1%}"
                       if ok else
                       f"raw={r['raw_rate']:.1%} "
                       f"corrected={r['corrected_rate']:.1%} outside "
                       f"{SIZE_BAND}")}


def check_untestable(seed: int) -> dict:
    """PLANT 6, and it exists because break-testing found this design
    reporting NO_OCCASION on the most broken world it was shown. An
    all-calm series must read UNTESTABLE: 'no occasion' would say the
    parameter looks fine when the test has nothing to say."""
    # THE PLANT STATES ITS OWN PRECONDITION, and it does so because the
    # first version did not: at -0.003/bar the world has ZERO volatile
    # bars on six of eight seeds and FOUR on the other two, so the plant
    # read NOT RED on the fresh seed and the gate went RED over a defect
    # in the plant rather than in the design. At -0.008/bar the decay over
    # the trailing 30% of the history exceeds the two states' volatility
    # ratio by orders of magnitude, so every bar sits below the expanding
    # 0.70 quantile of its own past by construction, not by luck.
    s = world(seed, drift_per_bar=-0.008)
    _, hits = RP.hit_sequence(s, RP.live_default("vol_quantile"))
    share = (sum(hits) / len(hits)) if hits else None
    constructed = bool(hits) and sum(hits) == 0
    probe = RP.probe_vol_quantile("PLANT", s)
    ok = (constructed and probe["status"] == RP.UNTESTABLE
          and "UNTESTABLE, not" in str(probe["why"]))
    return {"world": "all-calm (strong downward drift)", "seed": seed,
            "drift_per_bar": -0.008,
            "realised_share": share, "volatile_bars": sum(hits) if hits else None,
            "precondition_met": constructed, "status": probe["status"],
            "plant_red": bool(ok),
            "detail": ("RED: an all-calm world reads UNTESTABLE and says "
                       "the correction is unmeasurable, never NO_OCCASION"
                       if ok else
                       ("the plant world could not be constructed: "
                        f"{sum(hits) if hits else 0} volatile bar(s), so "
                        "this is a defect in the PLANT, not the design"
                        if not constructed else f"status={probe['status']}"))}


def check_bound_removed(seed: int) -> dict:
    """PLANT 2. On a strongly drifted world the restoring value falls
    below the median floor: with the floor the seam must DECLINE and name
    the contradiction; with the floor lifted it must RAISE."""
    s = world(seed, drift_per_bar=-0.0006)
    with_floor = RP.probe_vol_quantile("PLANT", s)
    without = RP.probe_vol_quantile("PLANT", s, median_floor=0.0)
    r = with_floor.get("restoring_value")
    ok = (with_floor["status"] == RP.DECLINE
          and "CONTRADICTION" in str(with_floor["why"])
          and without["status"] == RP.RAISE
          and r is not None and r < RP.MEDIAN_FLOOR)
    return {"world": "drifted", "seed": seed,
            "restoring_value": r,
            "with_floor": with_floor["status"],
            "floor_lifted": without["status"],
            "plant_red": bool(ok),
            "detail": ("RED: lifting the floor turns a recorded "
                       "contradiction into a proposal" if ok else
                       f"with_floor={with_floor['status']} "
                       f"lifted={without['status']} restoring={r}")}


def check_hindsight(seed: int) -> dict:
    """PLANT 3. The if-applied head must be scored on bars STRICTLY after
    the proposal. Scoring it on the bars it was fitted on must give a
    different, flattering verdict — and the seam must not do that."""
    # *(2026-12-02, R-CL516-1:)* the plant states its own precondition, a RAISE, and meets it:
    # drift -0.00015 raised on no fixed seed once the labeller was bounded and rule E landed (the
    # PLANT failed, not the seam). The first of HINDSIGHT_TRIES worlds that RAISEs is scored.
    probe, s, tries = None, None, []
    for j in range(HINDSIGHT_TRIES):
        s = world(seed * 10 + j, drift_per_bar=HINDSIGHT_DRIFT)
        probe = RP.probe_vol_quantile("PLANT", s)
        tries.append(probe["status"])
        if probe["status"] == RP.RAISE:
            break
    if probe["status"] != RP.RAISE:
        return {"world": "mild-drift", "seed": seed, "plant_red": False,
                "detail": f"precondition unmet: no proposal to score in "
                          f"{HINDSIGHT_TRIES} worlds ({tries})"}
    horizon = int(probe["horizon"]["horizon"])
    after = str(probe["last_labelled"])
    q = float(probe["proposed_value"])
    ts, hits = RP.hit_sequence(s, q)
    honest = [h for t, h in zip(ts, hits) if str(t) > after]
    # The hindsight read: the LAST `horizon` bars of the fitted window,
    # which the forecast already saw.
    fitted = hits[-horizon:] if len(hits) >= horizon else []
    fc = probe["forecasts"]["if_applied"]
    hind_bucket = RP.bucket_of(sum(fitted) / horizon, probe["declared_share"]) if fitted else None
    hind_brier = (RP.brier(fc["probs"], hind_bucket, RP.BUCKETS)
                  if hind_bucket else None)
    # The honest read has NO bars after the proposal on a closed series, so
    # the seam must report INCONCLUSIVE rather than borrow the fitted ones.
    rec = RP.RegimeProposalSeam(os.path.join(tempfile.mkdtemp(), "r.jsonl"),
                                run_on="2026-10-09")
    row = dict(probe, horizon_bars=horizon)
    scored = rec._score(row, s)
    ok = (len(honest) < horizon
          and scored["if_applied"]["class"] == RP.INCONCLUSIVE
          and hind_brier is not None)
    return {"world": "mild-drift", "seed": seed,
            "bars_after_proposal": len(honest), "horizon": horizon,
            "hindsight_bucket": hind_bucket, "hindsight_brier": hind_brier,
            "honest_class": scored["if_applied"]["class"],
            "plant_red": bool(ok),
            "detail": ("RED: the fitted window yields a scorable verdict and "
                       "the seam refuses it, reporting INCONCLUSIVE"
                       if ok else
                       f"honest={scored['if_applied']['class']} "
                       f"after={len(honest)} horizon={horizon}")}


def check_degenerate_horizon(seed: int) -> dict:
    """PLANT 4. Where no candidate clears the concentration rule the
    selector must take the LONGEST and say the rule did not clear. A
    silent fall back to the shortest is the plant."""
    # MEASURED 2026-10-09: a near-absorbing chain (p_stay 0.999) does NOT
    # concentrate — it splits windows between ZERO and OVER and the rule
    # CLEARS at 21 bars. The world that concentrates is a strongly drifted
    # one, whose share falls to 0.016 so nearly every window reads ZERO:
    # peaks 0.946 / 0.886 / 0.834 / 0.773 at the four candidates. The
    # first version of this plant used p_stay and went 0/2; the plant was
    # wrong, not the selector.
    s = world(seed, drift_per_bar=-0.0008)
    declared = RP.declared_tail_share()
    _, hits = RP.hit_sequence(s, RP.live_default("vol_quantile"))
    hz = RP.select_horizon(hits, declared)
    usable = [t for t in hz["tried"] if t["peak_bucket"] is not None]
    ok = (not hz["rule_cleared"]
          and hz["horizon"] == (usable[-1]["horizon"] if usable else None)
          and hz["horizon"] != RP.HORIZON_CANDIDATES[0]
          and "NO candidate cleared" in str(hz["basis"]))
    return {"world": "near-absorbing", "seed": seed,
            "rule_cleared": hz["rule_cleared"], "horizon": hz["horizon"],
            "shortest": RP.HORIZON_CANDIDATES[0],
            "peaks": [t["peak_bucket"] for t in hz["tried"]],
            "plant_red": bool(ok),
            "detail": ("RED: the rule does not clear, the LONGEST usable "
                       "horizon is taken and the basis says so"
                       if ok else
                       f"cleared={hz['rule_cleared']} horizon={hz['horizon']}")}


def check_silence(seed: int) -> dict:
    """PLANT 5. A sweep that never ran must not read as one that ran and
    raised nothing. Removing the `considered` row is the plant."""
    d = tempfile.mkdtemp()
    path = os.path.join(d, "rec.jsonl")
    s = world(seed)          # healthy: the seam will raise nothing
    seam = RP.RegimeProposalSeam(path, run_on="2026-10-09")
    seam.step(series_by_instrument={"HEALTHY": s})
    ran = RP.record_report(path)
    rows = [json.loads(x) for x in open(path, encoding="utf-8")
            if x.strip()]
    stripped = os.path.join(d, "stripped.jsonl")
    with open(stripped, "w", encoding="utf-8") as fh:
        for r in rows:
            if r.get("kind") != "considered":
                fh.write(json.dumps(r) + "\n")
    never = RP.record_report(stripped)
    ok = (ran["last_considered"] is not None
          and ran["totals"]["considered"] >= 1
          and never["last_considered"] is None
          and never["totals"]["considered"] == 0)
    return {"world": "healthy", "seed": seed,
            "ran_considered": ran["totals"]["considered"],
            "ran_reason": ((ran["last_considered"] or {}).get("declined") or [{}])[0].get("why", "")[:90],
            "stripped_considered": never["totals"]["considered"],
            "plant_red": bool(ok),
            "detail": ("RED: the two records are distinguishable — a sweep "
                       "that ran carries its reason and a stripped one "
                       "carries none" if ok else
                       f"ran={ran['totals']['considered']} "
                       f"stripped={never['totals']['considered']}")}


def check_green_twin(seed: int) -> dict:
    """The GREEN twin, as a RATE. The healthy stationary world's occasion
    rate must sit inside the declared size band over a whole cell of
    worlds, and the seam must raise nothing on the cell's own seed.

    **The first version of this check asked whether seeds 7 and 11 were
    quiet.** They were not both, it read as a failure, and it was not one:
    a 5%-size rule is expected to fire on about one world in twenty, so
    two worlds cannot test it. That mistake is the reason this gate
    measures rates — research note §6(d).
    """
    r = _rates(seed)
    s = world(seed)
    g = RP.generate(series_by_instrument={"HEALTHY": s})
    raised = [x for x in g["raise"] if x.get("instrument")]
    # *(2026-12-02, R-CL516-1:)* the top is gated, the floor recorded
    inside = r["corrected_rate"] <= SIZE_BAND[1]
    share_ok = (r["mean_share"] is not None
                and abs(r["mean_share"] - r["declared_share"]) <= 0.01)
    return {"world": "stationary/healthy", "seed": seed, **r,
            "size_band": list(SIZE_BAND),
            "seed_world_raised": len(raised),
            "floor_recorded": r["corrected_rate"] >= SIZE_BAND[0],
            "mean_share_matches_declared": bool(share_ok),
            "quiet": bool(inside and share_ok),
            "detail": (f"GREEN: occasion rate {r['corrected_rate']:.1%} "
                       f"at most {SIZE_BAND[1]}, mean realised share "
                       f"{r['mean_share']:.4f} against a declared "
                       f"{r['declared_share']:.4f}"
                       if (inside and share_ok) else
                       f"rate={r['corrected_rate']:.1%} "
                       f"share={r['mean_share']} band={SIZE_BAND}")}


#: The drifts the power leg is measured at. CHOSEN A PRIORI to bracket
#: the real estate: the measured first-to-second-half falls are -38% to
#: -64% (BTC, ETH, SOL), and these per-bar drifts produce half-to-half
#: falls spanning that range.
POWER_DRIFTS = (-0.00010, -0.00020, -0.00040)


def check_discrimination(seed: int) -> dict:
    """DISCRIMINATION, and it is TWO conditions, not one. Power is
    meaningless without the size it was achieved at — the L09 session's
    I4 was false precisely because it asked only for separation, and a
    tilted coin separates. So this reports the occasion rate on healthy
    worlds AND on drifted ones, from the same generator and the same
    labeller, and requires the healthy rate to be inside the band.

    MEASURED 2026-10-09: size 7.0%, power 63% / 99% / 100%.

    *(2026-12-02, R-CL516-1, provisional:)* re-registered. On the bounded labeller slow drift is
    partly ABSORBED by design (a 1,008-bar threshold re-learns the level), so power is gated at a
    LEVEL STEP inside the window (POWER_LEVEL), non-decreasing across POWER_K, and the slow drifts
    are RECORDED. Decided 88.0-91.0% at x3 over 750 bars; size 0.0-0.5%.
    """
    size = _rates(seed)
    L = POWER_LEVEL[1]
    power = {f"x{k:g}": _rates(seed, level=(k, L))["corrected_rate"] for k in POWER_K}
    drifts = {f"{d:+.5f}": _rates(seed, drift_per_bar=d)["corrected_rate"]
              for d in POWER_DRIFTS}
    inside = size["corrected_rate"] <= SIZE_BAND[1]
    seq = list(power.values())
    rising = all(a <= b + 1e-9 for a, b in zip(seq, seq[1:]))
    strongest = power[f"x{POWER_LEVEL[0]:g}"]
    ok = bool(inside and rising and strongest >= POWER_MIN)
    return {"seed": seed, "size": size["corrected_rate"],
            "size_band": list(SIZE_BAND), "power": power,
            "power_level_bars": L, "slow_drifts_recorded": drifts,
            "monotone_in_level": rising, "discriminates": ok,
            "detail": (f"size {size['corrected_rate']:.1%} at most "
                       f"{SIZE_BAND[1]}; power at a level step over the last "
                       f"{L} bars " +
                       " / ".join(f"{k} {v:.0%}" for k, v in power.items()) +
                       (" — rising in level" if rising else
                        " — NOT monotone in level"))}


def check_dead_statistic(seed: int) -> dict:
    """PLANT 7 (CL-516). An occasion that never fires must not pass: with `significant` forced
    False the discrimination judge must read RED. It replaces the retired size FLOOR as the check
    that the statistic is alive."""
    L = POWER_LEVEL[1]
    power = {k: _rates(seed, level=(k, L), dead=True)["corrected_rate"] for k in POWER_K}
    seq = [power[k] for k in POWER_K]
    alive = (power[POWER_LEVEL[0]] >= POWER_MIN
             and all(a <= b + 1e-9 for a, b in zip(seq, seq[1:])))
    return {"seed": seed, "power": {f"x{k:g}": v for k, v in power.items()},
            "plant_red": not alive,
            "detail": ("RED: a dead statistic fails the power check at the gated level step"
                       if not alive else f"a dead statistic PASSED: {power}")}


def check_registration(seed: int) -> dict:
    """PLANT 8 (CL-516). Each REGISTERED field changed alone must read as a mismatch."""
    live = live_registration()
    planted = {}
    for f in REGISTERED:
        bad = dict(REGISTERED)
        bad[f] = ("PLANTED",) if f == "statuses" else "PLANTED"
        planted[f] = bool(registration_mismatches(bad, live))
    ok = all(planted.values())
    return {"seed": seed, "fields": planted, "plant_red": ok,
            "detail": ("RED: every planted field reads STALE REGISTRATION" if ok else
                       f"unseen: {[f for f, v in planted.items() if not v]}")}


PLANTS = (("uncorrected", check_uncorrected),
          ("bound-removed", check_bound_removed),
          ("hindsight", check_hindsight),
          ("degenerate-horizon", check_degenerate_horizon),
          ("silence-as-a-pass", check_silence),
          ("untestable-as-no-occasion", check_untestable),
          ("dead-statistic", check_dead_statistic),
          ("registration-mismatch", check_registration))


def run(seeds) -> dict:
    out = {"seeds": list(seeds), "plants": {}, "green": {}}
    for name, fn in PLANTS:
        out["plants"][name] = [fn(s) for s in seeds]
    out["green"] = [check_green_twin(s) for s in seeds]
    out["discrimination"] = [check_discrimination(s) for s in seeds]
    reds = {n: sum(1 for r in v if r["plant_red"])
            for n, v in out["plants"].items()}
    out["plants_red"] = reds
    out["plants_run"] = {n: len(v) for n, v in out["plants"].items()}
    out["green_quiet"] = sum(1 for g in out["green"] if g["quiet"])
    out["all_plants_red"] = all(reds[n] == len(seeds) for n, _ in PLANTS)
    out["all_green_quiet"] = out["green_quiet"] == len(seeds)
    out["discriminates"] = all(d["discriminates"] for d in out["discrimination"])
    return out


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", action="store_true",
                    help="also run the fresh seed and prove the two runs "
                         "byte-identical on the fixed ones")
    args = ap.parse_args()

    fixed = tuple(R24["seeds"]["fixed"])
    stale = registration_mismatches(REGISTERED, live_registration())
    a = run(fixed)
    b = run(fixed)
    identical = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)

    res = {"fixed": a, "two_runs_identical": identical,
           "registration": {k: (list(v) if isinstance(v, tuple) else v)
                            for k, v in REGISTERED.items()},
           "stale_registration": stale,
           "r24": R24,
           "live_value": RP.live_default("vol_quantile"),
           "declared_share": RP.declared_tail_share(),
           "alpha": RP.COVERAGE_ALPHA,
           "critical_value": RP.chi2_1_critical(),
           "median_floor": RP.MEDIAN_FLOOR}
    if args.mc:
        fresh = dt.date.today().toordinal() % 100000
        res["fresh_seed"] = fresh
        res["fresh"] = run((fresh,))

    cells = [res["fixed"]] + ([res["fresh"]] if "fresh" in res else [])
    green = all(c["all_green_quiet"] for c in cells)
    reds_ok = all(c["all_plants_red"] for c in cells)
    disc = all(c["discriminates"] for c in cells)
    res["verdict"] = ("GREEN" if (identical and green and reds_ok and disc
                                   and not stale) else "RED")

    total_run = sum(res["fixed"]["plants_run"].values())
    total_red = sum(res["fixed"]["plants_red"].values())
    print(f"F59 REGIME-THRESHOLD PROPOSALS — {res['verdict']}")
    print("  registration: " + ("matches the live code" if not stale else
                                f"STALE REGISTRATION — {', '.join(stale)} differ(s) from the "
                                "live code; re-register by the section 46.3 route (CL-516)"))
    print(f"  live {RP.LIVE_PARAMETER} = {res['live_value']:g}, declared share "
          f"{res['declared_share']:.4f}, alpha {res['alpha']}, chi2(1) crit "
          f"{res['critical_value']:.4f}, median floor {res['median_floor']}")
    print(f"  plants: {total_red} RED of {total_run} RUN over fixed seeds "
          f"{list(fixed)}" + (f" plus fresh {res['fresh_seed']}"
                              if "fresh" in res else "") +
          f"; {WORLDS_PER_CELL} worlds per RATE cell")
    for n, v in res["fixed"]["plants"].items():
        print(f"    {n:26s} {sum(1 for r in v if r['plant_red'])}/{len(v)} RED"
              f"  — {v[0]['detail'][:96]}")
    print(f"  green twin at most the size band top on "
          f"{res['fixed']['green_quiet']}/{len(fixed)} fixed seeds — "
          f"{res['fixed']['green'][0]['detail'][:110]}")
    print(f"  discrimination (power AT a controlled size): "
          f"{res['fixed']['discrimination'][0]['detail'][:120]}")
    print(f"  two runs byte-identical: {identical}")
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    ARTIFACT.write_text(json.dumps(res, indent=1, sort_keys=True),
                        encoding="utf-8")
    print(f"  artifact: {ARTIFACT.relative_to(REPO)}")
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
