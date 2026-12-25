# R-CL1246-1: should the three standing READ loops sign with a query-only Kraken key, and what may they do until one exists? The four steps (F293 / CL-1246)

Session A15, worktree wt-A15, 2026-12-25. Dispatched from batch B-2026-12-24a (Hussain, 2026-12-24: "so lets tell the
dispatcher group B is done and have a batch of 33 approved?"). The row is RULING-HELD: creating a query-only key and
reading a key's permissions at the venue are Hussain's acts on his account (the row's ruling cell). This note runs the
four steps so the engineering half is built PROVISIONAL and only his act waits.

Credentials in this note: NAMES and LENGTHS only, read through `secret_env.present` (S11). No value was read into the
transcript.

**Four-step: step 4 of 4** (results in section 5; build owed)

**Simulation leg:** scripts/mc_cl1246_credential_scope.py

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

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-25 by a research leg (full pages read through a fetch tool; quotes are that tool's verbatim extracts,
capped near 125 characters). Grades by addendum 411: every Kraken row is **B**, interest named: *the venue sells API
access and documents its own product*.

| # | Claim at a break | Source | Quote | Grade | Scope / limit |
|---|---|---|---|---|---|
| S1 | TradeVolume (fee arm, both fee loops) needs Query Funds only | https://docs.kraken.com/api/docs/rest-api/get-trade-volume | "API Key Permissions Required:" "Funds permissions - Query" | B | the guide's Query Funds row omits TradeVolume (contradiction by omission) |
| S2 | TradesHistory (fill capture) needs a query right only | https://docs.kraken.com/api/docs/rest-api/get-trade-history | "API Key Permissions Required: `Orders and trades - Query closed orders & trades`" | B | the guide table lists it under BOTH open and closed query rows (R4 (a): a contradiction between two owners; the key must carry closed, and carrying open as well costs no order right) |
| S3 | Placing an order needs Create & modify | https://docs.kraken.com/api/docs/rest-api/add-order | "API Key Permissions Required: `Orders and trades - Create & modify orders`" | B | whether `validate=true` enforces it: NO source (E) |
| S4 | Cancel needs Create & modify OR Cancel & close | https://docs.kraken.com/api/docs/rest-api/cancel-order | "`Orders and trades - Create & modify orders` or `Orders and trades - Cancel & close orders`" | B | so a query key must carry NEITHER |
| S5 | A key without the right is refused, not obeyed | https://docs.kraken.com/exchange/guides/general/errors | "The API key exists and authenticated correctly, but does not have the permission required for this endpoint." | B | the containment is the venue's refusal (`EGeneral:Permission denied`) |
| S6 | A key's own rights can be READ BACK by a call needing no permission | https://docs.kraken.com/api-reference/account-data/get-api-key-info.md | returns the key's "name, permissions, restrictions, and usage timestamps"; "API Key Permissions Required: None" | B | undated page; not tried against our key (E); breaks O5 as stated in step 1 — a readback need not exercise an order right |
| S7 | One key per bot or concurrent process | https://support.kraken.com/articles/360001148063 | "Create multiple API keys" | B | ties to CL-1109: a second key gets its own nonce sequence (`execution/key_turn.py` keys state by key digest) |
| S8 | Separate keys per purpose, read-only for data | https://docs.kraken.com/exchange/guides/rest/api-keys | "Use separate keys per purpose. Give your market data service a read-only key." | B | |
| S9 | Separate keys contain permissions, not balances | https://blog.kraken.com/product/api/unlocked-6-multi-strategy-operations-subaccounts-api-keys (15 May 2026) | "Balances, volume tier, and per-pair rate limits remain shared across keys." | C (marketing blog) | not leaned on; consistent with S5 |
| S10 | Least privilege, the principle | Saltzer & Schroeder 1975, "The Protection of Information in Computer Systems", https://www.cs.virginia.edu/~evans/cs551/saltzer/ | "Every program and every user of the system should operate using the least set of privileges necessary to complete the job." | A | a design principle; says nothing about where keys are stored |
| S11 | Least privilege applied to processes | NIST SP 800-53 AC-6, https://csf.tools/reference/nist-sp-800-53/r5/ac/ac-6/ (mirror; the CSRC page did not fetch) | "The principle of least privilege is also applied to system processes" | A, secondary copy | may be Rev 4 wording |
| S12 | AGAINST / LIMIT: the principles are warnings, usability limits them | https://www.cs.virginia.edu/~evans/cs551/saltzer/ | "these principles do not represent absolute rules--they serve best as warnings." | A | a limit, not a refutation |
| S13 | AGAINST / LIMIT: granular privilege costs and is hard to manage | Google, *Building Secure and Reliable Systems*, ch. 5, https://google.github.io/building-secure-and-reliable-systems/raw/ch05.html | "A highly granular security posture is a very powerful tool, but it's also complex and therefore challenging to manage." | B (Google sells cloud and security products) | |
| S14 | LIMIT: secrets in one environment share one exposure | OWASP Secrets Management Cheat Sheet §5.1, https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html | "environment variables are generally accessible to all processes and may be included in logs or system dumps." | B/C (community guide) | my reading: two keys in one `.env` do not contain a COMPROMISED process (G-c) |
| — | NIST SP 800-57 Pt 1 Rev 5 (key proliferation) | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57pt1r5.pdf | located, text not extractable | NOT USED | not read in full |

What step 2 does to step 1:
- **O2's premise holds at the venue (S1, S2, S4, S5):** both endpoints the read loops call need only query rights, and a
  key without Create & modify or Cancel & close is refused those calls. A query key contains a DEFECTIVE read loop.
- **S14 confirms G-c:** it does not contain a compromised one while both keys sit in one `.env`; that boundary stays O4,
  parked.
- **S6 breaks O5 as I stated it.** A key's rights can be read back without an order call, by `GetApiKeyInfo`, which needs
  no permission. A readback is a venue CALL with our key, so it stays Hussain's act (the row's ruling cell: *"reading the
  existing key's permissions at the venue are Hussain's acts"*), but it is a query, not an order, and it is the venue-side
  verification addendum 1654 said was missing.
- **S7 adds what the check does not require:** once a query key exists, the read loops stop sharing the order key's
  nonce sequence, which removes CL-1109's cross-process race between the hourly capture and an order send.
- **S13 bounds the build:** two scopes (query, order), not one key per loop.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 changed

- O5 as stated (prove rights by an order call) is dropped; S6 gives a query-only readback, `GetApiKeyInfo`. It becomes a
  component of the refined option, built but RUN only on Hussain's word, because it is a venue call with his key.
- O3 stays broken on the stores (step 1.2: the read loops would go dark until his act).
- S9 removes a cost worry: the fee tier is the ACCOUNT's (*"volume tier ... remain shared across keys"*), so the fee
  measure reads the same `fee_bps` whichever key signs it. Switching keys moves no cost figure.

### 3.2 The refined options

- **RA (scope + borrow-and-record + rights readback seam).**
  1. `adaptive_apex/credential_scope.py`: two scopes, `kraken.query` (pair `KRAKEN_QUERY_API_KEY` /
     `KRAKEN_QUERY_API_SECRET`, endpoints TradesHistory and TradeVolume) and `kraken.order` (pair `KRAKEN_API_KEY` /
     `KRAKEN_API_SECRET`). `resolve(scope, on=)` returns the scope's own pair (`OWN`); for `kraken.query` with no own pair
     it BORROWS the order pair (`BORROWED`) until `QUERY_SCOPE_ENFORCE_FROM` (None: his date), and from that date
     `REFUSED`; neither pair present is `ABSENT`. A half pair is not a pair. **Once an own pair exists, the order pair is
     never returned for the query scope** — there is no fallback path from OWN.
  2. The three read loops resolve through it; the fill-capture run record and each venue-fee row carry
     `credential: {scope, state, key_name}`, names only (S11). `REFUSED` is recorded as the existing `NO_CREDENTIALS`.
  3. `rights_verdict(permissions, scope)`: the query scope passes only with `query-closed-trades` and `query-funds`
     and with none of `modify-trades`, `close-trades`, `withdraw-funds`, `add-withdraw-address`,
     `update-withdraw-address`, `add-funds`, `earn-funds`; a reader `kraken_key_info` for `GetApiKeyInfo` and a script
     that runs it only when Hussain asks (never from a loop, never from the build).
  4. The order path is untouched: the live adapter and the three probes keep `KRAKEN_API_KEY`; a test pins the allow-list
     of every reader of that name so a fifth reader cannot appear unnoticed.
- **RB (RA without the borrow: refuse from the build).** = O3, broken in step 1.2.
- **RC (RA without the readback seam).** Leaves the key's rights where addendum 1654 left them: *"Not verified from the
  venue side."* Strictly less than RA, at the cost of one reader and one verdict.

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** none; no figure is fitted or selected.
- **Hindsight labels:** none; the scope of each loop is read from the endpoints it calls in code (step 1.1), not from
  outcomes.
- **Small N per cell:** the gate's worlds are enumerated, not sampled; every (key composition x date x loop) cell is run.
- **Uncounted trials:** one design, three arms, all reported.
- **Cost differences:** none (S9: the fee tier is the account's); the gate checks the fee arm still writes a row in every
  world where any pair exists before the enforce date.
- **A settled ruling it re-opens:** none. OS isolation (addendum 1179 note) is not built; CL-1109's `key_turn` is reused
  as is (state keyed by key digest, so the query key gets its own sequence); the enforce date is left None for him; the
  readback is not run.
- **An existing module it duplicates:** `secret_env` stays the one reader (RA calls `secret_env.get`, never parses
  `.env`); `governance/credential_law` already treats the new names as credentials (its `_SECRET_NAME` pattern matches
  any `*_KEY` / `*_SECRET`), so no list there needs a new entry.

### 3.4 The recommendation

**RA, built PROVISIONAL.** Reason: it is the only option that contains a defective read loop the moment Hussain's
query key exists (S1, S2, S4, S5) without silencing fill capture or the fee arm before then (step 1.2), and it makes
every borrow visible in the run record until he names the enforce date. What it does NOT do, carried: it does not
contain a compromised process while both pairs share one `.env` (S14, G-c; O4 parked), and the borrow means
containment is zero until his key exists.

**His acts, kept:** (1) create a query-only key (Query Funds, Query Closed Orders & Trades; nothing else) and add
`KRAKEN_QUERY_API_KEY` / `KRAKEN_QUERY_API_SECRET` to the live `.env`; (2) allow one `GetApiKeyInfo` readback of each
key; (3) the date from which a read loop with no query key is refused (`QUERY_SCOPE_ENFORCE_FROM`).

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1246_credential_scope.py` exists)

### 4.1 The world

Enumerated, in memory, nothing written, no clock (`on` is a parameter). A world is one cell of:
key composition of the `.env` (each of the four names present or absent: 16 compositions, which include every half
pair) x run date (2026-12-25, before an enforce date; 2027-02-01, after one) x enforce setting (None; 2027-01-15) x loop
(fill_capture, venue_fees, major_cost) = 192 worlds. A model venue answers each signed call by the rights of the key
that signed it: the ORDER key carries query, modify and cancel (addendum 1654 after his unticking); a QUERY key carries
`query-funds` and `query-closed-trades` only; `AddOrder` and `CancelOrder` without the right return
`EGeneral:Permission denied` (S5). Each loop makes its real call (TradesHistory, or TradeVolume) and, in a DEFECT twin of
every world, one stray `AddOrder` (the fault a read loop could carry). Credential values are synthetic tokens
`VALUE-<name>`, so a leak can be searched for.

### 4.2 The mechanisms under test (carried in the gate, moved unchanged into the library by the build)

- `resolve(scope, env, on, enforce_from)`: as 3.2 item 1 (OWN / BORROWED / REFUSED / ABSENT; a half pair is absent;
  never the order pair once the own pair is whole).
- `record(resolved)`: `{scope, state, key_name}`, names only.
- `rights_verdict(permissions, scope)`: as 3.2 item 3.

### 4.3 The arms

- **A1 status quo:** every read loop signs with the order pair if whole.
- **A2 RA:** read loops resolve `kraken.query`.
- **A3 RB:** as RA with borrowing disabled (refuse whenever no own pair).
- Plants for the verdict: P-RIGHTS-ORDER (a permission list carrying `modify-trades`), P-RIGHTS-WITHDRAW
  (`withdraw-funds`), P-RIGHTS-CANCEL (`close-trades`) must FAIL the query scope; T-RIGHTS-QUERY (exactly
  `query-funds`, `query-closed-trades`) must PASS; P-RIGHTS-THIN (`query-funds` only) must FAIL (fill capture would be
  refused TradesHistory).

### 4.4 Metrics (per arm, over all 192 worlds and their defect twins)

- **M1 contained:** defect twins whose stray `AddOrder` is ACCEPTED in a world where a whole query pair exists.
- **M2 lost reads:** worlds before any enforce date, with a whole order pair, where the loop makes no real call.
- **M3 unrecorded borrow:** worlds where a read loop signed with the order pair and its record does not say `BORROWED`
  with `key_name` `KRAKEN_API_KEY`.
- **M4 leak:** any record or refusal text carrying a `VALUE-` token.
- **M5 late borrow:** worlds on or after the enforce date where a read loop signed with the order pair.
- **M6 half pair:** worlds with a half query pair where the loop signed with a mixed pair (key of one, secret of the
  other).

### 4.5 Seeds

The worlds are enumerated, so there is no sampling; the gate shuffles world ORDER with fixed seeds 1246 and 20261225 and
one fresh seed passed as `--seed`, chosen when run and printed, to show the result does not depend on evaluation order.

### 4.6 The decision rule (fixed now)

- **ADOPT RA** iff, on all three seeds, A2 reads M1 = 0, M2 = 0, M3 = 0, M4 = 0, M5 = 0, M6 = 0, every rights plant
  FAILS and the twin PASSES.
- **The gate is VACUOUS (DO NOT ADOPT)** unless A1 reads M1 > 0 (the status quo is shown to accept a stray order where a
  query key could have refused it) and A3 reads M2 > 0 (refusing is shown to lose reads).
- Reported, deciding nothing: the count of A2 worlds BORROWED, i.e. how much of the space has zero containment until
  Hussain's key exists.

No time series is read, so no feasibility block is owed.

### 4.7 What is NOT claimed

The model venue is S1-S5 as documented (grade B); whether Kraken enforces exactly that for our key is E, settled only by
his `GetApiKeyInfo` readback and the first query-key run. A compromised process reading `.env` is outside the world
(G-c). The gate proves the resolver's logic, not that every reader in the tree uses it; that is the build's allow-list
test.

## 5. Step 4 results, against the pre-registration at ce61e0358 (gate committed alone at 04a0f2323)

Run 2026-12-25 by `py -3.14 scripts/mc_cl1246_credential_scope.py --seed 77161` (fresh seed 77161, distinct from 1246
and 20261225); output `research/data/R-CL1246/mc_cl1246_seed77161.json`. One trial run with seed 4242 was made on the
uncommitted gate before 04a0f2323 to check it ran; it read the same numbers and is counted here, not hidden.

| Arm | M1 contained | M2 lost reads | M3 unrecorded borrow | M4 leak | M5 late borrow | M6 half pair | borrowed |
|---|---|---|---|---|---|---|---|
| A1 status quo | **12** | 0 | 0 | 0 | 12 | 0 | — |
| A2 RA | 0 | 0 | 0 | 0 | 0 | 0 | 27 |
| A3 refuse | 0 | **27** | 0 | 0 | 0 | 0 | — |

Identical on all three seeds (1246, 20261225, 77161). Rights verdict: P-RIGHTS-ORDER, -WITHDRAW, -CANCEL, -THIN FAIL the
query scope (`carries modify-trades`, `carries withdraw-funds`, `carries close-trades`, `lacks query-closed-trades`);
T-RIGHTS-QUERY PASSES. Not vacuous: A1 accepts the stray order in all 12 worlds where a whole query pair exists, and A3
loses 27 reads before any enforce date. **Verdict by the pre-registered rule: ADOPT RA.**

Reported, deciding nothing: 27 of A2's worlds BORROW (every world with a whole order pair and no whole query pair, before
an enforce date). In those, containment is zero until Hussain's key exists; the record says so in every one (M3 = 0).

**Agreement:** the code leg (step 1: the read loops call only TradesHistory and TradeVolume), the research leg (S1, S2,
S4, S5: both need query rights only, and a key without order rights is refused) and the simulation leg (A2 contains
every stray order once a query pair exists, loses no read, records every borrow) agree that a query scope contains a
DEFECTIVE read loop. They DISAGREE on nothing measured, and all three are silent on a COMPROMISED process (S14, G-c):
that boundary is OS isolation, parked. The model venue is grade B documentation; whether Kraken enforces it for our key
is E until Hussain's readback.

The graded leg the results stand on, grade first (the same sources as step 2's S-rows, read in full there):

| Grade | Source | Bears on |
|---|---|---|
| B | Kraken API reference, get-trade-volume / get-trade-history / add-order / cancel-order (the venue sells API access) | the model venue's rights per endpoint (S1-S4) |
| B | Kraken errors guide, `EGeneral:Permission denied` (same interest) | refusal, not obedience (S5) |
| B | Kraken GetApiKeyInfo reference (same interest) | the readback seam (S6) |
| A | Saltzer and Schroeder 1975, the least-privilege principle and its "warnings" limit | the scope itself, and its bound (S10, S12) |
| A | NIST SP 800-53 AC-6, via a mirror | least privilege for processes (S11) |

### 5.1 What this does to R-CL1246-1

RA is built PROVISIONAL. Hussain's three acts (3.4) wait at the ask; nothing else does.
