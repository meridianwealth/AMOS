# R-CL850-1 STEP 4: pre-registration (written and committed BEFORE the script exists)

Session A2, 2026-11-19. Script to be written: `scripts/mc_cl850_isus_options.py`.
Inputs: the live stores, read-only (screening register, `data/tester/registry.jsonl`,
the merged universe, `eligibility_registry.build_default_registry`). Deterministic:
no clock (fixed dates as literals), no randomness, so there is no seed. Replayed
twice, the output must be byte-identical (R0).

**What is replayed.** For each option A, B and C, the forward pool is replayed
through the CL-847 hold as CL-847 would build it. A strategy ALREADY admitted is
held when any of its instruments reads a status whose `testing_allowed` is false
(screening_stage: FAIL is "never", and NEEDS_LOOKTHROUGH, UNREVIEWED_ADMITTED and
NO_RECORD are "held until screened"). The replay runs in two worlds:
* **W1:** the live register as it stands, plus the option's row;
* **W2:** W1 plus CL-844's PREPARED quarantine, five NEEDS_LOOKTHROUGH
  ratifications on AMGN, DE, HON, TTE and SHEL (each tried under the universe's
  spelling, e.g. DE.US). It is simulated only and never applied.

Plus **W3, a fresh register:** an empty register screened through `screen()` in
a temporary directory with A's code half applied, then without it, for ISUS and
ISDU.

**Pre-registered criteria (each with its materiality: what a failure changes):**
* **P1.** In W1 the hold holds 0 strategies under A, and exactly {BH-ISUS-001}
  under B and under C. *If this fails, the step-1 reading is wrong and the
  recommendation reopens.*
* **P2.** In W1, contradictions with the eligibility registry are 0 under A and 1
  (ISUS/ibkr) under each of B and C. *If this fails, A does not remove the R4(a)
  contradiction it is recommended for, and the recommendation reopens.*
* **P3.** In W2 under A, the held set is EXACTLY the pool strategies on the five
  quarantined instruments. It is non-empty if HOLD-DE.US-1d is in the pool, and it
  does not contain BH-ISUS-001. Under B and C it is that set plus BH-ISUS-001.
  *If this fails, A would mask or distort a later quarantine, and the
  recommendation reopens.*
* **P4.** In W3 with A's code half, `screen()` gives ISUS and ISDU the same
  verdict (PASS). Without it, ISUS gets FAIL. *If this fails, the code half does
  not do what step 3 says.*
* **R0.** Two runs are byte-identical. *If this fails, the run is not evidence.*

**Decision rule, fixed now:** A stays recommended if and only if P1-P4 and R0 all
hold. Any failure is reported as it is, and the ask goes back through step 3.
