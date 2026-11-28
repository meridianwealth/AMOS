# R-CL57/58/59 — The point-in-time replay, and what makes one evidence

*Research, break tests and the design for the second fault-log fold (`L02
CR-PIT-REPLAY`; method: vault `05-build/fault-build-order.md`). Fault rows
CL-57 (the replay PATH), CL-58 (the LOOKAHEAD double-check) and CL-59 (the
SNOOPING double-check) at the end of `05-build/open-items.md`, re-verified
2026-10-05. Three legs and an Agreement line, per I43's pin.*

## 1. The gap, named (R3)

| Row | Where | What it admits today | What it cannot see |
|---|---|---|---|
| CL-57 | `scripts/run_specifications.py` `single_returns` (the stream the judge scores); `adaptive_apex/testing/t1_paper.py` `step_paper` (the stream the book trades) | forward evidence accruing at CALENDAR speed: nothing hands the paper engine a historical series with a past `start_after`, so a verdict needing 30 observations takes about 1.4 years at the measured 21.4 trades a strategy-year | that the information already exists — the reserved window of every pass cell holds it, and `step_paper` is date-threaded and replayable as written |
| CL-58 | R-TB-3 (`replay/aligned_series_replay.py`), `step_paper`'s one-bar delay, `regime_estimator.filtered_labels`, `monte_carlo.signal_permutation` | anti-lookahead PREVENTED by construction and PROVEN by nothing: no gate plants a leaked rule into a replay and requires rejection; no per-replay permutation runs | whether the prevention holds on a case where it must fire — the estate's own principle, *"a harness that cannot see leakage cannot guard it"* |
| CL-59 | `research/holdout.py` (partitions in memory), §25, `research/trial_registry.py`, the ledger's `holdout_is_lab_unseen: false` | a window reserved BY CONVENTION and asserted unseen: the sessions that chose the families had seen the full histories, and ten families were added after four passes were observed on that very window | the ORDER — nothing compared a window's reservation date against the family's first look, because the reservation was never written down |

**What the system does in their absence:** the paper book produced six trades
in twenty-two days and has traded thirteen times ever; that is the binding
constraint on the first live-ready strategy, and it is the reason this cluster
is the constraint rather than a tidy-up.

**One mechanism, and why.** All three rows are about ONE act — running a
strategy over a reserved window through the production engine and deciding
what the result counts as. CL-57 is the act, CL-58 and CL-59 are the two
conditions under which it means anything. The rows say so themselves
(*"Modular: this row is the PATH only ... lookahead is CL-58; snooping is
CL-59. Each closes on its own"*), and they share the owner module
(`testing/t1_paper.py` + the window rule) and the same call path. Built
separately they would each be useless: a path with no admissibility label
produces numbers nobody may use, and a label with no path labels nothing.

## 2. Leg 1 — the estate's own record first (R4 step 1), measured 2026-10-05

`scripts/measure_pit_replay.py` (new — nothing reproduced CL-57's figures;
searched for *"sign agrees"*, *"paper-fill"*, *"MCK/stoch_rsi 96"* across the
ledger, `scripts/`, `research/` and `artifacts/`: no hit). It drives the
SHIPPED `step_paper` over the reserved window of all fourteen pass cells into
scratch stores. Artifact `artifacts/measure_pit_replay.json`.

| figure | the row said (2026-09-28) | measured today | outcome |
|---|---|---|---|
| sign agreement backtest vs paper | 14/14 | **14/14** | LIVE |
| level difference | "up to 2x" | **up to 3.05x** (CHFSGD/stretch 0.559 vs 0.183) | LIVE, wider |
| cells with 30+ round trips in the window | 9 of 14 | **9 of 14** (DPLM/ma_crossover 4, MXNZAR/stretch 24, CHRW 22, AIQUY 25, ABBN 27) | LIVE — and the five are the same five |
| regimes spanned | 3 on all 14 | **3 on all 14** | LIVE |
| CL-58: `signal_permutation` callers | zero | **zero in production** (one test file before this build) | LIVE |
| CL-59: a reservation record | none exists | **the store exists (I46, addendum 571) and holds ZERO rows** | RESTATED: the record was built, nothing writes it |
| the departure path (CL-58's universe half) | every node-observation `listed` | **1,205 of 1,205 `listed` across 35 snapshots** | LIVE |

**AND ONE FIGURE THE ROW READS WRONG, WHICH IS THE FINDING.** CL-57 presents
the level gap as cost — the paper engine charging the full side cost where the
backtest charges half per flip. It is not. **Paper reads HIGHER than the
backtest on ten of the fourteen cells**, and the gap decomposes into two
terms, isolated per cell in the artifact:

      log -> simple return convention   -0.082 .. +0.237  (positive on 12 of 14)
      one extra bar of delay            -0.569 .. +0.399  (either way; the LARGER term)

The backtest streams LOG returns and the paper engine compounds SIMPLE ones,
which raises the mean by about half the variance (Jensen) and so usually the
Sharpe — but not always, because on a skewed series the variance moves too, so
the Sharpe effect is not a theorem. And `step_paper` decides at t-1 and fills
at t, one bar later than `single_returns`' position at i-1 earning bar i. **So
"the paper engine is the pessimistic one" is false at the level of the curve.**
T-R1's pessimism is a claim about FILLS, it is exactly true there, and that is
where this build checks it.

## 3. Leg 2 — the literature, graded, including two sources that argue the other way

| Grade | Source | Quote / what it contributes |
|---|---|---|
| **A, AND IT ARGUES AGAINST CL-57** | Arnott, Harvey & Markowitz, *A Backtesting Protocol in the Era of Machine Learning*, JFDS 2019, **Category #4** | *"Researchers have lived through the hold-out sample and thus understand the history, are knowledgeable about when markets rose and fell, and associate leading variables with past experience. As such, no true out-of-sample data exist; the only true out of sample is the live trading experience."* A replay over history is therefore NOT a substitute for forward evidence in the information sense — which is the half CL-57's own practitioner consensus skips |
| A | the same paper, **Category #3** | *"The training sample needs to be justified in advance. The sample should never change after the research begins."* CL-59's rule, in the literature's words |
| **A, AND IT ALSO ARGUES THE OTHER WAY** | Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*, J. Computational Finance 2017 | *"Standard statistical techniques designed to prevent regression overfitting, such as hold-out, tend to be unreliable and inaccurate in the context of investment backtests"*; and on practitioners who *"pretend that they are controlling for overfitting using inappropriate techniques ... when discussing the 'hold-out' method."* So ONE reserved window is weak evidence even when honestly reserved — which bounds what this build may claim |
| A | White, *A Reality Check for Data Snooping*, Econometrica 2000 | *"Data snooping occurs when a given set of data is used more than once for purposes of inference or model selection. When such data reuse occurs, there is always the possibility that any satisfactory results obtained may simply be due to chance rather than to any merit inherent in the method yielding the results."* The one-look rule and the counted relook |
| A | Nosek, Ebersole, DeHaven & Mellor, *The preregistration revolution*, PNAS 2018 | *"The distinction between postdiction and prediction is appreciated conceptually but is not respected in practice."* A time-stamped record is what makes order checkable — the reservation, read against the first look |
| A | Shumway, *The Delisting Bias in CRSP Data*, JF 1997 | correct delisting returns are unavailable for most stocks delisted for negative reasons, and the omitted returns are LARGE (follow-ups use a corrected −55%). The universe half is a real bias of measurable size, and the estate's departure path has still never executed — which is why this build does not claim to have closed it |
| B (self-published; the author sells books and consulting) | López de Prado's strategy lifecycle: embargo → paper trading → graduation → re-allocation → decommission | paper trading tests the PIPELINE on a live feed. Shapes the split this build makes: a replay can supply the pipeline-parity and count halves, never the live-feed half |
| B (self-published; sells the book and its C++ code) | Masters, *Permutation and Randomization Tests for Trading System Development*, 2020 | the permutation test the estate already implements. Shapes CL-58's second plant; decides nothing |
| C | vendor and blog claims that paper trading "proves" a strategy | named, not leaned on |
| D | this session's measurements (§2) and simulation (§5) | the facts the design is fitted to |
| E | the admissibility rule as written below, and the disposition of the sixteen existing families | pre-registered, PROVISIONAL, surfaced |

## 4. The reconciliation — the code, the vault and the research disagree, and here is why

**The vault** (CL-57's own cell) says a replay through the paper engine *"is
paper trading at historical speed for count-sufficient cells"*. **The research**
(AHM Category #4) says the only true out-of-sample is live trading. **The code**
says the two streams agree in sign on 14 of 14 and the engine is replayable.

They are all correct, about different things, and the disagreement is not
staleness or unbuilt intent — it is that "forward evidence" has **two
independent halves** nobody had separated:

      PIPELINE AND COUNT   does the engine fill, at what cost, how many
                           completed trades, does the timing beat chance.
                           A replay supplies this exactly. The code is right.
      UNSEEN INFORMATION   was the window unknown to whoever chose the rule.
                           A replay can NEVER supply this for a window the
                           research already lived through. AHM is right.

**So the reconciled design is a replay that carries a LABEL**, and the label is
mechanical rather than asserted. The vault's proposal without the label would
have claimed precisely what AHM refutes; AHM without the vault's proposal
leaves the estate waiting 1.4 years per verdict for evidence it already holds.
Neither source reaches this on its own.

**Where we go beyond all three.** The literature declares the sample ex ante
and offers no CHECK (AHM states the rule; Nosek says a record is what makes it
checkable; CSCV answers a different question — how overfit a grid is). The
estate has two records nobody had joined: the reservation
(`holdout_reservation`, `reserved_on`) and the trial registry's first
REGISTERED look at that instrument and family. Joining them yields a verdict a
machine can reach: **ADMISSIBLE** where the reservation precedes the first
look, **WINDOW-CONTAMINATED** where it does not, with the offending look named
and dated, **UNRESERVED** where no record exists. That is the superior proposal,
and §5 breaks it.

## 5. Leg 3 — simulation: `scripts/mc_pit_replay.py` (120 worlds, seed 20261005; `artifacts/mc_pit_replay.json`)

Seeded null and planted-edge price paths; the shipped `replay_window` driven
over the reserved window on every one. Six invariants, five plants.

      I1  sign agreement on clear edge worlds        OK   10/10
      I2  FILL pessimism, from the engine's own
          telemetry, trade by trade                  OK   155 fills, 0 wrong
      I3  the null is quiet                          OK   permutation p<0.05 on 0/15;
                                                          mean paper SR -0.099
      I4  the full-series candidate is REFUSED       OK   on all 15 worlds where it differed
      I5  admissibility from DATES, both orderings   OK   on every world
      I6  the record: live store refused, free
          second look refused                        OK

      --plant-accept-full    RED  the leaked candidate admitted — and it out-scores
                                  the honest one on 8 of 15, which is the harm
      --plant-ignore-dates   RED  admissibility keyed on the reservation's existence
      --plant-live-store     RED  a replay written into the decision-time store
      --plant-free-relook    RED  a second look as a free re-run
      --plant-nominal-cost   RED  155 of 155 fills not worsened by the declared cost

**I2 WAS RESTATED AFTER ITS FIRST VERSION WENT RED, AND THE FIRST VERSION WAS
WRONG.** It asserted that the paper equity Sharpe cannot exceed the backtest's.
The simulation refuted it (mean 1.997 against 1.813) and so had the real cells
(ten of fourteen) — for the convention reasons in §2, not because of any
defect. A false invariant hides defects, so it was replaced by the claim T-R1
actually makes, which is about fills and is checkable from the engine's own
telemetry rows. The replacement has a plant; the original could not have had
one.

**Does the simulation miss what the research covers?** Three things, and each is
named rather than papered over. (a) AHM's information half is not simulable —
no world can model what a researcher knew, which is exactly why the label is a
RECORD and not a statistic. (b) Bailey et al.'s PBO is not computed here;
`research/pbo.py` exists and the judge does not call it (CL-27, a different
cluster). (c) Shumway's delisting bias cannot appear in worlds with no
delistings, and the estate's own departure path has never executed — so the
universe half is declared open on the row, not claimed.

## 6. Checked before adopting

* **reused holdout** — one look per window per strategy, refused on a second;
  a relook is written as a counted look (addendum 380: safe at one re-judgement,
  unsafe at two more).
* **hindsight labels** — refused by construction; a label not marked FILTERED
  raises.
* **small N per cell** — 9 of 14 cells reach 30 completed trips; the other five
  are REPORTED, never resized (`holdout.py`'s own rule: *"a thin holdout means
  the strategy trades too rarely to validate this way"*).
* **uncounted trials** — the replay ledger is NOT the trial registry; a seventh
  `TrialType` would move every deflated score the estate has produced, so the
  caller registers the look under the existing vocabulary when it judges, and
  this is stated as the caller's step rather than done quietly here.
* **cost differences** — the replay charges the declared side cost per side
  (`SIDE_COST_BY_CLASS`), checked on every fill by I2; the nominal-cost plant
  is the `G13` under-charge (fx at the equity rate, 5.34x, addendum 438) and
  goes RED.
* **a settled ruling it re-opens** — none. R-TB-3's alignment rule, §46.9's
  25%, T-R1's pessimism, addendum 380's relook rule and KC4's 0.05 level are
  all cited and none is moved. The permutation p is REPORTED, never a gate,
  because no ruling makes it one.
* **an existing module it duplicates** — checked with
  `tools/capability_inventory.py`: `holdout.py` partitions, `holdout_reservation.py`
  records, `t1_paper.step_paper` fills, `monte_carlo.signal_permutation`
  permutes, `replay/aligned_series_replay.py` aligns multi-resolution bars.
  `research/pit_replay.py` composes them and owns none of them — and it gives
  `signal_permutation` its first production caller, which is half of CL-28.

## 7. The rulings CL-59 raises, and how far research takes them

CL-59 says *"Hussain rules the admissibility rule (reservation precedes
choice) and whether the sixteen existing families' replays are admitted as
contaminated evidence or excluded."*

**Ruling 1 — the admissibility rule. RESOLVED-PROVISIONAL, because it is
DERIVED rather than chosen.** The rule is CL-59's own sentence; what was
missing was the two records to evaluate it, and both now exist. Provenance
(R1): derived from CL-59's text plus `holdout_reservation.reserved_on` and the
trial registry's first `REGISTERED` row for the cell. No number is introduced.
Hussain's to confirm; implemented as the stated default and surfaced.

**Ruling 2 — the sixteen existing families. The DEFAULT IMPLEMENTED, and it
routes to a mechanism already ruled rather than setting a new one.** The
literature splits: AHM says exclude (no true out-of-sample exists for a lived
window), Bailey et al. say one hold-out was weak evidence anyway, so excluding
it outright buys little and throws away the pipeline half the code can supply.
The reconciled default, matching the two halves of §4:

      a CONTAMINATED replay is ADMITTED as pipeline-and-count evidence —
      it fills, it counts trades, it reports timing — and is EXCLUDED from
      the evidence that sizes capital or clears a gate, because
      `evidence_sizing` (addendum 322) counts INFORMATIVE FORWARD
      observations and a contaminated replay is not one.

Nothing new is ruled by that: the label travels on the row and the existing
sizing rule does the excluding. **PROVISIONAL and surfaced** — the row says
this disposition is his, and it is marked as such in the register and the
addendum.

## 8. What is built, and what is named and not done

**Built** (`adaptive_apex/research/pit_replay.py`): `replay_window` (the
shipped engine over the reserved window, into replay stores — a decision-time
store path is REFUSED, a full-series candidate is REFUSED, hindsight labels are
REFUSED, misaligned positions are REFUSED); `admissibility` and `first_look`
(CL-59's label from the two records); `timing_skill` (CL-58's permutation on
the replayed positions, reported at KC4's level); `record_replay` (the
append-only look ledger with the one-look rule).

**Named, not done.** (a) The universe half: a replay still trades names whose
survival it could not have known, because the departure path has never
executed — F04/F05 built the derivation and the store still reads one status
(Shumway's bias, measured magnitude, unclosed). (b) The caller: which stage
runs a replay on admission is the testing track's step, and it must write the
reservation at spawn for any NEW family or every replay reads UNRESERVED. (c)
The leak plant on the REAL judge (CL-58's first plant) exists as a measurement
(addendum 454) and not as a standing gate; this build plants it on the replay
path only.

**Agreement:** the three legs agree that a replay supplies pipeline parity and
trade count, and that a window the research lived through cannot supply unseen
information — the code shows the first (14 of 14 in sign, 9 of 14
count-sufficient), the literature insists on the second (AHM Category #4), and
the simulation shows the label and the refusals holding where they must and
failing where planted. **Where they disagree is the finding, twice:** CL-57
reads the backtest-to-paper level gap as cost, and it is the return convention
plus one bar of delay, with paper reading HIGHER on ten of fourteen cells; and
the vault's "paper trading at historical speed" reading would have claimed the
information half that AHM refutes, which is why the admissibility label is part
of the path rather than a later act.
