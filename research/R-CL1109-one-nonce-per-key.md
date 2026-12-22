# R-CL1109 — one nonce sequence per Kraken API key, across processes (F28 / CL-1109)

Session A9, worktree wt-A9, 2026-12-22. Hand: F28-LIVE-PATH-RESIDUE (batch B-2026-12-21,
Hussain "okay approved"). Row: `Needs a ruling: no`, owner eng. Researched and built at HEAD
62616e1b after the 2026-12-22 sync (claim taken at 9f44ff04; no surface file moved between).
`scripts/fix_loop.py take CL-1109` REFUSED ("not a live row in the queue; only the checker opens
rows"), so the diagnosis and contract are carried in this note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/connectors/venue_telemetry.py`
`fetch_kraken_fills`: `n = (nonce + page) if nonce is not None else int(time.time() * 1000) + page`;
`adaptive_apex/execution/venue_fee_measure.py` `kraken_trade_volume`:
`"nonce": str(nonce if nonce is not None else int(time.time() * 1000))`;
`adaptive_apex/execution/venue_errors.py` `NonceSource.next`:
`self._last = max(self._last + 1, int(self._clock() * 1000))`, whose docstring says *"Strictly
increasing nonces, one per process, under a lock."* All three sign with `KRAKEN_API_KEY`.

**The step that answered: step 2, the failing thing's own docstring.** `NonceSource` scopes
itself to ONE process ("one per process"), and quotes Kraken's mutex advice for *threads*. Its
scope does not cover the two other signers, which live in other processes (the hourly capture,
the fee measure). Clause (c) does not arise: no measurement is claimed for the cross-process
case. Step 5 (the store): `data/forward/fill_capture_runs.jsonl` in the live tree, read
2026-12-22: 3,224 rows, 1,612 naming kraken, **0** naming a nonce. Latent, as the row says.

## 2. Differential

* **G1 — per-process nonces, no cross-process order (the row's reading).** Explains how a
  counter ahead of the clock in the adapter undercuts a later clock-read nonce in the capture.
  **Chosen.**
* **G2 — the clock alone is too coarse (two calls in one millisecond).** True inside one
  process for the two clock-read sites, but it is a subset of G1: a per-key sequence fixes both.
* **G3 — the defect is the shared KEY, not the nonce (Kraken's own first remedy: one key per
  bot).** Real and stronger, but an operator act on the account (new keys, permissions), not
  code. Recorded as the alternative and left to the operator; the code fix does not foreclose it
  (a second key gets its own sequence automatically, by digest).
* What separates them: G1 predicts a refusal only when two processes interleave on one key;
  G3's remedy removes the interleaving; G2 predicts refusals inside one process, which the
  adapter's counter already prevents. Evidence: Kraken (B) names *"requests arriving out of
  order due to API keys being shared across processes"* as the failure.

## 3. Gap (R3)

**Missing:** a nonce sequence owned by the API KEY rather than by a process, and an ordering of
SENDS across processes. **Today:** each process issues its own nonces; whichever process's
request arrives behind a higher nonce for the key is refused `EAPI:Invalid nonce`, an order send
included, and repeated invalid nonces can draw a temporary ban (Kraken, B).

**What the mechanism does that the check does not require:** (1) the turn is held across
sign-AND-send, so arrival order equals issue order, which unique increasing nonces alone would
not give; (2) the state is keyed by a digest of the key, never the key (S11), so two keys get
two sequences and do not queue behind each other; (3) the last nonce is written whole BEFORE
the send, so a crash mid-send never re-issues it; (4) a turn not had in time raises before
signing, and the adapter reports it as `KEYTURN:Busy`, TRANSIENT, `order_may_exist` False — a
certain not-placed, never the latch-and-look of an unclassified error; (5) the state lives per
machine user (`~/.amos/key_turn`), not per code tree, because a release, the main tree and a
worktree all sign with the same key.

## 4. Classification

Transport only. No order is created, changed or suppressed; no money figure, universe, or
compliance rule; nothing under §51/§46.3; no append-only rewrite; no external send beyond the
venue calls that already exist. **One new number**, `ACQUIRE_TIMEOUT_S = 30.0`, chosen a priori
(above the longest per-request transport timeout of the three callers, 20 s; below the hour
between captures). It bounds how long a call WAITS for the key; it is not a decision input. Not
parked.

## 5. Pre-mortem

* *A hung holder starves an order send.* Bounded: the holder's own transport timeout (≤ 20 s)
  ends its turn; the waiter gives up at 30 s as a certain not-placed (TRANSIENT).
* *The state directory is unwritable or on a synced folder.* `durable_replace.write_text`
  raises before the send; nothing is sent. The error reaches the bot unclassified (latch and
  look), the estate's prior behaviour. Stated, not hidden.
* *A process that does not take the turn* (a REPL, a third-party tool on the same key) can
  still undercut. Not coverable in code; Kraken's separate-keys remedy (G3) is the operator's.
* *Tests write the machine's real turn directory.* Measured during this build: the adapter
  tests wrote `kraken-8254c329a92850f6.*` (the digest of the test key "k") into
  `~/.amos/key_turn`. Fixed: under pytest with no override, the default is a per-process temp
  directory; the stray files were removed by hand.

## 6. Research, graded

Read through a research leg (agent), 2026-12-22. Kraken sells exchange services. **Read depth
(addendum 1833's rule, a source counts only on its full text):** each row below is a short web
page or issue thread read WHOLE as primary text through a fetch tool that returns extracted
text; no row rests on an abstract or a search summary. The leg flagged that some quotes came
back as sentence fragments, so the wording is as extracted. Nothing searched for and not
fetched (a ccxt or python-kraken-sdk source; a "~20 minutes" ban figure seen only in a search
summary) is used: both NOT USED.

*Dated note, 2026-12-22 (addendum 1833's rule and FIX_DRILL 33009f51, amos-assistant's word to
A9):* the leg's fetch summarises, so every row was re-read IN FULL by this session from the raw
file (curl, HTML stripped; GitHub threads through the issues API), and each quote in the table
was found verbatim in that text. Raw bytes, sha256 prefix: auth guide (both URLs)
`a4d2a488eee1` / `82031fee9b42` (the .md); errors guide `0f480730e1a5`; support 360001148063
`6b41327e6435`; support 360001148023 `dfb1a4589ed2`; krakenex #21 comments `e19c0ab89361`;
krakenex #75 comments `e712290f9670`. The full read adds one sentence the table relies on, from
360001148063: *"Each API key has its own separate nonce value, so the order in which API
requests arrive would no longer be an issue"*: the venue itself names ARRIVAL order as the
failure. All are open pages; none is copyrighted text kept or committed.

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, Spot REST authentication guide, docs.kraken.com/api/docs/guides/spot-rest-auth/ | "an always increasing, unsigned 64-bit integer for each request that is made with a particular API key"; "Problems can arise from requests arriving out of order due to API keys being shared across processes"; "There is no way to reset the nonce for an API key to a lower value"; "Too many requests with invalid nonces ... can result in temporary bans" | per key; ARRIVAL order; the turn across the send |
| B | Kraken, errors guide, docs.kraken.com/exchange/guides/general/errors | "The nonce submitted is less than or equal to the last accepted nonce for this API key."; "If multiple threads share the same API key, use a counter with a mutex, not the system clock." | strictly greater than last ACCEPTED; mutex advice scoped to threads |
| B | Kraken support 360001148063, "Why am I getting invalid nonce errors?" | "Create multiple API keys"; "Each API key has its own separate nonce value"; the nonce window "should only be used to overcome networking issues" | G3, the operator's stronger remedy |
| B | Kraken support 360001148023, "What is a nonce window?" | "should be kept at its default value of 0 (zero)" | no tolerance assumed |
| C | ARGUES THE OTHER WAY: python3-krakenex issue #21 (2017) | a user found a wide nonce window (15000) "seemed to work"; the maintainer: "use a separate key for every connection, or write some 'dispatcher'" | a window instead of ordering; and the dispatcher this build is |
| C | python3-krakenex issue #75 (2017-18) | a user changed the window: "it does not make a difference for me" | contradicts #21: the window is not a fix |

Decided on B (no A exists for a venue's own rule; the venue's own text is the best evidence of
its own behaviour); C shaped nothing but the alternative. **E, worth pre-registering:** a
window-0 key against a window>0 key under deliberate out-of-order arrival; not run (it needs a
second key on the live account, an operator act).

## 7. Reconciliation

Code: three signers, one per-process counter, two clock reads. Vault: CL-1109's row (audit
V-106) and nothing ruled against it. Research: per-key, arrival order, separate keys preferred.
Code and research disagreed because `NonceSource` took Kraken's THREAD advice as the whole rule
(a scope error, not a stale document); the row and the research agree. Reconciled picture: a
per-key, cross-process turn held across the send, with separate keys left as the operator's
stronger option.

## 8. Own measurement

Measured on this tree and the live store, 2026-12-22 (derived from data):
`fill_capture_runs.jsonl` 0 nonce errors in 1,612 kraken rows (latent). Two-process run in
`tests/test_cl1109_key_turn.py`: 120 nonces from two processes, one clock 60 s ahead — all
unique and rising in send order; two slow (0.3 s) senders never overlap inside one turn.

## 9. Contract (drill step 11; `fix_loop.py contract` refuses non-live rows)

* WILL go quiet: no `EAPI:Invalid nonce` in any Kraken capture, fee-measure or adapter record
  from a process that takes the turn; by 2026-12-29 (one week of hourly captures on the release
  that carries this).
* Must NOT move: every adapter, capture and fee-measure test (747 focused, all green); the
  classification of every existing Kraken code; the injected-nonce paths the tests use.

## 10. Simulation leg

**Simulation leg (planted run):** `tests/test_cl1109_key_turn.py`, 9 tests. Plants: each signer
issued with the key's state far ahead of the clock never undercuts it (capture, fee measure,
adapter); two processes, one clock ahead, issue unique rising nonces in send order; the turn is
held across the send; a refused turn is TRANSIENT and sends nothing. Twins: an injected nonce
is used as given and writes no state; the key never appears on disk; two keys, two sequences.
On HEAD 62616e1b's code: the 4 wiring plants RED; the two-process plants ran green there only
because the new module was overlaid (on HEAD itself they cannot import);
`research/data/R-CL1109/plants_on_head_62616e1b.txt`. No figure, threshold or policy moves, so
no `scripts/mc_` gate is owed.

## 11. Break-test (drill step 14)

No holdout, label, trial or N per cell: nothing fitted. Cost differences: none (one lock and
one small file write per private call, milliseconds against a network round trip). **A settled
ruling it re-opens:** none found (R-CL809-1/3 rule the exit planners, untouched). **An existing
module it duplicates:** `NonceSource` (per process) is kept as is and no longer issues the
adapter's nonces; `account_lock` locks the ACCOUNT for one runner and cannot order the capture
and the fee measure, which are not runners; `locked_append` locks appends. The primitive is
shared (`msvcrt.locking` / `fcntl.flock`); the mechanism is new.

**Agreement:** code (scope error in `NonceSource`), vault (the row) and research (per key,
arrival order) agree on the gap. They DISAGREE on the remedy's owner: the venue's first remedy
is separate keys, an operator act; the code fix makes one shared key safe for every process
that takes the turn and leaves separate keys open.

## 12. Proof (drill step 18)

Focused (every test file naming the four changed modules or the new one), before the
pytest-default change: 747 collected, 747 passed. Closure set, `tools/suite_time.py select
--paths <the five changed files> --run -n 4`, on the build bytes: **18,768 collected; 18,721
passed, 5 failed, 4 errors, 29 skipped, 9 xfailed** (1 h 46 min). Each red re-run in isolation:
* `test_cl636_the_nightly_reading_protects_then_reads` and
  `test_p2_twin_an_unregistered_cluster_shaped_value_still_refuses` PASS alone (order or load,
  not this build).
* `test_cl832...survival_leg...`, `test_cl1481...twin_t1...` and the 4 errors: ENV, `git`
  "Permission denied" writing objects in a pytest temp repo (the estate's known ENV class).
* `test_cl1382...p2_every_hc_question...has_an_h35_class`: **OWN, from my F193 build 4fef6345**
  (`HC.creation.f08_2_reopen` added with no H35 class; F193's focused set did not include this
  test, the step skipped being step 18's closure set). Fixed in this commit:
  `receipt_findings.HC_CAPABILITY_CLASSES` gains the entry (G11, escalate). Its other name,
  `command_headroom.py: HC.command.headroom`, is A6's (PEER, already named in addendum 1828).
None of the reds touches a file this build changed.
