# R-CL799 — M0's years-to-evidence, restated at the measured effective breadth

Cluster F13-BREADTH-AND-THEME (hand #2), row CL-799, carrying register row Z3
`M14-BREADTH-RESTATED`. Session A10, worktree wt-A10, 2026-11-19. A [RESEARCH]
row: a re-measurement, not a build.

Measured with `research/R-CL799-gate/cl799_measure.py` (code at wt-A10 0552f3e4,
read-only against the LIVE stores at C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod,
live HEAD 43800e60, 2026-11-19); output `research/R-CL799-gate/cl799_run1.log`.
Every figure below is "derived from data" from that log unless it says otherwise.

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-799:
*"M0's years-to-evidence figures (67.7 / 30.1 / 10.8 / 4.2) still rest on breadth
forced to 1 and have not been restated at the measured effective breadth."*

1. Our own cached data: the figures reproduce exactly from
   `research/detectability.years_to_evidence` at B = 1, one-sided 1.645
   (log: `B=1.000 one-sided: [67.7, 30.1, 10.8, 4.2]`). The claim's numbers are ours.
2. The failing thing's own docstring: `detectability.py` — *"Effective breadth is
   1.00 today, forced by n=1. So `s_min` is computed against a breadth the estate
   cannot currently improve"*; constant `EFFECTIVE_BREADTH_TODAY = 1.00`, *"Forced
   by n=1. Not a measurement of this strategy — a property of the universe"*.
3. Provenance and its scope: ledger M0 entry (line ~83): *"ring-fence (BTC-USD
   alone ...) has effective breadth structurally forced to 1.00 (n=1),
   years-to-evidence 67.7/30.1/10.8/4.2 at single-stream Sharpe 0.2/0.3/0.5/0.8"*.
   The SCOPE is one stream. It never claimed to be the book's figure.
4. Who consumes the value: `runtime/power_gate.py` imports
   `minimum_detectable_sharpe_at_power`, whose default breadth is
   `EFFECTIVE_BREADTH_TODAY`. That consumer judges ONE candidate, for which breadth
   1 is correct (one strategy is one stream). The n=1 years figures themselves have
   no code consumer: they are read by people, in the ledger (§17 cross-check, line
   ~2338), in the fold (addendum 604, line ~73175), in R-3's power shortfall
   (line ~74335: *"breadth closes it on the data already held ... 2.7 independent
   edges clear 0.80 on 8.7 years"*), and in vault M00-notes and M13-notes.
5. The store that records what happened: three stores can each answer "the
   measured breadth", and they answer differently (section 3).
6. The ledger: no restated figures after the fold (CL-771's read, confirmed by a
   grep for `67.7` on 2026-11-19: hits at 83, 2338, 9625, 17770, 73175 only).

**The step that answered: 5, with clause (a).** The row's claim SURVIVES (no
restatement exists), and step 5 shows the "measured effective breadth" is not one
number: three owners measure three different objects.

## 2. What exists (S3)

`tools/capability_inventory.py --check "effective breadth"`: `research/detectability.py`,
`research/family_collinearity.py`, `runtime/universe_state.py`,
`runtime/universe.py`, `research/cross_rule_door.py`, `research/sim_calibration.py`.
`--check "breadth record"`: `health/breadth_schedule.py` (R5's yearly record,
`artifacts/breadth/`), `scripts/mc_f77_breadth_schedule.py`. Also used:
`research/breadth_admission.py` (the ruled statistic, addendum 533 R5, and
R-F13-2's representative rank), `research/held_book.load_held_book` (the book g4
reads), `compliance/shortlist.effective_count` (§18's n/(1+(n-1)ρ̄)). Nothing was
built: every figure here comes from those modules.

## 3. Differential — which breadth is "the measured" one

| | Object | Owner | Measured 2026-11-19 |
|---|---|---|---|
| D-a | the INSTRUMENT pair in `config/system.yaml` `traded_universe` (BTC-USD, XRP-USD), §18 count | `runtime/universe_state.assess` | full common history ρ 0.459 → **1.371**; last 756 common days ρ 0.721 → **1.162** |
| D-b | the FAMILY breadth per reference instrument, R5's yearly record | `artifacts/breadth/breadth_2026-10-13.json` | effective rank 3.60–4.06; representative rank **2.72–3.58** (AMD 2.72, BTC 2.84, XAUUSD 2.82, SPY 3.35, EURUSD 3.58) |
| D-c | the HELD BOOK: the 5 admitted strategies with a declared positive score (`load_held_book`; 44 of 49 excluded, each named in the log) | `research/held_book.py` + `breadth_admission` | effective rank 4.42–4.58; **representative rank 3.96–3.98** (4 clusters: the two AMD strategies merge at ρ 0.584); §18 count 3.71 (ρ̄ 0.087) |

**What separates them.** M0's question was *how long until a Sharpe lower bound
clears zero*, asked of what Apex would hold. Its formula multiplies one stream's
Sharpe by sqrt(B): B must count independent RETURN STREAMS IN THE BOOK. D-a counts
instruments, not streams: two strategies on one instrument are not one bet, and
the held book holds neither BTC nor XRP today (`HOLD-BTC-USD.CC-1d`: *"negative
score is not a weight"*). D-b counts what the creation loop COULD express on one
instrument, not what is held. D-c counts what is held. **D-c answers M0's
question; D-a is M0's literal quantity re-read; D-b is a ceiling per instrument.**

The direct check (log, `==== does s*sqrt(B) hold`), last 3,300 common bars: the
five members' replay Sharpes are 0.69–0.91 (mean 0.783); the equal-risk book's is
1.479, so the REALISED scaling is (1.479/0.783)^2 = **3.57**; the optimal book
(sqrt(s'C⁻¹s)) implies **3.77**. The representative rank (3.98) is about 5–11%
generous against both; the raw effective rank (4.54) is 21–27% generous; §18's
count (3.71) lands between. **These Sharpes are full-history replays of strategies
ADMITTED on that history: selection-biased, and used here only to test the
SCALING, never as evidence of edge.**

## 4. Gap (R3)

**Missing:** a statement of years-to-evidence at the breadth the estate holds,
with that breadth named beside it. **What the system does today in its absence:**
every human reader of the ledger, M00-notes and M13-notes reads 67.7/30.1/10.8/4.2
as the estate's horizon, which overstates it about 3.6–4x for the held book; and
R-3's shortfall (addendum ~74335) argues from a *"probably under 2"* breadth that
the held book does not have. No code path reads the n=1 years figures; the code
constant `EFFECTIVE_BREADTH_TODAY` is correct for its one consumer (section 1,
step 4) and is not the gap.

## 5. Classification

No money, venue order, universe, compliance, §51/§46.3 amendment, external send,
or NEW NUMBER in a decision path. The restated figures are a RECORD, read by
people. **Not changed, deliberately:** `EFFECTIVE_BREADTH_TODAY` (a decision-path
number via `power_gate`, and correct per candidate); changing it would be a HALT
class. Its docstring's reason (*"a property of the universe"*) is stale wording
for a per-stream default: recorded here as a finding, value unchanged.

## 6. Pre-mortem

"Restated a month ago, the figure misled. Why?"
- The held book changed: a member was voided, a score turned negative, or two
  near-twins were admitted. The figure is dated 2026-11-19 and names its 5 members;
  it is a snapshot, not a standing number. R5's yearly record does not cover the
  BOOK (D-b is per instrument), so nothing re-measures D-c on a schedule.
- The members' streams are flat 45–75% of days (log, zero-return share). Pearson
  correlation over days both flat understates co-movement when active: on days
  both members are non-zero, ρ̄ rises to 0.138 and §18's count falls to **3.22**.
  The restatement carries that lower figure as its bound.
- A crisis correlates them: GFC (2008-09..2009-03) reads ρ̄ 0.093 → 3.64; COVID
  (2020-02-15..04-30) is UNMEASURED (fewer than 60 shared observations); 2022
  reads 4.74. The worst MEASURED window holds the figure; the worst window
  overall is unmeasured, said as such (R4 (c): that is the absence of a
  measurement, never a bound).
- sqrt(B) assumes EQUAL per-stream Sharpe; the book's members differ. Measured:
  the realised scaling is 3.57–3.77 (section 3), so the headline uses the
  representative rank WITH that check beside it.

## 7. Research, graded

A research leg ran on 2026-11-19. **WebFetch could not extract text from any PDF in
this run**, so every source below is ABSTRACT-depth or secondary, and nothing here
is decided on an A source read in full.

| Grade / depth | Source | Quote | What it settles here |
|---|---|---|---|
| A, ABSTRACT only | Lo 2002, *FAJ* 58(4):36-52, https://ideas.repec.org/a/taf/ufajxx/v58y2002i4p36-52.html | "monthly Sharpe ratios cannot be annualized by multiplying by √12 except under very special circumstances" | The iid scaling of Sharpe's error is conditional. Its SE formula was NOT read in Lo |
| Preprint, not A (nothing sold); SECONDARY for Lo | Benhamou, arXiv:1808.04233, App. A eq. 37 | "Var(SR̂) = 1/n + SR²/(2n) ... This is the result obtained by Lo 2002" | SE scales with n. "Span, not frequency" is the leg's algebra and is UNSOURCED here |
| A (venue), ABSTRACT | Polakow & Gebbie, arXiv:physics/0601166 | "The breadth of a market provides a measure of the number of independent bets available to the investor." | Breadth is a correlation-reduced count, not N. No scaling formula |
| A, ABSTRACT; **argues the other way** (related point) | Sneddon 2020, *J. Asset Mgmt* 21(7):626-635 | "All else equal, active managers should be more aggressive when return correlations are expected to be high, not low." | "Correlation always shrinks breadth" fails for forecast-driven books. It concerns asset returns, not strategy streams: transfer to our B is OPEN |
| Preprint, not A, PRIMARY | Noguer i Alonso, arXiv:2606.12612, Thm 3.9 proof | "S_max² = μₑᵀΣ⁻¹μₑ"; Thm 4.7: max-diversification is tangency "if and only if all Sharpe ratios are equal" | With unequal Sharpes the book's Sharpe is sqrt(sᵀR⁻¹s), not s̄·sqrt(B_eff). The Σ=DRD substitution is the leg's algebra |

NOT REACHED in full text, so NOT leaned on: Grinold 1989; Clarke, de Silva & Thorley
2006 (JOIM 404); Ding & Martin 2017 (SSRN 403; its abstract carries no breadth
sentence); Buckle 2004 (only "How to calculate breadth", J. Asset Mgmt 4(6), was
found, and it was not fetched).

**What the research does to the restatement.** No source read in full states the
sqrt(B) scaling or its failure. The one structural result is that, when Sharpes are
unequal, the book's Sharpe is sqrt(sᵀR⁻¹s) (preprint, plus algebra), and the B_eff
form is exact only under equal Sharpes and a common rho. **That is the reason
section 3's direct check was run in exactly that form, on our own streams:** it gives
3.77 (optimal) and 3.57 (equal-risk) against the representative rank's 3.97. The
restatement therefore rests on our own measurement (grade D, our stores), and the
literature only shapes it. Lo's caveat (serial correlation breaks the iid error) is
carried as a stated limit: the years figures assume iid per-stream returns, as M0's
did.

## 8. Reconciliation — code, vault, research

- **Code** runs breadth three ways for three objects (D-a §18 per instrument set;
  D-b/D-c effective rank, representatives per R-F13-2). No code computes a
  years-to-evidence for the book.
- **Vault/ledger** (Z3's done-when, addendum 604) predicted *"at n=2 with both
  members Kraken spot ... the figures may barely move, which is itself the
  finding"*. **True of D-a** (1.16–1.37: 30.1 → 22.0–25.9 years at Sharpe 0.3),
  and **not true of the book** (D-c), because the premise moved a second time: the
  held book is no longer the traded universe. Cause: a STALE DOCUMENT (the done-when
  was written when `traded_universe` was the book).
- **Research** (section 7, abstract-depth only) agrees that breadth is a
  correlation-reduced count, and adds that B_eff scaling is exact only at equal
  Sharpes. The code's statistics carry no Sharpe vector. Cause of the gap: an
  ASSUMPTION carried from M0 (equal per-stream Sharpe), now tested on our own
  streams rather than assumed.

## 9. Measurement on our stores — the restated table

Breadth stated beside every row. Sharpe = per-stream annual Sharpe assumed equal
across streams (M0's own assumption, kept so the rows compare).

| Breadth (object, source) | B | one-sided 1.645 (M0's convention): S 0.2 / 0.3 / 0.5 / 0.8 | two-sided 1.960 (FIX4, ruled 2026-08-19) |
|---|---|---|---|
| ~~n=1, forced~~ (M0, 2026-07; superseded as the BOOK's figure, still true of one stream) | 1.00 | 67.7 / 30.1 / 10.8 / 4.2 | 96.0 / 42.7 / 15.4 / 6.0 |
| D-a traded_universe BTC+XRP, full history | 1.371 | 49.6 / 22.0 / 7.9 / 3.1 (at 1.364) | 70.4 / 31.3 / 11.3 / 4.4 |
| D-c held book, §18 count on co-active days (the LOWER bound) | 3.218 | 21.0 / 9.4 / 3.4 / 1.3 (B 3.218, from the log's ρ̄) | 29.8 / 13.3 / 4.8 / 1.9 |
| **D-c held book, ruled statistic, representative rank (HEADLINE)** | **3.97** | **~17.0 / 7.6 / 2.7 / 1.1** (at 4.0: 16.9 / 7.5 / 2.7 / 1.1) | **~24.2 / 10.8 / 3.9 / 1.5** (at 4.0: 24.0 / 10.7 / 3.8 / 1.5) |
| D-c held book, raw effective rank (generous, shown for contrast) | 4.583 | 14.8 / 6.6 / 2.4 / 0.9 | 21.0 / 9.3 / 3.4 / 1.3 |

Rows at B = 1.364, 3.218 and 4.0 are printed in the log; the 3.97 row is the 4.0
row scaled by 4.0/3.97 (exact, the formula is 1/B).

**Reading.** At the held book's measured breadth, years-to-evidence fall about 4x
(ruled convention: 42.7 → ~10.8 years at Sharpe 0.3). At the literal M0 quantity
(the traded pair) they fall only ~1.4x, which is Z3's predicted non-result and is
recorded as such. The book's members share ~23 calendar years of replayed history
(common dates 2003-12-02 to 2026-11-18), but that history is the window they were
ADMITTED on, so it cannot supply fresh evidence. The fresh-evidence horizon is the
PAPER window (from 2026-08-30), which today shares fewer than 60 dates across the
members: unmeasured. At the headline breadth and the ruled convention, a book of
per-stream Sharpe 0.5 needs ~3.9 years of that fresh window; 0.3 needs ~10.8.

## 10. Simulation leg

No figure, threshold or policy in a decision path moves (section 5), so no MC gate
is owed by step 13. The scaling the restatement leans on (Sharpe x sqrt(B)) was
TESTED directly on our own five streams instead (section 3): realised 3.57–3.77
against the headline 3.97. That is the check a simulation would have planted.

## 11. Break-test (step 14)

- **Reused holdout:** the correlations are measured on the members' full replayed
  history, the same history they were admitted on. Correlation is not the admitted
  quantity (score is), so the breadth is not fitted to it; the Sharpe check IS
  in-sample and is used only for the scaling. Holds, said.
- **Hindsight labels:** none; no label is assigned.
- **Small N per cell:** 5 members, 4 clusters. One voided member moves B by ~1.
  Said; the figure is a dated snapshot with its members named.
- **Uncounted trials:** 3 windows + co-active days + 3 stress windows = 7 reads of
  breadth; all reported, the lowest carried as the bound.
- **Cost differences:** the held-book replay charges `SIDE_COST_BY_CLASS` (net);
  R5's record is gross (cost 0.0). Different objects, both stated.
- **A settled ruling it re-opens:** none. R5's statistic and R-F13-2's
  representatives are used as ruled; FIX4's two-sided convention is shown beside
  M0's one-sided. The headline column choice is a reading (section 12).
- **An existing module it duplicates:** none; nothing built.

**Agreement:** all three legs agree the held book's breadth is about 4, not 1: the
code's ruled statistic (3.97), the direct scaling on our streams (3.57–3.77) and
§18's count (3.22–3.71); they agree the literal M0 quantity barely moves (1.16–1.37,
Z3's prediction); they DISAGREE on whether 3.97 or ~3.6 is the honest headline, the
ruled statistic being 5–11% generous against the realised scaling, which is why the
co-active lower bound sits beside it.

## 12. Readings — PROVISIONAL, for the assistant

- **R-CL799-1** "the measured effective breadth" in Z3's done-when is read as the
  HELD BOOK's representative rank (D-c), with D-a and the co-active lower bound
  beside it. Basis: M0's question is about the book (section 3).
- **R-CL799-2** "the n=1 figures are struck, not deleted" is read as MARKED
  SUPERSEDED AS THE BOOK'S FIGURE, by a dated note beside them, not a strike-through
  of M00-notes' table: they remain a true measurement of one stream, and S6 reserves
  a strike for wrong text ("mark retractions unambiguously").
- **R-CL799-3** `EFFECTIVE_BREADTH_TODAY` is left at 1.00 (correct per candidate;
  changing it is a HALT class); its docstring's stale reason is recorded here, not
  edited.


## R-24 (c) graded leg, restated (dated addition, 2026-11-19, session A10)

*Added at amos-assistant's word after CL-863 (21097e96): `tools/r24_conformance.py` reads a graded row only when the GRADE is the row's first cell. The sources below are already in this note above, with their grades; they are restated here in that form, nothing is re-graded upward, and where an earlier grade sits above the A/B/C/E scale (addendum 411) it is corrected here and said.*

| Grade | Source | Quoted | Where above |
|---|---|---|---|
| A | Polakow & Gebbie, "How many independent bets are there?", J. Asset Management 9 (2008), arXiv:physics/0601166; A as a venue, ABSTRACT depth only | "The breadth of a market provides a measure of the number of independent bets available to the investor." | section 7 source table |
