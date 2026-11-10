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
