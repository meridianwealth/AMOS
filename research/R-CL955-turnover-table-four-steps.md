# R-CL955 — the families' turnover table: whether and how to re-measure and date it (CL-955, F260-TURNOVER-TABLE-STALE), four steps

Session A5, worktree wt-A5, 2026-11-20 (`date -u`). Cluster F260-TURNOVER-TABLE-STALE, row CL-955 (logged by A14 from R-CL895-1 F5), handed for the FOUR STEPS ONLY: the row reads *"needs_ruling YES - whether to re-measure `TURNOVER` on F198's series and date each figure (a new number in a decision path); four steps owed before it is asked"*.

**Nothing is changed by this note.** `scripts/loop_background.py`, `scripts/loop_kk_queue.py`, `scripts/loop_first_pass.py` and `adaptive_apex/research/pilot_test.py` stay as they are until Hussain rules.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

The row's claim, with its file and quote: `scripts/loop_background.py` `TURNOVER` records *"`rsi_reversion` 0.0125, `stretch_reversion` 0.0207, `breakout` 0.0271 and `seasonality` 0.0483 flips per bar, and the same rules re-measured on F198's longer series make 0.0214, 0.0357, 0.0442 and 0.0892, 1.6x to 1.8x the recorded figure; nothing re-measures the table or dates its figures"*.

The route stopped at **step 3, the provenance and its scope**, and the provenance contradicts itself, which under R4 (a) is the finding:

- the table's own basis comment says every figure was *"measured 2026-09-01 as position flips per bar of each family's GRID candidate over six cached series (AMD, AAPL, MSFT, XOM, BTC, ETH), the same definition as addendum 99's Phase-1 measurement"*;
- addendum 99 §1.4 says its figures were *"Measured on EFA/GSG/IEF/SPY/VNQ, 4,800 bars per asset after warm-up"*, and `scripts/phase1_measurements.py` says how: *"A ROUND TRIP IS COUNTED AS AN IN-MARKET RUN BOUNDED BY FLAT BARS"*, an in-market run being a run of bars with a nonzero strategy return.

Two owners, two units, two baskets. Step 4 of R4 (who consumes the value) and step 5 (the store of what happened) then decided how much of it matters (§1.2).

### 1.1 What the measurement found before any option is weighed

**Method.** `research/measure_cl955_turnover_staleness.py`, read-only, positions only (no return, no holdout boundary, no cost is read). Record `artifacts/cl955_turnover/step1_run1.json`, measured 2026-11-20 against the live cache `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`. Two legs:

- **The 2x2.** For every family in both today's `run_specifications` and the copy at d8837d81 (the last `run_specifications` commit before the table landed at 8529976b on 2026-09-01; 16 families), flips per bar of the GRID candidate on the six names, with the rule as it was then and as it is now, on the series cut at 2026-09-01 and on the whole series. The old rules are exec'd from the old copy's own source, never imported.
- **Leg P.** Addendum 99's own method, `phase1_measurements.turnover_table`, re-run today on the frozen ETF prices (`artifacts/gtaa5_basket_prices_raw.csv`, `artifacts/asset_class_proxies.csv`; 5,052 aligned bars, 2006-07-21 to 2026-08-20), next to the same positions counted in flips.

**F1. Neither the rule nor the period moved the four figures.** Across all 16 families, the rule as it was at d8837d81 and the rule today give the same flips per bar to every digit (largest difference 0.0000). The series cut at 2026-09-01 and the whole series differ by at most 0.78% in any family. The old rule on the cut series already reads `rsi_reversion` 0.0214, `stretch_reversion` 0.0356, `breakout` 0.0440, `seasonality` 0.0892: the "re-measured" figures were true on the day the table was written.

**F2. The six odd figures are addendum 99's, in addendum 99's unit, on addendum 99's basket.** Leg P reproduces them to four decimals as Phase 1 run starts on the ETFs:

| family | `TURNOVER` | Phase 1 run starts, ETFs, today | flips, ETFs | flips, six names (2026-09-01 basket) |
|---|---|---|---|---|
| `breakout` | 0.0271 | 0.0271 | 0.0478 | 0.0442 |
| `ma_cross` | 0.0221 | 0.0221 | 0.0339 | 0.0260 |
| `rsi_reversion` | 0.0125 | 0.0125 | 0.0205 | 0.0214 |
| `seasonality` | 0.0483 | 0.0483 | 0.0954 | 0.0891 |
| `stretch_reversion` | 0.0207 | 0.0207 | 0.0383 | 0.0357 |
| `ts_momentum` | 0.0176 | 0.0176 | 0.0250 | 0.0203 |

The other ten families measured on 2026-09-01 reproduce as flips on the six names (`log_corridor` 0.0024 / 0.0024, `hull_ma` 0.1079 / 0.1086, `macd` 0.0827 / 0.0835, `martingale_dca` 0.6464 / 0.6278). The eight later families each name their own basket and bar size in their own comment (15m, FX daily, FX 8h). **So `TURNOVER` is not one measurement gone stale: it holds at least three bases, and the row's four are the four of addendum 99's six whose two units differ most.** `ma_cross` and `ts_momentum` are in the same state at 1.18x and 1.15x; the validation the comment cites (*"ma_cross re-measures 0.0246 on this basket vs the 0.0221 recorded then"*) compared flips on the six names with run starts on the ETFs.

**F3. Phase 1's run starts are not exact round trips either.** On the ETFs, run starts over flips/2 is 1.01 (`seasonality`) to 1.41 (`ts_momentum`). The cause, measured: a held bar whose next-bar price change is exactly zero ends a "run" under a nonzero-return test, and 0.8% of held bars are such bars (`ts_momentum` 129 of 15,979; about 122 extra run starts against 300 completed trips). `phase1_measurements.py` names the under-count of a reversing rule, not this over-count.

**F4. F254's halving converts the run-start figures a second time (logged CL-965).** `loop_kk_queue` hands the gate `completed_trips_prior(TURNOVER[family])` for four of the six, and `loop_first_pass` hands `completed_trips_prior(0.0176)` under the label *"ts_momentum's position FLIPS per bar (Phase 1)"*, added by 363ca9e4 to a figure landed 2d8b054d. Their priors today: `breakout` 0.0135, `rsi_reversion` 0.0063, `seasonality` 0.0242, `stretch_reversion` 0.0103, `ts_momentum` 0.0088, against completed trips of 0.0221, 0.0107, 0.0446, 0.0178, 0.0102 on the six names. The loop's own gate prior is `min(TURNOVER.values())` halved, `log_corridor`'s 0.0024 flips, a true flips figure, so `GATE_TRIPS_PER_BAR` (F254) is right.

**F5. Who consumes the four figures today: nobody that runs.** R4 step 4, every reader at this tree's head:

- the pilot window no longer reads any table: F198 and F240 size it off the cell's own development positions (`loop_background` `dev_unit.trips_per_bar`, `loop_kk_queue` `cell_dev_unit`, `counterfactual_cost_rejudge` `dev_trade_unit`). The row's *"every pilot-window size read the recorded figure"* is stale since F240;
- `loop_kk_queue`, `loop_first_pass`, `loop_open_universe`, `loop_extended_pilots`, `loop_ku_pass` and `loop_ku_continue` last wrote their outputs on 2026-08-28 (`data/forward/*.json` mtimes) and no standing loop invokes them;
- the standing loop reads only the table's MINIMUM, `log_corridor`, which re-measures unchanged (F1);
- `rule_programme` reads only whether a family is in the table;
- four research scripts (`mc_f12_station_rejudge`, `replay_judged_row`, `mc_cost_wiring_proposal`, `mc_judge_fill_cost_configs`) fall back to `TURNOVER.get(family, 0.02)` when a rule makes zero flips.

And R-CL895-1 F3 stands: no verdict reads a data-gate cell. **So no decision anyone makes today rests on the four figures.**

### 1.2 The options, each broken alone

| | What is done to the table |
|---|---|
| SQ | nothing |
| O1 | the row's ask: re-measure the four families on F198's series (flips, six names) and date each figure |
| O2 | re-measure EVERY entry in one unit, on one basket per bar size, each entry carrying its unit, basket, bar size and date |
| O3 | no table: measure the candidate's turnover where it is used, on the reference basket |
| O4 | no new number: state each entry's unit and basis beside it, and have every converter read the stated unit (the run-start entries are not halved) |
| O5 | a re-measure check: a test or health check that recomputes each entry from its stated basis and fails when it differs, or when the rule's source changes |
| O6 | retire the per-family readers that no loop runs, so only the minimum remains in a decision path |

**SQ.**
1. The table claims one unit and holds two (F2); its validation sentence is false (F2).
2. F254's halving is wrong for six entries (F4, CL-965), and any new caller that trusts the comment repeats it.
3. Nothing re-measures it. But measured: nothing it describes has moved. In 2.5 months the period effect is under 0.8% and the rule effect is zero (F1).
4. **What survives:** no running decision reads the four figures (F5), so the cost of SQ today is the next reader, not a present wrong decision.

**O1, the row's ask.**
1. It is built on a misidentified gap: the figures are not stale, they are in another unit (F1, F2). Re-measuring "the four" leaves `ma_cross` and `ts_momentum` in run starts, so the table would still hold two units and F254's halving would still be wrong for two entries.
2. It silently moves those four from the ETF basket to the six names, a change of basis nobody asked for.
3. Dating each figure answers a drift that F1 measured at under 0.8%. What actually changes these figures is a change of rule or candidate, which a date does not catch.
4. It is a NEW NUMBER in a decision path (the delegation interval) for a path no loop runs (F5).
5. **What survives:** the four would at last be in flips on the six names, so F254's halving would become right for them.

**O2, the whole table re-measured in one unit.**
1. It fixes F2 and F4 at the root: one unit, so one conversion.
2. It is a new number for every family at once, 24 entries, in a gate path and in four research fallbacks.
3. It must choose a basket per bar size, and the eight later families were each measured on the names they are hunted on (FX, 15m). Forcing one basket moves them off those names: a scope rule, not a measurement.
4. Dated entries still go stale only when a rule changes (F1), and a date does not show that.
5. The 2026-09-01 measurement was itself one run with no script committed (the comment names none), so its own reproducibility is the open item O2 would also have to close.

**O3, measure at the point of use.**
1. No table, so nothing goes stale and there is no unit to misread.
2. Cost, measured: the 2x2 leg took 4 m 41 s for 16 families x 6 names x 4 cells, about 3 s per family per pass on the six names. That is affordable once a night but not inside a per-cell loop.
3. R-CL-22 asks for *"bars x family a-priori turnover"*. A figure measured on a fixed reference basket is still a-priori to the instrument under test, so it does not bind the rule at the gate. But it moves the number every night, so every gate record would rest on a figure nobody pinned. That needs its own ruling.
4. It does not by itself say which basket, which is O2's scope rule again.

**O4, state the unit; no new number.**
1. It fixes F4 (CL-965) without a new figure: a converter halves a flips entry and leaves a run-start entry as it is.
2. But F3: Phase 1's run starts over-count completed trips by up to 1.41x, so passing them through as round trips is not exact either. It overstates the gate prior for `ts_momentum` by 41%, on the side that calls a cell testable too readily.
3. It does not re-measure anything, so the row's "never re-measured" half stays open, and the figures keep resting on two baskets.
4. **What survives:** it is the only option that moves no number and still makes the table's unit true of every entry.

**O5, a re-measure check.**
1. Of everything F1 measured, a check keyed on the rule's source and candidate is what would catch the actual way these figures go wrong: a change of rule, not a change of market.
2. Addendum 99's basket is a frozen artifact in the tree, so its six figures can be reproduced exactly inside a test (leg P did, to four decimals). The six names' cache is a live store, so a check on the 2026-09-01 entries cannot run in the sealed suite. It must be a health check, with a tolerance that is itself a new number.
3. Alone it changes no figure. It turns F2 from silent into loud.

**O6, retire the dormant readers.**
1. It removes the decision paths in which the four figures sit (F5), so the question of their value stops being load-bearing.
2. Those scripts are one-shot passes of 2026-08-28, kept as the record of what was run, and removing their reads would change the record's own code. That is an append-only-adjacent rewrite, not a measurement.
3. It leaves the table's unit claim false for any future reader.

### 1.3 What step 1 leaves for steps 2 and 3

- The gap the row names is misidentified. The table is not stale; it is unlabelled, holding three bases under one comment (F1, F2). Per R3, the finding is recorded rather than built on the row's reading.
- What is wrong today is CL-965 (F254's double conversion), at no running decision (F5).
- The over-count in Phase 1's own method (F3) means no entry of the six is in completed trips. Only a re-measure (O1 or O2 for those six) puts them there.
- Step 2 owes sources on two questions: whether a planning value should be re-estimated on a schedule or on a change of its inputs, and how a measured constant should carry its unit and basis.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched and quoted in full text

Two questions from §1.3. Three research-leg agents fetched the sources on 2026-11-20. Every PDF quote below was checked in this session against the fetched PDF with `pypdf` (scratchpad `verify_quotes.py`, `verify_quotes2.py`), and its page is the PDF's page. The four HTML quotes (rows Q2-1 to Q2-4) were read by the agent from the live page and were not re-checked here; they are marked so. Mars Climate Orbiter's Board report and Wen et al. 2019 could not be fetched (compressed bytes), and nothing is quoted from either.

### 2.1 Q1 — re-estimate on a schedule, or on a change of the figure's inputs?

| Grade | Source | Full-text quote (page) | What it does NOT show |
|---|---|---|---|
| A (definitions; peer-reviewed, ACM Artifacts Evaluated; no field claim) | Mokhov, Mitchell, Peyton Jones, "Build Systems à la Carte", ICFP 2018, doi 10.1145/3236774 | p.3, Def 2.1: *"A build system is minimal if it executes tasks at most once per build and only if they transitively depend on inputs that changed since the previous build."* p.14, §4.2.2: *"record the values/hashes of dependencies used last time, and if something has changed, the key is dirty and must be rebuilt"*. p.23, §6.3: *"Some tasks depend on untracked values"* ... *"Tasks that do have untracked dependencies can be marked as volatile, a technique Excel takes with the INDIRECT function, removing the untracked dependency at the cost of minimality."* | Up-to-date with declared inputs, not valid as the world moves. Input-keyed recompute is right only when every input is tracked. |
| A− (peer-reviewed survey, not a replicated measurement) | Gama, Žliobaitė, Bifet, Pechenizkiy, Bouchachia, "A Survey on Concept Drift Adaptation", ACM CSUR 46(4), 2014 (author's accepted copy) | p.20: *"The blind adaptation strategies adapt the model without any explicit detection of changes."* *"The main limitation of the blind approaches is slow reaction to concept drift"*; they *"forget old concepts at a constant speed independently of whether changes are happening or not"*. p.21: *"The informed strategies are reactive"*. p.4: *"only the changes that affect the prediction decision require adaptation"*. | Online learners with label feedback; no figure for the cost of either policy. |
| A− (peer-reviewed; free software, nothing sold) | Baumann, Pilz, Kieser, "blindrecalc", The R Journal 14/1, 2022 | p.1: the nuisance parameter is re-estimated *"after a certain number of outcome data is available"*. p.3: *"this inflation arises if the sample size recalculation is performed too early"*. | Clinical trials; one re-estimate at a planned point, never on a calendar. |
| C (normative, non-binding, nothing sold; IN FORCE) | Fed/OCC/FDIC SR 26-2, "Revised Guidance on Model Risk Management", 17 Apr 2026 (letter and attachment) | letter p.1: it *"supersedes and replaces SR letter 11 -7"*. attachment p.9: *"The timing, nature, and frequency of validation activities vary based on model purpose, model methodology, frequency and scope of model changes, data limitations, and other practical constraints."* p.9: monitoring weighs *"potential changes in products, exposures, activities, clients, data relevance, or market conditions"*. p.8: users benefit from *"periodically reviewing relevance"*. letter p.5: *"The term 'model' in this guidance excludes simple arithmetic calculations, such as those found within spreadsheets, as well as deterministic rule- based processes and software where there are no statistical, economic, or financial theories underpinning their design or use."* | Bank models. "At least annually" does not appear (read, all pages). Whether a deterministic rule's flips per bar is a "model" is not decided by the text. |
| C (normative, SUPERSEDED) — **argues the other way** | Fed/OCC SR 11-7, 4 Apr 2011 (attachment; and FDIC's copy) | p.9 (FDIC copy): *"at least annually but more frequently if warranted"*; a review *"could simply affirm previous validation work"*; *"Material changes to models should also be subject to validation"*; full validation *"at some fixed interval"*. p.8 (attachment): *"initially conservative assumptions may not remain conservative over time."* p.11: *"in particular whenever there is a material change in the model"*. | The annual figure has no basis in the text. A scheduled REVIEW that may affirm, not a scheduled re-estimate. |
| B (36 Google teams interviewed; Google sells TFX and cloud ML, which the paper promotes) — **both ways** | Breck, Cai, Nielsen, Salib, Sculley, "The ML Test Score", IEEE Big Data 2017 | p.3: *"Understanding how model staleness affects the quality of predictions is necessary to determine how frequently to update the model."* *"Testing a range of ages can provide an age-versus-quality curve to help understand what amount of staleness is tolerable."* p.3: *"it's crucial to know the exact code that was run to produce a given learned model."* p.6: *"infrequently updated models also incur a maintenance cost"* ... *"even carefully written instructions may become stale or incorrect over this kind of time horizon."* | Cadence set FROM a measured curve; no drift figure for any quantity. |
| C (peer-reviewed venue, claims from experience, no measurement; Google) — **partly the other way** | Sculley et al., "Hidden Technical Debt in ML Systems", NeurIPS 2015 | p.7: *"Experience has shown that the external world is rarely stable."* p.7: *"if a model updates on new data, the old manually set threshold may be invalid"*. p.2: *"some of these consumers may be undeclared, silently using the output of a given model as an input to another system"*. p.3: *"Versioning carries its own costs, however, such as potential staleness"*. | No rate; the threshold goes stale when the MODEL updates, an input change. |

### 2.2 Q2 — how should a measured constant carry its unit and basis?

| Grade | Source | Quote (where) | What it does NOT show |
|---|---|---|---|
| A (international standard) | JCGM 200:2012 (VIM3) 1.19 "quantity value", jcgm.bipm.org/vim/en/1.19.html (Q2-1, HTML, agent-read) | *"number and reference together expressing magnitude of a quantity"*; Note 1: *"a product of a number and a measurement unit"* or *"a number and a reference to a measurement procedure"*. | Defines terms; prescribes no storage. Reading "run starts on the ETF basket" as the reference to a procedure is our mapping. |
| A (international standard) | JCGM 200:2012 2.9 "measurement result", jcgm.bipm.org/vim/en/2.9.html (Q2-2, HTML, agent-read) | *"set of quantity values being attributed to a measurand together with any other available relevant information"*. | "Relevant information" is not enumerated. |
| A (peer-reviewed guidance; not a measured effect) | Sandve, Nekrutenko, Taylor, Hovig, "Ten Simple Rules for Reproducible Computational Research", PLoS Comput Biol 9(10) e1003285, 2013 (Q2-3, HTML, agent-read) | Rule 1: *"Whenever a result may be of potential interest, keep track of how it was produced."* Rule 2: *"Whenever possible, rely on the execution of programs instead of manual procedures to modify data."* | No error rate; asks for the production path, not a unit field. |
| below A (arXiv preprint of an IEEE COMPSAC paper, not fetched) — **argues the other way** | Huang, Chen, Chen, Zhou, "Are your comments outdated?", arXiv:2403.00251 (Q2-4, HTML, agent-read) | *"developers sometimes neglect to update the corresponding comment when changing the code, resulting in outdated comments"*; *"Outdated comments are dangerous and harmful and may mislead subsequent developers."* | Source comments, not data tables; no rate for an annotation stored beside data. |
| A as an agency statement, PRELIMINARY | JPL release, 30 Sep 1999, Mars Climate Orbiter (agent-read) | *"one team used English units (e.g., inches, feet and pounds) while the other used metric units for a key spacecraft operation."* Weiler: *"The problem here was not the error, it was the failure of NASA's systems engineering, and the checks and balances in our processes to detect the error."* | One case; a hand-off between teams, not a mixed table. |

Not leaned on: OpenShrike data-027 (C, a rule text with no evidence).

### 2.3 What the sources do to the options of §1.2

1. **Recompute on a change of inputs, provided every input is tracked (Mokhov, A).** A turnover figure's inputs are the rule's source, the GRID candidate, the basket, the bar size and the series cut. F1 measured the series-cut input at under 0.8% over 2.5 months and the rule input at zero for the same code. Keyed on those, O5 is the "minimal" policy. The data cut is the untracked input (vendor revisions, new bars); Mokhov's remedy for an untracked input is "volatile", recomputed every build. Here that means a periodic re-measure of the data leg only, which is the narrow place a schedule belongs.
2. **A calendar on its own is the blind strategy (Gama, A−).** It reacts slowly and reacts at the same rate whether or not anything moved. That is O1's "date each figure": a date tells a reader the age, not whether the rule changed, and the rule is what moves these figures (F1).
3. **The argument the other way is SR 11-7's annual review, and it no longer stands as written.** SR 26-2 replaced it on 2026-04-17 and ties frequency to "frequency and scope of model changes" and materiality, while keeping "periodically reviewing relevance". Its p.4 treatment of immaterial models is to identify them and watch for the conditions under which they become material. That is F5's situation exactly: no running decision reads the four figures, so the sources' proportionate answer is to watch for a reader, not to re-measure for one that does not exist. Whether a flips-per-bar statistic of a deterministic rule is a "model" at all is open in the text (letter p.5 excludes "deterministic rule- based processes"); nothing below depends on it.
4. **Breck (B) sets the cadence from a measured age-versus-quality curve.** Our curve is F1: under 0.8% in 2.5 months, against which no schedule shorter than years is justified by drift. Breck's other point argues for O2's reproducibility leg: a procedure run once by hand rots. The 2026-09-01 measurement has no committed script (§1.2 O2.5); `research/measure_cl955_turnover_staleness.py` now reproduces it, and Sandve Rule 2 (A) asks for exactly that.
5. **A number without its unit or procedure is not a quantity value (VIM 1.19, A).** `TURNOVER`'s six run-start entries carry a reference (the comment) that is wrong for them, which is the F2 defect, and the internal-pilot design (Baumann et al., A−) says what such a figure is for: a planning guess, replaced by the trial's own estimate at a planned point. F198/F240 already do that for the pilot window (F5).
6. **The other way on Q2 (Huang et al.): a comment beside a value goes stale and misleads.** It did here: the comment's validation sentence compared two units (F2). So O4 done as a comment alone repeats the defect. The unit must be a field a converter READS, and a check (O5) must compare each entry with its stated basis. JPL's account points the same way: the error was a unit mismatch that the "checks and balances" did not detect.
7. **Sculley's undeclared consumers (C) are F5's four research fallbacks and `loop_first_pass`'s mislabelled 0.0176.** Not leaned on; it names, and the measurement in §1.1 shows.

**What step 2 leaves for step 3.** The sources favour: the unit and basis carried as data the converters read (VIM, Huang against comment-only); a recompute keyed on the rule's source and candidate (Mokhov), with the data leg the only periodic part (Mokhov's volatile, Breck's curve); and no re-measure for its own sake while no running decision reads the four (SR 26-2 p.4). None of them supports O1's date-only re-measure. None measures how often a calendar re-estimate catches a move an input trigger missed; across a regime change our own F1 does not speak either (E, worth pre-registering).

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.0 Sources that arrived after step 2's commit (8eb4d56a)

A third research leg on Q2 reported after step 2 was committed. Nothing in §2 is changed; what it adds is recorded here. Its quotes are HTML pages the agent read and were not re-checked in this session.

| Grade | Source | Quote | What it does NOT show |
|---|---|---|---|
| A (peer-reviewed; position paper, no error rate) — **the other way** | McKeever, Paçaci, Bennich-Björkman, "Quantity Checking through Unit of Measurement Libraries", MODELSWARD 2019 | §1: *"scientific developers have been able to manage their code without tool or static checking support"* | Argues burden and low adoption; measures no error rate. |
| A (peer-reviewed) — **the other way** | McKeever, "Discerning Quantities from Units of Measurement", MODELSWARD 2022 | §5: *"annotating all unit variables in a programme is costly."* and *"an average of 136 seconds to make a single correct annotation."* | The 136 s's task conditions were not read. |
| A (peer-reviewed) | Danish, Orchard, Rice, "Incremental units-of-measure verification", arXiv 2406.02174 | §5: *"Some files have comments describing the units-of-measure for many variables."*; a case study found *"an inconsistency in one equation where the program was attempting to convert a value from grams to micro-grams."* | Fortran models; comments carried units and the conversion bug got through anyway. |
| C (practitioner essay; the author sold FogBugz) — **the other way** | Spolsky, "Making Wrong Code Look Wrong", 2005 | *"it makes wrong code look wrong."* | Anecdote. |

**What it adds.** Both of our units are events per bar, so a dimensional checker (Pint, F# units, Ore et al.) cannot tell flips from run starts. The leg said this as its own reading; it is ours too: the distinction is a KIND of count (Spolsky's word), which only a per-entry tag that the converter dispatches on can carry. McKeever's measured burden, 136 s per annotation, is about 55 minutes for 24 entries once, so the burden argument does not bind at this size. Danish et al. are a second case where a comment carried the unit and a conversion bug still got through, the same as Huang et al.

### 3.1 Two measurements step 3 needed

**M1. The gate's direction, and what the halving does to the six run-start entries.** `adaptive_apex/research/data_gate.py` `evaluate`: *"`ok = estimated >= minimum_trades_per_cell`"* with *"`estimated = bars * family_trips_per_bar`"*. So an OVERstated prior calls a cell testable too readily, and an UNDERstated one is the conservative side. Against true completed trips (flips/2, step 1's record `artifacts/cl955_turnover/step1_run1.json`, `phase1_leg`):

| family | `TURNOVER` (run starts, ETFs) | halved ÷ true trips, ETFs | halved ÷ true, six names | passed through ÷ true, ETFs | passed through ÷ true, six names |
|---|---|---|---|---|---|
| `breakout` | 0.0271 | 0.57 | 0.61 | 1.13 | 1.23 |
| `ma_cross` | 0.0221 | 0.65 | 0.85 | 1.30 | 1.70 |
| `rsi_reversion` | 0.0125 | 0.61 | 0.58 | 1.22 | 1.17 |
| `seasonality` | 0.0483 | 0.51 | 0.54 | 1.01 | 1.08 |
| `stretch_reversion` | 0.0207 | 0.54 | 0.58 | 1.08 | 1.16 |
| `ts_momentum` | 0.0176 | 0.71 | 0.87 | 1.41 | 1.73 |

**F6. CL-965's double conversion is on the conservative side for every entry on both baskets measured (0.51 to 0.87 of true trips).** The defect is a false label, not a permissive gate. **And step 1's O4 (pass a run-start entry through as round trips) is broken by this measurement:** it overstates by 1.01x to 1.73x, the permissive side, worse than the code today. Halving a run-start figure is conservative exactly when run starts per bar do not exceed flips per bar. Here the ratio is at most 0.87, but nothing guarantees it: a series with many zero-change held bars (F3's cause) raises it.

**M2. Can every entry's code inputs be traced?** `inspect.getsource` of `run_specifications.SINGLE[family]` and the GRID candidate `GRIDS[family][1]` resolve for **24 of 24** `TURNOVER` families. **Four call module helpers that a hash of the rule alone would miss:** `bollinger_squeeze` and `divergence` (`_sd`), `macd` (`_ema`), `rsi2_trend` (`_wilder_rsi`, `_trend_ok`). Mokhov's untracked dependency is in our tree: the trace must cover the rule's helpers transitively, or it is blind for 4 of 24 (17%).

### 3.2 The refined options, each broken alone

| | What is done |
|---|---|
| **S1** | No new number. Each `TURNOVER` entry carries its unit (`flips` or `phase1_run_starts`), basket, bar size, measured date and the script that reproduces it, **as data beside the value** (VIM 1.19; Huang and Danish against comment-only). `completed_trips_prior` reads the entry's unit. A flips entry is halved exactly; a run-start entry is halved and labelled a CONSERVATIVE BOUND measured at 0.51 to 0.87 of true trips, never exact (M1). A **verifying trace** (Mokhov §4.2.2) sits beside each entry: a hash of the rule's source, its transitive helpers (M2) and its GRID candidate. A sealed test fails when the code moves under an entry that was not re-measured. The six run-start entries are also reproduced exactly in a sealed test from the frozen ETF artefacts (leg P). The data leg (series cut) is the untracked input; it gets no schedule (F1: under 0.8% in 2.5 months; Breck's curve; SR 26-2 p.4's immaterial-model watch). |
| **S2** | S1, plus re-measure the six run-start entries in flips **on their own ETF basket** (unit corrected, basis kept), so that every entry halves exactly. |
| **S3** | O1 as the row asks: re-measure the four on the six names and date them. |
| **S4** | Step 1's O4: state the unit, pass run starts through unhalved. |
| **SQ** | Nothing. |

**S1.**
1. It makes the unit claim true for every entry without moving a figure (F2), and it turns CL-965 from a silent double conversion into a stated, measured conservative bound (F6).
2. **Break: the conservatism is measured on two baskets, not guaranteed.** On a series whose held bars often show zero change (a stale-quoted or illiquid name), run starts can reach flips and the halving stops being conservative. Step 4 must measure the ratio over the whole daily cache, not two baskets.
3. **Break: the trace raises a false alarm on a formatting-only edit of a rule or helper.** Its remedy is a re-measure at about 3 s per family per pass (§1.2 O3.2) and a re-pinned hash: a known cost in minimality, which Mokhov accepts for an untracked input. It must be counted (step 4).
4. **Break: the trace sees code, not data.** A vendor revision of a cached series is untracked by design. F1 is one 2.5-month window; across a regime change it does not speak (E, step 2 §2.3).
5. It edits `scripts/loop_background.py` (the standing loop's module: constants, no decision changes; the minimum `log_corridor` stays a flips entry halved exactly), `adaptive_apex/research/data_gate.py` and the two dormant callers. It reaches the standing loop only through a release adoption.
6. Pre-adoption checklist (addendum 411): reused holdout, none (positions only, no returns); hindsight labels, none; small N per cell, the bound rests on 2 baskets until step 4 widens it; uncounted trials, the trace's false alarms must be counted; cost differences, none read; a settled ruling it re-opens, none (F254's R-CL895-1 option C halving stays, now per unit); an existing module it duplicates: `tests/test_cl937_gate_round_trip_prior.py` already holds every family long-or-flat, and S1 extends that file's unit check, not a new module.

**S2.**
1. Every entry halves exactly, and F3's over-count is gone from the table.
2. **Break:** six new numbers in a decision path (the delegation interval) for readers no loop runs (F5). Today it changes no decision, and F6 shows the present figures already err on the safe side.
3. It keeps addendum 99's basket, so unlike S3 it moves no basis.
4. **What survives:** it is the right act on the day a reader of the six becomes material again. That day is observable: a standing loop invokes `loop_kk_queue` or `loop_first_pass`, or a new caller reads `TURNOVER[family]` other than through `min()`.

**S3.** Broken in step 1 (O1) and not repaired by the sources. It re-measures four entries of six, moves their basket silently, and dates figures whose drift F1 measured at under 0.8%. It is Gama's blind strategy, with a date in place of a trigger.

**S4.** **Broken by M1.** Passing run starts through as trips overstates the gate's prior by up to 1.73x, the permissive side. It is worse than the code it would fix.

**SQ.** Broken in step 1: the unit claim is false (F2) and nothing checks it. M1 lowers its cost: the false claim errs conservative today.

### 3.3 Recommendation

**Adopt S1. Do not re-measure the four figures now (the row's ask, S3: no). Hold S2 for its trigger.**

- **For Hussain, one ask, R-CL955-1:** *re-measure `TURNOVER` and date its figures?* Recommendation **no**. Carry each entry's unit and basis as data, convert per unit, and guard the code inputs with a verifying trace (S1). Re-measure the six run-start entries in flips on their own basket (S2) only when a standing loop reads them per family again. Basis: F1 (rule effect zero, period effect under 0.8%), F5 (no running decision reads the four), F6 (the present double conversion is conservative, 0.51 to 0.87), Mokhov (A), Gama (A−), SR 26-2 (C, in force), VIM 1.19 (A).
- **S1 adds no number to a decision path.** Its labels are measured facts; its hashes are not thresholds.
- **What step 4 must test before S1 is adopted:**
  - (i) the conservatism of halving a run-start figure across the whole daily cache, not two baskets (S1.2);
  - (ii) the trace's detection rate and false-alarm cost on mutations of a rule, a helper and a candidate (S1.3, M2);
  - (iii) as a scenario-coverage check, whether S1 misses a case the sources name: the untracked data leg (S1.4).

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script exists)

Gate: `scripts/mc_cl955_turnover_basis.py`, written AFTER this commit and committed ALONE before any scored run. No series has been drawn and no mutation has been made. It reads the live adjusted cache through `adaptive_apex.research.held_book.load_adjusted_series` and runs every rule through the shipped path: `run_specifications.SINGLE` and `GRIDS` for positions, `StepView` as `research/measure_cl955_turnover_staleness.py` does, and Phase 1's run-start count as `scripts/phase1_measurements.turnover_table` counts it (`abs(v) > 1e-12` on `rs.dated_single`, a run start being an active bar whose previous bar is not active). It writes its record through `gate_report.write_record` and changes nothing else.

It tests the three things step 3 (§3.3) said S1 must survive. If a criterion fails, the recommendation changes as written under it, and nothing is re-tuned.

### E1 — is halving a run-start figure conservative beyond the two baskets? (S1.2)

**World.** Every daily file in the cache (1,339 `_daily.csv` stems on 2026-11-20) with at least 1,000 bars after `rs.WARMUP` is eligible. From those, 200 series are drawn without replacement per seed. On each one, the six run-start families' GRID candidates are run (`breakout`, `ma_cross`, `rsi_reversion`, `seasonality`, `stretch_reversion`, `ts_momentum`). Per (family, series) the gate records run starts per bar (Phase 1's count), flips per bar, and completed trips (flips / 2). A pair is admitted when it has at least 10 completed trips.

**Why halving can stop being conservative.** Halving a run-start figure stays at or below true completed trips exactly when run starts ≤ flips.

- **C1.** In each family, and pooled over all six, the share of admitted pairs with run starts > flips is **≤ 5%**.
  - *Chosen a priori:* a figure exceeded in more than one pair in twenty is not a bound worth the word.
- **C2.** No admitted pair has run starts / flips **> 1.25**.
  - *Chosen a priori:* above 1.25, halving overstates true trips by more than 25%. F6's least conservative entry, `ts_momentum` at 0.87, sits 13% under true; a single overstatement twice that size is material.
- **If C1 or C2 fails:** S1's label "conservative bound" is false. The recommendation becomes S2 (re-measure the six in flips on their own basket), and R-CL955-1's answer changes from "no" to "yes, for the six, not the four".

**Plant (RED, must fire).** A synthetic series built from a real eligible one, with 30% of its bars repeated at the previous close (stale quotes: zero change on held bars, F3's cause). It must give run starts > flips for at least one of the six families. Otherwise E1 cannot see a violation.

**Twin (GREEN).** The same real series unmodified.

### E2 — does a verifying trace catch every code change that moves a figure, at what false-alarm cost? (S1.3, M2)

**The traces compared.**

| Trace | What it hashes |
|---|---|
| **TF** (S1's trace) | the `ast.dump` of the rule's source, plus each module helper it calls (transitive, by name, within `run_specifications`), plus `repr` of the GRID candidate |
| **TR** (rule only) | the `ast.dump` of the rule's source plus the candidate, no helpers |
| **TS** (raw source) | TF's members, hashed as raw source text, not AST |

**Mutations**, per family, all 24 `TURNOVER` families, drawn per seed. Each mutated rule is exec'd into a COPY of the module namespace; the shipped module is never patched in place.

- **(a)** one numeric literal in the rule's AST, scaled by 1.1 or offset by +1 for an int;
- **(b)** one numeric literal in a helper the rule calls (the 4 helper-calling families only);
- **(c)** one GRID candidate value, scaled by 1.1 or offset by +1 for an int;
- **(d)** formatting only: a comment line and blank lines inserted, no AST change;
- **(e)** one local variable renamed: the AST changes, the behaviour does not.

For each mutation the gate records whether flips per bar change on two probe series (`SPY.US` and `AAPL.US` from the cache, whole series), and whether each trace changes.

**Criteria.**
- **T1.** Of the (a)-(c) mutations that change flips on a probe, TF detects **all**: 0 missed.
- **T2.** Of the (d) mutations, TF raises **0** alarms.
- **T3, reported, not a criterion:** TF's alarm rate on (e). That is the price of minimality, Mokhov §6.3, counted rather than hidden. Every such alarm costs one re-measure, about 3 s per family on the six names (§1.2 O3.2).
- **If T1 fails:** TF is not a verifying trace, and S1 adopts no trace; its unit labels stand alone. Fixing TF is a build, not this note.
- **If T2 fails:** S1's trace is TS-like, and its false-alarm cost is re-stated.

**Plants (RED, must fire).**
- TR misses at least 1 (b) mutation that changes flips (M2's blind spot made visible).
- TS alarms on at least 1 (d) mutation.

**Twin (GREEN).** TF on the unmutated rule is identical on two computations.

### E3 — the untracked data leg: does a year of new data move the figures? (S1.4, the scenario the sources covered: environmental drift, Sculley §7 and SR 26-2's "market conditions")

**World.** The 16 families measured on the six names on 2026-09-01. Flips per bar of the GRID candidate on the six names are pooled two ways: on each series cut at 2025-11-20 (one year before this note), and on the whole series.

**Criteria.**
- **D1.** In every family, |whole / cut − 1| **≤ 5%**.
  - *Chosen a priori:* below the 13% margin of F6's least conservative entry. A year's drift that size cannot by itself turn a conservative halving permissive.
- **D2, reported, not a criterion:** per family, max/min flips per bar across non-overlapping 3-year windows of the six names, pooled. This is the regime spread F1's single window could not show.
- **If D1 fails:** S1's "no schedule for the data leg" is broken. The recommendation adds a yearly re-measure of the data leg only (Mokhov's volatile input), still no date-only re-measure (S3).

**Plant (RED, must fire).** The same computation on a series whose last year is replaced by a regime-shifted copy (returns scaled ×3) must move at least one family by > 5%. Otherwise D1 is blind.

### Seeds, materiality, what the gate must not miss

**Seeds:**
- E1 fixed **20261120**, plus one fresh seed per run, drawn from the OS and printed (or `--seed`). Both are reported, 200 series each.
- E2 fixed **20261120 to 20261124**: five draws of the mutation sites.
- E3 has no randomness.

**Materiality.** The thresholds above are the materiality. Each is chosen a priori and its reason is stated with it. A plant that does not fire is a failure of the gate, not of S1, and the run is void.

**The scenarios the research covered that the gate must not miss:**

| Scenario | Source | Covered by |
|---|---|---|
| an untracked input | Mokhov §6.3 | E2 (b) and E3 |
| a formatting change that is not a change | Mokhov's minimality | E2 (d) and (e) |
| drift of the world | Sculley §7; SR 26-2 | E3 |
| a unit kind that a dimensional check cannot see | §3.0 | E1: the gate measures the two kinds separately and never converts one into the other |

## 5. Step 4c — results, against the pre-registration at e98f37b2

Gate `scripts/mc_cl955_turnover_basis.py`. Record `artifacts/mc_cl955_turnover_basis.json`, written by the run through `gate_report.write_record`. Seeds: E1 fixed 20261120 and fresh 1335735614; E2 20261120 to 20261124.

**Three runs, two of them died, both stated.**
- The gate was committed alone at 3f9729d0. Its first run died before any pair was scored: Windows refuses more than 61 pool workers. The cap was committed alone at 6c40679a.
- The second run, with the fresh seed the first had already drawn (1335735614, passed as `--seed` so no seed was re-drawn), scored E1 on both seeds and died at E2. Six rules are defined in `adaptive_apex.research.rule_library`, not `run_specifications`. **E1's printed results were seen before that fix.** The fix (e60b99c7, committed alone) touches only E2's lookup of a rule's own module. No world, criterion, threshold, plant or seed was changed.
- The third run reproduced E1 exactly on the same seeds, and is the record.
- **Every plant fired, so the run is valid. Verdict RED: C1 and C2 fail. T1, T2 and D1 hold.**

### E1 — halving a run-start figure is NOT conservative beyond the two baskets: C1 FAILS, C2 FAILS

200 series per seed (20 and 27 skipped as shorter than 1,000 bars). Admitted pairs: 1,188 and 1,189.

| family | run starts > flips, fixed seed | fresh seed |
|---|---|---|
| `breakout` | 6 / 200 (3.0%) | 1 / 200 (0.5%) |
| `ma_cross` | 50 / 199 (25.1%) | 43 / 198 (21.7%) |
| `rsi_reversion` | 48 / 197 (24.4%) | 38 / 197 (19.3%) |
| `seasonality` | 0 / 200 | 0 / 200 |
| `stretch_reversion` | 9 / 200 (4.5%) | 5 / 199 (2.5%) |
| `ts_momentum` | 73 / 192 (38.0%) | 61 / 195 (31.3%) |
| **pooled** | **186 / 1,188 (15.7%)** | **148 / 1,189 (12.4%)** |

- **C1 (≤ 5%) fails** in three families and pooled, on both seeds.
- **C2 (no pair above 1.25) fails:**
  - 100 pairs exceed 1.25 on the fixed seed, 69 on the fresh;
  - the worst ratios are 6.27 (`rsi_reversion` on MYR.US) and 6.44 (`ts_momentum` on FERG.US);
  - ratio quantiles, fixed seed: median 0.60, 90th percentile 1.16, 95th 1.42, 99th 2.25.
- **The violations are not one market.** Fixed seed, by exchange suffix: US 109 of 705, FOREX 38 of 168, CC 16 of 221, TO 10 of 42, plus KO, SW, LSE and CO.
- **The plant fired** on 5 of 6 families (CHFZAR.FOREX and IP.US with 30% stale closes); `seasonality` was untouched by it, as on the real series.

**What it means.**
- A Phase-1 run start is not a fixed fraction of a completed trip. On a typical series, halving it is conservative (median ratio 0.60). In the tail, each held bar with a zero return starts a new "run", and the run-start count runs up to six times the flips.
- **S1's label "conservative bound" is false.** F6's 0.51-0.87 was true of the two baskets measured and of no wider set.
- By the pre-registration's own words: **the recommendation becomes S2, and R-CL955-1's answer changes from "no" to "yes, for the six, not the four".**

### E2 — the verifying trace: T1 HOLDS, T2 HOLDS

- **Mutations:** 515 in all (a 115, b 40, c 120, d 120, e 120). 155 of the (a)-(c) mutations moved flips on a probe.
- **T1 holds:** TF missed **0** of the 155.
- **T2 holds:** TF raised **0** alarms on 120 formatting-only edits.
- **T3, reported:** TF alarmed on all 120 renames, none of which moved flips. Separately, 118 (a)-(c) mutations moved the hash but not the flips. That is the price of minimality, counted: each such alarm costs one re-measure.
- **Plants fired:**
  - TR (rule only) missed **14 of 14** helper mutations that moved flips. M2's blind spot is real, and wider than M2 counted: helpers reached transitively in each rule's own module exist for **8 of 24** families (`abnormal_day_momentum`, `abnormal_fall_fx`, `abnormal_rise_fx`, `bollinger_squeeze`, `divergence`, `ma_crossover`, `macd`, `rsi2_trend`), not M2's 4 of 24 by direct `run_specifications` names.
  - TS (raw source) alarmed on all 120 formatting edits.
- **Twin:** TF is stable on an unmutated rule.
- **What it means:** the trace S1 specified works as a verifying trace. It must hash the rule's AST, its transitive helpers in the rule's OWN module, and the candidate.

### E3 — the data leg: D1 HOLDS; D2 shows a regime spread the pooled figure hides

- **D1 holds.** Across 16 families, flips per bar pooled to 2025-11-20 against the whole series move at most 2.64% (`ma_cross` −2.64%, `ma_crossover` −1.82%, every other family under 0.6%).
- **D2, reported.** Max/min flips per bar across non-overlapping 3-year windows:
  - `dead_cat` 8.18, `ts_momentum` 5.92, `bollinger_squeeze` 2.22, `ma_crossover` 2.17, `ma_cross` 1.92, `log_corridor` 1.80;
  - every other family 1.15 to 1.56.
- **Plant fired:** the last year redrawn with returns x3 moved `dead_cat` by 12.3%.
- **What it means:** a long-run pooled figure barely moves in a year, so a schedule on the data leg buys nothing. But the same rule turns over up to eight times faster in one 3-year regime than another. Any single table figure is therefore a long-run average, not the turnover of a given window. That is why F198 and F240 size the pilot window off the cell's OWN development positions, and it is a reason the table should stay a fallback, not a pilot sizer.

### The recommendation, as the pre-registration fixed it

The ask for Hussain is **R-CL955-1: re-measure `TURNOVER` and date its figures?**

**Answer: yes for the SIX run-start entries, not for the row's four on the six names.** Concretely:
1. **S2.** Re-measure `breakout`, `ma_cross`, `rsi_reversion`, `seasonality`, `stretch_reversion` and `ts_momentum` in FLIPS per bar on their OWN basket (addendum 99's ETFs, frozen artefacts), so that F254's halving is exact for every entry.
   - Today's figures would become 0.0478, 0.0339, 0.0205, 0.0954, 0.0383 and 0.0250 (step 1, F2 table, "flips, ETFs").
   - These are six new numbers in a decision path, hence the ask.
2. **S1's two other parts stand:**
   - each entry carries its unit, basket, bar size, measured date and reproducing script as data (VIM 1.19);
   - a verifying trace (E2's TF) fails a sealed test when a rule, its helpers or its candidate change under an un-re-measured entry.
3. **No date-only re-measure and no schedule on the data leg** (D1; Gama; SR 26-2).
4. **CL-965 is then closed by the re-measure, not by a label.** Until it is, the six entries' halving is NOT known to be conservative (E1), at no running decision (F5).

**Agreement:** the three legs agree that the table is not stale but unlabelled (F1, F2), that a trace keyed on the code catches what moves these figures (Mokhov; E2 T1), and that the data leg needs no schedule (F1; E3 D1; SR 26-2). They DISAGREED on one point, and the simulation decided it: step 3 read the two-basket measurement (F6) as a conservative bound, and the sources had nothing against that. E1 shows it fails on 12-16% of cached series, up to 6.4x. The recommendation follows E1, as pre-registered.
