# R-F53-CL825/CL828 — Rule A's reader blocks MET on any in-wait proposal; the F53 gate is red on every world

Session A8, worktree wt-A8, 2026-12-02. F53-MILESTONE-UNSCORED, rows CL-825 and CL-828,
dispatched from batch B-2026-12-02 ("RESEARCH ONLY to station 3 (ruling-blocked)"). Under
Hussain's 2026-12-01 direction (relayed by amos-assistant: a ruling never parks a build), CL-825
runs the four steps and its recommendation is built PROVISIONAL; CL-828 carries no ruling.

Predecessor notes, read before this one and not repeated: `research/R-CL733-1-defer-four-step.md`
(A4; S4 ruled 0ba0a135; its section 5 names the CL-825 candidate, *"apply the tipping point to
EVERY unresolved due proposal ... It re-reads Rule A's ruled clause ... it has NOT been
break-tested"*), and `research/R-F53-cl740-745-746-747.md` (A10; Rule A built, the three §42
instruments built).

**Four-step: step 2 of 4**


## 1. Step 1 — the claims routed, our stores measured, and every option broken alone

### Route (R4)

**CL-825, the claim with its file and quote.** `adaptive_apex/health/milestone_score.py`
`rule_a_class`: `if waiting: return {"state": UNMEASURED, "reason": "AWAITING_HORIZON", ...}`,
reached whenever ANY due proposal is unresolved and inside its S4 bound. Step 2 (its own
docstring) states the clause as ruled: *"every proposal past its horizon resolved"*, and the S4
stated limit *"under a steady flow at a 10% stop rate this reads UNMEASURED in about 78% of fair
worlds"*. Step 3 (provenance and scope): that limit was measured on SIMULATED worlds (weekly
raises, q 0.50); it says nothing of our cadence. Step 5 (the store that records what happened)
answered, below. The claim SURVIVES the routing, in a narrower form than the row states.

**CL-828, the claim with its file and quote.** `scripts/mc_f53_milestone_score.py` `judge`
prints *"RED: real scorer agrees with the oracle on every world (400 disagreements); 5 of 5 plants
RED"*. Step 2: the gate's own docstring says *"no planted estate can make measures 1, 5 and 6 MET
while their instrument does not exist"* — a statement made true by CL-746 (7c20d02f) building those
instruments. That is R4 clause (a): two owners of one reading (the scorer and the gate's oracle)
disagree, and the disagreement IS the finding: the oracle is the stale owner, a **stale document**
in addendum 411's three causes.

### Own measurement (measured on this tree's code and the LIVE stores, read-only, 2026-12-02)

**CL-828, the disagreements by measure** (scratchpad replay of the gate's own `plant` and
`oracle`, seed 20261008, 200 worlds, at HEAD d955ce73):

| measure | oracle | real scorer | worlds |
|---|---|---|---|
| 1 value proposition | UNMEASURED NO_INSTRUMENT | UNMEASURED AWAITING_HORIZON | 200 |
| 5 reliance | UNMEASURED NO_INSTRUMENT | UNMEASURED AWAITING_HORIZON | 200 |
| 6 continuation | UNMEASURED NO_INSTRUMENT | UNMEASURED AWAITING_HORIZON | 200 |
| 7 adaptation, m7 "scored", both generators | MET | UNMEASURED NO_OCCASION | 29 |
| 7 adaptation, m7 "raised", both generators | UNMEASURED AWAITING_HORIZON | UNMEASURED NO_OCCASION | 20 |

This reproduces A4's dated note on the vault row exactly (measures 1, 5, 6 on 200 of 200; measure
7 on 49 of 200). Measure 7's worlds still plant the STRUCK reader's shape (`campaign` rows with
`skill.n_scored`), which Rule A (84c4265d) no longer reads: it reads `raised`/`resolved` rows and
scores each proposal's own claim. No real scorer defect is shown: every disagreement is a world or
oracle that predates the reader.

A further fact for the build: `read_reliance` takes his decisions from
`earned_authority.decisions_from_vault()`, which reads the LIVE vault, not the planted root. A
planted world cannot fix measure 5's input, so the gate can only exercise measure 5 through its
activation clause (no S1-1 window → AWAITING_HORIZON), and must say so.

**CL-825, the live proposal records** (`data/loop_state/bg_regime_proposals.jsonl`,
`data/loop_state/bg_proposals.jsonl` in the live tree; `data/health/milestone_scores.jsonl`, the
nightly's own readings):

- **Universe class:** a steady flow, exactly the row's case. Raised weekly since 2026-11-11 (5
  raised in all, 70 sweep days 2026-09-19..2026-12-02, gaps 1 day x64, 2 days x5). Horizon 7 days,
  no `horizon_bars` (never bounded, fail closed). Every one of the 4 resolved rows resolved ON its
  horizon day (lateness 0). All 4 resolved `UNRESOLVABLE` (never applied), so none counts.
- **Regime class:** 4 raised, all on 2026-10-09, horizons 2026-12-11 (63 bars) and 2027-02-12
  (126 bars). None due yet; 0 resolved.
- **A daily replay after the fact** (`rule_a_class` at each date 2026-10-01..2026-12-02 on today's
  stores): 0 of 63 dates read AWAITING_HORIZON in either class.
- **The nightly as it actually read** (16 rows since Rule A shipped, 2026-11-17..2026-12-02):
  measure 7 read **AWAITING_HORIZON on 3 of 16 nights — 2026-11-18, 11-25 and 12-02**, BELOW_FLOOR
  on the other 13. Each of the three names one universe proposal due THAT day
  (AP-2026-11-11-..., AP-2026-11-18-..., AP-2026-11-25-...). The nightly scored before the day's
  sweep resolved it.

So on our stores the block is real but is not A4's simulated 79%: it is **one night per weekly
proposal (3/16 ≈ 19%)**, caused by the nightly reading before the sweep on the horizon day, and
**every blocking proposal was an unapplied universe proposal whose claim could not count whatever
its outcome**. It has never withheld a MET, because no class has ever reached the floor
(BELOW_FLOOR on every other night); A10's note already records why the universe class cannot
(*"if_applied UNRESOLVABLE"*, section on Rule A), so that is not a new defect (R2).

### Differential

- **G1 (the row's reading):** the reader's any-open-blocks clause is the gap: a fair loop under
  steady raising rarely reads MET. Evidence for: the nightly's three AWAITING nights; A4's sim.
- **G2 (an ordering defect, not a rule defect):** the nightly reads before the sweep that resolves
  that day's horizon; with the order reversed, lateness would be 0 and the clause would never bite
  on our stores. Evidence for: resolved run_on == horizon day on 4 of 4. Evidence against G2 as the
  whole gap: A4's worlds include genuinely late sweeps (p_late 0.1..0.3) and in-bound stopped
  series, which no ordering removes; the regime class has 63- and 126-bar windows, where a slow
  vendor makes lateness real.
- **G3 (a counting defect):** a due proposal whose claim cannot count whatever happens (an
  unapplied universe proposal, a floor-0 proposal) blocks MET though its outcome cannot move Rule A.
  Evidence for: all three live blocking proposals are this case.

The separating evidence is the nightly's own rows: every live block is G2 and G3 at once; G1 is
established only in simulation. A fix that answers G1 also answers G2 and G3; a fix for G2 or G3
alone leaves A4's simulated case open.

### Gap (R3)

**What is missing:** a reading of Rule A that a due-but-open proposal cannot block when its outcome
could not change the verdict. **What the system does today in its absence:** `rule_a_class`
returns UNMEASURED AWAITING_HORIZON while any due proposal is open, regardless of whether it could
count or could tip the sign test; on our stores this happens one night in seven, and under a
steady flow with late or stopping sweeps it happens most nights.

### Classification

Rule A is RULED (ledger note 03c8f3b0, *"every proposal past its horizon resolved"*), and S4 is
RULED (0ba0a135). Changing which open proposals block MET re-reads a ruled clause in the S1-7
milestone reading, a Stage-1 exit criterion: a ruling (the row says **YES**). Under the 2026-12-01
direction it is self-resolved PROVISIONALLY and sent to amos-assistant with its break-test; no live
act (money, venue, universe, compliance) is touched, because S1-7 is a reading. CL-828 changes a
gate's oracle and worlds only: no ruling, and the oracle change follows the ruled readers, it
moves no threshold.

### Pre-mortem

Assume the CL-825 fix failed in a month. Likeliest causes: (1) it read MET while an open proposal,
had it resolved, would have produced NOT_MET (a wrong MET; the worst case must cover every open
one); (2) it let a stopped or never-resolving proposal read as harmless, losing the S4 naming;
(3) it fixed the scheduling symptom (G2) and left A4's lateness case; (4) the F53 gate, fixed for
CL-828 against the OLD reader, went red again the day CL-825 landed. Each is a test below.

### The options, each broken ALONE on our stores

- **O0 — today's reader (any in-wait due proposal blocks).** On our stores: blocks 3 of 16 nights,
  each on a proposal that could not count. B1: it withholds a verdict the open proposal could not
  move (G3), measured. B2: its block depends on the hour the nightly runs relative to the sweep
  (G2), measured; a reading that changes with scheduler order is not a property of the loop.
  B3 (A4's sim, carried by section, not re-run): 79% AWAITING at q 0.50, s 0.10. Stands only as the
  baseline.
- **O1 — A4's candidate: the tipping point on EVERY unresolved due proposal, no bound for
  blocking.** NOT_MET on observed alone; MET only if Rule A still holds with each open due proposal
  counted a LOSS in its sweep date's occasion; otherwise UNMEASURED, each blocker named by its own
  reason (in-wait AWAITING_HORIZON, past-bound STOPPED_SERIES). On our stores: identical to O0 today
  (BELOW_FLOOR caps every night; no class has 5 occasions). B1: an UNRESOLVABLE-bound proposal
  imputed a LOSS is an outcome it cannot have (Rule A: *"only a claim that can fail counts"*) —
  on our stores all three blockers are such; imputing a LOSS for them is harsher than the rule, so
  O1 must not impute on a claim that cannot count. B2: it drops the ruled clause's literal reading
  ("every proposal past its horizon resolved") for MET; the defence is that MET is reached only
  when the open ones cannot tip it, the clause's purpose. B3: a worst case taken by sweep-date
  occasion is monotone (an imputed -1 is the minimum value an occasion member can take), so a
  later real resolution can never turn an O1 MET into NOT_MET on the same proposals; measured as a
  property of `rule_a_class`'s occasion mean, to be planted.
- **O2 — cohort reading:** Rule A over the proposals raised before the oldest open due proposal's
  sweep date, as of that date. On our stores: the universe cohort before 2026-11-25 holds 3
  resolved, 0 counted — BELOW_FLOOR, same as O0. B1: it discards every later resolved proposal (a
  loss of information, and a stale `as_of` under a slow series: a 126-bar regime proposal would
  freeze the cohort for months). B2: it can read MET on an old cohort while newer resolved ones
  lose (must be guarded by NOT_MET on all observed, which O0 already does). Dominated by O1 on
  information; kept for step 2 only as the vintage-analysis precedent.
- **O3 — a grace period:** an open due proposal blocks only for G days past its horizon (G = one
  sweep interval), then O1's tipping point. On our stores: G = 1 day removes all 3 blocks. B1: G
  is a NEW NUMBER in a decision path (drill step 6), and it re-opens S4's ruled bound H (0ba0a135)
  by adding a second, shorter one. B2: inside G it is O0 and outside it is O1, so it is O1 with an
  extra night of O0; it buys nothing O1 does not, except a shorter detail line.
- **O4 — skip an open proposal whose claim cannot count whatever its outcome** (a universe
  proposal not applied by its horizon; any `passes_floor` 0), and keep O0 for the rest. On our
  stores: removes all 3 blocks, exactly. B1: answers G3 only; a late regime sweep or an in-bound
  stopped series still blocks (A4's case). B2: "cannot count" must be decided BEFORE the outcome
  from the raised row and the record of application, or it is a hindsight label: for the universe
  class, `shadow_proposals` resolves UNRESOLVABLE when not applied before the horizon, so the fact
  is fixed at the horizon, before resolution — the classifier must read it from the application
  record (the `decided` rows `scripts/proposal_decide.py` appends, read at
  `shadow_proposals.py:443`: `if_applied` is scored only for `applied_by_hand` dated on or before
  the horizon tick), never from the resolved row. The regime class has no such case: both heads
  are scored on the same bars whatever a human does, so every due regime proposal can count until
  its own resolution says otherwise.
- **O5 — reorder the nightly after the sweep** (G2 alone). B1: a scheduling change to a standing
  loop, outside this cluster's code, and a reading still order-dependent on a late or failed sweep.
  B2: on our stores removes all 3 blocks, but only while the sweep never fails. Not a reader fix;
  recorded and not carried.

**What step 1 leaves standing:** O1 and O4, and their composition (O4's "cannot count" exclusion
before O1's tipping point). O0 is the baseline; O2 is dominated; O3 adds a new number for nothing
O1 lacks; O5 is outside the reader.


## 2. Step 2 — the sources, read in full text, quoted and graded

A research leg fetched the full texts on 2026-12-02 (cached PDFs in this session). This session
checked each quote it uses below against the extracted text of the cached PDF, string for string.

| Grade | Source | Verbatim quote | Bears on |
|---|---|---|---|
| A | EMA/CHMP (2010), *Guideline on Missing Data in Confirmatory Clinical Trials*, EMA/CPMP/EWP/1776/99 Rev.1, §7 p.12 | *"A worst case analysis: assigning the best possible outcome to missing values in the control group and the worst possible outcome to those of the experimental group. If this extreme analysis is still favourable then it can be confidently concluded that the results are robust to the handling of missing data."* | **For O1.** Scope: a sensitivity analysis beside a pre-specified primary, not a stopping rule. Our use is narrower still: the worst case only WITHHOLDS a verdict, never asserts one. |
| A | ICH (2019), *E9(R1) Addendum on Estimands*, Glossary p.20 and A.3.2 p.9 | *"They should be distinguished from data that do not exist or data that are not considered meaningful because of an intercurrent event."* and *"It is important to distinguish 'principal stratification' ... which is based on potential intercurrent events ... from subsetting based on actual intercurrent events"* | **For O4, with a constraint.** An outcome that cannot exist is not missing and is not imputed. But the exclusion must belong to an estimand fixed in advance, never to a subset chosen from what happened. |
| B (none sold; university lecture notes, replication not checked) | Coad, S. (2020), *Topics in the Design of Experiments Part 2: Sequential Design*, LTCC, §1.2 "Curtailed test" | *"their rejection regions, namely, {T ≤ m} and {Sm ≥ r}, are the same events, and hence the two tests have the same power function."* | **For O1's logic.** Stopping once the verdict cannot change leaves the error rates unchanged. Scope: the final total is fixed in advance; ours is a running record (see the disagreement below). |
| B (none sold; NHS-funded, refereed, replication not checked) — **the source that argues the other way** | Carpenter, J. & Kenward, M. (2007), *Missing data in randomised controlled trials — a practical guide*, §1.5 p.13 | *"best/worst values, which often represent extremely implausible, degenerate probability distributions for the missing data, are more likely to mislead."* | **Against O1** as an ESTIMATE. |

NOT USED: Lan, Simon & Halperin (1982), seen only second-hand in SAS documentation (abstract-only,
NOT USED); NRC (2010) and Little et al. (2012), not fetched; a second Carpenter & Kenward quote
(Ex. 1.1) the leg returned but this session could not find in the extracted text, so NOT USED.

### What the research says at each break

- **O1 B1 (imputing a LOSS on a claim that cannot count).** ICH E9(R1) settles it: an outcome that
  does not exist is not missing, so it is neither imputed nor waited for. O1 must therefore skip
  such proposals, which is O4.
- **O1 B2 (it drops the literal "every proposal past its horizon resolved").** EMA §7: a
  favourable worst case lets one *"confidently conclude"* the result is robust to the missing
  outcomes. Coad §1.2: curtailing once the verdict cannot change leaves the test's error rates where
  they were. The clause's purpose, a verdict not overturned by outcomes still to come, is kept.
- **Against O1 (Carpenter & Kenward).** Their objection is to the worst value used as an ESTIMATE
  of the missing outcome. Rule A's outcome is binary (win or loss of a sign), where the worst case is
  a true bound, not a degenerate distribution, and O1 never reports it as an outcome: it can only
  withhold MET. The objection does not reach this use. It does forbid one thing: reading NOT_MET
  from imputed losses, which is S3, rejected under R-CL733-1 for the same reason.
- **O4 B2 (hindsight).** ICH A.3.2's warning is about choosing the subset from events that
  happened. Rule A's estimand already excludes an unapplied universe claim (*"only a claim that can
  fail counts"*, ledger 03c8f3b0; `universe_claim` returns None on UNRESOLVABLE), fixed in advance
  by the ruling. O4 applies that same exclusion at the horizon, when the fact is fixed, instead of
  waiting a sweep for the resolved row to say so. It adds no new subset.

### Where the sources disagree

EMA and Coad support declaring a verdict that the pending outcomes cannot overturn. Carpenter &
Kenward reject worst values as estimates. The disagreement is about estimating, and Rule A's
reader does not estimate: it bounds a binary sign. A second disagreement, not resolved by any
source: curtailment assumes a FIXED final total, and Rule A's record keeps growing. That matters
only if a MET read with open proposals could later be withdrawn on the same proposals. Step 1's B3
says it cannot (an imputed -1 is the minimum an occasion member can take), and the step 4
simulation must test it.


## 3. Step 3 — the options refined from the sources, the refined option broken on our stores, and the recommendation

**Four-step: step 3 of 4**

### The refined option R (O4, then O1), stated whole

`rule_a_class` reads, in order, exactly as today up to the waiting clause:

1. NOT_MET on the observed occasions alone (unchanged).
2. **The waiting set excludes a due proposal whose claim cannot count whatever its outcome**,
   decided by the class's own rule from records fixed by its horizon. Universe class: no
   `applied_by_hand` decision dated on or before its horizon tick (the latest `decided` row
   stands), the same test `shadow_proposals` uses to resolve it UNRESOLVABLE; one helper in
   `shadow_proposals` serves both, so the resolver and the reader cannot drift. Regime class:
   none excluded (both heads are scored whatever a human does). Each exclusion is NAMED in the
   detail line, never silent.
3. BELOW_FLOOR on observed occasions only (unchanged; the floor never counts an open proposal).
4. **MET with open proposals only if Rule A still holds with every remaining open due proposal,
   in-wait AND stopped, counted a LOSS in its own sweep date's occasion** (S4's worst case,
   extended to in-wait). Otherwise UNMEASURED, the reason AWAITING_HORIZON while any in-wait one
   could tip it, else STOPPED_SERIES, each blocker named (A4's labelling rule).

**Reason order changes once, deliberately:** today AWAITING_HORIZON is returned before
BELOW_FLOOR. Under R a below-floor class with an open proposal reads BELOW_FLOOR, because no
outcome of an open proposal can lift the observed count past the floor on this reading. That is
the truthful blocker; the F53 gate's "raised" world (one open, 0 observed) moves from
AWAITING_HORIZON to BELOW_FLOOR, and its oracle moves with the build, in the same commit, as a
consequence of the rule and not to accommodate it (R3).

### R broken alone, on our stores

- **On the live record:** the 3 blocking nights (2026-11-18, 11-25, 12-02) each held one
  universe proposal with no `decided` row in `bg_proposals.jsonl` (the record holds no `decided`
  rows at all; kinds: considered, campaign, raised, offered, resolved). Under R each is excluded and
  the night reads BELOW_FLOOR, as the other 13 did. **The live verdict does not change** (UNMEASURED
  either way); the reason becomes the true one. Stated, so nobody reads R as moving S1-7.
- **Hindsight:** a `decided` row is dated by its `on` field, not when it was written; a late
  backdated decision would change a past reading. The resolver has the same property, and R reads
  the identical rule, so R adds none of its own. Stated as a limit.
- **Small N per cell:** the floor of 5 and the sign test at 0.05 are unchanged; with 5 to 8
  occasions one imputed LOSS can tip MET only near significance (sign test p moves from P(X>=k) to
  P(X>=k+1) over n+1). Measured in step 4.
- **Uncounted trials:** every excluded and every imputed proposal is named in the reading.
- **Cost differences:** none; a reading.
- **A settled ruling it re-opens:** Rule A's *"every proposal past its horizon resolved"*
  (03c8f3b0) — read as "no open proposal can overturn the verdict" (EMA §7, Coad §1.2), which is
  the ruling decision this provisional asks for. S4 (0ba0a135) is kept and generalised, not
  replaced. R-CL733-1's S3 (NOT_MET from imputed losses) stays rejected.
- **An existing module it duplicates:** the "applied in time" test exists inside
  `ShadowProposals`' resolver; R moves it into one named helper both call, rather than copy it.

### Recommendation

**R**, PROVISIONAL, for R-CL825-1. Reasons: it removes every block an open proposal cannot turn
into a different verdict (O4 for those that cannot count, ICH E9(R1); O1 for those that can, EMA
§7 and Coad §1.2); it never reads MET where any open outcome could make it NOT_MET or below Rule
A; it keeps S4 and its naming; and on our stores it changes only the reason, from a
scheduler-order artefact to the real blocker. O3 (a grace period) is not carried: a new number for
nothing R lacks. The step 4 simulation must show R's wrong-MET rate no higher than today's reader
plus 0.02 in worse worlds, a lower stuck-UNMEASURED rate in fair worlds under a steady flow with
late sweeps, and that no R MET is withdrawn as NOT_MET by the same proposals' later resolution.


## 4. Step 4a — pre-registration (committed before the gate script exists)

**Four-step: step 4 of 4**

**Gate:** `scripts/mc_cl825_rule_a_open_proposals.py`, committed ALONE after this section and
before any scored run, with an `R24` literal. **Seeds:** fixed 20261202 and 20261203; a fresh seed
on demand. **Worlds:** 400 per cell per seed.

**World generator.** A record of W = 26 weekly sweeps per class. Each sweep raises a proposal with
probability q (0.5 or 1.0: the steady flow of the row). Horizon h = 1 week (universe, as on our
stores) or 9 weeks (regime, 63 bars), window = h. Each resolution is late by one week with
probability p_late (0, 0.3); a proposal stops (never resolves) with probability s (0, 0.10).
Universe proposals are applied by hand before their horizon with probability a (1.0, 0.5); an
unapplied one resolves UNRESOLVABLE. Outcome of a countable proposal: WIN with probability w
(0.5 null/fair; 0.15 worse). Reading date: a uniform random sweep from week 10 to week 26; the
record is cut at it, and `rule_a_class` reads it with the class's real claim function.

**Readers.** O0: today's `rule_a_class` (HEAD a5dee80c), called. R: the step 3 rule, written in
the gate as `rule_a_r` until the build; after the build the gate calls the shipped
`rule_a_class` for R.

**Legs (each a rate over worlds; a leg holds on a seed if it holds in every cell):**
- **D1 wrong MET (safety):** in worse worlds (w 0.15), R's MET rate <= O0's + 0.02.
- **D2 the block (the gap):** in fair worlds with q 1.0 and p_late 0.3 (s 0, and s 0.10), O0's
  UNMEASURED rate with reason AWAITING_HORIZON or STOPPED_SERIES exceeds R's by more than 0.02.
- **D3 no withdrawal (curtailment):** on every world where R reads MET at the reading date, the
  same record with every open due proposal resolved at its TRUE generated outcome, read by R on
  the same date, is never NOT_MET. Count must be 0.
- **D4 cost:** R's MET rate in fair worlds, reported against O0's; no threshold.

**Plant:** `--plant-drop-open` (R built without the worst case: open proposals simply ignored)
must turn D3 or D1 RED on both seeds. **Healthy twin:** at p_late 0, s 0, a 1.0 the two readers
agree on every world except where O0 reads AWAITING_HORIZON or a below-floor class with an open
proposal; disagreements of any other kind are counted and must be 0.

**Decision rule.** R is recommended for the build if D1, D2 and D3 hold on both seeds and the
plant reads RED. If D1 fails, R is dropped (a wrong MET is the one failure this reader must not
add). If D2 fails, the gap was misidentified (R3: recorded, not rebuilt on the same reading).


## 5. Step 4c — results, against the pre-registration at 41b73e18, gate 8c03cd6b

Run 2026-12-02 on the fixed seeds, 400 worlds a cell, 32 cells; record
`artifacts/mc_cl825_rule_a_open_proposals_results.json`.

| seed | D1 wrong MET (R <= O0 + 0.02) | D2 the block (O0 - R > 0.02) | D3 withdrawn | twin | verdict |
|---|---|---|---|---|---|
| 20261202 | **FAILS**, worst cell +0.140 | holds, margins 0.27 to 0.65 | 0 | holds | RED |
| 20261203 | **FAILS**, worst cell +0.163 | holds, margins 0.30 to 0.67 | 0 | holds | RED |

Plant `--plant-drop-open`: RED on both seeds (D1 worst +0.230 / +0.228; D3 260 / 258 withdrawn).
The gate can tell the two rules apart.

**By the pre-registered decision rule, R is DROPPED** (*"If D1 fails, R is dropped"*). It is not
built. No leg, threshold or world is changed to admit it (R3).

**What the result says, stated as a finding and not as a decision.** D2 shows the block is real
and large under a steady flow with late sweeps, so the gap is not misidentified. D3 shows that no R
MET was contradicted (NOT_MET) once the same open proposals resolved at their true outcomes. D1,
as registered, compares R's MET with O0's MET **on the same date**, where O0 abstains; so every
removed block counts against R as an added MET, whether or not that MET is wrong. A post-hoc
count, **not pre-registered and deciding nothing**: in the worse worlds of seed 20261202, R read
MET on 419 records where O0 did not; on 246 of them O0 itself reads MET once every open proposal is
resolved at its true outcome. The other 173 are not explained by this count. So D1 measured
something wider than "a wrong MET", and the remaining 173 are unexplained: the leg does not show
R safe, and R stays dropped.

**What happens next, routed and not taken in this act.** A re-registration with a D1 that
compares R against the completed record's truth is a change to a check, so it goes as its own
item (§46.3's spirit for gates), never in the same act as a build. That is offered to
amos-assistant as R-CL825-2 with this section as its evidence. Until then CL-825 stays OPEN with
the measured finding, and the reader is unchanged. On our stores this costs one AWAITING_HORIZON
night per weekly universe proposal; the verdict on those nights would be UNMEASURED BELOW_FLOOR
either way (section 1).

**Agreement:** the code (an any-open-blocks reader), the ledger (Rule A's ruled clause and S4's
stated limit) and the research (EMA §7 and Coad §1.2 for curtailment; ICH E9(R1) for outcomes
that cannot exist) agree that an open proposal which cannot change the verdict should not hold it.
They DISAGREE with the simulation as registered: D1 does not separate a removed block from a wrong
MET, so the evidence does not yet show R adds no wrong MET. The disagreement is recorded, not
resolved in this act.

**Simulation leg:** scripts/mc_cl825_rule_a_open_proposals.py

## 6. CL-828 — built (no ruling)

**Simulation leg (planted run):** tests/test_cl828_f53_gate.py

`scripts/mc_f53_milestone_score.py`: the oracle for measures 1, 5 and 6 reads AWAITING_HORIZON,
true by construction because the gate's RUN_ON (2026-10-08) precedes the ruled S1-1 window
(the first book date after 2026-11-16; asserted in code); measure 7's worlds are planted in Rule
A's shape (`raised`/`resolved` rows), one store per class, with states absent, considered, raised,
below, scored and failed, and decoys after RUN_ON; a class failing Rule A reads NOT_MET whatever
the other class reads, as `read_adaptation_record` orders it. Each struck line is kept struck in
place. Gate: seeds 20261008 and 20261009 GREEN, 0 disagreements, 5 of 5 plants RED; fresh seed
20261202 GREEN. Plant on the HEAD gate (052d42cd): 60 of 60 worlds disagree (RED); twin (every
wrong scorer still RED) holds before and after.

**What the mechanism does that the check does not require (R3):** the gate now exercises Rule A's
NOT_MET and BELOW_FLOOR paths and a lookahead decoy on measure 7, which the green verdict alone
does not need; measure 5's live-vault input is stated as outside any planted root.

## 7. Step 4d — re-registration of D1 as D1′, RULED (R-CL825-2), committed before the gate changes

**Four-step: step 4 of 4, re-registered**

**Authority.** R-CL825-2, RULED by Hussain, *"yes"* (ledger addendum 1540, 88437fee): *"D1 is
re-registered as D1′ against the completed record's truth, in its own pre-registration committed
before the run, and the gate is re-run on fixed seeds and a fresh one. R is built PROVISIONAL only
if D1′, D2, D3 and the twin all hold. If D1′ fails, R stays dropped and that is the finding. No
other leg, threshold or world changes."* Session A12 (worktree wt-A12) takes the hand from A8
(refused by R-LAW-4 rung 2). This section is committed ALONE; the gate's amendment is committed
alone after it and before any scored run; nothing of D1′ has been run when this is written.

**What does not change (section 4, verbatim in force).** The world generator, the 32 cells, 400
worlds a cell, the fixed seeds 20261202 and 20261203, O0 (today's
`milestone_score.rule_a_class`, called), R (`rule_a_r` in the gate), D2, D3, D4, the plant
`--plant-drop-open` and the healthy twin, each exactly as section 4 states them and the gate at
8c03cd6b computes them.

**The completed record C** (D3's completion, unchanged and now named): for a world's record
`rows`, reading date `on`, and the world's generated `truth`: every raised proposal whose
`horizon_tick` is on or before `on`'s tick and which has no `resolved` row dated on or before `on`
gets its TRUE generated `resolved` row, dated `on`; this includes stopped proposals (their
generated outcome exists in `truth`) and late ones. Proposals not yet due are left as they are:
Rule A does not wait on them at `on`. Resolved rows dated after `on` are left out, as the reader
leaves them out.

**D1′ (replaces D1 as a deciding leg).** The truth of a reading is T = O0 on C at `on` (the reader
on the record judges, not the candidate). In each WORSE cell (w 0.15):
`wrong_R` = the share of worlds where R reads MET and T is not MET; `wrong_O0` = the share where
O0 reads MET and T is not MET. **D1′ holds on a seed if `wrong_R <= wrong_O0 + 0.02` in every
worse cell** (D1's threshold, unchanged).

**Stated before the run, a priori (reasoning, not measurement).** On C no due proposal is open,
so O0 and R take the same branches (NOT_MET on observed; BELOW_FLOOR; MET), and wherever R read
MET on `rows` the observed occasions already met the floor, which C only adds to. So on such a
world T is MET or NOT_MET, and `wrong_R`'s count equals D3's withdrawn count over the worse cells,
with R and O0 on C reading the same. **Under this completion D1′ is therefore not independent of
D3**: if D3 holds (0 withdrawn), D1′'s R side is 0. This is stated now so that a GREEN D1′ is not
read afterwards as more evidence than D3 already gives. It is what the ruling asked for: an R MET
that the complete record at the same date contradicts. It does NOT measure whether a MET is
"right" about a worse world in the long run; X2 below reports that, deciding nothing.

**Consistency checks (each, if broken, makes the GATE red as a gate defect, not a finding on R):**
- K1: per seed, the D1′ R-side count over worse cells equals D3's withdrawn count over worse cells.
- K2: on every world where R reads MET, R on C and O0 on C give the same state.

**Reported, deciding nothing (labelled diagnostics):**
- D1 as section 4 registered it (R's MET rate against O0's, same date), so the two readings sit
  side by side.
- X1, one candidate reading of A8's post-hoc 246 / 173: T computed instead on a completion that
  keeps the true resolved rows at their TRUE dates and reads as of `on` (so a row dated after
  `on` stays out and its proposal stays open). A8's count is not reproducible: no script for it is
  on record (searched `research/` and `scripts/` for `cl825`, and the cluster's commits
  19cfbd39..687844c7). X1 is reported as a count, a guess at the cause, not a finding.
- X2, the long run: T_end = O0 on the full generated record (every proposal resolved at its true
  outcome) read at the last generated resolution date. Reported: the share of worse-cell worlds
  where R reads MET at `on` and T_end is NOT_MET, against the same share for O0.

**Seeds.** Fixed 20261202 and 20261203 (unchanged). **Fresh 2026120221**, chosen now and never run
before this commit.

**Decision rule.** R is built PROVISIONAL iff, on both fixed seeds AND the fresh seed, D1′, D2, D3
and the twin hold and K1, K2 hold, and the plant reads RED (D1′ or D3) on both fixed seeds. If D1′
fails on any seed, R stays dropped and that is the finding. If D2 fails, the gap was
misidentified (R3: recorded, not rebuilt). A K1 or K2 break stops the run as a gate defect: fixed
in its own commit with this section's dated note, and the run started again.


## 8. Step 4e — results of the re-registered gate, against section 7 at bc67dec3, gate c91c08d2

Run 2026-12-02 ~22:12Z, session A12, on the fixed seeds 20261202 and 20261203 and the fresh seed
2026120221, 400 worlds a cell, 32 cells; record
`artifacts/mc_cl825_rule_a_open_proposals_d1prime_results.json` (sha256 8bdd857c63945ae7, a NEW
record; section 5's is left as it is). The worlds are section 5's: the amendment draws no new random
number.

| seed | D1′ (worst R − O0) | D2 margins | D3 withdrawn | twin | K1 | K2 | verdict |
|---|---|---|---|---|---|---|---|
| 20261202 | holds, 0.000 | 0.27 to 0.65 | 0 | holds | holds | 0 | GREEN |
| 20261203 | holds, 0.000 | 0.30 to 0.67 | 0 | holds | holds | 0 | GREEN |
| 2026120221 | holds, 0.000 | 0.26 to 0.66 | 0 | holds | holds | 0 | GREEN |

Plant `--plant-drop-open`: RED on all three seeds (D1′ worst +0.083 / +0.080 / +0.092; D3 260 /
258 / 289 withdrawn). The gate tells the two rules apart under D1′ as it did under D1.

**By section 7's decision rule, R is built PROVISIONAL** (D1′, D2, D3, the twin, K1 and K2 hold
on both fixed seeds and the fresh one; the plant is RED on both fixed seeds).

**What this does and does not show, as stated a priori in section 7.** K1 held: D1′'s R side
equals D3's withdrawn count, so D1′ adds no evidence beyond D3. What the two show together: no MET
that R reads is contradicted by the complete record on the same date.

**Reported, deciding nothing.**
- D1 as section 4 registered it still reads RED (worst +0.140 / +0.163 / +0.117): R reads MET
  more often than O0 on the same date, which is the removed block, as section 5 said.
- X2, the long run (the full generated record read at its end), worse cells summed per seed:

  | seed | R MET | of which NOT_MET at the end | O0 MET | of which NOT_MET at the end |
  |---|---|---|---|---|
  | 20261202 | 2,282 | 1,406 (61.6%) | 1,883 | 1,138 (60.4%) |
  | 20261203 | 2,349 | 1,361 (57.9%) | 1,932 | 1,073 (55.5%) |
  | 2026120221 | 2,264 | 1,347 (59.5%) | 1,894 | 1,107 (58.4%) |

  Per MET, R is about as reliable as today's reader: 1.1 to 2.4 points worse. In absolute
  terms R reads such a MET more often, worst cell +0.105 of worlds, because it reads MET more
  often. **In worse worlds about three in five of ANY early MET, today's included, are
  overturned once the whole record is in.** That is Rule A's own stated limit (*"Rule A proves the
  loop HONEST, not skilled"*, `read_adaptation_record`'s docstring) at small N. R does not create
  it, and R adds 1 to 2 points to it. This is carried to Hussain with the build.
- X1, a guess at A8's unreproduced 246 / 173: R METs contradicted on a completion that keeps true
  dates (rows after the reading date left out), worse cells: 201 / 216 / 181. That is near 173
  but not equal, so it is not shown to be A8's count. R's extra METs over O0 (net) are 399 /
  417 / 370. A8's 419 was not reproduced either.

**Agreement:** the code (an any-open-blocks reader), the ruling (Rule A, S4, R-CL825-2) and the
research (EMA §7 and Coad §1.2 on curtailment; ICH E9(R1) on outcomes that cannot exist) agree
that an open proposal which cannot change the verdict should not hold it, and the re-registered
simulation now agrees: no R MET is contradicted by the complete record at its date. They still
DISAGREE on one thing the gate measures and the ruling does not decide: over the long run R's
earlier METs are overturned slightly more often than today's (X2, +1.1 to +2.4 points per MET).
That is recorded as the build's stated limit, not resolved here.

**Simulation leg (re-registered):** scripts/mc_cl825_rule_a_open_proposals.py
