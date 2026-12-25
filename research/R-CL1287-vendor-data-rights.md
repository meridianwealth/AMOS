# R-CL1287: EODHD vendor rows sit in tracked files of a repository that was mirrored publicly, and no record names the vendor terms or which tracked files are vendor-derived (F297-VENDOR-DATA-RIGHTS)

Session A5, worktree wt-A5, 2026-12-25. Row CL-1287 (vault `05-build/open-items.md`),
audit R12 challenge of R06 1/3's unlogged F5, dossier CASE T21. One ask, **R-CL1287-1**:
what EODHD's terms allow for the vendor rows the repository carries, and what the
estate does about them. The row marks it **YES** for Hussain: *"whether vendor rows may
sit in a publicly mirrored repository, and what the EODHD terms allow, are Hussain's
calls (with CL-1129's repository-visibility decision); engineering records the terms
once supplied and adds the check"*. Dispatched RULING-HELD from batch B-2026-12-24a.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `data/infra_validation/README.md`: *"Everything
under this directory is placeholder data (Lehman Brothers, J.C. Penney, Apple — the
same three names used for EODHD's sample-pull verification) used to prove the Module 3
data pipeline works end to end"*; the six files under `data/infra_validation/eodhd/`
are rows the EODHD API returned (header `date,open,high,low,close,adjusted_close,volume`).
And the push path, `adaptive_apex/governance/backup.py`: *"G4 no secret pattern ADDED
in the outgoing range"*, whose `SECRET_RULES` hold four secret kinds and the
`private_id` rule (CL-1129), and nothing that knows a file is vendor-licensed.

1. **Our own cached data.** Measured on this tree, section 1.1. The row's count of six
   EODHD files is LOW: `data/backtests/s023/README.md` says *"`isus_daily.csv` — ISUS
   ... daily OHLCV, 2015-01-02 to 2026-08-04, pulled live from EODHD
   (`/api/eod/ISUS.LSE`)"*, and the `artifacts/*_raw.csv` price panels carry
   EODHD-coded tickers (`ISUS.LSE`, `SPUS.US`) and are read through the EODHD-backed
   `market_data` path. The census of 1.1 counts them.
2. **The failing thing's own docstring.** `backup.py`: *"The secret rule is narrow by
   design"*, and of the evidence branch, *"NEVER pushed — it holds strings shaped like
   IBKR account numbers"*. The push path is built to keep some content off the remote;
   licensed content is not one of its kinds. Silence, not an explanation (R4 (b)).
3. **The provenance and its scope.** The six files were written by
   `legacy/one_shot_scripts/eodhd_infra_validation.py` and committed in c104d68b
   (2026-08-05) as pipeline validation. The scope of "placeholder" was *"not wave-1
   backtest input"*; it says nothing about whether the rows may be published, and they
   are real vendor rows, not synthetic placeholders.
4. **Who consumes the value.** No code reads `data/infra_validation/eodhd/*.csv`
   (`git grep infra_validation` in `adaptive_apex/`, `scripts/`, `tests/`: only
   `FIXTURE_DIRS` name the directory, in `governance/live_stores.py`,
   `health/loop_stages.py` and `scripts/mc_cl167_live_stores.py`). The s023 and
   `artifacts/*_raw.csv` files ARE read: by `replay/csv_replay_adapter.py`,
   `scripts/backtest_s023_breadth.py`, `data_vendors/aux_feeds.py`,
   `research/data_gate.py`, `scripts/run_specifications.py` and others (1.1).
5. **The store that records what actually happened.** The push targets are declared in
   `scripts/run_backup.py`: GitLab `meridian-wealth-group/amos.git` and
   `amos-vault.git`. CL-1129's row records the GitHub mirror as public on 2026-12-09
   (GitHub API, audit V-105) and, dated 2026-12-23, *"O1 done (his "yes",
   2026-12-23, via amos-assistant)"*: the mirror made private by Hussain. The GitLab
   project answered an anonymous `git ls-remote` with a credential prompt (the CL-1129
   note, 1.0 step 5). **So the vendor rows were publicly readable from at least
   2026-08-05 (c104d68b) to 2026-12-23, and are not now**, on the record; not
   re-measured here (no API call made from this session).
6. **The ledger.** No ruling on vendor terms (grep of `MILESTONE_LEDGER.md` for EODHD
   within 80 characters of licen/redistribut/terms: none, as the row measured). One
   fact bears on the licence tier: Hussain, 2026-11-16, *"monthly cost we only pay for
   eodhd which is 100 GBP a month"* (dated note under addendum 1254's neighbour,
   ledger line 103306), and `artifacts/eodhd_sample_pull_verification_2026-08-21.md`
   names the plan then: *"EOD Historical Data — All World plan"*. Both are EODHD
   PERSONAL plans on its own pricing page (section 2, S3).
7. **External research.** Section 2.

The routing answered at steps 1 and 5, and the defect claim SURVIVES, narrowed in one
place and widened in another: the publication itself stopped on 2026-12-23 (CL-1129
O1), but EODHD rows sit in more tracked files than the row counted, and still no record
names the vendor terms or which tracked files are vendor-derived, so the next
visibility change, a new mirror or a shared clone republishes them with nothing
noticing.

### 1.1 Measured on this tree (2026-12-25, HEAD ab2a09ec3, read-only)

`research/data/R-CL1287/census_vendor_files.py` read every tracked `.csv`, `.jsonl`,
`.parquet` and `.feather` blob at HEAD with `git show` (what a push publishes, not the
working copy): **2,159 tracked data files; 35 carry 50 or more rows with price columns
(two or more of open/high/low/close/adjusted_close/volume, or a price field beside a
symbol field) or three or more ticker-coded columns.** Output:
`research/data/R-CL1287/census_HEAD_2026-12-25.txt`. The vendor of each was then
attributed BY HAND from the file's README, its producer, or its field values, because
**no record in the estate names the vendor of a tracked file**: that absence is itself
the second half of the row's claim, measured.

| Tracked files | Rows / bytes | Vendor | Basis of the attribution |
|---|---|---|---|
| `data/infra_validation/eodhd/{AAPL,JCP,LEH}_{bars,actions}.csv` (6) | 886 bar rows; 45,288 B of bars | **EODHD** | the directory's README; written by `eodhd_infra_validation.py` |
| `data/backtests/s023/isus_daily.csv`, `isus_daily_from2010.csv` (2) | 6,564 rows; 313,680 B | **EODHD** | `data/backtests/s023/README.md`: *"pulled live from EODHD (`/api/eod/ISUS.LSE`)"* |
| `artifacts/{islamic_etf,gtaa5_basket,named_instruments,extra_instruments,leader,section8_crypto,crypto_group_a}_prices_raw.csv`, `etf_volume_raw.csv`, `asset_class_proxies.csv` (9) | 45,623 rows; 4,018,275 B | **EODHD, inferred** | EODHD-coded tickers in `islamic_etf_prices_raw.csv` (`ISUS.LSE`, `SPUS.US`); `data_vendors/market_data.py`: *"``eodhd`` — equities/ETFs (``TICKER.US`` etc.), crypto composites (``BTC-USD.CC``)"* is the daily route these panels were read through; no file records it |
| `data/BTCUSDT_1d_full.csv`, `data/btc_1m_march.csv` (2) | 3,396 rows | **Binance, inferred** | the `BTCUSDT` symbol form; baseline commit 8e81ea73 (2026-07-28) records no source |
| `legacy/data_root/market_events_2026-04-1{2,3,7}.jsonl` (3) | 51,044 rows; 49.2 MB | **Coinbase** | each row's own `"source": "coinbase"` |
| `adaptive_apex/data/markets/*.jsonl` (8), `legend/data/markets/*.jsonl` (8) | 25,920 rows each | **synthetic, not vendor** | every series starts at 100.0 and carries a `"regime"` label; baseline commit; `legend/` is S7's and is not touched |

Below the census's 50-row floor sit three more EODHD rows files (the `*_actions.csv`
corporate actions) and aggregates computed FROM vendor rows (`sp500_breadth_daily*.csv`
from 503 EODHD tickers, `breadth_series_raw.csv`, `cross_asset_panel.csv`), which carry
no vendor row as such. **So the row's six EODHD files are 17 at the floor (6 + 2 + 9),
about 4.4 MB, and two more vendors (Binance, Coinbase) have tracked rows whose terms no
record names either.**

**How often data files are newly tracked.** `git log --since=2026-10-25 --diff-filter=A`
on those extensions: 92 additions in two months (39 under `tests/`, 37 under `research/`, the
rest under `governance/`, `artifacts/`, `scripts/`, `config/`; `research/data/R-CL1287/added_data_files_since_2026-10-25.txt`). A rule that
asked a person to classify every new data file would stop that many commits or nights.

### 1.2 R-CL1287-1, the options, each broken alone

**O1 — accept: the mirror is private now (CL-1129 O1), so nothing is published.**
*Broken alone:* the rows stay, unattributed and with no terms recorded; the record has
already shown (1.0 step 5) that visibility changes, and the next change, a new mirror or
a clone handed to a reviewer republishes 17 EODHD files with nothing noticing. It also
leaves unanswered whether the personal plan covers this use at all (section 2).

**O2 — remove the vendor rows from the tracked tree (`git rm --cached`, the files kept
untracked locally).** *Broken alone:* the nine `artifacts/` panels are append-only
records (S6) and are READ by standing code (`aux_feeds.py`, `run_specifications.py`,
`data_gate.py`); the s023 files are read by replays. Only the six infra files are unread.
It removes nothing from history: every clone and the remote keep c104d68b. And it makes
the estate's evidence irreproducible from a clone, the cost F24 (evidence not in the
tree) exists to avoid.

**O3 — rewrite history to purge them, then force-push.** Refused three times over, as
in CL-1129's O4: S6, G1's no-force rule, and CL-167's standing rule. **Dropped: it cannot
be made honest.**

**O4 — record the terms and the attribution, and teach the push path.** A tracked record
of each vendor's terms (quoted from the vendor's own page, dated, hashed) and of which
tracked files each vendor's rows sit in; and a backup guard that refuses to push a tree
carrying vendor rows to a destination not declared private, and notices a newly tracked
vendor-rows file the record does not name. *Broken alone:* it decides nothing about
rights: whether the personal plan covers the estate's use is a fact about Hussain's use,
not about the code; it cannot recall the 2026-08-05 to 2026-12-23 public window; a manual
`git push` passes no guard (G4's own limit); and a GitLab-side mirror is configured on
GitLab, not in `run_backup.py`, so "declared private" is a declaration whose truth rests
on the record (CL-1129 O1), not a measurement.

**O5 — upgrade to an EODHD commercial licence.** Money: a kept kind, his alone, and only
needed if his use is not personal (section 2). Not built, not recommended unless his
answer to Q1 of 3.1 says so.

### 1.3 Differential, gap, classification, pre-mortem (drill steps 4 to 7)

**Differential.** (G-a) *the gap is a missing check on the push path*: then a guard
alone would close it. (G-b) *the gap is a missing RECORD* (terms and attribution), and the
push path only lacks it because nothing exists to read. Separating evidence: 1.1's
attribution had to be done by hand from READMEs and field values, for three vendors, and
the census found 11 EODHD files the row did not know of. A guard with no record to read
would key on a shape and recall what the shape catches; the record is what makes the
guard's refusal name a vendor and its terms. **The evidence favours G-b with G-a as its
consumer**, so the build is the record first and the guard reading it.

**Gap (R3).** *Missing:* any record of what each data vendor's terms permit, and of which
tracked files carry each vendor's rows; and any rule on the push path that reads it.
*What the system does today in its absence:* it pushes every tracked file nightly to
whatever `run_backup.py` declares, and anything those remotes mirror onward, with no
knowledge that 17 files carry EODHD rows under a personal licence that forbids
*"redistributing, displaying, or granting access"*; and it published them for four and a
half months while the mirror was public.

**Classification.** Not money, not a venue order, not the universe, not Sharia
compliance, not a §51/§46.3 amendment, no append-only rewrite, no external send, and no
new number in a decision path (the census floor of 50 rows decides only whether a guard
NOTICES a file; it decides no trade, and its basis is stated in 4). **The rights
questions are Hussain's** (whether his use is personal; whether to tell EODHD of the
public window; a commercial licence is money): they are asked, never built. O4 is
engineering and builds PROVISIONAL under the hand.

**Pre-mortem.** Assume O4 failed in a month. (i) It refused the nightly over a fixture
CSV, the CL-727 story (19 refused nights): so a newly noticed file must never REFUSE a
private push, only be recorded, and the gate measures the refusal rate over real
history. (ii) A peer added a vendor panel and nobody read the notice: so the notice
lands in the backup record the watcher already reads, and the suite fails on an
unattributed vendor file, where the committing session sees it. (iii) The terms changed
(EODHD's AMENDMENTS clause) and the record still quoted the old text: so the record
carries the page's sha256 and read date, and says it is a reading, not a contract copy.
(iv) "private" was declared but the mirror was made public again: no code can see that
without a GitHub call; the declaration names its basis and date so a reader can tell
how old it is.
