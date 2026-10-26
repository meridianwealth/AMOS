# R-CL308 — the held book reads the void list and station 1's defect verdict

*F03 `DATA-GATE-GATES-NOTHING`, fault CL-308. Session adaptive-apex-oneclick-prod-8a, handed by Hussain in session,
2026-10-26. Code: `adaptive_apex/research/held_book.py` (`member_data`, `held_book_members`, `load_held_book`).
Gate: `scripts/mc_cl308_held_book_data.py`. Tests: `tests/test_held_book_data_verdict.py`. Records: the
CL-308 folder under `artifacts/` (pre-registration, its hash chain, every simulation run).*

## 1. Route (R4, in order; the step that answered)

**The claim, with its file and quote.** `adaptive_apex/research/held_book.py` `held_book_members`: *"rets, _ =
replay_daily_returns(fz["family"], fz.get("params", {}), series, cost)"* — every admitted member with a declared
score is replayed on its series as read; no defect reading and no void list is consulted.

1. **Our own cached data.** `data/cache/MXNZAR_FOREX_daily.csv` (fetched 2026-10-25): 0.0009 through 2025-05-01,
   0.9459 from 2025-05-02; the 2026-10-12 reverse step of the row is gone (the vendor restated it). The pre-2025
   history carries one significant digit: S-BG-7900's replayed returns are 97.2% exactly zero, its tenth percentile
   0.0, its extremes fake 14–22% tick steps. Its replay was never in position across 2025-05-02. **The row's
   mechanism (the seam) is not what harms the book; quantisation is.**
2. **The failing thing's own docstring.** `held_book.py` names its R-002 basis and CL-147/CL-279 series rules and
   says nothing on data defects or voids — silence, which is the defect claim SURVIVING (R4 (b)).
3. **Provenance and scope.** `config/void_evidence.yaml`: S-BG-7900, S-BG-7903, S-BG-17968, S-BG-17971 VOID,
   ruled 2026-10-09, Hussain *"void them"* (ledger addendum 665 §1): *"VOID as not evidence and out of the forward
   book"*; built 2026-10-12 for intake, T0 and T1 only. **A contradiction between two owners (R4 (a)): the ruling
   says out of the forward book, the held book weights the void member at 1.745, third-heaviest.**
4. **Who consumes the value.** g4 (`judge.g4_correlation_to_book`) — a RECORD: *"g3 and g4 record; their unruled
   thresholds cannot fail anything"* (`judge.py` near line 308); `final` never reads it; no module under
   `testing/`, `runtime/` or `execution/` reads it. The scorecard column and the post-test record carry it.
5. **The store of what happened.** Measured below (§5).
6. **The ledger.** Addendum 777 logged CL-308 with Needs-a-ruling YES on the premise that g4 is a decision-path
   number; step 4 shows it is recorded only. Addendum 665 carries the void ruling. No later disposition.

## 2. Differential (premature closure is the commonest error — Graber 2005)

- **G1 (the row's): a unit seam's returns reach the book.** Separated by measurement: the member never held a
  position across the seam; the step up is never in a LOWER tail. Rejected as the cause of today's harm, kept as a
  mechanism (a step DOWN is a lower-tail leverage point: §6).
- **G2: quantisation.** 97% zero returns put the member's tenth percentile at 0.0, so nearly every day is "in its
  tail" and the pair is an artefact of the estimator. Confirmed (§5, §6).
- **G3: the void is not read.** Confirmed by reading the loader and the void store (§1 step 3).
- **G4: the member is simply uncorrelated (no defect).** Separated by CHFZAR, another FX stretch-reversion member:
  its pairs are measured on clean data; S-BG-7900's are not measurable on clean data at all (its post-seam span is
  373 bars).

## 3. Gap (R3)

**Missing:** the held book has no data verdict and no void reading. **What it does today:** it weights a voided
member on a quantised series, lowering every other member's g4 by 0.08–0.12 (the permissive direction), and would
take any future member's defective series as read. **What the mechanism does that no check requires:** it applies
station 1's own GATING lines and window to EVERY window the replay reads (station 1 reads only the newest), it
reuses CL-40's repair before judging a seam, it records frozen runs it deliberately does not act on, and it names
every verdict in the report.

## 4. Classification

g4 is recorded, not gating (§1 step 4). Applying the void is the act a standing ruling owes. The data verdict
changes a recorded figure: not one of step 6's HALT classes. **R-CL308-1 (which defects drop which returns) was
self-resolved and break-tested, presented through amos-assistant, and RULED by Hussain 2026-10-26, *"yes"*,
together with the void (ledger addendum 882).** The first version presented (v2, split) was corrected to v3 before
the ruling, when the shipped-path gate refuted it.
**Should a g4 threshold ever be ruled, this becomes a decision-path number and R-CL308-1 must be re-presented.**

## 5. Pre-mortem — "this failed in a month: why?"

- A rule with a long warm-up lost history to a remedy that restarts it — **happened in this build** (v2, §6) and is
  the reason the shipped design never restarts the rule.
- A frozen-feed window splits real history — measured harmless to the statistic, so recorded only.
- The oldest window is shorter than 504 bars and its zero share noisier — AMD's first 199 bars (1990, 1/8-dollar
  ticks, share 0.232) are dropped; a LIMIT, stated.
- A future vendor restatement changes a verdict between runs — the verdict is recomputed each load, never stored.

## 6. Research, graded (primary sources; quotes read in the source's own text)

| Grade | Source | Quote | What it implies |
|---|---|---|---|
| A | Harris (1990), *JFQA* 25(3) 291–306 | "Stock price discreteness adds noise to price series. The noise increases return variances and adds negative serial correlation to return series." | Discreteness BIASES the moments a correlation normalises by; at 97% zero returns no signal is left to correct, so rescaling (repair) has nothing to work on. |
| A | Münnix, Schäfer & Guhr (2010), *Physica A* 389(21) | "the tick-size can distort the calculation of correlations ... especially relevant when the ratio of the price to the tick-size is sufficiently small." | MXNZAR's pre-2025 price/tick ratio is about 9. Shown intraday: daily is an extrapolation, tested here by simulation. |
| A | Devlin, Gnanadesikan & Kettenring (1975), *Biometrika* 62(3) | "bivariate observations that may unduly influence the sample correlation coefficient" | A single step DOWN inside the lower tail dominates Pearson: masking the step's return is the minimum. |
| A | Ince & Porter (2006), *J. Financial Research* 29(4) | "naive use of TDS data can have a large impact on economic inferences" | Screen vendor series before use. |
| A | Schafer & Graham (2002), *Psychological Methods* 7(2), p. 155 | "the underlying principle of AC analysis— to make use of all the available data— is eminently sensible" | Keep every clean bar; each pair carries its own n, and a thin pair reads unmeasured (R-CL-25). |
| A | Shumway (1997), *J. Finance* 52(1) | "the omitted delisting returns are large" | Against EXCLUDING a member for hard-to-measure data: it biases the book away from stressed instruments. |
| A | Simmons, Nelson & Simonsohn (2011), *Psychological Science* 22(11) — **argues the other way** | "flexibility in data collection, analysis, and reporting dramatically increases actual false-positive rates." | Every design was pre-registered and every refuted one kept; the rule applies to every member. |
| A | Menkveld et al. (2024), *J. Finance* — **argues the other way** | "NSEs turn out to be sizable" | The spread across remedies is reported (§7), not only the chosen figure. |
| B | Rossi (2011), MPRA WP 38303 (unrefereed; sells nothing) | "Ince and Porter (2006) exclude stocks trading below 1$ to avoid issues with discrete price jumps driven by Datastream rounding practice." | The published screen drops the ROUNDED span — the shape of the chosen quantised-window drop. |
| B | Rossi (2011), describing Bartram | "excludes stocks with zero returns for more that 30% of the weeks in a year" | A zero-return screen per span, as station 1's quantised line (0.2) is. |

Cited and not quoted, shaping nothing: Rosenberg & Houglet (1974), Bennin (1980), Gottlieb & Kalay (1985),
Devlin et al. (1981). No peer-reviewed source on FX vendor errors was found; the FX case rests on the simulation.

## 7. Measured on this tree, and the simulation (D and E)

**Measured on our own stores (2026-10-26, read-only, `data/tester/*`, `data/cache/*`).** Live g4 leave-one-out,
before → void applied → void plus R-CL308-1 (v3): S-BG-0238 0.223 → 0.303 → 0.300; S-BG-0239 0.294 → 0.371 →
0.375; BH-ISUS-001 0.315 → 0.423 → 0.423; S-BG-7685 −0.044 → −0.035 → −0.035; S-BG-11265 0.212 → 0.290 → 0.290;
S-BG-14325 0.223 → 0.343 → 0.342. The void moves every member by 0.08 to 0.12; R-CL308-1 by at most 0.004 (the
AMD members' first 199 bars, 1990, quantised at 1/8-dollar ticks; CHFZAR's 2008–2010 frozen run recorded only). Census over the 1,337 daily caches (station 1's checks on every 504-bar window):
310 carry a defect somewhere; 138 in their newest window (station 1 already refuses those at creation).

**The simulation (`scripts/mc_cl308_held_book_data.py`; pre-registration and runs under the CL-308 folder in
`artifacts/`, hash-chained).** Lower-tail pair against the clean-series truth; 6,000-bar worlds; plants clean
(twin), frozen, quant_seam, seam_up, seam_down.

| version | seeds | design | verdict by its own rule |
|---|---|---|---|
| v1 | 7, 11, 20261026 | cut at the last defect (and exclude, mask, segments) | **REFUTED**: frozen and seam_up as read err 0.001–0.005, cut 0.04–0.06 |
| v2 | 101, 202, 20261027 | split at seams and quantised windows (sim rule, 40-bar warm-up) | chosen in simulation; **REFUTED on the shipped path** (WARMUP 252): seam_up 0.015–0.023 vs 0.002–0.006 |
| v3 | 303, 404 | drop the step return and the quantised windows' returns (shipped path) | **CHOSEN**: quant 0.043–0.058 vs 0.199–0.221 as read; seam_down 0.002–0.006 vs 0.010–0.034; frozen and seam_up equal; fabricated ≤ 0.017 |

The gate re-measures v3 at 101, 202 and the run day: GREEN; `--plant-as-read` RED on I2, `--plant-split` RED on
I3, `--plant-no-void` RED on I5 (real leg). Two runs of one seed diff empty.

## 8. Break-test before adopting

- **Reused holdout:** none; v3's choice was made on seeds no earlier version saw.
- **Hindsight labels:** the verdict reads only the series itself, at load time.
- **Small N per cell:** 60 worlds per kind per seed, 15–42 paired; the margins (0.15 on quantisation) are ten
  times the tolerance.
- **Uncounted trials:** three designs, all recorded; two refuted, kept.
- **Cost differences:** none — the replay is whole, so no extra entry is charged (v2's split would have added one).
- **A settled ruling re-opened:** none — CL-40's five steps run first, unchanged; nothing is rescaled; the void is
  the ruling applied; station 1's lines and window are read, not changed.
- **A module duplicated:** none — `data_defects`, `data_gate.finding`, `seam_repair.repair`, `forward_holds.voided`
  are called.

## 9. Reconciliation

The code ran no check and no void; the vault ruled the void (665) and ruled station 1's lines; the research
favoured cutting the defective span (B: Ince & Porter, Bartram) and masking a lone outlier (A: Devlin et al.). They
disagreed on ONE point and the simulation settled it: cutting the whole history after a defect (the research's
(b) as first read) discards clean bars, and the statistic is harmed only by the defective span. Read per span,
(b) is exactly the chosen drop of quantised windows; (d) is the seam step. The row's YES rested on a premise
(g4 decides) the code refutes.

**Agreement:** the three legs agree that quantisation must not reach g4 and that a lone step down must be masked;
the research and the first simulation disagreed with the shipped-path gate on cutting or restarting, and the
shipped path, measured with the estate's own 252-bar warm-up, decided.

## 10. LIMITS

- g4's `if not pairs: continue` skips a member with fewer than 60 aligned dates without counting it — a CHECK
  defect, not this build's (R3), logged through the door.
- The oldest window may be shorter than 504 bars; its zero share is noisier (AMD 1990, 199 bars).
- A frozen run is recorded, never acted on, by measurement — a future statistic that reads the frozen days could
  need it.
