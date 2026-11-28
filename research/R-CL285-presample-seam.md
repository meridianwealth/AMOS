# R-CL285 — the seam between a pre-sample block and the loop series it precedes

*Cluster `F70-DATA-GAP-OPEN-ITEMS`, its last open row, CL-285. Session
`adaptive-apex-oneclick-prod-8a`, 2026-10-16. Research first, then the
build; the gate is `scripts/mc_cl285_presample_seam.py`.*

## 0. Route (R4) — the claim, its file, its quote, and the step that answered

**The claim, as logged** (vault `05-build/open-items.md`, row CL-285, prod-2f,
2026-10-16): *"A pre-sample block's boundary and adjustment basis are fixed
to the loop series held when the block was taken, and every loop series has
since been refetched: 8 of 76 blocks are discontinuous with the series they
precede (RO.SW 7600.0 against 18.72, a factor of 400; CNQ.TO 0.957 against
0.031), and one (TELWY.US) now OVERLAPS the loop series, whose first bar
moved from 2010-01-05 to 2009-01-21."* File and quote of the failing thing:
`adaptive_apex/series/presample.py` docstring, *"the vendor's adjusted series
is continuous across the boundary by construction (one adjustment basis,
fetched at one time)"*.

| step | what it answered |
|---|---|
| 1 our own cached data | Re-measured (§1): the 8 and the 1 reproduce exactly; but 7 of the 8 were already `BASIS_MISMATCH` on their own sidecar on 2026-10-13, and their block field is `close` while the loop series' field is `adjusted_close`. The discontinuity for those seven is a FIELD read, not a later refetch. |
| 2 the failing thing's own docstring | `presample.py`: *"The field is `market_data.default_field` (adjusted for `.US`)"* — the block reads the field from the symbol's SUFFIX; `market_data.get_daily` reads it from the universe entry (`spec.get("field") or default_field(symbol)`), and the synced universe names `field: adjusted_close` for RO.SW, ROP.SW, CNQ.TO, TIH.TO, DPLM.LSE, TRI.TO, K.TO. Two owners of "the field" disagree — R4 (a): that IS a finding. |
| 3 provenance and scope | The block's `boundary` and `basis_check` were true of the loop series on 2026-10-13 and nothing re-reads either against the series now. `BASIS_TOL` 1e-4 is chosen a priori (its comment). |
| 4 who consumes | `presample_rejudge.decision_for` → `holdout_discipline.presample_decision(block_first, block_last, boundary=blk.boundary)`: the boundary it checks is the BLOCK's own sidecar value, so the check is self-referential and cannot see the series move. |
| 5 the store that records what happened | `data/loop_state/bg_progress.jsonl`: no 1d sweep of TELWY.US since the respan of 2026-10-15; `bg_failures.jsonl` / `bg_passes.jsonl`: no judged TELWY.US row since 2026-10-13. The overlapping bars have selected nothing yet. |
| 6 the ledger | Addendum 761 (F29) logged the row; addendum 695 (F70) built the block with the "continuous by construction" premise; CL-41 (i) (addendum 665) rules "the boundary fixed by date". |
| 7 external research | §6. |

**R4 (c) applied:** the seven `BASIS_MISMATCH` blocks were DECLARED mismatched,
which explains why they were never judged; it bounds nothing about the 55
`ELIGIBLE` blocks whose basis against today's series is UNMEASURED (no block
stores the vendor's value on its boundary bar, so the gap cannot be re-read
without a refetch).

## 1. Station 1 — what the row said, and what is true on this tree

Measured 2026-10-16 on this tree (scratchpad `station1_measure.py`; prod-2f's
original read is its scratchpad `presample_seam_measure.py`, confirmed by
message to be the whole of what was measured):

| the row said | measured now |
|---|---|
| 76 presample blocks have a loop series | **250** blocks, every one with a loop series; **76 carry bars** (58 ELIGIBLE, 10 SHORT_BLOCK, 8 BASIS_MISMATCH); 174 are EXHAUSTED (no bar). The row's 76 is the non-empty set. |
| 76 of 76 loop series carry a later `fetched_on` than their block | holds: every block 2026-10-13, every loop series 2026-10-15 or 2026-10-16 |
| \|log(series first / block last)\| > 0.25 on 8 of 76 | holds, the same eight in the same order (RO.SW 6.006 … TELWY.US 0.577) |
| the eight are discontinuous because the series were refetched | **false for seven of them:** RO.SW, ROP.SW, CNQ.TO, TIH.TO, DPLM.LSE, TRI.TO, K.TO were `BASIS_MISMATCH` on their own sidecar at the fetch (basis_check 0.61 to 415.6), block field `close`, loop field `adjusted_close`. The module's own check caught them on the day; `targets()` skips a non-ELIGIBLE block, so none could have been judged. The cause is the field rule in step 2, present before any refetch. |
| TELWY.US's block overlaps the loop series | holds: block 2009-01-21..2010-01-04, boundary 2010-01-05, loop series now begins 2009-01-21 (a RESPAN, F29's word). The block is SHORT_BLOCK (1.0 years) and was never runnable; the loop has not read the prepended bars yet (route step 5). |
| the "log ratio of the last block bar to the first series bar" is a seam measure | it conflates one trading day's return with a basis change: across the 55 same-field ELIGIBLE blocks the gap's median is 1.6% and its 90th percentile 7.6% (PHM.US), the size of a daily move. A basis move cannot be read off it without the boundary bar. |

**The five station-1 questions.** (1) The row's remedy — *"a block can name the
vintage it was cut against and a reader can refuse a seam that no longer
matches"* — was break-tested first: read literally (refuse when the series'
`content_digest` differs) it refuses **76 of 76** blocks today and every
`.US` block every trading day hereafter, because a healthy daily extension
changes the digest. The remedy survives only if the reader distinguishes a
seam change that MATTERS from one that does not (§8). (2) Absence claims:
"nothing re-reads it" — confirmed by reading every caller of `boundary`
(`presample.py`, `presample_rejudge.py`, `holdout_discipline.py`,
`run_presample_rejudge.py`, `tools/data_gaps.py`, `tools/data_acts.py`),
and `tools/capability_inventory.py --check presample` names only those. (3)
Stores and fields: `boundary`, `basis_check`, `fetched_on`, `field` exist on
every block sidecar; `content_digest`, `first`, `field`, `fetched_on` exist
on every loop sidecar written on F29's code (TELWY's, written 2026-10-15
before the daemon restarted onto F29, carries `content_digest: None`). (4)
The row parses (`tools/id_namespace.py --check CL-285`). (5) The remedy's own
measurement is §8.

## 2. Differential — two candidate gaps and what separates them

* **D1 — the block is cut on the wrong QUANTITY** (field from the suffix,
  not from the series the loop holds). Evidence for: 7 of 8 discontinuities
  are field mismatches present at the fetch; 12 of 76 non-empty blocks are on
  `close` against a loop series on `adjusted_close` (2 of them ELIGIBLE —
  EURNOK.FOREX and NZDSEK.FOREX, where the vendor's two fields coincide, so
  the value is right and the record is wrong). Against as the WHOLE gap: it
  explains nothing about TELWY.US.
* **D2 — the seam is never RE-READ** (boundary and basis frozen on the
  sidecar, the decision reads the block's own boundary). Evidence for:
  TELWY.US; the self-referential `decision_for`; 55 ELIGIBLE blocks whose
  basis against today's series cannot be stated. Against as the whole gap:
  re-reading a seam cut on the wrong field would still refuse the seven.

**Both are the gap**, separated by what a fix to one leaves standing: D1 is
fixed at the cut (the field read from the series' own record), D2 at the
read (a seam verdict computed from the series as it is NOW, consumed by the
decision). A build that does only D2 keeps cutting FX blocks on `close`; one
that does only D1 keeps judging a block whose series has since grown under
it.

## 3. The gap, named (R3)

**Missing:** a record on the block of WHICH series (file, digest, first bar,
field, boundary-bar value) it was cut against, and a reader that puts that
record against the series the loop holds NOW and says whether the block is
still (a) the same quantity, (b) strictly before every bar the loop can
read, (c) on a basis whose change is a constant factor or not. **Today, in
its absence:** the block's field comes from the symbol's suffix; its boundary
and basis are read once at the cut and never again; the decision asks the
block whether it ends before its own boundary; the data act re-cuts only
when the boundary string moved, so TELWY.US's block (boundary 2010-01-05,
series first now 2009-01-21) is exactly the case `act` already re-cuts on —
and the seven `close`-field blocks would be re-cut onto the same wrong field.

**What the mechanism does that the check does not require:** it records the
boundary-bar value, so a basis move can be re-read for ever without a
vendor call; it reads the field from the series' own sidecar, so a universe
entry's field reaches the block; it applies the loop's on-read split
adjustment to the block, so a `close`-field block is the quantity the loop
judges (0 cached split records fall inside any block's span today — measured
— so this moves nothing now and is built for the record's truth); it treats
a series that LOST early history as not moving the boundary (fixed by date),
which no planted scenario in CL-285 names; and it carries the seam verdict
onto the judged row.

## 4. Classification against the delegation interval

No money moves, no venue order, no universe or compliance change, no §51 or
§46.3 amendment (the ruled sentence *"the boundary fixed by date"* is READ,
not changed), no append-only rewrite, no external send. **One new number in
a decision path:** the effective boundary rule (`min(block boundary, series
first now)`) and the rounding-aware tolerance (§8.3) are self-resolved
provisionals R-CL285-1 and R-CL285-2, break-tested in §10 and sent to
amos-assistant with this note. Not a HALT class: the rule can only REFUSE
more blocks than today (it never admits a bar the loop can read) — the
permissive direction is closed.

## 5. Pre-mortem — "this fix failed in a month: why?"

1. The reader refused every block after the first dividend because the
   basis tolerance was the fetch-time 1e-4 — §8.3 measures the vendor's
   rounding and the gate's I2/I5 hold the healthy worlds green.
2. The act re-cut 250 blocks nightly because the daily extension changed the
   digest — the seam verdict ignores the digest for liveness; it is recorded,
   never a trigger (I5, plant `digest_refuses`).
3. A `.US` series was respanned EARLIER and the block was judged on bars the
   loop also reads — I1, plant `overlap_allowed`.
4. The loop series LOST early history and the act "re-cut" the block to
   include former development bars — I7, plant `boundary_max`.
5. A block was cut on `close` because the sidecar was absent and nobody could
   tell — `field_basis` on the sidecar names the source of the field, and a
   default-field cut against a series whose sidecar names another field reads
   FIELD_CHANGED at decision time (I3, plant `field_from_suffix`).
6. The seam reader was trusted for the block's INTERIOR (a corrected dividend
   inside the block) — stated LIMIT; the reader claims nothing there (I6).
7. The measurement of scale invariance was wrong because the EMA cache served
   another series — found and logged as its own fault (§8.2); the gate clears
   the cache between worlds and says why.

## 6. Sources, graded

| Grade | Source | What it says, quoted or measured | Used for |
|---|---|---|---|
| A | Inoue & Kilian (2005), *In-Sample or Out-of-Sample Tests of Predictability: Which One Should We Use?*, Econometric Reviews 23(4):371–402. Read from the Bocconi IGIER working-paper text (July 2002). | p.1: *"in-sample and out-of-sample tests of predictability are equally reliable under the null hypothesis of no predictability, provided that appropriate critical values are used"*; p.3: *"Any out-of-sample analysis based on sample-splitting involves a loss of information and hence lower power in small samples"*; p.1: *"in many cases of practical interest in-sample tests have higher power than out-of-sample tests"*. | **THE SOURCE ARGUING THE OTHER WAY.** A pre-sample block is a sample split; a block refused by the seam reader is power thrown away. So the reader must refuse only what the ruling forbids (a bar the loop can read; another quantity), never a vintage change that does not move the verdict — the liveness invariant I5 exists because of this. |
| A | Hansen & Timmermann (2012), *Choice of Sample Split in Out-of-Sample Forecast Evaluation*, CREATES RP 2012-43. Read from the CREATES text. | p.2: *"When the sample split is viewed as a choice variable, rather than being fixed ex ante, we show that very large size distortions can occur for conventional tests of predictive accuracy. Spurious rejections are most likely to occur with a short evaluation sample"*. | Why the boundary is FIXED BY DATE and never follows the vendor outward: a boundary that moves with each refetch is a split chosen after the fact. The effective-boundary rule takes the EARLIER of the two dates (R-CL285-1), so the split can only tighten. |
| A | Croushore & Stark (2001), *A Real-Time Data Set for Macroeconomists*, J. Econometrics 105(1):111–130. Read from the Philadelphia Fed working-paper text (WP 99-4). | p.3: a data set *"of vintages, or snapshots"* that *"can be used by economists for testing the robustness of published econometric results"*, and that *"examines key empirical papers in macroeconomics and investigates their robustness to different vintages"*. | The block is a SNAPSHOT (frozen, its own file); the seam record names the vintage of the series it was cut against, so a reader can say which vintage a re-judgement stood on, as a real-time data set does. |
| A | Ljungqvist, Malloy & Marston (2009), *Rewriting History*, J. Finance 64(4):1935–1960. Abstract read at RePEc; body CITED AND NOT QUOTED. | Abstract: the authors *"document widespread changes to the historical I/B/E/S analyst stock recommendations database"*; the changes are not random and alter back-tests of three established findings. | A vendor rewrites history, and the rewrite changes backtests; recording the identity of what was read is the only defence. Shapes the record (digest, first, field, boundary value), decides nothing. |
| B | EODHD, *API for historical data and volumes* (the vendor's own page, read 2026-10-16; it sells the data). | *"Adjusted closes are recomputed, not stored. Every new dividend re-scales the whole history behind it"*; *"Never treat an adjusted close as a stable key, never compare a cached one against a fresh one to detect a data change"*; *"re-download the series rather than patching the tail onto it."* | Shapes two choices: a basis gap is RECORDED as a re-basing factor and is never a defect claim or a trigger by itself; and the data act RE-CUTS a block (a fresh download) rather than patching bars across the seam. |
| B | CRSP, *Data Description Guide — CRSP Calculations* (ch. 5, the vendor's own documentation, May 2008 text read via the Michigan mirror; CRSP sells the data). | *"Factor to Adjust Prices in Period is the amount the current price is multiplied by in returns calculations so that current and previous prices are on the same split-adjusted basis"*; the cumulative factor `C(t)` is a product of per-event factors. | The adjusted price is the raw price under a cumulative MULTIPLICATIVE factor; an event after a window re-scales every bar of the window by one constant, so the window's returns are unchanged. The arithmetic the measurement in §8.1 confirms on the real rules. |
| A | Linnainmaa & Roberts (2018), RFS 31(7) — already graded in `research/R-F70-data-gap-acts.md` §1 and not re-read. | pre-sample data as data *"existing before the discovery of the anomaly"*. | Unchanged: the pre-sample route's purpose. |

**C sources: none leaned on.** **E:** whether the OVERLAP bars of a respanned
series should remain block data until the loop first reads them (the
permissive alternative to R-CL285-1) is worth pre-registering if a per-cell
read record ever exists; today there is none for sweeps and pilots, so the
conservative rule is the only one the stores can verify.

## 7. Reconciliation — code, vault, research

* **Code vs vault.** The vault (CL-41 (i)) rules *"the boundary fixed by
  date"*; the code fixes it to a STRING on the sidecar and lets the loop
  series move under it, which is not the same thing: a boundary is fixed by
  date only if the bars on the far side of it are the bars the loop reads.
  The research (Hansen & Timmermann) says why the ruling is right and the
  code's reading insufficient: the split must be fixed ex ante AND must not
  drift. Reconciled by the effective boundary — the earlier of the two dates.
* **Code vs research on the basis.** `presample.py` treats a boundary-bar gap
  as a refusal (`BASIS_MISMATCH`); the vendor says a gap is the documented
  behaviour of adjusted closes; CRSP's arithmetic says a re-basing is a
  constant factor; §8.1 measures that the loop's 22 rules, its labeller and
  its trip count are invariant to it up to float ties. So a gap on a
  MATCHED field is recorded as a factor and the block stays eligible; the
  refusal is kept for what it was really catching — a block cut on a field
  the series' record does not name (its old job, which it did on 2026-10-13).
* **Research vs research.** Inoue & Kilian (do not throw power away) and
  Hansen & Timmermann (do not let the split move) pull against each other on
  a respanned series: the first says keep TELWY's overlap year as block data
  until the loop reads it, the second says the boundary must not float. The
  conservative rule wins because only it can be verified from the stores
  (§6, E).

## 8. Measured on this tree

### 8.1 Is the judge path scale-invariant? (the premise of REBASED)

Scratchpad `scale_invariance.py`, `scale_invariance2.py`, `ema_cache_check.py`,
on the 58 ELIGIBLE blocks (12 used per run, 28,255 positions each),
factors 0.01396 (MO.US's measured 72x, inverted), 0.5, 2, 72, 400 and
1+1e-9, with `run_specifications._ema`'s cache cleared between runs (§8.2):

| what | positions / labels differing under re-scaling |
|---|---|
| 16 of the 22 rules in `rs.SINGLE` at their candidate grid point (incl. `macd`, `ma_cross`, `ts_momentum`, `stoch_rsi`, `hull_ma`) | **0 of 28,255** at every factor |
| `stretch_reversion`, `rsi_reversion`, `bollinger_squeeze`, `divergence`, `martingale_dca` | 0 at the exact factors 0.5 and 2; **1 to 26 of 28,255 (≤ 0.09%)** at the inexact factors — float ties at `<=` comparisons, not level reads |
| `filtered_labels` (the loop's labeller) | 0 at 0.5 and 2; **47 to 56 of 28,015 (≤ 0.20%)** at inexact factors — the `f.volatility <= threshold` tie |
| `fixed_rule_trips` on four families | 1 of 240 runs differs |
| log returns under x72 | max \|diff\| 2.3e-16 |

**Derived from data:** a constant re-basing of a block does not move the
judge except through float ties on at most 0.2% of bars. A REBASED seam is
therefore recorded and never refused.

### 8.2 A defect found by the measurement, and logged to its own cluster

The first run read `macd` as 26.6% scale-DEPENDENT at every factor including
1+1e-9. The cause is `scripts/run_specifications.py` `_ema`, whose cache is
keyed on `(id(s), n)` with no invalidation: a freed series list whose id is
recycled by a new list of at least the same length is served the OLD series'
EMA. Controlled repro (`splits_in_blocks_and_ema_repro.py`): two 600-bar
lists built in turn took the same id, and the second was served the first's
EMA (`served == A's EMA: True`). In the harness 19,688 of 56,510 `macd`
positions were wrong from it. `macd` and `hull_ma` are spawned families on
the creation loop. **Logged through the fault door as CL-297 (cluster
F67-LIBRARY-RULE-FIDELITY, K04), not fixed here** (outside this build's diff;
FIX_DRILL LEFTOVERS rule 2). The gate clears the cache between worlds and
names this fault as the reason. **Confirmed on the live cache by prod-2f the
same day** (by message; its records `artifacts/mc_f29_restated_caches_2026-10-16.json`
and `artifacts/mc_f29_restated_caches_2026-10-16_run2.json`): F29's gate
scores 704 (pair, family) cells on two vintages in one process — without a
cache clear, 20 direction-screen flips, `macd` 7 of them; with the cache
cleared before every scoring, 13 flips and `macd` 0. Every `macd` flip on the
live cache was a recycled-id EMA served from the previous series.

### 8.3 The vendor's rounding, and the basis tolerance

The loop CSVs store values as the vendor printed them (4 decimals for most
equities). Half a unit in the last place, relative to the value, is the
largest gap a mere rounding can produce: at CNQ.TO's first bar 0.0312 it is
1.6e-3, sixteen times `BASIS_TOL`. So the seam reader's tolerance is
`max(BASIS_TOL, 0.5 * 10^-decimals / value)` with the decimals READ FROM THE
STORED TEXT of the bar compared — derived from data per series, not chosen.
R-CL285-2, provisional. The gate's I2 plants 4-decimal rounding on low-priced
worlds and holds that INTACT never reads REBASED.

### 8.4 Split records inside block spans

0 of 72 blocks the split records apply to carry a cached record inside the
block's span (`splits_in_blocks_and_ema_repro.py`); the on-read adjustment of
a block therefore changes no block today and is built for parity with
`market_data.get_daily`.

## 9. The design, fixed before the gate ran

**On the sidecar, at the cut** (`presample.fetch_block`): `field` read from
the loop series' sidecar (`field_basis: "loop sidecar"`), falling back to
`default_field` only when no sidecar names one (`field_basis:
"default_field"`); `cut_against` = {file, digest, first, last, fetched_on,
field, first_value} of the loop series; `boundary_value` = the vendor's value
on the boundary bar as served with the block; `boundary_rule`.

**The seam** (`presample.seam_for(block, cache)` → `Seam`): verdict one of
INTACT, REBASED (field matched, boundary-bar gap above the rounding-aware
tolerance, factor recorded), RESPANNED_EARLIER (series first now before the
block boundary; `overlap_bars` counted), RESPANNED_LATER (series first now
after the block boundary; the boundary stands), FIELD_CHANGED, NO_LOOP_SERIES;
plus `basis: "measured" | "unrecorded"` for a block without a boundary value,
and `digest_moved` for the record. `effective_boundary = min(block.boundary,
series_first_now)`. `may_judge` is True only for INTACT, REBASED and
RESPANNED_LATER; a FIELD_CHANGED or RESPANNED_EARLIER seam refuses by name.
`needs_recut` is True for RESPANNED_EARLIER, FIELD_CHANGED and a block with
no `cut_against` record.

**The decision** (`holdout_discipline.presample_decision(..., seam=None)`):
with a seam, the boundary checked is the EFFECTIVE boundary and a seam that
may not be judged is UNDECIDABLE with the seam's reason. Without one, the
old behaviour stands (a caller that measured no seam gets the self-referential
check it always got, named in the reason).

**The act** (`presample.act`): re-cuts when the seam needs it, not when the
digest moved; each row reports the seam.

**The block as read** (`presample.read_block`): the loop's on-read split
adjustment applied (`market_data._split_adjusted`), recorded.

## 10. Simulation and break test — `scripts/mc_cl285_presample_seam.py`

Pre-registered invariants and plants (the gate's docstring carries the same
text):

* I1 OVERLAP — under every RESPANNED_EARLIER world the stale block is refused,
  the re-cut block has no bar at or after the series' first, and
  `effective_boundary` ≤ series first. Plant `overlap_allowed` (effective
  boundary = the block's own) → RED.
* I2 REBASED — a pure re-basing by any factor in [1e-3, 1e3] on a matched
  field reads REBASED with the factor within 1e-9, may judge, and every rule's
  positions on the block are identical before and after (float ties excluded
  by using exact powers of two in the invariant and reporting the inexact
  factors); 4-decimal rounding on worlds priced 0.01..10 never reads REBASED
  when nothing was re-based. Plant `fixed_tol` (BASIS_TOL alone) → RED on the
  rounding worlds.
* I3 FIELD — a series re-written on another field reads FIELD_CHANGED and is
  refused; the re-cut is on the series' field. Plant `field_from_suffix` → RED.
* I4 RECORD — a fresh cut reads INTACT against the series it was cut against
  (idempotence); a block without the record reads `basis: unrecorded` and
  still has its span and field checked.
* I5 LIVENESS — a healthy daily extension (new last bars only) reads INTACT,
  may judge, needs no re-cut, across every world. Plant `digest_refuses` →
  RED (refuses 100%).
* I6 INTERIOR — a correction inside the block's span reads INTACT: the seam
  reader claims nothing about the interior (a stated limit, F29's territory).
* I7 FIXED BY DATE — a series that LOST early history reads RESPANNED_LATER,
  may judge, the block's boundary stands and no re-cut adds a bar. Plant
  `boundary_max` → RED.

Worlds: a vendor history of 3,000 daily bars (fat-tailed log walk, t with
4 df, per-bar sd 0.005..0.04), the loop series cut at a boundary drawn
uniformly in the middle third; 60 worlds per seed; fixed seeds 285 and 70,
fresh seed 20261016 (R24). The run is deterministic (no `hash()`, no clock).

**Results (run 2026-10-16, record
`artifacts/mc_cl285_presample_seam_2026-10-16.json`).** Worlds: 64 per seed,
8 per event, seeds 285, 70 and 20261016. **GREEN: 0 of 192 worlds fail any of
I1–I7**; two runs produce byte-identical reports (sha1 `cd878059e89a`). On
the 9 exact-power-of-two REBASE worlds, all 22 rules at their candidate give
identical positions on the block and the re-scaled block (the EMA cache
cleared, CL-297). **Five plants, 5 of 5 RUN, each RED on its own invariant**
(seed 285, 32 worlds): `seam_blind` I1 (4 worlds: the decision without the
seam says PRESAMPLE_RETRY on an overlapped block — HEAD's behaviour);
`boundary_max` I1 and I7 (8 worlds: the re-cut grows into former development
bars and an overlap is not bounded); `field_from_suffix` I3 and I4 (32 of 32
worlds: every fresh `.SW` cut on `close` reads FIELD_CHANGED against the
series' `adjusted_close`); `digest_refuses` I5, I2, I7 (12 worlds: the healthy
extension, the rebase and the lost-history world all refused); `fixed_tol` I2
(2 worlds: a 4-decimal print at 0.0518 and 0.3032 read REBASED). **One of
the gate's own checks was false on its first run and is fixed before the
record was written:** I2 compared the read factor to the planted one at 1e-6
while the loop series was printed to ten decimals, and a 3e-5 value carries
1.7e-6 of print rounding; the bound is now the seam's own measured
tolerance.

## 11. The data act, run on the live cache (2026-10-16)

`tools/data_acts.py presample --as-of 2026-10-16`, with the seam reader in
place, over the 252 daily instruments with judged SHORT cells (two more than
on 2026-10-13):

| | before the act (read-only) | after |
|---|---|---|
| seams | INTACT 214, FIELD_CHANGED 35, RESPANNED_EARLIER 1 (TELWY.US), unrecorded basis on all 250 | INTACT 249, **REBASED 3** |
| states | ELIGIBLE 58, SHORT_BLOCK 10, BASIS_MISMATCH 8, EXHAUSTED 174, NOT_FETCHED 2 | ELIGIBLE 61, SHORT_BLOCK 16, EXHAUSTED 175 |
| cells the ELIGIBLE blocks serve / judgeable on the seam | 136 / 134 | 139 / 139 |
| re-cut | — | 252 (every block carried no record) |

**The three REBASED seams are real and one to three days old:** TPL.US
x0.98159, FLEX.US x0.95007, NEM.US x1.01771 — the loop series' first bar
moved between the loop's fetch of 2026-10-15/16 and the vendor's answer
today. Under the old reading each would have been `BASIS_MISMATCH` and the
block refused; the measured rules say the verdict does not move, so each is
recorded and the block stays eligible. **The seven ex-`BASIS_MISMATCH`
blocks, re-cut on the series' own field:** TIH.TO is ELIGIBLE (9.8 years,
1,276 bars) and now serves its SHORT cells; RO.SW, ROP.SW, DPLM.LSE, CNQ.TO,
TRI.TO and K.TO are SHORT_BLOCK (the vendor's adjusted history before 1990
is 8 to 391 bars for them), every one with a basis check of 0.0. TELWY.US
re-cut at its effective boundary 2009-01-21 is EXHAUSTED: the vendor holds
nothing before the bars the loop now reads. EURNOK.FOREX and NZDSEK.FOREX
are ELIGIBLE on `adjusted_close` with the same values (the vendor's two
fields coincide for FX; the record is now true). Every block carries
`field_basis: loop sidecar`, `boundary_value` and `cut_against`.
`scripts/run_presample_rejudge.py --list` reads every tier-1 target with its
seam: the four already re-judged read INTACT; nothing WOULD_RUN today.

**Agreement:** the three legs agree that a pre-sample block must be the same
quantity as the series it precedes (the A sources on fixing the split ex
ante, the vendor's own guidance to re-download rather than patch, the
measurement that only the field and the span move a verdict) and they
DISAGREE with the row's remedy read literally — refusing on a moved digest
would refuse 76 of 76 blocks today and every healthy refresh hereafter, which
Inoue & Kilian's power argument says is a cost with no return. The row's
figure for seven of the eight blocks is restated: a field read, not a
refetch.
