# R-CL1087 — a machine-speed baseline for the gates (F257 / CL-1087, session A9)

Four steps, PROVISIONAL: amos-assistant, 2026-12-07, *"CL-1087: yes, build it under F257 now (/build-method, four
steps, PROVISIONAL): the machine-speed baseline, and reporting the gates' slowdown."*

## 1. Step 1 — route, what exists, the gap, measured on our stores (session A9, 2026-12-07)

**Four-step: step 1 of 4**

**Route (R4).**
- **The claim** (register row CL-1087, logged by A7): *"On unchanged code the machine now runs the budgeted gates
  about 2x slower per unit of work than on 2026-10-28/29, when `release_gates.GATE_BUDGETS_S` was measured, and nothing
  measures or reports the machine's own per-unit cost."*
- **Its evidence:**
  - `mc_f12_station` at 8a6c5729 ran alone 10,752.2 s against 4,408.9 s on 11-10 (2.44x).
  - `mc_cl404_receipt_chain_anchor` per-world cost is equal at four code points, yet the whole gate took 2,095.4 s
    against 1,010.5 s (2.07x).
  - Source: `research/R-CL990-1-breach-cures-four-steps.md` sections 10 and 15.
- **Step 1 (our cached data) answers the absence half.** No store records the machine's speed. `gate_verdicts.jsonl`
  records each run's seconds, but no reference unit run beside it.
- **Step 2 (the failing thing's own docstring):** `adaptive_apex/health/gate_budgets.py` reads every breach against
  `GATE_BUDGETS_S`, which says `# measured <s> s, recorded <day>` per entry. Nothing in it normalises for the machine.
- **Clause (c):** the row's "cause UNMEASURED" explains the absence of a measurement, never the size of the slowdown.

**What exists (S3).**
- `tools/capability_inventory.py --check` on "machine speed", "calibration probe", "machine load", "per-unit cost",
  "budget breach" and "speed baseline" names nothing that measures the machine. Only `scripts/break_paper_cost_fix.py`
  matched "per-unit cost", and it is unrelated: a paper-trading cost break.
- `adaptive_apex/health/gate_budgets.py` (`HC.gates.budget_breach`) reads breaches.
- `release_gates.GATE_BUDGETS_S` holds the budgets (3x a solo run, 2026-10-28/29).
- `gate_verdicts.jsonl` carries `seconds`, `gate_digest` and `closure_digest` per run.

**Measured on this tree, derived from data** (`research/measure_cl1087_machine_index.py` over the live
`data/governance/gate_verdicts.jsonl`, GREEN runs of at least 20 s): **can the record itself give a machine index?**
A gate whose `gate_digest` and `closure_digest` are both unchanged is a fixed unit of work, so its time moves only with
the machine and its load.
- **Units seen on two or more days: 1,800.** Within a few days of each other they agree with the record: the
  `release_gate` source reads 1.00 to 1.17 against each unit's own first day, 11-21 to 12-07.
- **Across weeks they nearly vanish.** Units seen both in 11-09..11-11 and later number **6 on 11-26 (median 2.40x,
  p25 1.57, p75 2.84)** and **5 on 12-02 (2.75x, p25 2.21, p75 6.03)**, and none on any other day. A closure digest
  changes whenever any module it reaches changes, and the estate commits 100 to 400 times a day.
- **A chained index** (each day linked to a unit's last earlier day) reads 1.28 (11-10), 1.40 (11-11), 3.16 (11-29)
  and 3.60 (12-03). It skips days with under 5 links and compounds each skip: chain drift, a known bias of chained
  indices. It is not a measurement of the machine.

**Differential (step 4 of the drill).**
- (A) **The gap is a missing fixed reference.** Nothing that does not change is timed beside the gates, so slowdown
  cannot be separated from growth. Evidence for: the record's own fixed units thin to 5 or 6 within weeks, and those
  few read about 2.4 to 2.75x.
- (B) **The gap is missing load context.** The machine is not slower, it is busier (concurrent gate slots, closes,
  the promotion). Evidence for: A7's cl404 pool scaling (14 workers cost 1.4x per world, file I/O), and the slot waits
  in every promotion log.
- **What separates them:** a fixed probe run ALONE (no slot held) against the same probe run under the night's load.
  Neither is on record. Both are probably true, and the build must record which is which per run, not pick one.

**The gap (R3).** No fixed reference unit is timed on this machine. Every budget, breach and TIMEOUT is read as
the gate's own cost, and the machine's speed and load are invisible. Today, in its absence, a breach goes to a growth
build (CL-1021 to CL-1024 each began so), and the close queue's service rate falls with no reading of why.

**Classification (drill step 6).** Engineering. A measurement and a report, recorded beside the verdicts. It moves no
budget and changes no verdict. Normalising a budget by the index WOULD be a new number in a decision path: it is NOT
proposed here and would be its own ruling.

**Pre-mortem (assume it failed in a month: why).**
- The probe itself ran under load, so its index tracks load, not the machine. Mitigation: record the slots held
  alongside it.
- The probe measures CPU while the gates are I/O-bound, so the two diverge. Mitigation: the probe carries both a CPU
  part and a file part.
- Nobody reads it. Mitigation: `HC.gates.budget_breach` names the index beside each breach.
