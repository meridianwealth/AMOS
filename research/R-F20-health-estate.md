# R-F20 — the health estate's cluster: what station 1 found, and CL-20's general form

*2026-10-07, F20-HEALTH-ESTATE, fold L14. Fault rows CL-20, CL-84, CL-88,
CL-90, CL-91, CL-92. CL-88 has its own note (`research/R-CL88-pool-witness.md`).
This note carries station 1 for all six rows and the research for CL-20's
build: `adaptive_apex/health/question_proof.py`, gate
`scripts/mc_question_proof.py`.*

## 1. Station 1 — five of six rows had already moved

| Row | What the row says | What the record says (measured 2026-10-07) | Disposition |
|---|---|---|---|
| CL-84 | three monitors read `universe_u-2026-09-04.json` | `adaptive_apex/health/monitors.py` reads `data/prospecting/universe_u-*.json`, newest by name (I03, addendum 501). Tonight `Q1.A1`, `Q6.A1` and `Q12.A1` read age 0.09 d; `HC.stale_input` GREEN over 833 files | FIXED by `I03 HC-STALE-INPUT` |
| CL-90 | harness half OPEN, blamed on the creation track's dials file | addendum 596 / `0a8d099`: the loop's reader tolerates a missing dials file, and the crash was I06's sandbox creating no folders. Seed 20261006 judged 192/192, 0 raised; `plant_weekly_receipts` over it reads `HC.plants.harness` GREEN | FIXED by `I49 HC-HARNESS-REPAIR`. The row's diagnosis was wrong; no `scripts/loop_background.py` change was owed (prod-10 told, 2026-10-07) |
| CL-91 | power receipt grades buy-and-hold | addendum 592: TREND against the first door's ceiling, DRIFT/DECAY not counted. Tonight's ledger still shows the 2026-10-04 receipt's old words because the receipt is WEEKLY; the current code over seed 20261006 reads `TREND 0/24 against the first door's ceiling 0.57` | FIXED by `I49` |
| CL-92 | no receipt family reads code → architecture | `HC.arch.cited_values` (I51, addendum 594) runs nightly at step 6t, in shadow: 86 cited constants, 6 UNBACKED, 1 MISNAMED | Folded onto `I51 HC-ARCH-DRIFT`. **Two parts are not reached, and both are named:** a constant contradicting a ruling WITHOUT citing it, and BEHAVIOUR contradicting a ruled section |
| CL-88 | the pool check cannot tell its write from the loop's | RED tonight; untouched True 13 nights, False 3 | BUILT here, see R-CL88 |
| CL-20 | the checker never asks whether a check came out the other way | the door half is built (`HC.door.tally` adopted, I23 plants K01; CL-20 proposed for close 2026-10-05). **The checker's own questions were never asked it** | BUILT here (§3–§6), in shadow |

Station 1 restated a row's own claim on five of six rows. That makes ten of
ten clusters.

## Gap (R3, named before the build)

**Missing:** any reading of whether each of the checker's own questions has
ever been shown able to come out the other way.
**What the estate does in its absence:** a question that cannot fail reads
GREEN every night, indistinguishable from a healthy one. `Q1.A1` did exactly
that for 27 days. The benchmark grades fault classes, and the detector gate
covers new `HC.` questions only.
**What the build does that the check does not require:** it labels every one of
the 1,232 questions on record, not only the ones a fault row named. It keeps a
live flip (possibly a false alarm) apart from a planted one. And it names the
proof still owed, an aimed plant per question, instead of letting a list of
names stand in for it.

## 2. Route (R4), CL-20's general form

1. Own data, **measured** on `data/health/harness_ledger.jsonl` (21,066 receipts,
   32 run days, 1,232 questions): 46 questions read GREEN on every one of ≥14
   nights. On `artifacts/health_benchmark/history.jsonl` (25 runs, 357 planted
   rows): only 18 questions ever went non-GREEN under a plant. A plant flips at
   most 3 questions (230 rows flip 0, 98 flip 1, 17 flip 2, 12 flip 3), so plants
   are narrow, and the benchmark already grades a broad one `INDISCRIMINATE` (7
   rows).
2. Docstrings: `adaptive_apex/health/detector_changes.py` gates only `HC.`
   questions added since 2026-10-02. The `Q*` component questions predate it,
   and `unclaimed_questions` reads `HC.` only.
3. Provenance and scope: the benchmark grades by CLASS (15 classes), not by
   question.
4. Consumer: none. No surface lists questions without evidence.
5. Store: `Q1.A1` is GREEN on every night recorded, including the 27 days it
   graded a month-old snapshot (CL-84). It is the archetype.
6. Ledger: CL-20's close proposal (2026-10-05) covers doors, not questions.

## 3. Sources

| Grade | Source | What it says, verbatim | Bears on |
|---|---|---|---|
| A | Jia & Harman 2011, IEEE TSE 37(5) §1 | *"The mutation adequacy score can be used to measure the effectiveness of a test set in terms of its ability to detect faults."* §2.2: equivalence is undecidable | A planted fault that flips the verdict measures a check, and it is the measure |
| A | Just et al. 2014, FSE | *"a coupling effect for 73% of real faults"*; *"17% of real faults are not coupled to mutants"*; the correlation holds *"independently of code coverage"* | Planted flips stand for most real faults, not all; plants should come from real fault classes, as the benchmark's do |
| A | Inozemtseva & Holmes 2014, ICSE | *"high levels of coverage do not indicate that a test suite is effective"* | "It ran and emitted a receipt" is not evidence of checking |
| A | Papadakis et al. 2019, Advances in Computers §9.3 | with trivial planted faults *"we only measure the ability of test suites to cover some parts of the code"* | Do not count a plant that moves everything (INDISCRIMINATE excluded) |
| A | Antzoulakos & Rakitzis (arXiv 1007.3225), quoting the standard Shewhart ARL (COUNTER) | a 3-sigma chart has *"0.27% of false alarms"*, in-control ARL 370.4; Western Electric rules cut it to 94.75 | **Bounds the proposal**: a healthy monitor is GREEN on 14 nights about 96% of the time, a likelihood ratio of about 1.04 against a dead one. A streak is not evidence, and nothing may alarm on one |
| A | Paine et al. 2016, J Hosp Med, systematic review (COUNTER) | *"Actionable alarm proportion ranged from <1% to 36%"*; higher alarm exposure went with slower response | Keep it shadow and off any human-facing channel per question |

Montgomery's SQC text, Cvach 2012, ISA-18.2/EEMUA 191, DeMillo et al. 1978 and
Schuler & Zeller 2011: **CITED AND NOT QUOTED** (not readable from source).
They shape nothing.

## 4. Differential

| Candidate | Verdict |
|---|---|
| Alarm on a GREEN streak (the naive "never came out the other way" per question) | refuted by SPC: a likelihood ratio of ~1.04 is noise |
| Count any non-GREEN as proof | refuted: a SKIPPED or ERROR is not a verdict, and a false alarm is not a catch (trap 1). Live flips are kept apart as FIRED_LIVE |
| Count every plant row | refuted: INDISCRIMINATE plants prove nothing about one question (trap 3) |
| Unit-test leg (a test names the question with RED) | dropped: tests skip the real store (trap 4), so it would be a weak leg read as a strong one |
| **Labels PLANTED / FIRED_LIVE / UNPROVEN / NO_VERDICT, shadow receipt, AMBER as a coverage statement** | adopted |
| A plant aimed at each UNPROVEN question, with its false-alarm rate on a healthy copy | the honest proof (power at a controlled size). **Pre-registered (E)**, next work |

## 5. Pre-mortem

- *It reads as 635 broken checks.* The words say UNPROVEN, not broken, and the
  receipt is shadow (`SKIPPED`, "would read AMBER"). Pinned.
- *"Never aimed at" is read as "weak" (trap 2).* The detail says the proof owed
  is an aimed plant, and that the benchmark plants by class.
- *Questions that cannot flip in a copy (trap 5).* They stay UNPROVEN until an
  aimed-plant study labels them. Named, not solved.
- *Its own receipt counts itself.* It is excluded. Pinned.
- *The SKIPPED-would-read regex misses a shadow's wording.* The gate plants the
  exact shadow phrasing that the detector changes write.

## 6. Simulation

`scripts/mc_question_proof.py`, seeds 20261007 and 11: 600 synthetic worlds × 8
question kinds (dead, planted, shadow-planted, false alarm, broad-only,
skip-only, error-under-plant, a 60-night streak), each labelled as owed. Three
mutants of the rule turn it RED: SKIPPED/ERROR counted as flips, INDISCRIMINATE
counted, and a streak counted as proof. The output was byte-identical on rerun,
and a fresh seed was GREEN. On the live records: PLANTED 16, FIRED_LIVE 211,
UNPROVEN 635, NO_VERDICT 370.

## 7. Reconciliation

- **Code**: no question-level discrimination reading exists; the detector gate
  covers new `HC.` questions only.
- **Vault**: CL-20 asks for *"a general discrimination check"*, and its close
  proposal covered doors.
- **Research**: mutation testing says aimed plants are the evidence. SPC says
  streaks are not.
- **Why they disagree**: the row's general sentence was answered at the door
  level, where a gate's base rate of rejection makes a streak meaningful. One
  level up, at the checker's questions, the same sentence needs plants, because
  the healthy base rate of a monitor is GREEN.

The reconciled build names UNPROVEN questions and claims nothing about any one
of them.

## 8. Classification

CL-20: K01 one level up (GATE-CANNOT-REJECT, a question never seen to reject).
A detector added in shadow under H68's gate (`Registered` L14), not a change
to any existing check's criterion (R3). No ruling needed. The door rulings CL-20
also sat beside (CL-02, CL-03, CL-65) stay `I50`'s and are not re-opened.

**Agreement:** the mutation-testing sources (A) and SPC (A, the counter-source)
agree that a check's power is shown only by a planted fault changing its verdict,
and that "it ran" or "it stayed GREEN" is no evidence either way. They disagree
only on what a GREEN streak may trigger: mutation testing would flag the check,
SPC says flagging a streak is noise. That is why the receipt names UNPROVEN
questions in shadow and alarms on nothing. Our own measurement agrees with both:
the archetype, `Q1.A1`, was GREEN through 27 days of a stale input.
