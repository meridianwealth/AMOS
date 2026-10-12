# R-F06 — the trial registry's two blank slots, and the method the judge never logged

*Cluster F06 `TRIAL-REGISTRY-BLANK-SLOTS` — CL-55 (`regime_label`), CL-78 (`cluster_id`),
CL-200 (`clustering_method`, logged by this session through the fault door). 2026-10-09.*

## Route (R4)

The claims, each with its file and quote, and the step that answered:

- **CL-55** — `adaptive_apex/research/trial_registry.py`: `regime_label: Optional[str] = None`;
  every writer (`spawn.py`, `edge_screen.py` `open_screen`, `pilot_test.py` `run_pilot`,
  `scripts/loop_background.py` `judge_survivor`) constructs `Trial(...)` without it.
  **Step 1 (our own data)** answered: `data/trials/kc4_pool.jsonl` measured 2026-10-09 —
  168,075 rows, 84,128 trials, `regime_label` filled on **0**. The row's 69,174 trials are
  re-measured UP; the substance holds.
- **CL-78** — same file, `cluster_id: Optional[str] = None`; the reader is
  `adaptive_apex/reporting/scorecard_writer.py` `write_trial_registry` column 8. Step 1:
  filled on **0** of 168,075 rows (the row said 0 of 158,812).
- **CL-200** — `scripts/loop_background.py` `judge_survivor` keeps only `effective_trials`
  from `cluster_trials`; `scorecard_writer.write_judge_records` column 24 reads
  `r.get("clustering_method")`. Step 5 (the store that records what happened):
  `data/loop_state/bg_passes.jsonl` (23) and `bg_failures.jsonl` (5,440) — the key is on **0**
  rows and the string `"ONC"` on 0.
- **Step 4 (who consumes)** found a live reader the rows do not name:
  `adaptive_apex/health/stage_probers.py` reads ANY non-empty `regime_label` as a PASS at the
  opportunity replay's regime stage (addendum 656). So a placeholder string in the slot —
  "unmeasured", a bare state — would turn a blank into a false pass. That fixed the form: a
  slot holds a measurement in a parseable canonical form, or it is blank.
- **Step 6 (the ledger)**: addendum 507 split this class off as `K16 SLOT-NEVER-FILLED`; 508
  built `I18 HC-BLANK-FIELD`, which found both slots unnamed; 656 made the regime stage read a
  blank as UNMEASURED and named this cluster as the writer it waits on.

## Gap (R3)

**What is missing:** the joins the spec places at the registry — *"every episode written as
one trial; regime label joined to episode here; cluster id assigned"*
(`amos_creation_loop_v21.yaml`, `trial_registry`), with the judge writing *"F21 final cluster
id and effective N"* — and the clustering choice R-CL-18 requires logged.

**What the system does today in their absence:** the registry cannot say which regimes'
data any trial looked at, so "how many looks did we take in THIS regime" is unanswerable; the
clustered count every creation score is deflated against has no per-trial record it can be
checked against; the judged row cannot say whether `effective_trials` came from an ONC
partition or a nominal-count fallback; and the opportunity replay can establish no pass at
its regime stage.

**What the mechanism does that the check does not require:** I18 needs only a non-blank
value. The build (a) refuses any label not marked FILTERED and any label not in the canonical
composition, so a hindsight regime cannot enter the slot by any route; (b) refuses a cluster
id at registration, so an a-priori bucket can never sit in a field read as a measurement;
(c) scopes and numbers every cluster id (`<method>:<scope>:<k>/<K>`) so a cell-local
partition cannot be read as pool-wide and any single row states the count it belongs to;
(d) logs the method that RAN, not the one requested (`NOMINAL` on a fallback); (e) gives a
reader the per-regime look count (`regimes_examined`) with the slice minimum as the reader's
declaration.

## Differential

Two candidate gaps for CL-55, and the evidence that separates them:

1. **"The writers simply never passed the label"** — a one-line wiring gap, any label will do.
2. **"Nobody decided what a trial's label MEANS"** — a trial reads a WINDOW, so a one-state
   label is a choice between the state in force at the look (AS-OF), the window's majority
   (DOMINANT) and the window's composition (COMPOSITION).

Separated by measurement. **Measured** on the judge's own cached series with the hub's own
`filtered_labels` (labeller FILTERED-1, the version current when measured) and
`boundary_for_dated` (`scripts/mc_f06_trial_slots.py`, leg REAL): every
development window of 20 of 20 cells holds all three states on 30 bars or more; regimes run a
median ~19 bars; the as-of state is a median ~70% of its window (minimum 13%). Under (1) any
label would do; under (2) the choice moves the count. **Simulated** (leg D1, 300 worlds per
seed, calibration pinned to REAL): a reader claiming "edge in regime R" from the best R-slice,
Bonferroni-deflated by the registry's count of R-looks, holds family-wise error at
**0.070 / 0.040** (seeds 7 / 11; pooled 0.055 ± 0.009, nominal 0.05) under COMPOSITION, and
breaks it at **0.190 / 0.187** under AS-OF (each counted look stands for ~4.6 examined) and
**~0.75** under DOMINANT (one counted look per ~43 examined). (2) holds; the label is the
composition.

Two candidate gaps for CL-78: (1) "write the family as the cluster" — the spec's own *"one
family ≈ one cluster"* (2nd-test fix 6) as a provisional id; (2) "the cluster is a property of
returns and must be measured". Separated by the estate's own record: the judge's ONC finds
**2 clusters on 4,013 and 3-8 on 1,450** of 5,463 judged family-cells, and across families 16
behave as ~4.4 bets (CL-18). (1) is wrong in both directions. Leg C's plant P2 (the family
writer) is caught on 24 of 24 planted worlds per seed.

## Classification

Against the delegation interval: no money, no venue order, no universe or compliance change,
no §51/§46.3 amendment, no external send, no append-only rewrite. **No new number enters a
decision path**: both slots are records; no gate, threshold or verdict reads them. Leg E runs
the REAL loop against HEAD on the L13 harness's seeded estate and finds **every one of 22
ledgers identical** apart from the two slots and the two new judged-row keys — the verdicts,
the counts and every other byte unchanged. The variants' resolution moves after the partition
(same answer, same bars); each trial's event order is unchanged. Not parked.

## Pre-mortem

*Assume this failed in a month. Why?*

- **A writer added later forgets the label** and the slot is blank for its rows. The
  opportunity replay then names it ("blank on this instrument while filled elsewhere") rather
  than convicting it; `regimes_examined` returns `()` for a blank, never "none".
- **A reader treats a cell-local cluster as pool-wide.** The scope is IN the id for that
  reason. Whether effective N should be pool-wide is CL-07's question and is untouched here.
- ~~**ONC can never return one cluster** (`trial_clustering._base_clustering` tries k = 2 … n−1,
  as published — López de Prado & Lewis 2019 §8.1). A grid that is truly one bet reads 2.~~
  *Struck 2026-10-12 (addendum 682): FALSE as written — the live judge wrote
  `ONC:BG-S-BG-19619:1/1` on its first run under this code. Measured in the pre-registered
  experiment below: exactly identical members read K = 1 (60 of 60 worlds — k-means finds one
  distinct point, and one cluster is the right answer); a single bet with any noise reads
  K = 2-6 and never 1 (105 of 120 at noise 0.05 and 0.3 read 2); at ρ ≈ 0.5 over 1,000 bars the
  joint tail exceedances fall under R-CL-25's 60 and the clusterer reports the NOMINAL count.
  Every departure is toward MORE effective trials — the harsher hurdle — and the judge floors K
  at 2.* This is the estimator's property, recorded, not changed.
- **The labeller's parameters were fitted on later data** and "FILTERED" leaks anyway (the
  literature's warning, Hamilton 1989). Checked: `runtime/regime_estimator.filtered_labels`
  fits nothing — its threshold is a quantile of volatilities observed strictly BEFORE each
  bar (since F60, CL-171, addendum 679: over the trailing 1,008 bars) and its constants are
  a priori. It does not apply here; it would to a fitted HMM.
- **The labeller changes and old labels read as new.** It did change, DURING this build: F60
  replaced FILTERED-1 with FILTERED-2 at 18:18 on 2026-10-09. So the label's first word is
  the labeller (`FILTERED-2 640 bars: ...`), read from `LABELLER_VERSION`, falling back to
  FILTERED-1 where the module declares none — F60's own rule, *"a record that stores labels
  ... must say which one"*. The same change moved this gate's REAL leg between two runs,
  which is why D1's calibration is pinned to the dated FILTERED-1 measurement.
- **A reused harness rewrites the evidence.** Found live: running the L13 gate rewrote
  `artifacts/mc_loop_stage_noop.json`; restored from HEAD and logged as CL-204 (F22). This
  gate reuses that harness's functions and never its `main`.

## Reconciliation

- **Code** (what runs): two slots declared, zero writers; the judge computes the method and
  drops it; the edge map is fed bar-level regime returns (`creation_feedback.regime_returns_from`)
  and never the registry; the hub's labels are causal.
- **Vault / spec** (what was intended and ruled): v21 places both joins at the registry and a
  *provisional* cluster id there, with the *final* id at the judge; R-CL-18 requires the method
  logged; the scorecard header reads *"Regime label (filtered)"*.
- **Research** (what is known): see the table.
- **Where they disagree, and why.** (i) The spec's *provisional cluster id at registration* is
  an unbuilt intent resting on an assumption our own data has since overturned (one family ≠
  one cluster): only the measured id is written, at resolution. (ii) The spec's *edge map
  aggregating trials by regime* is a stale design — the implementation took per-regime returns
  directly — so the per-trial label's live job is COUNTING looks per regime, which is what the
  composition serves. (iii) The scorecard says "filtered" and nothing enforced it; now the
  write boundary does.

## Graded sources

Every quote below was read in the source's own text by this session's research agent
(downloads under the session scratchpad); a source not read is marked and shapes nothing.

| Grade | Source | Quote (location) | What it decides here |
|---|---|---|---|
| A | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *J. Portfolio Management* (SSRN 2460551) | A.3 p.14: *"the N used to compute E[max{SR}] corresponds to the number of independent trials … using M instead of N will overstate E[max{SR}]"* | The deflation consumes a COUNT of independent trials; the cluster id is what lets that count be checked per trial |
| A | López de Prado & Lewis (2019), *Quantitative Finance* 19(9) (SSRN 3167017) | §8.2 pp.10-11: *"For a given cluster k … form an aggregate cluster returns time series … Let C_k denote the set of strategies in cluster k"*; §8.1: *"we try different k = 2, …, N − 1"* | DSR's second input, V[SR_k], is built FROM MEMBERSHIP — a count alone cannot reproduce it; ONC cannot return one cluster |
| A | Harvey & Liu (2015), "Backtesting", *J. Portfolio Management* | p.16: *"strategy returns are correlated. Correlation affects multiple testing, in that it effectively reduces the number of independent tests"*; p.13: *"we need some judgment specifying the number of tests"* | Effective N matters; a judgment-based count is a labelled PRIOR, never a measurement |
| A | Harvey, Liu & Zhu (2016), *Review of Financial Studies* 29(1) | p.27: *"consider taking a haircut to 113 factors (the number of 'common' factors…)"* | A-priori groupings are sensitivity bounds, reported as such |
| A | White (2000), *Econometrica* 68(5) — **arguing the other way** | p.1101: *"a method that does not rely on bounds, such as Bonferroni … but that directly delivers … appropriate p-values"* | Resampling tests need NO effective N; the estate already runs Hansen's SPA beside the DSR. This weakens the cluster id's role in the DECISION, not its role as a record |
| A | Hansen (2005), *J. Business & Economic Statistics* 23(4) | p.366: *"the power of this test can be driven to 0 by adding poor and irrelevant alternatives"* | Pooling unrelated trials into one count is also wrong — scope matters both ways; the id carries its scope |
| A | von Luxburg (2010), *Foundations and Trends in ML* 2(3) — **arguing the other way** | p.15: *"the idealized K-means algorithm is stable even if K is wrong"* | A deterministic id is not a correct id; leg C measures recovery (adjusted Rand median 0.75, min 0.26 on planted grids), it does not assume it |
| A | Hamilton (1989), *Econometrica* 57(2) | filtered probability conditions on data through t; the smoothed inference on data through T | Only filtered labels describe what was knowable; the write boundary refuses any other mark |
| A | Nystrup et al. (2018), *Quantitative Finance*; Shu, Yu & Mulvey (2024), *J. Asset Management* | online labels lag hindsight-fitted labels (≈ half a month, Shu et al.) | Hindsight labels are measurably different from causal ones — refusal, not description |
| A | WHO Trial Registration Data Set v1.3.1; ICMJE registration policy | registration records the condition studied and inclusion criteria; registrations whose fields *"contain uninformative information"* are inadequate | A trial row records the CONDITIONS ITS SAMPLE COVERED — the composition — and an a-priori bucket in a measurement field is uninformative |
| B | López de Prado (2019), *J. Financial Data Science* 1(1) — AQR-hosted copy; author's firm (True Positive Technologies) sells research | p.4: for each cluster *"Strat Count … StartDt … EndDt … sqrt(V[SR_k]) … DSR"*; the selected trial's cluster highlighted for every k | Shapes: record membership per trial, not only the count |
| B | Gençay (2026), arXiv 2608.27734 — unreviewed preprint | a look-ahead oracle passes the DSR | Shapes: the hindsight refusal must be structural; deflation will not catch it |
| E | ~~inference from ONC's search set k = 2 … N−1~~ RUN 2026-10-12 (addendum 682) | — | ~~Pre-register: plant a single-factor grid through the estate's ONC; does it read K ≥ 2, and does that move any g2?~~ Run: identical members K = 1 (60/60); noisy single bet K = 2-6, never 1; ρ ≈ 0.5 at 1,000 bars falls back to nominal. g2 cannot move: the judge deflates against max(K, 2) |
| E | lower-tail vs Pearson correlation (no source read uses tail dependence for ONC) | — | Pre-register: K and V[SR_k] on both, same grids |
| E | grid-local vs pool-wide scope (JFDS 2019 clustered *"every backtest … for this or similar investment mandates"*) | — | Belongs to CL-07, not here |

**CITED AND NOT QUOTED** (shapes nothing): Fabozzi & López de Prado (2018) template body (abstract
only); *Machine Learning for Asset Managers* ch. 8; Kim (1994); the medical subgroup-analysis
papers stating "splitting by regime is multiple testing" directly (403s). That reading here
rests on White and Hansen's treatment of the whole specification search as the family, and on
D1's simulation.

## Agreement

**Agreement:** the three legs agree. The literature (A) says the deflation needs independent
trials counted, that membership — not only the count — is what lets the second DSR input be
reproduced, and that only filtered labels describe what was knowable; the estate's own data
(measured) says every development window spans all three regimes and that one family is not
one cluster; the simulation (300 worlds per seed, `scripts/mc_f06_trial_slots.py`) says only
the composition count holds the family-wise error. They disagree with the spec on two points,
explained above as an overturned assumption and a stale design. The counter-evidence (White,
Hansen, von Luxburg) narrows what the cluster id is FOR — a record that makes the count
checkable, not a significance procedure — and is honoured by the scope in the id and by
leg C measuring recovery rather than assuming it.
