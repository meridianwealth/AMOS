# R-CL1368: a fill receipt is crossed against the held fill it attests (F315-FILL-RECEIPT-UNRECONCILED: CL-1368)

*Session A7, worktree wt-A7, built on 46109f7d7, 2026-12-24. Dispatched from batch B-2026-12-24a. The row is
logged, not yet folded, so the cluster board governs (as for CL-1286).*

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/reporting/receipts.py` at 46109f7d7, `append_once`:
`hit = find(path, kind=kind, key=key, value=event[key])` then `if hit is not None: return hit, False`, and
`find` matches `r["event"].get(key) == value` with no venue and no payload test. `scripts/receipt_events.py`
`_run` discards the returned row: `_row, new = receipts.append_once(...)`. `adaptive_apex/testing/venue_book.py`
`read_book` prices `venue_fills(venue)`, the held store, and reads the chain nowhere.
`adaptive_apex/reporting/l_emitter.py` `_fills` prints the store's qty/px/fee beside
`rcp:<id> (chained seq N ...)` found by `fill_id`, with no posture check.

**The step that answered: 2, the failing thing's own docstring, and 6, the record.** `receipts.py`'s docstring
says the chain closes the gap that "nothing could prove after the fact that a recorded event had not been
altered". The fault row (vault `05-build/open-items.md`, CL-1368) quotes R-G03's invariant 6 as "every receipt's
cited event exists in its source store (the lie catch)" and its 'Lie' break-test "a receipt citing a fill absent
from the fills store is a violation". `tests/test_receipts_chain.py`'s docstring says "Invariants 1-6 are stated
in R-G03", while `test_invariant_6_append_refuses_broken_chain` tests append refusal. Clause (a): the docstring
of the test file and R-G03 disagree on what invariant 6 is, and that contradiction is the finding. R-G03 itself
is not at `apex_wiring_charter_v41/charter/research/R-G03.md` in the live tree today (Glob `**/R-G03*` over the
live tree, 2026-12-24: no match); its text is taken from the row's quote, measured by A11 on 2026-12-10.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check receipt`: 162 modules; `--check attest`: 8. None crosses receipts against
the held store. `alerts/rules.py` pages on the chain's own posture (CL-405), never on its agreement with a
source store. `connectors/venue_telemetry.py` `hold_unattributed` is "Idempotent by (venue, fill_id)" (line 472):
the capture's own key, which the receipt find did not use. `live_stores.GUARDED` names no fills store (the row's
measurement). Nothing duplicated: the new reader sits in `receipts.py`, beside `find`, as the chain's own.

## 3. Differential

1. **The chain is broken** (a hash or write fault). Separated by the row's live measurement: the chain verifies
   VALID by `receipts.verify` and by an independent re-hash; all evidence captures are byte prefixes. Rejected.
2. **No reader crosses receipt and held row** (the backfill's find-and-discard, the book and the emitter reading
   the store alone). Separated by the plants P1, P2, P7: an edit, a deletion and a reused id each pass silent.
   Reproduced here as RED tests on 46109f7d7 (section 10). Adopted.
3. **The receipt payload is too thin** (it does not carry `executed_at`, `quote_ccy` or the price unit, which
   the book also reads). True and part of the gap: an edit of the time or the unit would pass even a reader that
   compared every receipted field. Folded into the build (`FILL_BOOK_FIELDS`), with the legacy limit stated.

## 4. Gap (R3), and the measurement on our stores

**Missing:** a reader that compares each held fill with its receipt by (venue, fill_id), names a contradiction,
and stops a consumer from reading a contradicted store as attested; and R-G03's invariant 6 (a receipt whose fill
is gone) as code and as a test. **Today, in its absence:** an edited held row is priced in the book and shown
with a receipt id beside it; a deleted one leaves the book silently; another venue's fill reusing an id gets no
receipt and wears the first venue's; the emitter prints "chained seq N" over a TAMPERED chain.

**Measured on this tree** (read-only, the live tree's `data/receipts/chain.jsonl` and
`data/forward/fills_unattributed.jsonl`, 2026-12-24 by the built reader;
`research/data/R-CL1368/live_reconcile.txt`): chain VALID, 14 held fills, 14 ATTESTED, 0 drifted, 0 unreceipted,
0 conflicting, 0 orphaned; the 14 receipts predate this fold and do not attest `executed_at`, `quote_ccy` or
`price_units_per_money_unit`. The book's attestation for kraken reads "14 of 14 held fills attested"; for ibkr
"0 of 0". So no live reading changes state: the exposure stays latent, as the row measured, and the venue read
under addendum 1654 (14 of 14 field for field against Kraken TradesHistory) is consistent with it.

## 5. Classification

Not money, not a venue order, not the universe, not compliance, no §51 or §46.3 amendment, no append-only
rewrite (receipts are never rewritten), no external send, no NEW NUMBER in a decision path. A decision path does
change: the venue book reads UNMEASURED on a contradiction. UNMEASURED is an existing, handled state of
`capital_framework.book_tier` ("an UNMEASURED book and reads as such"), so the change adds a reason, not a
state. Fail-safe direction only. Engineering's to build.

## 6. Pre-mortem

"This fix failed in a month: why?"

1. **A legitimate change to a held row reads as tampering and freezes the book.** The only writers of the store
   are the capture and `tools/ibkr_backfill.py`, both append-only and idempotent by (venue, fill_id); nothing
   rewrites a row. A venue correction under the same id would never enter the store through either (they skip a
   held key). So a contradiction can only come from a hand edit, a restore or a bug: refusing is right. Pinned by
   the gate's G2 (no false refusal across every non-contradicting act).
2. **New fills read as unattested and refuse the book between capture and backfill.** Built so they do not: an
   UNRECEIPTED fill is priced and disclosed. Pinned by `test_twin_a_fill_not_yet_receipted_is_priced_and_disclosed`.
3. **A broken chain halts the book.** It does not: a chain that does not verify attests nothing, the book says
   UNATTESTED in `why` and reads on (the chain pages through CL-405). Pinned by
   `test_an_untrusted_chain_attests_nothing_and_says_so`.
4. **The 14 legacy receipts are re-receipted under new ids by the venue-scoped find.** They are not: the find
   matches the receipt's own `venue`, which every legacy receipt carries; `append_once` finds them. Pinned by
   `test_the_backfill_finds_a_legacy_receipt_and_never_rereceipts_it` (a backfill over CR-017-format receipts
   appends nothing); the live chain's 14 all reconcile ATTESTED by venue (section 4).
5. **The emitter's whole-store read grows slow.** Linear in a store of 14 rows; the chain's own `find` is
   already a linear scan by its docstring.

## 7. Research, graded

Sources read in full this session by the research leg (its fetches; quotes verbatim):

| Grade | Source | Full text read | What it says that bears on this |
|---|---|---|---|
| A | FIX Latest, field ExecID (17), orchimate.org/fixtrading/fix-latest/fields/ExecID (the fiximate redirect; a published standard, not a sales document) | yes, the full field entry | *"Unique identifier of execution message as assigned by sell-side (broker, exchange, ECN)"*; *"Uniqueness must be guaranteed within a single trading day or the life of a multi-day order"*: an execution id is the VENUE's, so a fill is keyed (venue, fill_id), never by the id alone |
| A | FIX Latest, ExecRefID (19) and the ExecType code set (150) | yes, the field and code-set entries | ExecRefID *"used with Trade, Trade Cancel and Trade Correct execution types"*; G *"Trade Correct"*, H *"Trade Cancel"*: a correction is a NEW execution referring to the old one, never an edited payload under the old id |
| A | FIX Latest, PossDupFlag (43) | yes | *"Indicates possible retransmission of message with this sequence number"*: a session resend, no bearing on a fill's payload |
| A | Kraken REST API, Get Trades History and Query Trades Info (docs.kraken.com; the venue's own specification, graded A for what Kraken says of its own API, a bare assertion as to uniqueness) | yes | trade_id *"Unique identifier of trade executed"*, no scope stated; `count` *"is not the total number of matching trades"*. Supports scoping by venue; an incomplete fetch cannot delete a held fill here, the store is append-only |
| B | Kleppmann, "Turning the database inside out" (2015 talk transcript, martin.kleppmann.com; an academic who sells the book DDIA) | yes | a materialized view is *"a cached subset of the log, and you could rebuild it from the log at any time"*. **Argues the other way:** rebuild derived data from the source rather than block reads |
| B | Adkins et al., Building Secure and Reliable Systems, ch. 8 (Google, which sells cloud services; free online) | yes, the chapter | *"balance between optimizing for reliability by failing open (safe) and optimizing for security by failing closed (secure)"*; *"Security-critical operations should not fail open"*: cuts both ways, the organisation chooses |

NOT USED: Kleppmann, DDIA (no full text available); Crosby & Wallach 2009 (PDF fetched, not extractable, not
read). Per addendum 1833 the literature ask goes to amos-assistant, not a lean on memory.

## 8. Reconciliation

Code (what runs) keyed the capture by (venue, fill_id) and the receipt by fill_id: an unbuilt intent, the
receipt never took the capture's key. The vault (R-G03, as quoted) intended invariant 6 and the 'Lie' catch: an
unbuilt intent, and a stale document (the test file's claim to pin 1-6). Research (FIX) says an execution id is
the venue's, and that a correction is a new execution, so an edited payload under an old id is never a venue's
act. **Where research disagrees (Kleppmann): rebuild, do not refuse.** Why it does not govern here: neither the
store nor the receipt is the system of record, the VENUE is (the store is a capture of it, the receipt a hash of
an earlier capture, and the legacy receipts lack three fields, so the store cannot be rebuilt from them). A
contradiction is resolved by reading the venue, as addendum 1654 did; until then the book's reading is nobody's.
Google's chapter leaves the posture to the organisation; the estate's rule is that a refusal is said by name and
never read as zero (venue_book's own docstring), and UNMEASURED is that.

## 9. Simulation leg

### Simulation pre-registration

`scripts/mc_cl1368_fill_receipt_reconcile.py`, its `R24` literal governing, written before either seed runs.
Seeds 1368 (fixed) and 20261224 (fresh, the run day), 200 worlds each, 2-12 fills per world. Each world receipts
a held store with the SHIPPED backfill, applies one act (none, a new unreceipted fill, an edit of a book-read
field, a deletion, one id held twice with two payloads, another venue reusing an id, a forged chain row) and reads
the SHIPPED book on its live wiring. GREEN means G1-G5 all count zero:

- G1 every contradicting world (edit, delete, dup) refuses by CL-1368;
- G2 no non-contradicting world is refused by CL-1368;
- G3 the second backfill adds only new keys (never a second receipt of a contradicted fill);
- G4 another venue reusing an id gets its own receipt;
- G5 a forged chain row reads UNATTESTED, never "attested".

RED plant `--plant-blind` (the book reads no chain) MUST breach G1. Disclosed: a smoke of `run(1, 14, ...)`,
seed 1 at 14 worlds, before pre-registration, GREEN healthy and G1 = 5 under the plant. The plant's blind book
still refuses a conflicting duplicate, because that check reads the store alone; G1's breach comes from the
edit and delete worlds, which need the chain. Marks are fixed a priori (XBTGBP 45,000, near the drawn fills),
chosen a priori, since a mark moves no CL-1368 decision.

**Simulation leg:** scripts/mc_cl1368_fill_receipt_reconcile.py (a gate with an R24 literal)

## 10. Plants, build, proof

Plants first: `tests/test_cl1368_fill_receipt_reconcile.py`, 14 tests, all RED on 46109f7d7, and a 15th added after (the legacy-receipt backfill, green on the build)
(`research/data/R-CL1368/plants_on_head.txt`; the twins are red there only because `read_book(chain=)` and
`reconcile_fills` do not exist). Invariant 6 as R-G03 states it:
`tests/test_receipts_chain.py::test_r_g03_invariant_6_every_fill_receipt_cites_a_held_fill`, added by function
identity; the misnumbered test stays as it stands. test_receipts_chain: 10 collected, 10 passed before; 11
collected, 11 passed after.

Built: `receipts.fill_event`, `fill_key`, `reconcile_fills` (ATTESTED / DRIFTED / UNRECEIPTED / CONFLICT per
held fill, ORPHANED receipts, UNATTESTED on an untrusted chain); `find(match=)`, `append_once(match_keys=)`; the
backfill keys fills by venue, never re-receipts a contradicted fill, and returns what the chain says of the
store; the book refuses on a contradiction and states its attestation in `why`; the emitter shows a receipt only
beside a row it attests, CONTRADICTED with the receipt's figures, or the chain's posture.

**What the mechanism does that the check does not require:** new receipts attest the time, quote currency and
price unit the book reads, and record a field's absence so adding it later contradicts; the reconcile is one
reader any consumer can call, not a book-only check; the backfill reports drift, orphans and conflicts every
cycle.

## 11. Break-test (step 14)

- **Reused holdout:** none; the gate's worlds are synthetic and the seeds pre-registered.
- **Hindsight labels:** none; contradiction is defined by the act, not by the outcome.
- **Small N per cell:** 200 worlds per seed over 7 acts, about 28 per act per seed; each gated count is zero,
  so the bound is a count, not a rate.
- **Uncounted trials:** one smoke, disclosed in section 9.
- **Cost differences:** none; no cost figure is read.
- **A settled ruling it re-opens:** none found. CR-017 defines the fill receipt; adding fields is an extension,
  the legacy receipts are kept as written. HEAL_POLICY (R-CL404-2) is untouched.
- **An existing module it duplicates:** none; `reconcile_fills` sits beside `find` in the chain's own module.

**Residual, stated:** the 14 live receipts do not attest `executed_at`, `quote_ccy` or the price unit, and
cannot be made to without rewriting them (never). A venue correction (FIX Trade Correct / Cancel) has no
handling path in the capture at all; that is a different gap, not this row's.

**Agreement:** code, vault and research AGREE that a receipt must be bound to the held fill it attests and keyed
by venue. They DISAGREE on the response to a mismatch: Kleppmann's rebuild against the estate's refusal by name.
Resolved for refusal because the venue, not the store or the receipt, is the system of record (section 8).

## 12. Gate results (run after the pre-registration commit 2e5789272)

`py -3.14 scripts/mc_cl1368_fill_receipt_reconcile.py --fresh 20261224 --out artifacts/R-CL1368/gate.json`:
GREEN. Seed 1368: G1-G5 all 0 over 200 worlds (none 30, new unreceipted 25, other venue 31 and forged chain 23
MEASURED; edit 25, delete 33 and duplicate-conflict 33 UNMEASURED by CL-1368). Seed 20261224: G1-G5 all 0 (none
24, new 26, other venue 23, forged 22 MEASURED; edit 30, delete 40, duplicate 35 refused).

`--plant-blind` (`artifacts/R-CL1368/gate_plant_blind.json`): NOT GREEN, as pre-registered. G1 = 58 (seed 1368)
and 70 (seed 20261224): every delete world and 19 and 24 edit worlds read MEASURED. The 6 edit worlds per seed
that the blind book still reads UNMEASURED are edits of `symbol` to XBTUSD, refused for want of a USD rate, not
by CL-1368 (G1 counts them as misses, correctly). Duplicate-conflict worlds refuse under the plant too, as
section 9 disclosed: that check reads the store alone. Records: `research/data/R-CL1368/gate_run.txt`,
`gate_plant_blind.txt`.

The scenarios the research covered and the gate: an execution id reused by another venue (FIX scope) is G4; a
correction under the same id, which FIX says never happens (a correction is a new ExecID), is the edit act and
refuses; an incomplete venue fetch cannot remove a held row (Kraken `count`), so no world models it.
