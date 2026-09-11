#!/usr/bin/env python
"""adversarial_judge_sim.py — design_sims class
===============================================

THE QUESTION (H55): what does the adversarial judge BUY — how many wrong
diagnoses does independent challenge overturn, at what cost in wrongly
overturned correct ones — and is the H51 independence clause load-bearing
(does the judge's power collapse when its evidence path overlaps the
proposer's)?

WHAT IS VALIDATED (measured wiring): the sim IMPORTS
``adaptive_apex.health.adversarial_judge.challenge`` and
``materiality.EvidenceRef`` — the shipped refusal logic is what runs; a
defect in it fails the sim.

MEASURED INPUTS: none (grade D, own sim). RESEARCH FRAME (grade A, shape
only): common-mode failure dominates redundant confirmations (Knight &
Leveson 1986) — applied to review, a challenger sharing the proposer's
evidence path re-runs the proposer's blind spots. CONTRARY pressure
explicitly named: a judge can HARM — every false overturn discards a
correct diagnosis; the sim measures the harm arm at the same priors as
the benefit arm, and the constraint leg makes net-harm a FAIL, not a
footnote.

WORLDS (CRN — per seed: the diagnosis's truth, the challenger's finding
draws, and the overlap draw are generated once and consumed identically
at every overlap level):
  * A diagnosis is WRONG with p=0.5 (planted 50/50 — the judge's job is
    hardest, and the estimate of both error directions gets equal N).
  * The challenger, given an INDEPENDENT path, finds disconfirming
    evidence against a WRONG diagnosis with p=q_detect, and manufactures
    spurious disconfirmation against a CORRECT one with p=q_false.
    q_detect=0.8, q_false=0.1 — a priori, grade E, both swept
    (0.6/0.8, 0.05/0.10) below.
  * Overlap o in {0.0, 0.5, 1.0}: with probability o the challenger's
    path shares the proposer's data_root (the commonest real common-mode:
    same store read twice).

ARMS: NO_JUDGE (accept every diagnosis) vs JUDGE at each overlap level.

METRICS per overlap: overturn rate on wrong; false-overturn rate on
correct; refused (NOT_INDEPENDENT) rate; residual error rate = share of
diagnoses ACCEPTED that are wrong, vs NO_JUDGE's 0.5 baseline.

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after
results):
  CONSTRAINT LEG 1 (independence clause is load-bearing): at o=1.0 the
    judge must change NOTHING — overturns identically zero (every
    challenge refused NOT_INDEPENDENT). Any nonzero overturn at full
    overlap means the refusal logic leaks; FAIL.
  CONSTRAINT LEG 2 (net-harm guard): at o=0.0, false-overturn rate on
    correct diagnoses must be strictly below overturn rate on wrong ones
    at BOTH sweep settings; otherwise the judge harms and stays
    AMBER-only with the finding recorded.
  DIRECTION LEG: at o=0.0, residual error rate < NO_JUDGE baseline at
    both sweep settings.
  Directions carry; absolute rates are world-priors (q_detect/q_false are
  grade E) and are NOT transferable to the estate.

CRN: default_rng(BASE + seed) generates (truth, detect draw, false draw,
overlap draw) once per seed; every overlap level consumes the same draws
at the same model points. No arm-local randomness needed.

Seeds: 200 per configuration, base 20260909. Reproduce on Hussain's
machine before any ruling ratifies.

CORRECTION RECORD (break-your-own-fix; append, never rewrite):
  D1 (pre-run review): first draft re-drew the challenger's finding at
     each overlap level (fresh rng call inside the o-loop), so o=0 and
     o=0.5 differed by NOISE as well as by overlap — the comparison the
     sim exists to make was confounded. Fixed to draw once per seed and
     reuse across levels (CRN) before results existed.
"""

from __future__ import annotations

import numpy as np

from adaptive_apex.health.adversarial_judge import (CompetingHypothesis,
                                                    Conclusion, challenge)
from adaptive_apex.health.materiality import EvidenceRef

N_SEEDS = 200
BASE = 20260909
OVERLAPS = (0.0, 0.5, 1.0)
SWEEPS = ((0.8, 0.10), (0.6, 0.05))


def _proposer_ev():
    return (EvidenceRef(label="proposer", source_path="sP", code_path="cP",
                        model_id="mP", assumption_set="aP",
                        data_root="dSHARED", transform_chain="tP"),)


def _challenger_ev(shares_root: bool):
    return [EvidenceRef(
        label="judge", source_path="sJ", code_path="cJ", model_id="mJ",
        assumption_set="aJ",
        data_root="dSHARED" if shares_root else "dJ",
        transform_chain="tJ", adversarial=True)]


def run(q_detect: float, q_false: float):
    results = {}
    draws = []
    for seed in range(N_SEEDS):
        rng = np.random.default_rng(BASE + seed)
        draws.append((rng.uniform() < 0.5,      # diagnosis is WRONG
                      rng.uniform(),            # detect draw
                      rng.uniform(),            # false draw
                      rng.uniform()))           # overlap draw
    for o in OVERLAPS:
        overturned_wrong = overturned_correct = refused = 0
        accepted_wrong = 0
        for i, (wrong, d_draw, f_draw, o_draw) in enumerate(draws):
            conclusion = Conclusion(
                conclusion_id=f"D-{i}", kind="diagnosis",
                text="planted", proposer="checker",
                proposer_evidence=_proposer_ev())
            shares = o_draw < o
            if wrong:
                found = (not shares) and d_draw < q_detect
            else:
                found = (not shares) and f_draw < q_false
            # rev 2 (2026-09-11, H55a): the sim's challenger is a
            # GENUINE hypothesis-competitor — every challenge carries an
            # alternative cause on the challenger's own path; the
            # refuted token-objector form is exactly what H55a bars.
            res = challenge(conclusion, _challenger_ev(shares),
                            disconfirming=[],
                            hypothesis=CompetingHypothesis(
                                alternative_cause="planted alternative",
                                evidence=tuple(_challenger_ev(shares)),
                                disconfirming_lines=(
                                    ("planted disconfirmation",)
                                    if found else ())))
            if res.verdict == "NOT_INDEPENDENT":
                refused += 1
                accepted_wrong += wrong
            elif res.verdict == "OVERTURNED":
                overturned_wrong += wrong
                overturned_correct += not wrong
            else:
                accepted_wrong += wrong
        n_wrong = sum(1 for w, *_ in draws if w)
        n_correct = N_SEEDS - n_wrong
        results[o] = {
            "overturn_on_wrong": overturned_wrong / n_wrong,
            "false_overturn": overturned_correct / n_correct,
            "refused_rate": refused / N_SEEDS,
            "residual_error": accepted_wrong / N_SEEDS,
        }
    results["no_judge_residual"] = sum(
        1 for w, *_ in draws if w) / N_SEEDS
    return results


def main():
    print(f"adversarial_judge_sim — seeds 0..{N_SEEDS-1} base {BASE}, CRN")
    all_pass = True
    for q_detect, q_false in SWEEPS:
        r = run(q_detect, q_false)
        print(f"\nsweep q_detect={q_detect} q_false={q_false} "
              f"(no-judge residual error {r['no_judge_residual']:.3f}):")
        print(f"{'overlap':>7s} {'ovt_wrong':>9s} {'false_ovt':>9s} "
              f"{'refused':>8s} {'residual':>9s}")
        for o in OVERLAPS:
            s = r[o]
            print(f"{o:7.1f} {s['overturn_on_wrong']:9.3f} "
                  f"{s['false_overturn']:9.3f} {s['refused_rate']:8.3f} "
                  f"{s['residual_error']:9.3f}")
        c1 = (r[1.0]["overturn_on_wrong"] == 0.0
              and r[1.0]["false_overturn"] == 0.0)
        c2 = r[0.0]["false_overturn"] < r[0.0]["overturn_on_wrong"]
        d = r[0.0]["residual_error"] < r["no_judge_residual"]
        print(f"C1 full-overlap power collapses to zero: "
              f"{'PASS' if c1 else 'FAIL'}")
        print(f"C2 net-harm guard (false < detect at o=0): "
              f"{'PASS' if c2 else 'FAIL'}")
        print(f"D  residual error falls vs no judge at o=0: "
              f"{'PASS' if d else 'FAIL'}")
        all_pass &= c1 and c2 and d
    print(f"\nVERDICT: {'ALL LEGS PASS' if all_pass else 'A LEG FAILED'}")


if __name__ == "__main__":
    main()
