# R-CL769 — the four-step readiness of a ruling ask, read from its own commits (F197-ASK-FOUR-STEP-UNCHECKED, CL-769)

Session A6, worktree wt-A6, 2026-11-19. Build: `adaptive_apex/governance/ask_readiness.py`, `tools/ask_readiness.py`,
the print in `tools/assignments.py report`, plants `tests/test_cl769_ask_readiness.py`.

## Route (R4)

The claim: *nothing checks that a ruling ask went through the four steps in order before it reaches Hussain.*
The row (vault `05-build/open-items.md`, CL-769) quotes it: *"No tool reads the commit times of each step, whether
every option was broken alone before the first simulation commit, whether step 2 quotes a fetched source, or
whether the results artifact cites the pre-registration hash."*

1. Own cached data: the notes themselves carry the order. Each four-step commit message names its step
   (`efc881b4 "CL-743 four-step redo, STEP 1"`, `b1dec7ef "STEP 4 PRE-REGISTRATION (committed before the script
   is written"`), and each note heads its steps `## Step k`. The order is on the record. Nothing reads it.
2. Docstrings: `tools/r24_conformance.py` (CL-863) reads a note's LEGS and a declared `Four-step: step k of 4`
   marker. It reads text, not commit order, and it says so: *"a note declaring a four-step step 1-3 is admitted"*.
3. Provenance: the method is ruled (2026-11-14, tightened 2026-11-17, 2026-11-18, and 2026-11-19 on R-CL79-1).
4. Consumer: amos-assistant, before presenting. `tools/assignments.py report` is where a hand-off's RULINGS
   and PROVISIONALS reach it on the record.
5. Store: git history.
6. Ledger: the row is logged at Hussain's word, *"log it as a fault that builders arent following proper
   discipline to solve rulings"*.
The defect claim survives step 2: `capability_inventory.py --check ask_readiness` finds no module. `--check four_step` finds
only r24_conformance and per-ask `mc_` gates. `--check pre_registration` finds no module.

## Differential

- **G-a, no reader of the order.** The order is in git, and no tool reads it. *Separating evidence:* CL-758's
  break-test `2d7229bf` (13:18Z) landed after its results `04e61359` (13:15Z), and git shows it in one
  `git log`. A reader would have printed it. The assistant read it by hand and missed it.
- **G-b, the steps are not marked, so no reader is possible.** *Separated by:* 49 of the 329 notes that
  pre-register name every step in a heading (measured below). Recent asks are readable. Older ones are not,
  and that is a separate cost which the fail-closed rule carries.
- **G-c, the discipline itself (builders skip steps).** This is real, but a reader is what makes a skip
  visible before Hussain spends attention on it. The row's scope is the check, not the builders.
Chosen: **G-a**, with G-b handled by failing closed.

## Gap (R3)

**Missing:** a mechanism that reads, from a note's commits, whether steps 1, 2 and 3 each landed in their own
commit before the pre-registration, whether the gate as run was committed alone after the pre-registration and
before the results, whether the results cite the pre-registration, whether step 2 quotes a source and marks
abstract-only reads NOT USED, and whether step 3 states a recommendation.
**Today, in its absence:** the assistant reads commit times by hand, and the row shows that this fails.

**What the mechanism does that the check does not require:** it reads ORDER from git rather than from the
note's own claims, so a note that says *"committed before any code"* is believed only if the graph agrees.
It judges the gate AS RUN (its newest commit by the results), so a gate re-committed for a second
registration is read correctly. It names each failing obligation with its commits. It runs where provisionals
reach the assistant on the record, not only when someone remembers to run it.

## Classification

The fix moves no money, venue order, universe or compliance item. It is no §51 or §46.3 amendment and no
append-only rewrite. It sends nothing outside, and it puts **no new number in a decision path**. A minimum
minutes-between-steps was considered and REJECTED for that reason: the row's 61 s and 1m47s gaps are evidence
of a missing gate commit, and G1 carries that. The verdict refuses nothing, because holding an ask stays the
assistant's act. The engineering readings of the ruled method are self-resolved under addendum 718 as
**R-CL769-1 (PROVISIONAL)**, below.

## Pre-mortem — "this failed in a month: why?"

1. **Gamed.** Steps are committed in the right order but written after the fact (Yamada's "PARKing"). The order
   is right and the substance is staged. *Mitigation:* none in this tool. It reads form, says so, and leaves
   substance to the assistant.
2. **Ignored.** Everything reads NOT READY (the census: 328 of 329), so the verdict becomes noise.
   *Mitigation:* the census is dominated by notes written before the step headings. Recent four-step notes
   fail on 1 to 3 named obligations each, every one an act the builder can fix (cite the sha, commit the gate
   alone). An ask from today should pass.
3. **Brittle reader.** A heading form not foreseen is classed wrongly. This was seen in measurement twice and
   fixed (below). *Mitigation:* fail closed, with the heading form named in the finding.
4. **Wrong tree.** The assistant's tree has not received a session's commits, so the note reads "no committed
   history". *Mitigation:* the finding says so. Run it after landing.

## Research, graded (source grades: A peer-reviewed and replicated · B practitioner, seller named · C anecdote · E pre-register)

Fetched by a research leg on 2026-11-19. Where a reading was abstract-only, the row says so. A source used
only at abstract depth is marked NOT USED for any claim beyond its abstract.

| Grade | Source | Depth | Quote | Bears on |
|---|---|---|---|---|
| A | (peer-reviewed; replication not checked) Claesen, Gomes, Tuerlinckx & Vanpaemel, "Comparing dream to reality", *R. Soc. Open Sci.* 8:211037 (2021) | full text (Europe PMC XML) | *"Two out of 27 preregistered studies contained no deviations from the preregistration plan."* and §4.1: *"Vague preregistration plans allow for too much wiggle room and do not contribute to transparency."* | Unchecked adherence fails even among volunteers. A vague plan is not checkable, which supports failing closed on unreadable steps |
| A | (peer-reviewed; replication not checked) Goldacre et al., "COMPare", *Trials* 20:118 (2019) | full text (first 100k of 128k chars) | *"365 novel outcomes were reported without declaration in total, a mean of 5.4 per trial."* | Results that do not tie back to their registration drift silently. Supports C1, the results citing the registration. It audits content against the registry, not order |
| A | (peer-reviewed position paper, no measurement) Nosek, Ebersole, DeHaven & Mellor, "The preregistration revolution", *PNAS* 115:2600 (2018) | ABSTRACT ONLY, NOT USED beyond the abstract | *"define the research questions and analysis plan before observing the research outcomes"* | The plan precedes the outcome. Supports O4 and G1's "after the pre-registration, before the results" |
| C | (opinion, no measurement; **argues the other way**) Yamada, "How to crack pre-registration", *Front. Psychol.* 9:1831 (2018) | full text | *"the time stamps of uploaded data files can easily be forged or tampered with in various ways"* | An order check can be satisfied by a staged sequence. Pre-mortem 1. Git's graph is harder to forge than a file time, but a builder can still commit steps written after the fact |
| A | (peer-reviewed critical review; **argues the other way**) Rubin, "Does preregistration improve the credibility of research findings?", *TQMP* 16:376 (2020) | ABSTRACT ONLY, NOT USED beyond the abstract | *"preregistration's historical transparency does not facilitate judgments about the credibility of research findings"* | Order is not credibility. The tool's LIMITS say it reads form, never substance |
| A | (a pair; the second **argues the other way**) Haynes et al., *NEJM* 360:491 (2009); Urbach et al., *NEJM* 370:1029 (2014) | ABSTRACT ONLY, NOT USED beyond the abstracts | Urbach: implementation *"was not associated with significant reductions in operative mortality or complications."* | A checklist that works in a study can show no effect when mandated. This is why the verdict is printed beside the receipt, for the assistant's reading, and refuses nothing |
| E | none found: how often an internal research note's step order is staged after the fact | — | — | Worth pre-registering once the verdicts accumulate: the share of READY asks later sent back on substance |

Szollosi et al. 2020 (*TiCS*) was CITED, NOT READ. The full text was unreachable, and it is not used.

## Reconciliation (code · vault · research)

- **Code** (what runs): `r24_conformance` reads a note's legs and a declared step marker. `fold_claim.py` checks
  that a ruling exists. Nothing reads step order.
- **Vault** (what was ruled): strict order, each step its own commit, sources from full text or marked NOT
  USED, the recommendation in step 3, the gate committed ALONE after the pre-registration and before any scored
  run, and results citing the pre-registration. The row adds *"results artifact cites the pre-registration
  hash"*.
- **Research:** registration before outcomes (Nosek) and results traceable to the registration (COMPare) are
  what adherence audits measure. The literature's own audits (Claesen, COMPare) are done by hand, on content.
  None reads order mechanically. The sources arguing the other way say an order check confers no credibility
  and can be gamed.
- **Where they disagree, and why:** the vault rules order. The research says order is necessary and not
  sufficient. The reconciled build reads order, states that it does not read substance, and leaves substance to
  the assistant. A second disagreement is between **code** and **practice**. The assistant ACCEPTED asks this
  reader marks NOT READY: the CL-743 redo cites its gate pin, not its pre-registration, and its last gate
  commit carries results. CL-762 cites the gate commit `9a147b8f`, not `85981ce2`. Cause: the gate-alone rule
  is dated 2026-11-19, after several of those asks, and "cite the pre-registration" was read loosely by hand.
  This is a **stale reading, not a wrong rule**, and is surfaced as R-CL769-1.

## Own measurement (derived from data: this tree's git history at f8d54510)

Every `research/R-*.md` whose text mentions a pre-registration: **329 notes**.
`scratchpad census.py` runs `ask_readiness.check` on each.
- **READY: 1**, `research/R-F14-lookahead-latency.md` (A11, four steps complete, pre-registration e8fe8ef3,
  results c46a07b5).
- **NOT READY: 328.** Findings by obligation, as counts of notes: UNREADABLE 280 (no step or results heading;
  mostly pre-method notes), G1 46, O1 37, C1 34, O3 17, O4 2, Q1 2, O2 1, Q2 1.
- **The labelled send-backs the row records, all NOT READY (6 of 6):**
  - CL-758: the newest round's gate landed in its results commit.
  - CL-729: step 1 landed between the pre-registration and the results (O4), and the results cite no
    pre-registration.
  - CL-743 (A4's first note): steps unreadable, and the gate was committed with its pre-registration.
  - F12 station: unreadable steps, and the gate in the results commit.
  - CL-697: no readable results.
  - R-CL79-1: the gate landed in the results commit `00771e76`, the reason the assistant gave for the send-back.
- **The reader's own defects found while measuring, and fixed before the plants:**
  - (1) A heading that mentions "step 1" mid-text (*"What the full texts change against step 1"*) was classed
    as step 1. The fix: the step must lead the heading.
  - (2) A results heading naming its pre-registration (*"RESULTS ... against the pre-registration at 7dc858f4"*)
    was classed as a pre-registration. The fix: the first word decides.
  - (3) A prose line explaining "abstract-only" was read as a source. The fix: only table rows and list items.
  - (4) A pre-registration citing an older gate as context (F168 names CL-683's) made that gate the one under
    test. The fix: the gate is the one both the pre-registration and the results name.
  - (5) The healthy twin found a sha cited in the results HEADING unread. The fix: the heading is read.

## Simulation leg

**No figure, threshold or policy in a decision path moves**, so no `mc_` gate is owed (drill step 13). The
verdict is advisory and adds no number. The leg that stands in for it is the plant set, which replays the
row's own labelled cases. In `tests/test_cl769_ask_readiness.py`:
- 9 RED plants, one per send-back shape: break after the run (CL-758), steps in one commit (CL-697), results not
  citing the pre-registration (CL-743), gate in the pre-registration commit (CL-762), gate with its results
  (R-CL79-1), gate not alone, abstract-only unmarked, no recommendation, late option after the recommendation;
  plus unreadable steps.
- One GREEN twin on the same path, run in order.
- 6 heading-class cases, the report wiring, and the citation reader.
On HEAD f8d54510 the module does not exist, so all 19 fail at import. After the build: 19 collected, 19 passed.
The real-history measurement above is the out-of-sample leg: 6 of 6 labelled send-backs read NOT READY, and the one note
known complete reads READY.
*Scenarios the research covered that this misses:* staged-after-the-fact steps (Yamada) and content
mismatch with the registration (COMPare's outcome switching). Both are substance, outside a form reader, and
stated in the module's LIMITS.

## Break-test before adopting (the seven items)

- **Reused holdout:** the labelled cases were read to write the reader, and five reader defects were fixed on
  them. The independent check is the 329-note census, run after, and its one READY is a note written by another
  session that was never read while building.
- **Hindsight labels:** the send-back labels come from the row (logged 2026-11-17), not chosen by this build.
- **Small N per cell:** 6 labelled send-backs and 1 known-complete note. Stated, not generalised. Precision on
  future asks is the E row.
- **Uncounted trials:** the reader was run 5 times on the 12-note set while fixing defects 1 to 4, and twice on
  the census. All counted here.
- **Cost differences:** none. No trading figure.
- **A settled ruling it re-opens:** none. Every obligation cites a ruled form. Strictness about the readings is
  R-CL769-1.
- **An existing module it duplicates:** `r24_conformance` reads legs, and a step marker the note DECLARES. This
  reads order from git. It does not import or replace r24. Both are run on different questions.

## Triangulation

**Agreement:** the code (no order reader), the vault (strict order, ruled) and the research (registration before
outcome, results traceable to it) agree that the gap is real and that order is checkable. They DISAGREE on
sufficiency: research says order is not credibility, and the assistant's practice accepted asks the strict
reading refuses. The build takes the vault's order, states the research's limit, and surfaces the practice gap
as R-CL769-1 rather than resolving it.

## R-CL769-1 (PROVISIONAL, self-resolved under addendum 718; for Hussain's confirm via amos-assistant)

Three readings of the ruled method that the reader makes strictly:
- (a) a step whose heading does not name it is UNREADABLE and NOT READY;
- (b) results must cite the pre-registration's own commit; a gate or pin commit is not enough;
- (c) the gate as run must sit in a commit of gate scripts alone.
**Recommendation: keep all three strict.** Each costs a builder one rename, one citation or one separate commit.
The alternative costs Hussain a decision on an ask the reader could not vouch for. **Break-test:** under (b)
and (c), the accepted CL-743 and CL-762 asks would have been held for one more commit each. Neither recommendation would
have changed. Nothing is refused either way, because the verdict is printed.

## Contract

Goes quiet: an ask presented while its note reads NOT READY, once the assistant reads the printed verdict.
Must not move: `tools/assignments.py report`'s recording (the verdict prints after REPORT RECORDED, and refuses
nothing), and r24_conformance. By 2026-11-26.

## R-CL769-1, Step 1 — each strict reading relaxed alone, broken on our stores

*Session A6, worktree wt-A6, 2026-12-10. The four steps for R-CL769-1 run here, after its build: the close of
F197 came back NOT_CLOSED on check A (F272 / CL-1043), because this note carried the reading without them.
Nothing above this heading is edited.*

**The question.** The reader (`adaptive_apex/governance/ask_readiness.py`) applies three strict readings of the
ruled four-step method. Is each kept strict, or relaxed?
- **(a)** A step whose heading does not name it is UNREADABLE, and an unreadable note is NOT READY.
  - Option **A1** keeps this (today).
  - Option **A2** drops it: an unread step is not a finding.
- **(b)** The results cite the pre-registration's OWN commit (C1).
  - Option **B1** keeps this (today).
  - Option **B2** drops C1.
- **(c)** The gate as run sits in a commit of gate scripts alone (G1 "also carries").
  - Option **C1** keeps this (today).
  - Option **C2** also lets the note through in the gate's commit.
  - Option **C3** lets anything through.

**Measured on this tree** (derived from data: git history at a9841c39, read-only, by the shipped reader
`ask_readiness.check`). The script is `research/measure_cl769_1.py`; its output is kept whole in
`research/data/R-CL769-1/step1_asks.json` (default population) and `research/data/R-CL769-1/step1_wide.json`
(`--wide`). Each relaxation is a FILTER on the shipped verdict's findings, so the strict reader is
never edited. A "flip" is a note that is NOT READY strictly and READY with that one class of finding dropped.

| population | notes | READY strictly | (a) hits / flips | (b) hits / flips | (c) hits / flips |
|---|---|---|---|---|---|
| asks: notes the ledger cites on a RULINGS line carrying PROVISIONAL | 10 | 6 | 4 / **4** | 0 / 0 | 0 / 0 |
| wide: every research note whose text carries a step heading | 290 | 107 | 72 / 0 | 50 / 1 | 21 / 0 |

**A2, broken.** In the asks population, A2 reads 4 of the 10 sent provisionals READY:
- `R-F46-register-shape.md`;
- `R-F58-live-stores-build.md`;
- `R-F200-multi-writer-append.md`;
- this note.

Not one of the four carries a heading that opens any step. A2 makes a note with NO four steps pass: an empty pass,
and the exact state of the ask this cluster was built for. In the wide population, every one of the 72 unread
headings comes with another finding, so A2 changes no verdict there. Its only effect is on the notes that carry
nothing.

**B2, broken?** C1 fires on 50 notes, and 49 carry other findings. The one flip,
`R-F53-CL825-CL828-rule-a-reader-and-gate.md`, is not a citation gap. Its results (8ba53c0d) cite bc67dec3, the
commit of section 7, *"Step 4d — re-registration of D1 as D1′"*. The reader does not class "re-registration" as
a pre-registration (`_PREREG` is `pre-?regist`), so it lists only 41b73e18. **B1 costs no measured false NOT READY;
the one flip is a vocabulary miss of the classifier (recorded below), not of (b).** B2 would remove the only link
from the results to the plan they claim to test.

**C3, broken.** Of the 21 gate commits carrying other files:
- **7 carried code or tests** (`adaptive_apex/` or `tests/`, or the ledger). Among them:
  - `R-CL1069` landed `adaptive_apex/governance/addendum_number.py` with its gate;
  - `R-CL762` landed `adaptive_apex/research/delay_sweep.py`, the module the gate evaluates;
  - `R-CL742` landed `adaptive_apex/health/disk_watch.py`.
  In each, the thing under test changed in the same act that fixed the gate.
- **2 carried artifacts** (`R-CL743-four-step-redo`, `R-F199`): a record in the gate's own commit means the gate
  ran before it was committed.

C3 admits all nine.

**C2, broken?** 12 of the 21 carried only the note (sometimes with a `research/measure_*.py`). A note edit in the
gate's commit can amend the pre-registration after the gate was written, and nothing else in the reader dates a
body edit. C2 admits that silently. The cost of C1 is one more commit each, and none of the 21 flips under C2 or
C3 alone: each carries another finding.

**Also found, recorded and not fixed here:** the reader does not read "re-registration" (or "Step 4d —
re-registration") as a pre-registration, so a RULED re-registration's results read C1-NOT-READY
(`R-F53-CL825-CL828-rule-a-reader-and-gate.md`, sections 7 and 8). This is a false NOT READY. It is to be logged
through the door, not built under this reading.

**Agreement:** each relaxation breaks on the record. A2 passes four stepless asks, B2 cuts the results' link to
their plan, and C3 admits the code under test changing with its gate. C2 survives step 1 with a cost: a
pre-registration amended in the gate's commit goes unread. Each strict reading costs, measured, no verdict that
another finding does not already hold.

## R-CL769-1, Step 2 — graded sources, full text, at each break

*A research leg (2026-12-10) fetched and read each source below. Every quote except Saltzer & Schroeder's was
re-checked by this session, word for word, against the downloaded full text (pypdf extraction, whitespace and
hyphenation normalised). Saltzer & Schroeder's was read from the HTML in fragments of at most 125 characters and
rejoined. It is marked so, and it is the one quote not re-checked.*

**No source speaks to a commit hash (b) or a gate-only commit (c) as such.** Every mapping below to (a), (b) or
(c) is this note's inference, not the source's claim.

| Grade | Source | Depth | Bears on |
|---|---|---|---|
| A (peer-reviewed design principle; not a measurement) | Saltzer & Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), 1975, https://www.cs.virginia.edu/~evans/cs551/saltzer/ | full text, first 100,000 of 206,437 characters, §I.A.3 read | (a), for strict |
| A (peer-reviewed perspective; its own evidence is thin, see below) | Nosek, Ebersole, DeHaven, Mellor, *The preregistration revolution*, PNAS 115(11):2600-2606, 2018, doi:10.1073/pnas.1708274114 (read at https://errorstatistics.com/wp-content/uploads/2017/07/nosek-et-al-preregistration-revolution.pdf, the 2017 manuscript) | full text | (b), (c): for strict, and one passage toward relaxing |
| A (peer-reviewed argument, not empirical) | Rubin, *Preregistration does not improve the transparent evaluation of severity in Popper's philosophy of science or when deviations are allowed*, Synthese 206, art. 111, 2025, arXiv:2408.12347 | full text, v8 | **against** preregistration's value; within its frame, for strict over relaxed |
| A (peer-reviewed opinion, not empirical) | Szollosi, Kellen, Navarro, Shiffrin, van Rooij, Van Zandt, Donkin, *Is preregistration worthwhile?*, Trends Cogn. Sci. 24(2):94-95, 2020, https://psyarxiv.com/x36pz | full text, preprint | **against** preregistration's value |
| B (Google measuring its own tools; nothing sold in the paper, figures from internal surveys) | Sadowski, Aftandilian, Eagle, Miller-Cushon, Jaspan, *Lessons from Building Static Analysis Tools at Google*, CACM 61(4):58-66, 2018, doi:10.1145/3188720 | full text | (a): **against** a blocking check that is noisy |
| — | Simmons, Nelson, Simonsohn, *False-positive psychology*, Psychol. Sci. 22(11), 2011, doi:10.1177/0956797611417632 | NOT READ (refused by SAGE and SSRN); NOT USED | — |

**At A2's break (an unread step passes).**
- Saltzer & Schroeder, rejoined from fragments: *"A design or implementation mistake in a mechanism that gives
  explicit permission tends to fail by refusing permission, a safe situation, since it will be quickly
  detected."* A1 is that mechanism. The reader grants READY only on what it can read, and its mistakes (step 1's
  vocabulary miss) show up as a NOT READY someone sees.
- **Arguing the other way**, Sadowski et al.: *"If a tool wastes developer time with false positives and
  low-priority issues, developers will lose faith and ignore results."* For a check that stops work they require
  *"no effective false positives (the analysis should never stop the build for correct code)"*. A1's unread
  heading is an effective false positive when the steps were in fact run. Two facts scope this:
  - The verdict here refuses nothing: it is printed, and the close's check A reads it.
  - Step 1 measured the effective false positives: of the 72 unread headings, none decides a verdict alone.
  - The cure, a rename that keeps its landing (CL-922), costs one commit.

**At B2's break (results need not cite the pre-registration's commit).**
- Nosek et al.: *"The registry preserves the preregistration and makes it discoverable."* In this estate the
  registry is git, and the results' citation of the pre-registration's commit is what makes the plan they
  test discoverable from the results. *(Wording repaired in the step 3 commit, 2026-12-10; the sentence as
  first committed in 1e364c11 was garbled. The meaning is unchanged.)*
- Rubin: *"preregistration involves the time-stamped documentation of a study's planned hypotheses, methods, and
  analyses."* The commit is the time stamp, and an uncited time stamp is not a link.

**At C3's and C2's breaks (the gate may share its commit).**
- Nosek et al.: *"In prediction, the problem of forking paths is avoided because the analytic pipeline is
  specified prior to observing the data."* A gate committed with the module it evaluates (step 1's seven)
  specifies a pipeline whose object moved in the same act.
- Rubin, **in favour of strict over relaxed**: *"if preregistration is only a plan, and not a prison, then it will
  not improve the transparent evaluation of Mayoian severity beyond that of non-preregistered research because
  potential deviations from that plan inflate the 'actual' Type I error rate by an unknown extent."* A
  pre-registration amended silently in the gate's commit (C2's break) is a deviation the reader cannot see.
- **Toward relaxing**, Nosek et al.: *"If the outcomes have not yet been observed, Jolene can document the
  changes to her preregistration without undermining diagnosticity."* A change before the outcomes is
  legitimate when it is DOCUMENTED. Here that is a re-registration in its own commit (R-F53's section 7), which
  the strict reading admits. A change folded silently into the gate's commit is not documented.

**Arguing the other way on the method as a whole.**
- Szollosi et al.: *"Preregistration is not diagnostic of, nor does it necessitate, good science."* The reader
  agrees and says so in its LIMITS: it reads form and order, never substance.
- Szollosi et al.'s own scope: *"we do not discuss the role that preregistration plays in increasing the
  transparency of studies and methods in depth."* Readings (b) and (c) are transparency and fixity mechanisms,
  so most of that argument does not reach them.
- Nosek et al. on their own evidence: *"there is not yet sufficient experimental evidence establishing its
  superiority for reproducibility."* So the four-step method rests on Hussain's ruling, not on a measured effect.
  This note does not re-open the method; it only reads it.

**Agreement:** the sources and step 1 agree on (b) and on (c)'s C3. They DISAGREE in part on (a): Sadowski's bar
for a blocking check is zero effective false positives. Step 1 measured that bar as met in effect (no verdict is
decided by an unread heading alone), but not met in form: the vocabulary miss is a real false NOT READY. On C2,
Nosek's "document the changes" supports allowing a documented change, not an undocumented one in the gate's
commit.

## R-CL769-1, Step 3 — the options refined, and the recommendation

**Refinements tried, each against its step-1 break.**
- **A1 refined.** Keep the fail-closed reading, and keep its cure, a rename in place in a commit of headings only
  (CL-922). This answers Sadowski's objection by making the false NOT READY cheap and always curable, not by
  passing what was not read.
  - Step 1's one real false NOT READY is the classifier's vocabulary: "re-registration" is not read as a
    pre-registration. That is a fault in the WORDS the reader knows, not in (a). It goes through the door as its
    own row, and it is not built under this reading.
- **B1, unrefined.** No measured cost. B2's only flip was that same vocabulary miss.
- **C1 against C2'.** C2' would be "the note may share the gate's commit if its pre-registration section is
  byte-identical before and after". That would admit 12 of step 1's 21 cases. But none of the 12 is decided by
  (c) alone, and C2' would add a byte comparison of sections to the reader to save one commit per note. Nosek's
  "document the changes" is already met by a re-registration in its own commit. **C2' is not taken: it buys
  nothing measured and adds a reader branch.**

**Recommendation: keep all three strict (A1, B1, C1)**, as R-CL769-1 stated on 2026-11-19, now on the evidence
of steps 1 and 2:
- **A1:** A2 passes four stepless asks on the record (step 1). Saltzer & Schroeder's fail-safe default holds, and
  Sadowski's bar is met in effect: no verdict is decided by an unread heading alone, and the cure costs one commit.
- **B1:** B2 cuts the results' link to the plan they test, and costs nothing measured.
- **C1:** C3 admits seven gate commits that changed the code under test. C2 admits a silent amendment, and C1's
  cost is one commit.

Also recommended (a door row, not this ruling): the reader learns "re-registration" as a pre-registration word,
with a plant from R-F53's section 7.

**What the recommendation does that the check does not require.** The close's check A asks only that this note
read READY. The recommendation also states what each strict reading costs, measured on 290 notes, so a later
relaxation has a number to beat.

**Break-test, to pre-register in step 4:**
- each relaxed option, applied to a planted history through the shipped `judge`, passes the fault it exists to
  stop;
- each strict option holds the plant, and passes the healthy twin;
- the census, re-run at a pinned commit, reproduces step 1's counts.

## R-CL769-1, Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be `scripts/mc_cl769_1_readings.py`, committed alone
after this section, compiled and never run before that commit. It imports the shipped reader
(`adaptive_apex/governance/ask_readiness.py`, unchanged) and `research/measure_cl769_1.py`'s relaxations
(`RELAX`) and population rule, as committed in 8cf56a20. It prints to stdout only, and its output is kept whole in
`research/data/R-CL769-1/gate_run.txt`. Its R24 literal carries seed 769, fixed, declared and unused: nothing is
sampled. The pre-registration declares no deciding input, and the gate writes no record under `artifacts/`.

**Simulation leg:** scripts/mc_cl769_1_readings.py

**Leg P, the plants.** Synthetic note histories go through the shipped `judge`, with dates of 2026-11-01 so that
no dated obligation (R1, V1, F2) is in play. The HEALTHY twin H has six commits:
- Step 1;
- Step 2, with a verbatim quote;
- Step 3, stating a recommendation;
- a Step 4 pre-registration naming `scripts/mc_plant.py`;
- the gate, alone;
- Step 4 results citing the pre-registration's commit.

The RED plants are each one change to H:
- **PA**, stepless: the note's headings are Route, Gap and Contract, and nothing opens a step (the four asks of
  step 1);
- **PB**: the results cite the gate's commit, not the pre-registration's;
- **PC**: the gate's commit also carries `adaptive_apex/research/plant_module.py`, the module under test;
- **PC2**: the gate's commit also carries the note, with the pre-registration's body amended.

**Leg C, the census.** Step 1's measurement re-run at the pinned commit **a9841c39** (the tree step 1 measured),
reading the ledger and the notes at that commit through git, never the disk.

**Criteria, fixed now.** GREEN iff all of these hold:
- **P0.** H reads READY under the strict reader.
- **P1.** PA reads NOT READY strictly, and READY with `a_len`'s findings dropped (the A2 break).
- **P2.** PB reads NOT READY strictly, and READY with `b_len`'s dropped (the B2 break).
- **P3.** PC reads NOT READY strictly, and READY with `c_len`'s dropped (the C3 break).
- **P4.** PC2 reads NOT READY strictly, and READY with `c_len`'s dropped (the C2 break: a relaxation that lets
  the note through admits a silent amendment).
- **C1.** The asks population is 10 notes, 6 READY. The `a_len` flips are exactly `R-F46-register-shape.md`,
  `R-F58-live-stores-build.md`, `R-F200-multi-writer-append.md` and `R-CL769-ask-readiness.md`. There are no
  `b_len` or `c_len` flips.
- **C2.** The wide population is 290 notes, 107 READY, with hits 72 / 50 / 21. The flips are 0 for `a_len`,
  exactly `R-F53-CL825-CL828-rule-a-reader-and-gate.md` for `b_len`, and 0 for `c_len`.
- **C3.** Of the 21 `c_len` hits, exactly 7 carry a path under `adaptive_apex/` or `tests/`, or the ledger.

One run, no re-runs, no amendments. On any miss the recommendation is NOT adopted as evidenced. R-CL769-1 is then
reported RED to amos-assistant, with the miss named.

## R-CL769-1, Step 4 — results, against the pre-registration at b018709c

The gate is `scripts/mc_cl769_1_readings.py` (b3e2eec7). It was committed alone after the pre-registration
(b018709c), compiled and never run before that commit. It was then run once, and its output is kept verbatim in
`research/data/R-CL769-1/gate_run.txt`. **GREEN.**

| criterion | result |
|---|---|
| P0 | True: the healthy twin H reads READY under the strict reader, with no finding |
| P1 | True: the stepless plant PA reads NOT READY (UNREADABLE), and READY once UNREADABLE is dropped |
| P2 | True: PB, whose results cite the gate's commit, reads NOT READY (C1), and READY once C1 is dropped |
| P3 | True: PC, whose gate commit carries the module under test, reads NOT READY (G1), and READY once "also carries" is dropped |
| P4 | True: PC2, whose gate commit carries the note with an amended pre-registration, reads NOT READY (G1), and READY once "also carries" is dropped |
| C1 | True: asks 10, READY 6; the `a_len` flips are exactly the four stepless asks; no `b_len` or `c_len` flip |
| C2 | True: wide 290, READY 107, hits 72 / 50 / 21; the flips are 0, R-F53-CL825-CL828 alone, and 0 |
| C3 | True: 7 of the 21 `c_len` hits carry code, tests or the ledger |

Nothing was re-run or amended. **The recommendation of step 3 stands, evidenced: keep (a), (b) and (c) strict.**
R-CL769-1 stays PROVISIONAL until Hussain confirms it through amos-assistant. Overturn means relaxing a reading,
and each relaxation is one filter of a finding class in `ask_readiness.judge`.

The vocabulary miss ("re-registration") is drafted through the door, as a dry run that conforms. The draft is at
`C:/dev/AdaptiveApex/_drafts/A6_fault_reregistration_unread.json`, cluster F249, K05. It is handed to
amos-assistant to log; it is not built here.

**Agreement:** step 1's census, the sources and the gate agree.
- Each relaxation passes exactly the fault it exists to stop.
- No strict reading decides a verdict alone on the record, except the one vocabulary miss.
- The sources' objection (Sadowski: effective false positives) is met by a cheap cure, not by passing what was
  not read.

They DISAGREE on one point only: the vocabulary miss is a real false NOT READY. It is named as a fault, not
explained away.
