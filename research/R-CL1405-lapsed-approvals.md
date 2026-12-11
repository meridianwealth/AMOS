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
