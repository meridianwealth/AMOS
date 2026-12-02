"""F208 / CL-729 — the attention index's yield on the costly rung: `fh|300`, PROVISIONAL.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The fabric's attention index ranks on rung 1 of P-R1's
proxy ladder only (presence HITS per attempt, addendum 194), and multiplies it by a depletion prior
(P-R24, scale 24, a priori) six times steeper than the store measures. What the system does in its
absence: the live index ranks "least mined first" (Spearman with depletion 0.982 on tick
2026-12-02), and where the yield does decide it ranks screen permissiveness across classes (A8's
surrogate paradox, crypto hit 0.88 against 2 judged passes in 5,054).

**What this module does that no check requires.** It estimates each patch's JUDGED-PASS rate
(rung 2) with the cheap rung as a fitted within-class covariate, the small-area form of Fay & Herriot
(1979): the patch's own passes per attempt, shrunk with strength N0 attempts toward a synthetic rate
m_c exp(beta (h_p - h_c)), where h is the hit yield, c the asset class, and beta and m_c are fitted by
Poisson maximum likelihood over the measured patches at the PHASE BOUNDARY and frozen for the phase
(P-R1: ladder weights "re-ruled at phase boundaries only, shrunk toward priors"). The yield is then
rescaled so its attempt-weighted pool mean equals the pool hit yield, so the exploration bonus
(P-R15) and the cost step keep their units. The fit also writes report (iv): every patch whose
synthetic rate predicts at least 3 passes where it has none (P(0) < 0.05), named, never acted on.

PROVENANCE (R1), every constant:
* N0 = 500 — chosen a priori (A2, research/R-CL729-index-terms.md section 8; CL-718's d uses 500).
* DEPLETION_SCALE_MEASURED = 300 — derived from data: profile likelihood on bg_progress (A2 M6,
  2026-11-16; re-measured 2026-12-02, best 300; no depletion rejected forward, P 0.008,
  research/R-CL729-fresh-four-steps.md section 1.3).
* BETA_GRID [-40, 40] step 0.25 — a search range, not a choice: the fit picks the value; the 1.92
  log-likelihood drop is the conventional 95% profile interval.
* RATE_FLOOR 1e-5 — A2's simulation's floor for a class with no passes (P4: not a rate of zero).
* REPORT_EXPECTED 3.0 — the rule-of-three bound (Hanley & Lippman-Hand 1983): 0 seen where 3 are
  expected has P(0) = e^-3 = 0.05.

Where the beta interval covers 0 the fit uses beta = 0 and says so: the index then behaves as the
class-shrunk posterior (`post`), as R-CL729-1 (iii) states.

**PROVISIONAL.** CL-729's ruling cell is YES and R-CL729-1 is unruled: this is built under Hussain's
direction of 2026-11-20 (ledger 0766b79b) from research/R-CL729-fresh-four-steps.md (READY; gate
scripts/mc_cl729_fresh_step4.py GREEN, fh|300 chosen). The shipped index is untouched: the caller
opts in (`scripts/run_prospecting.py`), and `attention_index.DEPLETION_SCALE` keeps its a-priori 24
for every other caller.

DETERMINISM: pure functions of the supplied evidence; no clock, no randomness. `store_fit` and
`load_fit` are the only I/O, both on a path the caller names.
"""
from __future__ import annotations

import dataclasses
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import PatchEvidence

N0 = 500.0
DEPLETION_SCALE_MEASURED = 300.0
BETA_GRID = tuple(b / 4.0 for b in range(-160, 161))
RATE_FLOOR = 1e-5
REPORT_EXPECTED = 3.0

BASIS = ("fh|300 PROVISIONAL (F208 / CL-729, R-CL729-1 unruled; research/R-CL729-fresh-four-steps.md): "
         "judged-pass rate shrunk (N0 500, a priori) toward class rate x exp(beta (hit - class hit)), "
         "beta fitted at the phase boundary (Fay-Herriot form); depletion scale 300 derived from data")


class PassYieldMisuse(Exception):
    pass


def class_of(patch_id: str) -> str:
    return patch_id.split("/", 1)[0]


def _measured(ev: PatchEvidence) -> bool:
    return ev.passes is not None and ev.pass_attempts is not None and ev.pass_attempts > 0


def _hit(ev: PatchEvidence) -> float:
    return ev.finds / ev.spend if ev.spend > 0 else 0.0


@dataclass(frozen=True)
class BoundaryFit:
    phase: str
    beta: float
    beta_fitted: float
    beta_interval: Tuple[float, float]
    class_rate: Mapping[str, float]       #: m_c, profiled at beta
    class_hit: Mapping[str, float]        #: h_c, attempt-weighted
    patches: int
    passes: int
    attempts: int
    report: Tuple[Mapping[str, object], ...]
    basis: str

    def to_row(self) -> dict:
        d = dataclasses.asdict(self)
        d["beta_interval"] = list(self.beta_interval)
        d["report"] = [dict(r) for r in self.report]
        d["class_rate"] = dict(self.class_rate)
        d["class_hit"] = dict(self.class_hit)
        return d

    @classmethod
    def from_row(cls, d: Mapping) -> "BoundaryFit":
        return cls(phase=d["phase"], beta=d["beta"], beta_fitted=d["beta_fitted"],
                   beta_interval=tuple(d["beta_interval"]), class_rate=dict(d["class_rate"]),
                   class_hit=dict(d["class_hit"]), patches=d["patches"], passes=d["passes"],
                   attempts=d["attempts"], report=tuple(d["report"]), basis=d["basis"])


def _profile(rows: Sequence[Tuple[str, float, int, int]], beta: float):
    """Poisson log-likelihood of passes_p ~ n_p m_c exp(beta (h_p - h_c)), m_c profiled in closed
    form per class. rows: (class, hit yield, passes, attempts)."""
    by: Dict[str, list] = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    ll, mc, hc = 0.0, {}, {}
    for c, rs in by.items():
        n = sum(r[3] for r in rs)
        hc[c] = sum(r[1] * r[3] for r in rs) / n
        ex = [r[3] * math.exp(beta * (r[1] - hc[c])) for r in rs]
        k = sum(r[2] for r in rs)
        mc[c] = k / sum(ex) if sum(ex) > 0 else 0.0
        if k == 0:
            continue
        ll += sum(r[2] * math.log(mc[c] * e) - mc[c] * e for r, e in zip(rs, ex) if e > 0)
    return ll, mc, hc


def fit_boundary(evidence: Sequence[PatchEvidence], *, phase: str) -> BoundaryFit:
    """The phase-boundary fit, over every MEASURED patch (passes and attempts known, attempts > 0).
    An unmeasured patch is left out, never counted as zero passes."""
    rows = [(class_of(ev.patch_id), _hit(ev), int(ev.passes), int(ev.pass_attempts))
            for ev in evidence if _measured(ev)]
    if not rows:
        raise PassYieldMisuse("no measured patch: a boundary fit needs judged-pass counts")
    vals = [_profile(rows, b)[0] for b in BETA_GRID]
    i = max(range(len(BETA_GRID)), key=lambda j: (vals[j], -abs(BETA_GRID[j])))
    inside = [b for b, v in zip(BETA_GRID, vals) if v >= vals[i] - 1.92]
    lo, hi = min(inside), max(inside)
    fitted = BETA_GRID[i]
    beta = 0.0 if lo <= 0.0 <= hi else fitted
    _ll, mc, hc = _profile(rows, beta)
    report = []
    for ev in evidence:
        if not _measured(ev) or ev.passes != 0:
            continue
        c = class_of(ev.patch_id)
        syn = max(mc.get(c, 0.0), RATE_FLOOR) * math.exp(beta * (_hit(ev) - hc.get(c, _hit(ev))))
        expected = syn * ev.pass_attempts
        if expected >= REPORT_EXPECTED:
            report.append({"patch_id": ev.patch_id, "attempts": int(ev.pass_attempts), "passes": 0,
                           "expected": round(expected, 2), "p_zero": round(math.exp(-expected), 4)})
    basis = (f"{BASIS}; beta {beta:g} (fitted {fitted:g}, 95% profile {lo:g} to {hi:g}"
             + ("; interval covers 0, so beta = 0 and the index is the class-shrunk posterior"
                if beta == 0.0 and fitted != 0.0 else "") + ")")
    return BoundaryFit(phase=phase, beta=beta, beta_fitted=fitted, beta_interval=(lo, hi),
                       class_rate=mc, class_hit=hc, patches=len(rows),
                       passes=sum(r[2] for r in rows), attempts=sum(r[3] for r in rows),
                       report=tuple(report), basis=basis)


def fh_rate(ev: PatchEvidence, fit: BoundaryFit) -> float:
    """The patch's fh rate: own passes over own attempts, shrunk N0 toward its synthetic rate. An
    unmeasured patch reads its synthetic rate alone (no attempts of its own to weigh)."""
    c = class_of(ev.patch_id)
    hc = fit.class_hit.get(c)
    syn = max(fit.class_rate.get(c, 0.0), RATE_FLOOR)
    if hc is not None:
        syn *= math.exp(fit.beta * (_hit(ev) - hc))
    if not _measured(ev):
        return syn
    return (syn * N0 + ev.passes) / (N0 + ev.pass_attempts)


def apply(evidence: Sequence[PatchEvidence], fit: BoundaryFit) -> List[PatchEvidence]:
    """The evidence with each patch's `finds` replaced by its fh rate x spend, rescaled so the
    attempt-weighted pool mean of the fed yield equals the pool hit yield (the simulation's feed,
    scripts/mc_cl729_index_terms.py `_run`). Looks, spend, passes and every other field unchanged."""
    total_spend = sum(ev.spend for ev in evidence)
    if total_spend <= 0:
        return list(evidence)
    pool_hit = sum(ev.finds for ev in evidence) / total_spend
    rates = {ev.patch_id: fh_rate(ev, fit) for ev in evidence}
    pool_raw = sum(rates[ev.patch_id] * ev.spend for ev in evidence) / total_spend
    scale = pool_hit / pool_raw if pool_raw > 0 else 0.0
    return [dataclasses.replace(ev, finds=rates[ev.patch_id] * scale * ev.spend) for ev in evidence]


def load_fit(path, *, phase: str) -> Optional[BoundaryFit]:
    """The phase's frozen fit from the append-only store at `path`: the FIRST row for `phase`
    (a later row for the same phase is never read, so a fit cannot move inside its phase)."""
    from adaptive_apex.governance import jsonl_rows   # the NUL-tail guard (CL-544)
    for row in jsonl_rows.rows(str(path), strict=False):
        if row.get("phase") == phase:
            return BoundaryFit.from_row(row)
    return None


def store_fit(path, fit: BoundaryFit, *, fitted_on: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    row = fit.to_row()
    row["fitted_on"] = fitted_on
    from adaptive_apex.governance.locked_append import append_line   # one whole row, locked
    append_line(str(p), json.dumps(row, sort_keys=True))


def frozen_fit(path, evidence: Sequence[PatchEvidence], *, phase: str, on: str) -> BoundaryFit:
    """The phase's fit: read if this phase already has one, else fitted now (the first tick of the
    phase, or the adoption tick) and appended."""
    fit = load_fit(path, phase=phase)
    if fit is None:
        fit = fit_boundary(evidence, phase=phase)
        store_fit(path, fit, fitted_on=on)
    return fit
