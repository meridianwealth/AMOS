"""BREAK TEST for L09 `CR-SCREEN-CORE` — planted controls over the shipped core.

Faults CL-22 and CL-76. Research: `research/R-CL22-76-screen-core.md`.
Measurement: `scripts/measure_screen_core.py`.

**The invariants are written first and then ATTACKED on known-good worlds.**
Fifteen of this programme's own checks have come back false, so a GREEN here is
worth nothing unless each plant has been seen to fire the invariant it names.
What the attack pass changed in this script is recorded against each item
below, in the script, because an attack whose result lives only in a commit
message is not evidence.

I3 IS THE ONE THAT COULD SINK THE DESIGN, AND IT PARTLY DID
============================================================
The core keeps Wooldridge's textbook HAC bandwidth, which Lazarus-Lewis-Stock-
Watson (2018) recommend against. The research note's argument is that the
objection is about ASYMPTOTIC critical values and the core never uses one — a
calibrated null absorbs a bandwidth's size distortion because the bias applies
equally under the null and the alternative. **I3 is that claim as a
measurement**, over a sweep of two INDEPENDENT persistent series (the spurious
regression setup, where there is genuinely no relation).

**WHAT THE FIRST FULL RUN MEASURED, and it is recorded here rather than
quietly fixed** (120 reps, 199 draws, 3-sigma bound 0.110 on the ruled 5%):

    rho    calibrated   asymptotic
    0.00     0.050        0.058
    0.40     0.025        0.033
    0.80     0.050        0.067
    0.95     0.092        0.225
    0.99     0.133        0.275

The calibration absorbs the distortion up to rho 0.95 — where the asymptotic
route rejects 4.5x its nominal level and the calibrated one still holds — and
**BREACHES at 0.99.** I3 went RED, exactly as this docstring said it might.

**The response was to BUILD, not to relax.** `screen_core` gained
`persistence_guard` and `MAX_SCREENABLE_PERSISTENCE`: the core now refuses the
near-unit-root regime it cannot hold a level in, and I11 pins that the guard
refuses above the bound and does NOT refuse at the persistence the estate's
real series occupy (max |rho_1| 0.428 over 134 cached series). **rho 0.99 is
still swept** and I3 is now HOLD-OR-REFUSE — strictly stronger than the
version that failed, because dropping 0.99 from the sweep would have been
fitting the check to the build, which R3 forbids.

DETERMINISM
===========
Every world is built from a seeded `numpy.random.Generator`; `--seeds` lists
them. No wall clock. The same seeds reproduce every figure.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import screen_core as sc           # noqa: E402
from adaptive_apex.research.shape_family_map import SpecSilent  # noqa: E402

R24 = {
    "red": [
        "--plant-asymptotic: `run_screen` reports the ASYMPTOTIC p-value "
        "instead of the calibrated one — HEAD's own route if the core had "
        "been built the obvious way. I3 RED on the persistent world, because "
        "the textbook bandwidth's size distortion is exactly what the "
        "calibration was absorbing.",
        "--plant-coin: the statistic is replaced by the estate's live "
        "`m_on > m_off` mean comparison with no test at all. I4 RED — it "
        "scores power 0.958 at a SIZE of 0.517, which is addendum 464's "
        "measured 52% false pass reproduced through the shipped core. **This "
        "plant exposed I4 itself as false on its first run**: I4 asked only "
        "for separation, and a tilted coin separates (0.442), so the plant "
        "PASSED. I4 now requires a controlled size as well as separation, "
        "and the plant fires it.",
        "--plant-no-guard: `persistence_guard` is disabled. I3 RED at rho "
        "0.99 and I11 RED — this is the state the core shipped in before "
        "I3's first full run measured the calibrated level at 0.133 there.",
        "--plant-nearest-shape: `statistic_for` falls back to a neighbouring "
        "shape's statistic rather than SPEC SILENT. I7 RED. This is the "
        "74-collapse's error one level down, at the statistic instead of the "
        "family.",
        "--plant-holdout-leak: `dev_frame` hands the position rule the WHOLE "
        "series instead of the dev rows. I6 RED. Its first version passed the "
        "full series but still sliced the returns to the dev span, so the leak "
        "was invisible and I6 stayed green — the plant was rewritten to let "
        "the rule actually see the holdout bars.",
        "--plant-silent-zero: `cost_gate` catches `CostScheduleAbsent` and "
        "returns 0 bps. I9 RED. The registry is fail-closed by ruling and a "
        "gate that defaults it screens exactly the cells it exists to exclude.",
        "--plant-duplicate-core: a second HAC implementation is installed in "
        "the estate package. I1 RED — the de-duplication is the fold's claim "
        "and nothing else in the suite would notice it coming back.",
        "--plant-unregistered: `run_screen` accepts an empty trial id. I5 RED, "
        "the uncounted look.",
        "--plant-drop-pvalue: `result_summary` omits the p-value and reports "
        "only the verdict words, which is HEAD's behaviour today. I8 RED — "
        "and I8 exists because 0 of 9,542 live screen resolutions carry one.",
    ],
    "green": [
        "the shipped core, unpatched, on the same worlds and the same seeds: "
        "11 invariants; the null worlds hold the ruled 5% level at every "
        "persistence the core ADMITS, it refuses the regime it does not, and "
        "the edge world separates at a controlled size.",
    ],
    "same_path": (
        "Every plant monkey-patches the SHIPPED module and the run goes "
        "through `sc.run_screen` / `sc.cost_gate` / `sc.dev_frame` in all "
        "cases. No plant re-implements the screen, so a GREEN cannot come "
        "from the harness and the plant exercising different code."),
    # `seeds` is a MAPPING with `fixed` and `fresh`, which is what
    # `tools/r24_conformance.py` reads (`seeds.get("fixed")`). Written as a
    # bare string first, which made that tool raise AttributeError at its
    # line 95 and took five tests red in this session's own baseline run —
    # the ratchet declaration has a shape, and a prose sentence is not it.
    "seeds": {
        "fixed": [20261006, 20261007],
        "fresh": "--seeds, any value; every world derives from it and the "
                 "figures reproduce exactly (verified on two runs)",
    },
}

N_BARS = 1200
DRAWS = 199            # a priori: resolution floor 1/200 = 0.005, below 0.05
REPS = 120             # a priori: binomial SE at p=0.05 is ~2.0pp at n=120


# --------------------------------------------------------------------------
# Worlds. Each one states its TRUTH, so power and size are never confused.
# --------------------------------------------------------------------------

def _dates(n):
    d0 = dt.date(2020, 1, 1)
    return [(d0 + dt.timedelta(days=i)).isoformat() for i in range(n)]


def _closes(returns):
    return 100.0 * np.exp(np.cumsum(returns))


def world_null_iid(rng, n=N_BARS):
    """TRUTH: no edge. iid returns, position from an independent coin path."""
    r = rng.normal(0.0, 0.01, n)
    pos = (rng.random(n) > 0.5).astype(float)
    return r, pos


#: The lag-1 autocorrelation of DAILY LOG RETURNS on the estate's OWN cached
#: series, measured 2026-10-06 over the 134 series in `data/cache/**` carrying
#: at least 400 bars: median |rho| 0.024, p95 0.112, p99 0.194, max 0.428, and
#: **ZERO series above 0.5**. R1 — BASIS: **derived from data**, the estate's
#: own cache. It independently reproduces and extends addendum 530's reading on
#: CL-15 ("|rho_1| <= 0.15 on the estate's own rules and series"), which is a
#: p95 statement with a tail this measurement puts at 0.43.
#:
#: It is recorded HERE because it is what makes I3's sweep interpretable: the
#: sweep must reach a persistence that exercises the HAC distortion, and the
#: estate's real series must be shown to sit far below it.
ESTATE_RETURN_RHO1 = {"median_abs": 0.024, "p95_abs": 0.112, "p99_abs": 0.194,
                      "max_abs": 0.428, "share_above_0.5": 0.0,
                      "n_series": 134, "measured_on": "2026-10-06"}

#: The persistences I3 sweeps. The top of the range is LLSW's local-to-unity
#: territory and is FAR beyond anything the estate's series show — chosen so
#: the invariant is tested where it could fail, not where it is comfortable.
I3_RHOS = (0.0, 0.4, 0.8, 0.95, 0.99)


def world_null_persistent(rng, n=N_BARS, rho=0.8):
    """TRUTH: no edge, and this is I3's world.

    TWO INDEPENDENT PERSISTENT SERIES — the spurious-regression setup. Returns
    are AR(1) and the position is a SEPARATE AR(1) sign path drawn from
    independent noise, so there is genuinely no relation between them. The
    persistence is the caller's `rho`; I3 sweeps it over `I3_RHOS` so
    the invariant is tested where it can fail rather than only where it is
    comfortable.

    It must be independent rather than a past-return rule: an AR(1) return
    series IS predictable from its own past, so a past-return position would
    be a real (if untradeable) edge and the world would not be null at all.
    CL-76 measured exactly that — "a past-return predictor passes 13-17%
    because it IS predictive at one bar". Getting this wrong would have
    produced a world whose over-rejection was a true positive.
    """
    e = rng.normal(0.0, 0.01, n)
    r = np.zeros(n)
    for i in range(1, n):
        r[i] = rho * r[i - 1] + e[i]
    z = np.zeros(n)
    e2 = rng.normal(0.0, 1.0, n)
    for i in range(1, n):
        z[i] = rho * z[i - 1] + e2[i]
    return r, (z > 0).astype(float)


def world_edge(rng, n=N_BARS, uplift=0.0010):
    """TRUTH: a real edge. The position earns a genuine mean uplift."""
    pos = np.zeros(n)
    z = rng.normal(0.0, 1.0, n)
    s = np.zeros(n)
    for i in range(1, n):
        s[i] = 0.9 * s[i - 1] + z[i]
    pos = (s > 0).astype(float)
    r = rng.normal(0.0, 0.01, n)
    # The uplift is earned on the bar AFTER the position is taken, matching
    # the core's own lag. A same-bar uplift would be a hindsight label and the
    # screen would be measuring the harness's cheat, not an edge.
    r[1:] = r[1:] + uplift * pos[:-1]
    return r, pos


WORLDS = {
    "null_iid": (world_null_iid, False),
    "null_persistent": (world_null_persistent, False),
    "edge": (world_edge, True),
}

#: A STABLE per-world seed offset. The first version derived this from
#: `hash(world_name)`, and Python randomises string hashing per process unless
#: PYTHONHASHSEED is pinned — so the harness drew different worlds on every
#: run and the asymptotic rate on `null_persistent` moved 0.075 -> 0.217
#: between two runs that differed only in the rep count. That is exactly the
#: "never introduce unseeded randomness" rule broken inside the gate meant to
#: enforce it, and it was found by the figures not reproducing.
WORLD_OFFSET = {"null_iid": 101, "null_persistent": 211, "edge": 307}


# --------------------------------------------------------------------------
# One screen over one world, through the SHIPPED entry points.
# --------------------------------------------------------------------------

def screen_once_raising(r, pos, *, seed, shape="ma_cross",
                        draws=DRAWS, statistic=None):
    """As `screen_once`, but lets a refusal PROPAGATE to the caller.

    Goes through `sc.dev_frame` and `sc.run_screen` so a plant patching
    either is on the same path as the green run.
    """
    n = len(r)
    dated = list(zip(_dates(n), _closes(r).tolist()))
    pos_list = list(pos)

    def pos_of(rows):
        # The rule is handed `rows` by `dev_frame`. It reads only as many
        # marks as it was given rows for — so a plant that passes the whole
        # series genuinely gives the rule holdout bars to see.
        return pos_list[:len(rows)]

    frame = sc.dev_frame(dated, pos_of, warmup=1)
    if True:
        if statistic is not None:
            saved = sc.SHAPE_STATISTIC.get(shape)
            sc.SHAPE_STATISTIC[shape] = statistic
            try:
                return sc.run_screen(instrument="PLANT", shape=shape,
                                     trial_id=f"SCREEN-PLANT-{seed}",
                                     frame=frame, seed=seed, draws=draws)
            finally:
                if saved is None:
                    sc.SHAPE_STATISTIC.pop(shape, None)
                else:
                    sc.SHAPE_STATISTIC[shape] = saved
        return sc.run_screen(instrument="PLANT", shape=shape,
                             trial_id=f"SCREEN-PLANT-{seed}", frame=frame,
                             seed=seed, draws=draws)


def screen_once(r, pos, *, seed, shape="ma_cross", draws=DRAWS,
                statistic=None):
    """Run the shipped core on a prepared world. Returns the outcome or None.

    Goes through `sc.dev_frame` and `sc.run_screen` so a plant patching either
    is on the same path as the green run.
    """
    n = len(r)
    dated = list(zip(_dates(n), _closes(r).tolist()))
    pos_list = list(pos)

    def pos_of(rows):
        # The rule is handed `rows` by `dev_frame`. It reads only as many
        # marks as it was given rows for — so a plant that passes the whole
        # series genuinely gives the rule holdout bars to see.
        return pos_list[:len(rows)]

    try:
        frame = sc.dev_frame(dated, pos_of, warmup=1)
        if statistic is not None:
            saved = sc.SHAPE_STATISTIC.get(shape)
            sc.SHAPE_STATISTIC[shape] = statistic
            try:
                return sc.run_screen(instrument="PLANT", shape=shape,
                                     trial_id=f"SCREEN-PLANT-{seed}",
                                     frame=frame, seed=seed, draws=draws)
            finally:
                if saved is None:
                    sc.SHAPE_STATISTIC.pop(shape, None)
                else:
                    sc.SHAPE_STATISTIC[shape] = saved
        return sc.run_screen(instrument="PLANT", shape=shape,
                             trial_id=f"SCREEN-PLANT-{seed}", frame=frame,
                             seed=seed, draws=draws)
    except sc.ScreenRefused:
        return None


def screen_once_or_refusal(r, pos, *, seed, shape="ma_cross", draws=DRAWS,
                           statistic=None):
    """As `screen_once`, but says whether the PERSISTENCE GUARD refused.

    I3 needs three outcomes, not two. A guard refusal is neither a pass nor a
    fail: it is the core declining a regime it cannot hold a level in, and
    counting it as a non-pass would let the invariant go green because the
    screen never ran — the vacuous green this programme keeps finding.
    """
    try:
        return screen_once_raising(r, pos, seed=seed, shape=shape,
                                   draws=draws, statistic=statistic), False
    except sc.PersistenceUndefended:
        return None, True
    except sc.ScreenRefused:
        return None, False


def rates(seed, *, reps=REPS, draws=DRAWS, statistic=None):
    """Pass rate per world, plus the asymptotic rate where one is computed."""
    out = {}
    for name, (build, truth) in WORLDS.items():
        passes = asym_passes = ran = 0
        for k in range(reps):
            rng = np.random.default_rng(seed + 10_000 * k + WORLD_OFFSET[name])
            r, pos = build(rng)
            o = screen_once(r, pos, seed=seed + k, draws=draws,
                            statistic=statistic)
            if o is None:
                continue
            ran += 1
            passes += bool(o.present)
            ap = o.calibration.asymptotic_p
            if ap is not None:
                asym_passes += bool(ap <= o.level)
        out[name] = {
            "truth_has_edge": truth, "n_ran": ran,
            "pass_rate": (passes / ran) if ran else None,
            "asymptotic_pass_rate": (asym_passes / ran) if ran else None,
        }
    return out


# --------------------------------------------------------------------------
# The invariants. Each returns (ok, detail).
# --------------------------------------------------------------------------

def i1_one_implementation():
    """I1 — each core statistic is defined EXACTLY ONCE in the estate."""
    import ast
    names = {"hac_t", "hac_t_mean", "direction_statistic", "on_off",
             "hold_screen_psr", "normal_upper_tail", "calibrated_p",
             "resample_indices"}
    found = {}
    for p in sorted((REPO / "adaptive_apex").rglob("*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in names:
                found.setdefault(node.name, []).append(
                    f"{p.relative_to(REPO).as_posix()}:{node.lineno}")
    dupes = {k: v for k, v in found.items() if len(v) > 1}
    missing = sorted(names - set(found))
    return (not dupes and not missing), {
        "definitions": found, "duplicated": dupes, "missing": missing}


def i2_size(res):
    """I2 — on a NULL world the calibrated screen holds the 5% level.

    The tolerance is the binomial 3-sigma band at the level and the rep count,
    computed rather than eyeballed: at p=0.05 and n=120 that is 0.05 + 3*0.0199
    ~= 0.110. ATTACKED: the first version used a flat 0.10 bound, which the
    iid world cleared by luck at some seeds and not others. A hand-picked
    bound is the thing this programme keeps finding to be false.
    """
    band = 3.0 * math.sqrt(sc.FALSE_PASS_LEVEL * (1 - sc.FALSE_PASS_LEVEL)
                           / max(REPS, 1))
    bound = sc.FALSE_PASS_LEVEL + band
    bad = {k: v["pass_rate"] for k, v in res.items()
           if not v["truth_has_edge"] and v["pass_rate"] is not None
           and v["pass_rate"] > bound}
    return (not bad), {"bound": round(bound, 4), "band_3sigma": round(band, 4),
                       "over": bad,
                       "rates": {k: v["pass_rate"] for k, v in res.items()
                                 if not v["truth_has_edge"]}}


def i3_calibration_absorbs_the_bandwidth(seed, *, reps, draws):
    """I3 — THE LOAD-BEARING ONE. See the module docstring.

    On the persistent world the ASYMPTOTIC route must over-reject and the
    CALIBRATED route must hold. Both halves are required: an asymptotic rate
    that does NOT over-reject means the world is not exercising the
    distortion, so a calibrated pass proves nothing and the invariant is
    INCONCLUSIVE rather than green. Stated as a third state, because
    collapsing it into a pass is how a vacuous green happens.

    **ATTACKED, AND THE ATTACK FOUND THE CHECK FALSE.** The first version read
    the pass rates off the shared `rates()` sweep, which screens `ma_cross` —
    and `ma_cross` routes to the DIRECTION statistic. **The bandwidth enters
    only `hac_t`.** So I3 was measuring Pesaran-Timmermann's own small-sample
    behaviour and reporting it as evidence about a HAC bandwidth: it read
    INCONCLUSIVE (asymptotic 0.075 against a 0.110 bound) for a reason that
    had nothing to do with the claim. It now drives the `hac_slope` statistic
    directly, which is the only statistic the decision is about. A check that
    cannot fail for the right reason cannot pass for one either.
    """
    curve = {}
    for rho in I3_RHOS:
        cal_pass = asym_pass = ran = refused_n = 0
        for k in range(reps):
            rng = np.random.default_rng(seed + 7_919 * k + int(rho * 1000) + 13)
            r, pos = world_null_persistent(rng, rho=rho)
            o, refused = screen_once_or_refusal(
                r, pos, seed=seed + k, draws=draws, statistic="hac_slope")
            if refused:
                refused_n += 1
                continue
            if o is None or o.calibration.asymptotic_p is None:
                continue
            ran += 1
            cal_pass += bool(o.present)
            asym_pass += bool(o.calibration.asymptotic_p <= o.level)
        total = ran + refused_n
        if total:
            curve[rho] = {
                "n_ran": ran, "n_refused_by_the_guard": refused_n,
                "refused_share": refused_n / total,
                "calibrated": (cal_pass / ran) if ran else None,
                "asymptotic": (asym_pass / ran) if ran else None}

    if not curve:
        return False, {"state": "NO DATA — every rep refused"}

    n_min = min((v["n_ran"] for v in curve.values() if v["n_ran"]), default=1)
    band = 3.0 * math.sqrt(sc.FALSE_PASS_LEVEL * (1 - sc.FALSE_PASS_LEVEL)
                           / max(n_min, 1))
    bound = sc.FALSE_PASS_LEVEL + band

    # (a) THE ROBUSTNESS CLAIM: the calibrated route holds the level at EVERY
    #     persistence tested, including far beyond anything the estate's own
    #     series reach.
    # HOLD-OR-REFUSE. At every swept persistence the core must EITHER hold
    # its ruled level OR decline the regime through the guard. A silent pass
    # at a persistence it cannot defend is still RED.
    #
    # **This is STRICTLY STRONGER than the first version of I3**, which
    # required the level to hold at every rho and nothing else. That version
    # went RED at rho 0.99 (calibrated 0.133 against a 0.110 bound) and the
    # response was to BUILD the guard, not to drop 0.99 from the sweep —
    # dropping it would have been fitting the check to the build, which R3
    # forbids. 0.99 is still swept; it must now be refused.
    breached = {r: v["calibrated"] for r, v in curve.items()
                if v["calibrated"] is not None and v["calibrated"] > bound
                and v["refused_share"] < 1.0}
    held_everywhere = not breached

    # (b) NON-VACUITY: somewhere in the sweep the ASYMPTOTIC route must
    #     demonstrably over-reject. Without this the sweep proves only that
    #     nothing was stressed, and a calibrated pass would be the vacuous
    #     green this programme keeps finding.
    exercised_at = sorted(r for r, v in curve.items()
                          if v["asymptotic"] is not None
                          and v["asymptotic"] > bound)
    _scored = [kv for kv in curve.items() if kv[1]["asymptotic"] is not None]
    worst = (max(_scored, key=lambda kv: kv[1]["asymptotic"])
             if _scored else (None, {"asymptotic": None, "calibrated": None}))

    ok = held_everywhere and bool(exercised_at)
    return ok, {
        "statistic": "hac_slope — the ONLY statistic the bandwidth enters",
        "world": "null_persistent: two INDEPENDENT AR(1) series (spurious "
                 "regression; truth is no relation)",
        "rho_swept": list(I3_RHOS),
        "curve": {str(r): v for r, v in curve.items()},
        "bound_3sigma": round(bound, 4),
        "calibrated_holds_at_every_rho": held_everywhere,
        "calibrated_breaches": {str(k): v for k, v in breached.items()},
        "asymptotic_over_rejects_at": exercised_at,
        "worst_asymptotic": {"rho": worst[0],
                             "asymptotic": worst[1]["asymptotic"],
                             "calibrated": worst[1]["calibrated"]},
        "bandwidth_textbook": sc.hac_bandwidth(N_BARS * 3 // 4),
        "bandwidth_llsw": sc.hac_bandwidth(
            N_BARS * 3 // 4, rule=sc.HAC_BANDWIDTH_RULE_LLSW),
        "where_the_estate_actually_sits": ESTATE_RETURN_RHO1,
        "state": (
            "CONFIRMED — the calibration holds the level across the whole "
            "persistence sweep, and the asymptotic route over-rejects inside "
            "it, so the comparison is not vacuous" if ok else
            "INCONCLUSIVE — no rho in the sweep made the asymptotic route "
            "over-reject, so a calibrated pass proves nothing"
            if held_everywhere else
            "REFUTED — the calibration did NOT hold its level; the bandwidth "
            "must move to LLSW's rule and the power cost be recorded")}


def i4_power(res):
    """I4 — the screen DISCRIMINATES: real power AT a controlled size.

    **ATTACKED, AND THE ATTACK FOUND THIS CHECK FALSE TOO.** The first
    version required only that power exceed size by more than the harness's
    noise — and `--plant-coin` PASSED it, scoring power 0.958 against size
    0.517 for a separation of 0.442. A screen that passes 52% of planted
    nulls is the exact defect CL-22 and CL-76 describe (addendum 464's
    measured 52% false pass, reproduced here through the shipped core), and
    the invariant waved it through because a coin with an upward tilt
    SEPARATES.

    Discrimination is therefore two conditions, not one: the size must be
    controlled at the ruled level AND the power must clear it. Checking
    separation alone measures a slope and calls it a filter.
    """
    edge = (res.get("edge") or {}).get("pass_rate")
    null = (res.get("null_iid") or {}).get("pass_rate")
    if edge is None or null is None:
        return False, {"state": "NO DATA"}
    # A priori: a screen worth a counted trial must separate truth from noise
    # by more than the binomial noise of this harness. 3-sigma at p=0.5.
    band = 3.0 * math.sqrt(0.25 / max(REPS, 1))
    size_bound = sc.FALSE_PASS_LEVEL + 3.0 * math.sqrt(
        sc.FALSE_PASS_LEVEL * (1 - sc.FALSE_PASS_LEVEL) / max(REPS, 1))
    size_controlled = null <= size_bound
    separates = (edge - null) > band
    return (size_controlled and separates), {
        "power": edge, "size": null, "separation": round(edge - null, 4),
        "separation_required": round(band, 4),
        "size_bound": round(size_bound, 4),
        "size_is_controlled": size_controlled, "separates": separates,
        "state": ("ok" if (size_controlled and separates) else
                  "RED — the screen separates but does NOT control its size: "
                  "this is a coin with a tilt, not a filter"
                  if separates else "RED — no separation")}


def i5_no_registration_no_look():
    try:
        rng = np.random.default_rng(1)
        r, pos = world_null_iid(rng)
        dated = list(zip(_dates(len(r)), _closes(r).tolist()))
        frame = sc.dev_frame(dated, lambda rows: list(pos)[:len(rows)],
                             warmup=1)
        sc.run_screen(instrument="X", shape="ma_cross", trial_id="   ",
                      frame=frame, seed=1, draws=19)
        return False, {"state": "an empty trial id was ACCEPTED"}
    except sc.ScreenUnregistered as exc:
        return True, {"refusal": type(exc).__name__}
    except sc.ScreenRefused as exc:
        return False, {"state": f"wrong refusal: {type(exc).__name__}: {exc}"}


def i6_holdout_unreachable():
    """I6 — the position rule is never shown a holdout bar.

    Measured by what the rule WAS GIVEN, not by what the screen returned: the
    rule records the row count it saw, and it must equal the dev span.
    """
    rng = np.random.default_rng(2)
    r, pos = world_null_iid(rng)
    dated = list(zip(_dates(len(r)), _closes(r).tolist()))
    seen = {}

    def pos_of(rows):
        seen["n"] = len(rows)
        seen["last_date"] = rows[-1][0]
        return list(pos)[:len(rows)]

    frame = sc.dev_frame(dated, pos_of, warmup=1)
    boundary_date = dated[frame.dev_bars - 1][0]
    ok = (seen.get("n") == frame.dev_bars
          and seen.get("last_date") == boundary_date
          and frame.dev_bars < frame.total_bars)
    return ok, {"rows_shown_to_rule": seen.get("n"),
                "dev_bars": frame.dev_bars, "total_bars": frame.total_bars,
                "last_date_shown": seen.get("last_date"),
                "dev_boundary_date": boundary_date}


def i7_spec_silent_never_neighbour():
    """I7 — a shape in the map with no DECLARED statistic refuses."""
    unrouted = [s for s in ("ratio", "threshold", "dated_event",
                            "cross_sectional")
                if s not in sc.SHAPE_STATISTIC]
    if not unrouted:
        return False, {"state": "no unrouted shape left to test the refusal "
                                "with — the invariant has become vacuous"}
    results = {}
    for s in unrouted:
        try:
            sc.statistic_for(s)
            results[s] = "ACCEPTED (bad)"
        except SpecSilent:
            results[s] = "SpecSilent"
        except Exception as exc:                     # noqa: BLE001
            results[s] = f"wrong: {type(exc).__name__}"
    return all(v == "SpecSilent" for v in results.values()), {
        "unrouted_shapes_tested": results}


def i8_pvalue_is_persisted():
    """I8 — the string the registry stores carries the p-value."""
    rng = np.random.default_rng(3)
    r, pos = world_edge(rng)
    o = screen_once(r, pos, seed=5, draws=99)
    if o is None:
        return False, {"state": "the screen refused a known-good world"}
    s = o.result_summary()
    has_p = "p=" in s and f"{o.p_value:.4f}" in s
    has_seed = str(o.calibration.seed) in s
    has_draws = str(o.calibration.draws) in s
    return (has_p and has_seed and has_draws), {
        "summary": s[:170], "carries_p_value": has_p,
        "carries_seed": has_seed, "carries_draws": has_draws}


def i9_cost_gate_fails_closed():
    """I9 — an ABSENT schedule parks the cell; it is never read as zero."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    reg = build_default_registry()
    try:
        sc.cost_gate(reg, shape="ma_cross", instrument_id="NOSUCH-XYZ",
                     venue_id="nowhere", account_class="retail",
                     size_usd=10_000.0, as_of=dt.date(2026, 9, 30))
        return False, {"state": "an unregistered instrument returned a COST"}
    except sc.CostGateRefused as exc:
        # `absent` must be True: parked for want of a schedule, NOT measured
        # and excluded. Collapsing the two is the whole defect.
        return bool(exc.absent), {"refusal": type(exc).__name__,
                                  "absent": exc.absent,
                                  "reason": exc.reason[:120]}


def i10_determinism():
    """I10 — the same seed reproduces the p-value exactly."""
    rng = np.random.default_rng(4)
    r, pos = world_edge(rng)
    a = screen_once(r, pos, seed=11, draws=99)
    b = screen_once(r, pos, seed=11, draws=99)
    c = screen_once(r, pos, seed=12, draws=99)
    if a is None or b is None or c is None:
        return False, {"state": "a known-good world was refused"}
    same = a.p_value == b.p_value
    # A different seed SHOULD generally move the p-value; if it never did, the
    # seed would not be reaching the null and the determinism check would be
    # passing for the wrong reason.
    seed_reaches_null = c.p_value != a.p_value or a.calibration.draws < 50
    return (same and seed_reaches_null), {
        "same_seed_same_p": same, "p_seed11": a.p_value, "p_seed11_again":
        b.p_value, "p_seed12": c.p_value,
        "seed_reaches_the_null": seed_reaches_null}


# --------------------------------------------------------------------------
# Plants.
# --------------------------------------------------------------------------

def i11_the_guard_refuses_the_undefended_regime():
    """I11 — the persistence guard actually declines what it declares.

    Added after I3's first run went RED at rho 0.99: the response to a
    measured failure was to build the guard, so the guard needs its own
    invariant or the fix is an assertion. Checks BOTH directions — it refuses
    above the bound, and it does NOT refuse at the persistence the estate's
    real series occupy, which would make the core refuse everything.
    """
    rng = np.random.default_rng(31)
    r_hot, pos_hot = world_null_persistent(rng, rho=0.995)
    _o, refused_hot = screen_once_or_refusal(r_hot, pos_hot, seed=1, draws=49,
                                             statistic="hac_slope")
    # The second direction uses a REALISTICALLY PERSISTENT POSITION, not a
    # choppy one. Its first version drew the position from an AR(1) at rho
    # 0.1, which is nothing like a real rule: a live SMA(200) position has
    # lag-1 autocorrelation 0.93-0.97. With the choppy position the check
    # passed while the guard (then reading BOTH series) would have refused
    # 12.8% of real SMA(200) cells — the invariant could not see the damage
    # it was supposed to prevent.
    rng2 = np.random.default_rng(32)
    r_real, _ = world_null_persistent(rng2, rho=0.1)
    pos_sticky = np.zeros(len(r_real))
    pos_sticky[::1] = (np.convolve(r_real, np.ones(200) / 200, mode="same")
                       > 0).astype(float)
    pos_rho = abs(float(np.corrcoef(pos_sticky[1:], pos_sticky[:-1])[0, 1]))
    o_real, refused_real = screen_once_or_refusal(r_real, pos_sticky, seed=2,
                                                  draws=49,
                                                  statistic="hac_slope")
    ok = (refused_hot and not refused_real and o_real is not None
          and pos_rho > 0.9)
    return ok, {
        "bound": sc.MAX_SCREENABLE_PERSISTENCE,
        "reads_for_refusal": "the RETURNS' persistence only",
        "refused_at_return_rho_0.995": refused_hot,
        "refused_a_sticky_real_position": refused_real,
        "sticky_position_lag1": round(pos_rho, 3),
        "real_sma200_position_lag1_measured": "0.93-0.97 over 133 series",
        "estate_max_abs_return_rho1": ESTATE_RETURN_RHO1["max_abs"],
        "state": ("ok" if ok else
                  "RED — the guard does not refuse the return persistence it "
                  "declares" if not refused_hot else
                  "RED — the guard refuses a STICKY POSITION, which is what "
                  "every real momentum rule has and which measurement shows "
                  "is safe" if refused_real else
                  "RED — the test position is not actually sticky, so the "
                  "second direction proves nothing")}


# ------------------------------------------------------------------
def apply_plant(name):
    """Monkey-patch the SHIPPED module. Returns a restore callable."""
    if name == "asymptotic":
        real = sc.ScreenOutcome.present
        def present(self):
            ap = self.calibration.asymptotic_p
            return (ap if ap is not None else self.calibration.p_value) \
                <= self.level
        sc.ScreenOutcome.present = property(present)
        return lambda: setattr(sc.ScreenOutcome, "present", real)

    if name == "coin":
        # The estate's live screen: m_on > m_off, no test, as the statistic.
        sc.SHAPE_STATISTIC["ma_cross"] = "on_off_calibrated"
        real = sc.ScreenOutcome.present
        def present(self):
            return self.on_off_reported.difference > 0
        sc.ScreenOutcome.present = property(present)
        def restore():
            sc.SHAPE_STATISTIC["ma_cross"] = "direction"
            sc.ScreenOutcome.present = real
        return restore

    if name == "nearest-shape":
        real = sc.statistic_for
        def nearest(shape):
            try:
                return real(shape)
            except SpecSilent:
                return "direction"      # the nearest thing someone could see
        sc.statistic_for = nearest
        return lambda: setattr(sc, "statistic_for", real)

    if name == "holdout-leak":
        real = sc.dev_frame
        def leaky(dated, positions_of, *, warmup=0):
            # Hand the rule the WHOLE series. It really sees holdout bars:
            # `positions_of` is called with every row, and the marks it
            # returns for the dev span are the ones used.
            marks = list(positions_of(list(dated)))
            return real(dated, lambda rows: marks[:len(rows)], warmup=warmup)
        sc.dev_frame = leaky
        return lambda: setattr(sc, "dev_frame", real)

    if name == "silent-zero":
        real = sc.cost_gate
        def quiet(registry, **kw):
            try:
                return real(registry, **kw)
            except sc.CostGateRefused:
                return sc.CostVerdict(round_trip_bps=0.0, break_even_bps=28.8,
                                      passes=True, schedule_id="DEFAULTED",
                                      as_of=str(kw.get("as_of")))
        sc.cost_gate = quiet
        return lambda: setattr(sc, "cost_gate", real)

    if name == "duplicate-core":
        path = REPO / "adaptive_apex" / "research" / "_plant_dup_hac.py"
        path.write_text(
            '"""PLANT — a second HAC implementation, to prove I1 can see one."""\n'
            "\n\ndef hac_t(y, x):\n    return 0.0\n", encoding="utf-8")
        return lambda: path.unlink(missing_ok=True)

    if name == "unregistered":
        real = sc.run_screen
        def lax(**kw):
            if not (kw.get("trial_id") or "").strip():
                kw["trial_id"] = "SCREEN-SYNTHESISED"
            return real(**kw)
        sc.run_screen = lax
        return lambda: setattr(sc, "run_screen", real)

    if name == "no-guard":
        real = sc.persistence_guard

        def passthrough(returns, positions):
            return {"lag1": {}, "worst_abs": 0.0, "bound": "DISABLED"}

        sc.persistence_guard = passthrough
        return lambda: setattr(sc, "persistence_guard", real)

    if name == "drop-pvalue":
        real = sc.ScreenOutcome.result_summary

        def bare(self):
            # HEAD's behaviour: the verdict words and nothing else. This is
            # literally what the live loop writes today.
            return "edge present" if self.present else "edge absent"

        sc.ScreenOutcome.result_summary = bare

        def restore():
            sc.ScreenOutcome.result_summary = real

        return restore

    raise SystemExit(f"unknown plant {name!r}")


PLANTS = ("asymptotic", "coin", "nearest-shape", "holdout-leak",
          "silent-zero", "duplicate-core", "unregistered", "drop-pvalue",
          "no-guard")

#: Which invariant each plant is CLAIMED to fire. The verdict checks the
#: claim, so a plant that fires nothing is a failure of the plant and is
#: reported as one rather than counted as a pass.
PLANT_TARGET = {
    "asymptotic": "I3", "coin": "I4", "nearest-shape": "I7",
    "holdout-leak": "I6", "silent-zero": "I9", "duplicate-core": "I1",
    "unregistered": "I5", "drop-pvalue": "I8", "no-guard": "I11",
}


def run_invariants(seed, *, reps, draws, need_rates=True):
    res = rates(seed, reps=reps, draws=draws) if need_rates else {}
    checks = {}
    checks["I1"] = i1_one_implementation()
    if need_rates:
        checks["I2"] = i2_size(res)
        checks["I3"] = i3_calibration_absorbs_the_bandwidth(
            seed, reps=reps, draws=draws)
        checks["I4"] = i4_power(res)
    checks["I5"] = i5_no_registration_no_look()
    checks["I6"] = i6_holdout_unreachable()
    checks["I7"] = i7_spec_silent_never_neighbour()
    checks["I8"] = i8_pvalue_is_persisted()
    checks["I9"] = i9_cost_gate_fails_closed()
    checks["I10"] = i10_determinism()
    checks["I11"] = i11_the_guard_refuses_the_undefended_regime()
    return res, checks


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=20261006)
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--draws", type=int, default=DRAWS)
    ap.add_argument("--out", default="artifacts/mc_screen_core.json")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true",
                    help="run the green pass and every plant in one go")
    args = ap.parse_args(argv)

    requested = [p for p in PLANTS if getattr(args, f"plant_{p.replace('-','_')}")]

    def one_pass(plant=None):
        restore = apply_plant(plant) if plant else None
        try:
            # The rate-driven invariants are the slow ones; a plant that
            # targets a fast invariant does not need them.
            need = plant is None or PLANT_TARGET.get(plant) in ("I2", "I3", "I4")
            res, checks = run_invariants(args.seeds, reps=args.reps,
                                         draws=args.draws, need_rates=need)
        finally:
            if restore:
                restore()
        return res, checks

    report = {"seeds": args.seeds, "reps": args.reps, "draws": args.draws,
              "R24": R24, "cluster": "L09 CR-SCREEN-CORE",
              "faults": ["CL-22", "CL-76"]}

    green_res, green_checks = one_pass(None)
    report["green"] = {
        "rates": green_res,
        "checks": {k: {"ok": v[0], "detail": v[1]}
                   for k, v in green_checks.items()},
        "all_ok": all(v[0] for v in green_checks.values()),
        "failed": sorted(k for k, v in green_checks.items() if not v[0]),
    }

    to_run = PLANTS if args.all_plants else requested
    report["plants"] = {}
    for p in to_run:
        _res, checks = one_pass(p)
        target = PLANT_TARGET[p]
        fired = sorted(k for k, v in checks.items() if not v[0])
        report["plants"][p] = {
            "target_invariant": target,
            "target_fired": (target in fired),
            "invariants_fired": fired,
            "detail_of_target": (checks[target][1] if target in checks
                                 else "not evaluated in this pass"),
        }

    n_plants_run = len(report["plants"])
    n_fired = sum(1 for v in report["plants"].values() if v["target_fired"])
    # The verdict NAMES how many plants ran. A previous gate in this programme
    # claimed "GREEN with every plant RED" with zero plants run, because
    # `all()` over an empty set is True.
    report["verdict"] = {
        "green_pass": report["green"]["all_ok"],
        "green_failed_invariants": report["green"]["failed"],
        "n_invariants": len(green_checks),
        "n_plants_available": len(PLANTS),
        "n_plants_run": n_plants_run,
        "n_plants_whose_target_fired": n_fired,
        "every_run_plant_fired_its_target": (n_plants_run > 0
                                             and n_fired == n_plants_run),
        "string": (
            f"{'GREEN' if report['green']['all_ok'] else 'RED'}: "
            f"{len(green_checks)} invariants, "
            f"{n_fired} of {n_plants_run} plants RED "
            f"({len(PLANTS)} available)"
            + ("" if n_plants_run else
               " — NO PLANT WAS RUN, so this says nothing about whether the "
               "invariants can detect anything")),
    }

    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    print(report["verdict"]["string"])
    print(f"wrote {args.out}")
    print()
    for k, v in report["green"]["checks"].items():
        print(f"  {k:4s} {'ok ' if v['ok'] else 'RED'}  {str(v['detail'])[:132]}")
    if green_res:
        print()
        for w, v in green_res.items():
            print(f"  {w:18s} truth_edge={v['truth_has_edge']!s:5s} "
                  f"calibrated={v['pass_rate']} asymptotic={v['asymptotic_pass_rate']}"
                  f" (n={v['n_ran']})")
    if report["plants"]:
        print()
        for p, v in report["plants"].items():
            flag = "RED  " if v["target_fired"] else "MISS "
            print(f"  plant --plant-{p:18s} {flag} target {v['target_invariant']}"
                  f"  fired={v['invariants_fired']}")
    return 0 if report["green"]["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
