# R-CL1481-CL1482: the per-scope verification gate reaches only the market_data reads

Session A5, worktree wt-A5, 2026-12-21. F355-VERIFICATION-GATE-REACH, rows CL-1481 and CL-1482 (both
logged 2026-12-21 as the residual of CL-1201, addendum 1770 LEFTOVERS). Hand dispatched from batch
B-2026-12-21 (Hussain, 2026-12-21: "okay approved"). Built on 392e9afe. CL-1201's own note
(`research/R-CL1201-verification-gate.md`, A10) is read first and not repeated: its graded table stands
for the per-scope question, and this note adds only what reach and storage need.

## Route (R4)

**The claims, each with its file and quote.**

- CL-1481. `scripts/fetch_and_screen_named_instruments.py:140`
  `adapter = EodhdAdapter(api_key=key, bypass_verification_gate=True)`, and the same at
  `scripts/fetch_constituent_volume.py:69`, `scripts/fetch_crypto_universe.py:76`,
  `scripts/fetch_extended_panel.py:63`. The adapter's contract (`eodhd_adapter.py:128`):
  *"The bypass exists only for the sample-pull verification script itself ... never as a silent default."*
- CL-1482. `adaptive_apex/data_vendors/aux_feeds.py:199`: *"The aux scope is UNVERIFIED (no sample pull
  covers it); its sidecars do not yet carry the state (a stated LIMIT)."*

1. Our own data. The live `data/aux/vintages.jsonl` holds 110 rows (etf_and_leaders 51, onchain 31,
   breadth 16, breadth_pit 12) and none carries a verification field. `data/aux/breadth_pit/vintages.jsonl`
   holds 658 rows, none with one. Measured 2026-12-21, read-only, on the live tree.
2. The docstring. `verification_gate.py` says the state *"travels on each sidecar (`scope_reading`), so the
   vendor-level pass is never read alone"*, and `SCOPES` lists `"aux"`; `scope_of` says *"`aux` is named
   by its caller, never inferred from a symbol"*.
3. Provenance and scope. CL-1201 (addendum 1770, PROVISIONAL O3) wired the per-scope reading into
   `market_data._verification_for`, which the three `market_data` writers call. It named the aux sidecars
   and the four scripts as LIMITs.
4. Consumers. **This is the step that answers.** `require_scope` has ONE caller,
   `market_data._verification_for` (grep `require_scope\|scope_reading` over `adaptive_apex/`, `scripts/`,
   `tools/`, 2026-12-21: `verification_gate.py` itself and `market_data.py:1137`). `aux_feeds._eodhd()`
   returns `market_data._production_adapter()`, which passes only the adapter's VENDOR-level check
   (`EodhdAdapter._check_verification_gate`). `produce_breadth` (`aux_feeds.py:236`) and
   `breadth_pit_feed` (`_ask` line 294, `_ask_code` line 460) call `adapter.fetch_ohlcv` directly. So
   no code ever computes the `aux` scope, and **an `aux` placed in `ENFORCED_SCOPES` refuses nothing**.
5. The store. Above: zero verification fields in either aux vintage ledger. The cache sidecars carry none
   either (1,800 EODHD and 1,356 eodhd-intraday sidecars, 0 with `verification`), because the standing
   loops run release r20261207-0ba5bb7, which predates CL-1201's build e9145acd. That is the release
   model working, not a defect: CL-1201 reaches the stores at the next adoption.
6. The ledger. Addendum 1770 records O3 as PROVISIONAL, RECORD mode, `ENFORCED_SCOPES` empty, and
   "enforcing a scope is Hussain's". Nothing on record settles how the aux reads are scoped beyond the
   comment that names them `aux`.

The claims survive at step 4, and clause (a) applies: `SCOPES` and the docstring say `aux` is a scope that
can be recorded and, one day, enforced; the code has no path on which `aux` is ever read. That
contradiction is the finding.

## Check what exists (S3)

- `tools/capability_inventory.py --check verification`: 23 modules; the gate is
  `data_vendors/verification_gate.py` (`scope_of`, `scope_reading`, `require_scope`,
  `production_registry`). Reused, not duplicated.
- `--check provenance`: 121 modules. The scripts already write `*.provenance.json` sidecars
  (`fetch_extended_panel.py`, `fetch_crypto_universe.py`); the field goes into those, not a new store.
- The aux producers already write one row per refresh to `data/aux/vintages.jsonl` (`refresh_due`),
  which is the aux feeds' record of *which vintage a verdict read*. The state goes there, beside the
  digest it describes. No new store.
- `market_data._production_adapter` is the one place the production adapter is built. Reused.

## Differential

- **G1, the row as worded: four scripts pass a flag.** Removing `bypass_verification_gate=True` from the
  four scripts would satisfy CL-1481's grep. It would make the vendor-level check pass and leave every
  script output with no state, exactly as the aux producers are today. **Evidence against G1 alone:**
  the aux producers already build the adapter without the bypass (since e9145acd) and still record
  nothing and cannot be enforced (Route step 4). So dropping the flag is not the mechanism.
- **G2, the gate is reached by a function, not by the adapter.** The per-scope reading exists only as
  `market_data._verification_for`, called by `market_data`'s own writers. Any caller that holds an
  adapter (the aux producers, the breadth point-in-time feed, the four scripts) passes the vendor-level
  check and nothing else. **Evidence for G2:** with `ENFORCED_SCOPES = {"aux"}` patched, HEAD's
  `produce_breadth` still fetches and writes rows (plant P4 below, RED on HEAD).
- **G3, a storage gap only (CL-1482 as worded).** Add a field to the vintage row. **Evidence against G3
  alone:** a field needs a reading to write, and no reading is ever computed for an aux fetch (step 4);
  writing `scope_reading("aux")` by hand without consulting the gate would be a label, not a check.

G2 explains both rows; G1 and G3 are its two visible ends.

## Gap (R3)

**What is missing:** the per-scope gate lives at one function inside `market_data`, so it reaches only
the reads `market_data` makes. A fetch made through an adapter handle (two library producers, four hand-run
scripts) is neither recorded by scope nor refusable by scope, and what those fetches write carries no state.

**What the system does today in its absence:** the aux producers and the breadth point-in-time feed pass
the vendor-level check (the us_eod record makes EODHD "verified") and write series with no scope state;
the four scripts skip even that; `"aux"` in `ENFORCED_SCOPES` would refuse nothing, so CL-1201's "enforce
one scope at a time" is not true for aux.

**What the mechanism does that the check does not require.** The checks ask that four flags go and that a
sidecar carry a state. This build moves the gate onto the adapter handle itself (`ScopedAdapter`), so
every `fetch_ohlcv` through it is scoped, recorded and enforceable, including any future caller; it makes
`aux` enforceable for the first time; it keeps per-scope readings (never one collapsed word) on each
record; and it gives a reader one call (`aux_feeds.verification_of`) that says the state of a feed's
newest vintage, or says that the vintage predates the record.

## Classification

Engineering. Not money, a venue order, the universe or compliance: RECORD mode is unchanged,
`ENFORCED_SCOPES` stays empty, so no read the loops make changes. No new number in a decision path. Not
an append-only rewrite: the vintage ledger gains a field on new rows only. One reading is carried, not
made: the aux reads are scoped `aux`, as CL-1201's comment named them, including the one-off
`fetch_constituent_volume.py`, whose output is `aux_feeds.CONSTITUENT_SEED` (the same series, so the same
scope). Whether `aux` constituent reads should instead count as `us_eod` (they are US end-of-day bars,
and the sample pull checked delisted US names) would move a scope to VERIFIED, which the `RECORDED`
comment reserves to a human's verdict on a logged sample pull. Not taken here; stated as a limit.

## Pre-mortem

Assume this failed in a month. Why?

- **A new producer builds an adapter some other way** and is unscoped again. Answered: the aux producers
  reach EODHD through `aux_feeds._eodhd()`, which now returns the scoped handle; a plant pins that every
  `EodhdAdapter(...)` construction in `scripts/` and `adaptive_apex/` outside the sample-pull script and
  `market_data._production_adapter` is absent (AST).
- **The wrapper hides an adapter method** a caller needs. Answered: `ScopedAdapter` delegates every other
  attribute unchanged; only `fetch_ohlcv` is gated, which is the only EODHD method these six callers use
  (grep 2026-12-21).
- **A reader takes one word for a mixed feed.** `etf_and_leaders` reads `us_eod` ETFs and `crypto`
  leaders. Answered: the record keeps every scope's reading and the summary state is the weakest one
  (UNVERIFIED if any input is).
- **An enforced scope stops a whole breadth pass.** A refused fetch raises `VendorVerificationAbsent`
  inside the per-name `try`, so each name is recorded failed, as any refused fetch is. Nothing is enforced
  today.
- **Old vintage rows are read as verified because the field is absent.** Answered: `verification_of`
  returns `None` with the reason *"written before F355"*, never a state.

## Research (graded)

The per-scope question (is a vendor's quality a per-market fact) is CL-1201's and is graded there:
Ince and Porter 2006 (A), Alexander and Dakos 2020 (A), Brownlees and Gallo 2006 (A), the vendor's own
sources page (B, EODHD sells the data), and the contrary Barndorff-Nielsen et al. 2009 (A) and OCC
2023-17 (C). Read, not re-fetched. This row's new question is narrower: **where must a verification state
live so that a consumer reads it with the data?**

| Grade | Source (what it sells) | What it says (from memory, not re-fetched this session) | Bears on |
|---|---|---|---|
| A | Buneman, Khanna and Tan (2001), "Why and Where: A Characterization of Data Provenance", ICDT 2001, LNCS 1973 | provenance of a derived datum is a property of its inputs and must be carried with the output; "where-provenance" names the input locations a value was copied from | the aux files are derived from many fetches; the record must name the inputs' scopes, per scope, with the output |
| A | W3C PROV-DM (2013), W3C Recommendation (a standard, many implementations; no seller) | an entity is `wasGeneratedBy` an activity that `used` other entities; attributes attach to the entity record | the vintage row is the entity record for one refresh of an aux file; the state is an attribute of that record, not of the code |
| A | **Contrary.** Simmhan, Plale and Gannon (2005), "A Survey of Data Provenance in e-Science", SIGMOD Record 34(3) | coarse-grained (file or workflow level) provenance is cheap but cannot say which part of a derived file came from which input; fine-grained provenance costs storage | argues a per-file state over a mixed file can mislead. Shapes the design: per-scope readings are kept, not one word |

~~Decide on A: carry the state with the output record (Buneman, PROV). Let the contrary shape: keep each
scope's reading, never only a summary.~~ (struck 2026-12-22 under addendum 1833's standing rule, below.)
Nothing leans on C.

*Dated note, 2026-12-22 (session A5; Hussain's standing rule of 2026-12-22, addendum 1833 a0c0dc31: "can
we make sure if you need access to literature you ask instead of reading abstracts"):* **all three rows
above are NOT USED.** They were written from memory, with no full text read, which is weaker than an
abstract. None is in the reading list (`C:/Users/info/OneDrive/READING LIST FOR EDGE/`, searched by name
2026-12-22). Their exact citations went to amos-assistant to ask for. Until a full text arrives, no claim,
option or recommendation here rests on them. The design rests on the code reading (Route step 4: one
caller of `require_scope`), the store measurement, and the planted run. Keeping every scope's reading
rather than one word is decided a priori: `etf_and_leaders` reads two scopes (Pre-mortem). CL-1201's
graded rows cited in the paragraph above are that note's (A10), several of them abstract only. This note
rests nothing on them; the per-scope reading it reuses is code (`verification_gate.SCOPES`, `scope_of`). **E:** whether a future sample pull for `aux`
should be pre-registered is for whoever logs one; not this row.

## Reconciliation

- **Code** (what runs): the gate's per-scope function is called from one module; two library producers and
  four scripts hold adapters the gate never sees.
- **Vault** (what was ruled): CL-1201 says the state travels on every EODHD sidecar and names these two
  gaps as its LIMITs; CL-1481/CL-1482 restate them.
- **Research** (what is known): the state belongs with the output record, per input scope.
- **Where they disagree, and why.** The vault rows describe two separate leftovers (a flag, a field). The
  code shows one cause: an unbuilt intent, the gate never made a property of the adapter handle. So the
  fix is one mechanism, not two patches. The docstring's `aux` scope is an unbuilt intent too: named,
  never computed.

## Own measurement (measured on this tree, 2026-12-21)

Derived from data, read-only, the live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`:
`data/aux/vintages.jsonl` 110 rows, 0 with `verification`; `data/aux/breadth_pit/vintages.jsonl` 658 rows,
0 with it; `data/cache/*.provenance.json` 3,695 sidecars, 0 with it (release 0ba5bb7 predates e9145acd).
The scripts' output folders `data/panel_extended/` and `data/crypto_extended/` do not exist in the live
tree, so their one-off runs have not been repeated since the stores left git; nothing to backfill.
Grep of `require_scope|scope_reading` callers: one outside the gate module (`market_data.py:1137`).

## Simulation

**Simulation leg (planted run):** tests/test_cl1481_cl1482_gate_reach.py

No figure, threshold or policy moves: RECORD mode, `ENFORCED_SCOPES` empty, no number. The drill's
simulation leg is not owed. The planted run stands in for it (below), with a stubbed vendor and a
temporary root; nothing is fetched.

**Plants (written before the fix, run on HEAD 392e9afe):** `tests/test_cl1481_cl1482_gate_reach.py`.

- P1: no file under `scripts/` but the sample-pull script passes `bypass_verification_gate=True` (AST).
- P2: every `EodhdAdapter(` construction under `scripts/` and `adaptive_apex/` is the sample-pull
  script's or `market_data._production_adapter`'s; the four scripts build through
  `verification_gate.script_adapter`.
- P3: `produce_breadth` with a stubbed vendor returns `verification` naming `aux` UNVERIFIED, and the
  vintage row `refresh_due` writes carries it.
- P4: with `ENFORCED_SCOPES = {"aux"}`, `produce_breadth` adds no row and records every name failed with
  the gate's refusal.
- P5: `fetch_extended_panel` run with a stubbed vendor writes a provenance sidecar whose `verification`
  names `us_eod` VERIFIED with its log.
- P6: `aux_feeds.verification_of` reads the newest vintage row's state, and says an older row predates it.
- P7: `etf_and_leaders` records each input scope (`us_eod` and `crypto`), and the summary is UNVERIFIED.
- Twins: T1 with nothing enforced, `produce_breadth` writes the same rows as before; T2 a `ScopedAdapter`
  with no fixed scope reads a `.US` symbol as `us_eod` VERIFIED and still fetches when `us_eod` is
  enforced; T3 attributes other than `fetch_ohlcv` pass through unchanged.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials: none; no statistic is computed.
- Cost differences: none; the same fetches are made.
- A settled ruling it re-opens: CL-1201 O3 is PROVISIONAL (addendum 1770). This build keeps its reading
  (RECORD mode, `aux` named by caller) and re-opens nothing; it builds two of its stated LIMITs.
- An existing module it duplicates: the wrapper calls `require_scope`; it does not re-implement scoping.
  `market_data._verification_for` stays as it is (its writers have no adapter handle on the intraday
  path).
- Broke on first read: putting the gate inside `EodhdAdapter` itself. The adapter is a vendor class shared
  with the sample-pull script, which must stay ungated, and its constructor contract is CL-1201's; a
  wrapper leaves both alone. Dropped in favour of the wrapper.

## Triangulation

**Agreement:** the code reading (one caller of `require_scope`), the store measurement (0 of 768 aux
vintage rows carry a state) ~~and the research (the state belongs with the output, per input scope)~~
(struck 2026-12-22: the research rows are NOT USED, see the dated note under Research) agree
that the gap is one of reach, not of a flag or a field. They disagree with the rows' own framing, which
treats them as two separate leftovers; the plants P3 and P4 show both close only when the gate is a
property of the adapter handle.

## Limits

- RECORD mode refuses nothing (CL-1201's, unchanged).
- Whether the aux constituent reads are `us_eod` rather than `aux` is not decided here (Classification).
- The four scripts' outputs fetched before this build carry no state; none of their output folders exist
  in the live tree.
- The `breadth_pit` per-name restatement rows (`data/aux/breadth_pit/vintages.jsonl`) do not carry the
  state; the pass's marker vintage in `data/aux/vintages.jsonl` does, for the whole pass.
- The stores carry nothing until a release containing this build is adopted.
