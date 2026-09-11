# fault_localisation_sim — RESULTS: the shipped ranking finds the planted cause first, and finds nothing in noise

2026-09-09 · rev 1 · seeds 0–199, base 20260909 · 8-candidate worlds · grade D (own sim).
Decision rule pre-registered in the docstring BEFORE first run; unchanged. Reproduce on
Hussain's machine before any ruling ratifies. The sim IMPORTS
`adaptive_apex.health.diagnostics.rank_locations` — validation is of the shipped wiring.

## Correction record (break-your-own-fix, pre-run, before results existed)

- **D1** — first draft drew the true cause's prior from Beta(8,1): near-certain argmax, a
  vacuous direction leg. Fixed to Beta(5,2) vs Beta(2,5) (substantial overlap).
- **D2** — first draft's SEVERITY arm broke ties randomly, making the estate's real
  alternative stochastically equal to RANDOM and flattering RANKED's margin. Fixed to
  deterministic input order inside materiality bands.

## Pre-registered verdict: BOTH LEGS PASS

| world | arm | top-1 | top-3 | mean probes |
|---|---|---|---|---|
| INFORMATIVE | **RANKED** | **0.980** | **1.000** | **1.02** |
| INFORMATIVE | SEVERITY | 0.150 | 0.410 | 4.38 |
| INFORMATIVE | RECENCY | 0.150 | 0.425 | 4.24 |
| INFORMATIVE | RANDOM | 0.095 | 0.380 | 4.58 |
| UNINFORMATIVE | RANKED | 0.115 | 0.350 | 4.62 |
| UNINFORMATIVE | RANDOM | 0.095 | 0.380 | 4.58 |

- CONSTRAINT leg (self-flattery guard): |RANKED − RANDOM| top-1 in noise = **0.020 ≤ 0.03 — PASS**.
- DIRECTION leg: RANKED strictly beats every arm on top-1 AND mean probes — **PASS**.

## Honesty notes

- The informative world's 0.980 is a WORLD-PRIOR figure: the Beta(5,2)/Beta(2,5)
  separation is generous even after D1. **The transferable findings are the ORDERING
  (ranked ≫ severity ≈ recency > random) and the noise-world collapse**, not the share.
  Live vindication accumulates through the runbook vindication convention once ranked
  look-here lists ship on real findings.
- q-parameters: all world priors grade E, stated in the docstring; nothing measured from
  the estate is consumed; zero KC4.
- H52's research gate: this run discharges "provisional until the fault-localisation sim
  lands" for the RANKING FUNCTION only; the sim-validated share quoted in any DoD is
  0.980 **on these worlds, seeds and priors** — quote it with this file, never bare.

## Register-ready ruling text

H52's ranking function is sim-validated (fault_localisation_sim.py, seeds 0–199 base
20260909, CRN, decision rule pre-registered): score = causal_prior × evidence_quality
with VoI-per-cost tie-break and irreversible-probe veto ranks the planted true cause
first in 98.0% of informative worlds vs 15.0% for the estate's severity ordering, and
shows no signal in uninformative worlds (gap 0.020 vs random, guard ≤ 0.03). Directions
carry; absolute shares are world-priors.
