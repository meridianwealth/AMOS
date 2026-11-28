# R-CL538 — the order tag carries a registered strategy id, and a venue fill finds its strategy (F138, CL-538)

Session A9, worktree wt-A9, 2026-11-12. Cluster F138-ORDER-TAG-GRAMMAR, one row: CL-538.

## Pre-registration (written 2026-11-12T15:18Z, before any code or plant)

What the fix must do, each checked by a named test after the build:

- **P1 — the grammar.** `make_client_order_id` accepts every strategy id the estate has measured (the
  `S-BG-NNNN`, `BH-ISUS-NNN` and `HOLD-<symbol>-<n>d` shapes, which carry `-` and `.`), and
  `parse_client_order_id` returns exactly that id, the signal time and the sequence. The round trip holds for any
  id that is non-empty and carries no whitespace or control character.
- **P2 — no foreign id becomes ours.** Every id the old parser read as not ours still reads as not ours, unless
  it is a well-formed AMOS1 tag whose id holds a separator (the only class this fix admits).
- **P3 — the bot's tag names the strategy.** `LiveBot` with `strategy_id="S-BG-0238"` journals a tag that
  parses to `S-BG-0238`, not to a stripped `SBG0238` and not to `APEX`.
- **P4 — a venue fill attributes through the journal.** A fill whose venue ref is the 32-hex id the bot actually
  sent attributes to the strategy on that id's SUBMIT_INTENT row. A ref no journal row carries stays held. A ref
  two rows carry with two different strategies stays held: a contradiction is never resolved by picking one.
- **P5 — the capture uses it.** `scripts/capture_venue_telemetry.py` hands the cycle an attributor that reads
  the live order journal. A missing or unreadable journal attributes nothing and does not stop the cycle.

Materiality: none of these is a rate. Each is an exact property, and a test that reads RED on HEAD and GREEN after
is its evidence.

## Route (R4)

The claim, with its file and quote: `adaptive_apex/contracts/order_tagging.py`, `make_client_order_id` raises
when `SEPARATOR in strategy_id` ("a separator inside the id shifts every later field on parse"), and the parser
refuses the same (`if SEPARATOR in strategy_id ... return None`).

1. Our own cached data: the strategy ids in `data/tester/t2_status.json` (15 distinct on 2026-11-12) all carry
   `-`, and four shapes carry `.` too. No order journal exists yet in the live tree (`data/live/` holds only
   `execution_delay.json` and `locks`), so no fill has been mis-attributed.
2. The failing thing's own docstring: "**Strategy ids may not contain the separator.** Enforced at make-time,
   since a hyphenated id would shift every later field on parse." The premise is false: the last two fields are
   fixed-format (`YYYYMMDDTHHMMSS` and a positive integer), neither can contain the separator, so a parse from the
   right is unambiguous for any id. The docstring also says Kraken's `cl_ord_id` "can" carry the tag; that was
   corrected in `adaptive_apex/execution/venue_errors.py` `venue_client_order_id` (Kraken free text is at most 18
   characters).
3. Provenance and scope: the contract was written before any registered id existed (F-series, `NEW1` in its tests).
4. Who consumes the value: four writers and one reader.
   - `adaptive_apex/runtime/live_bot.py:203` `self.strategy_id = str(strategy_id).replace("-", "")` — **the row
     says the bot falls back to APEX; the code strips the hyphens**, so `S-BG-0238` is tagged `SBG0238`, a
     strategy that does not exist. Clause (a): the contradiction between the row and the code is a finding. The
     APEX fallback is reached only for an empty id.
   - `scripts/t2_live_run.py` `_order_identity`: the APEX fallback, as the row says.
   - `scripts/loop_bars.py` `_live_sender.cid`: strips the hyphens, as the bot does.
   - **All three digest the tag into a 32-hex venue id** (`venue_client_order_id`) and send THAT to both venues
     (Kraken `cl_ord_id`, `live_kraken_adapter.py:326`; IBKR `cOID`, `live_ibkr_adapter.py:346`). The tag itself
     never reaches a venue.
   - The reader, `adaptive_apex/connectors/venue_telemetry.py` `attribute_fill`, parses the venue's echoed ref as
     a tag. The echoed ref is the 32-hex digest, which never parses.
5. The store that records what happened: the order journal (`money_path.paths("live").journal`) carries the tag
   AND the venue id on every SUBMIT_INTENT row, and T2's rows carry `strategy_id` too. That is the join, and
   nothing reads it for attribution.

The step that answered: 4. The defect is larger than the row: fixing the separator alone attributes zero fills,
because no venue ever sees the tag.

## Differential

- **G-a: only the separator.** Evidence against: `venue_client_order_id` digests the tag before the send, and both
  adapters send the digest. A fill's `client_order_ref` is 32 hex; `parse_client_order_id` returns None for it
  at any grammar. Fixing only the grammar moves the attributed count from 0 to 0.
- **G-b: the separator, AND no path from the venue's id back to the journal.** Evidence for: the journal holds
  `client_order_id -> tag` (and `strategy_id` for T2), written before the send (CL-70), and `attribute_fill` has
  no access to it. This is the gap.
- G-c, considered and rejected: send the tag itself as the client id. Kraken refuses free text over 18 characters
  (quoted in `venue_errors.py`); the digest exists for that reason and for per-send uniqueness (CL-67). Reopening
  it would undo a ruled build.

## Gap (R3)

Missing: (1) a tag grammar that can carry the ids the estate registers; (2) a resolver from the id a venue echoes
on a fill to the strategy that sent it. What the system does today in their absence: tags every registered
strategy's order with a wrong id (`SBG0238`) or with `APEX`, and holds every venue fill as unattributed whatever
its tag, so `observed_delay` and per-strategy fill cost can never be measured from a live fill.

What the mechanism does that the check does not require: the row's check is "the tag carries the id". The build
also makes a venue fill reach its strategy through the journal, which is what the tag was for, and refuses to
attribute on a contradiction between journal rows.

## Classification

Not a delegation-interval stop. No money, no order parameter, no universe or compliance change, no new number in
a decision path. The venue client id stays a 32-hex SHA-256 prefix, unique per send; only the tag text digested
into it changes (the true id instead of a stripped one), which changes no property the venue or `submit_resolution`
relies on (lookups use the id the journal recorded, never a recomputation — checked: `_order_identity` has one
caller in each runner, at the send). The attribution change is in read-only telemetry.

## Pre-mortem

Assume this failed in a month. Why?
1. A journal row written before this fix carries a stripped tag (`AMOS1-SBG0238-...`) and attributes a fill to a
   strategy that does not exist. Mitigation: a row's explicit `strategy_id` is preferred over the tag's; and none
   exist (no journal in the live tree).
2. The capture reads a different journal from the one the runners write. Mitigation: one resolver,
   `money_path.paths("live").journal`, the path T2 and `loop_bars` already write (CL-524).
3. A torn or unreadable journal stops the capture. Mitigation: the reader returns an empty index and says so; the
   fills stay held, which is the old behaviour.
4. Two strategies' rows share one venue id (a digest collision, or a re-used id). Mitigation: held, never picked.
5. The `APEX` placeholder in old tags attributes fills to a strategy called APEX. Unchanged by this fix for a tag
   that literally says so; the journal join prefers a named strategy.

## Research, graded

| Source | Grade | Finding |
|---|---|---|
| FIX Protocol, ClOrdID (tag 11): "Unique identifier for Order as assigned by the buy-side ... Uniqueness must be guaranteed within a single trading day" | A (industry standard, replicated across every FIX venue) | The client id is an opaque unique key; the meaning behind it is the sender's own record. Supports a journal join over a self-describing id. |
| Kraken REST AddOrder, `cl_ord_id` (as quoted in `venue_errors.py`): long UUID, short UUID, or "Free format ascii text up to 18 characters" | A (the venue's own spec) | The tag (33+ characters for a registered id) cannot be the Kraken id. |
| IBKR Client Portal API 2.41.0, `cOID`: "must be unique for a 24 hour span ... no longer than 64 characters" (as quoted in `live_ibkr_adapter.py`) | A (the venue's own spec) | IBKR could carry the tag; Kraken cannot, and one scheme serves both. |
| Arguing the other way: a self-describing client id is common practice (e.g. strategy prefixes in ClOrdID) so that a fill attributes without a local store | B (practitioner convention; vendors of OMS products sell the mapping layer) | Valid where the venue's id is long enough; here it is not, and the local store already exists and is fsynced before the send. |

Decided on A: the venue id is opaque and the journal is the record.

## Reconciliation

Code: digests the tag and journals both (CL-67, CL-70); the parser cannot read a digest. Vault: the row describes
only the separator, and describes the bot's behaviour wrongly (APEX, where the code strips). Research: the venue
id is opaque by standard. Why they disagree: a stale document (the contract's Kraken sentence and its separator
premise) and an unbuilt intent (the contract's own "or maintain a userref->tag mapping of its own" — the mapping
was built as the journal and never read back).

## Measured on this tree

Strategy ids in `data/tester/t2_status.json` read 2026-11-12: 15 distinct; shapes `S-BG-99999` (7), `S-BG-9999`
(5), `BH-ISUS-999`, `HOLD-DPLM.LSE-9d`, `HOLD-BTC-USD.CC-9d` (digits masked); non-alphanumeric characters `-` and
`.` only. Every one is refused by HEAD's `make_client_order_id`. The live order journal does not exist yet.

## Simulation

None: no figure, threshold or policy moves. Every property in the pre-registration is exact and pinned by a test.

## Break-test before adopting (addendum 411's seven)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable, no
statistic. A settled ruling it re-opens: none; the digest (CL-67) and the journal-first write (CL-70) stand
unchanged, and option G-c, which would have reopened them, was rejected. An existing module it duplicates: none;
the journal reader is `order_event_log.read`, reused.

## Agreement

**Agreement:** code, record and research agree that the venue's id is opaque and the journal is where a fill finds
its strategy; they disagreed only where the contract's docstring was stale and where the row described the bot's
fallback wrongly, and both are corrected by this build.

## Dated addition, 2026-11-12 — CL-680: the two runners that still worked around the old grammar

Logged through the door as a LEFTOVER of CL-538, because both files were claimed by A2 (F98) during the build; A2
released the two functions the same afternoon, so it is fixed in this cluster rather than left.

- **Gap.** `scripts/t2_live_run.py` `_order_identity` kept the AMOS1-APEX fallback: since CL-538 it could not fire
  for a registered id, and for an id the contract still refuses it named APEX in the strategy's place, which is the
  hiding this cluster exists to remove. `scripts/loop_bars.py` stripped the hyphens before tagging, so its tag
  named `SBG0238`.
- **Built.** T2 lets `OrderTagMisuse` raise and its caller refuses the order with the reason, before the intent is
  journaled, so nothing is sent. The bar loop's id is one module function, `_bar_client_id`, tagging the strategy
  part of the holder key verbatim. Classification: no order parameter moves; the venue id is still the 32-hex
  digest, and for a hyphenated id it is now the digest of the true tag. Nothing recomputes it after the send.
- **Plants.** P7 (T2 refuses an untaggable id; RED on d24dfd3a) with its twin (a registered id tags verbatim); P8
  (the bar loop's id is the digest of the verbatim tag; RED on d24dfd3a) with its twin (an id without a hyphen).
- **Agreement (CL-680).** The code now agrees with the contract in every runner: no caller re-tags or strips an id.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | FIX Protocol, ClOrdID (tag 11): "Unique identifier for Order as assigned by the buy-side ... Uniqueness must be guaranteed within a single trading day" (line 110) |
| A | Kraken REST AddOrder, `cl_ord_id` (as quoted in `venue_errors.py`): long UUID, short UUID, or "Free format ascii text up to 18 characters" (line 111) |
| A | IBKR Client Portal API 2.41.0, `cOID`: "must be unique for a 24 hour span ... no longer than 64 characters" (as quoted in `live_ibkr_adapter.py`) (line 112) |
| B | Arguing the other way: a self-describing client id is common practice (e.g. strategy prefixes in ClOrdID) so that a fill attributes without a local store (line 113) |
