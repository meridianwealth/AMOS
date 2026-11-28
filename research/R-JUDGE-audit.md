# R-JUDGE — making a wrong JUDGEMENT catchable at the audit, not only a missing artefact

*Research, break tests and simulation, 2026-10-05. Hussain: "how do we make
the gap between the checker audit and the judgement step smaller so the
majority of it gets captured at the audit? … look into problem-solving
approaches, error hunting, relevant studies … an implementation that
conventionally people are not doing … put it into simulation." Proposals
only; nothing built.*

## 1. The gap, and what our record says it is made of

R-DRILL ended on a residual: with every artefact present, a wrong GAP is
still built whenever the judgement is wrong, because an audit can check that
the reasoning was WRITTEN and not that it is RIGHT. Measured on this
session's own record (derived from the ledger, small N, stated):

| Addendum | Wrong judgement | Caught by |
|---|---|---|
| 549 | K05's twin agreed with 2 of 3 owners | the detector disagreed with the twin — a falsified prediction |
| 565 | PBO written ABSENT | a validation run against reach — a known answer |
| 566 | a malformed intake control | the function's own docstring — a known answer |
| 567 | "the gates are shut" from 0/36 power | the MinTRL arithmetic — a falsified claim |
| 561 | I38 read as OPEN when R-24 had resolved it | **the owner's question** |
| 567 | door findings called new; already in the log | **the owner's question** |

**Four of six were caught by something with a KNOWN ANSWER or a FALSIFIABLE
CLAIM; the two the owner caught were MISREADINGS OF THE RECORD** — the answer
settled before the record was read (the medical literature's "premature
closure"). The gap is two problems with two different remedies.

## 2. Sources, graded — across the fields that hunt errors in judgement

| Grade | Source | What it contributes |
|---|---|---|
| A | Graber, Franklin & Gordon, *Diagnostic Error in Internal Medicine*, Arch Intern Med 2005 | premature closure is the commonest cognitive cause of diagnostic error; the remedy family is a forced DIFFERENTIAL |
| A | Mitchell, Russo & Pennington, *Back to the future: temporal perspective in the explanation of events*, J Behav Decision Making 1989 | prospective hindsight — "assume it failed; why?" — raises the reasons people find by ~30%; the basis of the pre-mortem (Klein 2007, B) |
| A | Mellers et al., *Psychological strategies for winning a geopolitical forecasting tournament*, Psych Science 2014; Brier 1950 | judgement held to SCORED predictions improves and becomes measurable; calibration is a property you can audit |
| A | Nosek et al., *The preregistration revolution*, PNAS 2018 | a prediction written before the outcome is the only kind that tests the judgement |
| A | Fagan, *Design and code inspections*, IBM Systems J 1976; Basili et al., *The empirical investigation of perspective-based reading*, Empirical SE 1996 | independent inspection finds most defects; readers given an assigned PERSPECTIVE find more, and different, defects than readers with a generic checklist |
| A | Eick, Loader, Long, Votta & Vander Wiel, *Estimating software fault content before coding*, ICSE 1992; Mills, error seeding (IBM, 1972, B) | SEEDED known faults measure a reviewer's detection rate and estimate what remains undetected (capture–recapture) |
| A (contrary) | Knight & Leveson, *An experimental evaluation of the assumption of independence in multiversion programming*, IEEE TSE 1986 | independently written versions FAIL TOGETHER far more than independence predicts — a second reader is not independent by default |
| A (contrary) | Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet*, ICLR 2024 | without external feedback a model's self-review does not fix its reasoning and can make it worse |
| B (contrary) | Panickssery, Bowman & Feng, *LLM evaluators recognize and favor their own generations*, 2024 (arXiv) | a same-model judge prefers its own outputs — self-preference |
| A | Page, *Continuous inspection schemes*, Biometrika 1954 (CUSUM) | the fastest detector of a shift for a given false-alarm rate — tested in §4 and found NOT to be the bottleneck |
| D | the record in §1; `scripts/mc_judgement_audit.py` (§4) | the split of the problem, and what each remedy buys |

## 3. The proposal, built from the two halves of the problem

**A — for misreadings of the record (premature closure).**
1. **A forced DIFFERENTIAL before the gap is named**: at least two candidate
   gaps, the evidence that would separate them, and a pre-mortem ("assume this
   fix failed in a month — what was wrong?"). Graber (A) on the error; Mitchell
   (A) on the remedy's mechanism; its effect on ERRORS made is pre-registered
   here (E), not known.
2. **A BLIND re-derivation by an assigned perspective**: a second reader is
   handed the EVIDENCE PACK (the finding, the stores, the ledger lines) and not
   the first answer, and names the gap from one assigned perspective — the
   CONSUMER of the value, the STORE that records what happened, the RULING that
   governs it (R4's own steps 4–6 made into reading perspectives; Basili, A). To
   cut Knight–Leveson correlation and self-preference, the second reader runs
   with a different perspective prompt AND, where available, a different model.
   On the top-exposure quarter of rows always; on every row while the canaries
   say the agent has drifted.
3. **A third reader before the owner.** A disagreement goes first to a third
   independent derivation; only a disagreement that survives reaches the
   sitting. (Found by the break test, §4 — without it the second reader floods
   the owner.)

**B — for wrong mechanisms (the record read right, the wrong fix).**
4. **A FALSIFIABLE FIX CONTRACT, written before the fix and scored by the
   checker**: which receipts will go quiet, which must NOT move, the plant's
   flip, and by when. At closure the checker scores it: the right detectors
   quiet and nothing unpredicted moved (fix-blast) = contract kept; otherwise
   the judgement was wrong even if the alarm went away. This turns the agent's
   judgement into a forecast with a Brier-style record (Mellers, A) — the
   audit can check the judgement LATER even though it cannot check it NOW.

**C — measuring the judge itself.**
5. **CANARY ROWS — sealed plants for the agent.** A share of the queue is
   known-answer faults from the benchmark's planters, sealed as the plant
   harness seals its truth; the agent cannot tell them from real rows. Its
   accuracy on them estimates its accuracy on real rows (Eick, A), and a fall
   below a bound DERIVED from its own baseline (baseline − 2 s.e.) switches the
   blind re-derivation on for every row until it recovers.

**What we found no framework doing — stated as that, never as "nobody does":**
scoring an agent's fix as a pre-registered forecast against the system's own
detectors; seeding known-answer tasks into an AGENT'S work queue to measure
its judgement continuously; and turning a fixed routing rule (R4's
consumer/store/ruling steps) into assigned reading perspectives for an
independent re-derivation.

## 4. Simulation — `scripts/mc_judgement_audit.py` (R24; both plants RED)

4,000 rows; misreading and wrong-mechanism errors at 0.10 each (derived from
§1, small N); the agent's error DOUBLES at mid-run (a priori); five seeds.

| policy | share of wrong judgements caught at the audit | stood (shipped, uncaught) | owner items | agent-days | drift noticed after (rows) |
|---|---|---|---|---|---|
| presence only (today) | 0.00 | ~1,180 | 0 | 4,000 | never |
| self-review (contrary arm) | 0.09–0.11 | ~1,100 | 0 | 4,060 | never |
| fix contract only | 0.55 | ~540 | 0 | 4,330 | never |
| blind re-derivation on every row | 0.59 | ~485 | ~245 | 5,550 | never |
| all five, first form | 0.82–0.83 | ~140 | **173–203** | 5,210–5,310 | 12 / never |
| **all five, after the break test (V2)** | **0.71–0.77** | ~185–245 | **6–9** | 4,815–5,000 | **160–351** |
| V2 with a CUSUM canary detector (V3) | 0.68–0.82 | ~140–265 | 3–20 | 4,780–5,300 | 79–786 |

**Break test 1 — the first form flooded the owner.** False disagreements of the
second reader sent ~5% of rows to the sitting; R-GOV2 showed that a long
sitting queue is exactly how a reviewer starts rubber-stamping. The third
reader cut owner items by ~95%.
**Break test 2 — the canary bound was mis-set.** A bound fixed at 0.85 equalled
the agent's baseline accuracy, so the detector flapped before the drift and
inflated the first form's catch rate by leaving the second reader on. The
DERIVED bound noticed the drift on every seed.
**Break test 3 — a faster detector does not help.** CUSUM (V3) did not beat the
window: the bottleneck is canary COUNT — separating a 0.15 error rate from 0.30
at 80% power and 5% false alarms needs ~60 known-answer rows, ~600 rows of
work at a 10% canary share. Faster drift detection is bought with a larger
canary share (capacity), not a cleverer statistic. V3 dropped.
**The contrary arm behaved as its source says:** self-review caught 9–11%.

**Checked before adopting:** no reused holdout (canaries are fresh planted
instances, never reused; the agent is not told which rows are canaries); no
hindsight labels (the contract is written BEFORE the fix); small N per cell
stated (the base rates come from six judgements); uncounted trials — a
canary row is NOT a strategy trial and touches no pool; cost differences —
+20–25% agent-days for V2, stated; settled rulings — none re-opened (HC-39d
untouched: contracts and canaries live in the fix loop's own logs); duplicate
module — the canaries reuse the benchmark's planters and the sealed-plant
harness's sealing; the contract reuses `scripts/fix_blast.py` for "nothing
else moved"; the blind reader reuses the fix loop's queue.

## 5. What it would change in the estate (proposals, ranked)

1. **The fix contract** (highest catch per cost: 0.55 alone at +8% agent-days):
   a new agent verb `contracted` in `scripts/fix_loop.py`, written before
   `proved`; the checker scores it at closure and files
   `HC.fixloop.contract_broken`; a per-agent calibration record.
2. **The differential + pre-mortem section** in the research note, presence-
   checked by the conformance pin (its effect is E — pre-registered by this
   note, to be measured by the contract scores).
3. **Canary rows** from the benchmark's planters into the fix queue at 10%,
   sealed, with the derived bound; `HC.fixloop.canary` reports the agent's
   measured accuracy nightly.
4. **The blind re-derivation with a third-reader tie-break** on the top
   quarter and on drift — a second session with an assigned perspective and,
   where available, a different model. This is the INDEPENDENT VALIDATOR that
   R-GOV2 and CL-94 found missing, in the only form a one-owner estate can
   staff: another reader, made independent by its inputs, perspective and
   model rather than by its employer.
5. **The canary share as the owner's dial**: drift is noticed after ~600 rows of
   work at 10%, ~300 at 20%. A number, Hussain's.

## 6. Agreement

**Agreement:** the three legs agree. The literature (A) says the commonest
judgement error is closing early, that a forced differential and prospective
hindsight find more of it, that judgement held to scored predictions becomes
measurable, that seeded known faults measure a reviewer, and — contrary — that
a same-model self-review and an unmanaged second version share the errors.
The record (D) splits our six wrong judgements exactly along those lines:
four caught by known answers or falsified claims, two misreadings caught only
by the owner. The simulation shows the combination catching three quarters of
wrong judgements at the audit (from none) with owner load near zero once the
third reader is added. **Where they disagree, the finding:** the literature
points to faster detectors (CUSUM) for drift, and the simulation says the
detector was never the limit — the canary COUNT is, so how fast drift is noticed
is a capacity decision for the owner, not a statistical one.

## 7. Dated addition, 2026-10-05 — ratified, and what the build's own break tests changed

Hussain ratified (1)–(4) and left the canary share to research. Two findings
before code:

**The canary share, decided — then the canary DROPPED.** A canary that only
asks for the DIAGNOSIS (class and locus against a sealed answer) costs about a
tenth of a row, not a whole one; at one canary per real row
`mc_judgement_audit.py --canary-cost 0.1 --canary-share 0.5` noticed drift
within 2–43 rows instead of 160–351. Then the canary itself was break-tested:
**a planted fault lives in a COPY of the estate, so an agent with read access
to the live estate finds nothing where the symptom points and can tell a canary
from a real fault** — and a canary built from a past real fault has its answer
in the fault log. Blindness is impossible here; a non-blind canary measures
exam behaviour, not judgement (Hawthorne). By the instruction's own rule —
*drop the fix if it can't be made honest* — it was dropped.

**Its honest replacement (V4): drift from REAL rows.** Concept-drift
monitoring with delayed labels (Gama et al., *A survey on concept drift
adaptation*, ACM Computing Surveys 2014, A): the observed error rate on real
work — a blind reader's disagreement now, a broken contract at closure —
against a bound derived from its own baseline. Five seeds: **77–84% of wrong
judgements caught at the audit, 9–23 owner items in 4,000 rows**, at +28–39%
agent-days. A hindsight label in the first V4 harness (its switch-off rule
read the drift's true date) was found and removed; the results were identical,
so the branch never fired.

**The build's honest limits:** a reader's blindness rests on its using the
evidence pack — a log cannot prove what a session read; the differential's
presence is checked, not its quality; the drift baseline needs 30 observed
judgements (a priori, scaled from the simulation's 300 to this estate's rows
a day) and reads UNMEASURED until then.

**Agreement (the build):** the ratified design and the break tests agree on
three mechanisms and disagree on one — the canary — and the disagreement was
the finding: what measures the judge in this estate is its real work scored
later, not a test it can recognise.
