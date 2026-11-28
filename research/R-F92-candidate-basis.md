# R-F92 — the three candidates with no recorded basis (CL-328)

Cluster F92-CANDIDATE-BASIS-UNSTATED. Logged by prod-7a's F88 fold on
2026-10-19 and kept with prod-7a by amos-assistant. CL-328 was RULED by
Hussain the same day, verbatim *"yes"*, to option C of the solved proposal:
write the missing reasons now, labelled as written after use, with the
numbers unchanged.

## §0 Pre-registration (written before the build was run)

1. **Object.** The E15 candidate basis of `stoch_rsi`, `divergence` and
   `lead_lag`, which F88's recorded form read NO_BASIS: 747 judged rows and
   4 of 23 passes.
2. **Rule.** A basis is taken from an owner where one exists. Where none
   exists, the ruled reason is written and labelled retrospective. A
   number never moves: each candidate is pinned equal to the Section E
   library's.
3. **What would refute the approach:**
   - (a) a candidate that differs from the library's, which would mean the
     numbers were not fixed before the data;
   - (b) a reason that changes a verdict, a gate or a decision;
   - (c) a retrospective reason without its label.

## §1 Route (R4) — the owner F88 missed

**Step 1 (our own cached data).** `data/specifications/section_e_library_2026-08-25.json`
(ratified 2026-08-25, note *"WRITTEN BEFORE ANY DATA WAS EXAMINED"*,
committed 6c391fb 2026-08-25 13:36) carries an E15 record for every library
spec. F88 read only the GRIDS comments and §E15a and missed this owner.
CL-328's row said "no owner", which is half wrong:

- **S226 (`stoch_rsi`):** a basis exists. n=14 is the spec's own
  ("StochRSI(14)"). The 0.2/0.8 band is reasoned, before any data, from
  StochRSI spanning 0-1.
- **S266 (`divergence`) and S147 (`lead_lag`):** the library marks the
  candidate precedence SPEC, but the spec texts name no values: S266 says
  "lookback for lows; volume-decline threshold" and S147 says "lead-lag
  windows; trigger asset". **The SPEC label is false.** Clause (a): two
  owners disagree, and that is the finding. No reason for the numbers
  exists in any record.

**Step 5 (the record of what happened).** The numbers predate every look:
- the library was committed 2026-08-25 13:36;
- the first calibration looks were 2026-08-27 and 2026-08-28;
- GRIDS (added b0bfc7f, 2026-08-27) matches the library exactly, which is
  pinned by the test.

So no result chose the numbers. Only the written reason is missing.

## §2 Sources, both ways

**For the stoch_rsi basis (A/B).**
- Chande & Kroll, *The New Technical Trader* (1994) introduced StochRSI, the
  stochastic of RSI, spanning 0-1. A 14-period length and the 0.80/0.20
  trigger lines are consistently reported in secondary sources: StockCharts
  ChartSchool's *StochRSI* and MultiCharts' *Stoch RSI* documentation. The
  book was not read directly, and the basis text says so. *Grade B
  (practitioner text; the authors sell trading methods).*

**For a published lead-lag window (searched, none found).**
- Guo, Sang, Tu & Wang (2024), *Cross-cryptocurrency return
  predictability*, Journal of Economic Dynamics and Control 163: lagged
  returns of other coins predict a coin's return out of sample. This
  supports the effect, not a 10-bar, 5% trigger. *Grade A for the effect;
  silent on the numbers.*

**Against writing a reason after the fact.**
- R1 itself (CLAUDE.md, ruled 2026-08-05): *"A number whose basis arrives
  later is a number nobody can check at the moment it is used."* This is
  why the reason is LABELLED as late, and why the ruling, not this build,
  chose to write it.

| Grade | Source | Leg | Direction |
|---|---|---|---|
| B | Chande & Kroll 1994, via StockCharts and MultiCharts | literature | for: stoch_rsi's 14 and 0.2/0.8 |
| A | Guo, Sang, Tu & Wang 2024 | literature | against: no published basis for the lead_lag numbers |
| D | the Section E library and the git record, measured this session | own measurement | the numbers predate all data; two SPEC labels are false |
| D | `scripts/mc_f88_creation_form.py`, 20 seeds | simulation | after F92 all 5,497 judged rows' forms read COMPLETE; plants named |

**Agreement:** the sources and the record agree that stoch_rsi has a real
basis and that divergence and lead_lag have none. They disagree only in the
library's own SPEC label, which the record refutes. The ruling (option C)
chose to write the missing reasons, labelled late. The measurement shows
that does no harm to the numbers, because they were fixed first.

## §3 Built

- `scripts/loop_background.py` `FORM_BASIS`:
  - `stoch_rsi` cites the library and Chande & Kroll.
  - `divergence` and `lead_lag` carry the ruled reasons, each labelled
    *"recorded retrospectively 2026-10-19 ... the numbers were fixed in the
    Section E library 2026-08-25, before any data"*.
  - Each carries the library's false SPEC label as a `contradiction`.
- `adaptive_apex/research/creation_form.py` `record` takes
  `owner_contradictions`. They ride on the record beside the form and never
  change its verdict or digest.

## §4 Measured (`evidence@` in the addendum)

Before F92 (F88 as landed): 4,750 of 5,497 judged rows COMPLETE and 747
NO_BASIS. After: 5,497 of 5,497 COMPLETE. The 420 divergence and lead_lag
rows carry the owner contradiction.

## §5 Break-test

- **A number moves:** no. `tests/test_f92_candidate_basis.py` pins every
  candidate equal to the library's.
- **A reason fitted to results:** the numbers predate all data (§1); only
  the prose is late, and it says so.
- **History changes:** no. Old rows keep F88's form digest; new rows carry
  the new one.
- **A decision changes:** no. GATES is False, and an owner contradiction
  never changes a verdict (twin test).
- **Precedent:** the label is required, and it applies only where a pre-data
  record proves the numbers came first.
- **Known gap:** none. What cannot be done is to make the reason older than
  it is, and the label states exactly that.
