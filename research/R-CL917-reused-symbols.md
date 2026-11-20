# R-CL917 — reused symbols in the point-in-time breadth cache: what to do about them

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-917. A
four-step investigation toward ONE ask, sent by amos-assistant's word of 2026-11-20: the fix
shape for the reused symbols *"comes as an ask after its four steps"*. Nothing here is built and
nothing is ruled. The fix would change A1's companion (`adaptive_apex/research/pit_companion.py`)
and stands beside Hussain's CL-58 option (b) ruling, so it is his to rule.

**Four-step: step 1 of 4**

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
