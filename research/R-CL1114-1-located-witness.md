# R-CL1114-1 — small corporate-action records on intraday series: a located witness step, or the raw jump served (four steps)

Session A7, F70-DATA-GAP-OPEN-ITEMS, row CL-1114, 2026-12-11. Built on A3's measured input
`research/R-CL1114-reach-measured.md` (f9b9bc66), read whole before this note was written; its
scripts are in `research/cl1114/`. Read-only on the live cache throughout (argv = the live repo
root); nothing here writes a store.

## 1. Route (R4)

**The claim (the row, vault `05-build/open-items.md` CL-1114):** *"For non-US daily series the split
witness is always None, so the noise rule decides alone: a large split is refused when its day also
moves beyond 2 sigma, and small splits (5:4, bonus issues) are never applied, so the raw jump is
served."* File `adaptive_apex/data_vendors/split_records.py`, `adjusted_daily_witness`: *"None for a
daily series (it IS the daily series)"*; `adaptive_apex/series/split_adjust.py`, `_noise_reading`:
*"if z is None or z < NOISE_K or abs(e) < NOISE_MIN_LOG: # condition 3"*.

- Step 1 (our cached data): A3 measured it (R-CL1114-reach-measured §1-§2) and this note re-measured
  every option (§5).
- Step 2 (the docstring): `market_data.split_adjustment` says *"A daily series read on the vendor's
  ADJUSTED close is adjusted by definition: a record applied to it can only write a false jump ...
  Never touched."* Since ledger addendum 1542 item 19 (`NON_US_ADJUSTED_DEFAULT = True`), a non-US
  equity's default daily field is `adjusted_close`, so **the row's named locus (non-US DAILY) is
  closed on the default path by another mechanism**: the noise rule is never reached there. The row
  and the code disagree because the row was measured on a synthetic `witness=None` call, not on the
  read path (R4 (a): the contradiction is the finding; the row's mechanism is real, its locus moved).
- Step 3 (provenance and its scope): `WITNESS_MIN_LOG = 0.1` is *"chosen a priori: the vendor's
  adjusted daily series is also DIVIDEND-adjusted ... below a 1.105 ratio the witness could read a
  dividend as a split, and the record falls back to the noise rule"*. Its scope is the WINDOWED
  shift reading (`witness_shift`, 5 days each side); it says nothing of what the fallback does with
  the record. The fallback `NOISE_MIN_LOG = log 1.5` cannot apply anything below a 1.5 ratio. So
  below 1.105 **no reading on the intraday path can apply a record at all** - declared nowhere as a
  limit. R4 (c): the threshold explains why the witness was not consulted; it places no bound on what
  is then served.
- Step 4 (consumers): every intraday read goes through `market_data._split_adjusted`
  (`get_intraday` and the cached-read sites, `market_data.py` 1350, 1432) and `series/presample.py`
  489; the creation loop hunts intraday cells.
- Step 5 (the store of what happened): A3's `measure_served.out.json` - the served series carries the
  raw jump on AI.PA, 068270.KO, CNQ.TO, 2359.HK 1h (-0.0953 vs -0.0953 and so on).

**The step that answered:** 5, with step 2 moving the locus. The defect claim SURVIVES on intraday
series (`.US` and non-US) and is closed on non-US daily by addendum 1542 item 19.

## 2. What exists

`tools/capability_inventory.py --check dividend` (22 modules; none caches a dividend record per
symbol; `data/cache` holds no dividend file - measured, `ls data/cache | grep -ic div` = 0) and
`--check "split witness"` (no module beyond `series/split_adjust.py`). The three readings that exist:
`witness_shift` (windowed, `|e| >= 0.1` only), `witness_shift_at_seam` (CL-243, when the windowed one
cannot read), and `_noise_reading`. Placement on a bar needs `WITNESS_PLACE_K` (8) of the bar's own
robust sd. Nothing reads the witness's ONE-SESSION step at the record date.

## 3. Differential

- **G1 - the witness threshold is the gap** (lower `WITNESS_MIN_LOG`): separated by measurement -
  with it at 0, 11 of 40 raw-served records APPLY and 22 read NOT_THE_RATIO by the witness, because
  bar placement (`WITNESS_PLACE_K` x the bar's sd) refuses a split smaller than the intraday noise
  (§5, O1). G1 is part of the gap, not all of it.
- **G2 - no reading places a small record by DATE**: the day is provable (A3 §3: the one-session step
  of q equals the log factor to 0.004 on every in-span sub-0.1 record but one); the BAR is not, below
  8 sd. The data separate G1 from G2: O1 moves 11 of 40, a date-placed step reading moves 37 of 40.
- **G3 - the vendor's intraday is sometimes adjusted** (so serving raw would be right): refuted on our
  stores - on every one of the 40 records the step at D equals e within tolerance on 37, and an
  adjusted series has no step there.

## 4. Gap (R3), classification, pre-mortem

**Gap:** the intraday read path has no reading that can apply a corporate-action record smaller than
a 1.105 ratio, or a larger one whose bar cannot be placed in the bar noise; such a record is served
RAW - a false return of 2% to 18% on the record date (measured: 40 record-series in span, §5), on
series the creation loop hunts. Today the system serves the raw jump with verdict UNDISCRIMINATED or
NOT_THE_RATIO, and nothing downstream sees it.

Beside it, two latent gaps with no new number (built with this row, §5 L1, L2):
- **L1** `split_adjustment` keys its "never touch" guard on `default_field(symbol)`, not on the field
  actually read: a caller naming `close` for a non-US equity (`get_daily`'s `foreign` path) is served
  the raw close with no split reading at all.
- **L2** `adjusted_daily_witness` reads `{safe}_daily.csv` without its sidecar: a file holding `close`
  would be taken as the ADJUSTED witness and read a raw intraday split as ALREADY_ADJUSTED.

**Classification:** a NEW NUMBER in a decision path (a new reading, with its tolerance and
dominance window), not money, a venue order, the universe or compliance. Four steps, then built
PROVISIONAL under R-CL1114-1 (Hussain's direction 0766b79b, 2026-12-01: a ruling never parks a
build). L1 and L2 move no number: built as fixes.

**Pre-mortem (assume it failed in a month):** (a) a dividend on the record's own date put the step
inside tolerance on an ALREADY-ADJUSTED series and the reading applied a false jump; (b) a misdated
record sat a session from a dividend and the step of the dividend was read; (c) a series with an
after-hours print of the post-split price put the jump on D-1, and the date placement wrote a second
seam; (d) robust sd of zero (the last bar equals the official close every day) let any step stand
`WITNESS_PLACE_K` sd, so only tolerance and dominance decide.

**Four-step: step 1 of 4**

## 5. Step 1 — each option, broken alone on our stores

**Measured** (derived from data, 2026-12-11, the live cache `data/cache` and `data/cache/splits`,
read-only; `research/cl1114/measure_options.py`, output `research/cl1114/measure_options.out.json`;
`research/cl1114/measure_latent.py`, output `research/cl1114/measure_latent.out.json`):
739 intraday series (1h, 15m) with split records, every one with a witness; 252 records in span.
HEAD (O0): APPLIED by witness 201, UNDISCRIMINATED by noise 38, DISAGREES 5, ALREADY_ADJUSTED 6,
NOT_THE_RATIO 2 (one by noise, one by witness). **40 records are served raw.**

**O0, status quo (raw served, verdict recorded).** Breaks: 40 record-series serve a false return of
|e| = 0.020 to 0.182 (and 1093.HK 1h a 1.6 ratio, -0.47, refused NOT_THE_RATIO by noise, no
witnessed sessions before it to read). Small N is not the defence it looks: AI.PA, 068270.KO and
AIQUY.US repeat every one or two years, so a long hunted series carries several.

**O1, `WITNESS_MIN_LOG` lowered to 0, nothing else changed.** On the 40: APPLIED 11, NOT_THE_RATIO
by witness 22 (placement refused: the split stands fewer than 8 of the bar's sd), UNDISCRIMINATED 6
(the 5-day windows hold another step: IBM.US, KAOOY.US, ULVR.LSE), NOT_THE_RATIO by noise 1.
It moved **0** records HEAD already decided. Breaks: 29 of 40 still served raw; the windowed shift
is the reading `WITNESS_MIN_LOG`'s own provenance says a dividend can fake, and it is the one O1
widens.

**O2, the LOCATED step, placed by date.** q_d = log(last bar of day d / witness close d); at D (the
first witnessed session on or after the record) the step q_D - q_(D-1). Reads RAW when |step - e| <=
`WITNESS_TOL` x |e|, |step| >= `WITNESS_PLACE_K` x the robust sd of the `SIGMA_BARS` steps before D,
and |step| is the largest within +-`MATCH_WIN` sessions; ADJUSTED when |step| <= `WITNESS_TOL` x
|e|; else undecided (served as HEAD serves it). Consulted ONLY where HEAD leaves the record raw.
On the 40: RAW 37, UNDECIDED 2 (068270.KO 2020-12-29 on 1h and 15m: step -0.0358 against e -0.0198,
81% off, and only 2.5 sd), no reading 1 (1093.HK: fewer than `MIN_RETURNS` witnessed sessions
before D). Every RAW step was dominant in its window. Breaks: (i) the robust sd is 0 or under 1e-5
on 21 of the 37 (the last bar IS the official close), so the K-sd test is vacuous there and
tolerance plus dominance decide alone; (ii) on non-record days, 3,536 q-steps stand 8 sd and >= 0.01
(median 0.019, 90th percentile 0.057; 74% negative - the sign of an ex-dividend, -yield, and of a
forward split): **a dividend on a record's own date, on a series that was already adjusted, is the
same data as a raw split of that size** - none on our stores (every intraday series measured is raw;
G3), so it must be planted; (iii) placement by date assumes the jump falls between D-1's last bar
and D's first - an after-hours print (SMERY.US, 2026-06-22 20:00, `WITNESS_GAP`'s provenance) breaks
it, and must be planted.

**O3, cut the series after its latest undecided record (CL-243's hold, made permanent).** 22 series
would be cut, losing 324,270 of 540,176 bars (60%); AI.PA would keep only bars from 2026-06-08.
Breaks: it refuses four or more years of correct data to avoid one 2-10% seam; and it is permanent
where CL-243's hold ends by itself (`_primary_waits`).

**L1, the guard keyed on the field read.** Reach today: zero production callers name `close` for a
non-US equity (A3 §4, re-read: `grep -rn "field.*close" adaptive_apex scripts config` names only
`adjusted_close`). One option: pass the field read into `_split_adjusted`; an unnamed reader keeps
the default. Break: a cached file served to a no-field reader is the declared field
(`stale_field` re-fetches a mismatch), so only the `foreign` path can carry another field.

**L2, the witness checks its sidecar.** **A3 §4's "none has an intraday series" is wrong on the
stores:** HSBA.LSE (1h), ISDE.LSE (1h, 15m) and SGLN.LSE (1h) hold daily files of field `close` AND
intraday series. Reach today is still zero: none has a split record inside its intraday span
(HSBA.LSE's newest is 1999-07-05; the other two have none). One option: no witness where the
sidecar names another field (the record falls to HEAD's other readings). Break: a sidecar absent or
unreadable - read as HEAD reads it (`_field_changed` returns False then), stated.

**Four-step: step 2 of 4**

## 6. Step 2 — every source in full text, graded

Read in this run by the `research-leg` agent (2026-12-11) at the depth stated; nothing carried over
from another note unread. `research/R-CL243-split-witness-window.md` grades the same EODHD pages B
and is consistent with them; it is cited as our own earlier reading, not as a source.

### Sources used

| Grade | Source | URL | Read at | Finding, verbatim, and its scope |
|---|---|---|---|---|
| B (EODHD sells the data) | EODHD, Intraday API documentation | https://eodhd.com/financial-apis/intraday-historical-data-api | full page | *"Intraday bars are raw OHLCV values only – the response has no adjusted_close field"*; *"EODHD does not retroactively adjust historical intraday prices for later stock splits or dividends"*. Scope: silent on how spin-offs, bonus issues and stock dividends are recorded. |
| B (EODHD sells the data) | EODHD, EOD API documentation | https://eodhd.com/financial-apis/api-for-historical-data-and-volumes | full page | *"adjusted for both splits and dividends"*; *"Adjusted closes are recomputed, not stored"*; *"Every new dividend re-scales the whole history behind it"*. Scope: silent on spin-offs. |
| B (EODHD sells the data) | EODHD, Methodology | https://eodhd.com/help/methodology | full page | *"Adjusted values are calculated with the CRSP methodology"*; *"adjusted_close is recalculated across the whole history every time a new split or dividend is added"*. Scope: daily only. |
| B (Yahoo sells data products and advertising) | Yahoo Help, "What is the adjusted close?" | https://help.yahoo.com/kb/SLN28256.html | full page | *"the pre-dividend data is multiplied by (1-0.08/24.96) = 0.9968"*; *"In a 2 for 1 split, the pre-split data is multiplied by 0.5"*. Scope: Yahoo's data; a second-hand statement of the CRSP method. |
| B (Databento sells the data) | Databento, "Adjustment factors" | https://databento.com/docs/datasets/adjustment-factors | full page | bonus issues carry their own code (*"13 \| Bonus (same class)"*); prices multiplied ~~*"for all dates before the ex-date"*~~ *(dated 2026-12-22, raw read: a paraphrase; the page says "Multiply all historical prices, up to but not including the ex_date , by the factor", the same rule)*; *"Be prepared for corrections to come through, at a later date, in the form of rescinded adjustment records"*, which *"can happen years after the `ex_date`"*. Scope: Databento's file, not EODHD's. |
| B (Daloopa sells the data) | Daloopa, "Adjustment Factors" | https://docs.daloopa.com/docs/adjustment-factors | full page | a spin-off is its own factor type, *"Spinoff or distribution of another entity's shares"*, scaling the parent's history by the value that left; the factor *"never applies on the ex-date itself"*. Scope: this vendor only. |
| B (measured against CRSP; the author sells nothing - the scale has no slot for that, flagged) | Gow, I.D. (2025), "Stock returns on Yahoo Finance" | https://iangow.github.io/notes/published/yahoo-returns.html | full text | Yahoo's adjusted series implies r_t = c_t/(c_{t-1} - d_t) - 1, *"unorthodox rather than simply wrong"*, against CRSP's (c_t + d_t)/c_{t-1} - 1. Scope: one stock, dividends only. |
| C (QuantConnect sells a platform; one forum thread) | QuantConnect forum (2022), "GOOG split problem" | https://www.quantconnect.com/forum/discussion/14008/goog-split-problem/ | full thread | staff: *"we found the underlying issue in the integration to one of our data providers"*. Scope: one wrong split record, cause unconfirmed. |
| C, **argues the other way** (not peer-reviewed) | Norton, V. (arXiv 1105.2956) | https://ar5iv.labs.arxiv.org/html/1105.2956 | full text | adjusted closes *"because of missing dividends, these prices may be inaccurate"*; *"Yahoo! FINANCE would have you believe that SHY lost money in December 2007"*; recommends computing your own adjustments from issuer distribution data. Scope: one ETF, a missing dividend. It argues against trusting the vendor's adjusted series as a witness at all. |

### NOT USED (not reached in full text)

- Ince, O.S. and Porter, R.B. (2006), J. Financial Research 29(4) - abstract only, NOT USED
  (https://ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html). Not used for misdated splits.
- CRSP's own CFACPR guide - the copies reached were binary PDFs that did not extract. **CRSP's spin-off
  factor is not sourced first-hand in this note.**
- Grinblatt, Masulis and Titman (1984); Graham, Michaely and Roberts (2003) - no text reached.

**No A-grade source was reached in full text.** The decision therefore rests on our own measurement
(§5, grade D in the estate's figure scale) shaped by B; nothing leans on C.

### What the sources say, read against step 1

1. Under the backward CRSP-style method EODHD states, log(raw / adjusted) on day d is the sum of the
   log factors of every event after d, so **the one-session step at D is the whole event factor on D**
   and a later recomputation moves both sides of D equally. This is why §5's steps match e to 1e-4 on
   most records, and why the windowed reading (O1) is the worse instrument: its windows collect other
   events' steps (IBM.US, KAOOY.US, ULVR.LSE).
2. **The dividend confound is real and sized by the sources:** a cash dividend on D adds
   log(1 - D/C_{d-1}) to the step (Yahoo). On a RAW intraday series the step becomes e + log(1 - y),
   which leaves the tolerance for small e and the record undecided (served as HEAD serves it).
   068270.KO 2020-12-29 is exactly this: step -0.0358 against e -0.0198. On a series ALREADY adjusted
   for splits but not dividends, a dividend of y close to |e| on D is the same data as a raw split.
   EODHD says its intraday is never adjusted (B), and §5 found no such series; it is planted in step 4.
3. **Spin-offs:** the vendors (Daloopa, B) price a spin-off as a value ratio. If EODHD records it as a
   "split", the daily witness carries the vendor's factor, and the step confirms the vendor's record,
   not the market's value. Applying it makes the intraday series the SAME quantity as the adjusted
   daily series the judge reads (`default_field` adjusted_close), which is the consistency this read
   path exists for. HON.US, BDX.US, IBM.US and MRK.US in §5 are spin-offs.
4. **Rescinded and misdated records** (Databento, B; QuantConnect, C): a wrong date moves the step off
   D; dominance within +-`MATCH_WIN` and the tolerance refuse a step that is not at D. A record
   rescinded years later is re-read on every read (`adjust` is a pure function of the cached
   records), so a rescission lands by itself at the next refetch of the record file.
5. Norton (C, the other way) is the reason the step reading is consulted ONLY where HEAD serves the
   raw jump: it never replaces a reading HEAD already decides.

## 7. Step 1 — the refinement step 2 raised, O2′, broken alone on our stores before step 3

Step 2 §6 item 2 raises one option §5 did not break: **O2′ = O2, refused on any series where another
record reads ALREADY_ADJUSTED by the witness** (the only evidence a series carries of being
split-adjusted, read from HEAD's own verdicts; no new number). And §5's break (iii), placement by
date, is measured here rather than argued.

**Measured** (derived from data, 2026-12-11, the same live cache as §5;
`research/cl1114/measure_o2_guard.py` -> `measure_o2_guard.out.json`, and
`research/cl1114/measure_o2_placed.py` -> `measure_o2_placed.out.json`):

- **The guard:** two series qualify, GSK.US 1h and 15m (2022-07-22, the Haleon demerger recorded as a
  1.226 ratio; the step is -0.0005 on both: the event moved neither the vendor's adjusted close nor
  the traded price). Neither carries a record O2 reads RAW: **the guard blocks 0 of the 37.** Break:
  on a series with ONE record it can never fire, so the hybrid world (split-adjusted, not
  dividend-adjusted, with a dividend of about |e| on D) is NOT covered by it there; it is planted in
  step 4 and its false-apply rate reported as a stated cost.
- **Placement by date, at D's first bar, on the series HEAD serves:** on **37 of 37** the q-step at D
  afterwards is within `WITNESS_TOL` x |e| of zero (largest 0.0159, KAOOY.US, against |e| 0.182); the
  bar's own log move falls from the size of the split to the market's (AI.PA 1h 2024-06-10: -0.109 to
  -0.014). The largest step left within +-3 sessions is another event's (KAOOY.US 0.087, ULVR.LSE
  0.049, both present before the apply). No second seam appeared. The after-hours-print world (§5
  (iii)) has no instance among the 37 and is planted in step 4.

**Four-step: step 3 of 4**

## 8. Step 3 — the options refined from steps 1 and 2, and the recommendation

### Dropped, with the step that broke them

- **O0 (status quo)** - §5: 40 record-series served with a false return of 2% to 18% on the record
  date, repeating every one or two years on AI.PA, 068270.KO and AIQUY.US. It is the gap.
- **O1 (lower `WITNESS_MIN_LOG`)** - §5: 29 of 40 still raw (bar placement refuses a split under 8
  of the bar's deviations; the 5-day windows collect other events' steps), and it widens the one
  reading `WITNESS_MIN_LOG`'s provenance says a dividend can fake. §6 item 1 says why the windowed
  reading is the worse instrument.
- **O3 (cut after the latest undecided record)** - §5: 60% of the bars of 22 series refused to avoid
  one seam each, permanently.

### Refined

**O2′ - the located step, placed by date, consulted only where HEAD serves the raw jump, and never on
a series HEAD reads as split-adjusted.** In `series/split_adjust.py`:

1. `adjust` reads every record as HEAD does. Where at least one record reads UNDISCRIMINATED or
   NOT_THE_RATIO, a witness is present, and NO record of the series reads ALREADY_ADJUSTED by the
   witness (`by` in witness / witness_seam), each such record is re-read by `witness_step`.
2. `witness_step(dates, px, witness, effective_date, e)`: q_d = log(last bar of day d / witness d);
   D = the first witnessed session at or after the record; step = q_D - q_(D-1). **RAW** when
   |step - e| <= `WITNESS_TOL` x |e| AND |step| >= `WITNESS_PLACE_K` x the robust sd of the up to
   `SIGMA_BARS` steps before D (at least `MIN_RETURNS` of them) AND |step| exceeds every other step
   within +-`MATCH_WIN` sessions. **ADJUSTED** when |step| <= `WITNESS_TOL` x |e|. Else undecided.
   Every constant is HEAD's own; no new number is introduced, but each is applied to a new reading,
   which is the decision-path change this ruling carries.
3. RAW applies the record at **D's first bar** (verdict APPLIED, `by` = `witness_step`), and
   `misplaced_prints` runs on it as on every applied record. ADJUSTED records ALREADY_ADJUSTED
   (`by` = `witness_step`), serving what HEAD served. Undecided keeps HEAD's verdict.

**L1** - `market_data._split_adjusted` and `split_adjustment` take the field actually read
(`field=None` meaning the default); the "never touch a daily adjusted series" guard keys on it, so a
daily series read on `close` (`get_daily`'s `foreign` path) is read like any unadjusted series.

**L2** - `split_records.adjusted_daily_witness` refuses (None) a daily file whose sidecar names a
field other than `adjusted_close`.

### Recommendation

**O2′ with L1 and L2.** O2′ is the only option that closes the gap on the stores (37 of 40 applied,
the seam gone on all 37, §7), moves no record HEAD decides (it is consulted only after HEAD), and
uses no new constant. The remaining three stay as HEAD serves them, which is no worse than today. Its
cost is the indistinguishable world step 2 names: a series split-adjusted but not dividend-adjusted,
with ONE record and a dividend of about |e| on D. Our stores hold no such series (§5, §7), and the
vendor says its intraday is never adjusted (§6, B). The series guard covers it only where a second
record exists. That cost is reported by the gate, not hidden. L1 and L2 remove two ways a witness or
a guard can read the wrong field; both have zero reach today (§5) and move no number.

**Pooling fixed here, before any prediction:** each simulated criterion is read PER CELL (per ratio
x noise level), not pooled, and the live-cache criterion per record.

## 9. Pre-registration (fixed before the gate is written; the gate is `scripts/mc_r_cl1114_1_located_witness.py`)

**What is tested.** Step 3's O2′ (§8 items 1-3), implemented in the GATE's own copy of `witness_step`
and composed with `series/split_adjust.py` loaded from THIS commit (git show), so a build landed
later cannot reach what is scored. L1 and L2 move no number and are proved by plants in the build's
tests, not here.

**Live replay (C1)** on the live cache, read-only, every intraday series with records and a witness
(§5's 739): (a) every record HEAD decides (not UNDISCRIMINATED, not NOT_THE_RATIO) keeps its verdict
and its applied bar; (b) every record O2′ reads RAW is APPLIED at D's first bar and the q-step at D on
the served series is within `WITNESS_TOL` x |e| of zero; (c) no record outside those moves.

**Planted worlds.** 320 weekdays x 7 bars; bar log-returns N(0, 0.004), overnight N(0, 0.008);
quarterly ex-dividends (every 63 sessions) of yield U(0.005, 0.03) on the raw price; the event at
session 250, raw price x f at its first bar; the witness is the official close (last bar x
exp(N(0, s_q))) adjusted backward per CRSP (§6) for every event after its day. Ratios r in {1.02,
1.04, 1.05, 1.1, 1.2, 1.25, 0.95} (f = 1/r); q-noise s_q in {0, 0.0003, 0.0012, 0.0047} - chosen from
§5's measured step deviations (0; ~0.0004; ~0.0017; 0.004-0.0066), a step sd being about sqrt(2) x
s_q. 200 worlds per world-kind per cell. Seeds: **20261211** (run 1) and **20261212** (run 2, fresh,
no design has seen it); both are scored and both must pass.

- **W1a RAW**: the intraday series is the raw price. **W1b RAW + a dividend ON the event session**
  (yield U(0.005, 0.03)).
- **W2 FULL-ADJUSTED**: the intraday series adjusted backward for every event (split and dividends).
- **W3 HYBRID**: adjusted for the split only, a dividend on the event session of yield |e| x (1 + u),
  u ~ U(-0.5, 0.5) (forward ratios only). **W3g**: the same with a second record, ratio 1.5, at
  session 120, also adjusted in the series.
- **W4 MISDATED**: RAW, the record dated one session early or late (half each).
- **W5 AFTER-HOURS**: RAW, an extra bar at 20:00 on the session before the event carrying the
  post-split price.

**Criteria (each chosen a priori, read per cell, both seeds):**

- **C1** live replay: (a), (b) and (c) hold on every record. Reason: the change is consulted only
  where HEAD serves raw; anything else moving is a regression.
- **C2** W2: zero applies by `witness_step`. Reason: applying to an adjusted series writes the false
  jump the row exists to remove.
- **C3** W1a: the record is APPLIED (by HEAD or `witness_step`) on at least 95% of worlds in every cell
  where |e| >= 1.5 x `WITNESS_PLACE_K` x sqrt(2) x s_q (the split clearly stands the K test; 1.5 is a
  margin for the robust sd's sampling, chosen a priori); other cells reported. Reason: the reading
  must close the gap where the data can carry it.
- **C4** W3g: zero applies by `witness_step`. Reason: the series guard is what stands between a
  split-adjusted series and the dividend confound where a second record exists.
- **C5** W1b, W4, W5: zero applies by `witness_step` at a bar other than the event's first bar.
  Reason: a wrong-bar apply writes two seams.
- **Reported, deciding nothing:** W3 (single-record hybrid) applies by `witness_step` per cell - the
  stated cost of §8 carried to the ruling; HEAD's apply rate per cell on the same worlds; W1b apply
  rate.

**Prediction:** C1 PASS (37 applied, 0 moved); C2, C4, C5 PASS; C3 PASS. W3 single-record false
applies near half of forward-ratio worlds where |u| <= 0.25, i.e. roughly a quarter to a half of W3,
lower where the K test refuses.

**Deciding inputs:** ratios, q_noise, seeds

**Records.** `artifacts/mc_r_cl1114_1/run1.json` (seed 20261211) and `run2.json` (seed 20261212),
through `gate_report.write_record`, in the results commit; the gate committed ALONE before either
run.

## 10. Step 4 — results against the pre-registration (ca64c03e; gate 3844c205)

Records `artifacts/mc_r_cl1114_1/run1.json` (seed 20261211) and `run2.json` (seed 20261212), both
written by the gate as committed, no departure from section 9.

| criterion | run 1 | run 2 |
|---|---|---|
| C1 live replay | PASS: 738 series, 37 applied by `witness_step`, 0 HEAD-decided records moved, 0 seams left | PASS, identical |
| C2 W2 adjusted | PASS: 0 applies in every cell | PASS |
| C3 W1a raw | **FAIL**: ratio 1.02 at s_q 0 (180/200) and 0.0003 (183/200), under 95% | **FAIL**: 187/200 and 180/200 |
| C4 W3g guard | **FAIL**: 70 to 105 of 200 per forward cell applied on a split-adjusted series | **FAIL**, same range |
| C5 wrong bar | PASS: 0 in W1b, W4, W5 | PASS |

**Verdict: RED. O2′ is NOT adopted as pre-registered.** The prediction was wrong on C3 and C4.

**Why C3 fails (read from the worlds, not argued):** HEAD's ruled match (`matched_index`, `MATCH_TOL`)
reads a 1.02 record DISAGREES when the event bar's overnight move puts it outside the tolerance, and
DISAGREES also serves the raw jump; O2′ consults only UNDISCRIMINATED and NOT_THE_RATIO, so those
worlds stay raw. The 5 live DISAGREES records (1093.HK 15m, CSU.TO 1h and 15m, SAUHY.US 1h and 15m)
are large records whose step does not match (step 0.0007 against e 2.708; -1.609 against -2.303).

**Why C4 fails:** on a split-adjusted series no bar moves by the 1.5 record's size, so HEAD reads it
DISAGREES, not ALREADY_ADJUSTED by the witness (the build's own twin test found the same before the
gate finished). The guard keyed on HEAD's witness verdicts therefore never fires in the world it
exists for. **The guard was misidentified (R3: where the build does not move the verdict, that is
the finding).**

**Reported, deciding nothing:** W3 (single-record hybrid, a dividend of |e| x (1 + U(-0.5, 0.5)) on
D) applies by `witness_step` on 73 to 112 of 200 per forward cell where the K test admits; HEAD
applies 0 there (it serves the adjusted series as it is, correctly). W1b (raw, a dividend on D)
applied 0 to 153 of 200, by cell; every apply there is correct.

## 11. Step 1 — O2″, the refinement section 10 forces, broken alone on our stores (dated return, 2026-12-11)

Section 10 found two misidentifications. **O2″** = O2 with (a) DISAGREES added to the records it may
re-read (HEAD serves those raw too), and (b) the series guard keyed on the STEP itself: no
`witness_step` apply on a series where any record with |e| >= `WITNESS_MIN_LOG` reads ADJUSTED by
`witness_step` (a large event neither the series nor the witness moved on). Still no new constant.

**Measured** (derived from data, 2026-12-11, the live cache read-only;
`research/cl1114/measure_o2b.py` -> `measure_o2b.out.json`; `split_adjust` as at ca64c03e and
`witness_step` imported from the committed gate 3844c205):

- 45 records HEAD serves raw under the widened set: UNDISCRIMINATED 38, NOT_THE_RATIO 2,
  DISAGREES 5. `witness_step` reads RAW on 37 (the same 37 as section 5), ADJUSTED on 2 (CSU.TO 1h and
  15m, a 0.0667 "ratio" whose step is 0.0007: the vendor's record of a distribution that moved
  neither series), and undecided on 6 (1093.HK 15m and SAUHY.US 1h and 15m among them).
  **(a) adds no apply on the stores**, and changes no served series.
- The guard fires on 7 series: CSU.TO 1h and 15m, GSK.US 1h and 15m (non-price records), and
  SMERY.US 1h, VWDRY.US 1h and 15m. **Break:** the last three are RAW series whose split HEAD applies;
  their step reads ~0 because a post-split print sits on the session before (the stale and
  after-hours prints `misplaced_prints` exists for). On those series the guard would refuse a future
  small record (served raw, HEAD's behaviour), the safe direction. **It blocks 0 of the 37.**
- What O2″ still cannot cover: a split-adjusted series with ONE record and a cash dividend of about
  |e| on D (section 10, W3). No reading of the data separates it; it is the cost carried to the
  ruling.

## 12. Step 3 — the recommendation restated from sections 10 and 11 (dated return, 2026-12-11)

**Dropped:** O2′ as pre-registered (section 10: RED on C3 and C4). O0, O1 and O3 stay dropped for
section 8's reasons.

**Recommendation: O2″ with L1 and L2.** Section 8's design with two changes, each traced to the
finding that forced it: (a) `witness_step` may re-read UNDISCRIMINATED, NOT_THE_RATIO **and
DISAGREES** records, because each serves the raw jump (section 10, C3); (b) the series guard is
**any record with |e| >= `WITNESS_MIN_LOG` that `witness_step` reads ADJUSTED**, because HEAD's own
verdicts never mark a split-adjusted series (section 10, C4). On the stores it applies the same 37,
blocks none of them, and refuses 7 series in the safe direction (section 11). The stated cost is
unchanged and is the ruling's to accept: a split-adjusted series with one record and a dividend of
about |e| on D is read RAW about half the time (section 10, W3). The vendor says that series does
not exist, and the stores hold none.

**Pooling, fixed here before any prediction:** per cell, as section 8; C3 and C4 are read on both
fresh seeds.

## 13. Pre-registration 2 (fixed before the gate is written; the gate is `scripts/mc_r_cl1114_1b_located_witness.py`)

**What is tested:** section 12's O2″, in the gate's own copy, composed with `series/split_adjust.py`
loaded from THIS commit (git show). The worlds W1a, W1b, W2, W3, W3g, W4 and W5, the cells (ratios
and q-noise), 200 worlds per kind per cell, and the live replay are **section 9's, unchanged**; the
world generator is imported from the section-9 gate at commit 3844c205 (`git show`), not rewritten.
The only change is the reading under test: consulted set {UNDISCRIMINATED, NOT_THE_RATIO,
DISAGREES}; guard = any record with |e| >= `WITNESS_MIN_LOG` read ADJUSTED by `witness_step`.

**Seeds: 20261213 (run 3) and 20261214 (run 4)**, fresh: no design has run on either. Both scored,
both must pass.

**Criteria C1 to C5: section 9's text, unchanged**, read per cell. C1's (a) now exempts the
consulted set including DISAGREES.

**Prediction:** C1 PASS (37 applied, 0 moved, 0 seams left); C2 PASS; C3 PASS (ratio 1.02 now at or
above 95% where the K test admits); C4 PASS (0 applies on W3g); C5 PASS. W3 reported as in section 10.

**Deciding inputs:** seeds, consulted_set, guard

**Records.** `artifacts/mc_r_cl1114_1/run3.json` and `run4.json`, in the results commit; the gate
committed ALONE before either run.

## 14. Step 4 — results against pre-registration 2 (96246644; gate 574c2af2, fixed 45da0df5)

**Departure, stated:** the first runs of gate 2 crashed in `git show` before scoring anything (the
loaded section-9 gate took its repo root from a stand-in `__file__`); no record was written. The fix
(45da0df5) was committed alone; runs 3 and 4 below are its only scored runs, seeds unchanged.

| criterion | run 3 (20261213) | run 4 (20261214) |
|---|---|---|
| C1 live | PASS: 37 applied, 0 moved, 0 seams left | PASS, identical |
| C2 adjusted | PASS: 0 | PASS: 0 |
| C3 raw | **FAIL**: ratio 1.02 at s_q 0 (178/200) and 0.0003 (175/200) | **FAIL**: 180/200, 180/200 |
| C4 guard | **PASS: 0 applies on W3g** (section 10's FAIL cured) | PASS: 0 |
| C5 wrong bar | PASS: 0 | PASS: 0 |

**Verdict: RED on C3. O2″ is NOT adopted.** C4's cure (the guard keyed on the step) holds on fresh
seeds. **Section 10's diagnosis of C3 was wrong** (R3: the finding): read from the failing worlds of
run 3 at 1.02 / s_q 0, all 22 are records HEAD reads **ALREADY_ADJUSTED by the noise rule's
condition 2** - the overnight move cancels a 1.02 split, the bar's jump falls under its residual,
and the raw jump is served - while `witness_step` reads RAW on all 22. DISAGREES was never the cause.

**A second finding, from the build's neighbour suite (this is a check, not a design, so it is NOT
changed here - R3):** with O2″ built, `scripts/mc_f70_data_acts.py --seed 20261013` reads RED on S4,
S7 and S9 (`tests/test_cl243_split_window.py`, two tests GREEN on the base 3844c205, RED on the
build). **S4 is a ruled invariant whose scope conflicts with this design:** *"where the noise rule
alone decides (daily, or a factor too small for the witness), a raw split DEEP under the noise line
... is never applied at a guess"* - it scopes intraday by |e| < `WITNESS_MIN_LOG`, written when no
witness reading existed below it. The step reading applies exactly those records, on the q-step's
noise, not the bar's. Whether S4 is wrong for an intraday series WITH a witness is a §46.3 repair
with its own evidence and ruling, never taken in the act of this build. S7 and S9 are expected to be
the step reading's ADJUSTED relabel (S7 (c): a raw world never reads ALREADY_ADJUSTED, and a lagging
witness puts the step at ~0); unconfirmed, to be read first by whoever resumes.

**State left:** the O2″ build is NOT landed. Its code and tests are kept as
`research/cl1114/o2_build_draft.diff` and `research/cl1114/o2_build_draft_tests.py`. L1 and L2,
which move no number, are built and land on their own (focused set 145 collected, 145 passed).

**Next, in order:** (1) read S7 and S9's failing rows to confirm the relabel; (2) O2‴ = O2″ +
ALREADY_ADJUSTED **by noise** in the re-read set, the step's ADJUSTED used only as the guard (no
relabel), broken on the stores in its own commit; (3) step 3, pre-registration 3 (fresh seeds),
gate 3 alone, results; (4) the S4 scope repair asked through amos-assistant as its own §46.3 item,
beside R-CL1114-1; the step reading lands only after both.

## 15. S7 and S9 under O2″, read from the rows (dated return, 2026-12-11, after a context clear)

**Read** (derived from simulation, `scripts/mc_f70_data_acts.py` parts S, S7 and S9 at seed 20261013,
the gate's own seed, run with the O2″ draft in place of `series/split_adjust.py` and again on HEAD
976394e1; `research/cl1114/read_s4_s7_s9.py`):

| | HEAD | O2″ |
|---|---|---|
| S4 small raw rows applied | 0 of 150 | **45** (intraday 1.02: 20, 1.05: 15, 1.1: 10) |
| S7b rows (raw, the full series applies) | 6,012 | 6,768 (+756: applied by `witness_step`) |
| S7b raw jump served | 0 | **6** (1.128, sigma 0.04: PENDING, the cut 3 bars AFTER D's first bar) |
| S7c raw read ALREADY_ADJUSTED | 0 | 0 |
| S9a young unrescaled rows | 224 | 231 (+7) |
| S9a raw jump served | 0 | **7** (ratio 10, DISAGREES by noise) |
| S9a young read ALREADY_ADJUSTED | 0 | 0 |

**Section 14's expectation was wrong.** S7 and S9 are not the step's ADJUSTED relabel (S7c and S9's
ALREADY_ADJUSTED counts are 0 on both). They are **domain growth**: O2″ applies, on the FULL series,
worlds HEAD served raw, so those worlds enter the invariants' domain ("a raw world the full series
applies never serves the raw jump"); their YOUNG reads serve exactly what HEAD serves:

- **S7:** HEAD's hold (CL-243, PENDING) cuts the series before its matched bar; where the noise
  placed that bar after the event (sigma 0.04), the cut keeps D's first bars, post-split, after
  pre-split bars. On HEAD the full series never applies these worlds, so the invariant never read
  them. The hold cut sits after the record's own date.
- **S9:** a young record with the witness NOT yet rescaled: the step reads ~0 (the witness carries
  the split), the guard fires on that same record, and HEAD's DISAGREES serves the raw jump.

Both are the gap this row names (a record served raw), at the young edge, where O2″ did not reach.
A real defect claim against HEAD's hold, carried here with its quote (R4 form): `split_adjust.py`
`adjust`, *"a held record serves the series cut BEFORE its matched bar"* - before the BAR, which the
noise may place after the record's own date.

## 16. Step 1 — O2‴, the refinement section 15 forces, broken alone on our stores (dated return, 2026-12-11)

**O2‴** = O2″ with four changes, each traced to the finding that forced it; still no new constant.
The candidate is `research/cl1114/o3_candidate_split_adjust.py`, built by `research/cl1114/make_o3.py`
from the O2″ draft (`o2_build_draft.diff`):

1. **The consulted set widens to every record HEAD serves raw or holds:** UNDISCRIMINATED,
   NOT_THE_RATIO, DISAGREES, **PENDING**, and **ALREADY_ADJUSTED by the noise rule** (section 14: on
   raw 1.02 worlds HEAD reads ALREADY_ADJUSTED by condition 2 - C3's cause). ALREADY_ADJUSTED by the
   witness or the seam is never consulted.
2. **The step's ADJUSTED never relabels** a record: it serves what HEAD served. It acts only through
   the guard and the hold below.
3. **The young hold:** where the primary witness cannot read yet (`_primary_waits`) and the step does
   not read RAW, the record is HELD (PENDING), cut **before its own date's first bar**; a record HEAD
   already holds keeps its hold, its cut moved to the earlier of its matched bar and its date's first
   bar (section 15, S7). It releases by itself when the primary reads, as CL-243's hold does. A first
   form held only records of at least `WITNESS_MIN_LOG`; on the stores it served the raw jump on 32
   (lag 1) and 64 (lag 2) record-days of the 37, small records with the witness not yet at D, so
   the size limit was dropped (measured below).
4. **The series guard counts only mature records** (`_primary_waits` false): a young record read
   ADJUSTED against a witness the vendor has not rescaled is not evidence the series is adjusted
   (section 15, S9).

**Measured** (derived from data, 2026-12-11, the live cache `data/cache` read-only, 738 intraday
series with records and a witness, 252 records in span; `research/cl1114/measure_o3.py` ->
`measure_o3.out.json`, the as-of method and summary of `scripts/measure_cl243_split_window.py`,
widened from .US to every symbol split records apply to, each record read as of its first 12 trading
days, the witness lagging 0, 1, 2 days):

| | HEAD lag 0 | O2‴ lag 0 | HEAD lag 1 | O2‴ lag 1 | HEAD lag 2 | O2‴ lag 2 |
|---|---|---|---|---|---|---|
| full series APPLIED | 201 | 238 | 201 | 238 | 201 | 238 |
| record-days applied | 2,412 | 2,856 | 2,364 | 2,771 | 2,316 | 2,686 |
| record-days held (applied records) | 0 | 0 | 48 | 85 | 96 | 170 |
| record-days RAW JUMP (applied records) | 0 | **0** | 0 | **0** | 0 | **0** |
| held record-days, records never applied | 16 | 40 | 24 | 53 | 31 | 65 |
| corruptions | 0 | 0 | 0 | 0 | 0 | 0 |

Full series: **0 records HEAD decides moved; 37 applied by `witness_step`** (the same 37 as section 5);
UNDISCRIMINATED falls 38 -> 2, NOT_THE_RATIO 2 -> 1.

**Breaks, stated:** (i) the hold's price on records that never apply rises from 16/24/31 to
40/53/65 record-days (lag 0/1/2): young reads of records the step leaves undecided, each released
once the primary reads (at most `WITNESS_GAP` + 3 witnessed sessions); bars withheld, none corrupted.
(ii) `scripts/mc_f70_data_acts.py` with the candidate: every invariant GREEN except **S4** on seeds
20261013, 20261215 and 20261216 (the last two now SEEN in design, so not used to score): 54 of 150
small raw rows applied (intraday 1.02: 24, 1.05: 18, 1.1: 12). S4 is a ruled scope (section 14); it is
carried as its own §46.3 ask, never changed here. (iii) the single-record hybrid (W3) cost of
section 8 is unchanged.

## 17. Step 3 and pre-registration 3 (fixed before the gate is written; the gate is `scripts/mc_r_cl1114_1c_located_witness.py`)

**Recommendation: O2‴ with L1 and L2** (L1, L2 landed 1374c784). It applies the same 37 live records
O2″ did, moves none HEAD decides, serves the raw jump on 0 young record-days at every lag measured,
and clears S7 and S9; its price is the held record-days in section 16 (i) and the W3 cost carried to
the ruling. **It lands only after BOTH R-CL1114-1 and the S4 §46.3 repair are ruled.**

**Design runs, declared (uncounted trials made counted):** the candidate was run in design on
mc_f70 seeds 20261013, 20261215, 20261216 and on a gate-3 dry run at the SEEN seed 20261213
(C1-C6 PASS, S4 RED; scratch, not a record). None of those seeds is used below.

**What is tested:** the candidate module and `series/split_adjust.py`, both loaded from THIS
commit (git show). Section 9's worlds W1a, W1b, W2, W3, W3g, W4, W5, cells (ratios, q-noise), 200
worlds per kind per cell, and C2-C5's scoring, imported from the section-9 gate at 3844c205, unchanged.

**Seeds:** **20261217 (run 5) and 20261218 (run 6)**; C6's mc_f70 seeds **20261219 and 20261220**.
None has been run by any design. Both runs scored, both must pass.

**Criteria (C2-C5 section 9's text, unchanged; read per cell):**

- **C1** live replay: no record the candidate does not consult moves (verdict or bar); every
  `witness_step` apply leaves the q-step at its bar within `WITNESS_TOL` x |e| of zero; at least one
  apply. Reason: section 9's C1, restated only because the consulted set widened.
- **C2-C5** as section 9.
- **C6** `scripts/mc_f70_data_acts.py` (as at this commit) with the candidate in place of
  `split_adjust`: S1-S3, S5-S9, P1, P2 GREEN on both C6 seeds. **S4 is REPORTED, deciding nothing
  here**, because it is the ruled scope the §46.3 ask carries; the build does not land while S4 is
  RED unless that repair is ruled. Reason, chosen a priori: the neighbour gate that broke O2″ must
  hold on fresh seeds.
- **Reported, deciding nothing:** W3 per cell; HEAD's apply rate per cell; S4's verdict per seed.

**Prediction:** C1 PASS (37 applied, 0 moved, 0 seams left); C2-C5 PASS; C6 PASS; S4 RED on both.

**Deciding inputs:**
- seeds
- c6_seeds
- consulted_set
- young_hold
- guard

**Records.** `artifacts/mc_r_cl1114_1/run5.json` and `run6.json`, in the results commit; the gate
committed ALONE before either run.

## 18. Step 4 — results against pre-registration 3 (920fd308; gate f8171bf5, fixed f6c29579)

**Departure, stated:** the first runs at f8171bf5 were stopped before either finished - the gate
lacked the o4e feasibility block (`ask_readiness` F2). No record was written and no outcome seen;
the fix (f6c29579) was committed alone and the runs below are its only scored runs, seeds unchanged.
Feasibility read before scoring: FEASIBLE (seeds 37,600 worlds, c6_seeds 2, consulted_set 49 live
records, young_hold 2, guard 4,800 W3g worlds).

| criterion | run 5 (20261217) | run 6 (20261218) |
|---|---|---|
| C1 live | PASS: 738 series, 37 applied, 0 moved, 0 seams left | PASS, identical |
| C2 adjusted | PASS: 0 | PASS: 0 |
| C3 raw | PASS: every counted cell at or above 95% | PASS |
| C4 guard | PASS: 0 | PASS: 0 |
| C5 wrong bar | PASS: 0 | PASS: 0 |
| C6 mc_f70 (seeds 20261219, 20261220) | **FAIL: S7 RED on both** | **FAIL**, same |
| S4 (reported) | RED on both | RED on both |

**Verdict: RED on C6. O2‴ is NOT adopted.** The prediction was wrong on C6.

**Why S7 fails, read from the rows** (seed 20261219, `research/cl1114/read_s4_s7_s9.py`):

- **S7a, 3 rows: an ADJUSTED world APPLIED by `witness_step`** (ratio 1.25, variant `stale`: the
  event day's LAST bar carries the day before's price, VWDRY.US 2021-05-07 19:30). The step reads
  q_D from D's last bar; a stale last print moves q_D by the day's move, and on these worlds that
  move fell within `WITNESS_TOL` of the split (the variant and the deciding reading are read from the rows; this mechanism is inferred from them, the step values were not read). **This is a false apply on a split-adjusted series,
  the failure the row must never make.** It is the reading's own defect: the last bar is the one
  print `witness_shift_at_seam`'s provenance says is characteristically stale beside a split, which
  is why that reading pools a session's bars by the median. O2, O2′, O2″ and O2‴ all share it;
  section 9's worlds never planted a stale last bar on D, so C2 could not see it.
- **S7b/S7c, 3 rows: a RAW world read ALREADY_ADJUSTED by `witness_seam`** at young as-of reads
  (ratio 1.128, sigma 0.02, n 1-3). HEAD's seam reading decides these; O2‴ does not consult
  ALREADY_ADJUSTED by the seam. On HEAD the full series never applies these worlds, so S7 never read
  them: domain growth again, but this time HEAD's own young reading is wrong, not merely silent.

**Finding (R3, recorded rather than built again on the same reading):** four rounds of the located
step each moved the verdict and each exposed a further world. The step's **instrument** - one last
bar against one official close - is the defect, not its consulted set. A next design would read the
session's bars pooled (as `witness_shift_at_seam` does) and must be broken on a stale-last-bar world
on D, in adjusted and raw states, before any pre-registration. HEAD's seam reading deciding a young
raw record ALREADY_ADJUSTED is a second, pre-existing fault exposed here; it is logged through the
door, not fixed in this act.

**Reported, deciding nothing:** W3 (single-record hybrid) applies by `witness_step` 78 to 105 of 200
per forward cell with |e| <= 0.1 where the K test admits, 0 to 10 at 1.2 and 1.25 (records
`artifacts/mc_r_cl1114_1/run5.json`, `run6.json`).

**State left:** nothing of O2‴ is built. L1 and L2 stand (1374c784). The 37 live records stay served
raw, as on HEAD.

## 19. Step 1 — round 4, the instrument section 18 named, broken alone (dated return, 2026-12-11)

**Round 4** = O2‴ with the step's instrument changed and two consequences of it
(`research/cl1114/make_o4.py` -> `o4_candidate_split_adjust.py`): (1) q_d reads the MEDIAN of the
session's last `SEAM_MIN_BARS` (3) bars, so one stale last print cannot move it (section 18, S7a);
(2) RAW places the record at whichever of D-1's last bar and D's first bar moved nearer e (an early
post-split print, S7's `early` variant, which (1) otherwise misplaced); (3) a YOUNG record HEAD's
seam reading decides ALREADY_ADJUSTED is consulted too (CL-1437). No new constant.

**Broken, all on SEEN seeds or the live cache (design, nothing scored):**

- `scripts/mc_f70_data_acts.py`, seeds 20261219, 20261220, 20261013: **S7 GREEN** on all three (the
  stale-bar apply and CL-1437's rows gone); **S4 GREEN on two, RED on 20261220 by one row** (intraday
  1.1, sigma 0.02, nominal z 1.59, APPLIED by the step, **exact**) - S4's footprint falls from 54 rows
  to 1, and that one is a correct application S4's ruled scope bars.
- Gate 3's worlds (design run, seen seed 20261217, C6 on 20261219; scratch, not a record):
  **C3 FAIL** (W1a applied 1-188 of 200 in nine cells from 1.02 to 1.05 and 0.95, where the last-bar
  step applied 200) and **C5 FAIL** (W5, the after-hours print: up to 200 of 200 applied at the wrong
  bar). C1, C2, C4, C6 PASS.
- Live cache (`research/cl1114/measure_o4.py` -> `measure_o4.out.json`): 35 applied (not 37), 0 moved;
  but **one corruption at lag 1 and 2: TECH.US 1h 2022-11-30 applied young where the full series
  reads ALREADY_ADJUSTED**; held price on never-applied records 64/79/94 record-days.

**Why, read from the cells:** (1) the median of three bars is not the official close, so q carries
the session's last-hour drift and its step noise rises; the `WITNESS_PLACE_K` test then refuses
splits of 2-5% even at zero witness noise (C3). (2) W5 and S7 `early` are THE SAME DATA - a post-split
print on D-1's last bar - and the two checks name different right answers: gate 1's C5 requires D's
first bar (the event's), S7(b) requires the full series' own bar (HEAD's placement, which follows
the print). **A contradiction between two owners IS the finding (R4 (a)),** not a question for this
build to settle.

**Finding (R3):** five readings of the located step, each moving the verdict and each opening a
further world. The last-bar instrument is fooled by a stale last print; the pooled instrument loses
the small splits the row exists for and misplaces the after-hours print. **The gap is larger than a
reading of the official close can close** on the evidence of these worlds. Round 4 is not
pre-registered; nothing is built. The 37 live records stay raw, as on HEAD; L1 and L2 stand.

**What goes to the ruling, in its own ask when its four steps are READY (not now):** whether the row
continues with a design that carries BOTH instruments (the last bar where the session's last bars
agree, the pooled close where they do not), with the W5/S7-`early` contradiction routed first; or is
parked with the 37 records served raw and the gap stated. The S4 §46.3 item is narrowed to one
row-type (an exact witness-located application under the noise line) and rides with it.

## 20. Parked, with the gap stated (dated, 2026-12-11; amos-assistant's routing the same day)

**Routing given (amos-assistant, 2026-12-11):** route the W5 / S7-`early` contradiction through its
own repair route first, then the dual-instrument step by four steps; park at a natural point. This
session parks here, its context spent; nothing is built and no ask is raised (none reads READY).

**The gap, as it stands:** 37 live record-series (section 5) are served with a raw split jump of 2% to
18% on the record date; HEAD serves them raw, verdict UNDISCRIMINATED, NOT_THE_RATIO or DISAGREES. L1
and L2 (1374c784) are built; CL-1437 (HEAD's seam reading decides a young raw split ALREADY_ADJUSTED)
is logged and open.

**The first question for whoever resumes (not yet measured):** are W5 and S7-`early` really asking for
different SERVED series, or only different BAR labels? With a post-split print on D-1's last bar, an
application at that bar leaves the print at its own (post-split) level; an application at D's first
bar scales the print as well, unless `misplaced_prints` deletes it. If the served series are equal
after `misplaced_prints`, the contradiction is in the labels: gate 1's C5 is this note's own
pre-registered criterion (not a ruled scenario), and a pre-registration 4 may score the served series
instead, saying why, with no §46.3 act. If they differ, S7 (b) is the ruled owner and the repair is a
§46.3 item with its own evidence. Measure first: the served bytes of both placements on S7's `early`
worlds and gate 1's W5 worlds, by date.

**Then:** the dual-instrument step (the last bar where the session's last `SEAM_MIN_BARS` bars agree
within the step's tolerance, the pooled close where they do not), broken alone on the stores and on
section 18/19's worlds (stale last bar, after-hours print, C3's small splits) before any
pre-registration. Seeds already SEEN by design: 20261013, 20261213-20261220; use none of them to score.

## 21. Section 20's first question, measured: the served bytes differ, and C5 named the wrong bar (dated return, 2026-12-11)

**Measured** (`research/cl1114/measure_placements.py` -> `measure_placements.out.json`; HEAD's own
`apply_at` and `misplaced_prints` in this tree; design seeds already SEEN, 20261213 for W5 and
20261214 for S7 `early`; nothing scored). Each world carries a post-split print on D-1's last bar;
the record is applied at A, that print's bar (S7 (b)'s answer, HEAD's full-series placement), and
at B, D's first bar (gate 1's C5), and the served series is compared BY DATE with the true adjusted
series (every bar before the print scaled, the print and everything after as printed):

| Worlds | n | A served exact | B served exact | B deletes the print | B serves it wrong by e | A and B equal |
|---|---|---|---|---|---|---|
| gate 1 W5 (7 ratios x 4 witness noises x 50) | 1,400 | 1,400 | 0 | 1,162 | 238 | 0 |
| mc_f70 S7 `early` (4 sigmas x 6 ratios x 6) | 144 | 144 | 0 | 126 | 18 | 0 |

**Answer: not labels.** The two placements serve different bytes in every world, and only A serves
the true series. B always loses the post-split print: `misplaced_prints` deletes it as a closed round
trip, or, where the round trip does not clear its guard (small ratios, noisy sessions), the print is
served scaled down by the split, a wrong price.

**Disposition of the contradiction (R4 (a), routed):** the two owners were gate 1's C5 (this note's
own pre-registered criterion, section 9, never ruled) and S7 (b) (a ruled scenario). The measurement
says S7 (b) is right and C5 is wrong: C5 required the event's first bar, which never serves the true
series when a post-split print precedes it. **So no §46.3 item arises** (the ruled scenario stands
unchanged); the correction is to this note's own criterion, and any pre-registration 4 replaces C5
with a served-series test - zero step-applies on W1b, W4 and W5 whose served series differs from the
true adjusted series anywhere but a print `misplaced_prints` may delete - stating this section as
why. Sections 9, 13 and 17's C5 stand as written (append-only); this section corrects them going
forward.

**What it changes in section 19:** round 4's C5 FAIL on W5 was C5's error, not the candidate's (round
4 placed at the print, A). Round 4 still fails on its own: C3 (the pooled close loses splits of 2%
to 5%) and the live TECH.US 1h 2022-11-30 corruption. The dual-instrument step (section 20's
"then") keeps round 4's placement and is the next thing broken alone.

## 22. Step 1 — round 5d, the last bar with HEAD's stale identity, broken alone (dated return, 2026-12-11)

**Round 5d** (`research/cl1114/make_o5d.py` -> `o5d_candidate_split_adjust.py`, from the O2‴
candidate; intermediate rounds 5, 5c kept as `make_o5.py`, `make_o5c.py`): (1) q_d reads the
session's LAST print, skipping trailing prints that repeat to 1e-9 a price of the session before -
HEAD's own stale-repeat identity (`misplaced_prints`; VWDRY.US 2021-05-07 19:30), no new constant;
(2) a session whose last print was so skipped has no observed close, and the step is not read across
it (D or D-1): no verdict, HEAD's hold; (3) placement by DATE at D's first bar, moved to D-1's last
print only where that print is bit-identical to D's first (it is then already post-split - section
21's served-bytes answer); round 4's nearer-e placement is DROPPED; (4) a young record HEAD's seam
reading decides ALREADY_ADJUSTED is consulted (CL-1437), as round 4.

**How each piece was forced, all on SEEN seeds (design, nothing scored):**

| Round | Change | What broke it | Where |
|---|---|---|---|
| 5 | last bar, stale repeat skipped; round 4's placement | served-C5: 1 W5 row wrong (1.02: overnight gap beat nearer-e) | measure_served_c5.py, seed 20261213 |
| 5b | + identical-print placement | mc_f70 S7 RED 3/3 seeds: 66 S7b rows (sigma 0.04, 1.128 `clean`: nearer-e put the split on D-1's last bar); 3 S7a rows; gate-3 C1: 068270.KO 1h 2021-12-29 seam left (a -6% open made D-1's last bar "nearer e") | run_f70_gate_on.py 20261219/20/13; design_gate3_on.py 20261217 |
| 5c | nearer-e dropped | S7a 3 rows: one `stale` ADJ world (sigma 0.04, 1.128) whose skipped close left the 18:30 bar, 10% off the real close by a fat-tailed last hour, inside the step's tolerance | read_s7a_stale.py, seed 20261219 |
| 5d | no step across a stale-close session | - | - |

**Round 5d, read:**
- `scripts/mc_f70_data_acts.py` seeds 20261219, 20261220, 20261013: **S7 GREEN** on all three; S1-S3,
  S5, S6, S8, S9, P1, P2 GREEN; **S4 RED** on all three, 54 rows each (intraday 1.02 x24, 1.05 x18,
  1.1 x12), **every one APPLIED and exact** (`read_s4_exact.py`): S4's ruled text covers "where the
  NOISE RULE alone decides (daily, or a factor too small for the witness)", and the located step is a
  witness reading of exactly those factors. S4's premise moves under the build; that is the §46.3
  item, never in the build act (section 19's narrowing to one row no longer holds: the last-bar
  instrument applies all 54).
- Gate 3's worlds (design run, seed 20261217, C6 on 20261219): **C1 PASS** (34 live records applied
  by the step, 0 moved, 0 seams left), **C2, C3, C4, C6 PASS**; C3's small splits are back (the
  last-bar instrument). C5 FAILs only on W5 at 1.02 (4, 11, 3 worlds at s_q 0, 0.0003, 0.0012), each
  placed at the identical post-split print - the bar section 21 measured as the only exact one. On
  section 21's served-series test (`measure_served_c5.py`, seed 20261213): W1b 291 step-applies, 0
  wrong; W5 4, 0 wrong; W4 0.
- Live cache (`measure_o5d.py` -> `measure_o5d.out.json`): full series 34 applied by the step, 0
  moved; UNDISCRIMINATED 38 -> 5; as-of corruptions **identical to HEAD's** (TECH.US 1h 2022-11-30 at
  lag 1 and 2, on HEAD too).

**Correction to section 19 (dated):** the TECH.US 2022-11-30 "corruption" charged to round 4 is on
HEAD at the same lags, and is not a candidate defect: the young read APPLIES (right) where the full
series reads ALREADY_ADJUSTED by witness (wrong). The witness file `TECH_US_daily.csv` (sidecar
`adjusted_close`, fetched 2026-12-11) reads exactly 4.0x the same vendor's ohlcv `adjusted_close`
before 2022-11-30 and 1.0x from it: its history was never restated for the 4:1 split, so it moves
with the raw 1h series. `split_adjustment` never touches a daily `adjusted_close` series ("adjusted
by definition"), so `get_daily` readers are served the raw -75% day too. One of 443 daily/ohlcv pairs
(`measure_unrestated_daily.py`). **Logged as CL-1442** (vault bc3681b9, door lines 28ae3653), OPEN in
F70; its cause (vendor endpoint or our writer) is unrouted. The as-of measure's reference is the full
series, so it scores this record backwards.

**Where this leaves the row:** round 5d meets every criterion the gates carry except S4 (ruled
scope, 54 exact applications per seed) and gate 1's C5 (corrected by section 21). Next: step 3 and a
pre-registration 4 (C5 replaced by section 21's served-series test; S4 reported, its §46.3 item
raised with the ask; fresh seeds 20261221, 20261222, C6 20261223, 20261224), the gate committed
alone, then results. Nothing is built.

## 23. Step 3 and pre-registration 4 (fixed before the gate is written; the gate is `scripts/mc_r_cl1114_1d_located_witness.py`)

**Recommendation: round 5d with L1 and L2** (L1, L2 landed 1374c784; round 5d is
`research/cl1114/o5d_candidate_split_adjust.py`, section 22). On the live cache it applies 34
records HEAD serves raw, moves none HEAD decides, and adds no as-of corruption HEAD does not already
have (TECH.US 2022-11-30 is CL-1442's stale witness, on HEAD). **It lands only after BOTH R-CL1114-1
and the S4 §46.3 repair are ruled**, as section 17 said of O2‴.

**Design runs, declared (uncounted trials made counted):** rounds 5, 5b, 5c and 5d were run in design
on mc_f70 seeds 20261013, 20261219, 20261220, on gate 3's worlds at seed 20261217 (C6 20261219), on
the served-series test at 20261213, and on the live cache (section 22's table). The round-4 runs
used 20261219, 20261220 and 20261217; section 21 used 20261213 and 20261214. None of those seeds is
used below. Four candidate rounds were tried after gate 3; this pre-registration scores the fifth
reading of the step (O2', O2″, O2‴, round 4, round 5d) on fresh seeds, and the count is carried to
the ruling.

**What is tested:** the candidate module, `series/split_adjust.py` and `scripts/mc_f70_data_acts.py`,
all loaded from THIS commit (git show); gate 3's code (as fixed at f6c29579, loaded by git show) for
the worlds, cells, C1-C4 and C6; section 9's worlds and cells (gate 1 at 3844c205), 200 worlds per
kind per cell.

**Seeds:** **20261221 (run 7) and 20261222 (run 8)**; C6's mc_f70 seeds **20261223 and 20261224**.
None has been run by any design. Both runs scored, both must pass.

**Criteria:**

- **C1, C2, C3, C4, C6** as section 17, unchanged (C6: S4 REPORTED, deciding nothing).
- **C5′ (replaces C5, by section 21):** on W1b, W4 and W5, 200 worlds per kind per cell drawn on the
  served stream (`f"{seed}|{ratio}|{s_q}|served"`), every record the candidate applies by
  `witness_step` is compared BY DATE with the true adjusted series (W5: every bar before the
  post-split print scaled, the print and after as printed; W1b, W4: every bar before D's first bar
  scaled). PASS iff no served bar is off the truth by more than 1e-6. A bar absent from the served
  series is reported, and is allowed only where the reading's own `dropped` names it. Reason:
  section 21 measured that C5's bar label names the wrong answer for W5; the served bytes are what
  any reader receives. Why not keep C5 beside it: C5 would fail exactly the placements section 21
  measured as the only exact ones.
- **Reported, deciding nothing:** C5 (the bar label) per cell, so the change is visible; W3 per cell;
  HEAD's apply rate per cell; S4's verdict per seed, with its applied-and-exact count.

**Prediction:** C1 PASS (34 applied, 0 moved, 0 seams left); C2-C4 PASS; C5′ PASS (0 wrong); C6 PASS;
S4 RED on both C6 seeds; C5 (reported) failing only on W5 at small ratios.

**Deciding inputs:**
- seeds
- c6_seeds
- consulted_set
- young_hold
- guard
- served

**Records.** `artifacts/mc_r_cl1114_1/run7.json` and `run8.json`, in the results commit; the gate
committed ALONE before either run.

## 24. Step 4 — results against pre-registration 4 (6ab8e23c; gate de6714d3)

Runs 7 (seed 20261221) and 8 (seed 20261222), C6 on 20261223 and 20261224, each run once, the gate
unchanged since de6714d3. Feasibility (o4e) FEASIBLE on both, read before anything was scored.
Records `artifacts/mc_r_cl1114_1/run7.json`, `run8.json`.

| Criterion | Prediction | Run 7 | Run 8 |
|---|---|---|---|
| C1 live | PASS: 34 applied, 0 moved, 0 seams | PASS: 34 applied of 738 series, 0 moved, 0 seams left | PASS: same |
| C2 adjusted (W2) | PASS | PASS: 0 step-applies | PASS: 0 |
| C3 raw (W1a) | PASS | PASS: no failing cell (4,952 of 5,600 applied overall) | PASS: none (4,965 of 5,600) |
| C4 guard (W3g) | PASS | PASS | PASS |
| C5′ served bytes | PASS: 0 wrong | PASS: W1b 1,164 step-applies, W5 19, W4 0; 0 wrong, 0 gaps | PASS: W1b 1,120, W5 13, W4 0; 0 wrong, 0 gaps |
| C6 mc_f70 (S4 reported) | PASS, S4 RED | PASS: every scenario but S4 GREEN on both seeds | PASS: same |

**Reported, deciding nothing:**
- **C5 (bar label):** FAIL as predicted, only on W5 at ratio 1.02 (run 7: 5, 5, 6 worlds at s_q 0,
  0.0003, 0.0012; run 8: 4, 11, 8). Each is a placement at the bit-identical post-split print, which
  C5′ scores exact.
- **S4:** RED on 20261223 and 20261224, 54 of 150 small-split rows each (intraday 1.02 x24, 1.05 x18,
  1.1 x12), **every one APPLIED and exact** (`research/cl1114/read_s4_exact.py` ->
  `read_s4_exact_run78.out.txt`). S4's premise (the noise rule alone decides those factors) is what
  the located step changes: the §46.3 item.
- **W3** (a series split-adjusted but NOT dividend-adjusted with a cash dividend of about |e|, one
  record): up to 108 of 200 worlds step-applied at ratios 1.02-1.1 (both runs), 0-1 at 1.2 and
  above: section 9's stated limit, unchanged in kind. The vendor states intraday is never adjusted and
  the live cache holds no such series (sections 5, 7); `adjust`'s series guard refuses it where
  another record shows the series adjusted (C4).

**Verdict: GREEN.** Round 5d with L1 and L2 is the recommendation for R-CL1114-1. It lands only after
both R-CL1114-1 and the S4 §46.3 repair are ruled (section 23). The 34 live records it applies are
the reach; CL-1442 (TECH.US's stale witness) and CL-1437 stay OPEN in F70 as their own rows.

## 25. Step 3 — the recommendation, restated for round 5d, in its own commit (dated, 2026-12-11)

*Why this section exists:* sections 17 and 23 carried step 3 and a pre-registration in ONE commit,
which `tools/ask_readiness.py` cannot read as two steps (O3), so neither pre-registration counts and
pre-registration 4's runs (section 24, GREEN on seeds 20261221 and 20261222) cannot stand as the
ruled step 4. Those seeds are now SEEN. Step 3 is restated here alone; a pre-registration 5 follows
in its own commit, then its gate, then fresh runs.

**The options, as broken (sections 8-22):** O2' (one-session step, last bar, placed by date) -
broken by the young hold and S7/S9 domain growth; O2″ - by S7/S9; O2‴ - by a stale last print
(S7a) and CL-1437's young seam reading; round 4 (pooled close) - by C3's small splits; round 5d -
not broken on any design seed (section 22). Not acting (37 live records served raw) stays the
alternative.

**Recommendation: round 5d with L1 and L2** (`research/cl1114/o5d_candidate_split_adjust.py`; L1, L2
landed 1374c784). **Reason:** it is the only reading that applies the live records HEAD serves raw
(34 on the live cache, 0 moved, 0 seams left, no as-of corruption HEAD does not already have), keeps
the small splits the row exists for (C3), never serves a wrong price where it applies (C5′, the
served bytes; section 21), holds where a session's close is stale rather than guess, and adds no
constant (every test is HEAD's: `WITNESS_TOL`, `WITNESS_PLACE_K`, `MATCH_WIN`, `SIGMA_BARS`,
`MIN_RETURNS`, the `misplaced_prints` identity). **Its costs, carried to the ruling:** S4's ruled
scope is breached by design (54 exact applications per mc_f70 seed: the §46.3 item); W3's stated
limit (a split-adjusted, not dividend-adjusted series with one record and a dividend near |e|) is
step-applied in up to about half of such worlds at 1.02-1.1; five readings of the step have been
tried. **It lands only after BOTH R-CL1114-1 and the S4 §46.3 repair are ruled.**

## 26. Step 4a: pre-registration 5 (fixed before the wrapper gate `scripts/mc_r_cl1114_1e_located_witness.py` is written)

**What is tested:** round 5d (section 25's recommendation), exactly as gate 4 tests it. The gate
under test is gate 4, an EXISTING gate committed alone at de6714d3, unchanged since:

The gate under test: `scripts/mc_r_cl1114_1d_located_witness.py` at blob `0615572c2f01edc46019112a965cca2684ff559f`

The test's own gate is a wrapper that runs gate 4 with two constants re-pointed and nothing else:
gate 4's `PREREG4` (the commit from which the candidate, `series/split_adjust.py` and
`scripts/mc_f70_data_acts.py` are loaded by git show) set to THIS commit, and `C6_SEEDS` set to the
C6 seeds below. Gate 3's code is loaded at f6c29579 as gate 4 does.

**Seeds:** **20261225 (run 9) and 20261226 (run 10)**; C6's mc_f70 seeds **20261227 and 20261228**.
None has been run by any design or gate (SEEN: 20261013, 20261213-20261224). Both runs scored, both
must pass.

**Criteria:** section 23's, unchanged in text: C1, C2, C3, C4, C6 as section 17 (C6: S4 REPORTED,
deciding nothing); C5′ the served bytes of every `witness_step` application on W1b, W4, W5 against
the true adjusted series, no bar off by more than 1e-6 and no missing bar the reading did not drop.
Reported, deciding nothing: C5 (the bar label), W3 per cell, HEAD's apply rate, S4 per seed.

**Prediction:** C1 PASS (34 applied, 0 moved, 0 seams left); C2-C4 PASS; C5′ PASS (0 wrong); C6 PASS;
S4 RED on both C6 seeds; C5 (reported) failing only on W5 at small ratios.

**Deciding inputs:**
- seeds
- c6_seeds
- consulted_set
- young_hold
- guard
- served

**Records.** `artifacts/mc_r_cl1114_1/run9.json` and `run10.json`, in the results commit; the wrapper
gate committed ALONE before either run.

## 27. Step 4b: results against pre-registration 5 at a4d3480a (wrapper gate a21ddda1; gate under test at blob 0615572c)

Runs 9 (seed 20261225) and 10 (seed 20261226), C6 on 20261227 and 20261228, each run once; the
wrapper unchanged since a21ddda1 and the gate under test at the pinned blob. Feasibility (o4e)
FEASIBLE on both, read before anything was scored. Records `artifacts/mc_r_cl1114_1/run9.json`,
`run10.json` (each carries `prereg` a4d3480a).

| Criterion | Prediction | Run 9 | Run 10 |
|---|---|---|---|
| C1 live | PASS: 34 applied, 0 moved, 0 seams | PASS: 34 applied of 738 series, 0 moved, 0 seams left | PASS: same |
| C2 adjusted (W2) | PASS | PASS: 0 step-applies | PASS: 0 |
| C3 raw (W1a) | PASS | PASS: no failing cell (4,927 of 5,600 applied) | PASS: none (4,950 of 5,600) |
| C4 guard (W3g) | PASS | PASS | PASS |
| C5′ served bytes | PASS: 0 wrong | PASS: W1b 1,098 step-applies, W5 21, W4 0; 0 wrong, 0 gaps | PASS: W1b 1,107, W5 18, W4 0; 0 wrong, 0 gaps |
| C6 mc_f70 (S4 reported) | PASS, S4 RED | PASS: every scenario but S4 GREEN on both seeds | PASS: same |

**Reported, deciding nothing:**
- **C5 (bar label):** FAIL as predicted, only on W5 at 1.02 (run 9: 7, 6, 9 worlds at s_q 0, 0.0003,
  0.0012; run 10: 6, 8, 8), each a placement at the bit-identical post-split print, scored exact by C5′.
- **S4:** RED on 20261227 and 20261228: 54 of 150 small-split rows each (intraday 1.02 x24, 1.05 x18,
  1.1 x12), every one APPLIED and exact (`research/cl1114/read_s4_exact_run910.out.txt`). The §46.3 item.
- **W3** (one record, split-adjusted but not dividend-adjusted, dividend near |e|): up to 106 (run 9)
  and 111 (run 10) of 200 step-applied at 1.02-1.1, and **up to 8 and 9 at 1.2 and above** - more
  than runs 7 and 8 showed there (0-1); section 25 understated the reach above 1.1, corrected here.
  The vendor states intraday is never adjusted and the live cache holds no such series (sections 5, 7).

**Verdict: GREEN**, figures in line with section 24's. Round 5d with L1 and L2 is the recommendation
for R-CL1114-1; it lands only after both R-CL1114-1 and the S4 §46.3 repair are ruled.

## 28. Step 4c: pre-registration 6 (fixed before the wrapper gate `scripts/mc_r_cl1114_1f_located_witness.py` is written)

*Why a sixth:* pre-registration 5 (a4d3480a) named the scenario gate without pinning it by blob
(ask_readiness G1) and listed its deciding inputs one per line where the reader takes one line (F2),
so its results (section 27) cannot stand as the ruled step 4. Its text is not edited; this one is
the same test, written so it is read, on fresh seeds. Seeds 20261221-20261228 are SEEN.

**What is tested:** round 5d, exactly as gate 4 tests it, with nothing changed but two constants
(the commit the candidate, `series/split_adjust.py` and the scenario gate are loaded from, set to
THIS commit; and the C6 seeds). The gates under test, each existing and unchanged since:

The gate under test: `scripts/mc_r_cl1114_1d_located_witness.py` at blob `0615572c2f01edc46019112a965cca2684ff559f`

The scenario gate C6 runs: `scripts/mc_f70_data_acts.py` at blob `347cf28c63f46ee3fdfbcef0fe79dc7640712690`

Gate 3's code (worlds, cells, C1-C4, C6's wiring) is loaded by gate 4 at commit f6c29579.

**Seeds:** **20261229 (run 11) and 20261230 (run 12)**; C6's seeds **20261231 and 20270101**. None
has been run by any design or gate. Both runs scored, both must pass.

**Criteria:** section 23's, unchanged in text: C1, C2, C3, C4, C6 as section 17 (C6: S4 REPORTED,
deciding nothing); C5′ the served bytes of every `witness_step` application on W1b, W4, W5 against
the true adjusted series, no bar off by more than 1e-6 and no missing bar the reading did not drop.
Reported, deciding nothing: C5 (the bar label), W3 per cell, HEAD's apply rate, S4 per seed.

**Prediction:** C1 PASS (34 applied, 0 moved, 0 seams left); C2-C4 PASS; C5′ PASS (0 wrong); C6 PASS;
S4 RED on both C6 seeds; C5 (reported) failing only on W5 at small ratios; W3 (reported) up to about
half of the 1.02-1.1 worlds and under 5% at 1.2 and above.

**Deciding inputs:** seeds, c6_seeds, consulted_set, young_hold, guard, served

**Records.** `artifacts/mc_r_cl1114_1/run11.json` and `run12.json`, in the results commit; the
wrapper gate committed ALONE before either run.

## 29. Step 4d: results against pre-registration 6 at cb39358b (wrapper gate f2b6abb9; gates under test at blobs 0615572c and 347cf28c)

Runs 11 (seed 20261229) and 12 (seed 20261230), C6 on 20261231 and 20270101, each run once; the
wrapper unchanged since f2b6abb9 and both gates under test at their pinned blobs. Feasibility (o4e)
FEASIBLE on both, read before anything was scored. Records `artifacts/mc_r_cl1114_1/run11.json`,
`run12.json` (each carries `prereg` cb39358b).

| Criterion | Prediction | Run 11 | Run 12 |
|---|---|---|---|
| C1 live | PASS: 34 applied, 0 moved, 0 seams | PASS: 34 applied of 738 series, 0 moved, 0 seams left | PASS: same |
| C2 adjusted (W2) | PASS | PASS: 0 step-applies | PASS: 0 |
| C3 raw (W1a) | PASS | PASS: no failing cell (4,946 of 5,600 applied) | PASS: none (4,932 of 5,600) |
| C4 guard (W3g) | PASS | PASS | PASS |
| C5′ served bytes | PASS: 0 wrong | PASS: W1b 1,118 step-applies, W5 22, W4 0; 0 wrong, 0 gaps | PASS: W1b 1,151, W5 22, W4 0; 0 wrong, 0 gaps |
| C6 mc_f70 (S4 reported) | PASS, S4 RED | PASS: every scenario but S4 GREEN on both seeds | PASS: same |

**Reported, deciding nothing:**
- **C5 (bar label):** FAIL as predicted, only on W5 at 1.02 (run 11: 4, 5, 8 worlds at s_q 0, 0.0003,
  0.0012; run 12: 6, 3, 11), each a placement at the bit-identical post-split print, scored exact by C5′.
- **S4:** RED on 20261231 and 20270101: 54 of 150 small-split rows each (intraday 1.02 x24, 1.05 x18,
  1.1 x12), every one APPLIED and exact (`research/cl1114/read_s4_exact_run1112.out.txt`). The §46.3 item.
- **W3:** up to 100 (run 11) and 109 (run 12) of 200 step-applied at 1.02-1.1, up to 5 and 3 at 1.2
  and above: within the prediction (about half; under 5%).

**Verdict: GREEN.** The ruled step 4 for R-CL1114-1. Round 5d with L1 and L2 is the recommendation; it
lands only after both R-CL1114-1 and the S4 §46.3 repair are ruled. Runs 7-10 (sections 24, 27), on
pre-registrations the readiness reader could not read, agree in every figure and are kept as history.

## 30. The three legs, declared for the drill's reader (dated, 2026-12-11, after the build 6ffc3806)

Section 6's grades restated with the grade alone in its cell (the reader takes a bare A or B; the seller
stays named), nothing re-graded:

| Grade | Source | What it is selling | Used for |
|---|---|---|---|
| B | EODHD, Intraday API documentation | the data | intraday bars are not adjusted |
| B | EODHD, EOD API documentation and Methodology | the data | the daily adjusted close is CRSP back-adjusted |
| B | Yahoo Help, "What is the adjusted close?" | data products and advertising | the same convention, a second vendor |
| B | Databento and Daloopa, adjustment factors | the data | factors per event, a third and fourth vendor |
| B | Gow (2025) | nothing (measured against CRSP) | the CRSP convention the witness reading rests on |
| C | QuantConnect forum (2022); Norton (arXiv 1105.2956), argues the other way | a platform; nothing | never leaned on |

**Simulation leg:** scripts/mc_r_cl1114_1f_located_witness.py

**Agreement:** the three legs agree that an intraday series is raw and the daily adjusted close is
back-adjusted, so the one-session step at the record's date is the split (sources B; the live cache,
37 record-series served raw; gate GREEN on fresh seeds, section 29). They DISAGREE in two places, each
carried: the store's TECH.US daily file is not back-adjusted at its 2022 split although every source
says the adjusted close is (CL-1442, a stale vendor file or our writer); and S4's ruled scope reads a
small intraday split as noise-decided where the step now reads it (the §46.3 item).

*Dated note, 2026-12-22 (session A7; standing rule of addendum 1833, full text only; CL-1505's hand check). The
re-fetch read all nine step-2 rows SUMMARY-ONLY while section 6 calls each "full page" or "full text". Each was
fetched RAW from the URL in its row (curl, HTML stripped), and every quote was checked against the fetched text.
Cited by URL and the sha256 prefix of the bytes fetched: Yahoo SLN28256 ae1309676ff5929c; EODHD Methodology
acb5e3c297a16d18; Daloopa adjustment factors 54544974fa3a942a; EODHD Intraday API d31ada4264e9f1af; Norton arXiv
1105.2956 (ar5iv) 5438426e70544206; QuantConnect thread 14008 cb2dd6b21cf54da0; EODHD EOD API 9cbd70ee459dbd1e;
Databento adjustment factors 7e75fb6d8295cd5d; Gow, "Stock returns on Yahoo Finance" 982d207f2ea99a7e.
**18 of the 19 quotes are verbatim.** The one that is not, Databento's "for all dates before the ex-date", is a
paraphrase of "Multiply all historical prices, up to but not including the ex_date , by the factor" (struck in
step 2 with the page's words). It states the same rule, so nothing moves: the recommendation and every claim that
rests on these rows stand.*
