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
