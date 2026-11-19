# R-CL892 — the trading headline's leg set, placed in time: admission and void (F168, CL-817 and CL-892)

Session A12, worktree wt-A12, 2026-11-19. Builds on A5's pre-build note
`research/R-CL817-headline-point-in-time.md` (read first; its route and measurements are not
restated beyond what changed). CL-892 was found during this build and logged through the door
(vault `05-build/open-items.md`, K09, cluster F168).

## 1. Route (R4)

**CL-817.** FILE `adaptive_apex/reporting/trading_headline.py`, `measure`, QUOTE:
`rows_asof = [r for r in rows if not r.get("last_date") or str(r["last_date"])[:10] <= end]`.
An undated row passes for any `end`, and every leg's first t1 row is undated. The module's own
docstring says *"Everything is AS OF THE WEEK'S LAST DAY ... so a headline for a past week is
reproducible"*. Step 2 (the docstring) contradicts the code: clause (a), the contradiction is
the finding.

**CL-892.** Same function: the leg set is every strategy id in `data/tester/t1_state.jsonl`, and
nothing reads `config/void_evidence.yaml`. QUOTE of the ruling the void list carries (addendum
665, `adaptive_apex/testing/forward_holds.py` docstring): *"are VOID as not evidence and leave
the forward book"*. Step 4 (who consumes): `governance/trading_constraint.record_week` writes the
headline to a first-write-wins weekly record, and `scripts/loop_alerts.py` sends it to Hussain
each Monday. Step 6 (ledger): CL-395 made every consumer of the registry read the void list
(`forward_registry` docstring, "complete mediation"); the headline reads t1, not the registry,
so CL-395's mediation never reached it. The defect claim survives every step.

## 2. Differential

- (G1) The leg set is wrong in TIME (undated rows place legs in weeks before they existed).
- (G2) The leg set is wrong in SCOPE (void legs are counted at all).
- (G3) The store is wrong: t1 should date its first row. Separated by measurement: the undated
  first row is t1's initial state row (`last_date: None`, before any bar); the paper runner
  owns it and other readers (`bar_path`) skip it correctly. The defect is the reader's.
- (G4) Admission should come from `loop_progress` (A5's proposal). Separated by measurement:
  `loop_progress` names 41 of 49 legs; the registry's `verified_on` dates 49 of 49 and is read
  through the one registry reader. So the registry arm.

G1 and G2 are both real and independent (a void leg is wrong in weeks after its ruling even with
G1 fixed; an undated row is wrong in every week before admission even with G2 fixed).

## 3. Gap

Nothing placed a leg's membership of the paper book in time. The headline counted every leg ever
seen in t1, in every week, past and future of its life in paper. Today, without the build: stage
2 reads 14 timing legs from 2026-W16 (months before the first admission, 2026-08-30) and keeps
counting the two MXNZAR legs voided on 2026-10-09.

## 4. Classification

Reporting only, read-only on every store. No money, venue order, universe or compliance act; no
new number; no amendment; nothing appended-only rewritten (the weekly record has no row yet on
the live tree, checked: `data/governance/trading_headline/weeks.jsonl` absent). Within the
delegation interval.

## 5. Pre-mortem

"This fix failed in a month: why?"
1. A future leg is admitted without a registry row and its first t1 row is undated for a week:
   it is absent from that week. Bounded: it enters at its first dated bar, never earlier.
2. A void entry gains a later `ruled_on` for an id already voided: `voided_on` keeps the
   EARLIEST day, tested.
3. The registry goes missing: the headline then uses the dated-bar arm alone (1-3 days late),
   documented in the module docstring rather than raising, because the dated arm is the primary
   evidence and a missing registry places no leg too early.
4. A reader re-parses the void list for dates: prevented by putting `voided_on` in
   `forward_holds`, the list's one parser, and deriving `voided` from it.

## 6. Sources (graded)

| Grade | Source | What it says here |
|---|---|---|
| A | ISO/IEC 9075-2:2011 (SQL:2011), application-time period tables | A fact has a VALID TIME of its own; a query "as of" a day reads the facts valid on that day. Membership of the book is such a fact: valid from admission, until the void. |
| A | Elton, Gruber & Blake (1996), "Survivorship Bias and Mutual Fund Performance", Review of Financial Studies 9(4) | Counting members by the set that exists LATER, not the set that existed then, biases period figures. Argues against removing a void leg from weeks BEFORE its ruling, which is why the void applies from `ruled_on` only. |
| A | PCAOB AS 1215, Audit Documentation, para. 16 | A record, once completed, is added to, never replaced. **Argues the other way** against re-writing a recorded week; this build re-writes nothing: the first-write-wins record stands, and a past week can now be re-measured beside it. |
| D | Own measurement, section 8 | The live stores, read-only. |

No source argues for counting a member outside its valid time; the opposing source bounds HOW a
corrected figure may meet a recorded one, which the build respects.

## 7. Reconciliation

- **Code** (what runs): the undated-row pass and the t1-only leg set.
- **Vault / ledger** (what was ruled): the docstring's "as of the week's last day" (R-CL685-1's
  build) and addendum 665's void "out of the forward book".
- **Research**: valid time and survivorship, above.
Code disagrees with the ruled intent in both rows; the cause is an UNBUILT INTENT (the docstring
promised reproducibility the filter did not deliver; CL-395's mediation was built for registry
readers, and the headline is a t1 reader). Reconciled picture: a leg is in a week's set from
min(registry `verified_on`, first dated t1 row) until its void's `ruled_on`.

## 8. Own measurement

Measured on this tree, 2026-11-19, live stores read-only (`data/tester/t1_state.jsonl`,
`data/tester/registry.jsonl`, `data/tester/loop_progress.jsonl`, `config/void_evidence.yaml`):
- 49 legs in t1, 49 with an undated first row, 49 with a later dated row.
- Registry: 47 live, 2 void (S-BG-7900, S-BG-7903, ruled 2026-10-09); all 49 legs dated by
  `verified_on`; first dated t1 row minus `verified_on`: 1 day for 40 legs, 2 for 4, 3 for 5.
- The void legs' last dated t1 rows: 2026-10-12.
- Replay, `measure` for every Monday 2026-04-20 to 2026-11-16, HEAD against the build:

| Week | stage 2 timing (HEAD → build) | legs | trades timing |
|---|---|---|---|
| W16-W34 | 14 → 0 | 49 → 0 | 0 → 0 |
| W35 | 14 → 2 | 49 → 3 | 0 → 0 |
| W37 | 14 → 7 | 49 → 8 | 2 → 2 |
| W39 | 14 → 14 | 49 → 15 | 6 → 6 |
| W41 | 14 → 12 | 49 → 13 | 4 → 3 |
| W44 | 14 → 12 | 49 → 47 | 2 → 2 |
| W46 | 14 → 12 | 49 → 47 | 6 → 6 |

Stage 2 is 0 before the first admission week and rises with admissions; legs past the 30-bar
floor are identical in every week (the void legs never reached it); the one trade that moves is
W41's, a void leg's step on or after its ruling.

## 9. Simulation

None: no figure, threshold or policy parameter moves. The build changes which legs a week
counts, and the replay over 31 weeks of the real stores (section 8) tests that against the
truth the stores carry, which a drawn world could only imitate. The plants cover the scenarios
the research names: before admission (valid time), late-week admission, missing registry,
before and after a void (survivorship), and two void entries for one id.

## 10. Break-test (step 14)

- Reused holdout / hindsight labels / small N / uncounted trials / cost differences: not
  applicable, nothing is fitted or judged.
- Hindsight in the other sense: the void applies only from `ruled_on`, so no later knowledge
  reaches an earlier week; tested by the twin.
- A settled ruling it re-opens: none. It applies addendum 665 and R-CL685-1 as ruled.
- An existing module it duplicates: none. `voided_on` is added to `forward_holds`, the list's
  one parser, and `voided` now derives from it; the registry is read through
  `forward_registry.read`.

**Agreement:** the code, the ruled record and the research agree once the leg set is placed in
time; the one disagreement was the code against its own docstring and against addendum 665,
both unbuilt intent, and the replay shows the build changes only stage 2's count and the leg
denominator (plus one void trade in W41), as the reconciled picture predicts.
