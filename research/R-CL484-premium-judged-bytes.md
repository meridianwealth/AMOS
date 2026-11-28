# R-CL484 — the premium route's judged rows name the bytes they were judged on

*Session adaptive-apex-oneclick-prod-f7, 2026-11-03. Cluster F29-RESTATED-CACHES,
its one open row CL-484. Claimed at e47be699. Companion to
`research/R-F29-restated-caches.md` (the first judge, addendum 761) and
`research/R-F16-holder-restatement.md` (the tester's reader, addendum 1025).*

## §0 PRE-REGISTRATION — written before the gate first ran

**The gap (R3), named.** F29 put a `data` block (the consumed series' digest
and the cache file's published digest) on every judged row the creation
loop's timing judge writes, at ONE call site (`scripts/loop_background.py`
`judge_survivor`). The estate has a second judge: the premium stage
(`adaptive_apex/research/premium_stage.py`, F15), whose `_nominate_and_judge`
writes hold rows to the SAME pass and failure stores through its own
`_append` and calls no fingerprint function. What the system does today in
its absence: a hold row names no bytes, so `scripts/restated_trials.py` reads
it UNRECORDED for ever, and the tester's restatement reader
(`adaptive_apex/testing/holder_restatement.py` `anchor_for`) can never anchor
a hold holder JUDGED — it falls back to the vintage fetched on or before the
judgement day.

**The rule built.** The premium stage computes F29's own block
(`fingerprint.judged_data_block`, not a second implementation) from the
series exactly as the loop hands it, with the source identity the data layer
served (`market_data.source_identity`, passed by the loop), at `observe` —
BEFORE the hold screen is registered — and:
1. carries it on every single-name judged row (pass and fail) as `data`;
2. names the consumed digest on the screen trial's and the nomination
   trial's registration basis, so the identity is on the pool before any
   statistic exists (the creation judge does this for its batch trial);
3. keys it by SYMBOL, so a bucket SINGLE_NAME nomination at sweep end carries
   the member's own block and never the last-observed instrument's;
4. carries every member's block on a basket judgement (`data_members`; a
   basket has no paper route, CL-401, and no one source file);
5. and the reader `scripts/restated_trials.py` names any judged row written on
   or after F29's first full day without a `data` block as a WRITER GAP, by
   route — so the next judge that forgets is named by the record, not by a
   reviewer.

**What it does that the check does not require (R3):** items 2 to 5. The row
asks only for item 1.

**Adoption rule, fixed now.** Adopt if the gate
(`scripts/mc_cl484_premium_data_block.py`) reads I1–I8 at zero fails on both
fixed seeds and one fresh seed, every plant RED, two runs of a seed
identical; drop any item whose invariant cannot be made to hold honestly.

**Invariants (fixed now):**
- I1 every single-name judged hold row carries `data`; its consumed digest
  equals `fingerprint_rows` of the series handed to `observe`; its source
  digest equals the served sidecar's `content_digest`.
- I2 the screen trial's and the nomination trial's basis name that consumed
  digest.
- I3 after a second publish, `verdict_for_row` on the row: SAME world → SAME,
  extension only → EXTENDED, history differs → RESTATED (THE MONEY INVARIANT:
  no history-differs world reads SAME or EXTENDED).
- I4 `holder_restatement.anchor_for` on the row reads JUDGED with the row's
  digest, and finds its vintage-ledger record.
- I5 a SINGLE_NAME nomination of an earlier-observed member carries THAT
  member's block.
- I6 the decision is untouched: every key of a judged row except `data`
  equals the same stage's row with no source handed in.
- I7 the reader names a post-cut row without `data` as a writer gap by route,
  and names no row that carries one and no row before the cut.
- I8 two runs of a seed produce identical records.

**Plants (each must go RED):** `--plant-no-block` (HEAD's behaviour);
`--plant-returns-block` (the block of the dated hold returns, not the series);
`--plant-stale-source` (the previous instrument's source); `--plant-last-observed`
(the block of the last observed symbol); `--plant-no-detector` (the reader
names no gap).

**Measurement M1, pre-registered, recorded whichever way:** on the gate's
BACK_ADJUSTED worlds (a dividend-like factor 0.90–0.999 applied to every bar
before an event, prints at six decimals) the hold screen's `nominate` flips on
fewer than 2% of worlds; on CORRECTED worlds, fewer than 5%. Prediction basis,
a priori: a log return is invariant to a constant re-scale, so only the event
bar's return and print rounding can move it.

## §1 STATION 1 — the row's claims, re-measured (2026-11-03, HEAD e47be699)

Measured on this tree's stores, read-only:
- **The row holds and is LARGER.** It says the 34 HOLD passes carry no block.
  **204** hold rows carry none: 34 in `data/loop_state/bg_passes.jsonl` and
  170 in `bg_failures.jsonl`, every one `route` hold-premium, every one
  `run_on` 2026-10-29 (13 days after F29 landed). The creation judge's rows
  since 2026-10-17: 174 of 174 carry the block. So the defect is exactly one
  writer, and the row's mechanism is right.
- **The single caller.** `judged_data_block` is called from
  `scripts/loop_background.py` only (grep over `adaptive_apex/`, `scripts/`,
  `tools/`); `premium_stage._append` writes the row as built.
- **Exposure, derived from data** (the vintage ledger, `market_data.read_vintages`
  of each hold instrument's cache file): **42 of 204** hold rows' series have
  been restated since judgement (64 CORRECTED and 14 BACK_ADJUSTED change
  events), including **4 of the 34 passes now in paper**: BTC-USD.CC, COST.US,
  CAH.US, SCCO.US.
- **The fallback anchor is ambiguous for most of them — found beyond the
  row.** **161 of 204** hold instruments have TWO distinct vintages on the
  judgement day 2026-10-29 itself; `anchor_for`'s VINTAGE_AT_JUDGEMENT takes
  the day's LAST, which may not be the bytes the judge read, and says nothing
  of the second. The judged rows carry no time of their own (no F09 `record`
  block: `run_id`, `t_start`, `data_as_of` — every creation row carries one,
  no hold row does), so the ambiguity cannot be resolved from the record.
  Both are logged through the fault door as their own rows (not this
  cluster's mechanism; see §7).
- **The direct flip measurement is not available on real data:** the `.US`
  pairs F29 used (`_daily` against `_ohlcv`'s adjusted close) are now one
  vintage — 0 of 84 pairs differ in digest — so M1 is measured in simulation
  only, and said so.

## §2 R4 ROUTE

1 our data: §1. 2 the docstring: `premium_stage` says it writes *"the judged
row to the loop's own pass or failure ledger"* — the same stores, so F29's
*"every judged row now names the bytes"* (addendum 761) is the owner's claim
and this writer contradicts it: clause (a), the contradiction is the finding.
3 provenance and scope: F29's research scoped the block to "the judged row",
built at one call site — the scope was the store, the build was the caller.
4 consumers: `restated_trials` and `holder_restatement.anchor_for`, both read
`data.source.digest`. 5 the stores: §1. 6 the ledger: addendum 1025 logged
CL-484 as a leftover; addendum 761's ruling that pre-F29 rows read UNRECORDED
for ever ("re-deriving an identity for a row written before the fold would be
inventing a record") governs the 204 existing rows, which this build does not
touch; R-CL480-1/2 (addenda 1021, 1023) govern the tester. No ruling is
re-opened.

## §3 RESEARCH — graded

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Ljungqvist, Malloy & Marston 2009, *J. Finance* 64(4), "Rewriting History" (read in full by F29, quotes in `research/R-F29-restated-caches.md` §3) | *"between 6,580 (1.6%) and 97,582 (21.7%) of matched observations are different from one download to the next ... These changes are nonrandom ... and affect trading signal classifications and back-tests"* | a judged result is reproducible only against the vintage it stood on — for EVERY judge, the hold judge included |
| A | Sandve, Nekrutenko, Taylor & Hovig 2013, *PLoS Comput Biol* 9(10) e1003285, Rule 1 (quoted from F29's note) | *"Whenever a result may be of potential interest, keep track of how it was produced"*; *"every detail that may influence the execution of the step is recorded"* | the rule is per RESULT, not per code path: a second producer of the same kind of result owes the same record |
| A | Pimentel, Murta, Braganholo & Freire, "noWorkflow: a Tool for Collecting, Analyzing, and Managing Provenance from Python Scripts", PVLDB 10(12), 2017 (PDF read, text extracted 2026-11-03) | *"a tool that automatically collects provenance from Python scripts, without requiring any modification to the script"*; and *"Collecting provenance of scripts is challenging. First, one must select the appropriate level of granularity."* | provenance captured by instrumenting each call site misses the sites nobody instrumented — exactly CL-484 — which argues for a check at the RESULT (the reader's writer-gap line), not only a second call site. Peer-reviewed demonstration paper: shapes the design, decides nothing |
| A, the other way | the same paper: *"While coarse-grained provenance may hide important data, fine-grained provenance may overwhelm users"*; *"Provenance size may grow considerably if it is captured at a fine granularity"*; and Croushore 2011, *JEL* 49(1): *"The best overall measure of the 'truth' may be the latest available data"* (via F29's note) | capturing everything automatically is not free, and pinning a verdict to old bytes is not the answer either — so the build records ONE compact block per judged row (digest, bars, span; the year blocks stay on the ledger), keeps no bars, and refuses nothing |
| B | EODHD's historical-data documentation (the vendor, selling the feed; quoted in F29's note): *"Adjusted closes are recomputed, not stored. Every new dividend re-scales the whole history behind it"* | a hold on a dividend payer is restated by design, so a RESTATED reading of a hold row is a record, never by itself a defect claim |
| E | does a restatement move a HOLD's verdict? — M1, pre-registered in §0 | measured in the gate's worlds (§5) |

**Reconciled.** The code wrote the block at one judge; the vault ruled
(addendum 761) that "every judged row" names its bytes and (R-CL480-1/2) how
the tester reads them; the research says the rule is per result and that
instrumenting call sites one by one is how a site gets missed. The three
disagree only because F29 built the vault's per-row intent at a per-caller
site — an unbuilt intent, not a stale document. Reconciled by adding the
block at the second judge AND giving the reader the per-row check, so the
intent is now enforced where it was stated.

## §4 THE DIFFERENTIAL — proposals considered

| Proposal | Verdict |
|---|---|
| P0, the row's literal remedy: call `judged_data_block` in `premium_stage._append` | covers single names; misses the registration-before-the-look parity, the bucket member (the last-observed hazard, I5) and the next judge. Dominated by P1 |
| P1, the block at `observe`, keyed by symbol, on rows, registrations and basket members, with the reader's writer-gap line | ADOPTED, subject to the gate |
| P2, a shared judged-row writer that REFUSES a row with no block | REJECTED: a refused write loses a verdict record, which is worse than a row without bytes; F29's own principle is that the identity records and refuses nothing |
| P3, back-fill the 204 rows from the vintage of the judgement day | REJECTED: addendum 761's ruling (inventing a record), and §1 shows the day held two vintages on 161 of them, so a back-fill would be a guess for 79% |

## §5 SIMULATION AND MEASUREMENT

*(filled from the gate's record after its runs; the pre-registration above is
not edited)*

**The gate** `scripts/mc_cl484_premium_data_block.py`, record
`artifacts/mc_cl484_premium_data_block_2026-11-03.json`, 80 worlds a seed
through the real `_publish`, the real `PremiumStage` and its real judge
(`hold_route.judge_hold`, bootstrap included), the real `verdict_for_row`,
`anchor_for` and `writer_gaps`:

- **Shipped: GREEN on 138 judged hold rows over 3 seeds** (484: 47 judged,
  120: 46, fresh 20261103: 45). I1–I7 had 0 fails on every seed, and I8 (one
  seed run twice in one process) was identical.
- **Plants, each on seed 484, 24 worlds, 15 judged rows, all RED:**
  - no-block: I1 15, I3 15, I4 15, I5 11, I7 1. HEAD's behaviour also fails
    the money invariant, because a blockless row reads UNRECORDED and never
    RESTATED.
  - returns-block: I1 15, I2 39, I5 11.
  - stale-source: I1 15, I3 15, I4 15.
  - last-observed: I5 11.
  - no-detector: I7 1.
- **One of the gate's own checks was wrong first, and it was found by running
  the gate.** The first smoke run failed I4 on 17 of 17 judged rows. The
  gate's synthetic sidecars carried no `observed_at`, and `anchor_for`
  refuses a vintage that cannot be placed in time. Every live sidecar carries
  one (`data/cache/ZBRA_US_daily.provenance.json`:
  `2026-11-03T03:14:48.487115+00:00`, set by the fetch path's completeness
  declaration). The defect was the gate's world, not the module, so the
  metadata was made to match the real writer. No invariant was changed.
- **M1, the pre-registered measurement: 0 flips in 47 BACK_ADJUSTED worlds
  and 0 in 53 CORRECTED worlds** (the three seeds of the shipped run). The
  prediction holds as a point. Zero in 47 bounds the true rate below about
  6.4% at 95% (rule of three), not below 2%, so the measurement is
  CONSISTENT with the prediction and does not confirm it. The CORRECTED worlds
  change 1–3 bars by at most 5%, by construction. Read with that bound: a
  RESTATED reading of a hold row is mostly a re-scale the hold's verdict does
  not see, which is the vendor's documented behaviour (B). The tester's
  RESTATED_REPRODUCED class (F16) already measures exactly this on forward
  bars.
- **The real leg (read-only, the live stores):** `restated_trials` reads 5,876
  judged rows: UNRECORDED 5,689, RESTATED 64, EXTENDED 111, SAME 12. The new
  line reads **writer_gaps {hold-premium: 204}**, exactly the 204 rows of §1
  and nothing else. The 174 timing-judge rows since the cut are not named,
  and no pre-cut row is named.
- **Cost, measured:** one block takes 9.47 ms on an 8,867-bar series
  (ZBRA.US, 20 repetitions), about 2 s a sweep over ~200 daily instruments,
  against the judge's ~5 s per judged row (profiled: `monte_carlo.path_risk`
  dominates).
- **Plant-first on HEAD e47be699** (an exported tree, no `.git`, no
  junctions): both plants in `tests/test_cl484_premium_data_block.py` were RED
  (`KeyError: 'data'`; no attribute `writer_gaps`), and both twins were GREEN.

## §6 PRE-ADOPTION CHECKS

Reused holdout: none — nothing is re-judged, the block is computed from the
series already handed in. Hindsight labels: none. Small N per cell: not a
selection. Uncounted trials: none — no trial is added; two existing
registrations gain text in their basis. Cost differences: none enter. A
settled ruling re-opened: none (761's UNRECORDED-for-ever, R-CL480-1/2, 1020's
point-in-time rule all stand). An existing module duplicated: none —
`fingerprint.judged_data_block` and `market_data.source_identity` are reused.

## §7 LIMITS AND LEFTOVERS

- The 204 hold rows of 2026-10-29 stay UNRECORDED and stay named as a writer
  gap for ever. LIMIT: by addendum 761's ruling, back-filling them would
  invent a record, and the day held two vintages for 161 of them.
- The fallback anchor's two-vintage day is logged through the door as
  **CL-501** (F16, K06, no ruling).
- The hold rows carry no F09 run record (`run_id`, time, `data_as_of`).
  Logged through the door as **CL-502** (F09, K06, no ruling). It is a
  different mechanism (when, in which run), not this one (which bytes).
- A basket row's `data_members` is read by no reader. LIMIT: a basket has no
  paper route (CL-401), and `restated_trials` reads the pass and failure
  stores only.
- M1 bounds a hold's screen flip rate under restatement below about 6.4%, not
  2%. LIMIT: 47 worlds, measured and stated.
- The block takes the series as handed to `observe`, which is the series
  `prepare_instrument` returns. That is the series the timing judge consumes,
  so the two judges' consumed digests of one instrument on one sweep are
  equal by construction.

**Agreement:** the three legs agree that a judged row needs the identity of
its input whichever judge wrote it — the code shows one of two judges writing
it, the vault ruled it for every judged row, and the research says the rule is
per result and that per-call-site capture is how a producer gets missed; they
disagree only on granularity, settled toward the compact block.
