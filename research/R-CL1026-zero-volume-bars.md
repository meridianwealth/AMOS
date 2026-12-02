# R-CL1026 — zero-volume holiday bars far from both neighbours: where they reach, and the rule that drops them

F03 `DATA-GATE-GATES-NOTHING`, row **CL-1026** (K04), session A1, worktree
wt-A1, 2026-12-02. Handed by amos-assistant after F25 (batch B-2026-11-30,
Hussain "approved"). Found under F18 / R-CL97-1
(`research/R-CL97-1-bad-print-alter.md`, its side finding), measured there by
`research/measure_cl97_zero_volume_bars.py`.

## 1. Route (R4, the defect claim with its file and quote)

**The claim, as the row states it** (vault `05-build/open-items.md`, CL-1026):
*"NOVO-B.CO holds 32 such bars from 2001-12-24 to 2006-06-05, on Danish
exchange holidays, 30 of them at exactly 2x the previous close (adjusted and
raw alike), and the creation loop judges them as prices."* The file and
quote: `data/cache/NOVO-B_CO_ohlcv.csv`, 2003-04-17
`480.0,480.0,480.0,480.0,15.1158,0.0` after 2003-04-16
`243.0,247.0,237.5,240.0,7.5579,12064000.0`.

1. **Our own cached data — answered part of it.** The bars are real in the
   `_ohlcv` file. But the series the creation loop judges is NOT that file:
   `market_data.cache_path` serves `1d` from `{stem}_daily.csv` (suffix
   "daily"), and NOVO's `_daily.csv` (EODHD adjusted close, fetched
   2026-12-02) does not carry 2003-04-17/18/21 or any of the others: measured,
   59 dates are in `_ohlcv` only, 55 of them zero-volume, the other file
   carries 2 dates `_ohlcv` lacks.
2. The failing thing's docstring: `data_defects.py` (*"DEFECT checks ... are
   kept apart"*), none reads volume — true, and not the reach.
3. Provenance and scope: the measure script read `*_ohlcv.csv` only; its
   scope was the file, not the served series.
4. **Who consumes the value — answered the rest.** `_ohlcv` rows are read as
   PRICES by `series/adjusted_source.resolve` (g4's held book via
   `held_book.load_adjusted_series`, T2's metrics, `cache_provenance.
   data_file_for`; CL-279), which takes the newest adjusted file and **on a
   tie the `_ohlcv` one**. `loop_background._session_plan` reads `_ohlcv`
   opens keyed on the JUDGED series' dates only, so a date the daily lacks is
   never read there. `aux_feeds` reads volume, not price.
5. The store of what happened: the held book on the live tree has 23 members
   (`held_book.load_held_book`), none of the 9 stems; `resolve` today picks
   `_ohlcv` for 8 of the 9 (all but NOVO, whose daily is one bar newer).

**The step that answered: 4 (who consumes), with 1.** The row's last clause
is refuted for NOVO (clause (a): the two vendor products disagree on which
days exist; that contradiction IS the finding). The reach is the money-path
reader, latent today, switched on by nothing more than which file was
refreshed last.

## 2. Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1 the creation loop judges the 2x bars (the row's reading) | the bars exist in `_ohlcv` | the served `_daily` lacks every one of the 55 dates (measured) | **refuted** for NOVO |
| G2 zero-volume bars in general are unpriced days that reach judged series | 44,990 zero-volume bars on served series | FX files report 0 on every bar; crypto eras pre-volume report 0; 1,651 such bars move on the 1h record | not a defect class: "not reported" ≠ "no trade" |
| G3 the money-path reader can be switched onto the file carrying holidays at 2x by a tie | `resolve`'s tie rule (CL-279, *"on a tie the `_ohlcv` file"*); 8 of 9 stems resolve to `_ohlcv` today | NOVO resolves to `_daily` today; no affected stem is held today | **the gap**, latent |
| G4 a far-from-both residue on served series (ARB-USD.CC 2015-16) | 9 bars at zero volume flanked by volume | pre-2023 ARB is not established as the same asset, no 1h record; not a holiday shape | out of scope, stated limit |

## 3. Gap (R3)

**What is missing:** a reader of the `_ohlcv` product has no way to know a bar
is a day the market did not trade, although the vendor's own two records say
so together (volume 0, and the vendor's daily product omits the date).
**What the system does today in its absence:** `adjusted_source.resolve`
returns those bars as prices whenever `_ohlcv` wins or ties; for NOVO that is
55 bars, 48 at about 2x both neighbours, each a doubled day and its return
back. Today 0 values move only because NOVO's daily is newer and NOVO is not
held.

**What the mechanism does that the check does not require:** it runs for
EVERY stem on every read, not NOVO; it records each dropped bar with its
original value on the read's own record (`as_record()["non_trading"]`); it
refuses to treat an unread volume as zero; and it says NOT_JUDGED, never
CLEAN, where either record is missing.

## 4. Classification

Engineering. Against the delegation interval: no money moved, no venue
order, no universe or compliance change, no §51/§46.3 amendment, no
append-only rewrite, no external send, and **no new number** — the rule reads
two records and carries no threshold. It does sit on a money-path reader
(CL-279's), so the before/after was measured first: **0 of 1,345 stems' rows
move on the live cache** (`artifacts/cl1026_zero_volume/resolve_before.json`
vs `resolve_after.json`, sha-256 of every stem's rows). Surfaced to
amos-assistant as information, not as a ruling.

## 5. Pre-mortem

Assume this failed in a month. Why?
- **The vendor's daily product loses a real trading day** (a refetch gap):
  a zero-volume real day absent from it would be dropped. Bounded: the bar
  must also carry volume exactly 0.0, and a dropped bar merges two returns
  into one rather than erasing a move; recorded with its value either way.
- **Both products carry a holiday at 2x** — the rule keeps it (one record is
  not two). None measured; stated limit.
- **The sibling is a different instrument** (CL-415's sibling identity):
  dates would still be dates of trading on its venue; the drop is still
  bounded by volume 0.
- **A future reader of `_ohlcv` prices outside `resolve`** (a script calling
  `get_daily_ohlcv` for closes) bypasses the rule. Research scripts do today
  (`mc_joint_signal_replay*.py`, `measure_proxy_fidelity.py`); no loop does.

## 6. Research, graded

Research leg run 2026-12-02 (a research-leg agent, sources read at the URLs
named; depth stated).

| Grade | Source | Finding (verbatim) | Scope / depth |
|---|---|---|---|
| A | Ince & Porter (2006), "Individual Equity Return Data From Thomson Datastream: Handle With Care!", J. Financial Research 29(4) | *"after careful screening of the TDS data, inferences drawn from TDS data are similar to those drawn from CRSP"* | abstract only; the specific holiday screen was NOT read in the paper (second-hand), so it is not leaned on |
| A | Lesmond, Ogden & Trzcinka (1999), RFS 12(5) — **argues the other way** | *"The feature of the data that allows for the estimation of transaction costs is the incidence of zero returns."* | abstract; zero-return days on OPEN-exchange days carry information: do not delete real zero-trade days |
| A | Bekaert, Harvey & Lundblad (2007), RFS 20(6) — **argues the other way** | *"Our main liquidity measure is a transformation of the proportion of zero daily firm returns"* | NBER abstract; emerging markets, open days only |
| B | EODHD, llms-full.txt "Historical EOD Prices" (EODHD sells this data) | *"Filter out days with `volume == 0` (occasional zero-volume flat candles)"* | primary; blanket advice, no market named; "flat candles" does not describe a 2x close |
| B | EODHD EOD API page (sells the data) | funds' *"volume is reported as zero because funds do not trade on an order book"* | primary; zero volume is NOT always no-trade, by the vendor's own word |
| C | Erasmus Data Service Centre, "Non-trading days in Datastream" | *"the closing price (datatype P) is repeated when the exchange was closed due to a holiday"* | library guide; padding exists in vendor data, there as a repeat, here as 2x |
| E | test each candidate against EODHD's exchange-holiday calendar for XCSE | — | worth pre-registering; not built (a fetch, and one venue) |

Decide on A, let B shape, never lean on C: no A source covers this exact
pattern. The A sources set the boundary — real zero-trade days carry
information and must be kept — and the B source's blanket "filter volume 0"
is contradicted by the same vendor's own fund note and by our stores (G2).
The rule therefore drops only where two vendor records agree, and keeps every
zero-volume day the vendor's daily product carries.

## 7. Reconciliation

- **Code (what runs):** the creation loop judges `_daily`; `resolve` judges
  by last bar and takes `_ohlcv` on a tie; nothing reads volume as evidence.
- **Vault (what was ruled):** CL-279 (addendum 751) ruled the tie-break so a
  tie reads exactly as before; R-CL97-1 alters a bar only where a second
  record refutes it. CL-39 sub-ruling 6 keeps the neighbour rule watch-only.
- **Research:** keep real zero-trade days (A); vendor padding exists (C).
- **Where they disagree, and why:** the row (vault) said the creation loop
  judges the bars — a stale reading of scope (the measure read the file, not
  the served series). The B source says drop every volume-0 bar — an
  assumption our stores overturn (FX, crypto eras, funds). The reconciled
  picture: drop where the vendor contradicts itself in the direction of
  "no trading day", and nowhere else. The CL-279 tie-break is NOT re-opened.

## 8. Own measurement (measured on the live cache, 2026-12-02)

Store: `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache`, read-only.

- `research/measure_cl1026_reach.py` (`artifacts/cl1026_zero_volume/reach_run1.json`):
  441 `_ohlcv` files, 45,006 interior zero-volume bars, 104 far from both
  sides in 9 series; 73 of the 104 dates are in the served `_daily`, 23 sit
  far there too (20 crypto, 3 US ADRs, 2002-2021); **0 of NOVO's**.
- `research/measure_cl1026_held_reach.py`: `resolve` takes `_ohlcv` for 8 of
  the 9 stems, `_daily` for NOVO (one bar newer).
- `research/measure_cl1026_options.py` (`options_run2.json`), over the 435
  served daily series with volume by date: O2 every zero-volume moved bar
  **26,211 bars / 73 series, 1,651 the 1h file confirms as real**; O1 far from
  both 71 bars / 7 series; O3 print_repair's gate with zero volume as the
  refutation **0**; O5 a flanked zero-volume run ≤ 5 bars 1,264 bars / 64
  series, 56 of 105 with a 1h reading confirmed real (ISUS.LSE 596); O6 O5
  and far 9 bars, all ARB-USD.CC 2015-16.
- `research/measure_cl1026_sibling_absent.py` (`o7_run1.json`), O7 the
  two-record rule over 435 `_ohlcv`/`_daily` pairs: **55 bars dropped, 1
  series (NOVO-B.CO), 48 of them far from both kept neighbours**; 4 bars the
  sibling lacks carry volume (kept); 44,990 zero-volume bars the sibling
  carries (kept).
- `research/measure_cl1026_before_after.py`: every one of 1,345 stems'
  `resolve` rows before and after the build — **0 moved**.

## 9. Options, broken on the stores, and the choice

| Option | Bars altered on the stores | Real moves altered | Breaks on |
|---|---|---|---|
| O2 every zero-volume moved bar | 26,211 | 1,651 (1h) | "not reported" is not "no trade" |
| O1 / O6 far-from-both line 0.3 | 71 / 9 | not readable (no 1h pre-2022) | a new figure in a decision path; misses NOVO on the reader that carries it |
| O3 print_repair gate + zero volume | 0 | 0 | catches nothing |
| O5 flanked run ≤ 5 | 1,264 | 56 | real moves on thin ETFs and crypto |
| **O7 two vendor records agree** | **55 (NOVO only)** | **0 measurable; a drop merges returns, erases no level** | none found |
| O4 watch only | 0 | 0 | the latent reach stays |
| tie → `_daily` | n/a | n/a | re-opens CL-279's settled tie-break |

**Chosen: O7**, built in `adaptive_apex/series/vendor_non_trading.py`, wired
into `adjusted_source.resolve` where it chooses `_ohlcv`.

Break-test (drill step 14): reused holdout — none (no fit); hindsight labels —
none (both records exist at read time, and the drop is by date, not by
outcome); small N per cell — the rule decides per bar from two records, N=55
is a census, not a sample; uncounted trials — seven options, all counted
above; cost differences — none (no cost read); a settled ruling it re-opens —
CL-279's tie-break is kept, the record keeps CL-259's key set where the rule
does not run (`test_the_resolver_is_deterministic_and_the_record_names_every_file`
unchanged and green); an existing module it duplicates — `print_repair`
(1h refutation, daily served series), `first_block` (leading block),
`seam_repair` (seams) each own another shape; none reads volume or the
sibling product.

**Simulation leg (planted run):** tests/test_cl1026_zero_volume_bars.py

No figure moves (O7 carries no threshold), so the leg is the planted run
(CL-888's form) beside the full-store census above: 3 plants on NOVO's own
bytes RED on HEAD 88437fee (holiday bars reach `resolve`, reach
`held_book.load_adjusted_series`, and no record of a drop), and 4 twins on the
same path, healthy (the bar traded; the daily carries it; no sibling; the
daily chosen), whose row assertions hold on HEAD and whose record assertions
need the new field; 9 of 9 green with the build.

**Agreement:** the three legs agree that zero volume alone is not evidence of
a non-trading day (A sources: keep real zero-trade days; our stores: FX and
crypto eras report 0; the vendor's own fund note) and that NOVO's 55 bars are
non-trading days (zero volume, absent from the vendor's other product, on
Danish holidays). They DISAGREE on the vendor's blanket advice to filter every
volume-0 bar (B), which our stores refute at 26,211 bars; the build follows
the stores and the A sources. The row's claim that the creation loop judges
the bars is refuted by the served file; the reach that exists is the
money-path reader, latent today (0 of 1,345 stems move).

## 10. Stated limits, carried

- ARB-USD.CC's 9 bars 2015-16 (zero volume, flanked, far) stay on the served
  series: not established as errors, likely an identity question for a
  pre-2023 token under the same ticker; not built here.
- `get_daily_ohlcv` callers outside `resolve` (research scripts only today)
  read `_ohlcv` closes without the rule.
- A holiday both products carry is not caught (none measured).
