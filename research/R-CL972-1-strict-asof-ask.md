# R-CL972-1 — what the ruled "strict as-of leg" of the PIT replay is to build, now that our stores cannot hold first prints for history

Session A1, worktree wt-A1, cluster F199-PIT-REPLAY-PROOFS, row CL-972 (K05/evidence). Started
2026-11-29. The route, the first measurement and the finding are in
`research/R-F199-pit-replay-proofs.md` Part 7 (commit 17c86e30); this note carries the four steps.

**Four-step: step 1 of 4**

**The ruling the ask is about.** Ledger note 905f4bc5, decision 3, taken as recommended (*"yes for
items 12"*): *"A strict as-of leg for the PIT replay. Recommend yes, record-only. The replay is live
(67 rows) but reads today's series, so the verdict-change share cannot be measured. (S1-2)"*. The
question it serves, LF01.10 (`governance/question_register/families/LF01.json`): *"rerun with
strictly as-of data (delisted names included, prices as first published, corporate actions applied
only from their effective date). How much of the result survives?"*

**The dependency to break every option against (amos-assistant, 2026-11-29).** R-CL984-1, A11's
ask now with Hussain (`research/R-CL984-daily-field-alternation.md` sections 12-14), recommends
(c1): `adjusted_close` for every non-US equity, everywhere. Its alternatives are (c2), raw
`close` everywhere, and (c3), (c1) plus one reader.

## 1. Step 1 — each option broken ALONE on our stores (2026-11-29, session A1)

### The measurement every option is broken against (corrected)

`research/measure_cl972_first_print_coverage.py`, run 2, records
`artifacts/cl972_first_print_coverage/run2_lag{3,7,14}.json`, over all 201 rows of the live
`data/trials/pit_replays.jsonl`, each window bar classed against its cache file's vintage ledger.

**Run 1 (17c86e30) was wrong and is corrected here.** Its two "complete" rows were VIPS.US
windows starting in 2023. Run 1 called a bar FIRST_PRINT when it reached the ledger after the
ledger's first row, so a file backfilled later had its old bars read as first prints, although
we first saw them years after they were published. Run 2 counts a bar as a candidate first print
only if the ledger FIRST saw it within L calendar days of its own date. L is chosen a priori: 7
days (a weekend, a market holiday and two to six fetches a day, with margin), with 3 and 14 run
as sensitivity. Any other bar is PRE_LEDGER (in the ledger's first row) or SEEN_LATE.

| Class (share of 578,516 window bars) | L = 3 | L = 7 | L = 14 |
|---|---|---|---|
| PRE_LEDGER: first print never recorded | 90.6% | 90.2% | 89.0% |
| SEEN_LATE: first seen more than L days after its date | 3.2% | 2.8% | 2.5% |
| RESTATED_LOST: seen in time, year restated since, nothing kept | 3.5% | 4.0% | 4.9% |
| FIRST_PRINT: seen in time, never restated | 2.7% | 3.0% | 3.6% |
| **Rows whose whole window is as-of** | **0 of 201** | **0 of 201** | **0 of 201** |

What restated the lost bars, at L = 7: CORRECTED 16,226 (70%), BACK_ADJUSTED 7,008 (30%),
RESPANNED 47. The year is the ledger's grain, so a restated year may hold bars that did not move:
these figures err toward lost, never toward first print. Not one replay row can be replayed
strictly as-of on what the estate holds.

### (a) Build the leg as ruled, record-only: per-row coverage, and an as-of replay and verdict only where coverage is complete

**Broken.** Today it yields 0 verdicts in 201 (table). Going forward, `series/kept_blocks.py`
(R-F14L-1, 3096c90a, PROVISIONAL) keeps each replaced year once the release carries it, which
turns RESTATED_LOST into RESTATED_KEPT. But it cannot create first prints for bars published before
it ran. A judged window is the last quarter of a multi-year span (`holdout_reservation`, §46.9
25%; the measured windows start 2017-2025), so a window becomes wholly first-print only once every
one of its bars arrived after adoption. **The earliest is about the window's own length after
adoption: years for a daily window, weeks for a short intraday one.** Intraday is also excluded
from keeping (`KEEP_SUFFIXES` is daily and OHLCV only; 72% of the measured bars are intraday), so
an intraday bar later CORRECTED stays lost even after adoption. **What (a) still delivers:**
per-row coverage on every replay, which is itself the measurement LF01.10's stop rule asks for
(*"every source feeding an admitted strategy has an as-of verdict"*), and never a restated value
passed off as a first print.
**Against R-CL984-1:** under (c1) or (c2) alike, (a) reads whatever field the file holds, so its
coverage does not move. A field flip (CL-984's own finding) is a whole-file RESPANNED or
BACK_ADJUSTED vintage, which (a) counts as restated, correctly.

### (b) (a) plus a raw-close and corporate-action path, so a dividend's back-adjustment stops counting as lost

**Broken on two counts.** First, the ceiling: back-adjustment is 30% of the lost bars (7,008 of
23,281 at L = 7, about 1.2% of all window bars), and CORRECTED (70%) is a vendor changing a
value, which a raw field suffers as well. Even complete success moves FIRST_PRINT from 3.0% to
about 4.2%, and still 0 rows. Second, it needs a store the estate does not have: raw close
captured at first publication, plus a corporate-action ledger with effective dates. The daily
files hold one field (the sidecar's `field`, `adjusted_close` for AAPL_US_daily). The nearest
module is `adaptive_apex/runtime/corporate_actions.py` (found by `tools/capability_inventory.py
--check "corporate action"`, this session). It ATTRIBUTES a move to an action registered from
reference data (`build_default_registry`), and by its own docstring it *"does **not adjust the
price series**"*. It is a seam for (b), but it is not an effective-dated action ledger over the
replayed universe. How many of the 201 replays' instruments it carries is owed in step 3.
**Against R-CL984-1:** (b) pulls against (c1). Under (c1) the raw field would have to be fetched
and kept as a SECOND series beside the adjusted one. Under (c2) the raw field is already what
non-US files hold, so (b) needs only the action ledger for those, but US files stay adjusted. If
(b) were chosen, the two asks would need ruling together.

### (c) A vendor point-in-time (as-first-published) dataset for history

**Broken on our stores.** Nothing here can hold or check one. No module reads a vendor vintage,
and the one vendor in use (EODHD, `vendor` on every ledger row read) serves a current series. Its
cost is a spend and is **UNKNOWN** here: a figure needs a primary source and is owed in step 2,
or the option goes to Hussain without a price. Scope: the measured windows cover 201 replays
over US and non-US equities, FX and crypto, daily and intraday, so a point-in-time set covering
only US daily equities would cover a fraction of them (that fraction is owed in step 3).
**Against R-CL984-1:** independent of the field ruling. A point-in-time set carries its own field.

### (d) Record coverage only, and retire the verdict-change share as unmeasurable for history

**Broken against LF01.10.** The question stays open with no route to an answer, and S1-2's
evidence trail (*"S1-2's evidence trail needs a replay on the bars the judge actually saw"*, the
CL-972 row's own words) keeps its gap. It is also (a) without the as-of replay, so (a) dominates
it, unless the as-of replay costs something (a second engine run per judged cell). That cost is
owed in step 3 from the CL-721 replay's own timing.
**Against R-CL984-1:** independent.

### What step 1 found that no option fixes

The obstacle the ruling named ("reads today's series") is not the one that binds: the replay
already reads exactly the judged bars, inside the judge's act. **Ninety percent of the history
any window covers was never recorded as first published, and no build on our stores can recover
it.** Any option except (c) answers LF01.10 only for bars published after the build lands.
