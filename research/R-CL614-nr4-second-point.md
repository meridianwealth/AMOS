# R-CL614 — a second registered point for nr7_close (F147, CL-614)

Session adaptive-apex-oneclick-prod-3c, 2026-11-10. Hand: F147-NR7-SINGLE-VARIANT, from amos-assistant, with Hussain's
"all 3" at this terminal. The method is FIX_DRILL.md and addendum 411's.

## 1. Route (R4), the claim with its file and quote

The claim is that a family with a one-point grid can never pass gate 1.
- `adaptive_apex/research/station_doors.py` `leave_one_bet_out` says: *"the family's pre-registered grid has one
  point, so the station has no neighbour to step to and no unregistered point is evaluated"*, and returns `passed`
  None.
- `adaptive_apex/research/robustness_gate.py` says: *"any CANNOT_EVALUATE leaves the gate CANNOT_EVALUATE; only
  eight evaluated passes pass it"*.
- `adaptive_apex/research/rule_library.py` has `"nr7_close": Rule(r_nr7_close, ({"n": 7},), ...)`.

Step 2 answered: each owner's own docstring states the behaviour. Clause (a) does not apply, because the three
owners agree. The defect is the combination of the three.

## 2. Differential

- **Candidate A: the grid has one point.** One look-back is registered, so the plateau door has nothing to step
  to. Evidence for: `GRIDS['nr7_close']` has one point, and every other family of the 33 has two or more.
- **Candidate B: the door's rule is wrong for a one-point family.** The door could be taught to evaluate a
  one-point station. That would change a gate's rule, which R-CL577-1 (iii) keeps as Hussain's, and §46.3's
  route, never a build (R3). Rejected as a build route.
- **Candidate C: a second point would be merged into one bet.** The ensemble merges members whose gross
  development returns correlate at or above `MERGE_LINE` 0.95. NR7 entry days are a SUBSET of NR4 entry days,
  because the narrowest of seven is the narrowest of four. If the two streams correlate at 0.95 or more, the
  station still has ONE bet and the door still cannot evaluate. This is measured below (clause P2), not assumed.

The evidence that separates A from C is clause P2.

## 3. Gap (R3)

**What is missing:** a second registered point for nr7_close that is its own bet. **What the system does today
without it:** the creation loop hunts nr7_close on admitted equity cells. Every cell spends a counted look and
registers a held-out batch, and every cell reads gate 1 CANNOT_EVALUATE, so no nr7_close strategy can reach
paper.

**What the mechanism does that the check does not require:** the grid point must itself clear every door its
sibling cleared (bench, venue scope, CL-254), with the count of looks raised from one to two. The plateau door
only needs two bets; it does not need either point to have earned anything.

## 4. Classification

- No money, venue order, universe or compliance change.
- No gate, threshold or bar moves.
- A rule's settings and which rule enters a family are engineering's, by R-CL577-1 (i) (ledger addendum 1091,
  Hussain): *"i shouldnt be deciding these things"*.
- No new number enters a decision path. n = 4 is Crabel's stated second look-back, and every door bar is the
  pre-registration's own (addendum 1100).

## 5. Pre-mortem

Assume this fix failed in a month. Why?
- **(i) The merge.** The two points merged into one bet on most live cells, so the gate still cannot evaluate.
  P2 measures this.
- **(ii) A cost failure.** NR4 trades about twice as often, so its cost Sharpe falls under the bench's screen
  and the station becomes a cost loser. P1 measures this.
- **(iii) A new false pass.** The second look raised the family false-pass rate over CL-254's 0.05. P4
  measures this.
- **(iv) A forgotten pin.** Something that pinned nr7_close as the one one-point grid kept a stale assumption.
  `tests/test_cl584_one_point_station.py`'s first test does exactly this. It is moved by function identity, and
  the one-point path is kept under test with a planted family.

## 6. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| B | Crabel 1990, *Day Trading with Short Term Price Patterns and Opening Range Breakout* (self-published practitioner, who sold the book and ran a fund). Read through secondary quotation only | NR4 and NR7 are the pattern's two stated look-backs: the bar narrower than the previous 3, or the previous 6 | A second point at n = 4 has the source's own basis; no other look-back does |
| A | Parkinson 1980 (*J. Business*); Chou 2005, CARR (*J. Money, Credit and Banking*) | The high-low range is persistent: a narrow range forecasts a narrow next range, with slow mean reversion | **Against** "narrow precedes wide" as a near-term forecast. It bears on whether either point earns anything, which the judge decides and this build does not |
| A | Bailey, Borwein, López de Prado & Zhu 2014 (*Notices of the AMS*), on backtest overfitting | Every added configuration is a trial and must be counted | Why the grid stays at two and the door is re-run at k_new = 2 |

Decide on A, let B shape: the A sources set no look-back, and B is the only source of one. The A source against
is carried, not answered: it is a claim about the edge, and this build changes only whether the family can be
judged.

## 7. Pre-registration (fixed before the first run)

These clauses, the instruments, the data and every bar are fixed here, before any NR4 number is read. The
reference instruments are `scripts/run_rule_bench.py` `REFERENCE["equity"]` (SPY, AMD, AAPL, XOM), daily, as of
2026-11-10, read through the bench's own reader. No bar is new.

- **P1, the bench.** NR4 (`r_nr7_close` at n = 4) benched on equity 1d through `run_rule_bench.bench_family`
  and `read_verdict`, against the same book nr7_close was benched against (the admitted families of that cell,
  less nr7_close itself), reads `ADMIT`. The doors and bars are `rule_bench.verdict`'s own.
- **P2, two bets.** On each of the four reference instruments, the station built by `station_doors.build` over
  the grid ({n: 4}, {n: 7}) at the merge line `MERGE_LINE` holds TWO bets. Pass: four of four.
- **P3, the door evaluates.** On each of the four, `leave_one_bet_out` returns `passed` not None. Pass: four of
  four. The door's verdict (True or False) is reported and decides nothing here, because the judge decides.
- **P4, CL-254.** `rule_bench.family_false_pass` with k_new = 2, every other input as
  `scripts/mc_cl577_rule_programme.py` `_door_inputs` reads it for nr7_close, and `rho_new_new` set to the MEASURED
  median correlation of the two points' gross returns over the four (replacing the 0.37 assumed for unrelated
  candidates). Clears the ruled 0.05 on both seeds, 20261106 and 614.
- **Plants, each must read RED.** `merged` (the merge line set to 0.0, so the two points merge into one bet:
  P2 and P3 RED); `one_point` (the grid back to ({n: 7},): P2 and P3 RED); `nodoor` (`mc_cl577`'s no-door plant:
  P4 RED).

**The decision rule, written before the run (R-CL614-1, self-resolved):** if P1 to P4 all hold, the grid becomes
({n: 4}, {n: 7}) with the candidate unchanged at n = 7, and nr7_close is not taken out of the hunt. If any clause
fails, the grid stays at one point and nr7_close leaves the hunt (its `ADMITTED_SCOPE` entry and its programme
state) until a point that passes exists, because a family that can never pass spends looks for nothing.

## 8. Result (2026-11-10, after the pre-registration was committed at 78172f6c)

The gate is `scripts/mc_cl614_nr4_point.py`. It reads the live series cache read-only through `--cache-dir`. Its
records are under `artifacts/mc_cl614_nr4_point/`, one file per run, all dated 2026-11-10.

| Clause | Seed 20261106 | Seed 614 | Fresh seed 20261110 |
|---|---|---|---|
| P1, NR4 benched | **RED**: REFUSE_BREADTH, median delta +0.468 under addendum 533 R2's 0.5 | RED, the same (unseeded) | RED, the same |
| P2, two bets | GREEN, four of four | GREEN | GREEN |
| P3, the plateau door evaluates | GREEN, four of four (True on AAPL, AMD and SPY; False on XOM, without n = 4) | GREEN | GREEN |
| P4, CL-254 at k_new = 2 | GREEN, false-pass upper bound 0.0299 against 0.05 | GREEN | GREEN |

NR4's other bench readings, all inside their doors:
- Causality: 212 cuts checked, 0 moved.
- 25.86 trades a year (NR7: 17.49).
- Cost Sharpe 0.218 (NR7: 0.178).
- Largest excess overlap 0.043, with hull_ma.

The two points' gross full-span return correlation is 0.715 to 0.773 across the four instruments, median 0.7585,
far under the merge line of 0.95.

**Plants.** `merged` read RED on P2 and P3, `one_point` on P2 and P3, and `nodoor` on P4, each as pre-registered.

**The twin of P1, added after the first run.** The first run read P1 RED, and a clause that has only ever read
RED is not shown able to pass. So `twin_nr7` benches n = 7 through the same harness. It reads ADMIT with breadth
+0.584 and cost Sharpe 0.18: the 2026-11-06 admission reproduced to the digit. The harness is the admission's own,
and NR4's refusal is a measurement, not a harness fault. No clause or bar moved.

**What the result says.** Candidate C of the differential (the merge) was wrong: the second point would have been
its own bet, and the door would have evaluated. The route was sound in mechanism and fails on evidence. NR4 adds
less to the book's effective rank than the ruled bar requires: +0.468 against 0.5, where NR7 added +0.584.

**The decision, by the rule fixed in section 7 (R-CL614-1):** the grid stays at one point, and nr7_close leaves the
hunt. `rule_library.PAUSED` names it from data day 2026-11-10 with the reason and what reopens it, and
`family_scope.ScopeContext.decide` refuses its cells before their cell scope, so no look is spent. The admission
itself stands: `ADMITTED`, `config/family_admissions.yaml` and the programme register are unchanged.

## 9. Break test, before adopting

- **Reused holdout.** The bench reads no mean return and no holdout (`rule_bench`: *"No mean return and no Sharpe
  of a rule is computed"*), and P2 and P3 read only the station's structure. The door's True or False is reported
  and gates nothing. Nothing was spent.
- **Hindsight labels.** n = 4 is Crabel's stated look-back, fixed before any number. No other point was tried, so
  nothing was picked.
- **Small N per cell.** Four instruments, the same set nr7_close was admitted on. P1 is a median over four, which is
  the admission's own reading, and NR4 misses it on that same reading.
- **Uncounted trials.** No returns were read, so no counted look was taken on any cell. The bench of NR4 is
  recorded here and in the gate records.
- **Cost differences.** NR4 trades about 48% more often than NR7 and still clears the cost screen (0.218). Cost is
  not what refused it.
- **A settled ruling it re-opens.** `config/family_admissions.yaml` says *"removal from `EFFECTS` is a governance
  act"*. The pause does not remove nr7_close from `EFFECTS` or from any admission record. It stops the hunt from a
  data day and is reverted by deleting one entry. Where the boundary sits is stated in section 10 and flagged.
- **An existing module it duplicates.** `tools/capability_inventory.py --check pause` and `--check suspend` name no
  family pause; the matches are vendor back-off, alert quiet hours and the account lock. The scope refusal is the
  existing mechanism for a cell a family may not run on, so the pause adds one reason to it rather than a second
  path.
- **Determinism.** The pause reads the data day the scope already receives and never the clock. A cell on data
  before 2026-11-10 is decided as before, so `scripts/mc_cl577_rule_programme.py` I4, which reads 2026-11-06, still
  reads nr7_close admitted on SPY.

What breaks and is not fixed here: `rule_programme.coverage` still counts nr7_close as a designed rule on daily
equities, so that cell reads FULL while one of its two rules is not hunted. Changing that moves the CL-577 gate's
I5, which reads FULL there, and a build may not change a check (R3). It is logged as its own fault.

## 10. Reconciliation: code, vault, research

- **Code.** It now refuses nr7_close's cells from 2026-11-10 data, with the reason.
- **Vault.** The vault's CL-614 row, written by this session on 2026-11-10, says *"only taking nr7_close out of
  the hunt meanwhile would be Hussain's"*. That was written before R-CL577-1's text was read clause by clause, and
  it disagrees with R-CL577-1 (i): *"which rule enters a family are engineering's"*. Clause (iii)'s list of what
  stays his names gates, thresholds, bars, the HALT classes, adoption and real money, and a hunt pause is none of
  those. `config/family_admissions.yaml` keeps removal from `EFFECTS` a governance act, and this does not remove.
  So the pause is engineering's, and is presented to Hussain as self-resolved (addendum 718) and flagged as near
  that boundary. If he reads a hunt pause as a removal, the revert is one deleted entry.
- **Research.** It agrees: a family that can never pass spends looks for nothing (Bailey et al. 2014). The A-grade
  source against Crabel (range persistence) bears on the edge and is untouched.

## 11. The three legs

**Agreement:** research (Bailey et al.: every configuration is a trial), our measurement (NR4 refused at +0.468;
NR7 reproduced at +0.584; two bets, door evaluates) and the code (the plateau door's own docstring) agree that
nr7_close as it stands cannot pass and that its one sourced second point does not clear the admission bar. They
DISAGREE in one place: the A-grade range-persistence literature argues the pattern may not earn anything at all,
while the admission measured breadth, not earnings. That disagreement is the judge's to settle if the family ever
reopens, and nothing here leans on it.

## 12. Self-resolved ruling (IN FORCE, AWAITING PRESENTATION, addendum 718)

**R-CL614-1.** An admitted family whose every cell can never pass gate 1 is paused from a dated data day, with its
reason and what reopens it, and is not hunted. Its admission stands. nr7_close is paused from 2026-11-10 because
its one sourced second point was refused by the breadth door. The pause is researched (sections 6 and 11) and
break-tested (section 9). Flagged near the boundary of `config/family_admissions.yaml`'s *"removal from EFFECTS is
a governance act"*.
