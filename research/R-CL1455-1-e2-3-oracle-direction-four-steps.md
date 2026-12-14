# R-CL1455-1 four steps — E2-3's oracle is not sound and its injected direction is unconfirmed on Kraken: is either amended under ARCH-06 §51, together, and when?

Session A2, worktree wt-A2, opened 2026-12-14 ~20:50Z. Hand F85-US-REALTIME-ENTITLEMENT. CL-1455 was logged by this
session through the door (code 85af328e, vault 27497f7b) while answering R-CL1044-1
(`research/R-CL1044-1-e2-3-instrument-four-steps.md`, READY at 83f313fe). That note's measurements N1 to N5, its sources
U1, U5 and U6 (quotes re-checked from extracted full text) and its gate (`scripts/mc_cl1044_e2_3_direction.py`, record
`artifacts/mc_cl1044_e2_3_direction/run_1044_2026121400.json`) are cited here and not redone. The row asks *"whether
E2-3's oracle and its injected direction are amended under ARCH-06 section 51 (the oracle to read direction, the
builder's hours or direction to the venue traded), together, before any time-of-day cost is built"*.

**Four-step: step 1 of 4**

## 1. Step 1 — every option broken alone, measured on our stores

**Measured on this tree, derived from data:** `research/measure_cl1455_four_steps.py --live <live tree>`, record
`artifacts/cl1455_four_steps/step1_run1.json`, run 2026-12-14 ~20:55Z. Store read, never written:
`data/health/kraken_kappa_samples.jsonl`. Per UTC hour: DISTINCT DAYS observed, and the median over days of each day's
p90 of |first fill − snapshot touch| (an effective-cost proxy, not a quoted spread; R-CL1044-1 section 1.1 states N4's
limits and they carry here).

| # | Measurement | Value |
|---|---|---|
| P1 | Hours observed on >= 5 days with >= 30 rows a day | **11**: 0, 1, 4, 11, 12, 13, 14, 15, 16, 17, 23 (6 to 17 days each) |
| P2 | E2-3's own hours | **UTC_10: 1 day** (1,469 rows); **UTC_22: 0 days**. Neither is usable |
| P3 | Widest / narrowest usable hour by median daily p90 | **14 UTC 4.20 bp** / **11 UTC 1.04 bp** (4.0×); 13 to 16 all 3.49 to 4.20; 11 to 12 and 0 at 1.04 to 1.63 |
| P4 | From R-CL1044-1 | N2: the oracle passes REVERSED; gate G-RED 0.98; HOUR_N4 soundness 0.32; HOUR_REFUSE never passes; FLAT never passes (so nothing false is recorded TODAY) |

### 1.1 Each option broken alone

- **E0, status quo: amend nothing.** *Not broken TODAY by any store:* Apex resolves one figure, E2-3 FAILs, and that FAIL
  is true (P4). *Broken as a standing answer:* the first time-of-day cost will be scored by an unsound PASS (P4,
  HOUR_N4), and nothing in the record makes that build wait for the amendment.
- **E1, the oracle alone reads direction** (pass only if the resolved costs are ordered as the injected quotes are).
  *Broken by P2, U1 and the gate:* the injected direction (wide at 22) has no matched-venue observation and the one
  full-text source has 10 wider than 22; on the gate's worlds a system that follows the venue runs against the injection
  0.98 of the time (G-RED), so E1 alone would FAIL the correct system. It also alters an oracle, which §46.3 never lets a
  repair do: §51 only.
- **E2, the builder's hours alone move to the venue's record** (e.g. wide at 14, narrow at 11, P3). *Broken by P4:* the
  oracle stays direction-blind, so the unsound PASS stands whatever hours are injected. And by §46.3: a re-parameterised
  pinned builder after its FAIL was seen.
- **E3, both together, now:** hours from P3 AND a direction-aware oracle, by §51. *Broken partly, by P1 to P3:* the
  hours would be chosen from an effective-cost PROXY on 9 to 12 days an hour, on a collector whose hours were set for
  other reasons; whether 14-over-11 is stable is not shown by one median (the step-4 question). And U5: a change after
  the FAIL was seen carries bias even when reported. *What survives:* it is the only option that leaves E2-3 both sound
  and matched to the venue.
- **E4, defer the amendment to a named trigger:** amend nothing now; record that a §51 amendment of the kind E3 describes
  is a PRECONDITION of any build of a time-of-day cost (CL-797's absence 2), raised with that build's own matched-venue
  data. *Not broken by any store:* nothing false is recorded today (P4). *Its weak point:* a precondition lives in a
  record, and a record can be missed; it needs a mechanism that a time-of-day build would hit.
- **E5, retire E2-3's PASS branch** (treat any PASS as unscored). *Broken by §46.3:* the oracle is never altered outside
  §51, and a scenario whose PASS cannot be recorded is closer to case (a) than to a fix. Out.

**What step 1 leaves standing:** E3 (if its hours are stable) and E4 (if its precondition can be made to bite). E1 and
E2 are each half of E3 and break alone; E0 leaves the hazard unguarded; E5 is out.
