# R-CL806-1 — XRP-USD is declared in the traded universe and no order edge can send it

F207-TRADED-UNIVERSE-ONE-SOURCE, row CL-806. Session A12, worktree wt-A12,
2026-11-20. Four steps, one commit each. amos-assistant, 2026-11-20 ~14:45Z,
on Hussain's word (ledger 6d451fde): R-CL806-1 stays in force as built but was
sent back for not running the four steps; run them in a new note.

## The question

R-CL806-1 is the PROVISIONAL self-resolved at the F207 build (ec84e989,
addendum 1352). It is carried in `adaptive_apex/compliance/traded_universe_check.py`
`KNOWN`, key (DECLARED_UNROUTABLE, "XRP-USD", "*"): *"declared 2026-08-20 under
ratification to scope G1 and unblock Milestone 8's register-gated scenarios;
the Kraken edge was never extended to it. Default kept: declared ahead of
routing (G1 asks MORE, the conservative direction); routing it is a
venue-order act and dropping it is a universe act, both Hussain's"*. The
build's research is `research/R-CL806-traded-universe-one-source.md`.

**The question for Hussain:** XRP-USD is in `config/system.yaml`
`compliance.traded_universe`, and `LiveKrakenAdapter._ALLOWED_SYMBOLS` cannot
send it. What should the estate do about that disagreement?

What is not in question: the reconciliation check itself (CL-806, built and
in force), R-CL806-2 (the IBKR edge, a separate ask), and XRP's Sharia
standing, which this note reads and does not judge (S13).


## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| K | As built (provisional R-CL806-1): keep XRP-USD declared; the disagreement is carried in `KNOWN` with its basis. |
| X | Drop XRP-USD from `traded_universe` (a universe act). |
| R | Route it: add XRP-USD to the Kraken order edge (a venue-order act). |
| S | Split the key: one list G1 is asked about, another the order paths may send, each reader taking the one it needs. |
| T | K, with a bound: the carried disagreement is re-raised at a named event (an XRP strategy first passing creation, or XRP's eligibility record expiring). |

### The measurement

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at
ed57429d, by `research/measure_r_cl806_1_options.py` (derived from data).

* **Who reads the key in code** (grep of `adaptive_apex`, `scripts`, `tools`):
  three readers, as the F207 note found. `eligibility_registry.build_default_registry`
  (G1's scope), `screening_store.load` (passed through) and
  `alerts/rules.stale_traded_series` (the stale-series alarm). No order path,
  no creation stage and no Milestone 8 scorer reads it.
* **G1's verdict with and without XRP:** `g1_ready()` = (True, []) for
  {BTC-USD, XRP-USD} and for {BTC-USD}. Today XRP in the scope moves nothing.
* **XRP's eligibility record:** XRP-USD/kraken CONDITIONAL, evidence S4,
  SCREENED, ruling authority None, assessed 2026-08-20, **expires
  2027-02-20**; *"no Sharia authority appointed - nothing on this record is
  certified"*.
* **The stale-series alarm on XRP** (`data/alerts/outbox.jsonl`, keys
  `stale:XRP*`): 18 events over five days (2026-11-11, 13, 17, 18, 20), three
  of them SENT as P1 to Hussain (15m, 1h, 1d), the rest queued, deferred,
  repeated or resolved. Today the 15m series is stale (last bar 2026-11-15,
  480 bars missing); 1h and 1d are fresh.
* **XRP is in active research use, without reading the key:**
  `kc4_pool.jsonl` 341 trials registered and resolved, 2026-08-29 to today
  (78 strategy episodes, 73 pilot adjustments, 2 CSMOM, 123 sweep variants,
  43 edge screens, 21 held-out batches, 1 hold); `bg_progress.jsonl` 1,040
  rows; `bg_parked.jsonl` 40; `regime_loop_calls.jsonl` 17,384 of 173,835
  (10%); one holdout reservation (XRP-USD.CC 8h, reserved today).
* **Demand to trade it:** `bg_passes.jsonl` 0 of 57 passes on XRP;
  `data/paper_test` no file mentions XRP; `fills_unattributed.jsonl` 0 of 11
  fills.
* **The edge:** `_ALLOWED_SYMBOLS` = {BTC-GBP, BTC-USD}, set at d580002e
  (2026-09-03, *"GBP10 live-proven twice"*); its refusal reads *"This adapter
  has not been validated for other symbols."*
* **The cost:** XRP-USD/kraken resolves (schedule KRAKEN_XRP_USD_SPOT_TAKER v1:
  commission 80 bps, fx 20 bps, impact 5.2 spread-bps at USD 1,000).
* **Between a pass and an order:** no reader checks routability (grep for the
  edge, `routable` and `DECLARED_UNROUTABLE` outside the check finds only the
  CL-806 gate). A strategy on XRP that passed would reach the Kraken edge and
  be refused there.
* **Milestone 8:** `runtime/universe_applicability.py` says of itself
  *"WHAT THIS REGISTER RESTS ON NOW: nothing universal"*: its releases of
  2026-08-20 rest on `runtime/universe_state.py`, which does not read the key
  (derived from the code, read today). The yaml's sentence that a second
  member is *"the stated unblocker"* is a history of why XRP was declared,
  not a dependency in code.

### Each option broken

| Option | What breaks it, measured |
|---|---|
| K | Its stated reason (*"G1 asks MORE, the conservative direction"*) moves nothing today: g1_ready is (True, []) with or without XRP. ~~It will move on 2027-02-20, when XRP's record expires and G1 is asked about an instrument nothing can send.~~ *(Struck 2026-11-20 in step 3: `g1_ready()` takes no date and blocks only on a missing or unscreened record (`eligibility_registry.py`, the method body read in step 3), so the record's expiry does not move it; expiry is read by `resolve()`, per order. The scope moves G1 only if XRP's record is removed or loses its screening.)* The P1 stale alarm has reached Hussain three times in five days about that instrument. A strategy on XRP can pass creation and then be refused at the edge, with nothing in between to say so (0 passes so far, 153 trials carrying a strategy id). |
| X | A universe act, and it re-opens the expansion ratified 2026-08-20. G1's verdict does not change (measured). The stale alarm on XRP stops, yet XRP still feeds 10% of the regime loop's calls and 341 KC4 trials, so its staleness would go unalarmed while research uses it. Milestone 8 does not re-block in code (the register rests on `universe_state`, not the key). |
| R | A venue-order act on an instrument whose record is CONDITIONAL / S4 / SCREENED with no ruling authority (S13: screened, not compliant). The edge says it *"has not been validated for other symbols"*; BTC was validated by two live GBP10 probes and XRP by none. No strategy on XRP has passed (0 of 57 passes), so routing serves no present demand. |
| S | Adds a list to a key whose defect is having two lists (R-002's shape, the F207 note's route). Three readers would each have to choose a list. It partly duplicates `traded_universe_check`, which already names the disagreement. |
| T | Needs a reader of `bg_passes.jsonl` and of the record's expiry inside the check, which the check does not have (it reads the yaml, the edges and the records). Its two triggers are measured: 0 XRP passes today; expiry 2027-02-20. Until a trigger fires it is K. |

### What step 1 leaves for step 2

* Is it sound to declare an instrument in scope for the compliance question
  before any route to trade it exists (K, T), or must the two lists agree (X,
  R, S)?
* What do pre-trade control rules say about an instrument a firm declares but
  cannot send, or can send but has not declared (R)?
* Is a time- or event-bounded acceptance of a known gap an established
  practice (T)?
* Is "one source, readers derive" the known remedy for two lists (S)?

## 2. Step 2 — graded sources, full text, at each break

Read on 2026-11-20 by a research leg for this note. FIA 2024, FCA 2018,
ESMA/2011/456 and BCBS 239 were fetched as PDFs and read in full; their quotes
are exact. HTML pages came through an extract tool and are marked (extract):
verbatim as returned, possibly segmented, to be re-read whole before more
weight is put on them. The three sources the F207 note already graded (RTS 6
Art 15(5), SEC 15c3-5(c)(2)(ii), the SEC staff FAQ) were not re-read and are
not cited here.

**A grading note.** On this estate's scale A is "peer-reviewed and
replicated". No source below is that. Binding regulation and standards text is
graded B with its binding scope stated, so a reader does not take a
regulator's text for a measurement.

### At the breaks of K and R: is a declared-but-unroutable instrument a control defect?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | FIA, a trade body representing clearing firms, exchanges, trading firms and vendors; interest in industry standards over mandates | FIA, *Best Practices for Automated Trading Risk Controls and System Safeguards*, July 2024, fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf, p5 §1.1 | *"Systems should prevent orders from being placed in cases where no order size limits have been set for an instrument."* | Not binding; futures focus. Default-deny for an unconfigured instrument: the Kraken edge refusing XRP is the recommended behaviour, not a fault |
| B | same | same, p4 §1 | *"Similar pre-trade controls may often exist at multiple points within the order flow and are used to mitigate risk from different viewpoints."* and *"The implementation and configuration of the controls set forth below should be reviewed on a regular basis and updated as necessary."* | More than one control point is normal; review asked, no interval. Read in full, no instrument-permission list appears among its controls |
| B | FCA, the UK regulator; supervisory observations, not rules; the cover now marks the review historical | FCA, *Algorithmic Trading Compliance in Wholesale Markets*, Feb 2018, fca.org.uk/publication/multi-firm-reviews/algorithmic-trading-compliance-wholesale-markets.pdf, p11 §3.3 | **Argues for approval ahead of enablement:** *"controlled deployment of a trading algorithm, with predefined limits on the number of financial instruments traded and the trading volumes, strategy positions and the number of venues to which orders are sent"* | UK MiFID firms; likely not binding on a small own-account crypto firm (not verified). The live set narrower than the approved set is the expected rollout shape |
| B | ESMA; Art 16 guidelines, comply-or-explain, WITHDRAWN 2018 as incorporated into MiFID II | ESMA/2011/456, Annex I, esma.europa.eu/sites/default/files/library/2015/11/2011-456_0.pdf, p40 GL4 2(b) | *"Investment firms should be able to automatically block or cancel orders from a trader if they are aware for a financial instrument that a trader does not have permission to trade."* | The OTHER direction (routable, not permitted) is what controls must block. Historical |
| B | same | same, p36 GL2 2(d) | *"Investment firms should roll out the deployment of trading algorithms in a live environment in a controlled and cautious fashion by, for example, limits being placed on the number of financial instruments being traded"* (trunc.) | **Argues the other way from "the lists must agree":** a staged subset is expected |
| B | same | same, p41 GL4 2(f) | *"These procedures and arrangements should make compliance and risk management staff aware of when controls are being overridden and require their approval for the overriding of these controls."* | A carried exception needs recorded approval: K's `KNOWN` entry is that record, but R-CL806-1 is not yet approved |

What this settles: no source found treats declared-but-unroutable as a
defect; the defect the rules name is the reverse (sendable, not permitted).
Two regulator texts expect a narrower live set during enablement. That is
against X and S as remedies for a defect, and leaves R a separate decision to
enable, not a repair. It does not answer K's measured break: a scope that
moves nothing today and an alarm that pages about it.

### At the break of S: one list with derived views, or two lists?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | Basel Committee, a standard setter, binding through national supervisors | BCBS 239, Jan 2013, bis.org/publ/bcbs239.pdf, p15 para 36(d) | *"A bank should strive towards a single authoritative source for risk data per each type of risk."* | Addressed initially to SIBs (para 13); aspirational. Does not bind this firm |
| B | same | same, p14 footnote 16 | **Argues the other way, in the same text:** *"Banks do not necessarily need to have one data model; rather, there should be robust automated reconciliation procedures where multiple models are in use."* | Several lists are acceptable if reconciled automatically: `traded_universe_check` (CL-806) is that reconciliation |
| B | same | same, p16 para 39 | *"Documentation should include an explanation of the appropriateness of any manual workarounds, a description of their criticality to the accuracy of risk data aggregation and proposed actions to reduce the impact."* | A carried workaround needs a stated reason and a plan to reduce it |
| B | Liu et al., academic; arXiv preprint, NOT peer-reviewed; sells nothing | *Rethinking Software Misconfigurations in the Real World*, arXiv:2412.11121v1, arxiv.org/html/2412.11121v1, §IV-A (extract; first 100k of 111k characters read) | *"Software users may repeatedly set the same configuration options, resulting in a configuration error."* and *"This type accounts for 13.49% (111/823) of all misconfiguration cases."* | The 13.49% is the whole §IV-A family, not duplicates alone; 7 open-source systems. Duplicated configuration is a measured error source |
| C | Fowler, consultant and author (Thoughtworks; sells books and consulting) | *BoundedContext*, 2014, martinfowler.com/bliki/BoundedContext.html (extract) | **Argues the other way:** *"total unification of the domain model for a large system will not be feasible or cost-effective"* | Essay, second-hand from Evans (not read). Separate lists per purpose, with explicit mappings |

What this settles: the standard's own text accepts two lists under automated
reconciliation, which the estate now has (CL-806). S adds a list without
removing one; no source supports that as a remedy.

### At the break of T: is a bounded acceptance of a known gap established?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | NIST glossary, citing SP 800-53 Rev 5; binding on US federal systems | csrc.nist.gov/glossary/term/plan_of_action_and_milestones (extract, segmented) | *"A document that identifies tasks that need to be accomplished."* ... *"milestones for meeting the tasks, and the scheduled completion dates for the milestones."* | A plan of action carries dates by definition. Does not bind this firm |
| B | FedRAMP (GSA), legacy program page, marked reference-only since 2026-06-24 | fedramp.gov/legacy/playbook/csp/authorization/poam/ (extract) | *"CSPs are required to check in with the vendor at least once a month to determine the status of the patch/fix."* | An EVENT-bounded acceptance (closes on the vendor's fix) with a periodic re-check. Cloud providers only |
| B | BCBS 239 (as above) | p12 para 22 | *"There should be no trade-offs that materially impact risk management decisions."* | Exceptions are bounded by materiality |
| B | same | p22 para 82 | *"When a supervisor requires a bank to take remedial action, the supervisor should set a timetable for completion of the action."* | Remediation is time-bound |
| C | Barracuda blog (a security vendor) reporting a survey commissioned by Replica Cyber (sells an application platform), n=200 | blog.barracuda.com/2026/05/20/security-exceptions-cybersecurity-risk (extract) | **The critic of standing exceptions:** *"The survey makes it clear, however, that when it comes to security policies far too many of the exceptions granted are permanent."* | No figure given; second-hand vendor survey. Never leaned on |

What this settles: a dated or event-closed acceptance with a re-check is the
established shape in three practitioner texts; a standing exception is the
criticised one (C only). K as built has neither a date nor a closing event.

### At the break of K: scope the compliance question wider than activity?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | FCA 2018 (as above) | p9 §2.8 | **For wider scoping:** *"Investment decision algorithms that do not initiate orders or the timing, price or quantity of an order may not fall under the definition in MIFID II but examples of good practice we observed ensured these were subject to the same systems and controls as for algorithmic trading."* | Controls applied beyond the strict definition are good practice. Bears on XRP as a research instrument |
| B | ESMA/2011/456 (withdrawn) | p18 para 71 | *"The scope of this guideline is purposefully broad, so as to capture all investment firms who make use of trading algorithms, including those not constituting high frequency trading."* | Broad scope chosen on purpose |
| B | FCA 2018 | p18 §4.8, Poor practice | **Against, by analogy:** *"controls are set without consideration of expected activity levels and therefore apply levels which are often significantly higher than normal trading activity. In these cases, it is difficult to demonstrate the effectiveness of these controls."* | About limit levels, not instrument scope; calibrate to actual activity |

What this settles: B-grade support on both sides, none decisive. Wider scope
is defended where the instrument is in real use (FCA §2.8); XRP is (341
trials, 10% of regime calls, step 1). A control that pages about activity that
does not exist is the FCA's poor-practice shape by analogy.

**NOT USED:**
* Yin et al., SOSP 2011: full text not retrieved (403, no open copy).
* Xu & Zhou, ACM CSUR 2015: no free full text; not read.
* IOSCO DEA Principles 2010: 403, then over the fetch size limit; not read.
* NIST SP 800-37 Rev 2 and SP 800-39: not fetched in this run.
* NIST SP 800-53 Rev 5 CA-5: read only on a third-party mirror (CSF Tools), not the NIST text; not used.
* ISO 31000, ISO/IEC 27001: paywalled; not read.
* PCI DSS v4 compensating controls, AICPA DC 200: official text not retrieved; snippets only, not used.
* A "40% of exceptions expired without review" figure: a search snippet only, its study unknown; not used.

### What step 2 gives step 3, by option

* **K:** the rules name no defect in it; regulators expect approval ahead of enablement. But it is a standing exception with no date and no closing event, the shape the practice texts bound (NIST, FedRAMP, BCBS para 82).
* **X:** removes a scope no rule requires narrowing; and research use is the case the FCA cites for wider controls.
* **R:** the rules treat enabling as its own decision with controlled rollout (FCA §3.3, ESMA GL2); nothing in them makes it a repair. XRP's record is SCREENED with no ruling authority (S13).
* **S:** two lists under automated reconciliation are accepted (BCBS fn 16); a third is supported by nothing.
* **T:** the established shape for a carried gap: a closing event and a re-check.

**Worth pre-registering (E):** how often, and for how long, the declared list
and each venue's edge have disagreed across this repository's history; no
source measures one list against two on errors.

## 3. Step 3 — refine, and the recommendation

### A correction to step 1, found while refining

Step 1 said K would move G1 on 2027-02-20, when XRP's record expires. It does
not: `g1_ready()` takes no date and blocks only on a traded-universe
instrument with no record, or a scoped record unscreened (read today in
`adaptive_apex/compliance/eligibility_registry.py`). Expiry is read by
`resolve()`, for an order. Struck in place in step 1 with this reason. K's
break stands on its other legs: its stated reason moves nothing today, the
alarm pages about the instrument, and a pass on XRP would meet the edge with
nothing between.

### Dropped, with the step that dropped them

* **X (drop):** step 1, a universe act that re-opens the 2026-08-20 ratification and silences the stale alarm on a series 341 trials and 10% of regime calls use; step 2, no rule requires narrowing a scope, and the FCA cites wider control scope where an instrument is in real use (§2.8).
* **R (route):** step 1, a venue-order act on a SCREENED record with no ruling authority, an edge never validated for XRP, and no pass to serve (0 of 57); step 2, enabling is its own decision with a controlled rollout (FCA §3.3, ESMA GL2), not a repair. It stays open to Hussain as a separate act whenever an XRP strategy passes.
* **S (split):** step 1, a third list on a key whose defect was having two; step 2, two lists under automated reconciliation are accepted (BCBS 239 fn 16), and CL-806 built that reconciliation. Nothing supports a third.

### Kept, and what refining them found

* **K** is kept as the baseline and the standing provisional.
* **T** is kept, and refining it fixes its closing events from what step 1 measured and step 2 named (a closing event and a re-check, NIST POA&M, FedRAMP). No new option is added; T's two events were named in step 1, and one is replaced below with its reason:
  * **T-pass:** the first creation pass on an instrument declared but unroutable (`bg_passes.jsonl`, 0 on XRP today). From that moment a strategy exists that the edge would refuse, and routing (R) becomes a live decision for Hussain.
  * **T-record:** the expiry event step 1 named is replaced by **the record's own status**: the carried entry is re-raised if XRP's record is removed, loses its screening, or passes `expires_on` (2027-02-20). Expiry alone does not move G1 (the correction above), but a declared instrument whose record has lapsed is one G1 should no longer be scoped to without a word; the re-check reads it at the date.
  * Each re-raise is a REPORT to amos-assistant (the route ruled in addendum 1134), never a refusal and never an act on the universe or the edge.

### The recommendation

**Recommend T**: keep XRP-USD declared, as built, and bound the carried
disagreement by two closing events, T-pass and T-record, each re-raised to
Hussain through amos-assistant when it fires; nothing is dropped, routed or
split.

**The reason, from steps 1 and 2:**
* No source treats declared-ahead-of-routing as a defect, and two regulator
  texts expect the live set to be narrower than the approved one (step 2).
  So keeping the declaration is sound, and X, R and S are not repairs.
* What step 1 found wrong with K is that it carries the gap with no end: no
  date, no event, no re-check. That is the shape the practice texts bound and
  the C-grade critic names (step 2). T adds exactly the two events that would
  change the decision: a strategy that cannot be sent, and a record that no
  longer stands.
* XRP is in heavy research use without reading the key (step 1), so the
  question G1 is asked about it stays useful.

**What it costs:** a build: `traded_universe_check` gains readers of
`bg_passes.jsonl` and of each record's status and expiry, and the carried
entry gains its two events. No number in a decision path, no universe or
venue act.

**What it does not fix:** the stale-series alarm paging Hussain about XRP
(three P1 sends in five days) is the alarm's own design, unchanged by any
option but X; it is named here, not decided.

### The criteria's form, fixed now, before any prediction

The step-4 simulation scores K and T over a year of estate events (X, R and S
are reported as plants: each is an act on the universe or the edge without a
ruling). Each criterion is read **per world, in every world, on every seed**,
never pooled:
* **M1, a pass is seen:** the days from the first pass on a declared,
  unroutable instrument until Hussain is asked stay within a stated bound.
* **M2, a lapsed record is seen:** the days from a record lapsing (removed,
  unscreened or expired) until Hussain is asked stay within a stated bound.
* **M3, no noise:** the number of asks with no event behind them stays within
  a stated bound.
* **M4, no act:** the policy makes no universe or venue change without a
  ruling.

The thresholds are set in the pre-registration with their reasons, before
the gate is written.

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_r_cl806_1_bounded_carry.py`, committed alone after this section.
It prints to stdout only and writes no file. Nothing in it may differ from
this section; where it must, the results say so and why.

**THE WORLD (grade E: a proxy of a year of estate events, not the estate).**
One simulated year is 365 days from 2026-11-20 (day 0). 2,000 years per world
and seed.

* **The first creation pass on XRP:** day ~ exponential with mean P in {60,
  180, 720} days; no pass that year when it falls past day 364. Chosen a
  priori around step 1's measurement (0 XRP passes of 57, over 83 days of XRP
  trials).
* **The record:** expires on day 92 (2027-02-20, step 1). Before expiry it is
  renewed (expiry moved 180 days on) with probability rho in {0, 0.5, 0.9},
  chosen a priori (no renewal is on record yet). Independently, the record is
  removed or unscreened on a day drawn at rate u in {0, 1/365} a day, chosen
  a priori.
* **The check's cadence:** the re-check runs nightly, and a night's run is
  missing with probability q in {0.17, 0.5}. 0.17 is derived from data: the
  nightly run logs exist for 19 of the 23 days 2026-10-29 to 2026-11-20
  (`data/governance/promotion_runs/`). 0.5 is a stress world.
* **An unreadable store:** on a night the check runs, `bg_passes.jsonl` or the
  record reads as unreadable with probability f in {0, 0.01}, chosen a
  priori. T fails closed: an unreadable night is one ask, with no event
  behind it.

That is 3 x 3 x 2 x 2 x 2 = 72 worlds.

**THE POLICIES:**
* **K:** asks nothing; the carried entry stands.
* **T:** on each night the check runs, asks once when T-pass has happened and
  was not yet asked, once when T-record has happened (expiry passed without
  renewal, or removal) and was not yet asked, and once on an unreadable
  night. An event is asked on the first night the check runs on or after it.
* **X, R, S** are scored as plants: each is an act on the universe, the edge
  or the key on day 0, without a ruling.

**SEEDS.** Fixed 806, 1806 and 20261120, plus one fresh seed through `--seed`,
not equal to a fixed one.

**THE MEASURES, per world and seed, over its 2,000 years:**
* M1 = the 95th percentile, over the years with a pass, of the days from the
  pass to the ask (a year's end with no ask counts as the days left plus one);
* M2 = the same for a record lapse;
* M3 = the 95th percentile, over all years, of asks with no event behind them;
* M4 = acts without a ruling.

**CRITERIA, for T. Each holds per world, in every world, on every fixed seed
and on the fresh seed (fixed in step 3; never pooled across worlds):**
* **M1 <= 3 days.** Chosen a priori: an event on a Friday reaches the next
  working sitting.
* **M2 <= 3 days.** Same reason.
* **M3 <= 4 asks a year.** Chosen a priori: one a quarter; more would be the
  noise step 1 found in the stale alarm (three pages in five days).
* **M4 = 0.**

**THE PLANTS (R24):**
* **RED:** K fails M1 in every world-seed with at least one year holding a
  pass (it never asks). X, R and S each fail M4 in every world-seed.
* **GREEN twin:** T in the worlds with q = 0.17 and f = 0 meets M1 to M4. Same
  `simulate()` path, same draws.

**THE DECISION RULE, stated now:**
* If T meets M1 to M4 in every world, the recommendation T stands.
* If T fails a criterion that K meets in the same worlds, the recommendation
  changes to K, and the results say so.
* If T fails a criterion K also fails, T stands, the failing criterion and
  its worlds go into the ask, and nothing is re-tuned.

**A PREDICTION, stated before the gate exists:** T fails M1 and M2 in the
q = 0.5 worlds (three missed nights in a row has probability 0.125, above
the 5% tail), and M3 in some f = 0.01 world-seeds (a mean of about 3.6
unreadable nights a year). K fails M1 and M2 everywhere an event occurs, so by
the third clause T would stand with those failures named.

**WHAT THIS DOES NOT TEST:** whether a pass on XRP should then be routed
(R stays Hussain's act); the stale-series alarm; the real reader's error
modes beyond "unreadable".

## 5. Step 4 — results, against the pre-registration cff43a94

**The run.**
* Pre-registration: **cff43a94**.
* Gate: `scripts/mc_r_cl806_1_bounded_carry.py`, committed alone at
  **b8ec0c35**, run once, unchanged.
* Seeds: fixed 806, 1806 and 20261120, fresh **60231**. Each world's draws use
  seed x 1000 + the world's index; the pre-registration did not state this
  derivation, and it changes no rule. One reading it left open is fixed in the
  gate's docstring: a renewal recurs at each expiry inside the year.
* 72 worlds x 4 seeds = 288 world-seeds, 2,000 years each. About 4 s.

**The plants behave.** RED: K fails M1 in every world-seed (it never asks;
its 95th-percentile wait is 357-359 days, the year's end). RED: X, R and S
each fail M4 everywhere. GREEN: T at q = 0.17, f = 0 meets M1 to M4 (M1 and M2
1 day, no noise).

**The criteria for T, per world and seed:**

| Criterion | Holds in | Fails in | K also fails there |
|---|---|---|---|
| M1 pass seen within 3 days | 149 of 288 | 139 | 139 (all) |
| M2 lapse seen within 3 days | 146 of 288 | 142 | 142 (all) |
| M3 at most 4 asks a year with no event | 216 of 288 | **72** | **0** |
| M4 no act without a ruling | 288 of 288 | 0 | 0 |

* **M1 and M2** fail only in the q = 0.5 worlds (every one), where T's 95th
  percentile is 4 days against the bound of 3; at q = 0.17 it is 1 day. K
  waits 273-359 days in the same worlds. As predicted.
* **M3** fails in EVERY world with q = 0.17 and f = 0.01 (18 worlds, all four
  seeds): T's 95th percentile is 6 unreadable-night asks a year against the
  bound of 4. It holds at q = 0.5, f = 0.01 (4 asks), because fewer nights
  run. K never asks, so it meets M3 everywhere. **The prediction was wrong
  here:** it said "some" f = 0.01 world-seeds and the third clause; it is
  every such world at the measured cadence, and T fails it alone.

**The decision rule, applied as written.** T fails M3 in 72 world-seeds where
K meets it. By the second clause, **the recommendation changes from T to K**.
Where both fail (M1 and M2 at q = 0.5), the third clause would have kept T;
the second clause governs because M3 is T's alone. Nothing is re-tuned.

### The recommendation after the results

**K, as built (R-CL806-1 as it stands):** XRP-USD stays declared; the
disagreement stays carried in `KNOWN` with its basis.

What the ask carries with it:
* **What K costs, measured:** it never re-raises. A pass on XRP or a lapse of
  its record would wait until someone happens on it: 273 to 359 days at the
  95th percentile in the simulation, and in the estate nothing between a pass
  and the Kraken edge reads routability (step 1).
* **Why T lost:** its fail-closed rule asks once per unreadable night, and at
  the measured nightly cadence a 1% unreadable rate gives 6 asks a year at the
  95th percentile. The unreadable rate f = 0.01 is chosen a priori and
  unmeasured.
* **Named, not an option here:** a T that asks once per run of unreadable
  nights, or that reports an unreadable store through the existing health
  route rather than as an ask, would not carry this noise. It was not broken
  in step 1 and is not recommended here; it needs its own four steps.
* **R stays open to Hussain** as a separate venue-order act on a SCREENED
  record (S13) once an XRP strategy passes.
* **Step 1's struck claim:** XRP's record expiry does not move G1 (step 3's
  correction), so K's stated reason, "G1 asks MORE", holds only while XRP's
  record stands screened.

**Simulation leg:** scripts/mc_r_cl806_1_bounded_carry.py

**Agreement:** the three legs agree that the declaration may stand ahead of
routing (step 1: no order path, creation stage or Milestone 8 scorer reads the
key; step 2: no source treats it as a defect, and FCA §3.3 and ESMA GL2 expect
a narrower live set) and that X, R and S are not repairs. They DISAGREE on
bounding it. The research favours a closing event and a re-check (NIST POA&M,
FedRAMP, BCBS para 82, all B); the measurement shows K's gap has no end; but
the simulation, by its pre-registered rule, rejects T as specified, because
its fail-closed asking adds noise K does not. The noise rests on an unmeasured
unreadable rate.
