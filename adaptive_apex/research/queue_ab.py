"""THE STAGE-HEAD QUEUE A/B — CM-B with probability-proportional selection, read once at H1 (F08 / CL-975).

THE RULING. Hussain, run-5 decision 7 (ledger note 905f4bc5): a pre-registered A/B of creation-queue ordering
by the one skilled forecast head (the stage head) against FIFO, scored on passes per look. The design is
R-CL975-1 (`research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md`, READY on `tools/ask_readiness.py`:
pre-registration 7c0b87c9, C1 amended 2e376577, gate `scripts/mc_cl975_queue_ab.py` 6d229cbb, results
09d9a385). Built PROVISIONAL (Hussain 2026-11-20, ledger note 0766b79b): **no reading of this module adopts
anything.** A WORKS reading is reported to him for adoption; nothing here changes the control order.

THE GAP THIS CLOSES (R3). `cell_prediction` registers and scores a stage head with measured skill, and no
decision reads it: the queue runs in its composed order and the forecast is recorded and wasted. Nothing
could answer whether ordering by it raises passes per look.

WHAT THIS DOES (step 3's recommendation, each piece named there):
  * `half_of`   instruments split 50/50 by a hash of the symbol. The split is fixed for the A/B's life (it
                is what keeps the control half's pool undepleted, C2). The key is the literal "R-CL975-1",
                chosen a priori: the prereg asks for "the split's seed" and fixes no value; a string hash
                carries no tunable figure.
  * `half_caps` each arm's cap halved; the odd slot goes to the control half (a priori: the present
                order is the one that keeps any rounding).
  * `p_judged`  the stage head's P(stage = judged), the probability the head was fitted to.
  * `pp_select` the treatment half draws its cells in proportion to P(judged), WITHOUT replacement and
                seeded, inside one (arm, tier) share: Gumbel-top-k on log p, the draw the gate simulated
                (`run_pool`, mode "pp"). Because the head's pool is Dirichlet(1), no p is zero, so no family
                is ever unreachable (the monoculture guard, C3).
  * `readout`   H1: NOT_YET until BOTH halves hold 146,552 charged looks, then ONCE the exact conditional
                test (the treatment's share of passes, binomial against its share of looks), two-sided,
                alpha 0.05: WORKS, HARMS or INCONCLUSIVE, with what each does.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3): the readout refuses to read before the horizon (nothing
in the gate prevents a peek), records the surrogate and proxy beside the endpoint for nothing, and states the
dilution and the conditional-on-looks form so an unequal look count cannot bias the share.

WHAT IT DOES NOT DO, stated: it does not touch P-R37's quota member (chosen in the present order in both
halves), the tier split (`hunt_allocation.tier_admit` runs unchanged on every cell), or the D7 §3.2 family
prior's seam (`_EFFECT_ORDER`). It does not refit the head on its own choices beyond what the loop already
does (Perdomo et al., a declared limit).

Pure. No clock: `run_on` is threaded (S8). Seeded: every draw's generator is keyed on (run_on, arm, tier).
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Dict, Hashable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

#: The note this build stands on; every record row cites it.
NOTE = "research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md"
#: The split's key (a priori; see the docstring).
SPLIT_KEY = "R-CL975-1"
TREATMENT, CONTROL = "treatment", "control"
#: The one switch. A HARMS reading reverts the treatment half by setting this False (a code change,
#: through a release, like every other change that reaches the standing loops).
ENABLED = True

#: H1, from the note's step 3 and pre-registration 7c0b87c9: the doubling horizon at step 1's rate
#: (1.61e-4 passes per look; alpha 0.05 two-sided, power 0.80, a priori and conventional).
HORIZON_LOOKS = 146_552
ALPHA = 0.05

#: The three readings and what each does (step 3, "(ii) H1"). PROVISIONAL: no reading adopts.
WORKS, HARMS, INCONCLUSIVE, NOT_YET = "WORKS", "HARMS", "INCONCLUSIVE", "NOT_YET"
WHAT_IT_DOES = {
    WORKS: "goes to Hussain for adoption; nothing is adopted by this reading (provisional build)",
    HARMS: "the treatment half reverts to the present order",
    INCONCLUSIVE: "the present order is kept; decision 7's other limb (retire LF20's conviction "
                  "questions) returns to Hussain with the bound",
    NOT_YET: "nothing is read before the horizon",
}


def half_of(sym: str) -> str:
    """The instrument's half, fixed for the A/B's life."""
    h = hashlib.sha256(f"{SPLIT_KEY}|{sym}".encode("utf-8")).digest()
    return TREATMENT if h[0] & 1 else CONTROL


def half_caps(cap: int) -> Dict[str, int]:
    """One arm's cap split across the halves; the odd slot to the control."""
    cap = int(cap)
    if cap < 0:
        raise ValueError(f"a cap cannot be negative ({cap})")
    t = cap // 2
    return {TREATMENT: t, CONTROL: cap - t}


def p_judged(prediction) -> float:
    """The stage head's probability that the cell reaches the judge. `prediction` is a
    `cell_prediction.CellPrediction` or a mapping of the stage head's probabilities."""
    probs = getattr(getattr(prediction, "stage", None), "probs", None)
    if probs is None:
        probs = prediction
    p = float(probs["judged"])
    if not (p > 0.0) or p > 1.0 or math.isnan(p):
        raise ValueError(f"P(judged) must lie in (0, 1]; read {p!r}. The head's Dirichlet(1) pool "
                         "never gives zero, so a zero here is a wiring fault, not a cell to starve")
    return p


def _rng(run_on: str, arm: str, tier: str) -> np.random.Generator:
    h = hashlib.sha256(f"{SPLIT_KEY}|draw|{run_on}|{arm}|{tier}".encode("utf-8")).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "big"))


def pp_keys(cells: Sequence[Hashable], probs: Sequence[float], *, run_on: str, arm: str,
            tier: str) -> Dict[Hashable, float]:
    """Gumbel keys log p + G, seeded on (run_on, arm, tier). Sorting by key, high first, is a draw
    proportional to p without replacement. The cells are sorted by repr first, so the same set
    gives the same keys whatever order the walk reached it in."""
    if len(cells) != len(probs):
        raise ValueError("cells and probs differ in length")
    order = sorted(range(len(cells)), key=lambda i: repr(cells[i]))
    g = _rng(run_on, arm, tier).gumbel(size=len(cells))
    return {cells[i]: math.log(float(probs[i])) + float(g[j]) for j, i in enumerate(order)}


def pp_select(cells: Sequence[Hashable], probs: Sequence[float], cap: int, *, run_on: str, arm: str,
              tier: str) -> List[Hashable]:
    """Up to `cap` cells, drawn in proportion to `probs` without replacement, in draw order."""
    if cap <= 0 or not cells:
        return []
    keys = pp_keys(cells, probs, run_on=run_on, arm=arm, tier=tier)
    return sorted(keys, key=lambda c: (-keys[c], repr(c)))[: int(cap)]


# ------------------------------------------------------------------ one sweep's halves

def _halve_tier_caps(tier_caps: Mapping[str, int]) -> Dict[str, Dict[str, int]]:
    out: Dict[str, Dict[str, int]] = {TREATMENT: {}, CONTROL: {}}
    for tier, cap in (tier_caps or {}).items():
        h = half_caps(int(cap))
        out[TREATMENT][tier], out[CONTROL][tier] = h[TREATMENT], h[CONTROL]
    return out


class SweepAB:
    """One sweep's two halves. Each half carries its own run counters, caps and tier state, so the
    control half spends exactly its half cap in the present order and is never depleted by the
    treatment (C2). `merged_*` folds the halves back into the per-arm shape the sweep_end record
    has always had, so no consumer of that record changes.

    Only CAPPED arms are split: an uncapped arm runs every eligible cell whatever the order, so there
    is nothing for an order to change there (the dilution step 3 measured)."""

    def __init__(self, cap_by_arm: Optional[Mapping[str, int]],
                 tier_caps: Optional[Mapping[str, Mapping[str, int]]]) -> None:
        self.arms = sorted(a for a, c in (cap_by_arm or {}).items() if c is not None)
        self.cap = {TREATMENT: {}, CONTROL: {}}
        self.tier_caps: Optional[Dict[str, Dict[str, Dict[str, int]]]] = (
            None if tier_caps is None else {TREATMENT: {}, CONTROL: {}})
        for a in self.arms:
            h = half_caps(int(cap_by_arm[a]))
            self.cap[TREATMENT][a], self.cap[CONTROL][a] = h[TREATMENT], h[CONTROL]
            if self.tier_caps is not None:
                th = _halve_tier_caps((tier_caps or {}).get(a, {}))
                self.tier_caps[TREATMENT][a] = th[TREATMENT]
                self.tier_caps[CONTROL][a] = th[CONTROL]
        self.run = {TREATMENT: {}, CONTROL: {}}
        self.deferred = {TREATMENT: {}, CONTROL: {}}
        self.tier_state = {TREATMENT: {}, CONTROL: {}}
        self.deferred_by_tier = {TREATMENT: {}, CONTROL: {}}
        self.unreached: Dict[str, int] = {}      # treatment candidates the draw never reached

    def splits(self, arm: str) -> bool:
        return arm in self.cap[CONTROL]

    def half(self, sym: str, arm: str) -> Optional[str]:
        """The instrument's half, or None where the arm is not split."""
        return half_of(sym) if self.splits(arm) else None

    @staticmethod
    def _sum(dicts) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for d in dicts:
            for k, v in d.items():
                out[k] = out.get(k, 0) + int(v)
        return out

    def merged_run(self, unsplit: Mapping[str, int]) -> Dict[str, int]:
        return self._sum([unsplit, self.run[TREATMENT], self.run[CONTROL]])

    def merged_deferred(self, unsplit: Mapping[str, int]) -> Dict[str, int]:
        return self._sum([unsplit, self.deferred[TREATMENT], self.deferred[CONTROL]])

    def merged_deferred_by_tier(self, unsplit: Mapping[str, int]) -> Dict[str, int]:
        return self._sum([unsplit, self.deferred_by_tier[TREATMENT], self.deferred_by_tier[CONTROL]])

    def merged_tier_state(self, unsplit: Mapping[str, Mapping[str, int]]) -> Dict[str, Dict[str, int]]:
        out: Dict[str, Dict[str, int]] = {a: dict(v) for a, v in (unsplit or {}).items()}
        for h in (TREATMENT, CONTROL):
            for a, st in self.tier_state[h].items():
                dst = out.setdefault(a, {})
                for k, v in st.items():
                    dst[k] = dst.get(k, 0) + int(v)
        return out

    def record(self, *, predicted: bool) -> dict:
        """The sweep's A/B row: what each half spent. `predicted` False = the head was unavailable,
        the treatment half ran in the present order, and this sweep counts toward NEITHER half."""
        return {"note": NOTE, "provisional": True, "split_key": SPLIT_KEY, "predicted": bool(predicted),
                "cap": {h: dict(v) for h, v in self.cap.items()},
                "run": {h: dict(v) for h, v in self.run.items()},
                "deferred": {h: dict(v) for h, v in self.deferred.items()},
                "unreached": dict(self.unreached)}


# ------------------------------------------------------------------ the tally from the stores

def tally(sweep_rows, progress_rows, *, arm_of) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, object]]:
    """(looks, passes, beside) per half, from the hunt-allocation record and bg_progress.

    LOOKS: each half's charged cells (`queue_ab.run`) summed over the sweep_end rows whose A/B was
    PREDICTED. A sweep whose head was unavailable ran the treatment half in the present order, so
    neither half counts it.
    PASSES: bg_progress rows reading FINAL PASS, stamped `t` on or after the first predicted sweep,
    on an arm that sweep split, on no unpredicted sweep's day, credited to `half_of(instrument)`.
    The day is the row's own `t` date and the sweep's `run_on`: a sweep that crosses midnight
    UTC credits a pass to the day it was written (a declared limit, not corrected).
    BESIDE (read for nothing): judged rows per half, and the passes left out with why."""
    from adaptive_apex.research.cell_prediction import parse_cell_key
    looks = {TREATMENT: 0, CONTROL: 0}
    passes = {TREATMENT: 0, CONTROL: 0}
    judged = {TREATMENT: 0, CONTROL: 0}
    split_arms, unpredicted, start = set(), set(), None
    for r in sweep_rows:
        ab = r.get("queue_ab") if isinstance(r, Mapping) else None
        if r.get("kind") != "sweep_end" or not isinstance(ab, Mapping):
            continue
        day = str(r.get("run_on") or "")[:10]
        if not ab.get("predicted"):
            unpredicted.add(day)
            continue
        start = day if start is None or day < start else start
        for h in (TREATMENT, CONTROL):
            looks[h] += sum(int(v) for v in (ab.get("run", {}).get(h) or {}).values())
        split_arms.update((ab.get("cap", {}).get(CONTROL) or {}).keys())
    left_out: Dict[str, int] = {}
    for r in progress_rows:
        out = str(r.get("outcome") or "")
        if not out.startswith("judged:"):
            continue
        parsed = parse_cell_key(str(r.get("cell") or ""))
        day = str(r.get("t") or "")[:10]
        why = None
        if parsed is None:
            why = "not a cell key"
        elif start is None or not day or day < start:
            why = "before the A/B, or undated"
        elif day in unpredicted:
            why = "on an unpredicted sweep's day"
        elif arm_of(parsed[0], parsed[2]) not in split_arms:
            why = "on an arm the A/B does not split"
        if why is not None:
            if "FINAL PASS" in out:
                left_out[why] = left_out.get(why, 0) + 1
            continue
        h = half_of(parsed[0])
        judged[h] += 1
        if "FINAL PASS" in out:
            passes[h] += 1
    beside = {"judged": judged, "passes_left_out": left_out, "start": start,
              "unpredicted_days": sorted(unpredicted)}
    return looks, passes, beside


# ------------------------------------------------------------------ the readout (H1)

def _binom_logpmf(k: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if k == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if k == n else -math.inf
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p) + (n - k) * math.log1p(-p))


def exact_conditional_p(k_t: int, k_c: int, looks_t: int, looks_c: int) -> float:
    """Two-sided equal-tail exact conditional p-value for two Poisson rates: given k_t + k_c passes,
    k_t ~ Binomial(k_t + k_c, looks_t / (looks_t + looks_c)) under equal rates. With equal looks this is
    the gate's binomial(N, 1/2) test. Returns min(1, 2 * min tail)."""
    n = int(k_t) + int(k_c)
    if n == 0:
        return 1.0
    p0 = looks_t / float(looks_t + looks_c)
    pm = [math.exp(_binom_logpmf(k, n, p0)) for k in range(n + 1)]
    lower = sum(pm[: k_t + 1])
    upper = sum(pm[k_t:])
    return min(1.0, 2.0 * min(lower, upper))


@dataclass(frozen=True)
class Readout:
    reading: str
    does: str
    looks: Dict[str, int]
    passes: Dict[str, int]
    p_value: Optional[float]
    rate_ratio: Optional[float]
    beside: Dict[str, object]          # the surrogate and proxy: recorded, read for nothing
    note: str = NOTE

    def as_dict(self) -> dict:
        return {"reading": self.reading, "does": self.does, "looks": dict(self.looks),
                "passes": dict(self.passes), "p_value": self.p_value,
                "rate_ratio": self.rate_ratio, "beside": dict(self.beside), "note": self.note,
                "provisional": True}


def readout(*, looks: Mapping[str, int], passes: Mapping[str, int],
            beside: Optional[Mapping[str, object]] = None,
            horizon: int = HORIZON_LOOKS, alpha: float = ALPHA) -> Readout:
    """H1, read ONCE: NOT_YET until both halves hold `horizon` charged looks."""
    lt, lc = int(looks.get(TREATMENT, 0)), int(looks.get(CONTROL, 0))
    kt, kc = int(passes.get(TREATMENT, 0)), int(passes.get(CONTROL, 0))
    lk = {TREATMENT: lt, CONTROL: lc}
    ps = {TREATMENT: kt, CONTROL: kc}
    bs = dict(beside or {})
    if lt < horizon or lc < horizon:
        return Readout(NOT_YET, WHAT_IT_DOES[NOT_YET], lk, ps, None, None, bs)
    p = exact_conditional_p(kt, kc, lt, lc)
    ratio = ((kt / lt) / (kc / lc)) if kc > 0 else None
    if p < alpha:
        reading = WORKS if (kt / lt) > (kc / lc) else HARMS
    else:
        reading = INCONCLUSIVE
    return Readout(reading, WHAT_IT_DOES[reading], lk, ps, p, ratio, bs)
