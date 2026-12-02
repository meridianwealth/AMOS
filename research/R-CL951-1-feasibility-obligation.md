# R-CL951-1 — should a pre-registration owe a feasibility count read before scoring, and from when?

*Session A11, 2026-12-02. F259-PREREG-CRITERION-INFEASIBLE. The build this asks about is da97856b (ledger addendum 1499): `adaptive_apex/governance/prereg_feasibility.py` and obligations F1 and F2 in `adaptive_apex/governance/ask_readiness.py`. F1 (a results record shows an empty deciding input: NOT READY) is live. F2 (a pre-registration from a date owes a `feasibility` block read before scoring) is built and HELD OFF (`FEASIBILITY_FROM = None`) on amos-assistant's word until this note reads READY. The build's own drill note is `research/R-CL951-prereg-feasibility.md`.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

**The question.** F1 sees a foregone verdict only AFTER the trial is spent. The row (CL-951) asks for the check "before the run, where an amendment is still honest". What, if anything, should oblige a gate to count its deciding inputs before it scores?

**Measured on this tree, 2026-12-02.**
- **Method:** `research/measure_r_cl951_1_options.py` reads every `scripts/mc_*.py` source (none is run) and classes it.
- **Record:** `artifacts/cl951_prereg_feasibility/r_cl951_1_step1_2026-12-02.json`.

| | all gates | first committed since 2026-11-01 |
|---|---|---|
| gates | 595 | 273 |
| read one of our stores | 304 | 122 |
| read no store (plant, census or synthetic-only gates) | 291 | 151 |
| name a deciding input | 156 | 69 |
| read a store AND name a deciding input | 93 | 35 |
| already recognise an empty input | 12 | 5 |
| carry the F2 block | 0 | 0 |

**Two live instances of the class.**
- `scripts/mc_cl803_2_tif_fees.py` (the row's own).
- `scripts/mc_cl964_1_tif_fresh_window.py`, committed alone at 9d4867e2 today by A8 for R-CL964-1, the re-test on a fresh window. It carries the same shape: `cells[f"F|{rule}"] = ("NO DECISIONS" if w.get("NO_DECISIONS") ...)` and `"holds": all(v is True for v in cells.values())`.
  - Its deciding world F is one input, so an empty F again yields a foregone FAIL.
  - F1 reads that shape (`prereg_feasibility.empty_deciding`).
  - Nothing counted F before its pre-registration was committed.

### Option o0 — F1 only, no F2

- **What it does:** a foregone verdict reads NOT READY after the run. Nothing obliges a count before.
- **Break, on the stores:**
  - The two instances above were both found only by the builder.
  - Under o0 the second gate (9d4867e2) can still spend its scored run on an empty F, and the ask is stopped only afterwards.
  - The row names that as the waste and the temptation ("it invites changing the criterion after the result is seen").
- **Breaks:** the check sits after the run, where the row says an amendment is no longer honest.

### Option o1 — F2 from a date (as built, held off)

- **What it does:** a pre-registration landing on or after `FEASIBILITY_FROM` owes a results record whose `feasibility` block was read before scoring.
- **Break, on the stores:**
  - Of the 273 gates first committed since 2026-11-01, 151 (55%) read no store.
  - Their verdicts are plant invariants, censuses or synthetic worlds, where "decisions held by a deciding input" has no referent.
  - F2 as built does not distinguish them, so a plant-only gate would owe a block it can only fill with an invented count. That is a false NOT READY on more than half the recent gates, or a meaningless block written to pass.
- **Breaks:** reach. It is right for the 35 recent gates that read a store and name a deciding input, and wrong for the 151 that read none.

### Option o2 — F2 on every note, no date

- **Break, on the stores:**
  - 0 of 595 gates carry the block.
  - Every ask on record with a results commit would turn NOT READY at once, including asks Hussain has already ruled on.
  - It re-dates settled readings: the build method's "a settled ruling it re-opens".
- **Breaks:** at once, on the record.

### Option o3 — a census of `scripts/mc_*.py` instead of an ask obligation

- **What it does:** a test that every gate calls `prereg_feasibility.require`, ratcheted like R-24's.
- **Break, on the stores:**
  - Same reach problem as o1: 291 gates read no store.
  - A static census can see the CALL, not whether the counts come from the rule that scores.
  - It also moves the obligation from the ask (where the four steps are read) to every gate, including those no ask cites.
- **Breaks:** reach, and it reads the call rather than the count.

### Option o4 (found while breaking o1) — F2 scoped by the pre-registration's own declaration

- **What it does:**
  - A pre-registration names its deciding inputs on one line (e.g. `Deciding inputs: R1, R2`).
  - Where it does, its results record must carry a `feasibility` block read before scoring, naming the SAME inputs, each at or above its floor.
  - Where a pre-registration names none, F2 asks nothing. A plant-only gate has none to name.
- **Break, on the stores:**
  - It is opt-in, so a pre-registration that omits the line escapes.
  - Counter-measure, to be checked in step 2 and 3: a results record that already shows a deciding key (F1's legacy reading finds 'decid' keys) while the pre-registration declares none is itself a finding.
  - Measured above: 93 gates name a deciding input in code. Those are the gates whose pre-registrations would be held to the line.
- **Not yet broken here:** whether a declaration line is honoured in practice. That is step 4's planted run.

**Where step 1 leaves it:**
- o0 is too late.
- o2 re-opens settled readings.
- o1 and o3 over-reach onto gates that decide on no data.
- o4 is the only option that breaks on no measured row so far, and its gap (opting out) has a counter-measure to test.

Step 2 reads the sources in full text. Step 3 states the recommendation.
