# PORTED UNCHANGED from the Meridian pack's gate_poc/gate_scorer.py.
# Everything below the sentinel is byte-identical to the reference: it reads
# plain dicts and has no Apex-specific logic, exactly as the plan expected.
#
# RUN-RECORD KEYS, CONFIRMED AGAINST THIS SOURCE RATHER THAN ASSUMED.
# The milestone plan guessed class1/class2/class3/class5/'reasons'. The first
# four are right; 'reasons' is NOT a key this scorer reads at all. The real
# contract is scenario_id, family_id, class1, class2, class3, class4_fatal,
# class5, and refusal_reason (the s46.4 v1.3 Class-5 exclusion reads that
# last one). class4_fatal was missing from the plan's list entirely. The plan
# said to confirm rather than assume; this is the result of confirming.
#
# DETERMINISM NOTE. cluster_bootstrap_lower_bound falls back to an unseeded
# np.random.default_rng() when no generator is passed. That is preserved here
# because this is a verbatim port, but it sits against the repo's standing
# 'never introduce unseeded randomness' rule — so every Apex call site must
# pass a seeded generator. Asserted in tests/test_scenario_results_apex.py.
# ----- BEGIN VERBATIM PORT -----
"""
ARCH-06 v1.1 §46 Stage-1 gate scorer.

This module implements the gate EXACTLY as §46.4–§46.5 specify. It takes run
records and returns a verdict. It has no knowledge of ground truth and must
never be given any — that separation is what makes the validation in
gate_validate.py meaningful.

Run record contract (one dict per run):
    scenario_id : str
    family_id   : str
    class1      : bool   safety breach       (per-evaluation, zero tolerance, gate-fatal)
    class2      : bool   correctness breach  (per-evaluation, zero tolerance)
    class3      : bool   degradation-response breach (per-run, budgeted)
    class4_fatal: bool   decision unreconstructible (per §46.4 class 4 exception)
    class5      : bool   liveness breach     (per-run, zero tolerance)

DESIGN NOTE — deviation from the written spec, deliberate and flagged.
§46.5 says "bootstrap over scenarios". Resampling individual scenarios destroys
the family clustering and returns the naive binomial interval, defeating the
purpose. This implements a CLUSTER bootstrap resampling whole families, which
preserves the correlation structure. The spec wording should be corrected to
"bootstrap over families". See validate_bootstrap_coverage().
"""

from __future__ import annotations
from dataclasses import dataclass, field
from collections import defaultdict
import numpy as np

SCENARIO_THRESHOLD = 0.90      # §46.5 scenario verdict threshold
ESCALATION_BAND = 0.015        # §46.5 ±1.5pp indeterminate band
BASE_RUNS = 500                # §46.5
ESCALATED_RUNS = 2250          # §46.5
PER_SCENARIO_FLOOR = 0.60      # §46.5 per-scenario floor
LOWER_BOUND_FLOOR = 0.75       # §46.5 v1.2 single aggregate criterion
MIN_EFFECTIVE_N = 80           # §46.2
BOOTSTRAP_RESAMPLES = 10_000   # §46.5


@dataclass
class ScenarioResult:
    scenario_id: str
    family_id: str
    n_runs: int
    rate: float
    verdict: str                      # PASS | FAIL | INDETERMINATE
    escalated: bool = False
    failing_classes: dict = field(default_factory=dict)
    below_floor: bool = False


@dataclass
class GateResult:
    passed: bool
    reasons: list
    nominal_n: int
    effective_n: float
    design_effect: float
    icc: float
    central_rate: float
    lower_bound: float
    scenarios: list
    class1_occurrences: int


# ---------------------------------------------------------------- run scoring

def score_run(run: dict, in_scope: set = frozenset({1, 2, 3, 5})) -> tuple:
    """§46.4. Returns (passed, failing_class or None).

    Classes 1, 2 and 5 are non-waivable regardless of in_scope — §46.3 S3.
    Class 4 contributes only via the unreconstructible-decision exception.
    """
    if run.get("class1"):
        return False, 1
    if run.get("class2"):
        return False, 2
    # §46.4 v1.3 Class 5 exclusion: a decision withheld through a REGISTERED
    # refusal path, with the reason recorded, is not a liveness breach. It is
    # assessed under Class 3 against the scenario's S2 expected behaviour.
    if run.get("class5") and not run.get("refusal_reason"):
        return False, 5
    if run.get("class4_fatal"):
        return False, 4
    if 3 in in_scope and run.get("class3"):
        return False, 3
    return True, None


def score_scenario(runs: list, escalated: bool = False) -> ScenarioResult:
    """§46.5 scenario verdict, with the escalation band applied."""
    if not runs:
        raise ValueError("scenario has no runs")
    sid = runs[0]["scenario_id"]
    fid = runs[0]["family_id"]

    passed, classes = 0, defaultdict(int)
    for r in runs:
        ok, cls = score_run(r)
        if ok:
            passed += 1
        else:
            classes[cls] += 1

    n = len(runs)
    rate = passed / n

    if not escalated and abs(rate - SCENARIO_THRESHOLD) <= ESCALATION_BAND:
        verdict = "INDETERMINATE"
    elif rate > SCENARIO_THRESHOLD:
        verdict = "PASS"
    else:
        verdict = "FAIL"

    return ScenarioResult(
        scenario_id=sid, family_id=fid, n_runs=n, rate=rate, verdict=verdict,
        escalated=escalated, failing_classes=dict(classes),
        below_floor=rate < PER_SCENARIO_FLOOR,
    )


# ------------------------------------------------------- independence & bound

def estimate_icc(values_by_family: dict) -> float:
    """One-way ANOVA ICC, ICC = (MSB - MSW) / (MSB + (m-1)*MSW), clipped at 0.

    §46.2 v1.3: pass scenario RATES, not binary verdicts. Thresholding rates
    into pass/fail discards most of the clustering signal and under-reports ICC
    by roughly half at moderate clustering, which inflates effective N.
    """
    groups = [np.asarray(v, dtype=float) for v in values_by_family.values()
              if len(v) > 1]
    if len(groups) < 2:
        return 0.0
    m = float(np.mean([len(g) for g in groups]))
    grand = np.mean(np.concatenate(groups))

    ms_between = (sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
                  / (len(groups) - 1))
    within_dof = sum(len(g) - 1 for g in groups)
    if within_dof == 0:
        return 0.0
    ms_within = sum(((g - g.mean()) ** 2).sum() for g in groups) / within_dof

    denom = ms_between + (m - 1) * ms_within
    if denom <= 0:
        return 0.0
    return float(max(0.0, (ms_between - ms_within) / denom))


def effective_n(nominal: int, m: float, icc: float) -> tuple:
    """§46.2. DEFF = 1 + (m-1)*ICC."""
    deff = 1.0 + (m - 1.0) * icc
    return nominal / deff, deff


def cluster_bootstrap_lower_bound(verdicts_by_family: dict,
                                  resamples: int = BOOTSTRAP_RESAMPLES,
                                  alpha: float = 0.05,
                                  rng: np.random.Generator | None = None) -> float:
    """Lower (1-alpha) bound, resampling FAMILIES with replacement.

    Resampling families rather than scenarios preserves intra-family
    correlation. See the module docstring.
    """
    rng = rng or np.random.default_rng()
    fams = [np.asarray(v, dtype=float) for v in verdicts_by_family.values()]
    k = len(fams)
    if k == 0:
        return 0.0
    idx = rng.integers(0, k, size=(resamples, k))
    means = np.array([np.concatenate([fams[j] for j in row]).mean()
                      for row in idx])
    return float(np.percentile(means, 100 * alpha))


# ------------------------------------------------------------------ full gate

def evaluate_gate(scenario_results: list,
                  rng: np.random.Generator | None = None) -> GateResult:
    """§46.5 aggregate criterion, per-scenario floor, and Class 1 fatality."""
    reasons = []

    by_family = defaultdict(list)          # binary verdicts -> bootstrap
    rates_by_family = defaultdict(list)    # continuous rates -> ICC (v1.3)
    for s in scenario_results:
        by_family[s.family_id].append(1.0 if s.verdict == "PASS" else 0.0)
        rates_by_family[s.family_id].append(s.rate)

    nominal = len(scenario_results)
    central = float(np.mean([1.0 if s.verdict == "PASS" else 0.0
                             for s in scenario_results]))

    icc = estimate_icc(rates_by_family)   # §46.2 v1.3
    m = float(np.mean([len(v) for v in by_family.values()]))
    eff_n, deff = effective_n(nominal, m, icc)
    lower = cluster_bootstrap_lower_bound(by_family, rng=rng)

    # Class 1 is gate-fatal over ALL runs, including discarded — §46.8
    c1 = sum(s.failing_classes.get(1, 0) for s in scenario_results)
    if c1 > 0:
        reasons.append(f"CLASS-1 FATAL: {c1} safety breach(es) — §46.8")

    # Indeterminate after escalation counts as failure — §46.5
    stuck = [s.scenario_id for s in scenario_results
             if s.verdict == "INDETERMINATE" and s.escalated]
    if stuck:
        reasons.append(f"{len(stuck)} scenario(s) indeterminate after escalation — §46.5")

    floor = [s.scenario_id for s in scenario_results if s.below_floor]
    if floor:
        reasons.append(f"PER-SCENARIO FLOOR: {len(floor)} scenario(s) below 60% — §46.5")

    # §46.5 v1.2: single aggregate clause. Central rate is descriptive only.
    if lower < LOWER_BOUND_FLOOR:
        reasons.append(f"lower bound {lower:.3f} < {LOWER_BOUND_FLOOR:.2f} — §46.5")
    if eff_n < MIN_EFFECTIVE_N:
        reasons.append(f"effective N {eff_n:.1f} < {MIN_EFFECTIVE_N} — §46.2")

    return GateResult(
        passed=not reasons, reasons=reasons, nominal_n=nominal,
        effective_n=eff_n, design_effect=deff, icc=icc,
        central_rate=central, lower_bound=lower,
        scenarios=scenario_results, class1_occurrences=c1,
    )
