# R-F23 — the testing engine's live order path: refusals, the record, the picture, the dark, and the peeked gate

*Cluster `F23-TESTING-ENGINE-LOG` (addendum 610), six fault rows: CL-64, CL-67,
CL-68, CL-70, CL-71, CL-73. Written 2026-10-07. Gate:
`scripts/mc_f23_testing_engine.py`. Triangle: `scripts/f23_race_triangle.py`.
Tests: `tests/test_f23_testing_engine.py`.*

Three legs, each a different provenance class: graded external sources (§2),
our own stores and code measured (§3), and simulation through the REAL bot
(§4). Where they disagree, §6 says why.

---

## 0. The cluster's first act — "the testing engine's fault log (to be created)"

The cluster map says the first act is CREATING the log five rows were
"REFERRED TO", because they are "currently filed nowhere and invisible to the
fold". **Measured, that premise is false three ways:** all five rows sit in
the one fault table (vault `05-build/open-items.md`, CL-67..CL-73); all five
are clustered (`tools/fold_clusters.py --cluster F23-TESTING-ENGINE-LOG`); all
five carry a fault class (`adaptive_apex/health/benchmark.py`: CL-67 K12,
CL-68 K00:measured, CL-70 K06, CL-71 K00:venue, CL-73 K00:venue) and are
counted in the unfolded ratchet. They were never invisible.

**What a separate "testing engine fault log" would be is a second register**
— the table's own header says "THIS IS NOT A SECOND REGISTER" and the
2026-09-25 CLAUDE.md pointer resolves the duplicate-register symptom by
declaring "There is one register". So the log is created by DECLARATION, not
by a new file: a dated scope note on the fault table stating it is the
estate's ONE fault log — creation loop, testing engine and live path alike —
which is what it has de facto been since CL-84 (health) and CL-89
(estate-wide) entered it. The "REFERRED TO ... (to be created)" preambles are
answered by each row's dated folded-as note. Reconciled, not ranked: the
vault intended a home for these rows; the code (the clusterer and the
benchmark) already gave them one; the duplication rule decides which.

## 1. Station 1 — every row re-measured on this tree

| Row | The row says | Measured 2026-10-07 |
|---|---|---|
| CL-64 | `trial_registry.data_snapshot_hash` frozen at registration; restatement unmeasured | **MOVED**: no such field in `trial_registry.py`; it lives in `post_test_record.py` and `presence.py`. Of 1,369 post-test rows, 778 carry no hash; the 432-row composite hash (`record_kc4_decomposition.data_hash`) recomputes EXACTLY today and the 140-row basket hash matches its file — those results' bytes have not moved. Restatement is MEASURED in the caches the loop actually reads (§3) |
| CL-67 | any submit exception latches until the next reconcile, which clears it | **WORSE on Kraken**: `reconcile()` could never run there (no `get_open_positions`), so the latch held until RESTART. `_mark_adapter_unhealthy` set nothing on any real adapter (none carried `is_healthy`) |
| CL-67 | retry ≤3 "under the SAME client order id, which the venue dedupes" (449's arm) | **REFUTED by the venue's own documentation** — §2 T1 |
| CL-68 | 22.8% false passes | **Does not transfer** (addendum 496 holds): the gate is a precision criterion. But a re-read precision criterion IS biased — measured in §3 |
| CL-70 | journal in memory; decisions ledger no id, no ts | HOLDS: 12,513 rows keyed `symbol, venue, status, stage, decision, intent, …`; the only live-path writes are that file and `reconcile_ledger` (whose directory `data/live/` has never existed — no live run ever wrote it) |
| CL-71 | Kraken adapter has none of the four methods | HOLDS, and `cancel_orders_for_suspended` marked CANCELLED locally on Kraken every time. A test pinned that defect (§5) |
| CL-73 | no SystemStatus, no dead-man, no clock check | HOLDS (inventory + grep of `adaptive_apex/`, `scripts/`). Nothing is trading live: `config/system.yaml` `live.enabled: false`, `run_live_loop.py` hard-codes `validate_only=True` |
| — | `contracts/order_tagging.py`: Kraken's `cl_ord_id` "can" carry the AMOS1 tag | **FALSE**: Kraken accepts a UUID or "Free format ascii text up to 18 characters"; the tag is longer |
| — | (not on any row) `live_factory` builds Binance | the Binance branch has been UNCONSTRUCTIBLE (abstract `get_ohlc_bars` missing) — recorded, outside this cluster |

## 2. Research, graded — primary sources first, counter-sources read

Kraken pages read as raw markdown from docs.kraken.com; papers text-extracted
with pypdf. **A** = peer-reviewed and replicated, or the venue's / regulator's
own primary text for a claim about that venue's behaviour.

### T1 — refusals and retry (CL-67)

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | Kraken, Errors guide | EService:Deadline elapsed — "Before retrying, check `OpenOrders` — the order may have been placed despite the timeout." | AMBIGUOUS on submit |
| A | Kraken, Errors guide | EGeneral:Internal error / EService:Unavailable — "Retry with exponential backoff" (no statement the order was not placed) | AMBIGUOUS on submit (silence is not absence, R4 b), TRANSIENT on a read |
| A | Kraken, Errors guide | "`EAPI:Invalid nonce` — Do not retry the same nonce … use a counter with a mutex, not the system clock" | `NonceSource` |
| A | Kraken, Spot Client Order Identifiers | "Kraken verifies `cl_ord_id` uniqueness across open orders for each client." | **refutes 449's same-id retry**: a filled market order is closed and NOT deduplicated |
| A | Kraken Open/ClosedOrders | `cl_ord_id`: "Restrict results to given client order id" | lookup before any resend |
| A | Kraken AddOrder `deadline` | "after which the matching engine should reject the new order request … min now() + 2 seconds, max now() + 60 seconds" | the PROOF of absence (`submit_resolution`) |
| A | Google SRE book ch.21 / ch.22 | "per-request retry budget of up to three attempts"; "3 retries … 64 attempts (4^3)" | breaker k = 3; retry at one layer |
| B | AWS Builders' Library (sells cloud) | "Retries are 'selfish.' … retry at a single point in the stack." | shaped: no in-tick resend |
| B | Stripe blog, Leach 2017 (sells payments) | "The call could succeed, but the connection break before the server can tell its client" | the canonical ambiguity |

**Counter-sources, read:** Bronson et al., HotOS 2021 (A) — retrying "results
in work amplification, which can lead to additional failures"; Huang et al.,
OSDI 2022 (A) — "the most common sustaining effect is due to the retry
policy, affecting more than 50% of the studied incidents"; NautilusTrader
#4215 (B/E) — a retry fired although the first order's acceptance had
arrived. **Decided on A:** the bot never resends inside an act; an unknown
order is LOOKED UP, and a refusal waits for the next market event.

### T2 — the peeked precision gate (CL-68)

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | Singham & Schruben, INFORMS J. Computing 2012 | "this rule will lead to a bias in coverage even if all of the assumptions supporting the procedure are true … it is optimal to increase the confidence coefficient used in the stopping rule" | **the fix: `STOP_Z` = 2.576** |
| A | Singham & Schruben, WSC 2009 | "Sequential stopping rules will lead to coverage that is less than desired." | the bias is real for precision rules |
| A | Johari, Pekelis, Walsh, Operations Research 2022 | "Type I error can easily increase fivefold" | applies to SIGNIFICANCE stopping only — why 22.8% does not transfer |
| A | Howard, Ramdas, McAuliffe, Sekhon, Ann. Statist. 2021 | "our bound is about twice as wide as the fixed-sample CLT bound" | the price of the anytime-valid alternative |
| A | Ramdas, Grünwald, Vovk, Shafer, Stat. Sci. 2023 | "there may (or may not) be tradeoffs between safety and power" | the authors state the cost |
| A | Kruschke 2015 §13.3 | "Stopping when precision is achieved produces accurate estimates." | the case FOR the estate's rule — accurate estimate, biased interval |
| A | Lo, FAJ 2002 | Sharpe "overstated by as much as 65 percent because of … serial correlation" | heavy tails / dependence worsen the bias |

**Counter-source:** Wu & Kawai 2025 (preprint, not peer-reviewed — so it
shapes nothing alone): fixed-width rules "undercover in small samples when
variance estimates are unstable", and under heavy tails "coverage plateaus
below the nominal". Chow & Robbins 1965 and Starr 1966: CITED AND NOT QUOTED.

### T3 — the durable record (CL-70)

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | RTS 6 (EU 2017/589) Art. 28 | "immediately after order submission record the details of each submitted order … kept for five years" | every order event, at the moment (BY ANALOGY: spot crypto is not a MiFID instrument) |
| A | RTS 25 Annex Table 2 | "Any other trading activity — 1 millisecond — 1 millisecond or better" | UTC epoch ms timestamps |
| A | Candea & Fox, HotOS 2003 | "only one way to bring it up — by initiating recovery" | restart reads the journal for unanswered intents |
| A | Pillai et al., OSDI 2014 | "If the append is not atomic … the files could contain garbage" | per-row checksum; a torn tail is read, not fatal |
| A | PostgreSQL docs, asynchronous commit | "the most recent transactions may be lost if the database should crash" | fsync the INTENT; group the rest |

**Counter-source:** Overeem, Spoor & Jansen, JSS 2021 (A) — event sourcing's
"event system evolution" challenge: the schema carries a version from row
one. Limit: Pillai studied Linux; NTFS `FlushFileBuffers` was not researched.

### T4 — the picture (CL-71)

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | Kraken BalanceEx | "available balance = balance + credit - credit_used - hold_trade" | `get_account_snapshot` |
| A | Kraken CancelOrder | cancel "by `txid`, `userref` or `cl_ord_id`" | `cancel_order` |
| A | Kraken, Reconnection guide | "the snapshot is authoritative" … "call `QueryOrders` via REST to cross-check … orders that transitioned during the reconnect window" | a snapshot can miss in-flight transitions → K = 2 |
| B | NautilusTrader docs (sells Nautilus Cloud) | skips orders "within the `open_check_threshold_ms` window … to prevent false positives from race conditions" | shaped K and the repair-only-after-agreement rule |
| C | NautilusTrader #3176 (AI-written report, stated in the issue) | "duplicate orders are created on every restart" | leans on nothing; the same rule follows from 447 F3/F4 (A-graded analysis) |

**Counter-source:** Kraken status incident 2026-09-17 (A, operational record):
"some successfully received deposits are not being credited" — the venue's
snapshot can itself be wrong, which is why ONE disagreement never repairs.

### T5 — the dark (CL-73)

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | Kraken CancelAllOrdersAfter | "cancel *all* client orders when the timer expires … every 15 to 30 seconds, providing a timeout of 60 seconds" | `DEADMAN_TIMEOUT_S` = 60 |
| A | same | "all orders will be cancelled when the trading engine comes back from downtime" | **counter-source on our own design**: arm ONLY while an entry rests |
| A | Kraken SystemStatus | maintenance "No new orders or cancellations"; cancel_only "no new orders"; post_only "Only post-only limit orders" | `mode_permits` |
| A | IBKR TWS API | orders persist; "Intelligent Order Resubmission … automatically resubmitted when connectivity is restored" | the per-venue difference the contract must carry (IBKR not built here) |

**Counter-source:** Cryptoast 2021 (C, news) — a Kraken ETH flash crash
chain-triggered venue stop-losses; shapes nothing, recorded for the stop
build (447's OCO, not this cluster).

## 3. Own measurement (leg 2) — derived from data on this tree

* **Restatement (CL-64), derived from data:** `data/cache/*_US_daily.csv`
  against the same symbol's `*_US_ohlcv.csv` `adjusted_close`, fetched on
  different days: **25 of 62 series differ on their shared history — 12
  back-adjusted (max 4.133%, TTE), 13 bar corrections only.** The creation
  loop refreshes `.US` caches daily in continuous mode
  (`scripts/loop_background.py` ~:1395; 427 refetched 2026-10-06) and its
  trials carry no snapshot hash, so a judged trial's bytes are not the bytes
  the next sweep reads. `scripts/f23_race_triangle.py` re-measures it.
* **The triangle (CL-64):** research (5 named on disk + 12 encoded scenarios;
  13 mechanisms NOT ON DISK) × harness (9 events) × estate (lessons, findings,
  code). Nine candidates; three new fault rows (§7); the rest owned or bounded.
* **The peeked precision gate (CL-68), measured:** shortfalls with the true
  95% half-width reaching the limit at n* = 150, read every observation from
  n = 30: at z = 1.96 the certified claim is PREMATURE in 52% (normal), 77%
  (t3), 59% (skew) of worlds and holds 94.7% / 94.2% / 90.9%; at
  z = 2.576, premature 0.0% / 8.0% / 4.8%, holds 99.3% / 98.7% / 97.2%, at a
  median 1.72x / 1.45x / 1.67x n*; the anytime-valid width needs 2.4x / 2.1x
  / 2.4x.

## 4. Simulation (leg 3) — `scripts/mc_f23_testing_engine.py`, through the REAL `LiveBot`

Seeds 20261007 (fixed) and 20260930 (fixed, the race seed of 447); 300 worlds;
exhaustive race schedules to length 6 (132,860 orderings). **Both seeds GREEN —
12 of 12 invariants, 5 of 5 plants ran RED, 5 of 5 twins quiet; two runs on
one seed byte-identical.** Recorded: `artifacts/mc_f23_testing_engine.json`
(seed 20261007). Per seed (20261007 / 20260930):

| arena | measured | estate (addendum) |
|---|---|---|
| faults: stall share of ticks | 3.6% / 3.5% | 58.2% (449) |
| faults: worlds with orphaned venue quantity | 0 / 0 | 1,194 orphaned orders in 300 worlds (449) |
| faults: worlds with double exposure | 0 / 0 — plant retry-same-id: 37 / 53 | — |
| faults: refusals that latched | 0 of 3,068 / 0 of 2,963 | every one (CL-67) |
| races, Kraken venue, K=2: strict double / STUCK / REWOUND / BLOCKED | 0 / 0 / 0 / 0 | DOUBLE_SEND 80, STUCK 33,626, REWOUND 637 (447) |
| dark: unattended fills a world, after the 60 s window | 1.60, 0 / 1.53, 0 — plant no-dead-man: 2.73, 304 / 2.62, 283 | 0.10 a world (452's different model) |
| precision at z=2.576: claim holds (normal, t3, skew) | 0.990, 0.990, 0.977 / 0.990, 0.990, 0.979 | at z=1.96: 0.944, 0.950, 0.912 / 0.943, 0.940, 0.900 |

* **Races.** The harness's directed scenarios: all three lost-submit shapes
  (DOUBLE_SEND, DOUBLE_SEND, DIVERGED in 447) now CLEAN; REWOUND gone
  (forward-only guard). On the Kraken-faithful venue with the production
  cadence's two reconciles: **0 strict double exposure, 0 STUCK, 0 REWOUND,
  0 BLOCKED_FOREVER**. On the harness's own venue (no client-id echo) a lost
  order still RESTING is a foreign order and stays quarantined — fail-closed,
  and the reason Kraken's echoed `cl_ord_id` is load-bearing.
* **Faults** (449's mix as Kraken strings): stall 3.6% against the estate's
  58.2%; 0 orphaned venue quantity against 1,194 orphaned orders; 0 double
  exposure; refusals never latch.
* **Dark:** with the dead-man armed, unattended fills only inside its 60 s
  window; without it, fills after the window too.
* **Journal:** all five questions answered for the lost-submit and the
  crash-mid-decision incidents; the crash recovered with NO second order; a
  torn tail read.

## 5. Break test before adopting

* **449's own remedy failed its venue's documentation** (§2 T1) — the fifth
  station-1 question ("does the row's remedy survive its own measurement")
  answered NO for the third cluster running.
* **The gate's first GREEN hid 638 BLOCKED_FOREVER schedules**: its invariant
  I2 never asked for that class. Found by reading the figures, not the
  verdict. The cause was real (an unknown order was looked up only on a
  tick, and a settle has none; and a venue-cancelled lost order was pushed
  into the lifecycle); both fixed in `live_bot.py`, and I2 now names the
  class.
* **The faults arena first ran the bot with NO CLOCK** — no deadline, so no
  proof of absence — and two worlds ended blocked. Production passes a clock;
  the arena now runs that configuration and says so.
* **Plants, all RED; twins, all quiet:** retry-same-id (double exposure),
  consulted-is-agreed (447 F3 re-planted), no-dead-man, stop-at-95, no-journal.
* **Checks for the seven traps:** reused holdout — none (no strategy is
  scored); hindsight labels — none; small N per cell — the race corpus is
  exhaustive, not sampled; uncounted trials — none created; cost differences
  — none (no cost figure moves); a settled ruling re-opened — T-R3's 95%
  CLAIM is untouched, only its STOPPING coefficient moved (`R-F23-1`,
  self-resolved provisionally); an existing module duplicated — none:
  `order_rejection` is now CALLED, not re-written; `locked_append.pair_lock`
  is reused; `reconcile.py`'s unwired remediation is left for #12/#14 by its
  own note.

## 6. Reconciliation — code, vault, research

* **CL-67:** the vault (449) proposed same-id retry; the research refutes it;
  the code had the classifier and never called it. Reconciled: classify with
  the existing module, never resend, look up by id, and let the venue's
  deadline turn an unknown into a proven absence.
* **CL-68:** the vault's figure (22.8%) answers a question the code's gate
  does not ask (496 said so); the research says the code's actual rule is
  still biased; the measurement sizes it. Reconciled: the cheapest A-graded
  fix, not the most powerful one.
* **CL-71:** the vault designed a WS snapshot-plus-delta core; the code has
  REST polling only and no WS anywhere. Reconciled: REST as authority on the
  existing cadence (Kraken's own guide calls the REST snapshot authoritative),
  the stream left out and STATED as left out.
* **CL-73:** the vault proposed a venue-held stop; the code builds no exit at
  all (447). Reconciled: the stop is 447's OCO build, not this cluster; the
  dead-man rule is written so the stop build inherits it.

**Agreement:** all three legs agree on CL-67 (classify, look up, never
resend), CL-70 (an id-threaded, write-ahead, checksummed event row per order
event), CL-71 (the venue contract, the held gate, K = 2 picture repair) and
CL-73 (mode gate, verified clock, dead-man armed only over an entry). They
DISAGREE on CL-68's size — the vault's 22.8% against a measured 52–77%
premature certification at a different question — and agree on its
direction. CL-64's triangle surfaces three faults no leg alone held.

## 7. Rulings

* **`R-F23-1` (CL-68) — SELF-RESOLVED PROVISIONALLY** under Hussain's
  delegation (addendum 477): the precision gate STOPS at z = 2.576 and
  REPORTS at 95%. Grounds: Singham & Schruben 2012 (A), measured in §3. It
  re-opens no ruled figure — T-R3's 95% and 25%-of-dial and the 30 floor are
  unchanged — and it slows admission by 1.45–1.72x fills, which CL-65's
  pending admission-lag ruling may weigh.
* **CL-71's own ruling cell — whether a quarantined book may be traded out of
  by hand — is Hussain's and is NOT taken.** The quarantine blocks new entries
  and never sends an order; the hand trade is his.
* **Constants chosen a priori, each stated at its definition:**
  `DEADLINE_SECONDS` 10, `GRACE_SECONDS` 2, `ABSENT_CONFIRMATIONS` 3,
  `SKEW_TOLERANCE_S` 1.0, `REFUSAL_HALT_AFTER` 3, `BREAKER_COOLDOWN_TICKS` 3.
  Venue-given: `DEADMAN_TIMEOUT_S` 60. Measured: `K_MISSES` 2 (451),
  `BREAKER_AFTER` 3 (449).
