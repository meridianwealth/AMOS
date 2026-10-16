# R-F72 — the venue fill capture as a standing loop, and coverage as the capture's own watermark

Cluster F72-FILL-CAPTURE-UNSCHEDULED, fault CL-227. Session
adaptive-apex-oneclick-prod-2f, 2026-10-15. Logged from addendum 686's stated
limit (*"The book ladder acts on nothing until a venue's fills are captured
daily"*).

## 0. Pre-registration (fixed before `scripts/mc_f72_fill_capture.py` has run)

**The gap, named (R3).**

- `scripts/capture_venue_telemetry.py` is the only writer of
  `data/forward/fills_unattributed.jsonl` and runs in no standing loop:
  `scripts/daemon_manager.py` `LOOPS` does not name it, no Windows scheduled
  task names it (`schtasks /query`, 0 matches, 2026-10-15), and the store's
  newest `captured_on` is 2026-08-28. Measured 2026-10-15 against the venue
  itself (a read-only `TradesHistory` query, credentials never printed): the
  Kraken account holds **11** fills, newest 2026-09-03; the store holds **7**.
  Four fills are missing from the record because nothing ran.
- `adaptive_apex/testing/venue_book.py` `read_book` derives COVERAGE from the
  fill rows themselves (`cover = max(captured_on over the venue's fills)`).
  So a day on which the capture ran and found NO new fill can never cover
  that day: the reader would stay UNMEASURED on every quiet day even with a
  scheduled capture. The row does not state this; it was found by reading
  the reader. It is the distinction Begoli et al. draw between a watermark
  computed from the data and one published by the source (§3).
- `fetch_kraken_fills` reads ONE page (the newest 50) with no `start` and no
  cursor. A window holding more than one page loses fills silently.
- What the system does today in the absence: both venue books read
  UNMEASURED, `book_tier` returns no multiplier, and the ruled L = 30% limit
  (CL-65 decision 1) sizes nothing (addendum 686 §7).

**What is built.**

1. `adaptive_apex/connectors/fill_capture.py`: `capture_once` (one cycle
   over injected fetchers; per venue a RUN RECORD row — `venue`,
   `captured_on`, `captured_at`, `status` in {OK, UNREACHABLE,
   NO_CREDENTIALS}, `n_read`, `n_held_new`, `n_attributed`, `lookback_days`,
   the error TYPE only) appended to `data/forward/fill_capture_runs.jsonl`;
   `coverage_for(venue, runs, fills)`: the newest OK run's instant is the
   venue's watermark, a failed run never advances it, the fill rows'
   `captured_on` stays a floor; a venue with a bounded lookback (IBKR, 7
   days) whose consecutive OK runs are further apart than the lookback has a
   HOLE, named with its bounds.
2. `fetch_kraken_fills` pages with `with_cursor` / `cursor` until the venue
   returns no cursor, from `start` (the newest executed instant already held,
   less one day of overlap; de-duplication is by `fill_id`).
   `fetch_ibkr_fills` asks for `days=7`, the venue's maximum.
3. `scripts/capture_venue_telemetry.py` gains `--continuous
   --interval-seconds` and writes the run record every cycle; it is
   registered in `scripts/daemon_manager.py` `LOOPS` as `fill_capture`, in
   the `_unmanaged` ghost pattern, at **3600 s** — chosen a priori as the
   CONSUMER's cadence (the tester loop reads the book hourly), to be
   confirmed or refuted by J6.
4. `venue_book.read_book`: coverage from `coverage_for`; a HOLE since the
   grant reads UNMEASURED naming it; `BookReading` gains `covered_at`.

**Rulings this touches.** None owed: the CL-227 row's "Needs ruling" cell is
"no". Three readings are self-resolved, PROVISIONAL, break-tested below, and
go to amos-assistant: **R-F72-1** registration under the daemon manager at the
consumer's cadence (the CL-123 / CL-131 precedent, ruled "adopt it");
**R-F72-2** coverage is the capture's own OK run, never a failed run and never
the data alone; **R-F72-3** a lookback hole reads UNMEASURED for every later
as-of until a recorded backfill act closes it (no such act exists; its
absence is logged as its own fault, not fixed here).

**The gate's legs — fixed now; GREEN only if every leg holds on every seed.**

- **J1, the quiet day.** Worlds with Poisson fill arrival (mean 0.05–2 a day,
  so idle days are common) and an OK capture every cycle. On every day with
  an OK run and zero new fills the twin (run-record coverage) reads MEASURED
  and the plant (fill-derived coverage, the shipped-before rule) reads
  UNMEASURED. Plant RED iff it refuses on any such day.
- **J2, a failed run never advances.** Runs fail UNREACHABLE with probability
  0.2. The plant advances coverage on a failed run. RED iff the plant ever
  reads MEASURED on a day whose fills the store does not hold; the twin never
  does. The understatement of the drawdown on those days is measured and
  reported.
- **J3, paging.** A window with more than 100 fills in one cycle. A one-page
  fetcher (the shipped-before rule) misses fills; the paged fetcher holds
  every one. RED iff the plant misses one.
- **J4, the lookback hole.** A venue with a 7-day lookback goes UNREACHABLE
  for 8–20 consecutive days, then an OK run. The twin reads UNMEASURED
  naming the hole on every later as-of; the plant reads MEASURED with a
  drawdown computed without the hole's fills. RED iff the plant ever reads
  MEASURED after a hole.
- **J5, idempotence and determinism.** Capturing the same stream twice
  changes the held store by nothing; the whole gate run twice has one digest.
- **J6, cadence (recorded, not a plant).** The fraction of days on which the
  book first crosses a ladder rung that the hourly tester read SEES the same
  day, under a 3600 s capture against an 86400 s one. If 86400 s sees as much,
  the a-priori interval is wrong and is changed before the build is declared.
- **Seeds:** fixed 7272 and 7273 (not dates), plus the run day; a fresh seed
  equal to a fixed one is refused.

## 1. Station 1 — measured 2026-10-15/16 at HEAD 5bd426d

| Row claim (CL-227) | Measured | Holds? |
|---|---|---|
| the capture runs in no standing loop | `LOOPS` had no entry; `schtasks /query` 0 matches; no `.py` outside the script and its reader names it | YES |
| newest row 2026-08-28, 7 rows, venues {kraken} | 7 rows, newest `captured_on` 2026-08-28, all kraken | YES |
| IBKR has never been captured | no ibkr row; the gateway at localhost:5000 refused the connection (curl rc 7) | YES |
| `venue_book.py:161-165` refuses a stale capture | at :161-165 before this fold, text *"runs in no standing loop"* | YES |
| **not stated:** coverage is read off the fills | `cover = max(captured_on over the venue's fills)`: a quiet day can never cover itself | NEW |
| **not stated:** one page, no `start` | `fetch_kraken_fills` read the newest 50 and paged nothing | NEW |
| **the venue itself** (read-only TradesHistory, 2026-10-15) | **11 fills**, newest 2026-09-03; `count` 0 under `with_cursor`; no `cursor` key when a page holds all; `cl_ord_id` on none (all HELD) | 4 fills were never captured |

Absence claims confirmed with the search's scope stated: `tools/capability_inventory.py` with `--check` on "fill capture", "capture_run" (no module), "watermark" (one unrelated: `scripts/watch_events.py`), "fills_unattributed" (the reader and `scripts/receipt_events.py`); grep of `adaptive_apex/`, `scripts/`, `tools/` for the script's name.

## 2. Rulings — station 4

- No open tickets (`tools/rulings_tickets.py`, 2026-10-15). The row's "Needs ruling" cell is **no**.
- The precedent searched for in the ledger: CL-123's registration of the regime loops under the daemon manager was marked provisional ("whether it belongs under the daemon manager is the runtime owner's") and Hussain ruled **"adopt it"** on CL-131 (addendum 633). R-F72-1 stands on the same footing.
- Three self-resolved PROVISIONAL readings, each break-tested in §6 and sent to amos-assistant: **R-F72-1** the capture is a standing loop under the daemon manager at the consumer's cadence (3600 s); **R-F72-2** coverage is the newest OK run record, a failed run advances nothing, the fill rows' `captured_on` is a floor; **R-F72-3** a bounded-lookback venue whose OK runs are further apart than its reach — or whose FIRST OK run comes later than the grant plus its reach — has a HOLE the book refuses by name for every later as-of.
- RAISED, not self-resolved (the hand-off carries it): **what act CLOSES a hole** on IBKR (CL-280). Nothing is built for it; see §7.

## 3. Research — graded

| Grade | Source | What it says (quoted from source unless marked) | How it shaped the build |
|---|---|---|---|
| A | Akidau, Begoli, Chernyak, Hueske, Knight, Knowles, Mills, Sotolongo, *Watermarks in Stream Processing Systems*, PVLDB 14(12) 3135–3147, 2021 (peer-reviewed; the 2015 model it formalises won VLDB's 2026 Test of Time award) | *"A watermark represents the temporal completeness of an out-of-order data stream"*; conformance: *"for all i, w(p(i)) < e(i). A conformant watermark must bound event times from below"*; **the idle source**: a Flink *"source node without watermark progress can affect the progress of the whole program ... source nodes can declare themselves as idle"*, while *"Cloud Dataflow watermark updates continue even in the absence of data, and a source node that currently has no data to deliver will publish a watermark which continues to track current system time"*; and: *"it's possible to compute a conformant watermark as the min of the largest timestamp thus far encountered in each partition"* ONLY where the producer guarantees order | The RUN RECORD is the published watermark: the venue's own query at instant t is conformant for everything the venue holds at t. Coverage read off the fills is the data-derived watermark, which stalls when the source is quiet (J1). |
| A | Akidau et al., *The Dataflow Model*, PVLDB 8(12) 1792–1803, 2015 — **the source arguing the other way** | *"We as a field must stop trying to groom unbounded datasets into finite pools of information that eventually become complete, and instead live and breathe under the assumption that we will never know if or when we have seen all of our data"*; watermarks *"are sometimes too fast, meaning there may be late data that arrives behind the watermark ... They are sometimes too slow ... the baseline level of skew may still be multiple minutes or more"* | The reading never claims the day is complete: it carries `covered_at` and is re-read every cycle; the ladder acts on a bounded staleness (one cycle, J6b), which is Akidau's "too slow" accepted knowingly rather than a completeness claim. |
| B | Kraken, *Get Trades History* API reference (the venue's own documentation; the venue sells the service) | `ofs` *"Deprecated, use with_cursor and cursor instead"*; `limit` *"Number of trades returned per page (1–100). Values above 100 get clamped to 100"*; `start` *"Starting unix timestamp or trade tx ID of results (exclusive)"*; `count` *"0 is returned when without_count or with_cursor is true"*; `cursor.next` *"Pass as cursor in the next request to fetch the following page"*. **Measured against the account 2026-10-15:** `count` 0, no `cursor` key when one page holds all 11 — the reference held. | Paging by cursor from `start` = newest held instant less one day, de-duplicated by fill id (J3). |
| B | Kraken, *REST rate limits* (venue documentation) | *"Ledger/trade history calls increase the counter by 2"*; Starter max 15 decaying 0.33/s, Intermediate 20 at 0.5/s, Pro 20 at 1/s; *"EAPI:Rate limit exceeded"* | An hourly cycle of a page or two is far inside every tier; the loop never retries into a refusal. |
| B | IBKR Web API reference for /iserver/account/trades, **CITED AND NOT QUOTED from IBKR** (every IBKR docs URL returned HTTP 403 to this session); quoted from ibind's transcription (open-source client, Voyz/ibind, order_mixin.py) | *"Returns a list of trades for the currently selected account for current day and six previous days"*; `days` *"Specify the number of days to receive executions for, up to a maximum of 7 days."* *"If unspecified, only the current day is returned."* | `fetch_ibkr_fills` asks for `days=7`; the 7-day reach is the HOLE rule's bound (J4). Its wording is a transcription, so the bound is also a constant (`LOOKBACK_DAYS`) a later reading of IBKR's own page can correct. |
| A | Gray, *Why Do Computers Stop and What Can Be Done About It?*, Tandem TR 85.7, 1985 — CITED AND NOT QUOTED here; quoted in `scripts/daemon_manager.py`'s CL-123 entry | retry cures the great majority of software faults | Registration under the manager (restart, not only alarm) rather than a scheduled task. |
| E | **Pre-registered**: J6, the capture cadence against the consumer's hourly read | §0 fixed the statistic ("seen the same day") before the run | **Refuted as a statistic** (§6); replaced post-hoc by J6b, marked so in the gate and here. |

**Reconciled — code, vault, research.** The code ran no capture and inferred coverage from data; the vault (CL-227, addendum 686 §7) asked for a capture *"daily"*; the research says the source must publish its own watermark and that a reader must not wait for completeness. They disagreed on two points. (1) *What covers a day*: the vault and the code both assumed the fills do; the research says the run does. The code is changed. (2) *Cadence*: "daily" was the vault's word for "at all"; the consumer reads hourly, and J6b shows a daily capture leaves the hourly reader UNMEASURED on 24 of 24 reads of each day, so the consumer's cadence is adopted and the vault row's word is read as intent, not specification. Nothing re-opens a settled ruling: L, the rungs and the banded ladder are untouched; no holdout is reused; the gate's worlds are planted, not fitted; no module is duplicated (the inventory found none).

## 4. What was built

| file | what |
|---|---|
| `adaptive_apex/connectors/fill_capture.py` | NEW. `CaptureRun` / `append_run` (one row per venue per cycle: status OK / UNREACHABLE / NO_CREDENTIALS, counts, `lookback_days`, `window_start`, the error TYPE only); `coverage_for` (the newest OK run is the watermark; a failed run advances nothing; the fills' `captured_on` is a floor; holes for a bounded venue, including the open-start hole before its first run's reach); `kraken_start`; `capture_once` (one cycle over injected fetchers, idempotent by (venue, fill_id)) |
| `adaptive_apex/connectors/venue_telemetry.py` | `fetch_kraken_fills` pages by cursor (`KRAKEN_PAGE` 100, `KRAKEN_MAX_PAGES` 200 refuses an endless cursor) from `start`; `post` injectable. `fetch_ibkr_fills` with `days=7` through the provider's `fills_recent` |
| `adaptive_apex/connectors/ibkr_state_provider.py` | `fills_recent` passes `days` as the query parameter; `_fills_recent` unchanged in behaviour |
| `scripts/capture_venue_telemetry.py` | the standing loop (`--continuous`, `--interval-seconds`), `one_cycle` with injectable fetchers, the run record every cycle, credentials through `secret_env`, no value ever printed |
| `scripts/daemon_manager.py` | `LOOPS` gains `fill_capture` (3600 s, `LAUNCH_DATE`); the script joins the `_unmanaged` ghost pattern |
| `adaptive_apex/testing/venue_book.py` | `read_book` takes `runs`: coverage from `coverage_for`; the HOLE refusal; `BookReading` gains `covered_at` and `coverage_source`; the docstring's refusal list |
| `.gitignore` | the run record, the loop log and the pid file leave git (class E / L / R) |
| `tests/test_f02_wiring.py` | ONE test edited by function identity: `test_the_live_venue_book_is_unmeasured_while_the_capture_is_stale` asserted the defect state itself and would have gone red the hour the loop first ran; it now pins consistency with the live coverage. 27 collected before and after |
| `tests/test_f72_fill_capture.py` | 23 tests |
| `scripts/mc_f72_fill_capture.py` | legs J1–J6 and J6b; 4 plants; seeds 7272, 7273 and the run day; record under the f72 folder in `artifacts/` |
| `CLAUDE.md` | one dated pointer |

## 5. What it does that its check does not require (R3)

- It names per venue per cycle WHY nothing was read: no credentials is not the same fact as unreachable, and the error type travels without its message (a venue's message can echo a request).
- It records `window_start`, so a reader can tell what the venue was asked from.
- It distinguishes a store written before run records (floor) from one covered by a run, on the reading itself (`coverage_source`).
- It refuses the open-start hole: a bounded venue's FIRST run after the grant plus its reach cannot vouch for the account before it (planted by no gate leg; pinned by a test).
- It refuses an endless cursor rather than reading forever.

## 6. Measured and simulated

**Gate:** `scripts/mc_f72_fill_capture.py` GREEN — 16 of 16 twins, 4 of 4 plants RED over **15,734** plant opportunities; three separate process runs (two scratch, one record) returned one digest, e6a2e8dbd7ef2207. Worlds: 40 per seed, 120 days from the grant, Poisson pairs at 0.05–2 a day, returns N(−0.15%, 3%) on GBP 4,000 pairs (a priori, stated in the gate), the real `limits_for` and the real reader.

| Leg | Twin | Plant | Measured |
|---|---|---|---|
| J1 quiet day | MEASURED on 5,847 of 5,847 quiet days | fills-only coverage UNMEASURED on 5,847 of 5,847 | the reader before this fold could not cover a quiet day, ever |
| J2 failed run | never MEASURED with fills missing (0 of 1,814) | counting a failed run as cover: MEASURED on 1,814 of 1,814 | the plant's drawdown differs from the truth at its claimed instant by up to 6.8 pp; 24–29% of its readings are more than 1 pp below the truth (sign: truth minus plant; the mean is near zero because missed fills gain as often as they lose) |
| J3 paging | 250 of 250 held | the one-page read holds 50 of 250 | 3 of 3 seeds |
| J4 lookback hole | names the HOLE on 8,070 of 8,070 later as-ofs | lookback ignored: MEASURED on 8,070 of 8,070, drawdown wrong by a mean 1.6–1.9 pp, max 16.3 pp | |
| J5 | second capture holds 0 new of 40; store unchanged; 2 run records; the gate reproduces itself on a re-run of its first seed | | |

**J6, the pre-registered cadence statistic, is REFUTED as a statistic.** "Seen the same day" read hourly 0.925–1.0 against daily 0.97–1.0 — a 23:30 daily capture "sees" nearly every crossing the same calendar day, which says nothing about when the consumer sees it. The latency recorded beside it: **0.48–0.52 h hourly against 10.1–11.1 h daily.** **J6b (post-hoc, marked in the gate):** the share of the tester's hourly reads that find the book MEASURED under the reader's own day-coverage rule — **hourly 0.958 (23 of 24 reads), daily 0.000**, because a day is covered only once a run has happened on it. By §0's own sentence the pre-registered criterion would have said the a-priori interval was wrong; it is the criterion that was wrong, and this note says so rather than quietly reading J6b as if it had been pre-registered. The interval stays 3600 s on J6b and the latency.

**Live.** The loop was started by the elevated `ensure` from the working tree at 2026-10-15T16:01Z, before this fold committed (the CL-244 behaviour, known), and has run hourly since: Kraken OK every cycle (first cycle 6 read from the store's newest instant less a day, 4 newly held — the store now holds the venue's 11), IBKR UNREACHABLE every cycle (ConnectionError, the gateway is not logged in). `read_book` for kraken on 2026-10-16 reads **MEASURED**, drawdown 0.0, 0 fills since the grant, `coverage_source` run; for ibkr it reads UNMEASURED, *"no run on record"*. **Re-score (R3):** the live T2 status (hourly, on this code) deploys only ibkr, so its book block is unchanged — UNMEASURED with the new reason — and **0 of 15 states moved**. The build does not move T2's verdict today, and the finding is stated: the ladder's live effect waits on the IBKR gateway login, and when that login comes later than 2026-10-16 it opens the hole CL-280 names.

## 7. Leftovers

- `CL-280` — a hole on a bounded venue has no backfill act; the first IBKR login after 2026-10-16 opens one from the grant. Logged through the door to its own cluster F80-CAPTURE-HOLE-BACKFILL, OPEN, engineering; **the act that closes a hole is raised for Hussain** in the hand-off (options: IBKR's longer-window transaction history; a recorded statement import with its provenance; an attested empty window recorded as a dated act).
- `LIMIT — by ruling:` the IBKR arm records UNREACHABLE until the gateway login Hussain deferred to the end of the order (2026-09-23).
- `LIMIT — by design:` the capture and the tester are separate loops and not phase-locked; a reading is up to one cycle stale within the day and carries `covered_at` so a reader can see by how much.
- `LIMIT — measured:` J6's pre-registered statistic was refuted; J6b is post-hoc (§6).
- `LIMIT — by design:` the gate's worlds are GBP-quoted, so the reader's fx refusal is not exercised here (it is, by `tests/test_f02_wiring.py`).
- `FIXED — in this fold:` a peer's after-suite found `tests/test_import_closure.py` RED for the new loop: the oracle imports a loop as `scripts.<name>`, loading `scripts/__init__.py`, and this was the first loop importing nothing from that package, so the static walker never listed the init. Fixed in the walker (`adaptive_apex/governance/import_closure.py`: an entry's own package init is in its closure, an over-approximation), pinned by a test; the check is unchanged.
- `LIMIT — measured:` the loop first ran from the WORKING TREE under the elevated `ensure`, eighteen hours before the commit (CL-244, already logged). Every store row it wrote is on this fold's code; none is from an older copy.

**Agreement:** the three legs agree — the graded sources (A: the run is the watermark, the data-derived one stalls; A, against: never claim completeness), the measured estate (11 venue fills against 7 held; a quiet day could never cover itself; one page of 50) and the simulation (the fills-only plant fails every quiet day; the failed-run plant reads MEASURED with fills missing; the lookback plant mis-states the drawdown by up to 16 pp) point to the same mechanism. They disagree on one point and the disagreement is recorded: the pre-registered cadence statistic said daily and hourly see alike; the consumer-side measurement (J6b) and the latency say otherwise, and the note keeps both rather than the convenient one.
