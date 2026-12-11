# R-CL1405 — a Sharia PASS past its window still reaches creation and reads PASS at testing, by the four steps (F325 / CL-1405)

Session A5, worktree wt-A5, 2026-12-11. Cluster F325-EXPIRED-APPROVAL-TO-CREATION, row CL-1405
(logged by amos-assistant from A6's step-3 draft 5, vault 8f8e827b, door lines 45dc36b0). Handed by
amos-assistant 2026-12-11, batch B-2026-12-11: *"This touches the Sharia screen, so read S13 first;
where the claim tool keeps it, take the four steps and send me the ruling ask."* Claimed
(`tools/fold_claim.py claim`, files `creation_universe_sync.py` and `screening_gate.py`) at
99bd33be, then synced to 52c98704.

**S13, read first.** AMOS is Sharia-SCREENED, never compliant (ledger lines 4724, 8627). Every status
in this note is a screen status. The governing records here are dated ledger entries: addendum 137
(the forex class rule, *"PASS-ratified-spot-conditions"*), addendum 229 (delegated admission),
addendum 231 (catalogue discovery), addendum 665 (F03 / CL-39 sub-ruling 2, the stage table) and
Hussain's contract answers Q8 and Q16 of `research/R-FABRIC-CONTRACT-2026-12-10.md` §4.1.

**The two rulings that bind this row, verbatim from §4.1:**
- **Q8**, *"yes it can get passed on to creation"*, agreed reading: *"an unscreened (`pending_screen`)
  instrument MAY be handed to creation and researched at once. The screen must still run, and nothing
  on that instrument moves past creation (testing, paper, live) until it passes."*
- **Q16**, *"retire the shria scren on corpoat event."*, agreed reading: *"The quarterly re-screen is
  the only scheduled re-check."*

**R2 check, before raising anything.** The ledger's one prior act on these rows is F156 / CL-652
(ledger line 98641): *"An instrument in neither file today keeps its approval to its own expiry, its
basis saying the note's source was not re-read; withdrawal remains F133's act."* That disposes of the
BASIS text, and it assumed the expiry would work. No disposition on what happens AT the expiry exists:
`tools/rulings_tickets.py` carries no ticket naming CL-1405, F325, valid_until or a lapsed approval.

**Route (R4), the defect claim with its file and quote.**
`adaptive_apex/prospecting/creation_universe_sync.py:72`:
*"elif v.get("venue") == "ibkr" and bucket == "approved":"* never reads `valid_until`.
`adaptive_apex/prospecting/screening_gate.py` step 2 of `route`: *"if cached is not None and
cached.bucket == APPROVED and on <= cached.valid_until: return cached"*, which re-screens a lapsed
PASS only when something calls `route` on it, and only snapshot nodes are routed.
- Step 1, our own data: answers the SIZE (section 1.0).
- Step 2, the failing thing's own docstring: the bridge says *"a revoked screening verdict withdraws
  the hunt cell"*. It is silent on a LAPSED one. `ScreenVerdict.valid_until`'s comment says *"PASS
  verdicts only: last date (inclusive) the verdict answers for"*. The bridge copies a verdict past the
  date it answers for. Silence is not an explanation (clause b): the claim survives.
- Step 4, who consumes it: `adaptive_apex/testing/forward_holds.py` `screening_held` (T1 paper, T2
  live) reads `research/screening_stage.resolve` on the MERGED universe row's `screening` string. That
  string is the lapsed verdict's basis, which contains "PASS", so `classify_string` returns PASS.
  **The consumer turns a lapsed PASS into a testing-stage PASS.** This is the part of the defect that
  touches Q8: the row as logged said "reaches creation", which Q8 allows of an unscreened instrument.
- Step 6, the ledger: CL-652's note above. Its intent (keep to expiry, then lapse) is unbuilt.
Answered at step 4. Clause (c) does not apply: the window is a declared, measured date, not a gap.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

### 1.0 What the estate does today (measured 2026-12-11, derived from data)

Read-only against the live tree's `data/` (`Adaptive_Apex_OneClick_Prod`), with the worktree's code.
Scripts in `research/data/R-CL1405/` (committed with this step).

- `data/prospecting/screen_buckets.json`: 1,234 approved verdicts. **74 have `valid_until`
  2026-09-30**, all `*.FOREX`, venue ibkr, `screened_on` 2026-09-09. The other 1,160 carry 2026-12-31.
- **All 74 are outside every universe snapshot ever written** (`universe_u-2026-09-01` to
  `universe_u-2026-12-11`): never touched, so never re-screened. All 1,160 in-window approvals ARE in
  the 2026-12-11 snapshot (608 ibkr, 552 kraken), so the 2026-12-31 lapse WILL re-screen them on
  touch. The defect lives only on approvals whose instrument left, or never entered, the snapshot.
- **All 74 are the mirror spelling of a pair that is in the snapshot** (AUDEUR for EURAUD, ZARSGD for
  SGDZAR, ...). Source: `catalogue_discovery.discover` admitted both orientations on its first live
  run, then gained the guard at `catalogue_discovery.py` *"continue     # AUDEUR is EURAUD mirrored —
  one orientation per pair, or every trial is asked twice (found on the first live run, 2026-09-09:
  the vendor lists both)"*. The guard drops a mirror from the discovered FILE. It does not withdraw
  the mirror's approval (F133's `withdraw_refused` acts on REFUSED symbols, and a mirror is skipped,
  not refused).
- `data/prospecting/instrument_universe_synced.yaml`: **74 of 74 are synced**, under
  `equities_singles` (154 FOREX symbols there: 80 current, 74 lapsed).
- **The testing gate reads all 74 as PASS** (`forward_holds._universe` + `screening_stage.resolve`):
  `('PASS', 'universe', 'equities_singles'): 74`. No register row exists for any of them.
- **Exposure past creation today: none.** `data/tester/registry.jsonl` holds 0 strategies on any of
  the 74.
- **Creation spends on them.** `data/trials/kc4_pool.jsonl` has 12,300 lines naming one of the 74
  (2026-09: 4,418; 10: 4,195; 11: 3,233; 12: 454), 7,882 of them after the window closed. Their
  mirrors carry 27,782. Each of the 12,300 is a trial asked on the inverted series of a pair that is
  hunted anyway: the guard's own stated harm, *"every trial is asked twice"*.

**What a re-screen of the 74 would return today.** `universe_screener` → `hand_ruled_screener`:
*"A note beginning "PASS" approves; anything else, including a symbol absent from the map, stays
PENDING, fail-closed"*. The 74 are in neither universe file, so each re-screens to `pending_screen`
with no window. The forex CLASS rule (addendum 137) is unchanged; the per-symbol admission that
carried them (231 under 229) no longer lists them.

### 1.1 Each option, broken alone

**O0 — leave it (status quo).**
- Breaks Q8: a lapsed PASS reads PASS at T1/T2 (`screening_held`), so a pass on AUDEUR.FOREX would be
  admitted to paper on a screen that answers for nothing after 2026-09-30. Exposure today is 0
  strategies; it is one creation pass away.
- Breaks Q16: the quarterly re-check never runs for the 74, and never will.
- Breaks the mirror guard's intent: 7,882 trials since the window closed on inverted duplicates.
- Grows: every instrument that leaves the snapshot (CL-1367's departures; 18 nodes left on
  2026-11-20) keeps its PASS forever in the same way.

**O1 — re-screen every lapsed PASS at the first tick past its window, wherever it sits; the bridge
and the testing gate never read a lapsed PASS as a PASS.** The fabric tick routes every APPROVED
verdict with `valid_until < on` through the gate (`route` already does "3 — neither: screen NOW"), not
only snapshot nodes; the bridge skips an approval past its window; a lapsed universe row resolves
`NO_RECORD` at testing.
- Measured effect today: 74 → `pending_screen` (no note in either file); 74 leave the synced file;
  0 strategies move; 1,160 untouched until 2027-01-01, when touch re-screens them as it did on
  2026-10-01 (the 80 current FOREX approvals carry 2026-12-31, so touch re-screened them then).
- Break (a): it removes 74 symbols from creation. **A universe change.** It loses no economic
  coverage (each mirror's twin is hunted and carries a current PASS), but it is a change to what
  creation hunts and is FIX_DRILL step 6's STOP.
- Break (b): the ibkr equity screener and the crypto screener also run on a lapsed verdict outside
  the snapshot. Today there are none, so this is measured as 0, but the crypto screener writes
  `review_queue.jsonl` on a miss. A late re-screen can file a review request for an instrument the
  fabric no longer watches. Bounded by the count of lapsed out-of-snapshot verdicts per quarter.
- Break (c): `pending_screen` with no window re-screens on every touch. These 74 are never touched,
  so after O1 they are re-screened once per tick by the sweep, each to the same PENDING. Cost is a
  dictionary lookup per symbol; a sweep that re-screens only `APPROVED` lapsed rows avoids it.
- Break (d), duplicates an existing module? `pre_screener.pre_screen_tick` screens snapshot nodes
  WITHOUT a verdict (`untouched_queue`); it never looks at a stale verdict, and never outside the
  snapshot. Not a duplicate, but its loop is the natural seat; O1 must not create a second shelf
  (it uses the same `gate` and bucket store).

**O2 — the bridge alone refuses a lapsed PASS; no re-screen.**
- Measured effect: 74 leave the synced file; the testing gate then finds no universe row and reads
  `NO_RECORD` (held). Same creation change as O1.
- Break: the bucket store still says `approved` for 74 instruments whose screen answers for nothing,
  forever. Q16's re-check still never runs; C-G3 stays unmet. Any other reader of the bucket store
  (`kraken_listing_feed`, `health/record_resolvers`, `grounded_live`) still reads an approval.
- Break: it fixes the copy, not the record. R3: this is the check's narrowest turn-green.

**O3 — re-screen as O1, but keep lapsed FX in creation as pending research (Q8 permits it).**
- Measured effect: the 74 stay hunted; the testing gate must read them `NO_RECORD`; the bridge must
  learn to sync `pending_screen` ibkr rows, which today it never does (`build_synced_universe` syncs
  pending only for kraken Group B). That carries the other 25 pending ibkr rows too (22 US, 3 FOREX)
  into creation unless filtered, which is a SECOND universe change.
- Break: keeps 7,882-and-growing duplicate trials on inverted series. **Uncounted trials** (the
  seven-item checklist): every one is a KC4 trial on information already tested through its twin.
- Break: re-opens a settled act. The mirror guard of 2026-09-09 (addendum 231's discovery) decided
  one orientation per pair; O3 keeps both.

### 1.2 Step-1 summary (no recommendation yet; that is step 3)

| Option | Lapsed PASS reads PASS at testing | Q16 re-check runs | Creation hunts the 74 | Bucket record true | Universe change |
|---|---|---|---|---|---|
| O0 | yes (breaks Q8) | no | yes | no | none |
| O1 | no | yes | no | yes | 74 out |
| O2 | no | no | no | no | 74 out |
| O3 | no | yes | yes | yes | 74 kept + 25 pending in, unless filtered |

**Two further findings, not this row's, carried for the door:** (i) the bridge files every approved
ibkr verdict, FX included, under `equities_singles` (154 FOREX symbols); (ii) the mirror guard skips
a mirror without withdrawing its approval, which is how the 74 survived. (ii) is this row's cause and
O1 cures its effect; (i) is a separate class defect, to be checked against the register before it is
drafted.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched, quoted from FULL TEXT, and graded

Read by a research-leg agent for this session on 2026-12-11. Every quote below is from a full text
that was fetched and read. Anything that was not read in full is listed in 2.2 and is not leaned on.

### 2.1 Sources read in full text

| # | Source | Grade | Verbatim, with section | What it bears on |
|---|---|---|---|---|
| S1 | MSCI Islamic Index Series Methodology, October 2024, https://www.msci.com/indexes/documents/methodology/2_MSCI_Islamic_Index_Series_Methodology_20241030.pdf (all 21 pages) | **B**, MSCI sells index licences | §3.1 *"MSCI will fully reassess the composition of the Islamic Indexes by applying the Business Activity Screening in Section 2.1 and the Financial Screening in Section 2.2 to all the applicable securities on a quarterly basis at the Quarterly Index Review."* §2 *"Securities for which sufficient financial information is not available to determine the business activity information and financial ratios described in the following sections are considered non-compliant with the Islamic Index Methodology."* §3.3 a failing security *"will be excluded from any Islamic Index until its compliance with the Islamic Index Screens in Section 2 above can be positively determined."* §3.4 *"MSCI's Sharia advisors will issue a periodic certification covering that period of review"* | Cadence: quarterly, applied to ALL applicable securities, not to touched ones. Status: a verdict that cannot be determined is non-compliant; re-entry needs a POSITIVE determination; the certificate covers its own period only. |
| S2 | S&P Shariah Indices Methodology, February 2014 edition, https://www.spice-indices.com/idpfiles/spice-assets/resources/public/documents/methodology-sp-shariah-indices_20140206.pdf (all 32 pages; superseded) | **B**, S&P DJI sells index licences; Ratings Intelligence is a paid screening consultancy | Compliance Audit: *"As soon as any new information regarding a constituent company is collected, compliance is reviewed. RI provides the compliance data to S&P Dow Jones Indices via a monthly compliance report."* Timing of Changes: *"Updates due to changes in compliance are applied once a month on the third Friday of the month."* | **Argues the other way on cadence:** monthly and ongoing, not quarterly. Bears on Q16's cadence, which is ruled and not re-opened here. |
| S3 | FTSE Yasaar Global Equity Shariah Index Series Ground Rules v4.6, February 2026, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/ftse-yasaar-global-equity-shariah-index-series-ground-rules.pdf (all 19 pages) | **B**, FTSE Russell sells index licences; Yasaar is the paid screener | §4.3 *"Yasaar will ensure that all constituents and potential constituents are screened quarterly to determine their Shariah status."* §5.2 *"Shariah screening will be reassessed quarterly in March, June, September and December"* | Cadence: quarterly, of ALL constituents AND potential constituents: the re-check is not limited to what is currently looked at. |
| S4 | Qadi, Sharma, Medda, "When Values-Based Screens Disagree: Continuous Shariah Compliance and Classification Dynamics", arXiv:2512.22858 v3, 19 October 2026, https://arxiv.org/html/2512.22858v3 (read to character 100,000 of 100,695) | **E**: an unrefereed preprint with no seller; worth pre-registering, never decides | §5 *"AAOIFI changes state in 3.36% of all consecutive pairs"*; *"4.60% of compliant states breach the next month"* | **Against** a quarterly PASS being current inside its quarter: on US equities a monthly recomputation flips about 1 in 22 compliant states the next month. Scope: US equities 1999-2024, not FX, not crypto. |

### 2.2 NOT USED (not read in full)

- Current S&P Shariah methodology (reportedly February 2026): HTTP 403 on every spglobal.com URL.
  Only search snippets were seen. Not cited.
- AAOIFI Shari'ah Standard No. 1, Trading in Currencies: members-only full text. The AAOIFI page
  shows its scope only. A secondary summary (islamicfinance.com, grade C) was read and is not leaned
  on. Its point, that the spot conditions attach to the TRANSACTION and not to a pair's changing
  financials, is the argument the other way for FX. That argument is already on the record from
  `research/R-CL652-screen-basis.md` (addendum 137's class rule) and is not re-sourced here.
- NOT USED: Derigs and Marzban 2008, IJIMEFM 1(4):285-303, abstract only. It concerns methods disagreeing, not
  cadence.

### 2.3 What the full texts change against step 1

1. **No source covers a review that never happened.** All three providers assume the next review
   takes place. That is silence, not support for either reading (R4 clause b). Two clauses come
   closest and both point the same way: S1 §2 (insufficient information means non-compliant) and
   S1 §3.4 (the certificate covers its own period only). **An expired PASS is not a PASS** in the
   only primary text that speaks near the case. That supports O1 and O2 against O0.
2. **The re-check covers everything held, not only what is looked at** (S1 §3.1 *"all the
   applicable securities"*; S3 §4.3 *"all constituents and potential constituents"*). Today's
   re-screen covers only snapshot nodes. That supports O1 against O2: O2 never re-checks.
3. **Re-entry needs a positive determination** (S1 §3.3). Under O1 the 74 re-screen to
   `pending_screen` because no record names them today. That is the fail-closed default the gate
   already applies (`hand_ruled_screener`, *"commodity/forex admissions are ruling acts, never
   defaults"*), not a new judgement.
4. **Against:** S2 (monthly) and S4 (4.60% monthly breach) say a quarterly cadence can be stale
   inside its own quarter. Q16 RULED quarterly as the only scheduled re-check, and the stated limit
   is carried in C-G3. This note does not re-open it. S4's scope is equities; for spot FX the
   argument the other way (2.2) says a pair's status does not drift with financials at all.
5. **The class finding of step 1 (i) is already known and handled.** `scripts/loop_background.py`
   ~5584: *"keyed on WHAT THE INSTRUMENT IS and not on the universe bucket: 125 fx pairs sit in
   `equities_singles`"*, so creation's cost no longer reads the bucket. It is not drafted as a new
   fault.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements, each from a break in step 1 or a finding in step 2

- **R1 (break O1 c).** The sweep re-screens only `approved` verdicts whose `valid_until < on`. A
  `pending_screen` row with no window is not swept, so the 74 are re-screened ONCE, at the first tick
  past their window, and not on every tick after.
- **R2 (break O1 b).** A verdict outside today's snapshot needs an asset class for `route`. It takes
  the class from the newest snapshot in which the instrument appears. Where it never appeared, the
  venue and spelling decide: kraken is crypto, `*.FOREX` is forex, a hand-file commodity is commodity,
  and anything else is equity. That is the same split the gate's screeners are keyed on, so no new
  classifier is written.
- **R3 (break O1 d).** One shelf, one gate. The sweep calls the tick's own `ScreenOnTouchGate.route`
  on the same `ScreeningBuckets`, before `buckets.save`, so the bridge reads the re-screened verdicts
  from disk on the same tick. `pre_screener` is not changed: it screens snapshot nodes with no
  verdict, which is a different set.
- **R4 (step 2 finding 1; route step 4).** The bridge refuses an approval whose window has closed,
  even if the sweep did not run on that tick (a crashed tick, a hand-run sync). A lapsed PASS then
  never reaches the synced file, so the testing gate finds no universe row and reads `NO_RECORD`:
  *"held until screened"* (addendum 665).
- **Not taken: a date on the testing gate's universe read.** `screening_stage.resolve` takes no date.
  Making it date-aware changes three runners' call shapes (`t1_paper_run`, `t2_live_run`,
  `loop_tester`). With R4 it is needed only if the fabric stalls across a window boundary. That limit
  is stated, and it is bounded by the fabric's own liveness alarm, not by this build.

### 3.2 The recommendation, and its reason

**Recommend O1 with R1 to R4.**
- It is the only option that makes the bucket record true (step 1 table) and runs Q16's re-check on
  everything held. S1 §3.1 and S3 §4.3 re-check all holdings, not only what is looked at.
- It reads an undetermined status as not-PASS, which is S1 §2 and §3.3 and the gate's own fail-closed
  rule. That keeps Q8: nothing past creation without a current PASS.
- It loses no economic coverage. Each of the 74 is a mirror of a pair that is hunted and carries a
  current PASS. It stops 7,882-and-growing trials that duplicate their twins, which is what the mirror
  guard of 2026-09-09 was written to stop.

**Why not the others.** O0 breaks Q8 and Q16. O2 turns the copy green and leaves the record false;
by R3 that is a change, not a fix. O3 keeps the duplicate trials, re-opens the mirror guard and makes
a second universe change.

**Why this is still Hussain's call, not a provisional build.** It removes 74 symbols from creation's
universe and changes what the Sharia screen's record says. Both are FIX_DRILL step 6 STOP classes,
and `tools/fold_claim.py` refuses `--provisional` for Sharia rows. The ask is **R-CL1405-1**.

### 3.3 What step 4 must be able to overturn

- (a) O1 moves an in-window verdict, any of the 1,160.
- (b) O1 drops an instrument whose screen still passes. Planted: a lapsed approval outside the
  snapshot whose symbol still carries a PASS note in a universe file must re-approve with a new window
  and stay synced.
- (c) After O1, the testing gate still reads any of the 74 as PASS.
- (d) After O1, a twin of any of the 74 loses its PASS (coverage lost).
- (e) The window boundary is inclusive: a PASS with `valid_until == on` is not swept.

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_cl1405_lapsed_approvals.py`, committed ALONE after this section and before any
scored run. Nothing is built: the row is ruling-held (3.2). The gate therefore carries the
recommendation as two candidate functions of its own: `sweep_lapsed`, which is R1 to R3, and
`bridge_o1`, which is R4. They are the specification the build must reproduce after the ruling. The
gate calls the real `ScreenOnTouchGate`, `universe_screener`, `build_synced_universe` and
`screening_stage.resolve`. **There are no random draws.** The gate is deterministic, so the
fixed-and-fresh seed leg of FIX_DRILL step 13 does not apply, and this says so instead of inventing a
seed.

**Inputs, fixed now.** Copies, taken at the results run, of the live tree's
`data/prospecting/screen_buckets.json`, `config/instrument_universe.yaml`,
`data/prospecting/instrument_universe_discovered.yaml`, every `universe_u-*.json` and
`data/compliance/screening_register.jsonl`. The gate prints each file's sha256 and row count. `on` is
2026-12-11. Plants are built inside the gate on top of the copied record.

**Criteria. Each one is PASS or FAIL, and each says what a FAIL does to R-CL1405-1:**

- **C1, the real record, O0 reproduced.** On the copied record with today's code, the count of
  lapsed approvals that the testing gate reads as PASS equals the count of lapsed approvals that are
  synced. Step 1 measured 74 and 74. *FAIL means step 1's measurement does not reproduce, and the
  ask is not sent.*
- **C2, the real record, O1 (3.3 a, c).** After `sweep_lapsed` and `bridge_o1`: 0 lapsed approvals
  remain; 0 of the 1,160 in-window verdicts change bucket, `screened_on` or `valid_until`; 0 of the
  formerly lapsed instruments read PASS at the testing gate; and the synced file loses exactly the
  formerly lapsed approvals that did not re-approve. *FAIL means O1 is wrong as specified, and it is
  not recommended.*
- **C3, coverage (3.3 d).** After O1, every mirror twin of a formerly lapsed instrument that read
  PASS before still reads PASS at the testing gate. *FAIL means coverage was lost, and the ask must
  say so.*
- **C4, plant, still passing (3.3 b).** A lapsed approval outside every snapshot whose `*.FOREX`
  symbol carries a `PASS` note in the discovered file re-approves, with `valid_until` equal to the
  tick's window, and stays synced. *FAIL means O1 drops a passing instrument, and there is no build.*
- **C5, plant, boundary (3.3 e).** An approval with `valid_until == on` is untouched by the sweep and
  stays synced. *FAIL means an off-by-one, and there is no build until it is fixed.*
- **C6, plant, R1.** A second sweep on the same `on`, after the first, re-screens 0 verdicts.
  *FAIL means break O1 (c) is not cured.*
- **C7, plant, R4.** With the sweep NOT run, `bridge_o1` alone still keeps every lapsed approval out
  of the synced file. *FAIL means the defence for a missed tick does not hold.*

**Materiality.** Every criterion is a count compared with zero, or with a count measured in step 1.
Each guards one item of 3.3, or the reproduction of step 1. No tolerance is set, because none is
needed: no figure is estimated.

**What is NOT tested, and stays a stated limit:** a fabric that stalls across a window boundary
(3.1, "not taken"); whether quarterly is the right cadence (Q16, ruled); the crypto screener's
review-queue side effect on an out-of-snapshot re-screen (break O1 b). There are 0 such verdicts
today, so it cannot be measured on the real record.

## 5. Step 4c — results, against the pre-registration 2dedc6e8

Gate `scripts/mc_cl1405_lapsed_approvals.py` at d5675efb, committed alone before this run. It was run
once, 2026-12-11, on copies of the live tree's stores. The output is `research/R-CL1405-gate.out.txt`,
and it prints every input's sha256 (buckets 5e15be1ba47e96bc, hand file 5c428ffba7cc4d39, discovered
3c9fe4387742705b, register 3242b9acf3851b71, 102 snapshots).

| Criterion | Result | Figure |
|---|---|---|
| C1, O0 reproduced | **PASS** | lapsed 74, synced 74, testing gate reads PASS on 74 |
| C2, O1 on the real record | **PASS** | swept 74; still lapsed 0; in-window verdicts moved 0; testing PASS after 0; re-approved 0; left the synced file 74 of the expected 74; the 74 now `pending_screen` |
| C3, coverage | **PASS** | 74 mirror twins read PASS before and 74 after; lost 0 |
| C4, plant still passing | **PASS** | re-approved until 2026-12-31 and still synced |
| C5, plant boundary | **PASS** | `valid_until == on` not swept, still approved, still synced |
| C6, R1 | **PASS** | a second sweep re-screened 0 |
| C7, R4 | **PASS** | with no sweep, the bridge alone keeps 0 lapsed approvals in the synced file |

**GATE PASS. The recommendation of 3.2 stands as specified.** None of 3.3's five failure modes
occurred. The 74 re-screen to `pending_screen`, the fail-closed default (*"commodity/forex admissions
are ruling acts, never defaults"*), because no universe file names them today. All 74 leave creation,
and no economic coverage is lost: each one's twin is still hunted and still reads PASS.

**Did it miss a scenario the research covered?** S1 §3.3's "re-entry needs a positive determination"
is C4 (a re-screen that still finds a PASS note re-approves) and C2 (one that finds none does not).
S1 §3.1 and S3 §4.3's "all holdings" is C2's sweep over instruments outside every snapshot. S2 and
S4's monthly-cadence argument is out of scope by Q16 and is stated as a limit in section 4. The
crypto and equity screeners on an out-of-snapshot lapse are not exercised, because there are 0 such
verdicts today (section 4, NOT tested). The gate's screeners for those classes RAISE if called, and
none was called.

**Agreement:** the three legs agree. The code (step 1) shows a lapsed PASS reaching testing as PASS.
The record (Q8, Q16 and CL-652's "keeps its approval to its own expiry") intended it to lapse. The
research (S1 §2, §3.4) reads an undetermined status as not compliant. They DISAGREE on one point
only, cadence: S2 and S4 argue monthly, and Q16 rules quarterly. That is carried as a limit and not
re-opened.

**R-CL1405-1, for Hussain (Sharia screen and creation universe; not built, not provisional):**
Approve O1: every Sharia PASS past its window is re-screened at the first fabric tick after it,
whether or not the fabric still watches the instrument, and creation and the testing gate never read
a lapsed PASS as a PASS. Today that moves the 74 lapsed FOREX approvals (all mirror spellings, such
as AUDEUR for EURAUD) to `pending_screen` and takes them out of creation. Their 74 twins stay hunted
and stay PASS. Basis: sections 1.0, 2.3, 3.2 and 5 of this note.

RULINGS: R-CL1405-1 open, for Hussain. No self-resolved provisional (a Sharia row).

## 6. Build, after R-CL1405-1 was RULED (yes, ledger addendum 1701)

Session A5, worktree wt-A5, 2026-12-11, claimed at 976394e1 (`creation_universe_sync.py`,
`screening_gate.py`, `scripts/run_prospecting.py`). Built exactly as the gate d5675efb specifies.

- **R1-R3**, `adaptive_apex/prospecting/screening_gate.py`: `lapsed_approvals` (approved, window
  closed before `on`, the end inclusive), `lapsed_asset_class` (newest `universe_u-*.json` naming the
  instrument, read newest first and only until every lapsed instrument is found; else kraken crypto,
  `*.FOREX` forex, hand-file commodity, else equity) and `sweep_lapsed` (each lapsed verdict through
  the tick's own `gate.route`, on the same shelf).
- **Wiring**, `scripts/run_prospecting.py`: `sweep_lapsed(gate, on, snapshot_dir=OUT, hand=_hand)`
  after the pre-screener and before `buckets.save`, so the bridge reads the re-screened verdicts from
  disk. A sweep failure is printed and the tick's other verdicts still save, because R4 keeps every
  lapsed PASS out on its own.
- **R4**, `adaptive_apex/prospecting/creation_universe_sync.py`: `build_synced_universe(path, on=...)`
  skips an approval past its window (`lapsed_on`); `sync_and_report` passes the tick's `on`. Without a
  date the bridge is unchanged (it cannot know a window closed), and a row with no window is not
  called lapsed.

**What it does that the check does not require (R3).** It re-screens the lapsed rows on the record
rather than hiding them (C2's bucket truth, Q16's re-check), it acts on any instrument class and venue
rather than the 74 FOREX mirrors, and the bridge's refusal holds even on a tick where the sweep failed
or a sync was run by hand.

**The build reproduces the gate.** `research/R-CL1405-build-reproduces-gate.out.txt` runs the gate's
own harness on fresh copies of the live stores twice, once with the gate's candidate functions and
once with the built ones: lapsed 74, swept 74, synced 1,164, testing PASS after 0 in both; swept
lists identical, the saved `screen_buckets.json` BYTE-identical, the synced symbol sets identical; the
built bridge alone (C7) leaves 0 lapsed approvals in the synced file.

**Simulation leg (planted run):** tests/test_cl1405_lapsed_approvals.py — no figure, threshold or
policy number moves (the window is the tick's own quarter end, unchanged), so the simulation is the
planted run plus the gate d5675efb. On HEAD 976394e1 the plant
`test_plant_lapsed_pass_never_reaches_synced_file_or_reads_pass` FAILED at *"assert 'AUDEUR.FOREX' not
in {'AUDEUR.FOREX', 'EURAUD.FOREX'}"* and its twin
`test_twin_in_window_and_boundary_pass_stay_synced_and_pass` passed (7 collected, 6 failed, 1 passed;
the other four failed on the missing sweep). On the build: 7 collected, 7 passed.

**Stated limits, carried from section 4.** A fabric that stalls across a window boundary leaves the
testing gate's universe read undated (the bridge then holds the last synced file); the crypto and
equity screeners on an out-of-snapshot lapse are not exercised on the real record (0 such verdicts
today), and the crypto screener files a review request on a miss.

### Break test F325-EXPIRED-APPROVAL-TO-CREATION#1
- attack the check's own claim :: `research/R-CL1405-build-reproduces-gate.out.txt` (C7: the built bridge with NO sweep run still leaves 0 lapsed approvals synced, so the claim does not rest on the sweep running)
- include files I did not write :: `research/R-CL1405-build-reproduces-gate.out.txt` (copies of the live tree's screen_buckets.json, both universe files and all 102 universe_u snapshots, written by the fabric)
- vary the world size :: `tests/test_cl1405_lapsed_approvals.py` (2- and 3-verdict worlds) against `research/R-CL1405-build-reproduces-gate.out.txt` (1,234 approvals, 1,164 synced)
- try the obvious fix and show it is wrong :: research/R-CL1405-lapsed-approvals.md:121 (O2, the bridge alone: the bucket store keeps 74 approvals that answer for nothing and Q16's re-check never runs)
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --scanners --run` (84 files with the loop and store-write censuses: 1233 collected, 1231 passed, 1 failed, 1 error, see section 6 and addendum 1713; live lane 7 collected, 7 passed)
- reproduce on the unchanged code first :: `research/R-CL1405-gate.out.txt` (C1: O0 reproduced, lapsed 74, synced 74, testing PASS 74) and the plant RED on HEAD 976394e1
- walk it on the AST, not on a string :: `tests/test_cl544_nul_tail_readers.py` (store_read_census walks the AST and caught the first draft's json.loads inside a loop in lapsed_asset_class; fixed in ec6ff710 by the loop-free _snapshot_nodes)
