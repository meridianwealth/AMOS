# R-CL1369-1: the config-versus-registry cost guard rests on a premise false since 2026-10-26, and cannot fire where it is registered. What should it be, and whose question is the route? The four steps (F316 / CL-1369)

Session A15, worktree wt-A15, 2026-12-25. Dispatched from batch B-2026-12-24a
(Hussain, 2026-12-24: *"so lets tell the dispatcher group B is done and have a batch of 33 approved?"*).
Row CL-1369 (vault `05-build/open-items.md` line 1964), cluster F316-COST-GUARD-PREMISE-STALE.
No ruling on the board's record for CL-1369 (dispatcher, read 2026-12-25).

**Four-step: step 4 of 4 (results landed; verdict DO NOT ADOPT by the pre-registered rule, see section 5)**

**Simulation leg:** scripts/mc_cl1369_cost_premise.py (written at step 4, after its pre-registration)

**R2 check, before raising anything.** The row's ruling cell asks *"which Kraken route a crypto
decision is priced on: the USD pair with a GBP/USD conversion (registry, 180) or the GBP pair the
account has traded since 2026-09-03 (no schedule; 160 taker), and whether the guard is then
activated"*. The route half is ALREADY OPEN with Hussain under another name: `MILESTONE_LEDGER.md`
addendum 1654, RULINGS, *"The BTC pilot pair (BTC-USD with its conversion, or BTC-GBP, the pair
traded since 2026-09-03), with the route evidence folded in: open, not yet four-stepped."* and item
12 of the same addendum folded A8's venue evidence into it (*"Fold it into the BTC ruling?" Answer:
"yes"*). So this note does NOT raise the route as a new ruling: it carries the route evidence this
row adds into that open ruling, and asks only what is this row's own (section 3).

## Route (R4, with file and quote)

The defect claim, with its file and quote: `adaptive_apex/runtime/config_resolution.py`
`build_default_conflict_registry` docstring: *"`config/system.yaml:136` carries 160.0, which matches
the CURRENT Kraken schedule (80 bps/side taker from 2026-07-31)"* and *"Running this check active
would therefore fire on every decision dated before 2026-07-31"*; registered with
`registry.register_check("cost_scalar_vs_registry", cost_scalar_vs_registry, active=False)`.

1. **Our own cached data.** The registry and config, run, not read (section 1.1): on 2026-10-26 and
   after, BTC-USD and XRP-USD resolve to BUY 100.0 + SELL_TO_CLOSE 80.0 = 180 against the scalar's
   160. The claim survives step 1.
2. **The failing thing's own docstring.** Quoted above. It states its reason for staying inactive as
   a fact about dates; the fact has been false since 2026-10-26. Not an explanation; it is the defect.
3. **The provenance and its scope.** The 180 is F93's conversion (`cost_registry.py`
   `KRAKEN_FX_PAIR_TAKER_BPS = 20.0`, *"the price of the GBP/USD trade a USD-quoted"* pair's buy
   needs, ruling 920). Its scope is a USD-quoted pair bought from a GBP-holding account. The 160 is
   ruled figure R-COV-9 (`adaptive_apex/health/ruled_figures.py` line 77, *"the round-trip cost basis
   is 160.0 bps"*). Two owners, two scopes, one quantity: clause (a), a contradiction between two
   owners IS the finding.
4. **Who consumes the value.** The config key `costs.round_trip_cost_bps` is read by
   `adaptive_apex/config.py` `get_cost_config` (line 179), whose only callers are the two manual
   research CLIs `adaptive_apex/run_regime_backtest.py` (line 164) and
   `adaptive_apex/research/run_calibration.py` (line 349); by the guard itself (`config_resolution.py`
   line 762); and by R-COV-9's binding. Every other `round_trip_cost_bps` in `adaptive_apex/` is the
   ATTRIBUTE of a registry-built `CostEstimate` (`execution/cost_model.py` line 100), not the config
   key (grep of `\["round_trip_cost_bps"\]`, `get("round_trip_cost_bps"` and
   `costs.round_trip_cost_bps` over `adaptive_apex/ scripts/ tools/`, 2026-12-25). Decision paths
   price on the registry.
5. **The store that records what happened.** The live tree's `data/forward/fills_unattributed.jsonl`
   (14 Kraken fills, section 1.1): since 2026-09-03 every BTC fill is on XXBTZGBP, which has no
   schedule.
6. **The ledger.** Addendum 1654 (above): the route is open with Hussain. No disposition for
   CL-1369 itself.
7. External research: section 2.

**Step that answered: 1 and 4.** And step 4 found what the row did not record (section 1.1, M3): the
guard's only call site, `adaptive_apex/runtime/pipeline.py` line 729,
`conflicts = self.conflict_registry.detect(identity, {})`, passes an EMPTY context, and the guard
returns `None` *"where `context` lacks what it needs rather than guessing"* (its own docstring). So
the guard cannot fire in the pipeline whether registered active or not: "activate it" is a no-op.

## Differential

At least two candidate gaps, and the evidence that separates them:

- **G-a: a stale sentence.** Only the docstring's premise is wrong; the guard is a sound, reachable
  detector waiting for an activation ruling. Predicts: activating it would refuse current USD-pair
  decisions. **Refuted by M3**: activated with the pipeline's own context, it returns `[]`.
- **G-b: a detector that can never run, and a suite that cannot see a premise go stale.** The guard
  is unreachable at its only call site (empty context), and every test that pins the relation pins
  it at a FIXED date (`tests/test_cost_registry_pipeline_integration.py` `_CURRENT_TS =
  "2026-08-05T08:00:00Z"`; `tests/test_rule_conflict_registry.py` June 15 and August 13), so a
  supersession after that date changes the truth while the suite stays green. Predicts: M3's `[]`,
  and 103/103 green on the three cost suites while the premise is false (the row's own run).
  **Matches.**
- **G-c: a route question, not a code defect.** The 160 is RIGHT for the route the account takes
  (XXBTZGBP fills at 80/80 taker, M4) and the registry's 180 prices a route the account has not taken
  since 2026-07-31; the disagreement is a symptom of the open BTC pilot pair ruling. Predicts: no code
  change makes the two sources agree without choosing a route. **Also matches**, and it is not
  separable from G-b by evidence: both hold. G-b is the code's; G-c is Hussain's (addendum 1654).

## Gap

**Named before any build (R3).** What is missing: a disagreement between the estate's two cost
sources at the CURRENT date has no detector that runs anywhere. What the system does today in its
absence: the guard is registered inactive and, at its one call site, is handed no context, so it is
inert twice over; the tests pin "current" to 2026-08-05, so the conversion of 2026-10-26 made the
premise false without a red; a manual backtest at the scalar's 160 is 20 bps a round trip more
permissive than the registry's USD route, and the route the account actually trades (BTC-GBP)
cannot be priced by the registry at all (`CostScheduleAbsent`).

## Classification

Against the delegation interval (drill step 6) and the kept kinds (ledger 0766b79b):

- **Activating the guard as a REFUSAL** (any option that makes a cost disagreement stop a decision)
  changes live orders or money: STOP, Hussain's. It is also the second half of the row's own ruling.
- **Choosing the route** a crypto decision is priced on (BTC-USD with conversion, or BTC-GBP), or
  registering a BTC-GBP schedule: a NEW NUMBER in a decision path and the open BTC pilot pair ruling
  (addendum 1654): Hussain's, already with him.
- **Moving the scalar** off 160: re-opens ruled figure R-COV-9. Not this row's to do.
- **Correcting the stale premise, and giving the suite a detector of a premise gone stale,** with
  nothing refusing and no figure moved: none of the kinds. But the cluster's row reads as a kept
  kind by words (`provisional_build.kept_reading`, *"live orders or money (notional)"*, recorded in
  `research/data/R-CL1550/kept_flip_5d66ecbf.json`), and its ruling cell is in substance the route
  and activation question above, so the cluster WAITS for Hussain after these four steps, as F293
  did. Nothing is built before his word.

## Pre-mortem

"Assume this fix failed in a month: why?"

1. The detector fires on every commit that adds any schedule, people learn to update the pin
   mechanically, and it stops being read (alarm fatigue): the detector must fire on an UNDECLARED
   disagreement only, and a declaration must carry its reason and the route it prices.
2. The pin is computed from "today" and the suite becomes date-dependent, reddening on a calendar
   day with no commit (S8 forbids the wall clock in a decision path; a test that reads it is
   non-deterministic). The as-of date must come from the registry's own newest effective date.
3. The guard is wired into the pipeline with a fabricated size or account class and starts refusing
   or reporting on a figure nobody chose (its own docstring's warning).
4. The route ruling lands BTC-GBP, the registry gains a schedule, and the detector, keyed to USD
   pairs only, compares the scalar against the wrong pair: the detector must name the route the
   scalar prices, not assume one.
5. A successor reads "the guard is inactive by ruling" and never learns it was also unreachable.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show (measured on this tree, read-only; `research/data/R-CL1369/measure_guard.py` and `.txt`)

Run 2026-12-25 against the live tree's `config/system.yaml` (scalar 160.0) and
`build_default_registry()`, retail_spot, size USD 25 (the pilot size the row used):

| pair | 06-01 | 07-30 | 08-05 | 09-03 | 10-25 | 10-26 | 12-10 | 12-25 |
|---|---|---|---|---|---|---|---|---|
| BTC-USD legs (BUY, SELL) | 40, 40 | 40, 40 | 80, 80 | 80, 80 | 80, 80 | 100, 80 | 100, 80 | 100, 80 |
| BTC-USD guard fires | yes | yes | no | no | no | **yes** | **yes** | **yes** |
| XRP-USD legs | absent | absent | absent | absent | 80, 80 | 100, 80 | 100, 80 | 100, 80 |
| XRP-USD guard fires | no | no | no | no | no | **yes** | **yes** | **yes** |
| BTC-GBP legs | absent | absent | absent | absent | absent | absent | absent | absent |

- **M1.** The premise *"matches the CURRENT Kraken schedule"* was true 2026-07-31 to 2026-10-25 and
  has been false since 2026-10-26, for both registered USD pairs (derived from data: the registry
  and config above).
- **M2.** The tests that pin the relation pin it at fixed dates: 2026-08-05
  (`test_cost_registry_pipeline_integration.py` `_CURRENT_TS`), 2026-06-15 and 2026-08-13
  (`test_rule_conflict_registry.py`). Each is still true OF ITS DATE, so none can go red when a later
  schedule supersedes.
- **M3.** The pipeline's only call, `detect(identity, {})`: with the guard forced ACTIVE in a copy of
  the default registry, `detect(identity, {})` returns `[]`. Active or not, it cannot fire there.
- **M4.** The 14 held fills, by date and pair, with the fee the venue charged (bps of notional):
  2026-05-31 USDT/USD sell 20; 06-01 BTC/USD buy 40, sell 40; 06-06 XLM/GBP buy 40, sell 25;
  07-31 BTC/USD buy 80, sell 80; **09-03 BTC/GBP buy 80, sell 80, buy 80, sell 80; 11-20 BTC/GBP buy
  40, sell 40, sell 40** (the post-only probe fills, maker). Since 2026-09-03 every BTC fill is on
  the GBP pair; no fill since 2026-07-31 is on a USD pair. Notionals 0.94 to 19.69.
- **M5.** The config key's readers (Route step 4): two manual CLIs, the guard, R-COV-9. No decision
  path reads it.

### 1.2 The options, each broken alone

| | Option | Broken on our stores |
|---|---|---|
| O0 | Leave it (inactive, stale premise, fixed-date pins) | M1+M2: the premise is false and nothing can say so; the next supersession is as silent as this one was. The successor reads a false sentence as the reason (pre-mortem 5). |
| O1 | Activate it, as the row's ruling cell offers | M3: a no-op. The pipeline gives it no context, so activation changes nothing and would read as a control that exists. |
| O2 | Wire the pipeline's context into it AND activate (refuse on disagreement) | M1: refuses every BTC-USD and XRP-USD decision from 2026-10-26 on. M5: those decisions are priced on the REGISTRY, so a decision whose own cost is right is refused because an unread scalar is stale. Money; kept. Its size input at the config step does not exist yet (sizing runs later): a size would have to be invented (pre-mortem 3). |
| O3 | Move the scalar to 180 so the two agree | Re-opens R-COV-9 (a settled ruling). M4: 180 prices a route the account has not traded since 2026-07-31; for the route it does trade, 160 is the venue's own taker figure. Chooses the route by the back door. |
| O4 | Register a BTC-GBP schedule from M4 (80 taker, 40 maker) | A new number in a decision path, and the open BTC pilot pair ruling (addendum 1654). Hussain's. The evidence for it is real (7 fills) and goes to that ruling. |
| O5 | Retire the guard and the scalar (one source, nothing to disagree) | M5: the two CLIs and R-COV-9 read the scalar; retiring it rewrites two research tools and a ruled figure in one act. The guard is the one detector of R-002's shape (two cost sources); retiring it removes the detector rather than mending it. |
| O6 | Correct the premise text only (a dated note on the docstring and tests) | M2: true today, false at the next supersession, and nothing notices; that is the check, not the gap (R3). |
| O7 | A premise detector in the SUITE: run the guard, for every registered Kraken crypto pair, at the registry's OWN newest effective date (no clock), and fail on any disagreement not DECLARED with its reason and the route the scalar prices; correct the premise text; record in the guard's docstring that its pipeline registration is unreachable | M1: it would have gone red at the commit that registered the 2026-10-26 conversion. M3: changes nothing in the pipeline, refuses nothing. Breaks: a declaration list is a place to park a disagreement forever (pre-mortem 1); it only sees schedules registered in code, so a config change is caught only if the config is the live one the test reads. |

### 1.3 Open questions the stores cannot answer

Three questions the stores cannot answer: (i) is a disabled-and-unreachable control a recognised
hazard, and is the cure removal or making it run (O1, O5, O7)? (ii) should a cross-source check
refuse or report, and what does a check that fires on every event do to the people reading it (O2,
O7's declaration)? (iii) does the venue publish the same fee for BTC/GBP and BTC/USD, and a fee for
the GBP/USD conversion (O3, O4, the route evidence for addendum 1654)?

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-25 by a research leg of this session (PDFs through the r.jina.ai text proxy, public
paper URLs only, no project data sent). Each quote is what the extractor returned as exact words;
`tools/refetch_check.py` and `tools/verify_claims.py` are run on this note before its results land
(addendum 1809). Grade first: **A** peer-reviewed and replicated, or a primary regulatory finding of
fact; **B** practitioner, self-published, the seller named; **C** marketing or anecdote; **E** worth
pre-registering.

### 2.1 At the breaks of O1, O5, O7: a disabled or unreachable control

| Grade | Source | Quote | Scope, and what it bears on |
|---|---|---|---|
| A | SEC, Order In the Matter of Knight Capital Americas LLC, Release No. 34-70694, 16 Oct 2013, https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf | "Despite the lack of use, the Power Peg functionality remained present and callable"; "The new RLP code also repurposed a flag that was formerly used to activate the Power Peg code."; "Knight did not design these types of messages to be system alerts"; "Having a procedure that integrated the BNET Reject messages into Knight's monitoring of its systems" | One firm, US equities routing, dead EXECUTABLE code reactivated by a flag. It faults the missing retest and the warning nobody routed, and does not order the code deleted. Bears on O1 (a flag that reads as a control and changes nothing is the Power Peg shape inverted) and O7 (a disagreement signal must be routed where it is read). Analogy, not a measurement of a consistency check. |
| B | Sculley et al. (Google), "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015, https://papers.nips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf (Google sells ML infrastructure, Google Cloud; a position paper, not a replicated measurement) | "it is often beneficial to periodically re-examine each experimental branch to see what can be ripped out."; "It should be possible to detect unused or redundant settings."; "It should be easy to automatically assert and verify basic facts about the configuration"; "Thus if a model updates on new data, the old manually set threshold may be invalid." | ML production code; principle. ARGUES THE OTHER WAY for O7 against O5: it favours removing dead paths. It also supports asserting configuration facts automatically, which is O7's mechanism, and names the hand-set value that goes stale under a changed system, which is CL-1369 exactly. |

### 2.2 At the breaks of O2 and O7's declaration: refuse, or report?

| Grade | Source | Quote | Scope, and what it bears on |
|---|---|---|---|
| A | Drew BJ et al., "Insights into the Problem of Alarm Fatigue with Physiologic Monitor Devices", PLoS ONE 9(10): e110274, 2014, https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0110274 (peer-reviewed measurement; graded A as peer-reviewed, no replication fetched, so it shapes rather than decides) | "A total of 2,558,760 unique alarms occurred in the 31-day study period."; "88.8% of the 12,671 annotated arrhythmia alarms were false positives." | 461 patients, 5 ICUs, UCSF, March 2013. Against any check that fires on every event: O2 fires on every current USD-pair decision (M1). Analogy to software checks. |
| B | Beyer et al. (eds.), Site Reliability Engineering, "Monitoring Distributed Systems", Google/O'Reilly 2016, https://sre.google/sre-book/monitoring-distributed-systems/ (Google sells cloud and SRE services) | "Every page should be actionable."; "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts" | Paging of on-call staff. Against O2; for O7 firing only on an UNDECLARED disagreement. |
| B | Breck, Polyzotis, Roy, Whang, Zinkevich (Google), "Data Validation for Machine Learning", SysML 2019, https://mlsys.org/Conferences/2019/doc/2019/167.pdf (industrial report; Google sells TFX-based cloud ML) | "Any disagreement is flagged as an anomaly and triggers an alert to the on-call for further investigation."; "on-calls tend to ignore alerts that are either spammy or not actionable." | TFX, two data paths compared by key-join. The two-path disagreement ALERTS; the fetched text does not say it blocks. For O7 over O2. Its schema stays "manually curated" and checked against the data, not derived: against O3/O5's "derive one from the other". |
| B | Breck, Cai, Nielsen, Salib, Sculley (Google), "The ML Test Score", IEEE BigData 2017, https://research.google.com/pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf (Google practitioner rubric) | "careful tuning of alerting thresholds is needed to achieve a useful balance"; "Every model specification undergoes a code review and is checked in to a repository" | ML pipelines. Configuration under review in the repository: O7 lives in the suite, where every schedule and config change already passes. |
| B | Google SRE Workbook, "Canarying Releases", 2018, https://sre.google/workbook/canarying-releases/ (same seller) | "identify good releases without false positives" | Release rollout; no "shadow" or "report-only" wording. Shapes only: over-strict criteria produce false positives. |

### 2.3 At the breaks of O3 and O4: what the venue publishes (route evidence for addendum 1654)

| Grade | Source | Quote | Scope |
|---|---|---|---|
| B | Kraken Pro fees, https://www.kraken.com/pro/fees (Kraken sells trading) | "\| 1 \| $0+ \| $0+ \| — \| 0.40% \| 0.80% \| 0.02% \| 0.05% \|"; "Symmetric maker and taker fees for FX, stablecoin-base and pegged-token pairs"; FX Tier 1 "\| 1 \| $0+ \| 0.20% \| 0.20% \| USDT/USD - TBTC/BTC \|" | Tier 1 spot 40 maker / 80 taker per side, FX 20 per side. Keyed by volume tier, not by quote currency; no page says BTC/GBP and BTC/USD are the same in words (an inference). Agrees with M4's fills (80 taker, 40 maker on BTC/GBP; 20 on USDT/USD) and with `KRAKEN_FX_PAIR_TAKER_BPS = 20.0`. |
| B | Kraken blog, "EUR, GBP, USD and more: FX trading is going live on Kraken", 11 Mar 2020, https://blog.kraken.com/news/eur-gbp-usd-and-more-fx-trading-is-going-live-on-kraken | "Our stablecoin fee schedule will apply for these trading pairs." | GBPUSD among the nine FX pairs; a 2020 launch note. |
| B | Kraken support, "How are fee conversion rates calculated?", https://support.kraken.com/articles/216784328-how-are-fee-conversion-rates-calculated- | "using spot prices on Kraken"; "Spot is taken as the mid-point of bid and ask." | Volume counting only; not a fee. |
| B | Kraken support, "How do stablecoin/FX fees work?", https://support.kraken.com/gb/articles/360039299431 | "incur an identical fee regardless of whether the order is a maker or taker." | No rate for GBP/USD on the page. |

### 2.4 NOT USED (full text not reached, or not reviewed)

- NOT USED: Sendelbach & Funk 2013, AACN Advanced Critical Care 24(4):378, https://aacnjournals.org/aacnacconline/article/24/4/378/16116/Alarm-Fatigue-A-Patient-Safety-Concern (403; abstract only).
- NOT USED: Cvach 2012, Biomed Instrum Technol, https://typeset.io/pdf/monitor-alarm-fatigue-an-integrative-review-4jyt4oz7s0.pdf (CAPTCHA; abstract only).
- NOT USED: Joint Commission Sentinel Event Alert 50 (403).
- NOT USED: Yin et al., SOSP 2011, doi 10.1145/2043556.2043572 (found by search; full text not reached).
- E: Liu et al., "Rethinking Software Misconfigurations in the Real World", arXiv:2412.11121v1, 2024, https://arxiv.org/html/2412.11121v1 (unreviewed preprint): constraints between options "are often ignored by user manuals, thus resulting multi-configuration errors." Its figures came back paraphrased and are not used.

### 2.5 What step 2 gives step 3

- **Refuse or report (O2):** every source that speaks to it (Drew A; SRE, Breck 2019 B) points to
  report, and to firing only when actionable. O2 would fire on every current USD-pair decision. Dropped.
- **Remove or run (O1, O5, O7):** Sculley (B) argues REMOVE for dead paths. Knight (A) faults the
  untested flag and the unrouted signal, and keeps no view on deletion. A flag that reads as a control
  and changes nothing (O1) is the defect both describe. O5 removes the one detector of R-002's shape;
  O7 makes it run where the change passes (the repository, per Breck 2017) and asserts the
  configuration fact automatically (Sculley).
- **The route (O3, O4):** the venue's Tier 1 is 80 taker / 40 maker per side regardless of quote
  currency by inference, and 20 per side for FX. So the scalar's 160 is the BTC/GBP taker round trip,
  and the registry's 180 is BTC/USD bought from GBP. Both are true of their own route. This is route
  evidence for addendum 1654's open ruling, not a choice this note makes.
- **No source measures** how often a duplicated parameter drifts; that is ours (M1: once in 12 months
  of registry history, silently).

## 3. Step 3: refined options and the recommendation

### 3.1 A correction to step 1, found while refining (read in the code, not assumed)

O7 as stated in 1.2 runs the guard "at the registry's OWN newest effective date". **That would have
MISSED CL-1369.** The 2026-10-26 change is not a schedule: both Kraken BTC-USD schedules still end at
v2's 2026-07-31 effective date. The 20 bps is added by `adaptive_apex/execution/account_conversion.py`
`ACCOUNTS[("kraken", "retail_spot")]`, an account record dated `recorded_at=IBKR_ACCOUNT_RECORDED`
(*"The day this record entered the estate (2026-10-26, F93's build)."*). Resolved at the newest
schedule date, 2026-07-31, BTC-USD reads 80 + 80 = 160 and the detector stays quiet. So the
detector must resolve where EVERY input to the resolution is already in force, whatever record
carries its date: at an open end past all of them. Measured: resolved at 2099-12-31, BTC-USD and
XRP-USD read 100 + 80 = 180 (this tree, 2026-12-25), the same as at 2026-12-25. The open end is a
date, chosen a priori: it is past every dated record in the registry and the account records, and it
reads no clock (S8). It is also how the CURRENT state is read without asking what day it is.

### 3.2 The refined options

1. **RA (recommended): a premise detector in the suite, and the stale text corrected.**
   - `cost_premise(identity, registry, pairs, *, as_of=OPEN_END)` beside the guard in
     `adaptive_apex/runtime/config_resolution.py`: for each pair, it calls `cost_scalar_vs_registry`
     UNCHANGED (the existing detector, not a second one) and returns one row per pair: AGREE,
     DISAGREE (scalar, registry round trip) or UNPRICED (the registry raises `CostScheduleAbsent`;
     the guard's own `None` is not read as agreement here, because for a pair the venue edge can send,
     no price is a finding, not a silence).
   - The pairs are the registry's Kraken retail_spot instruments together with the venue edge's own
     routes (`live_kraken_adapter` `_ALLOWED_SYMBOLS`, read, not edited), so the pair the account
     actually trades (BTC-GBP) is in the set even though nothing prices it.
   - `DECLARED_COST_PREMISE`: every disagreement or unpriced pair that is KNOWN, each with the scalar,
     the registry figure it was declared against, the route each side prices, and the record that
     holds the question open (today: BTC-USD and XRP-USD at 160 vs 180, and BTC-GBP UNPRICED, each
     citing addendum 1654's open BTC pilot pair ruling). A declaration matches only its exact
     (pair, verdict, scalar, registry figure): when either side moves, it no longer matches and the
     test is red again. A declaration that matches no row is STALE and is red too, so declarations
     cannot pile up (pre-mortem 1).
   - `tests/test_cl1369_cost_premise.py`: red on any undeclared or stale row, at the open end.
   - Dated correction notes, appended and never rewritten: on `build_default_conflict_registry`'s
     docstring (the premise false since 2026-10-26; the pipeline's `detect(identity, {})` gives the
     guard no context, so its registration is inert active or not), and on the integration test's
     `CURRENT_ROUND_TRIP_BPS` comment (true of 2026-08-05 only).
   - What it does that the check does not require (R3): the row's check is "the premise is false";
     correcting the sentence turns that green. RA detects the NEXT premise gone stale, at the commit
     that makes it so (schedule, account record or config), names the route each side prices, and
     carries the routable-but-unpriceable pair the row found, which no check asked for.
   - It refuses nothing, moves no figure, adds nothing to a decision path, and leaves the guard
     INACTIVE.
2. **RB: RA plus the pipeline's own context wired into the guard, report-only.** Dropped: the config
   step precedes sizing, so a size would be invented (pre-mortem 3); and the decisions it would
   report on are priced on the registry, so the report would be about a scalar they do not read
   (M5). Sources: SRE and Breck 2019 (B), *"on-calls tend to ignore alerts that are either spammy or
   not actionable."*
3. **RC: RA at the newest schedule date.** Dropped by 3.1: it misses the account-record change.
4. **O2 (activate and refuse):** dropped by M1, M5 and every source in 2.2.
5. **O1 (activate as is):** dropped by M3; a flag that reads as a control and changes nothing (2.1).
6. **O3, O4, O5:** not this row's (R-COV-9, the route ruling, the detector's removal).

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** none; nothing is fitted.
- **Hindsight labels:** the declarations are written knowing today's divergence. That is a record of
  a known fact with its open ruling cited, not a label scored against; the exact-match and stale rules
  make it expire the moment either side moves.
- **Small N per cell:** our history has ONE silent divergence (2026-10-26). The gate therefore does
  not estimate a rate; it enumerates timelines (step 4) and asks only whether each arm detects each
  change at the commit that makes it, which is logic, not sampling.
- **Uncounted trials:** four arms are pre-registered (status quo, activate-as-is, newest-schedule-date,
  RA) and every one is reported.
- **Cost differences:** no figure moves. ~~Kraken charges no per-order minimum at Tier 1 (2.3), so the
  bps resolution does not depend on size;~~ *(struck 2026-12-25, same session, before the
  pre-registration: no source in 2.3 says that; none of the Kraken pages read names a per-order
  minimum, which is an absence of a quote, not a quote. Measured instead: the registry's Kraken legs
  read the same bps at USD 25 and USD 1,000.)* The detector still resolves at two sizes (USD 25, the pilot,
  and USD 1,000, the guard's own test) and requires them to agree, so a size-dependent schedule
  registered later is not hidden.
- **A settled ruling it re-opens:** none. R-COV-9 (160) stays; ruling 920's conversion stays; the
  route (addendum 1654) is not decided, only cited. Activation: recommended to stay OFF, which is
  today's state.
- **An existing module it duplicates:** `capability_inventory.py --check premise` and `--check scalar`
  (2026-12-25): `health/ruled_figures.py` checks that 160 is still at its site (R-COV-9), not that it
  agrees with the registry; `health/cited_values.py` checks a constant against its cited ruling text;
  `runtime/fee_change.py` looks FORWARD at announced schedules. None compares the scalar with the
  registry at the current state. RA calls the existing guard; it is not a second comparison.

### 3.4 The recommendation

**R-CL1369-1: adopt RA, and leave the guard inactive.** The cost guard's stale premise is corrected
by dated notes; a suite detector runs the existing guard at the open end for every Kraken route the
registry prices or the venue edge can send, and is red on any disagreement not declared against its
exact figures and its open ruling. Nothing refuses, nothing in a decision path changes, no figure
moves. **The route question in CL-1369's ruling cell goes, with this row's evidence (M4, 2.3: the
scalar's 160 is the BTC/GBP taker round trip the account trades; the registry's 180 prices BTC/USD
bought from GBP; the venue's Tier 1 is 80 taker / 40 maker / 20 FX per side), into addendum 1654's
open BTC pilot pair ruling, and is not asked twice (R2).** When that ruling lands, the declarations
change in the same act, and the detector says whether they did.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1369_cost_premise.py` exists)

### 4.1 The world

Enumerated, in memory, nothing written, no clock. A world is one pair priced by a model resolution
`round_trip = 2 x fee + conversion`, an undated scalar `S`, and a history of commits:

- **Commit 0** is consistent: fee F0 in {40, 80} per side (schedule dated D0), conversion 0, and
  S = 2 x F0. The suite's fixed-date pin is written at commit 0, at D0 (the status quo's shape).
- **Commits 1 to 3** each change ONE input, drawn from: a new SCHEDULE (fee in {40, 80, 90}, dated
  by a new effective_from), an ACCOUNT RECORD (conversion in {0, 20}, dated by its recorded_at, not a
  schedule), or the SCALAR (S in {80, 160, 180}, undated). A change that leaves its input as it was is
  not enumerated.
- Every history of three such changes from every commit-0 state is enumerated, each once.
- A second pair, ROUTABLE-UNPRICED (sendable by the venue edge, no schedule), is present in a twin
  of every world.

Declarations: none at commit 0. In the DECLARED twin of every world, the divergence found at commit
1 (if any) is declared exactly at commit 1, so commits 2 and 3 test the exact-match and stale rules.

### 4.2 The mechanism under test (carried in the gate, moved unchanged into the library by the build)

`classify(S, registry_round_trip_or_absent)` returns AGREE, DISAGREE or UNPRICED; `verdicts(rows,
declared)` returns, per row, OK (AGREE, or matched exactly by a declaration on (pair, verdict, S,
registry figure)) or RED (undeclared), plus every declaration matching no row as STALE (RED). Rows
are resolved at OPEN_END, past every dated input.

### 4.3 The arms

- **A0 status quo:** compares S with the resolution at D0 only; fires when that relation differs from
  commit 0's.
- **A1 activate as is:** the guard with the pipeline's empty context; returns nothing.
- **A2 newest schedule date (RC):** compares S with the resolution at the newest SCHEDULE date
  (account records not consulted for the date, though in force after their own date).
- **A3 RA:** `verdicts` at OPEN_END.
- **A4 wire and refuse (O2), reported only:** counts the decision dates refused, one per day over a
  30-day span after each commit, wherever S and the resolution that day disagree.

### 4.4 Metrics (per arm, over every world and its twins)

- **M1 missed:** commits after which the current state (OPEN_END) newly disagrees with S, or a
  declaration newly stops matching, and the arm is silent at that commit.
- **M2 noise:** commits after which S agrees with the current state, every declaration matches, and
  the arm fires.
- **M3 stale missed:** in DECLARED twins, a commit that makes a declaration match no row while the arm
  is silent.
- **M4 unpriced silent:** in ROUTABLE-UNPRICED twins, an undeclared unpriced pair the arm does not name.
- **M5 refusals (A4 only):** decision dates refused; reported, deciding nothing.

### 4.5 Plants (fixed histories, scored per arm)

- **P-CL1369 (RED plant):** the real history: commit 0 F0 = 40 (D0 2026-05-31), commit 1 schedule 80
  (2026-07-31) with commit 2 the scalar to 160, commit 3 the account record +20 (2026-10-26). A0, A1
  and A2 must MISS commit 3; A3 must fire at commit 3.
- **T-AGREE (GREEN twin):** the same, with a fourth commit moving S to 180: A3 must be quiet after it.
- **P-STALE:** P-CL1369 with the divergence declared at 160/180 after commit 3, then a schedule to 90:
  A3 must fire (STALE and DISAGREE).
- **P-UNPRICED:** the routable pair with no schedule and no declaration: A3 must name it UNPRICED;
  declared, A3 must be quiet.

### 4.6 Seeds

Enumerated, so no sampling; the gate shuffles world ORDER with fixed seeds 1369 and 20261225 and one
fresh seed passed as `--seed`, chosen when run and printed, to show nothing depends on evaluation
order.

### 4.7 The decision rule (fixed now)

- **ADOPT RA** iff, on all three seeds, A3 reads M1 = 0, M2 = 0, M3 = 0 and M4 = 0, and every plant
  reads as 4.5 requires.
- **The gate is VACUOUS (DO NOT ADOPT)** unless A0 reads M1 > 0 and A2 reads M1 > 0 (the status quo
  and the newest-schedule-date pin are both shown to miss a change RA catches).
- Reported, deciding nothing: A4's M5, and the count of worlds where A2 misses only because the change
  was an account record.

No time series is read, so no feasibility block is owed.

### 4.8 What is NOT claimed

The world is a model of the registry's resolution (fee per side and a conversion leg); the real
resolution has more inputs (spreads, impact, minimums elsewhere). The gate proves the classification
and declaration logic and the choice of date, not that the real registry has no input dated
elsewhere; the build's test therefore runs the real guard on the real registry at OPEN_END, and its
plants are run on HEAD. How often the two sources disagree is not estimated (N = 1, 3.3).

## 5. Step 4 results, against the pre-registration at 5bf5e7b5 (gate committed alone at 4d5234c6, fixed alone at e0d279d5)

**The run, as it happened.** The first run (fresh seed 7741, chosen at run time) crashed inside
`score()` at arm A4, before any arm was scored: `arm_red` had no rule for the reported-only refusal
arm (`ValueError: A4`). No result was printed or seen. The fix (e0d279d5, the gate alone, one line:
A4 is red when a day of its pre-registered 30-day window is refused, as 4.3 states) was committed,
and the gate was then run ONCE, unchanged, on seeds 1369, 20261225 and 7741. Record:
`artifacts/mc_cl1369_cost_premise/run_20261225.json`. 250 enumerated histories, each in three twins.

| arm | M1 missed | M2 noise | M3 stale missed | M4 unpriced silent | M5 refused days | misses on an account-record change |
|---|---|---|---|---|---|---|
| A0 status quo (pin at D0) | 818 | 203 | 168 | 354 | - | 237 |
| A1 activate as is | 1803 | 0 | 444 | 750 | - | 369 |
| A2 newest schedule date (RC) | 433 | 265 | 148 | 205 | - | 171 |
| **A3 RA (open end, declarations)** | **0** | **0** | **0** | **0** | - | **0** |
| A4 wire and refuse (O2), reported | 282 | 306 | 141 | 141 | 18,270 | 36 |

The three seeds give identical figures (enumerated worlds; order does not matter, as pre-registered).

**Plants.**
- **P-CL1369: FAILED its clause.** At commit 3 (the +20 account record): A1 silent and A2 silent as
  required, A3 RED as required, but **A0 RED, where 4.5 required A0 to MISS.** Why: in the plant,
  commit 2 moved the scalar to 160 while the D0 schedule is 40 per side, so A0's pin at D0 reads 80
  vs 160 and has been red since commit 2. That is the June conflict the real suite already knows
  about, and the real suite pins it as EXPECTED (`test_rule_conflict_registry.py`, the 2026-06-15
  case asserts a conflict). The model's A0 treated it as a firing. So A0's red at commit 3 is a red
  carried from commit 2, not a detection of the account-record change. The pre-registration's A0
  definition (*"fires when that relation differs from commit 0's"*) did not model a pin that was
  re-baselined at commit 2. That is an error in the pre-registration's model of the STATUS QUO arm,
  and it is recorded here, not repaired in this act (R3: nothing about the check is changed to
  accommodate the build).
- **T-AGREE: PASS** (A3 quiet once the scalar moves to 180).
- **P-STALE: PASS** (the 160/180 declaration goes STALE when the schedule moves to 90, and the new
  160/200 row is RED).
- **P-UNPRICED: PASS** (the routable pair with no schedule is named UNPRICED, and is quiet when
  declared exactly).
- **Non-vacuity: HOLDS** (A0 M1 = 818 > 0, A2 M1 = 433 > 0 on every seed).

**Verdict by the pre-registered rule (4.7): DO NOT ADOPT.** RA's own clauses all hold (M1 = M2 =
M3 = M4 = 0 on every seed; it fires at the plant's commit 3; T-AGREE, P-STALE and P-UNPRICED pass).
The rule fails on ONE clause, and that clause concerns the status-quo arm A0, not RA. A corrected
model of A0 would be a new pre-registration and a new run, with its own commits. It is not taken in
this act.

**Reported, deciding nothing.** A4 (wire and refuse) would refuse 18,270 decision-days across the
plain histories, and is itself noisy (M2 = 306) and blind to stale declarations (M3 = 141). A2
misses 171 changes ONLY because they were account records: CL-1369's mechanism, in the model.

### 5.1 What this does to R-CL1369-1

**The recommendation is RA, restated with the failure beside it.** RA detected every change in
every world and twin, with no noise, and caught the plant's account-record change, which the
newest-schedule-date pin and activation both missed. The failed clause says the pre-registration
mis-modelled how the existing suite's fixed-date pin behaves; it says nothing against RA. Hussain
decides whether that suffices or a corrected step 4 is owed first (it can run without his word if
he asks for it).

**Agreement:** the three legs agree that a stale premise must be detected at the current state and
not at a fixed date: our stores (M1, M2: the premise false since 2026-10-26 and the suite green), the
sources (Sculley, *"It should be easy to automatically assert and verify basic facts about the
configuration"*; Breck 2019, the two-path disagreement alerts rather than blocks), and the
simulation (A3 zeros; A2 misses the account-record changes). They DISAGREE in one place: Sculley
(B) argues for removing dead paths, while RA keeps the inactive guard and runs it elsewhere. That is
resolved for keeping because the guard is the one detector of R-002's shape, and RA makes it run
rather than leaving it callable and dead (Knight, A: the fault was the dead callable thing nobody
retested and the signal nobody routed). The simulation leg FAILED one pre-registered clause, on the
status-quo arm, as stated above.

### 5.2 Classification of the ask, and what waits

The cluster reads as a kept kind by words (*"live orders or money (notional)"*), and its ruling
cell is the route plus activation question. So it waits for Hussain (0766b79b), as F293 did. The
ask, one question: **R-CL1369-1, adopt RA (the suite premise detector, the dated corrections, the
guard left inactive), with the step 4 failure on the status-quo clause stated?** The route evidence
(M4, 2.3) goes into addendum 1654's open BTC pilot pair ruling, and is not a second ask.

RULINGS: R-CL1369-1 to Hussain via amos-assistant, recommendation RA, PROVISIONAL, not built (kept
kind by words). The route: already open as addendum 1654's BTC pilot pair ruling; evidence carried.

### 5.3 LEFTOVERS

- RULING R-CL1369-1: RA (recommended, with the A0 clause failure), or a corrected step 4 first.
- EVIDENCE for addendum 1654 (BTC pilot pair): 7 of 14 fills on BTC-GBP since 2026-09-03 (4 taker at
  80, 3 maker at 40); Kraken Tier 1 80 taker / 40 maker / 20 FX per side (B); the registry cannot
  price BTC-GBP (`CostScheduleAbsent`).
- Read while writing this: the pipeline's `detect(identity, {})` gives every registered check an
  empty context, but `strategy_active_not_available` (`config_resolution.py` line 704) reads only the
  identity, so the cost guard is the only check the empty context starves. No further fault.
