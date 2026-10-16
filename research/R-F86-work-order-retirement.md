# R-F86 — Can a register row's DONE retire a health work order?

Cluster **F86-WORK-ORDER-RETIREMENT**: CL-291, CL-293, CL-294, CL-296.
Session adaptive-apex-oneclick-prod-18, 2026-10-16 (the pre-registration was signed "prod-54cf", this session's scratchpad prefix, before its name was checked). Research and break-test only: nothing under
`adaptive_apex/` changes in this act.

Assignment (from Hussain via amos-assistant, 2026-10-16), verbatim:
*"it should be in the register row saying its done. so it should be able to
compare done against the code pack"*.

## §0 Pre-registration

`artifacts/mc_f86_order_retirement/preregistration.md`, SHA-1
`9b33a7f9238caaa974b6d26d742befaf4b5d0d2a` (in `prereg_sha1.txt`), written
and hashed before the gate first ran.

After the first GREEN run, the gate gained a mutant pass. Mutants test the
gate's own power and change no plant, prediction or design clause, so they are
not an amendment of §0. They are stated here so that the change is on record.

## §1 The gap, routed (R4) before it was declared

| Step | Read | What it said |
|---|---|---|
| 1 cached data | `data/health/work_orders.jsonl`, `findings.jsonl`, `fix_loop/`, `harness_ledger.jsonl` | the measurements in §2 |
| 2 own docstring | `adaptive_apex/health/order_freshness.py` | "An order with no locator ... has nothing to be stale and is never blocked by this rule" — **NO_LOCATOR (151) is the H28 CODE locator and does not measure this gap** |
| 2 own docstring | `adaptive_apex/health/fix_loop.py` | the checker opens a row "per firing condition" and closes "an open row whose detector has read GREEN on each of the last QUIET_DAYS run days" — retirement exists, keyed on the detector, never on a row or fault |
| 2 own docstring | `adaptive_apex/health/closure_chain.py` | a session files acts citing commits; "a symptom that returns after the apply REOPENS the order" — only BEFORE the close |
| 4 consumers | `adaptive_apex/governance/done_index.py`, `id_registry.CL_DISPOSITION` | CL → row → BUILT-AND-VERIFIED resolves for 132 of 242 dispositions; no health module reads either |
| 5 the store | `closure_acts.jsonl`, `closure_chain.jsonl` | 16 acts ever; 801 of 804 chain orders at DIAGNOSED. The keyed (act) route is unused, which is I54's own diagnosis: fixes land on the register track |
| 6 the ledger / fault log | vault `05-build/open-items.md` | no row names the post-close return or the id reuse; I54 is DONE and claims "closed what went quiet" |

Clause (a), a contradiction between two owners, is applied in §5 (R-F86-A).

## §2 Measurements (2026-10-16, HEAD 3b0c74f)

All files are under `artifacts/order_retirement/2026-10-16/`. The two reports
are copied byte for byte.

- **Where the 160 live orders stand** (`measure_open.out.txt`):
  - 96 are FIRING on their own detector tonight, 92 of them on each of the last three run days;
  - 19 read GREEN;
  - 34 have no own receipt tonight;
  - 8 are UNMEASURED.

  A DONE mark could not truthfully retire the 96.
- **Keys** (`xref_cl.out.txt`): 0 of 160 orders carry a CL id or a register
  row. A textual cross-reference finds 40 orders named by some fault row, but
  33 of the 40 are the class string CAP.G8 appearing in CL-108's text. That is
  a name match and not a reference, which is why the design never infers the
  key.
- **CL-293** (`quiet_no_row.out.txt`): 17 OPEN orders have no fix-loop row and
  read GREEN on the last three run days. Every day since the loop began
  (2026-10-06) reads GREEN or UNMEASURED for them, never FIRING, so none was
  ever offered to the close. 7 of the 17 have never fired on their own
  receipts at all.
- **Not CL-293:** 6 FIRING orders without a row. Today's 15:45 re-run filed
  them, and a dry run of `checker_step` opens all six tonight.
- **CL-294** (`order_id_collisions.out.txt`): 74 of 804 order ids carry more
  than one condition, compared by `condition_key`. 78 (order, condition)
  pairs are hidden by a later condition on the same id. 27 of those were LIVE,
  and no visible order carries the condition. Cause: `group_by_origin` mints
  `f"WO-{seedf.run_on}-{counter:04d}"` with the counter restarting at 1 on
  each call.
- **CL-296** (`closed_refire.out.txt`): of 16 CLOSED orders, 2 conditions
  fired again after the close (2026-10-15), and no order carries them. That is
  one night, below the AMBER persistence of 3, so the case is structural: see
  plant P2c.
- **"157 → 160":** the 15:45 re-run filed 4 new orders and set
  WO-2026-09-17-0001 back to OPEN. That id had been SUPERSEDED "by
  WO-2026-09-26-0015, the same condition", which was false: the two are
  different conditions, an instance of CL-294.

## §3 The design (the reference implementation is in `scripts/mc_f86_order_retirement.py`)

1. **The key (R-F86-1).** `CONDITION_FAULTS: {condition_key: (CL id, …)}` in
   `id_registry.py`, beside `CL_DISPOSITION`. It is DECLARED by the session
   that logs or folds the fault, joined by exact `condition_key`, and never
   inferred.

   A natural place to write it is an optional `conditions` field on the
   fault-intake draft, so the door writes the vault row, `FAULT_CLASS`, the
   cluster and the key in one act. Name matches are printed as candidates, the
   way the door prints cluster proposals: a narrowing, never the choice.
2. **The chain.** order → `condition_key` → CL → `CL_DISPOSITION` row →
   `done_index` verdict.

   **A CL is DONE only if its row is BUILT-AND-VERIFIED and its own Status is
   not OPEN (R-F86-3).** `CL_DISPOSITION`'s own comment records CL-29 folded
   under a DONE row and not closed.
3. **The detector decides** (`fix_loop.detector_days` / `is_quiet`,
   unchanged). The classes and their precedence are as in §0:
   - FALSE_DONE (a fire after `done_on`) stays OPEN and raises an AMBER
     receipt;
   - RETIRE_WITH_PROOF closes the order and names the CL, row and commit;
   - DONE_UNCONFIRMED is named;
   - QUIET_UNMARKED is named;
   - UNKEYED leaves I54 as it stands.

   A day equal to `done_on` counts as before the fix (R-F86-4).
4. **CL-293 (R-F86-2).** I54's close rule is also offered to OPEN orders that
   have no row.
5. **CL-296.** A CLOSED condition is re-raised by receipt_findings' OWN rule,
   counted only after the close: RED or ERROR at once, AMBER on 3 distinct
   run days.
6. **CL-294.** A content-derived id (the first-seen date plus a hash of the
   condition) cannot collide across conditions. The current id cannot avoid
   it.

## §4 Break-test (`artifacts/mc_f86_order_retirement/run_gate.txt`, `run_2026-10-16.json`)

All 17 plant readings and twins read as pre-registered. All 8 mutants were
caught:

| Mutant | Caught by |
|---|---|
| same-day-counts-after | P1b |
| row-only DONE | P4 |
| DONE alone retires | P7 |
| name match joins | P5 |
| orphan ignores its row | P6c |
| re-raise counts pre-close history | P2, P2b |
| AMBER re-raises at once | P2b |
| SKIPPED read as GREEN | P6b |

On the real record: all 160 live orders are UNKEYED (the map does not exist,
as predicted), and CL-293's change would close 17 (predicted 15 to 19).
**Verdict GREEN.**

What the GREEN shows: the design's clauses are each necessary, and the gate
can see each one broken. What it does not show is any retirement on live data,
because no key exists yet (§6).

## §4a Sources, the third leg (graded)

| Grade | Source | What it establishes here | Read from source? |
|---|---|---|---|
| A | Reiter, R. (1978), "On Closed World Databases", in Gallaire & Minker (eds.), *Logic and Data Bases*, Plenum, 55–76 | Reading a missing record as a negative fact is sound only for a COMPLETE record. That is why DONE_UNCONFIRMED and an UNMEASURED last day never retire an order, and why a fault row's silence about an order is not a key (R-F86-1) | **CITED AND NOT QUOTED.** Quoted at one remove from `adaptive_apex/health/fix_loop.py`'s own ROSTERS comment, which rests the same rule on it |
| A | Codd, E.F. (1970), "A Relational Model of Data for Large Shared Data Banks", *Communications of the ACM* 13(6):377–387 | A primary key identifies one tuple, and a reader keyed on it is only as sound as that uniqueness. This is the property CL-294's minting breaks and the latest-row reader assumes | **CITED AND NOT QUOTED** |
| B | Western Electric Co. (1956), *Statistical Quality Control Handbook* | Run rules evaluate the points AFTER a process change against the chart as it then stands. That is the shape of CL-296's re-raise rule: persistence counted only after the close, never borrowing pre-close points | **CITED AND NOT QUOTED.** Graded B because the analogy to an order's close is ours, not the handbook's |

**Agreement:** the three legs agree on the mechanism and disagree on nothing.
- The own-store measurements (§2) show each failure live: 0 keys; 17 never-closable orders; 74 ids carrying more than one condition; 2 post-close returns with no order.
- The simulation (`scripts/mc_f86_order_retirement.py`, 17 plant readings and twins, 8 mutants) shows each clause of the design is necessary and seen.
- The sources state the general rules the design applies: no inference from an incomplete record, unique keys, and persistence counted after the reset.

They cannot agree on whether the design retires real orders correctly, because no key exists yet; §6 carries that gap.

## §5 Rulings and provisionals

- **R-F86-A — RULING, raised, not self-resolved (R4 clause a).** The
  assignment's third plant says a fixed-but-unmarked row must STAY OPEN. I54
  (DONE, 2026-10-05) closes a quiet row WITHOUT proof ("the world can change
  on its own"); 15 orders have closed that way. The design keeps I54 and NAMES
  the case (QUIET_UNMARKED). Making those orders stay open instead would
  change a ruled check's behaviour, which is Hussain's call.
- **R-F86-1** (the key is declared on the fault side by exact
  `condition_key`, never inferred). PROVISIONAL, break-tested by P5 and the
  name-match mutant. Evidence: 33 of 40 textual hits are false.
- **R-F86-2** (CL-293: I54's close is offered to rowless OPEN orders).
  PROVISIONAL, break-tested by P6/P6b/P6c and two mutants. It applies the
  ruled rule to units the rule missed; the rule itself does not change.
- **R-F86-3** (DONE = row verified AND the CL's own Status not OPEN).
  PROVISIONAL, break-tested by P4 and the row-only mutant.
- **R-F86-4** (a run day equal to `done_on` is before the fix). PROVISIONAL,
  break-tested by P1b and the same-day mutant. It is chosen a priori: the
  nightly runs at 02:35, before same-day commits.

## §6 Known gaps (carried with the design)

- **Coverage is forward-only.** The 160 standing orders carry no key, and
  nothing proposes keys for them except candidates for a person to check. The
  same floor as REG-36b; claiming a retrofit would be the bigger error.
- **41 orders cannot be graded at all:** no own receipt (21), UNMEASURED (17),
  or no question ids (3). No key changes that. They need their detectors, not
  a DONE.
- **`done_on` is a date, and `done_index`'s same-day limit** (stated in its
  own docstring) carries over: two commits on one day cannot be separated.
- **CL-294 is upstream of everything here.** Until ids are unique, a key
  joined through an order id can attach to the wrong condition. The design
  joins on `condition_key`, never on order id, for this reason. The fix loop
  and closure chain still key on order id.

## LEFTOVERS

- CL-294 (order id reuse): FAULT, logged in F86. Not fixed here: outside this
  act's diff.
- CL-296 (no re-raise after a close): FAULT, logged in F86. Not fixed here.
- The I25 act's wrong supersede of WO-2026-09-17-0001: an instance of CL-294,
  named in its row. No separate row.
- The unfolded-CL ratchet in `tests/test_one_register.py` reads 50 against 44
  after this act's four logged faults plus two peers'. The literal is under
  prod-49's claim and was not touched; they were told, with the measured
  split.
