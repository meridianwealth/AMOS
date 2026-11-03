# R-CL460: a hand-labelled truth table is a judgement of ONE text, so pin it there

*2026-11-03, session adaptive-apex-oneclick-prod-e0, cluster F35-SITTING-RULING-ROUTE (fault CL-460). The
ledger addendum is the record; this note is the reasoning.*

## 1. The fault, re-verified (station 1)

`scripts/mc_cl132_sitting_route.py` `l2` scored the LIVE fault log against `REAL_QUEUED` / `REAL_WATCHED`,
labelled by hand on 2026-10-08. Its only drift guard was

    drifted = sorted((REAL_QUEUED | REAL_WATCHED) - set(truth))

which covers a labelled positive whose STATUS left OPEN, and nothing else. The row's claims, measured
2026-11-03:

| Claim | Measured | Verdict |
|---|---|---|
| the gate reads RED on CL-105 because its ruling cell was RULED after labelling | today's run, before the repair: `MemoryError` reading the 7.5 MB ledger while sixteen suite workers held the machine's commit charge (re-run under less load for the record); the vault commit e305d36 recorded CL-105 RULED from addendum 718, and the shipped reader reads it RULED, which is correct | HOLDS (amos-assistant reports the RED at base and head in every close run this week) |
| the reader `ruling_cell` is not at fault | the shipped reader, scored on the label commit's OWN text, misroutes 0 of 92 | HOLDS |
| the docstring's guard does not cover a moved ruling cell | read: status only | HOLDS |
| (unstated) the leg was also losing its POPULATION | of the 92 rows labelled OPEN at vault 599d6ce, **56 had closed** by vault a4c5979 (2026-11-02), so the live leg scored 36. 1 had its ruling cell RULED (CL-105); 3 had a dated note added to evidence or why (CL-15, 76, 77); 353 rows were logged after the labelling | NEW, holds: derived from data, the two vault commits read through the vault's git |

**Which text the 2026-10-08 labels judged.** The GREEN record (`artifacts/mc_cl132_sitting_route.json`,
run_on 2026-10-08, L2 n=92, nothing drifted) was committed in 5b3ff1e0 at 12:49:42. The vault commit
current then was **599d6ce** (12:48:51). Every vault commit from 5d14146 to 3249595 gives the same 92 rows,
and the shipped reader is clean on each. The ledger at 5b3ff1e0 held 562 headings up to addendum 642.
Today's ledger cut at 642 holds the same 562, so the ledger is append-only in fact as well as by rule.

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz & Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015, pp. 507-525, section 5.3, quoted from the UCL/Michigan reading copy (pypdf) | regression testing *"rests on the implicit assumption that the previous version can serve as an oracle for existing functionality"*. For perfective modifications, *"Di must be modified to cater for newly added behaviours, i.e. Di+1 = Di ∪ ∆D"* | **DECIDES.** An oracle D(i) is valid for the inputs it was built on. When behaviour is added, the oracle is AUGMENTED, never edited in place: the append-only label sets |
| B | Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015, "Unstable Data Dependencies", quoted from the proceedings PDF (pypdf) | *"One common mitigation strategy for unstable data dependencies is to create a versioned copy of a given signal ... a frozen version of this mapping ... until such a time as an updated version has been fully vetted. Versioning carries its own costs, however, such as potential staleness"* | Shapes the remedy. The label table consumed a live input (the fault log) that another owner changes at any time, which is the unstable dependency. Pin a versioned copy, and name the staleness cost: a pinned set never sees a new shape, which is why sets are added. Grade B: peer-reviewed, but practitioners' experience at a firm selling ML infrastructure, not a replicated measurement |
| B | Jest documentation, *Snapshot Testing*, "Updating Snapshots" and "Best Practices" (Meta, the tool's maker) | for an intentional change: *"we will need to update our snapshot artifacts ... jest --updateSnapshot"*. It also warns: *"fight against the habit of regenerating snapshots when test suites fail instead of examining the root causes of their failure"* | **THE SOURCE THAT ARGUES THE OTHER WAY.** Practice re-labels in place when the input changes intentionally (a ruling being recorded IS intentional). Grade B: practitioner, publishing for its own tool |
| B | Fujita, Kashiwa, Lin & Iida, *An Empirical Study on the Use of Snapshot Testing*, ICSME 2023 NIER, pp. 335-340: **CITED AND NOT QUOTED** (only the lab's summary was readable) | co-changes with snapshot files are frequent | shapes nothing: the paper could not be read |
| E | pre-registered here | whether a re-label act is needed more often than the drift listing predicts (section 6) | the leg's own measure going forward |

**Reconciling the other way.** The Jest practice is right that an intentional change needs a new oracle,
and wrong for this estate in one respect. A snapshot is regenerated by RUNNING THE CODE UNDER TEST, so
`--updateSnapshot` records whatever the reader now says. Doing that here would make L2 circular, the very
thing L2 exists not to be (L1 is already the circular leg). The new label must come from somewhere
independent of the reader. Barr's ∆D is the same act made honest: the old oracle stays valid on its old
inputs, and a NEW one is built for the new behaviour. So the reconciliation is to re-label (Jest), but by
APPENDING a set built independently (Barr), never by editing a set or regenerating it from the reader.

## 3. Reconciled

**The code** scored a frozen label against moving text and guarded only status. **The vault** (CL-460's own
cell) left the repair to engineering: a re-label recorded as a §46.3-route scenario change, or a drift rule
keyed on the ruling cell. **The research** says an oracle is valid for the inputs it judged, is augmented
for new behaviour, and must not be regenerated from the code under test.

They disagree on one point, and the reason is found. The vault's "drift rule keyed on the ruling cell" is
what Sculley's mitigation looks like when it is applied to the LIVE input: it would stop the false RED. It
would not stop the population decay, which nobody had measured (56 of 92 rows gone in 26 days). The decay
is an assumption the code made silently, that a live sample stays a sample. The measurement overturns it.

**The design, adopted on the simulation (section 5):**

* each label set is PINNED: the fault log at a named vault commit, read through the vault's own git, plus
  the ledger cut at the set's newest addendum. L2 scores the shipped reader on every set's own inputs, so
  a label and its text never separate;
* the sets are APPEND-ONLY (`LABEL_SETS`): LS1 is the 2026-10-08 table unchanged, and LS2 is a NEW set
  labelled 2026-11-03 over the 102 rows OPEN at vault a4c5979. No label is edited;
* LS2's labeller was BLIND: a subagent that read the row text and the ledger only, never the reader or the
  gate, under the convention as the module states it in prose. Its labels agree with the shipped reader
  on all 102 (0 asked wrongly, 0 hidden, 0 watch missed). That agreement is the independent evidence
  Jest's regeneration could not give;
* the live log is LISTED and never scored: DRIFTED (a routed cell differs from the newest set that labelled
  the row) and UNLABELLED (no set holds it), each with the shipped reader's class;
* a set whose commit the vault cannot show reads UNMEASURED (exit 2), never GREEN.

**What the mechanism does that the check does not require (R3).** CL-460 asks only that a ruling being
recorded stop reading as a misroute. The mechanism also:

* (a) stops the population decay. L2 scores 92 + 102 rows on every run, where the live leg had 36 left and
  the simulation puts it under 5 by day 90;
* (b) covers shapes the reader gained AFTER the first labelling. CL-313's quote rule had no real-row oracle.
  LS2 holds CL-105's RULED cell, whose quotation of Hussain carries the word "provisional", and a new plant
  (`quote_read_as_claim`, the rule removed) reads RED **only** on LS2;
* (c) turns record drift into a listed, attributable fact instead of a RED;
* (d) refuses to read a missing set as clean.

**What was deliberately NOT changed.** Not the reader (`adaptive_apex/alerts/rulings.py`), and not one of
LS1's labels. L1 was not changed, and neither was any plant's behaviour on L1. The new plant is an
addition. The gate's GREEN condition is unchanged except that a set nobody could read cannot be GREEN.

**The §46.3 record, prediction BEFORE the change.** Predicted verdict on LS1's pinned inputs:
**GREEN, 0 misroutes on 92**, which is the 2026-10-08 record's own verdict and n. Measured after: GREEN,
LS1 n=92 with 0 misroutes, LS2 n=102 with 0 misroutes, 8 of 8 plants RED. The verdict on the judged text
did not move. What moved is that the live log is no longer scored as if it were that text.

## 4. The measurement (station 6)

* **The label commit**: derived from data, `git log` of the vault around 2026-10-08 replayed through the
  gate's real leg (section 1). 599d6ce is pinned.
* **The decay**: derived from data, LS1's 92 rows read at 599d6ce and at a4c5979: 56 closed, 1 cell
  ruled, 3 evidence notes, 353 rows added.
* **LS2, blind**: 102 rows. The convention gives 16 queued, 0 watched and 86 none. The shipped reader
  agrees on all 102. Where the labeller judged that MEANING differs from the convention, it is recorded
  here and never scored:

| Row | Convention | Meaning | What it is |
|---|---|---|---|
| CL-62 | queued | none | addenda 588 and 768 record its clock question as ruled 2026-08-14 (R-TB-3, R-TB-4); the cell still reads YES, so the sitting asks it again, an R2 re-ask. The CL-307 contradiction list cannot see the sentence shape. **Logged as CL-498** |
| CL-341 | queued | none | addendum 852 rules it; already listed by `ledger_contradictions`, so record hygiene is owed (the one writer, `tools/record_ruling.py`) |
| CL-246 | none | watched | addendum 1006 rules only the first step; *"the fake and catch bars set by him after reading it"*. The writer recorded RULED whole. **Logged as CL-500** |
| CL-423 | none | watched | *"a ruling only if the fix is ..."* in a `no` cell. The door TELLS a writer to say a conditional ruling *"without the word"*, and the reader watches a `no` cell's conditional only when its clause says yes. **Logged as CL-499** (CL-423 itself was ruled at 984) |
| CL-463 | none | watched | the labeller's weakest call: the cell's conditional governs how a repair is recorded, not a ruling. Not logged |
| CL-491 | none | watched | "PROVISIONAL pending confirm": the provisionals route (addendum 718) carries it. Not logged |

* **The repaired gate**: `py -3.14 scripts/mc_cl132_sitting_route.py --run-on 2026-11-03`. L1 is clean on
  three seeds, LS1 n=92 and LS2 n=102 with 0 misroutes, 8 of 8 plants RED. The live listing shows nothing
  drifted, and two rows (CL-289, CL-292) unlabelled, because they were not OPEN at a4c5979.

## 5. The simulation

`scripts/mc_cl460_label_drift.py`: 100 worlds on each of seeds 7 and 11 and the run day's ordinal. Each
world evolves vault 599d6ce day by day for 90 days at hazards DERIVED FROM DATA (section 4's 26 days):
close 1-(36/92)^(1/26), rule 1-(23/24)^(1/26) per queued YES row, and note 1-(89/92)^(1/26). A ruling is
written by the real writer (`ruling_record.build_cell`). Three designs run through the shipped reader. No
regression is planted in the green worlds, so any bad read there is a false RED.

| Day | D0 live (as it stood): false RED / n / condition-plant power | D1 fingerprint drift | D3 pinned |
|---|---|---|---|
| 10 | 0.27-0.30 / 64 / 0.76-0.81 | 0.00 / 63 / 0.66-0.73 | 0.00 / 92 / 1.00 |
| 30 | 0.33-0.37 / 31 / 0.55-0.57 | 0.00 / 30 / 0.30-0.34 | 0.00 / 92 / 1.00 |
| 60 | 0.17-0.25 / 11 / 0.29-0.36 | 0.00 / 10 / 0.10-0.12 | 0.00 / 92 / 1.00 |
| 90 | 0.10-0.16 / 4 / 0.14-0.21 | 0.00 / 3 / 0.03-0.05 | 0.00 / 92 / 1.00 |

The pre-registered rule (in the script's docstring) adopted **D3 on all three seeds**. D3 shows zero false
RED and power at least D1's at every day. D0's gap reproduces. D1 fails its own bar (n at least 50 at the
horizon; it keeps 3). **D1 is the vault's drift rule, and the simulation is what refutes it.** It does
stop the false RED, but the population it scores decays, and with it the power to catch the very
regression the leg exists for (the condition plant 1.00 to 0.04).

**One amendment, recorded in the script before the recorded run.** Criterion (iii) first read "D0's false
RED exceeds 0 BY THE HORIZON". A 3-world smoke run showed that a false RED clears once its ruled row
closes (day 90 read 0 while days 40-60 read 0.33). The release gate reads RED on any day that carries one,
so the criterion now reads "on at least one evaluation day". Nothing else changed.

## 6. Before adopting it

* **Hindsight labels.** LS1 is unchanged, with its own section-5 caveats (R-CL132). LS2 was labelled by
  a session that never saw the reader's output and was told not to read the code. The one place it saw
  more than the row text is the ledger, which is the record the convention cites.
* **Small N per cell.** LS2 has no watched row. The live log holds none (the conditional watch reads 0),
  and that absence is itself the CL-423-shape finding. LS1 keeps CL-43 and CL-128 for the watched class,
  pinned, so the watch stays tested.
* **Uncounted trials.** The gate design was revised twice before the record: the git calls moved to the
  estate's scrubbed environment (`git_env`, the CL-358 census), and the test helper's scratch commit
  failed without it. The simulation's criterion (iii) was amended once (section 5).
* **Cost differences.** None. Nothing on the money path reads this gate.
* **A settled ruling re-opened.** None. CL-105's ruling (addendum 718) is read as given, and R2 is
  unchanged.
* **A module duplicated.** `scenario_changes.symbol_sha` pins BUILDER code by hash, which is a different
  object. `mc_cl394_ruled_negation.py` N5 pins its labels to a ledger commit through the repo's git, which
  a release export has no history for. This gate reads the VAULT's git, which every run holds (the live
  vault, or `vault_path.committed_copy`, a full clone). CL-477 (mc_cl313's frozen note set, F118) has the
  same shape and can take the same pattern. It is not this cluster's to fold.
* **The cost the pinning accepts (Sculley's staleness).** A pinned set never sees a shape logged after its
  commit. The listing names every DRIFTED and UNLABELLED row, so the stale population is visible, and a
  new set is an APPEND.

## 7. What is left open

* **E (pre-registered):** over the next 30 days, record how many live rows read DRIFTED or UNLABELLED with
  a class outside LS1 ∪ LS2's shapes. A new set is owed when either list holds a RULED, PROVISIONAL or
  CONDITIONAL row no set labels.
* Three faults found by LS2's blind labelling, logged through the door into this cluster by mechanism:
  CL-498, CL-499 and CL-500. They are this cluster's rows and are folded in their own act, with their own
  research, after CL-460 lands.

**Agreement:** the three legs agree. The measurement shows the live leg had lost 61% of its population and
was reading a correct reader RED. The simulation shows the vault's own drift rule stops the false RED but
loses the leg's power at the same rate as the population. Barr's A-grade survey says an oracle belongs to
the inputs it judged and is augmented by ∆D. They disagree with the B-grade practice (Jest) on one point:
regenerate the oracle, or append an independent one. The reconciliation takes the append, because a
regenerated label would be read off the reader the leg exists to check.
