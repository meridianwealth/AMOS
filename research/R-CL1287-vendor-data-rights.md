# R-CL1287: EODHD vendor rows sit in tracked files of a repository that was mirrored publicly, and no record names the vendor terms or which tracked files are vendor-derived (F297-VENDOR-DATA-RIGHTS)

Session A5, worktree wt-A5, 2026-12-25. Row CL-1287 (vault `05-build/open-items.md`),
audit R12 challenge of R06 1/3's unlogged F5, dossier CASE T21. One ask, **R-CL1287-1**:
what EODHD's terms allow for the vendor rows the repository carries, and what the
estate does about them. The row marks it **YES** for Hussain: *"whether vendor rows may
sit in a publicly mirrored repository, and what the EODHD terms allow, are Hussain's
calls (with CL-1129's repository-visibility decision); engineering records the terms
once supplied and adds the check"*. Dispatched RULING-HELD from batch B-2026-12-24a.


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

## 2. Step 2 — the sources at each break, graded, and the stores re-read

Grades on addendum 411's scale. **Every source below was read in full by this session**:
fetched over https on 2026-12-25, its HTML stripped to text by a script, and the text
saved under `research/data/R-CL1287/sources/` with sha256 digests in `SHA256SUMS.txt`
(the T&C page has no "last updated" date; its footer reads *"© Unicorn Data Services,
2017-2026"*). A research leg read the same pages first and returned only fragments
of at most 125 characters; none of its fragments is leaned on here, and each quote
below was re-read in the saved full text.

| Grade | Source | Seller's interest | Leaned on for |
|---|---|---|---|
| B | S1 EODHD, *Terms and Conditions*, https://eodhd.com/financial-apis/terms-conditions/ (`eodhd_terms_conditions_2026-12-25.txt`, sha256 548452f2…) | EODHD (Unicorn Data Services, Lyon) sells the data and its commercial licences, from £499 a month: it gains from reading the personal tier narrowly | what the personal tier permits and forbids (O1, O4); silence on keeping data after cancellation |
| B | S2 EODHD, *Commercial vs Personal license use*, https://eodhd.com/financial-apis/commercial-vs-personal-license-use (`eodhd_commercial_vs_personal_2026-12-25.txt`) | the same seller | who is a professional user (Q1 of 3.1) |
| B | S3 EODHD, *Pricing* and *Commercial pricing*, https://eodhd.com/pricing and https://eodhd.com/commercial-pricing (`eodhd_pricing_…`, `eodhd_commercial_pricing_…`) | the same seller | the plan Hussain pays for is a personal plan; even the commercial internal-use plan forbids outside display (O5) |
| A | S4 *Feist Publications v. Rural Telephone Service*, 499 U.S. 340 (1991), Cornell LII text, https://www.law.cornell.edu/supremecourt/text/499/340 (`feist_499us340_cornell.txt`) | none (US Supreme Court opinion; the closest fit on the scale: binding law, not peer review) | the source that argues the other way: raw price facts carry no US copyright |
| A | S5 *The Copyright and Rights in Databases Regulations 1997* (SI 1997/3032), regs 13, 16 and 20, https://www.legislation.gov.uk/uksi/1997/3032/regulation/13 , /regulation/16 and /regulation/20 (`uksi_1997_3032_reg13/16/20.txt`) | none (UK statute, revised text) | the limit on S4: a database right needs no copyright |
| NOT USED | EU Directive 96/9/EC, EUR-Lex | — | UNFETCHABLE (three URLs returned an empty body to the research leg); S5 implements it for the UK and is used instead |
| NOT USED | Tiingo terms (a second vendor, for contrast) | — | UNFETCHABLE (HTTP 404) |

**S1, the personal tier, verbatim** (section *PERSONAL AND COMMERCIAL USE OF
INFORMATION*): *"A Non-Professional User is an individual who views or uses EOD
Historical Data Information solely in a personal capacity for their own personal
investment activities. Non-Professional Users do not act as principals, officers,
partners, employees, contractors, or agents of any business, nor do they use the
Information on behalf of any other individual or business."* Then: *"Non-Professional
Users are permitted to store, manipulate, and analyze the data for private,
non-commercial purposes. However, they are prohibited from: Sharing access to their
account with others, including within groups. Selling, reselling, retransmitting,
redistributing, displaying, or granting access to the Information or Services, whether
in its original or repackaged form."* And *"If you are unsure whether your use
qualifies as personal or commercial, please contact sales@eodhistoricaldata.com."*

- **At O1's break:** a private repository on his own account is *"store ... for
  private, non-commercial purposes"* on a plain reading, which S1 permits. A PUBLIC
  mirror is *"displaying, or granting access to the Information ... whether in its
  original or repackaged form"*, which S1 forbids, and *"repackaged"* reaches the
  derived panels in `artifacts/` too. **So the window 2026-08-05 to 2026-12-23 was, on
  S1's own words, outside what the personal tier permits**, if the GitHub mirror was
  readable throughout it (the record has it public on 2026-12-09; when it was first
  made public is not on the record).
- **On keeping data:** *TERMINATION* says only *"EOD Historical Data may without notice
  terminate its contract with the User immediately if the User fails to comply with any
  of these terms and conditions"*; no clause requires deleting data at cancellation,
  and none grants keeping it. Silence, not permission (R4 (b)). It bears on CL-1217
  (the book's one equity vendor): termination for non-compliance is the vendor's
  remedy, and it is the feed's loss.
- **Who is personal (S2):** *"According to most of the exchanges, a professional user is
  any regulated individual, institution, or business. A Private Investor is any
  non-regulated user e.g. a retail user."* S2 also says EODHD reports commercial users
  to exchanges: *"we are required to report all commercial users of exchange data to the
  relevant exchanges."* Whether AMOS is Hussain's own investing as an individual, or a
  business's (the GitLab namespace is `meridian-wealth-group`), is a fact about him that
  no store holds. **That is Q1 of 3.1.**
- **The plan (S3):** the pricing page lists *"Historian | EOD Historical | All-World |
  £19.99/mo."* and *"Everything | ALL-IN-ONE | Package | £99.99/mo."* as the personal
  plans; the commercial page's own plan is described as *"the full All-in-One package
  (the same data set as the personal All-in-One plan)"*. Hussain's *"100 GBP a month"*
  (ledger line 103306) matches the personal ALL-IN-ONE at £99.99, and the 2026-08-21
  artifact names the All-World plan then. Both are personal. And even the commercial
  internal plan says *"No. With the internal-usage package, data may only be used
  inside your company. Displaying it or sharing it with people outside your company is
  not permitted."* **No EODHD tier on a published page permits a public repository**;
  only the Custom plan's bespoke agreement (*"It lets us provide the agreement your
  company requires"*) could.

**S4, the source that argues the other way.** *"Facts, whether alone or as part of a
compilation, are not original and therefore may not be copyrighted."* and *"In no event
may copyright extend to the facts themselves."* and *"originality, not "sweat of the
brow," is the touchstone of copyright protection in directories and other fact-based
works."* So in the US a daily close is a fact nobody owns. **Its scope:** US copyright
only. S1's prohibitions bind the subscriber as CONTRACT terms whether or not copyright
exists; S4 says nothing about contract.

**S5, the limit on S4.** Reg 13(1): *"A property right ("database right") subsists, in
accordance with this Part, in a database if there has been a substantial investment in
obtaining, verifying or presenting the contents of the database."*, and 13(2): *"it is
immaterial whether or not the database or any of its contents is a copyright work"*.
Reg 16(1): *"a person infringes database right in a database if, without the consent of
the owner of the right, he extracts or re-utilises all or a substantial part of the
contents of the database."* Reg 20(1)'s exception is *"for the purpose of illustration
for teaching or research and not for any commercial purpose, and (c) the source is
indicated"*. EODHD is a French company (S1's footer: *"835 149 998 R.C.S. LYON"*), and
the EU right S5 implements would be its home right. **So outside the US the facts can
be protected without copyright**, and the S4 reading does not make publication safe;
the research exception needs a non-commercial purpose and a stated source, and does not
reach a trading system's whole panels. Not checked: whether EODHD holds such a right in
fact, and the Directive's own text (NOT USED above).

### 2.1 The stores, re-read at the breaks (2026-12-25, read-only)

- **The tier fact** (ledger line 103306, 2026-11-16) re-read: *"monthly cost we only pay
  for eodhd which is 100 GBP a month"*. No ledger line records a commercial EODHD
  agreement (grep of `MILESTONE_LEDGER.md` for *commercial* within 80 characters of
  EODHD: none).
- **The push destinations** re-read in `scripts/run_backup.py` `targets()`: two
  `Target`s, both `git@gitlab.com:meridian-wealth-group/...`; `Target` carries no
  visibility, and the GitHub mirror is configured on GitLab, so nothing in this tree
  names it.
- **The readers** of the 17 EODHD files re-read (1.0 step 4): the 6 infra files have no
  reader; the 11 others are read by standing code, so O2 on them breaks evidence.


## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1287-1: RECOMMEND O4 now (PROVISIONAL), O1's acceptance conditional on Q1, and three questions for Hussain

**Built PROVISIONAL now (engineering, decides no right): O4, refined at the breaks.**

1. **The record**, `adaptive_apex/governance/vendor_rights.py` (new): one `VendorTerms`
   per vendor whose rows are tracked: EODHD with S1's permit and prohibition quoted
   verbatim, the page's URL, read date and sha256, the tier as recorded (personal:
   Hussain's GBP 100 statement, S3), and `display_permitted = False`; Binance and
   Coinbase with `terms_read = False` and `display_permitted = None` (UNREAD, a stated
   gap, never a silent permission). And `VENDOR_FILES`: the 22 tracked vendor-rows files of 1.1 (17 EODHD: 14 at the
   census floor and the 3 `*_actions.csv` below it; 2 Binance; 3 Coinbase), each with
   its vendor and the basis of its attribution; and `NOT_VENDOR`, the synthetic series,
   with theirs. *(Dated correction, 2026-12-25, A5: this sentence first read 25 files and 20 EODHD,
   counting the three `*_actions.csv` twice; section 4b states the slip. The first wording is in this
   file's history at aaf1b1928.)*
2. **The push path**, `backup.py`: `Target` gains a declared `visibility` (default
   `"undeclared"`) and its basis; `scripts/run_backup.py` declares both GitLab targets
   `"private"` with CL-1129's dated basis. A new rule **G6** in `guard`:
   **(a) REFUSES** a push of a tree that carries any `VENDOR_FILES` path whose vendor's
   `display_permitted` is not `True`, to a target whose visibility is not declared
   `"private"`; the finding names the vendor, the count and up to five paths, never a
   row. Exact paths, no shape: CL-727's ruling against shape tests is not touched.
   **(b) RECORDS, never refuses**: each data file ADDED in the outgoing range whose blob
   looks like market rows (the census rule of 1.1) and that `VENDOR_FILES` and
   `NOT_VENDOR` do not name, on `GuardResult.vendor_unattributed` (paths only). The
   nightly record carries it; the watcher reads that record already.
3. **The suite** carries a census test: every tracked file the census rule flags is
   attributed, so a session that commits an unattributed vendor panel sees a red in its
   own closure set, at the commit, not a night later.

**What O4 does that the row's check does not require (R3).** The row asks for the EODHD
terms to be recorded and a check added. O4 (i) attributes every tracked vendor-rows file
of every vendor, not EODHD's six, and finds the 11 EODHD files the row missed; (ii)
records UNREAD terms as unread, so Binance's and Coinbase's rows are held to the same
refusal as EODHD's rather than passed by default; (iii) refuses by destination, so the
check fires the day someone adds a public target, not only when a vendor file is
added; (iv) never refuses a private night on a guess (the CL-727 lesson, 1.3); (v) pins
the terms to a hash so a changed page is detectable.

**Its stated limits.** It cannot recall what was public from 2026-08-05 to 2026-12-23.
A manual `git push` passes no guard. "Private" is a declaration resting on CL-1129's
record, not a measurement; a GitHub mirror made public again on GitLab's side is
invisible to it. The census rule misses vendor rows below 50 rows or in binary files
(none tracked today: the census found no `.parquet` or `.feather` with rows), and
aggregates computed from vendor rows (breadth counts) are not attributed. Binance's and
Coinbase's terms are not read.

**Asked, not built: R-CL1287-1 to Hussain, three parts.**

- **Q1 (his fact).** Is the estate's use of EODHD *"solely in a personal capacity for
  [his] own personal investment activities"*, not *"on behalf of any other individual or
  business"* (S1)? If yes, a private repository is within *"store, manipulate, and
  analyze the data for private, non-commercial purposes"*, and nothing more is owed
  going forward. If no, the personal plan covers none of the estate's use, private or
  not, and O5 (a commercial licence, from £499 a month, S3) is the route: money, his.
  **No recommendation: it is a fact about him.**
- **Q2 (an external send).** Whether to tell EODHD that its rows were on a public mirror
  from 2026-08-05 to 2026-12-23. **Engineering makes no recommendation**: it is a
  judgement about a contract relationship, and S1 names its remedy (termination
  *"without notice"*), which bears on CL-1217's one equity vendor.
- **Q3.** Keep the 17 EODHD files tracked in the private repository (**recommended**:
  S1 permits private storage on Q1 = yes; 11 of them are read by standing code; the
  9 `artifacts/` panels are append-only under S6; removing them from the tree recalls
  nothing from history), or untrack the 6 unread infra files (harmless to every
  reader, but it removes nothing already cloned).

**Not recommended:** O2 on the read files (breaks evidence, S6), O3 (dropped), O1 alone
(it leaves the rows unattributed and the next public destination unguarded).

### 3.2 The seven break-test items, against the recommendation

1. **Reused holdout.** No model is fitted. The census rule's floor (50 rows) was set
   before any replay was read; the replay of 5 measures it once and nothing is tuned on
   it.
2. **Hindsight labels.** The attribution of 1.1 is from READMEs, producers and field
   values, made before the rule's code; the test checks the rule against that
   attribution, not the reverse.
3. **Small N per cell.** 35 flagged files, 3 vendors, 2 targets. The refusal rule is
   exact (a path list), so it is not a rate; the planted tests cover each branch, and the
   replay reports the notice count over history as a count, not a rate.
4. **Uncounted trials.** Two designs were considered and are counted here: a refusing
   shape rule on additions (rejected on 1.1's 92 additions and CL-727's 19 refused
   nights) and the record-plus-destination rule (built).
5. **Cost differences.** No money moves. The cost of G6(a) is a refused push to a
   non-private destination, which is its purpose; the cost of G6(b) is a line in the
   record. The census test costs a red in the committing session's closure set.
6. **A settled ruling it re-opens.** CL-727 (Hussain "1", ledger note e0247061) ruled
   against widening G4 to shape or entropy tests. G6(a) is an exact-path rule and
   G6(b) never refuses, so no refusal rests on a shape; G4's `SECRET_RULES` are untouched.
   CL-1129's O1 (ruled "make it private", addendum 1863) is what G6(a) relies on, not
   re-opens. The evidence branch's never-push rule (F104) is unchanged.
7. **An existing module it duplicates.** `capability_inventory --check` for `licence`,
   `license`, `vendor_rights`, `redistribut` (2026-12-25) named `data_vendors/registry.py` and
   `data_vendors/default_registry.py`. `registry.py` defines `VendorLicense` (`redistribution_allowed`,
   `internal_use_only`, `export_restrictions`, `source_ref`, `notes`), and `default_registry.py` holds
   `EODHD_LICENSE` with `redistribution_allowed=False` under a comment that calls it *"a placeholder that
   is deliberately safe, not a finding"*, pending *"someone actually reading and citing the current ToS
   page"*. **That is a self-declared placeholder, a seam (S5): the build is to fill it** (its
   `source_ref` and `notes` to cite the page read in full, its sha256 and the tier), and
   `vendor_rights.TERMS['eodhd'].display_permitted` is to READ `EODHD_LICENSE.redistribution_allowed`, so
   the boolean has one owner, pinned by a test. What `vendor_rights` adds that the fetch registry does
   not hold: the verbatim quotes, the tracked-file attribution, and the two vendors the fetch registry
   does not register (Binance, Coinbase). `series/provenance.py` records a series' source for reading,
   not its licence.
   *(Dated correction, 2026-12-25, A5: this item first said the fetch registry records no terms and that
   nothing was duplicated; `tools/verify_claims.py` read that WRONG ("VendorLicense with
   redistribution_allowed is recorded per vendor"), and reading both files confirmed it. The first
   wording is in this file's history at aaf1b1928. The drill step skipped was step 3's read of each
   module the inventory named. The gate, unedited, was run again on the build revised to read the seam:
   section 5's dated note.)*


## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_cl1287_vendor_rights.py`, committed ALONE after this section and
before the build. The build (O4 of 3.1) is run uncommitted against the gate; it lands
after the results, under the provisional claim; the results cite this section's commit.

**Simulation leg:** scripts/mc_cl1287_vendor_rights.py

The graded sources the recommendation leans on (2 carries the quotes):

| Grade | Source | Seller's interest | Leaned on for |
|---|---|---|---|
| B | S1 EODHD Terms and Conditions (full text, sha256 548452f2…) | sells the data and the commercial licences | personal tier: private storage permitted, display and redistribution forbidden |
| B | S3 EODHD pricing pages | the same seller | GBP 100 is the personal ALL-IN-ONE; no published tier permits public display |
| A | S4 Feist v. Rural, 499 U.S. 340 | none | the other way: facts carry no US copyright (contract still binds) |
| A | S5 SI 1997/3032 regs 13, 16, 20 | none | the limit on S4: a database right needs no copyright |

**Agreement:** the three legs agree that the tracked vendor rows are not the estate's to
publish and that nothing on the push path knows which files they are: the code (`backup.py`
keeps the evidence branch off the remote for its content, yet no rule knows a vendor file;
the census found 25 vendor-rows files and no record naming one), the vault (the row is OPEN
and calls the terms Hussain's) and the research (S1 forbids *"displaying, or granting
access"* on the personal tier, S3 on every published tier). They DISAGREE on one thing,
left open: whether publication is unlawful as well as a contract breach (S4 says no US
copyright in facts; S5 says a database right may hold in the EU and UK). O4 does not rest on
that answer; Q1 and Q2 are his.

**What is tested.** `vendor_rights.census`, `vendor_rights.withheld_paths`,
`vendor_rights.added_unattributed`, `vendor_rights.looks_like_market_rows`, and
`backup.guard` with the new `G6` rule and `Target.visibility`, against (I) the real tree and
trunk and (II) seeded synthetic worlds.

**Criteria, fixed now. The healthy arm (the build) must meet every one:**

- **(a) Census agreement.** At the run's HEAD, the set of paths `vendor_rights.census`
  flags equals the set the step-1 script `research/data/R-CL1287/census_vendor_files.py`
  flags (an independent implementation, run as a subprocess), and `census(...).unattributed`
  is empty.
- **(b) Attribution.** Every path of 1.1's table is attributed by `vendor_rights` to the
  vendor 1.1 names (EODHD 20, Binance 2, Coinbase 3, synthetic 16); the gate carries 1.1's
  map as its own literal.
- **(c) G6(a), end to end.** Per seed, 40 throwaway repositories with a bare remote, each
  with a random subset of `VENDOR_FILES` paths (synthetic rows) and random other files,
  pushed to a `Target` whose `visibility` is drawn from `private`, `undeclared`, `public`:
  `guard` returns a `G6` finding if and only if the visibility is not `private` AND the tree
  carries at least one registered path whose vendor's `display_permitted` is not `True`.
  Every world must match.
- **(d) G6(b), notices.** Per seed, 300 synthetic added files in throwaway repositories:
  market-rows files (random OHLC or ticker-panel headers, 50 to 400 rows) at unregistered
  paths are on `vendor_unattributed`; files under 50 rows, files with no price or ticker
  columns, and market-rows files at `VENDOR_FILES` or `NOT_VENDOR` paths are not; and no
  notice ever adds a finding (a private target with only notices is `ok`).
- **(e) Replay, reported.** Over the trunk at the run, every commit that ADDED a data file is
  passed through `added_unattributed` with the build's register; the count of notices and
  their paths are reported. **A count, not a criterion**, except that every noticed path
  must also be flagged by the step-1 script's rule on that commit's blob (the two rules
  agree on history).
- **(f) No rows in the record.** No `Finding.why`, notice or line of the gate's output
  carries any data line of any vendor file (checked by searching each output for every
  line of the synthetic rows written and for the first data line of each of the 25 real
  files).
- **(g) Nothing else moved.** `guard` on the throwaway repositories with no vendor path
  returns exactly the findings it returns with `vendor=False` (G6 adds nothing to a
  vendor-free push), and `guard_range` is unchanged (no `G6`).

**The planted control (RED), same path:** the build with G6 DISARMED (`vendor=False`
passed to `guard`, the mechanism before the build). It must refuse none of (c)'s worlds on
`G6` and notice none of (d)'s files. A planted arm that refuses or notices anything makes
the run INCONCLUSIVE, never PASS.

**Seeds:** fixed 1287 and 7, and a fresh seed, the run day as YYYYMMDD.
**Outcome:** PASS when the healthy arm meets (a)-(d), (f) and (g) on every seed and
(e)'s agreement holds, and the planted arm misses everything; FAIL if the healthy arm
misses any; INCONCLUSIVE otherwise. The record goes to `artifacts/cl1287_vendor_rights/`
in the results commit.

**The census floor, with its basis (R1).** 50 data rows: **chosen a priori**, before any
replay was read. A vendor panel worth tracking has years of daily rows (the smallest of
1.1's is 108); a test fixture is a handful (1.1's `*_actions.csv` have 1 to 3). It decides
only whether a newly added file is NOTICED, never a refusal or a trade.

**What a PASS does not show:** that Hussain's use is personal (Q1), that publication was
lawful or not (S4 against S5), that a manual push is guarded (it is not), that "private" is
true of the mirror today (a declaration, CL-1129's record), or anything about Binance's and
Coinbase's terms (unread).


## 4b. Step 4 — pre-registration, amended (2026-12-25, after run 1 of the gate at 0be6621a crashed unscored)

**What happened.** Run 1 of `scripts/mc_cl1287_vendor_rights.py` (committed alone at 0be6621a), with
the pre-registered counts (40 repositories, 300 files per seed), stopped with a `ScratchGitError` in
`arm_notices`: the loop commits every 30th file, so with 300 files the 300th is committed inside the
loop and the closing `git commit -m last` has nothing staged, which git refuses. No criterion was
scored and no record was written; the traceback is kept as
`research/data/R-CL1287/gate_run/run1_crash_0be6621a_20261225.err`. It is a harness defect of the
gate, not a reading of the build.

**The amendment, and only this.** The gate is re-committed ALONE, under a new name so that it is first
committed after this amendment, as `scripts/mc_cl1287_vendor_rights_v2.py`: identical to 0be6621a except
that `arm_notices` commits the closing batch only when something is staged (the batch ends at the last
file), and its docstring and record name this amendment. **Criteria (a)-(g), the counts, the seeds,
the RED arm and the outcome rule of section 4 are unchanged, and are adopted here word for word by
reference.** The old gate is not run again for a score.

**Simulation leg:** scripts/mc_cl1287_vendor_rights_v2.py

**Counts in section 4, corrected (an arithmetic slip, stated before the scored run).** Section 4's
criterion (b) parenthesis reads *"(EODHD 20, Binance 2, Coinbase 3, synthetic 16)"*, and section 3.1
says *"the 25 tracked vendor-rows files ... (20 EODHD: the 17 at the census floor and the 3
`*_actions.csv` below it ...)"*. Both count the three `*_actions.csv` twice. Section 1.1's table, which
criterion (b) names as its reference and which the gate's `EXPECTED` literal carries, attributes **17
EODHD files (14 at the census floor and the 3 `*_actions.csv` below it), 2 Binance, 3 Coinbase: 22
vendor-rows files, and 16 synthetic**. Section 1.1's *"17 at the floor (6 + 2 + 9)"* is also wrong in
its words: 17 is the EODHD total, of which 14 are at the floor. The criterion is the table, not the
parenthesis, so nothing scored changes.


## 5. Step 4c — results, against the pre-registration at 33a6eb45 (amended at e17b89af; gate v2 committed alone at d14d875f)

Run 2026-12-25 on this tree (head d14d875f plus the uncommitted build of 3.1, which lands after these
results under the provisional claim). Record: `artifacts/cl1287_vendor_rights/run_20261225.json`
(written through `gate_report.write_record`). Seeds 1287, 7 and 20261225; 40 repositories and 300 files
per seed, as pre-registered. Run 1 (gate 0be6621a) crashed unscored, section 4b.

**Outcome: PASS.**

| Criterion | Healthy arm (the build) | Planted arm (G6 disarmed) |
|---|---|---|
| (a) census agreement | `census` flags 35, the step-1 script flags 35, the same 35 paths; `unattributed` = [] | — |
| (b) attribution | every path of 1.1's table attributed as 1.1 names it (`wrong` = {}): 17 EODHD, 2 Binance, 3 Coinbase, 16 synthetic | — |
| (c) G6(a) end to end | 40 of 40 worlds match on every seed (G6 refused 15, 14 and 17 of them: exactly the non-private, vendor-carrying ones) | 0 refusals on every seed |
| (d) G6(b) notices | noticed exactly the expected 121, 135 and 128 files per seed; 0 missed, 0 false; 0 findings on the private target | 0 noticed on every seed |
| (e) replay, reported | 104 trunk commits added data files; 3 notices, all at 8e81ea73 (the baseline): `data/market_events_2026-04-{12,13,17}.jsonl`, the Coinbase rows at their paths before they moved to `legacy/data_root/`; the step-1 rule agrees on all 3 | — |
| (f) no rows | 0 leaks of any synthetic data line, and the record carries none of the 25 real files' first data lines | 0 |
| (g) vendor-free push unmoved | 0 worlds whose findings moved with G6 armed | — |

**What the replay says.** Over the whole trunk, the notice would have fired once in its history: on
the baseline commit that brought in the Coinbase rows, under their old path. No fixture, plant or
research file was ever noticed. So G6(b) costs nothing in noise on this history, and G6(a), by
destination, would refuse no night of the two declared private targets.

**What the PASS shows, and what it does not.** It shows the record attributes every tracked
market-rows file at HEAD, the push path refuses exactly the vendor-carrying pushes to a destination
not declared private, notices new unattributed vendor files without refusing, and prints no row. It
does not show that Hussain's use is personal (Q1), that the public window was lawful (S4 against S5),
that "private" is true of the GitHub mirror today (a declaration on CL-1129's record), that a manual
push is guarded (it is not), or anything about Binance's and Coinbase's terms (unread).

*Dated note, 2026-12-25 (A5): run 3.* The record `artifacts/cl1287_vendor_rights/run3_20261225.json` is
run 3 of the same gate, unedited (d14d875f), on the build revised after section 3.2 item 7's
correction (`vendor_rights` reading EODHD's display permission from the fetch registry's
`EODHD_LICENSE`). Its outcome is **PASS**: census 35 = 35 and attribution as 1.1; 40 of 40 worlds per
seed, with 15, 14 and 17 G6 refusals on seeds 1287, 7 and 20261225; notices 121, 135 and 128, exact;
the replay's 3 notices in agreement; 0 leaks; the disarmed control refused and noticed nothing.
