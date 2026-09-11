# adversarial_judge_sim — RESULTS: independent challenge cuts residual error ~6.5x; overlap kills the judge, exactly as the clause requires

2026-09-09 · rev 1 · seeds 0–199, base 20260909, CRN · grade D (own sim) · q-priors grade E,
both swept. Decision rule pre-registered in the docstring BEFORE first run; unchanged.
Reproduce on Hussain's machine before any ruling ratifies. The sim IMPORTS
`adaptive_apex.health.adversarial_judge.challenge` — the shipped refusal logic is what runs.

## Correction record (break-your-own-fix, pre-run, before results existed)

- **D1** — first draft re-drew the challenger's finding at each overlap level, so overlap
  comparisons were confounded by noise. Fixed to one draw per seed consumed identically
  at every level (CRN) before results existed.

## Pre-registered verdict: ALL LEGS PASS (both sweeps)

Sweep q_detect=0.8, q_false=0.10 (no-judge residual error 0.520):

| overlap | overturn on wrong | false overturn | refused | residual error |
|---|---|---|---|---|
| 0.0 | 0.846 | 0.125 | 0.000 | **0.080** |
| 0.5 | 0.404 | 0.073 | 0.455 | 0.310 |
| 1.0 | **0.000** | **0.000** | **1.000** | 0.520 |

Sweep q_detect=0.6, q_false=0.05: same shape (residual 0.160 at o=0; zeros at o=1).

- C1 (independence clause load-bearing): at full overlap the judge changes NOTHING —
  every challenge refused NOT_INDEPENDENT, overturns identically zero — **PASS**.
- C2 (net-harm guard): false-overturn < overturn-on-wrong at o=0, both sweeps — **PASS**.
- D (direction): residual error falls vs no-judge at o=0, both sweeps — **PASS**.

## Adversarial sensitivity

The load-bearing prior is **q_false** (the challenger manufacturing disconfirmation
against a correct diagnosis). At q_false approaching q_detect the judge harms — C2 exists
so that world FAILS rather than shipping. q_false is measurable live once the judge runs
on real findings (overturns that later reopen = measured false overturns); this is a
re-rule-from-measurement quantity, not a guess to keep.

## Honesty notes

- 50/50 wrong-diagnosis prior is planted for estimation symmetry, not realism; residual
  error MAGNITUDES are world-priors. **The transferable findings are: net benefit at
  independence, monotone decay with overlap, and exact power collapse at full overlap.**
- The refusal path (NOT_INDEPENDENT) never moves a conclusion's confidence in either
  direction — the sim consumed that behaviour from the shipped code; zero KC4.

## Register-ready ruling text

H55's judge is sim-validated (adversarial_judge_sim.py, seeds 0–199 base 20260909, CRN,
pre-registered): with an independent evidence path it cuts residual diagnosis error 0.520
→ 0.080 (q_detect 0.8) while false overturns stay a minority of true ones; with a fully
shared path its power is exactly zero by construction of the H51 refusal. The independence
clause is load-bearing; the judge stays AMBER-only and machine-internal per H55.

---

## rev 2 (2026-09-11, addendum 254) — re-run against the H55a hypothesis-competitor judge

The sim's challenger is now a GENUINE hypothesis-competitor (every
challenge carries an alternative cause on the challenger's own evidence
path — the refuted token-objector form is exactly what H55a bars; a
token-objection arm would score zero by construction, which is the
ruling working, not a finding). ALL PRE-REGISTERED LEGS PASS unchanged:
residual error 0.520 -> 0.080 (q_detect 0.8) at full independence;
power exactly zero at full overlap — the amended form preserves every
property the rev-1 legs pinned. fault_localisation_sim re-run
concurrently per the ratified order: both legs PASS, figures unchanged
(0.980/0.150/0.020).
