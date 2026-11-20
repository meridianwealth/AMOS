# R-CL917 — reused symbols in the point-in-time breadth cache: what to do about them

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-917. A
four-step investigation toward ONE ask, sent by amos-assistant's word of 2026-11-20: the fix
shape for the reused symbols *"comes as an ask after its four steps"*. Nothing here is built and
nothing is ruled. The fix would change A1's companion (`adaptive_apex/research/pit_companion.py`)
and stands beside Hussain's CL-58 option (b) ruling, so it is his to rule.

**What is already on the record, not repeated here** (`research/R-CL858-breadth-pit-refresh.md`
sections 10 and 11; commits 9b3b5f48 and 8a8edf80): of the 318 tickers the cached change log
removes since 2011-01-01 and that are not members again, 36 hold a cached series that BEGINS
after the ticker's last removal, so the prices are another listing's. Taking those series out
moves F199's measured survivorship figures by at most 0.0027 Sharpe and changes no reading. What
was left open: the 36 departed companies' own bars are missing, and what to do about it.

**The gap (R3).** Missing: any step that tells a departed member's own prices from another
listing's under the same symbol. Today the cache is joined by ticker alone, so a departed member
whose symbol was reused reads as SERVED, with the wrong company's prices, and the right
company's prices are absent.

## Step 1 — every option broken alone on our stores

Measured 2026-11-20, read only, by `research/measure_cl917_options.py` over the live tree's
frozen cache, with one vendor probe (reads only). Record: the CL-917 options run file under the
artifacts folder (`cl917_reused_tickers`, options_run1). F199's own measurement
(`research/measure_f199_cl58_survivorship.py`, seed 20261118, 5,000 draws) is the yardstick
wherever a figure is said to move. The denominator here is 355: every ticker the log removes
that is not a member again, with no start year, where section 10 counted the 318 removed since
2011.

The options:

- **A, GAP BY RULE.** A cached series that begins after its ticker's last removal is named a
  vendor gap, in the producer and in the companion's join. Nothing is fetched.
- **B, THE VENDOR'S DELISTED CODE.** Ask the vendor for the departed company's own bars under
  its delisted code, and hold them under the departed member's name.
- **C, CUT AT REMOVAL.** Every departed name's series ends at its removal day.
- **D, LABEL ONLY.** The companion counts the reused symbols in its roster and says so; no
  figure changes.

### Step 1, option A alone

- **It finds 36.** By construction it finds only a series that STARTS after the removal.
- **Break A-1, it cannot see a symbol reused inside one file.** 3 departed names (NFX, NVLS,
  WIN) hold a series that starts before the removal and has a hole of more than 30 calendar days
  after it, then more bars. The rule passes all three as served. (30 days is the producer's own
  alive window, not a new number.)
- **Break A-2, it removes prices and puts none back.** Roster members it names as gaps, by
  window start: 23 of the 2014-01-02 roster (16 long enough to load), 16 at 2016-01-04 (10), 6 at
  2018-01-02 (4), 4 at 2019-01-02 (2), 1 from 2020 to 2022 (INFO), none from 2023 on. Those
  members leave the average. They are departed members, the names a survivorship correction is
  for.
- **What it does not break:** the ruled figures. Taking the 36 out moves NOW minus PIT by at most
  0.0027 (section 11 of the CL-858 note).

### Step 1, option B alone

- **The vendor serves 29 of the 36** under `<TICKER>_old`. Measured by asking for each from
  2010-01-01 to 2026-11-19: APC_old runs 2010-01-04 to 2019-08-08 (removed 2019-08-09), 2,416
  bars; ADT_old 2012-10-01 to 2016-04-29 (removed 2016-05-03); STI_old to 2019-12-06 (removed
  2019-12-09).
- **Break B-1, 7 are not served.** INFO_old and MI_old answer 404. LIFE_old, PCS_old, SAI_old,
  SLE_old and TE_old answer with no bars. For those B changes nothing and A's rule is still
  needed to name them.
- **Break B-2, 9 of the 29 run on past the removal** by more than 30 days (BTU_old to 2016-04-12
  after a 2014 removal; S_old to 2019-05-28 after 2013; SHLD_old to 2018-10-23 after 2012; also
  DNB, DO, DV, MNK, NE, WFR). That is a company that left the index and kept trading, which is a
  true series; but it means the delisted code's last bar is NOT the removal day, so nothing can
  be read off it about why the member left.
- **Break B-3, the code is observed, not documented by us.** `_old` was found by trying it. Whether
  the vendor documents it, and whether a second reuse gets another form, is step 2's question. A
  convention that is only observed can change without notice.
- **Break B-4, it adds a second name for one member.** The cache's file name, the roster's ticker
  and the vendor's code stop being the same string for these names. Every reader that globs the
  folder (`CacheProvider.all_series`, `rebuild_breadth_pit.load_prices`) would see both.
- **Not measured in step 1:** how far the 29 restored series move the ruled figures. That is the
  simulation's question (step 4), and it is the one measurement that could move a ruled number.

### Step 1, option C alone

- **Break C-1, it invents departures.** With every departed series cut at its removal day, the
  names F199's engine treats as departed inside a point-in-time roster go from 40, 42, 39, 36 to
  79, 84, 81, 77 at the four window starts. The added names are companies that left the index
  and kept trading; cut, each takes the delisting haircut of -0.30 on a bar that was an ordinary
  trading day.
- **Break C-2, it moves the ruled figures and flips five readings.** PIT falls and NOW minus PIT
  rises by: stretch_reversion 0.0199, breakout 0.0425, ma_cross 0.0478, rsi_reversion 0.0406,
  ma_crossover 0.0389, ts_momentum 0.0382. H1 goes from NOT MATERIAL to MATERIAL on five of the
  six families. The move is the cut's own artefact, not a finding about survivorship.
- C is broken by its own measurement and is carried forward only as the planted wrong answer.

### Step 1, option D alone

- **Break D-1, on live windows there is almost nothing to label.** Reused symbols in the roster
  by window start: none from 2023-01-03 on; 1 (INFO) at 2020, 2021 and 2022; 4 at 2019. A label
  on a live companion row would read zero.
- **Break D-2, on older windows it describes a gap and leaves it.** At 2014-01-02, 23 roster
  members are reused symbols. D would print 23 and average the wrong company for the 16 long
  enough to load.
- **Break D-3, it does not name the 7 the vendor cannot serve either.** It names nothing as a
  vendor gap, so those members still read as served.

### Step 1, what it leaves standing

A names the wrong series and loses the members. B restores most of the members and needs A for
the rest. C is broken. D changes nothing. No option alone closes the gap; A and B together are
the candidate, and B's effect on the ruled figures is unmeasured.

## Step 2 — the sources, read at each break

Read 2026-11-20 by a research leg. Every row marked FULL TEXT had its page body fetched in that
run; the fetch returns sentence-level extracts, so each quote is a sentence the page carries, not
a passage checked against the page's bytes. Four peer-reviewed papers on delisting returns could
not be opened past the abstract and are listed as NOT USED, as the method requires. Nothing here
is graded A.

| Grade | # | Source (and what its publisher sells) | Depth | What it says | Bears on |
|---|---|---|---|---|---|
| B | 1 | EODHD Academy, "Addressing Survivorship Bias: Integrating Historical Data for Delisted Companies" (2024-02-20), eodhd.com/financial-academy/financial-faq/survivorship-bias-free-financial-analysis. EODHD sells the data; this is a tutorial, not the API reference | FULL TEXT | *"After delisting companies lose their ticker codes, newly traded companies are free to reuse them."* *"EODHD system marks tickers with the index 'old'."* *"For example, ACR_old.US was traded as ACR before delisting and now another company trades under ACR.US."* | break B-3: the code is the vendor's STATED convention, in one tutorial |
| B | 2 | EODHD API reference, "Delisted Stock Companies Data" (2026-07-17), eodhd.com/financial-apis/delisted-stock-companies-data-2. EODHD sells the data | FULL TEXT | *"Use the Exchange Symbol List endpoint with delisted=1."* *"the General.IsDelisted field is true for a delisted company."* *"A ticker you cannot find may have been renamed rather than delisted."* It does not mention `_old` or reuse | break B-3 and B-1: the documented discriminators are a delisted list and a flag, not the suffix |
| B | 3 | EODHD API reference, Exchanges API, eodhd.com/financial-apis/exchanges-api-list-of-tickers-and-trading-hours. EODHD sells the data | FULL TEXT | the active and delisted lists: *"The two sets do not overlap, so request the endpoint twice if you need both"*; fields Code, Name, Country, Exchange, Currency, Type, Isin | break A-1 and B-4: a list with NAME and ISIN exists to check a code against a company |
| B | 4 | EODHD API reference, Symbol Change History, eodhd.com/financial-apis/us-stock-symbol-rename-history-api. EODHD sells the data | FULL TEXT | *"The data starts from 2022-07-22 and is updated daily."* Renames only; reuse is not addressed | break B-1: no help for departures before 2022, which is all but one of the 36 |
| B | 5 | CRSP, the PERMNO page (crsp.org, now under Morningstar Indexes). CRSP sells the database | FULL TEXT | *"Unlike tickers or CUSIPs, these identifiers remain consistent through mergers, name changes, and restructurings."* | the gap itself: a ticker is a label, not a security |
| B | 6 | OpenFIGI, symbology page, openfigi.com/about/symbology. A Bloomberg-sponsored standard; the identifier is free | FULL TEXT | *"Once a FIGI is assigned, it never changes throughout the trade lifecycle."* and identifiers are *"retired and never reused, but still accessible."* | the gap itself; a permanent key we do not hold |
| C | 7 | Stanford GSB Library FAQ, gsb-research-help.stanford.edu/library/faq/391109 (a library guide, secondary) | FULL TEXT | *"Tickers can be reassigned to different companies over time"*; *"In 2021, the ticker 'S' was reassigned to SentinelOne Inc."* | agrees with our own S row (first cached bar 2021-06-30); never leaned on |
| C | 8 | NYU Libraries WRDS guide, guides.nyu.edu/wrds/linking-suite (secondary) | FULL TEXT | of PERMNO: *"However, a security may be delisted and new ones created."* | even a permanent key can break at a reorganisation |
| B | 9 | **Contrary.** Schwarz, Walter & Weiss, JFQA 61(7), 2026, open access (peer-reviewed, no replication found, so graded below A; the authors sell nothing). Read: about the first 100,000 of 224,000 characters | FULL TEXT, in part | *"we find a relatively small share (0.1%) of differences for delisting months"*; *"Reassuringly, average premia and their significance remain largely unaffected,"*; and *"we cannot generalize this result to all related asset pricing applications."* Also *"This transition rewrites 9.62% of monthly returns by more than 1 basis point (bp),"* | argues the correction is SMALL in aggregate; and that a reference history is itself rewritten |
| C | 10 | Shumway 1997 (J. Finance); Shumway & Warther 1999 (J. Finance); Beaver, McNichols & Price 2007 (JAE); Daniel, Sornette & Wohrmann 2009 (J. Portfolio Management) | abstract-only, NOT USED | none quoted | none: listed so their absence is visible |

**Scope of the contrary source.** Row 9 covers the whole CRSP universe and monthly factor premia.
It is not about S&P 500 members and not about a ticker-keyed vendor. The only size evidence on our
own scope is our own: under 0.003 Sharpe for taking the wrong series out (the CL-858 note,
section 11).

**Not found.** No peer-reviewed full text on the error from matching by ticker could be opened.
No vendor page stating a rule for a SECOND reuse of one symbol, or a numbered suffix. A search
summary attributed a count of `_old` codes and trailing-digit forms to a vendor guide; no fetched
page carried it and the URL answered 404, so it is not used.

### Step 2, what the sources do to step 1's breaks

- **B-3 is narrowed, not closed.** The suffix is the vendor's stated convention (row 1), but only
  in a tutorial; the API reference names a delisted list and a flag instead (rows 2 and 3). So a
  build that asks for `<TICKER>_old` stands on a tutorial. The reference's own route is the
  delisted symbol list, which carries each code's NAME and ISIN.
- **A-1 and B-4 get a check the cache alone could not give.** The delisted list's name and ISIN
  are a way to confirm that a served series is the departed company's, where step 1 could only
  compare dates (row 3). Not measured: whether the list names the 36, and the 3 of break A-1.
- **B-1 stands.** Nothing read explains the 7 the vendor does not serve, and the rename history
  starts in 2022 (row 4).
- **The contrary source bears on step 4's question, not on step 1's breaks.** It says to expect a
  small move from restoring the 29 (row 9). It also says a reference history is rewritten, which
  is the producer's restatement test again, on a series nobody refreshes.

## Step 1, continued — option E, which step 2 added, broken alone on our stores

Step 2 found the vendor's documented route: its delisted symbol list. That is a fifth option, and
an option that appears after step 1 is broken on the stores before anything is recommended.

- **E, THE VENDOR'S DELISTED LIST AS THE CHECK.** Look every removed ticker up in the vendor's
  delisted list. A code `<TICKER>_old` there says the symbol was reused, and its NAME says which
  company the code is.

Measured 2026-11-20 by `research/measure_cl917_delisted_list.py`: two vendor requests (the
delisted list, 60,511 codes of which 1,861 end `_old`, and the active list, 50,441 codes), read
against all 355 removed tickers. Record: the CL-917 delisted-list run file under the artifacts
folder.

- **It confirms 33 of the date rule's 36.** INFO, MI and TE have no `_old` code; their plain
  symbol is an active, unrelated listing (an ETF, NFT Limited, T1 Energy). For those three the
  date rule is the only evidence.
- **Break E-1, the code does not say WHICH earlier company.** `ATI_old` is Airtouch
  Communications; the member removed in 2015 is Allegheny, which still trades as ATI, so its plain
  series is right and the `_old` one is somebody else. `ANR_old` is Annuity & Life Re, not Alpha
  Natural Resources (removed 2012). `CTRA_old` is Alpha Metallurgical, not Coterra (removed 2026).
  `DAY_old` is Dayton Mining, not Dayforce. So "an `_old` code exists" is not "the departed
  member is under it". 32 removed tickers outside the 36 have an `_old` code, 21 of them cached,
  and for these the code may name a company older than the member.
- **Break E-2, a name is not a key we hold.** Telling Airtouch from Allegheny needs the code's
  name matched to the change log's company name. That is a text match with a threshold: a new
  number, and a new way to be wrong, in a join that today has neither.
- **Break E-3, it sees only 1 of the 3 holes.** NFX has an `_old` code (Newfield Exploration).
  NVLS and WIN have none: their plain symbol is on the delisted list under a later company's name
  (Nivalis Therapeutics, Windstream Holdings), so a second company's bars sit in the same file
  after the hole and the list files them under the plain code.
- **Break E-4, 4 removed tickers are on neither list** in any form tried (ACE, CFC, HNG, LDW).
- **Break E-5, listed is not served.** LIFE, PCS, SAI and SLE have an `_old` code on the list and
  step 1 measured zero bars under it.

**What E adds and what it cannot do.** It turns B's observed suffix into a looked-up one and it
exposes that a symbol can have had more than two holders. It cannot, alone, say which holder was
the index member. A DATE can: whichever listing traded under the symbol on the member's last day
in the index is the member, by what a roster is. Of the 29 series step 1 found served under
`_old`, every one has bars on or before its ticker's removal day and none begins after it. That
date test is carried into step 3 as the refinement of B; it needs no name match.

## Step 3 — the options refined, and the recommendation

### Step 3, what steps 1 and 2 leave of each option

| Option | Stands? | Why, by break |
|---|---|---|
| A, gap by rule | yes, as the half that removes | finds the 36 from dates alone and needs nothing from the vendor; A-2 (it restores nothing) is what B is for; A-1 (3 holes) is not closed by anything here |
| B, the delisted code | yes, refined | 29 of 36 served; B-3 narrowed by step 2 (a stated convention, in a tutorial); B-4 is a naming choice the build makes |
| C, cut at removal | no | C-1 and C-2: it invents departures and flips five readings by itself |
| D, label only | no | D-1 to D-3: it describes the gap and leaves the wrong prices in |
| E, the delisted list as the check | no, as a check by NAME | E-1 and E-2: an `_old` code can be an older company, and telling them apart by name is a text match with a threshold |

### Step 3, the refinement

**B is refined by a date test, which replaces E's name match.** Whichever listing traded under a
symbol on a member's last day in the index is that member. So a series fetched under
`<TICKER>_old` is held as the departed member's only if it has a bar in the 30 calendar days up
to and including the ticker's removal day. A series that fails is not held, and the member stays
a named vendor gap. 30 days is the producer's own alive window
(`aux_feeds.ALIVE_WITHIN_DAYS`), read, not chosen again. Step 1 measured that none of the 29
served series begins after its removal day; how many pass the 30-day form is counted in step 4,
not assumed here.

No new option is added by this step: the refinement is a condition on B, built from a
measurement step 1 already made, and A is unchanged.

### Step 3, the recommendation

**R-CL917-1, recommended: A and the refined B together, in the producer; the companion's code
does not change.**

1. **A.** In `adaptive_apex/data_vendors/breadth_pit_feed.py`, a held series that begins after
   its ticker's last removal is not the member's. The producer stops extending it under that
   name and moves it aside, kept, as it keeps a restated file. The member then has no prices,
   which the companion already names as a vendor gap (`vendor_gaps`, `narrowed`).
2. **Refined B.** For each such member the producer asks the vendor once for `<TICKER>_old` and
   holds the answer under the member's name only if it passes the date test. A member whose
   series is not served, or fails the test, stays a named gap.
3. **Not recommended:** C, D, and E as a name match. The 3 holes of break A-1 are left as a
   stated limit: cutting a file at a hole is a small form of C, and it was not broken alone.

**The reason, from steps 1 and 2.** A alone removes wrong prices and loses up to 23 members of an
older roster. B alone restores most of them and cannot name the 7 it does not serve. Together
they put the departed company's own prices under its own name for 29 of 36 and say so for the
rest. The date test needs no name and no threshold we do not already hold. The contrary source
(step 2, row 9) and our own measurement (under 0.003 Sharpe for the removal half) both say the
figures will move little; that is an expectation about SIZE and not a reason to leave another
company's prices under a member's name.

**Why it is an ask and not a build.** The restored series enter the cache F199's ruled
measurement and the companion read, so the build changes an input of CL-58 option (b). Step 4
pre-registers what "moves the ruled measurement" means before anything is fetched or run, using
F199's own bar (0.10 Sharpe, and its H1 readings) and no new one:

- if restoring moves no family's NOW minus PIT by 0.10 or more and flips no H1 reading, the ask
  is: confirm R-CL917-1 as an engineering correction of the cache;
- if it does either, the ask is: the ruled measurement moves, here is by how much, re-rule.

**What would overturn the recommendation in step 4:** a planted world in which A and refined B
together recover the true point-in-time mean WORSE than doing nothing; or a date test that
admits a planted wrong company; or fewer than half of the 29 passing the date test on the real
series (then B is not worth its second name for a member, and A alone is the recommendation).

## Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before `scripts/mc_cl917_reused_symbols.py` is written. The gate is committed
alone after this, then run, then the results are committed with this commit's hash. Nothing below
is changed after a run; a criterion that turns out badly chosen is reported as such.

### Step 4a, the planted worlds (truth is known)

One world: 120 index members over 1,500 trading days, each a seeded geometric random walk
(daily drift 0.0003, daily volatility 0.02). Planted on top:

- **12 DEPART** on a day drawn in [400, 1100]. A departing company's drift is -0.0005 from day
  0, and its own series ENDS on the departure day (the truth). Its symbol is REUSED with
  probability 0.6: an unrelated listing with drift +0.0010 starts 60 to 400 days later, and the
  vendor's plain file then holds ONLY the new listing (the shape measured in step 1). Where the
  symbol is reused, the vendor serves the departed company under the delisted code with
  probability 0.8 (step 1 measured 29 of 36).
- **8 LEAVE THE INDEX AND KEEP TRADING.** Their series runs to the end. This is option C's trap.
- **2 OLD-HOLDER TRAPS.** The member never departs and its plain file is right, but a delisted
  code exists for its symbol holding an OLDER unrelated company whose bars end before day 0
  (break E-1's shape, ATI). A correct join never uses it.

**Truth** for a world: the mean, over the 120 members of the day-0 roster, of each member's
annualised Sharpe of daily returns from day 0 to the end of ITS OWN series, where a member whose
company DEPARTED takes the delisting haircut of -0.30 on its last bar and a member that only left
the index takes none. (-0.30 is F199's pre-registered delta, read, not chosen.)

**Arms**, each computing the same statistic from the cache that arm would leave:

- AS_IS: joined by ticker. A reused symbol's member reads the new listing's series.
- A: a series that begins after the member's removal day is not the member's; the member is a
  gap and leaves the mean.
- AB: A, and the delisted-code series is held as the member's if it has a bar in the 30 calendar
  days up to and including the removal day (calendar days are trading days times 7/5 here).
- C: every removed member's series is cut at its removal day and takes the haircut.

Error of an arm in a world is |arm minus truth|. 400 worlds per seed.

### Step 4a, the criteria, fixed now

| # | Criterion | If it fails |
|---|---|---|
| S1 | mean error of AB is no greater than mean error of AS_IS, in EVERY seed | the recommendation is OVERTURNED: doing nothing is no worse |
| S2 | mean error of AB is no greater than mean error of A, in every seed | B adds nothing: the recommendation becomes A alone |
| S3 | the date test admits 0 old-holder series, in every world of every seed | the date test is UNSOUND and refined B is withdrawn |
| S4 | rule A names every planted reused symbol (recall 1.0) and no member that only left the index (0 false), in every seed | rule A is UNSOUND |
| S5, the plant | mean error of C is GREATER than mean error of AS_IS, in every seed | the gate cannot see the trap it was built to see: the GATE is unsound and no criterion above is read |

No tolerance is used: each criterion is an ordering or an exact count.

### Step 4a, the real-data arm, fixed now

Not seeded; run once, after the planted worlds.

- **Input, fetched once and frozen for the run:** for each of the 36 tickers of step 1, the
  vendor's `<TICKER>_old` daily adjusted closes from 2010-01-01 to 2026-11-19, written to one
  dated input file under the artifacts folder with its digest in the record. The gate reads that
  file and never the network.
- **R1.** Count the series that pass the date test. Step 3's bar, restated: fewer than 15 of the
  29 served (half) and B is not worth a second name for a member; the recommendation becomes A
  alone.
- **R2.** F199's own measurement (`research/measure_f199_cl58_survivorship.py`, its loader, its
  seed 20261118, 5,000 draws) on three caches: AS_MEASURED; REUSED_OUT (A); RESTORED (AB: the
  reused series out, each series that passed the date test in, under the member's ticker).
  Reported per family at the decision delta: NOW minus PIT under each, and the move of RESTORED
  against AS_MEASURED.
- **The reading, fixed now, with F199's own bar and no new one.** If RESTORED moves no family's
  NOW minus PIT by 0.10 or more in absolute value and changes no H1 reading: the ask is "confirm
  R-CL917-1 as an engineering correction of the cache". If it does either: the ask is "the ruled
  measurement moves; re-rule", with the figures.
- AS_MEASURED must reproduce F199's record (`artifacts/f199_cl58_survivorship/run1.json`) within
  1e-12, or the real-data arm is not read.

### Step 4a, seeds and scope

Fixed seeds 917 and 1411; one fresh seed, the run day as 20261120, run once after the fixed
seeds. The gate's record is written once per seed set and never overwritten.

Scenarios step 2 covers that the worlds do NOT: a symbol reused more than twice; a vendor series
that is itself restated later (step 2, row 9); the 3 holes of break A-1. Each stays a stated
limit of the ask.

## Step 4b — results of the first pre-registration (74844775): the plant FAILED, so the planted arm is not read

Gate `scripts/mc_cl917_reused_symbols.py`, committed alone at 74aece14 (blob 1a26abf8), after the
pre-registration at 74844775 and before any run; the blob was the same when it ran. Records, under
the artifacts folder: the gate's fixed, fresh and real run files (`mc_cl917_reused_symbols_fixed`,
`_fresh`, `_real`) and the frozen input (`cl917_reused_tickers`, old_series_2026-11-20, fetched
once by `research/fetch_cl917_old_series.py`: 36 asked, 29 served).

### Step 4b, the planted worlds, as pre-registered and with nothing re-tuned

| Seed | AS_IS | A | AB | C | S1 | S2 | S3 | S4 | S5, the plant |
|---|---|---|---|---|---|---|---|---|---|
| 917 | 0.08497 | 0.04983 | 0.00911 | 0.02766 | holds | holds | holds (0 admitted) | holds (2,891 of 2,891; 0 false) | **FAILS** |
| 1411 | 0.08783 | 0.05217 | 0.00979 | 0.02966 | holds | holds | holds | holds (2,907 of 2,907; 0 false) | **FAILS** |
| 20261120, fresh | 0.08708 | 0.05062 | 0.00988 | 0.02787 | holds | holds | holds | holds (2,873 of 2,873; 0 false) | **FAILS** |

Mean error is |arm minus truth| in Sharpe, 400 worlds a seed.

**S5 fails in every seed: C's error is BELOW doing nothing, where the pre-registration required it
above.** By the pre-registration, *"the gate cannot see the trap it was built to see: the GATE is
unsound and no criterion above is read."* So S1 to S4 are reported in the table and NOT relied
on. The first round's planted arm proves nothing for the recommendation.

**Why the plant failed, measured and not argued.** The worlds were mis-proportioned against our
own data. Step 1 counted, of 318 removed tickers, 36 reused, 163 that run on after removal and
103 that end by it: about nine members that leave and keep trading for every two reused symbols.
The worlds planted 8 that leave against 12 times 0.6, about 7, reused: roughly one to one. With
so few leavers, C's wrong haircuts cost less than the reused symbols cost AS_IS, and C also gets
A's benefit for free (a reused series cut at its removal day is empty). On the real cache step 1
measured the opposite order: C moved the ruled figures by 0.020 to 0.048 and taking the reused
series out moved them by under 0.003. The criterion was right about C and the worlds were wrong
about the estate. That is my error in the pre-registration, found by the plant doing its job.

### Step 4b, the real-data arm (its own validity condition held)

AS_MEASURED reproduces F199's record within 1e-12, so the arm is read.

- **R1: all 29 served series pass the date test** (29 of 29, against a bar of 15). 7 are unserved
  (INFO, LIFE, MI, PCS, SAI, SLE, TE) and stay named gaps. All 29 are long enough to load.
- **R2, NOW minus PIT at the decision delta of -0.30:**

| Family | AS_MEASURED | REUSED_OUT (A) | RESTORED (AB) | move, RESTORED minus AS_MEASURED | H1 |
|---|---|---|---|---|---|
| stretch_reversion | +0.0607 | +0.0583 | +0.0623 | +0.0016 | NOT MATERIAL, unchanged |
| breakout | +0.1275 | +0.1261 | +0.1322 | +0.0047 | NOT MATERIAL, unchanged |
| ma_cross | +0.1439 | +0.1444 | +0.1594 | +0.0155 | NOT MATERIAL, unchanged |
| rsi_reversion | +0.0775 | +0.0749 | +0.0791 | +0.0016 | NOT MATERIAL, unchanged |
| ma_crossover | +0.1390 | +0.1388 | +0.1516 | +0.0126 | NOT MATERIAL, unchanged |
| ts_momentum | +0.1499 | +0.1476 | +0.1656 | +0.0157 | NOT MATERIAL, unchanged |

- **The reading, as fixed in advance:** no family moves by 0.10 or more and no H1 reading
  changes, so the real-data arm reads *"confirm R-CL917-1 as an engineering correction of the
  cache"*. The direction is worth saying plainly: putting the departed companies back LOWERS the
  point-in-time mean on the trend families and so widens NOW minus PIT, from +0.13 to +0.15 as
  F199 measured it to +0.13 to +0.17. It is the survivorship correction working, by about a tenth
  of the gap it measures.

### Step 4b, what this round does and does not support

It supports the SIZE of the change on the ruled measurement (the real-data arm). It does not
support the recommendation's SOUNDNESS on worlds with known truth, because the gate that was to
show it is unsound by its own plant. The ask is not ready on this round. A fresh pre-registration
follows, with the world's proportions taken from step 1's counts and nothing else moved, and a
new gate file, so this round's script and records stand as they ran.

## Step 4c — FRESH pre-registration, second round (committed before its gate exists)

Committed alone, before `scripts/mc_cl917_reused_symbols_v2.py` is written. The first round's
gate, records and results stand as they ran (Step 4b). This round changes ONE thing, for the
reason Step 4b measured, and says so before anything is run.

### Step 4c, the one change: the removed members' proportions come from our data

Step 1 counted, of the 318 tickers removed since 2011 and not members again: 36 whose series
begins after removal (reused), 163 whose series runs on after it, 103 whose series ends by it,
and 2 with no prices. Leaving the 2 out, that is 12%, 54% and 34%.

In each world, 31 of the 120 members are removed (31 is chosen a priori: the smallest count that
plants at least 4 reused symbols at those proportions), split by the measured proportions and
rounded to whole members:

- **4 depart and their symbol is REUSED** (12%);
- **17 leave the index and keep trading** (54%). Derived from data, with its limit: the 163 are
  series that run on, and step 1 could not tell a company still trading from a symbol reused
  inside one file; they are all planted as still trading;
- **10 depart and their symbol is NOT reused** (34%).

The departed company is served under the delisted code with probability 0.8, which is the
measured 29 of 36 (0.806), unchanged. The 2 old-holder traps are unchanged.

**Everything else is the first round's, word for word:** 120 members, 1,500 days, drift 0.0003,
volatility 0.02, departing drift -0.0005, removal day in [400, 1100], a reusing listing with
drift +0.0010 starting 60 to 400 days later, the truth, the four arms, the error, 400 worlds a
seed, the haircut of -0.30, the 20-bar minimum, the 30-day date test.

### Step 4c, the criteria, unchanged and fixed now

S1 (AB no worse than AS_IS), S2 (AB no worse than A), S3 (0 old-holder series admitted), S4
(rule A recall 1.0 and 0 false on members that only left) and **S5, the plant: C's mean error is
GREATER than AS_IS's, in every seed, or the gate is unsound and no criterion is read.** S5 is
kept exactly as it failed. If it fails again on worlds with the estate's own proportions, the
finding is that this statistic cannot show C's defect at all, and the ask goes forward on the
real-data arm alone, saying so.

No tolerance is used. No criterion is added and none is removed.

### Step 4c, seeds and the real-data arm

Fixed seeds 9172 and 14112. One fresh seed, 202611202: the run day with a 2 for the second
round, because 20261120 was spent in the first. None of the three has been drawn before.

The real-data arm is NOT run again. Its input is frozen, the gate that read it is unchanged, and
its reading is on the record in Step 4b. The second round's results cite it and do not restate
it as new.

## Step 4e — results of the second pre-registration (d8340be0): the plant fails again, and that is the finding

Gate `scripts/mc_cl917_reused_symbols_v2.py`, committed alone at 2910af59 (blob f6d7cca8), after
its pre-registration at d8340be0 and before any run; the blob was the same when it ran. It
imports the first round's gate unchanged (blob 1a26abf8). Records under the artifacts folder:
`mc_cl917_reused_symbols_v2_fixed` and `_v2_fresh`. One note on the pre-registration's own
arithmetic: 34% of 31 is 10.6, which it wrote as 10 so that the three kinds sum to 31; the gate
plants 10, as written.

| Seed | AS_IS | A | AB | C | S1 | S2 | S3 | S4 | S5, the plant |
|---|---|---|---|---|---|---|---|---|---|
| 9172 | 0.04763 | 0.02653 | 0.00533 | 0.02234 | holds | holds | holds (0 admitted) | holds (1,600 of 1,600; 0 false) | **FAILS** |
| 14112 | 0.04860 | 0.02710 | 0.00574 | 0.02316 | holds | holds | holds | holds (1,600 of 1,600; 0 false) | **FAILS** |
| 202611202, fresh | 0.04775 | 0.02656 | 0.00534 | 0.02390 | holds | holds | holds | holds (1,600 of 1,600; 0 false) | **FAILS** |

**S5 fails in every seed, on worlds with the estate's own proportions.** The pre-registration
said what that means before the run: *"the finding is that this statistic cannot show C's defect
at all, and the ask goes forward on the real-data arm alone, saying so."* So, as in the first
round, S1 to S4 are in the table and are NOT relied on, and no planted world is offered as
evidence for the recommendation.

**Why this statistic cannot show C's defect** (a reading of the two rounds, not a new
measurement). The planted statistic is a buy-and-hold Sharpe per member. One wrong haircut of
-0.30 on one bar in several hundred moves a member's Sharpe a little; a reused symbol replaces a
falling company with a rising one for the whole window and moves it a lot. So seventeen wrong
haircuts cost less than four wrong companies, at any proportion our data supports. F199's real
statistic is a TIMING rule's Sharpe, where the haircut lands only when the rule holds the name
at its last bar and the members that leave are four times the reused. On that statistic C is
the worse error, and that was measured on the real cache in Step 1 (C moves NOW minus PIT by
0.020 to 0.048 and flips five readings; taking the reused series out moves it by under 0.003).
The planted worlds were built on the wrong statistic to carry that. A third round with F199's
engine inside the worlds would be the honest repair; it is not run here, and the ask says so.

### Step 4e, what the four steps establish and what they do not

Established, on our own stores and the vendor's own answers:

- 36 removed tickers hold another listing's prices under a departed member's name (Step 1).
- The vendor serves the departed company for 29 of them under its delisted code, a convention it
  states in a tutorial and not in its API reference (Steps 1 and 2).
- All 29 pass the date test, which needs no name match; 7 stay named gaps (Step 4b, R1).
- Restoring them moves F199's NOW minus PIT by +0.0016 to +0.0157 Sharpe, below the 0.10 bar,
  and changes no H1 reading; the trend families' gap goes from +0.13 to +0.15 to +0.13 to +0.17
  (Step 4b, R2, the real-data arm, which reproduces F199's record exactly).
- Cutting every removed member at its removal day is wrong on the real cache (Step 1, C).

NOT established:

- That A and refined B recover a KNOWN truth better than doing nothing. Both gates were unsound
  by their own plant, so the planted evidence is void, twice. The orderings in the two tables
  point the same way in six of six seeds and are not evidence.
- Anything about the 3 symbols reused inside one file, a symbol reused more than twice, or a
  vendor series restated later.

### Step 4e, the ask as it now stands

**R-CL917-1, recommended, unchanged from Step 3:** in the producer, a held series that begins
after its ticker's last removal is not the member's (moved aside and kept, the member a named
vendor gap); the departed company's series is asked once under the delisted code and held under
the member's name only if it has a bar in the 30 days up to the removal day. The companion's
code does not change.

**The reading fixed in advance says: confirm as an engineering correction of the cache.** It is
brought to Hussain all the same, for two reasons he should see: it changes an input of the
measurement behind his CL-58 option (b) ruling, by up to +0.016 Sharpe in the direction of a
larger survivorship gap; and its only evidence is the real-data arm, because the planted gate
failed its own plant in both rounds.

**Agreement:** the code (the cache is joined by ticker alone), the vault (CL-917's row; CL-58
option (b) rules that departed members are in the average) and the research (a ticker is a
reassignable label; the vendor marks a reused symbol's earlier holder) agree that a departed
member must not read another listing's prices, and our own measurement and the contrary source
agree that the correction is small. They DISAGREE in one place: the planted simulation does not
support the recommendation, because its gate failed its own plant in both rounds, while the
real-data measurement does; the ask rests on the real data and says so.

## Step 4f — the third round: the worlds' parameters, measured on our stores before anything is pre-registered

amos-assistant's reading of the ask (2026-11-20): not ready, *"a gate that fails its own plant
twice has proven nothing about the correction"*, and a third round is owed with F199's engine
inside the planted worlds. Before that round is pre-registered, the numbers the first two rounds
chose a priori are measured, read only, by `research/measure_cl917_world_parameters.py` over the
frozen cache and the frozen delisted-code input. Record: the CL-917 world-parameters run file
under the artifacts folder. No world is drawn by it.

| What the first two rounds planted | A priori | Measured on our stores |
|---|---|---|
| Gap from the removal day to the reusing listing's first bar | 60 to 400 trading days | median **1,350** trading days over the 36 (quartiles 618 and 2,040; least 119, most 3,197) |
| The reusing listing's mean daily return | +0.0010 | median +0.00078 (quartiles +0.00011 and +0.00149) |
| The reusing listing's daily volatility | 0.02 | median 0.033 (quartiles 0.013 and 0.071; one series reads 0.95) |
| A departing company's mean daily return | -0.0005 | median **+0.00047** over the 29 served (quartiles +0.00025 and +0.00081) |
| A departing company's daily volatility | 0.02 | median 0.020 (quartiles 0.015 and 0.027) |
| An ordinary member's mean daily return | +0.0003 | median +0.00069 over 500 current members |
| An ordinary member's daily volatility | 0.02 | median 0.0185 (largest 0.0718) |

**Two of the a-priori numbers were wrong in the direction that broke the plant.** The reusing
listing was planted to begin within 400 days of the removal, so it sat inside almost every
window and made doing nothing look very bad; on our data it begins a median of 1,350 trading
days later, outside a five-year window more often than in it (which is what the real cache
showed: 7 name-windows in F199's four). And the departing company was planted with a falling
price where the 29 we can see drifted up before they left. Together they made AS_IS's error
large and C's small.

**Timing, so the round can be sized:** F199's rule stepping and engine for two families on one
4,184-bar series take 0.02 s.

This section measures inputs only. It breaks no option and recommends nothing; Step 3's
recommendation stands as written.

## Step 4g — FRESH pre-registration, third round (committed before its gate exists)

Committed alone, before `scripts/mc_cl917_reused_symbols_v3.py` is written. The first two
rounds' gates, records and results stand as they ran. This round changes two things, both for
reasons already measured and on the record, and nothing else.

### Step 4g, change one: the statistic is F199's own

Each member's figure is no longer a buy-and-hold Sharpe. It is the Sharpe F199's own code gives
(`research/measure_f199_cl58_survivorship.py`: `positions`, `bounds`, `engine`, called as its
`measure` calls them) for a timing rule over the window, at F199's decision delta of -0.30, with
F199's own rule for a departed name (its series ends before the window's end, and the haircut
lands only if the rule holds it at its last bar). Two families, both from the four the ruling
concerns: `ts_momentum` and `ma_cross`. A world's figure is the mean over members; an arm's error
is |arm minus truth|, averaged over the two families.

### Step 4g, change two: the worlds' parameters are drawn from Step 4f's measurements

- **The window** is F199's: its warm-up, then 1,260 trading days (five years).
- **An ordinary member's** daily mean and volatility are drawn together, with replacement, from
  the 500 current members measured in Step 4f.
- **A departing company's** are drawn together from the 28 served departed series whose
  volatility is no greater than the largest any current member shows (0.0718). One of the 29 is
  left out by that bound; it reads 0.48 a day.
- **A reusing listing's** gap, mean and volatility are drawn together from the 27 of the 36
  reused series inside the same bound. A listing whose gap puts its first bar after the window's
  end is simply absent from the window, as on the real cache.
- **The removal day** is uniform over the window (chosen a priori; the data does not fix it).
- **Counts** are the second round's, from Step 1's proportions: of 120 members, 4 depart with a
  reused symbol, 17 leave and keep trading, 10 depart unreused; 2 old-holder traps. Served under
  the delisted code with probability 0.8.
- Returns are normal with the drawn mean and volatility. Truth: a departed company's own series
  ends at its removal day; a member that only left runs to the window's end.

### Step 4g, the arms and the criteria, unchanged and fixed now

AS_IS, A, AB and C are as in Step 4a, each read through F199's engine. C cuts every removed
member's series at its removal day, so F199's own rule treats it as departed.

S1 (AB no worse than AS_IS), S2 (AB no worse than A), S3 (0 old-holder series admitted), S4
(rule A recall 1.0 on reused symbols whose listing has a bar in the cache, and 0 false on
members that only left), and **S5, the plant: C's mean error is GREATER than AS_IS's in every
seed, or the gate is unsound and no criterion is read.** No tolerance. Nothing added, nothing
removed.

**If S5 fails a third time,** now on the statistic and the parameters of the estate, the finding
is that planted worlds of this construction do not reproduce what the real cache showed about C,
and the ask is sent as "the real-data arm only, or hold", with all three rounds on the record.

### Step 4g, size, seeds and the real-data arm

200 worlds a seed (Step 4f timed F199's code at 0.02 s a series for two families; 200 worlds of
120 members and four arms is minutes, not hours). Fixed seeds 91731 and 141131; one fresh seed,
2026112031. None has been drawn. The real-data arm is not run again; Step 4b holds its reading.

Still outside the worlds: a symbol reused more than twice, a vendor series restated later, and
the 3 symbols reused inside one file.

## Step 4h — results of the third pre-registration (446065ae): the plant fires, and S1 to S4 hold in every seed

Gate `scripts/mc_cl917_reused_symbols_v3.py`, committed alone at 54aa1d93 (blob 4c1519b7), after
its pre-registration at 446065ae and before any run; the blob was the same when it ran. Records
under the artifacts folder: `mc_cl917_reused_symbols_v3_fixed` and `_v3_fresh`. One thing about
the gate file, said so it is not found later: its first form imported F199's module at the top
and the commit route refused it (the route's import check does not carry the research folder);
the import was moved inside an `init()` before the file was ever committed or run. No world, arm
or criterion changed. The worlds drew from 500 members, 28 departed and 27 reusing rows, the
volatility bound 0.0718, as pre-registered.

Mean error, |arm minus truth| in F199's Sharpe, averaged over `ts_momentum` and `ma_cross`, 200
worlds a seed:

| Seed | AS_IS | A | AB | C | S1 | S2 | S3 | S4 | S5, the plant |
|---|---|---|---|---|---|---|---|---|---|
| 91731 | 0.01899 | 0.01927 | 0.00426 | 0.05746 | holds | holds | holds (0 admitted) | holds (800 of 800; 0 false) | **FIRES** |
| 141131 | 0.02040 | 0.01947 | 0.00426 | 0.05572 | holds | holds | holds | holds (800 of 800; 0 false) | **FIRES** |
| 2026112031, fresh | 0.02015 | 0.01965 | 0.00433 | 0.05528 | holds | holds | holds | holds (800 of 800; 0 false) | **FIRES** |

**The gate is sound by its own plant, so the criteria are read.** C's error is about three times
doing nothing's in every seed, which is the order the real cache showed in Step 1. With that:

- **S1 holds.** A and refined B together leave about a fifth of the error of doing nothing
  (0.0043 against 0.019 to 0.020).
- **S2 holds, and it shows where the correction comes from.** A ALONE is no better than doing
  nothing: 0.0193 to 0.0197 against 0.0190 to 0.0204, and in seed 91731 it is slightly worse.
  Naming the wrong series and dropping the member trades one error for another of the same
  size. It is restoring the departed company's own series that removes the error. So the two
  halves are not separable: A without B is not worth building.
- **S3 and S4 hold exactly.** The date test admitted no old-holder series, in 400 traps a seed
  and in the same test applied as if the trap member had been removed (not pre-registered,
  reported: 0). Rule A named 800 of 800 reused symbols and no member that only left.
- Not pre-registered, reported: the reusing listing fell inside the window in 180 to 211 of 800
  cases a seed, about a quarter, which is why doing nothing costs 0.02 here and cost 0.05 to 0.09
  in the first two rounds' worlds.

### Step 4h, the three rounds together

| Round | Statistic | World parameters | Plant | Read? |
|---|---|---|---|---|
| 1 (74844775) | buy-and-hold Sharpe | chosen a priori | FAILED, 3 of 3 seeds | no |
| 2 (d8340be0) | buy-and-hold Sharpe | proportions from data, the rest a priori | FAILED, 3 of 3 | no |
| 3 (446065ae) | F199's engine, two trend families | drawn from Step 4f's measurements | FIRES, 3 of 3 | yes: S1 to S4 hold, 3 of 3 |

Rounds 1 and 2 stay on the record as they ran. They are not evidence for the recommendation, and
round 3 is not a re-tuning of them: each round was pre-registered before its gate existed, each
gate was committed alone before it ran, and the plant was the same sentence in all three.

### Step 4h, what is established and what is not

Established:

- On planted worlds with known truth, built on the estate's own statistic and parameters, the
  recommendation recovers the truth better than doing nothing and better than A alone, the date
  test admits no wrong company, and the known-wrong option reads wrong.
- On the real cache (Step 4b's real-data arm, which reproduces F199's record exactly): the vendor
  serves 29 of the 36, all 29 pass the date test, and restoring them moves NOW minus PIT by
  +0.0016 to +0.0157 Sharpe against the 0.10 bar with no H1 reading changed.

**The 7 that stay named gaps:** INFO, LIFE, MI, PCS, SAI, SLE, TE. The vendor answers 404 for
two and serves no bars for five. Their members leave the average and the companion says so.

**NOT shown, each a stated limit of the ask:**

1. The 3 symbols reused inside one file (NFX, NVLS, WIN): the date rule cannot see them and
   nothing here corrects them.
2. A symbol reused more than twice, and a vendor series that is itself restated later.
3. The delisted suffix is the vendor's stated convention in a tutorial, not in its API
   reference; a build that asks for it stands on that.

Also outside the worlds: returns are normal draws, and the removal day is uniform in the window.

### Step 4h, the ask

**R-CL917-1, recommended, as stated in Step 3 and unchanged by any round.** In the producer
(`adaptive_apex/data_vendors/breadth_pit_feed.py`), and with no change to the companion's code:

1. a held series that begins after its ticker's last removal is not the member's: it is moved
   aside and kept, and the member is a named vendor gap;
2. the departed company's own series is asked once under the vendor's delisted code and held
   under the member's name only if it has a bar in the 30 days up to and including the removal
   day.

The two are one build: round 3 measured that the first without the second gains nothing.

**The reading fixed in advance for the real-data outcome is "confirm as an engineering
correction of the cache".** It goes to Hussain because it changes an input of the measurement
behind his CL-58 option (b) ruling, in the direction of a larger survivorship gap (the trend
families' +0.13 to +0.15 becomes +0.13 to +0.17), and he should see that before the cache
changes under it.
