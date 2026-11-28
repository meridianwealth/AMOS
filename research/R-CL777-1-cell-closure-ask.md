# R-CL777-1: what to do with a short cell that no sourced rule can fill (the ask, redone in the four steps)

Session A3, worktree wt-A3, 2026-11-20. Cluster F216-RULE-PROGRAMME, row CL-777. This note REDOES the ask that
`research/R-CL777-rule-programme-wave4.md` carried in its last section. That section was written after the wave's
results and in one commit with them, so `tools/ask_readiness.py` read it NOT READY, correctly. Each step below is its own
commit, in order. The five closures of wave 4 (crypto 4h and 8h, fx 15m, 1h and 4h) stand as built and PROVISIONAL while
this runs, and this note may change the recommendation.

**Four-step: step 1 of 4**

## Step 1: each option broken alone on our stores

The options: **(A)** close the cell with its measured reason and a `reopen_when`; **(B)** leave it owed as RESEARCH;
**(C)** bench structures with no source until one passes; **(D)** move the cost door or the two-a-cell target;
**(E)** count the hunted families that already pass the cost door on the cell as its designed rules.

**A census taken for this step** (derived from data: the live cache's four reference series a market, registry as of
2026-11-20, read shared; positions and costs only, no return of a rule read; record
`artifacts/rule_programme_wave4_2026-11-20/closure_ask_step1_census.json`). For each closed cell, every family its book
hunts there (`run_rule_bench.book_for`), at its candidate point: median trades a year, cost Sharpe, mean hold, and phi of
its end-of-day position with the same candidate on daily bars.

| Cell | Hunted families | Pass the cost door (and 3 trades a year) | Shortest mean hold among those that pass | Pass with a mean hold under one day |
|---|---|---|---|---|
| crypto 4h | 14 | 1 (`ma_crossover`, 0.29) | 129.6 bars, 21.6 days | 0 |
| crypto 8h | 14 | 5 (`ts_momentum` 0.45, `rsi_reversion` 0.49, `ma_cross` 0.73, `ma_crossover` 0.13, `bollinger_squeeze` 0.62) | 14.2 bars, 4.7 days | 0 |
| fx 15m | 14 | 1 (`log_corridor`, 0.86) | 332.5 bars, 3.5 days | 0 |
| fx 1h | 14 | 2 (`ma_crossover` 0.51, `log_corridor` 0.14) | 145.1 bars, 6.0 days | 0 |
| fx 4h | 14 | 8 (`ts_momentum` 0.51, `stretch_reversion` 0.96, `rsi_reversion` 0.44, `breakout` 0.97, `ma_cross` 0.60, `ma_crossover` 0.10, `bollinger_squeeze` 0.59, `divergence` 0.93) | 13.4 bars, 2.2 days | 0 |

Every passing family reads phi under 0.52 with its own candidate on daily bars, which says only that a bar-count rule on
4h bars is not the same rule on daily bars: its lookback is a different span.

**(A) close, broken.**
- It breaks as wave 4 WORDED it. The register's reasons say a cell holds no rule that pays; the census reads 17 passing
  family-cells. What survives is narrower and exact: **no family with a mean hold under one day passes the cost door on
  any of the five cells (0 of 70), and the shortest passing hold is 2.2 days.** A closure may say that and no more.
- It breaks if the registered round trip is wrong or moves unseen: `rule_programme.owed`'s own docstring says of a
  closed cell that *"a person or the nightly reads that, not this"*, and nothing in the tree reads a `reopen_when`
  (searched `adaptive_apex/`, `scripts/`, `tools/` for `reopen_when`: the register parser, the coverage printer and its tool, the pause table in `rule_library`, and two gates that check the field is present; none compares it with a registry figure).
  A closure whose reopen fact nobody reads is closed for good in practice.
- It does not stop any hunt: a closed cell's book still runs (the census families are hunted on these cells today). It
  stops the owed RESEARCH line only.

**(B) leave owed, broken.** The same RESEARCH lines were printed on 2026-11-06 (addendum 1100), 2026-11-18 (addendum
1305) and 2026-11-20, the row was handed three times, and three graded passes returned no sourced sub-day structure for
crypto 4h or 8h or fx 15m or 1h. With CL-777 OPEN its cluster could not close and the row was re-clustered for that
(81b9739c). It hides nothing and it keeps producing a hand with no new fact in it.

**(C) bench without a source, broken.** The frontier (wave 4 note, gate I7) leaves a sub-day hold 3 to 6 trades a year
at fx 1h and 4.1 a year for a one-day hold at crypto 4h. The one sourced structure aimed at that window read 1.46 at fx
1h and 1.26 at fx 4h. A rule shaped to land in a window that narrow is fitted to the door (break-test item 4).

**(D) move the door or the target, broken.** Not engineering's: the register's header says *"A change to a gate, a
threshold or a bar stays Hussain's, and nothing in this file is one."* Measured, for his information only: at fx 4h
eight hunted families already pass the door as it stands, so the door is not what keeps that cell empty.

**(E) count the passing hunted families as designed, broken.** It would fill fx 4h (8) and crypto 8h (5) today and
leave crypto 4h, fx 15m and fx 1h at one or two slow rules each. It breaks on the register's own definition:
*"An older family that happens to trade at that speed does not count, because the coverage note measured it does so by
accident of its bar-count settings."* Each of the 17 is a bar-count family whose candidate was set for daily bars; on
4h bars it is the same rule at a sixth of the lookback, a setting nobody chose or sourced. Declaring them would make the
coverage table read FULL on rules no one designed for the cell, which is what "designed" was written to prevent. It is
also a change to what the table counts, and that is not a rule's setting.

## Step 2: the sources, fetched and quoted from full text

Read in full on 2026-11-20, each at its own file or page. A source reached at abstract depth only is listed last and is
NOT USED for this ask.

| Source | Access | Quoted | Bears on |
|---|---|---|---|
| The ruling, R-CL577-1, ledger addendum 1091, as carried in `config/rule_programme.yaml`'s header | full text, our record | *"i shouldnt be deciding these things. there have to be multiple rules and they have to be well, researched,tested, break tested, simulated and added"* | (C): a rule with no source is not "well, researched" |
| The register's own rule, `config/rule_programme.yaml` header | full text, our record | *"A change to a gate, a threshold or a bar stays Hussain's, and nothing in this file is one."* | (D) |
| The register's definition of designed, same header | full text, our record | *"An older family that happens to trade at that speed does not count, because the coverage note measured it does so by accident of its bar-count settings."* | (E) |
| The precedent, `closed_cells`, crypto 15m and 1h, dated 2026-11-06 (addendum 1100) | full text, our record | *"At the registered 180 bps round trip a day-length hold cannot pay."* and *"reopen_when: a venue or tier whose registered crypto round trip is under 40 bps"* | (A): the form a closure takes |
| The reader, `adaptive_apex/research/rule_programme.py` `owed` docstring | full text, our code | *"A closed cell owes nothing until the fact named in its `reopen_when` is true, and a person or the nightly reads that, not this."* | (A): who reads the reopen fact |
| The cost door's own basis, `adaptive_apex/research/rule_bench.py` | full text, our code | *"R-CL577-2, PROVISIONAL. The largest annual gross Sharpe a rule may need just to pay for its own turnover. CHOSEN A PRIORI"* | (A): every closure stands on a door that is itself provisional |
| The target's own basis, `research/R-CL577-rule-programme.md` | full text, our note | *"the target of two designed rules a cell. A coverage target, gating nothing."* (R-CL577-3) | (B): what a short cell costs |
| Against closing: addendum 1305's LEFTOVERS line, `MILESTONE_LEDGER.md` | full text, our record | *"seven cells stay short of the target, each named by `tools/rule_programme.py owed`"* | (B): the prior practice was to leave them owed and visible |
| Caporale & Plastun 2020, J. Economic Studies 48(1) 211-222 | full-text HTML | *"This position should then be closed at the end of the day."* and the method *"does not incorporate transaction costs (spread, fees to the broker or bank, swaps, etc.)"* | (C): the one sourced sub-day FX structure, uncosted at source |
| Mroziewicz & Slepaczuk 2026, arXiv 2602.10785 | HTML, the first 100k of 133k characters | *"The strategy becomes unprofitable at a cost level of around 0.4% per transaction"* | (A) on crypto: the highest break-even read is under half the registered 90 bps a side |

Abstract-only, NOT USED for this ask (listed so no reader takes their absence for an oversight):
- Neely & Weller 2003 (JIMF): abstract-only, NOT USED.
- Zarrabi, Snaith & Coakley 2017 (IRFA): abstract-only, NOT USED.
- Hutchinson et al. 2022 (RIBAF): abstract-only, NOT USED.
- Caporale, Gil-Alana & Plastun, Computational Economics: abstract-only, NOT USED.
- Bysik & Slepaczuk 2026 (arXiv 2606.00060): abstract-only, NOT USED.

**What the full texts change against step 1.** Two things. The cost door every closure stands on is R-CL577-2, which its
own comment marks PROVISIONAL: a closure built on it inherits that, and (A) must say so. And the target a short cell
misses is, in its own words, *"A coverage target, gating nothing."*: an owed line costs a hand, never a trade, which makes (B) cheaper than step 1 made it sound
and puts the weight on whether a hand with no new fact in it is a cost worth removing.

## Step 3: the options refined, and the recommendation

Steps 1 and 2 broke (A) in three places, and each break has a repair that keeps it honest:
1. **Its reason overclaimed.** Refined: a closure states only what the census holds, that no rule holding under one day
   passes the cost door on the cell, and names the hunted families that do pass with their multi-day holds and stay hunted.
2. **Its reopen fact is read by nobody.** Refined: each closure carries its reopen round trip as a NUMBER beside the
   prose, and `rule_programme.owed` reads it against the registered round trip, so a closure whose condition has come
   true prints as owed work the same way a short cell does. A closure that cannot reopen itself is option (B)'s hand
   problem turned into silence, which is worse.
3. **It stands on a provisional door.** Refined: the closure says so in its own entry, so a ruling on R-CL577-2 that
   moves the door is seen to reach these five cells.

(B) refined is (A') without the closure: it could carry the same census and print the same lines forever. It still hands
a session the row each wave with no new fact, and it leaves CL-777 and L98 unable to close on any evidence.
(C) has no honest refinement: a source is what it lacks. (D) and (E) are not engineering's, and are laid out for Hussain
below because fx 4h and crypto 8h are where (E) would change the table.

**Recommendation: (A'), the refined closure, for all five cells.** The reason: on our stores no rule holding under a day
pays at the registered cost on any of them (0 of 70 family-cells, and the one sourced sub-day structure benched reads
1.26 to 1.46); three graded research passes found no costed source; an owed line there produces hands and no rules;
and with the reopen figure machine-read, closing loses nothing that leaving open keeps, because the day the registry
makes a sub-day rule payable the cell prints as owed again. It is not recommended as a statement that these cells
cannot be traded: 17 family-cells of slow hunted rules pass the door there and keep running.

**What Hussain is asked.** Confirm (A') for crypto 4h and 8h and fx 15m, 1h and 4h; or send any cell back to owed
RESEARCH (B). And, his alone and not recommended either way: whether the hunted families that pass the door on a cell
should count toward its two designed rules (E), which would read fx 4h and crypto 8h as FULL today and is a change to
what the coverage table counts.

**What step 4 must show before this is presented.** That the reopen figure in each closure is the round trip at which its
benched reading is exactly 1.0, and that the reader returns a closure when, and only when, the registered round trip is
under that figure. If either fails, (A') is not ready and the figures are recomputed.

## Step 4: pre-registration (written before the reader, the gate or any run of either)

No code for the reader exists when this is committed, and the gate `scripts/mc_cl777_closure_reopen.py` is committed
alone after it. Nothing below has been run. This changes no door, threshold, target or bench constant.

**What is built after this commit.**
- `config/rule_programme.yaml`: each wave 4 `closed_cells` entry gains `reopen_under_bps`, a number per interval, beside
  its prose. The two older closures (equity sub-day, crypto 15m and 1h) are not given one by this ask: the equity one
  reopens on a measured spread (CL-286), not a round trip, and the crypto one keeps its ruled prose of 40 bps as a number.
- `adaptive_apex/research/rule_programme.py`: `ClosedCell.reopen_under_bps`; `reopen_due(prog, registered_bps)`, which
  returns one REOPEN line per closed (market, interval) whose market's registered round trip is UNDER its figure;
  `unread_closures(prog)`, which names every closed cell carrying no figure, so a closure nobody can read is listed and
  not silent; `owed` takes the registered round trips and appends the due lines.
- `tools/rule_programme.py` `owed` passes the registry's round trip for each market's cost reference, as the bench reads it.

**The figures, each derived from a committed bench record (R1: derived from data), floored to one decimal.** A cost
reading is linear in the round trip, so the round trip at which a benched reading R (taken at round trip r) is exactly
1.0 is r / R.
- crypto 4h: 180.0 / 2.944 = 61.1 (wave 3, `abnormal_fall_subday`, the record's own three decimals). crypto 8h:
  180.0 / 2.415 = 74.5.
- fx 1h and fx 15m: 12.4 / 1.659 = 7.4 (wave 4, `abnormal_day_momentum` at 1h: the record's 1.462 times
  sqrt(5,748 / 4,464), the dead-span correction wave 4 pre-registered).
- fx 4h: 12.4 / 1.259 = 9.8 (the smaller of wave 4's two readings).
- crypto 15m and 1h: 40.0, the ruled prose of 2026-11-06, carried as written.
The register's prose says 60 and 74 for crypto 4h and 8h; the number field carries the derived figure and the prose is
corrected by dated edit to match.

**The gate, `scripts/mc_cl777_closure_reopen.py` (R24 literal; seeded draws plus the shipped register and records).**
- J1: on drawn rules (trades, exposure, vol, round trip), `rule_bench.cost_sharpe` at round trip r / R reads 1.0.
- J2: for each wave 4 closure, the record's reading scaled to the register's figure is at or under 1.0, and scaled to the
  figure plus 0.1 bps is over 1.0: the figure is the flip point, floored.
- J3: on 2,000 drawn registries a market (round trips from 0.2 to 1.5 times each figure), `reopen_due` lists a
  (market, interval) exactly when the drawn round trip is under its figure.
- J4: at the round trips the wave 4 records carry (12.4 and 180.0), nothing is due.
- J5: every wave 4 closure carries a figure, and `unread_closures` names exactly the closures that carry none.
- Plants, each RED on its own invariant: `never` (a reader that returns nothing, J3), `always` (J3 and J4),
  `wrongmarket` (crypto figures read against the fx round trip, J3), `sqrt` (the figure taken as r over the square root
  of R, J2), `nofigure` (a wave 4 closure stripped of its number, J5).
- Seeds: fixed 20261120 and 777, fresh 739940 (the run day's ordinal).

**Decision fixed now.** GREEN on the three seeds with all five plants RED: (A') is presented as recommended, and the
register's wave 4 reasons are corrected by dated edit to the census's wording. Any J failing on the shipped register:
the ask is NOT presented, the failing figure is recomputed from its record and the gate re-run, and the note says so.
A plant reading GREEN: the gate has no power on that invariant, said in the results, and the ask is not presented on it.

**What would make this wrong, written first.** The gate proves the reader and the arithmetic, not the judgement: it
cannot show that closing is better than leaving owed, which rests on steps 1 to 3. The figures inherit the provisional
cost door (R-CL577-2) and each benched rule's own thin sample (6 to 12 trades a pair at fx 1h). A reopen line fires on
the registry's figure for one reference instrument a market, so a cheaper tier on another instrument is not seen.

## Results against the pre-registration at 3ae47044

Order on the record: steps 1 to 3 at bf616cc9, 21e6150f and 171bd399; the pre-registration at 3ae47044; the gate alone
at 1c28b7bd, unrun and not edited since; the reader built after it; this commit carries the reader, its tests, the
register's figures and the results.

**Simulation, `scripts/mc_cl777_closure_reopen.py`** (records `closure_reopen_gate_seed*.json` beside the census).
GREEN, 5 of 5, on fixed seeds 20261120 and 777 and fresh 739940.
- J1: 2,000 drawn rules, the reading at r / R is 1.0 to within 4.4e-16.
- J2, measured on this tree from the committed bench records: crypto 4h figure 61.1 reads 0.9993 and 1.0010 a tenth of a
  bp above; crypto 8h 74.5 reads 0.9995 and 1.0009; fx 1h and 15m 7.4 read 0.990 and 1.003; fx 4h 9.8 reads 0.995 and
  1.005. Each figure is the flip point, floored.
- J3: 2,000 drawn registries, 0 wrong. J4: at 12.4 and 180.0 nothing is due. J5: all five wave 4 cells carry a figure,
  and `unread_closures` names exactly the four equity cells, whose closure reopens on a measured spread (CL-286).
- Plants, all RED: `never` (J3), `always` (J3, J4), `wrongmarket` (J3, and J4 as well, which the pre-registration did
  not predict: the fx round trip of 12.4 sits under both crypto figures), `sqrt` (J2), `nofigure` (J5, and J2).

**Built as pre-registered.** `ClosedCell.reopen_under_bps`, `rule_programme.reopen_due` and `unread_closures`;
`tools/rule_programme.py owed` reads the registry's round trip for each market's cost reference and prints a due closure
as a REOPEN line, and an unpriced market as UNREAD; the register carries the figures (crypto 4h 61.1, 8h 74.5; fx 15m and
1h 7.4; fx 4h 9.8; the older crypto closure's ruled 40.0). The prose figures 60, 74 and 7.5 were rounded by hand and are
corrected beside themselves. Per the decision fixed in the pre-registration, each wave 4 reason gained a dated correction
in the census's words: the cell is not empty of rules that pay, the passing families are named by count with their
shortest hold and stay hunted, what is closed is the owed research line, and the door it stands on is provisional.

**What the reader does today, read on this tree:** `tools/rule_programme.py owed` prints *"nothing owed: every cell is at
its target or closed with a reason"* at the registered 12.4 and 180.0 bps; at a planted fx round trip of 7.39 it returns
fx 15m, 1h and 4h (test `test_plant_a_cheaper_registry_reopens_exactly_the_cells_whose_figure_it_is_under`).

**Tests.** `tests/test_cl777_closure_reopen.py` 13 collected, 13 passed; with the six other files that read the
register, 148 collected, 147 passed, 1 deselected.

**Break test before adopting.** Reused holdout: none, no return of a rule is read anywhere in this ask. Hindsight: the
figures and the gate were fixed at 3ae47044 before the reader existed; the census of step 1 was read before the
recommendation and is its evidence, not its test. Small N: four reference series a cell; the fx 1h reading rests on 6 to
12 trades a pair. Uncounted trials: none spent. Cost differences: every figure is a registry round trip for one reference
instrument. A settled ruling re-opened: none; R-CL577-2 and R-CL577-3 are read, not moved. An existing module duplicated:
none; the reader extends `rule_programme` and the closure form is prod-53's.

**Limits.** The gate proves the arithmetic and the reader, never that closing beats leaving owed. Nothing calls
`owed` nightly yet, so a due REOPEN line is seen when a session or a person runs the tool; the line exists now, its
schedule does not. The equity closure stays unread by design and is named as such.

**Agreement:** the three legs agree. Our stores (the census: 0 of 70 family-cells pass the door holding under a day),
the simulation (each figure is the round trip where its benched reading is exactly 1.0, and the reader returns a closure
exactly under it) and the sources (the precedent closure's form; no costed sub-day source) all support the refined
closure. They DISAGREED with wave 4's own wording, which said the cells hold no rule that pays: 17 family-cells of slow
hunted rules do, and the register now says so. The recommendation of step 3 stands: (A') for the five cells, with (E)
laid before Hussain as his alone.
