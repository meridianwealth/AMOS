# R-CL1246-1: should the three standing READ loops sign with a query-only Kraken key, and what may they do until one exists? The four steps (F293 / CL-1246)

Session A15, worktree wt-A15, 2026-12-25. Dispatched from batch B-2026-12-24a (Hussain, 2026-12-24: "so lets tell the
dispatcher group B is done and have a batch of 33 approved?"). The row is RULING-HELD: creating a query-only key and
reading a key's permissions at the venue are Hussain's acts on his account (the row's ruling cell). This note runs the
four steps so the engineering half is built PROVISIONAL and only his act waits.

Credentials in this note: NAMES and LENGTHS only, read through `secret_env.present` (S11). No value was read into the
transcript.

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The claim: **the three read loops hold the order-capable key**. Vault `05-build/open-items.md` row CL-1246: *"fill capture
(hourly), the venue fee measure (daily) and the major-cost measure (daily) load the same key and secret from the same
`.env`; no read-only key exists"*.

1. Our own data: `research/data/R-CL1246/measure_scope.txt` (this note's measurement): the live `.env` names
   `KRAKEN_API_KEY` (56 chars) and `KRAKEN_API_SECRET` (88 chars) and no other Kraken name.
2. The failing thing's own docstring: `adaptive_apex/secret_env.py` *"The value for `key`: the process environment first,
   then `.env`."* It takes a key NAME from any caller; it has no notion of who asks or for what.
3. Provenance and scope: the three call sites ask for the order key by name:
   `scripts/capture_venue_telemetry.py:65` *"key = secret_env.get("KRAKEN_API_KEY") or """*;
   `scripts/venue_fee_measure.py:81` the same line; `scripts/measure_per_instrument_cost.py:133`
   *"api_key=env["KRAKEN_API_KEY"], api_secret=env["KRAKEN_API_SECRET"]"*.
4. Who consumes the value: the read loops use exactly two private endpoints, `private/TradesHistory`
   (`adaptive_apex/connectors/venue_telemetry.py`) and `private/TradeVolume`
   (`adaptive_apex/execution/venue_fee_measure.py`); no other `private/` path appears outside
   `execution/live_kraken_adapter.py` (grep, this tree). Nothing in the read loops needs an order right.
5. The store of what happened: `data/forward/fill_capture_runs.jsonl` 1,684 Kraken runs since 2026-10-15, 1,656 OK;
   `data/health/venue_fee_measurements.jsonl` 180 measured TradeVolume rows over 88 days. The loops run on the order key.
6. The ledger: addendum 1654 item 3 (2026-12-10): *"Readback by Hussain: every permission was ticked, including Withdraw,
   Deposit, Earn and Export data ... Asked "Will you untick those four now?", answer "done". Not verified from the venue
   side."* So the key today holds query, order and cancel rights by his word; Withdraw removed by his word.

Step 6 answers it: the defect claim SURVIVES. The read loops hold order and cancel rights they never use, and the code
has no place where a loop's credential need is written down.

## Differential

- **G-a (scope):** no per-loop credential scope: `secret_env.get` hands any key to any caller, so a read loop asks for
  the order key because nothing else is offered. Evidence for: the three call sites spell `KRAKEN_API_KEY`; no
  query-key name exists in code or `.env` (grep: no `KRAKEN_QUERY`/`READ_API_KEY` anywhere in `adaptive_apex`,
  `scripts`, `tools`, `config`, `tests`).
- **G-b (attestation):** the key's rights are not recorded where code can read them, so nothing can tell a loop (or a
  health check) what the key it holds may do. Evidence for: addendum 1654 is the only record, prose, "not verified from
  the venue side".
- **G-c (isolation):** every process can read the whole `.env`, so even a scoped resolver does not stop a COMPROMISED
  read loop from reading the order key. Evidence: `governance/credential_law.py` docstring *"against a deliberate
  injected exfiltration the boundary is OS isolation, PARKED by Hussain until Stage 1 exits"*.

What separates them: G-c is real but parked by a settled ruling, so it is not this row's to build. G-a without G-b
leaves a borrow invisible; G-b without G-a records a risk and changes nothing. The row's gap is **G-a with G-b's record
of the borrow**: the scope must exist in code, and every run that signs with a key outside its scope must say so.

## Gap

**Missing:** a credential SCOPE. Nothing names which credential a loop needs (query, or order), nothing gives a read
loop a query-only key when one exists, and nothing records, per run, which key a read loop actually signed with.
**What the system does today:** all three read loops sign `private/TradesHistory` and `private/TradeVolume` with
`KRAKEN_API_KEY`, the key the live adapter and the order probes send orders with; a defect in any read loop that reached
`AddOrder`/`CancelOrder` would be accepted by the venue, and the record would not show the loop held that right.

## Classification

Not money, not a venue order (no order path is touched: the live adapter and the probes keep `KRAKEN_API_KEY`), not the
universe or compliance, no §51/§46.3 amendment, no append-only rewrite, no external send, and no new number in a
decision path. The engineering half builds PROVISIONAL. **Hussain's acts, which stay his:** creating the query-only key
at the venue, putting it in the live `.env`, and the date from which a read loop with no query key is REFUSED rather
than allowed to borrow.

## Pre-mortem

Assume this failed in a month. Why?
1. The query key was created but the loops still sign with the order key, because a fourth reader was missed or a
   release still runs old code. Guard: the scope is resolved in ONE place and every run record carries the key's scope
   word; a test walks every `KRAKEN_API_KEY` reader in `scripts/` and `adaptive_apex/` against an allow-list.
2. The query key was created WITH order rights ("all ticked" again, as addendum 1654 found). Guard: the scope cannot see
   the venue; the record says "query key, rights attested by: none" until Hussain's attestation is recorded.
3. Refusing too early stopped fill capture (24 runs a day) and the fee measures, and money-truth went dark. Guard: the
   borrow is allowed and recorded until his enforce date, never refused by default.
4. A value leaked into the new record. Guard: the record carries a scope word and the key's NAME, never a value or a
   digest of it.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show (measured on the live tree, read-only; `research/data/R-CL1246/measure_scope.py` and `.txt`)

- `data/forward/fill_capture_runs.jsonl`: 1,684 Kraken runs over 72 days (2026-10-15 to 2026-12-25); 1,656 OK,
  4 UNREACHABLE, **24 NO_CREDENTIALS**; up to 24 runs a day in the last 14 days; 7 new fills held in total.
- `data/health/venue_fee_measurements.jsonl`: 181 TradeVolume rows, 180 with a measured fee, 88 days, last 2026-12-24.
- `data/health/per_instrument_cost.jsonl`: 1,558 rows; each carries a `fee_tier` from TradeVolume.
- Live `.env`, names only: `KRAKEN_API_KEY` (56), `KRAKEN_API_SECRET` (88); no second Kraken key.
- Private endpoints the read loops call: `TradesHistory`, `TradeVolume` (two; grep). The order adapter's
  `/0/private/{path}` is the only other.
- Ledger addendum 1654 item 3: rights by Hussain's readback, Withdraw/Deposit/Earn/Export unticked by his word,
  unverified from the venue side.

### 1.2 The options, each broken alone

- **O1 Status quo, write the attestation down only.** Breaks: nothing changes for a defective read loop; it still holds
  order and cancel rights. Records a risk, contains none.
- **O2 A scope resolver, BORROW-and-record until his date.** Read loops ask for scope `kraken.query`: the query pair if
  present, else the order pair with the run marked `borrowed`; from `QUERY_SCOPE_ENFORCE_FROM` (None until he answers)
  a borrow is refused. Breaks: until the key exists, containment is ZERO (every run borrows, 24 a day), so the build's
  only effect today is the record; and it contains a DEFECT, not a compromise (G-c: the same `.env` is readable).
- **O3 A scope resolver that REFUSES with no query key.** Breaks on the stores: from the build until Hussain creates the
  key, fill capture records `NO_CREDENTIALS` (the status already exists: 24 such runs on record) up to 24 times a day,
  the fee measure writes no TradeVolume row (180 of 181 rows are the fee arm) and `per_instrument_cost` loses its
  `fee_tier`. That silences the fee drift check the Cost section rests on, a live regression shipped "to fix later" (S1).
- **O4 OS isolation (a separate user or sandbox per loop, so a read loop cannot open the order key).** Breaks: it re-opens
  the estate's OS-enforced isolation work, which Hussain PARKED until Stage 1 exits (ledger, dated note under
  addendum 1179, 2026-11-12: AGENT PASSPORTS, an AppContainer per role *"measured without admin to refuse .env"*; his
  words *"we're not expanding on this any further. this just needs to be kept in mind once we have exited stage 1"*).
  That ruling is about agent roles, not loop processes, but the mechanism (an AppContainer that cannot open `.env`) is
  the same one, so building it for loops would expand what he said not to expand. Not this row's.
- **O5 Read the key's rights back from the venue by a validate-only order call.** Breaks: it sends an order request to
  the venue (classification: a venue order is the sitting's), and the key whose rights are in doubt is the order key, so
  the probe proves an order right by exercising one.

Step 1 leaves O2 as the only option that contains anything once his key exists without regressing a live loop before;
step 2 must test whether a query-only key is enough for the two endpoints, and whether splitting keys in one file is
containment at all.
