# R-F168 — Trading-first: what blocks trading, what engineering may decide, and the weekly headline (CL-683, CL-684, CL-685)

*Research by session A5, 2026-11-16, for F168-TRADING-FIRST (handed from batch
B-3c, Hussain "yes"). The cluster is **research only, to station 3 (ruling-blocked)**:
`tools/fold_claim.py claim` refused it, because all three rows carry YES in
Needs-a-ruling and none has a disposition. This note does stations 1 to 3 of
vault `05-build/fault-build-order.md` (re-verify, cluster, rank). It also prepares
the three rulings for Hussain, each with the measurement it needs.
Nothing here is built.*

The measurements are from `scripts/measure_f168_trading_first.py` (read-only),
run 2026-11-16 at about 17:50 UTC against the live tree
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` and vault `C:\Users\info\Documents\AMOS-vault`.
Every figure is **grade D** (our own measurement) unless the line says otherwise.

R2 check, done before anything else: `MILESTONE_LEDGER.md` (live tree) carries no
CL-683, CL-684, CL-685 or F168 entry. The only source is the trading-first note
under addendum 1178 (308d38dd). `tools/rulings_tickets.py` names none of the three.
**None has a disposition, so nothing here re-asks a settled ruling.** One part of
CL-684 does re-open one, and section 2 says which.

---

## 1. Station 1: re-verify each row

### CL-683: *"Nothing measures what is blocking trading"*. **LIVE, with one restatement.**

- **The code still reads as the row says.** `adaptive_apex/governance/dispatcher.py`
  `pick_next` orders by build wave, then tier (*"a priority, not a block"*, Hussain
  2026-11-12). `tools/fold_clusters.py` `Cluster` has a `tier` and no
  pipeline field. `tools/capability_inventory.py --check "trading pipeline"`,
  `"pipeline class"` and `"capacity budget"` each return *"No module matches"*.
- **Restatement.** The row says no record classifies a cluster. Two partial ones exist:
  1. Station 3's **tier 1** is defined as *"on the money path or the constraint"*
     (fault-build-order.md, station 3). That is a trading classification in part,
     but it is a priority with the constraint never named. No record says what
     "the constraint" is today.
  2. Every fault row carries a **bracketed tag** (`[CREATION]`, `[COST]`,
     `[GOVERNANCE]`, ...). Joining the tags gives a usable first cut, measured below.
- **Measured: capacity by tag.** 93 hands on the board since 2026-11-12. A hand is
  counted under the tag most of its rows carry.

  | class (proposed, section 3) | tags | hands |
  |---|---|---|
  | trading pipeline | CREATION 8, COST 7, TESTING 4, LOOPS 3, PROSPECTING 3, TESTER 3, RESEARCH 3, CROSS-ASSET 2, GATES 2, REGIME 2, COST RESEARCH 2, LIVE PATH 1, DATA 1, COMPLIANCE 1, EXECUTION 1, RUNTIME 1, SCENARIOS 1 | **45** |
  | estate (governance, tooling, health) | GOVERNANCE 25, HEALTH 8, TESTS 5, CITATIONS 2, HARNESS 2, LIVE STORES 1, REPORTING 1, TESTS / HARNESS 1, ARTIFACTS 1, ALERTS 1, RELEASE 1 | **48** |

  So about **48% of hands since the direction went to the trading pipeline by tag**.
  But **a tag says where a fault lives, not whether it blocks a trade.** That is
  the row's real point, and it stands.
- The register has 112 open rows. Of these, 32 carry no parseable tag: they are
  older rows written before the bracket convention, so the tag join leaves them out.

### CL-684: *"Which decisions engineering may take without Hussain is not written down as classes"*. **RESTATED.**

- **The premise is false as worded.** `config/delegation_interval.yaml` (version 1)
  is the operator's file. It was **RATIFIED by Hussain on 2026-10-06** in two acts,
  "ratified" and then "okay ratifying all 5 now" (ledger addenda 575, 597 and 600,
  confirmed under CL-196 on 2026-10-09). It writes down:
  - eight **HALT classes**: money; a venue order; universe or compliance; a
    §51/§46.3 amendment; an append-only rewrite; an external send; *"any number a
    decision path newly reads"*; a mechanical edit across records not read;
  - *"ambiguity: HALT"*;
  - a **provisional** regime for *"every act not in halt_classes"*;
  - an **earned_authority** route: a class may be delegated once its record was
    made in shadow, and the first overturn returns it to review.

  FIX_DRILL step 6 reads the same list. `adaptive_apex/alerts/rulings.py`,
  `alerts/telegram.py` and four gates read the file.
- **What is actually missing, stated as the gap.** The classes exist. What does
  not exist is any delegated class: the earned-authority route has never been run.
  - Every non-HALT act is still *"listed for the sitting"* and *"overrulable"*.
  - **No class has been graduated**, so every provisional still reaches him one by one.
  - HALT classes 4 and 7 are wide: any §46.3 repair of a check, and any number a
    decision path newly reads.
- **Measured: how he rules.** The register has 91 rows whose ruling cell records
  a verbatim ruling. The rows were grouped by keywords in their reason text against
  the HALT list. This is rough (grade D): a keyword is not a reading.

  | reason class (keyword) | ruled | a bare accept of the recommendation |
  |---|---|---|
  | 1-2 money / venue / account | 17 | 16 |
  | 3 universe / compliance | 3 | 3 |
  | 4 a check, §46.3 or §51 | 15 | 14 |
  | 5 append-only | 1 | 0 (took option (1), the recommended one) |
  | 7 a number in a decision path | 19 | 14 |
  | none of 1-8 | 36 | 26 |
  | **total** | **91** | **73** |

  The 18 that were not a bare accept were read by hand.
  - 13 still accept: "confirm", "recommendation ratified", "yees", "f27 a+ yes",
    "A10's recommendation is accepted", option (1), and the single letters "a"
    on CL-634, CL-721 and CL-722.
  - 5 change or redirect the recommendation:
    - CL-74: he opened three routes;
    - CL-279: *"switch to option a"*;
    - CL-575: *"mark this file as legend and retire it"*;
    - CL-629: *"live trading loop shouldnt actually be trading on eodhd's bar"*;
    - **CL-577** (addendum 1091): *"i shouldnt be deciding these things. there
      have to be multiple rules and they have to be well, researched,tested, break
      tested, simulated and added"*.

  **About 86 of 91 (95%) accept what engineering recommended. Two of the five
  changes (CL-629, CL-74) are of the kind only he could make: direction on the
  money path. CL-577 is his own statement of this row.**
- **The open asks today, classified.** 43 open rows carry YES. Many already
  carry a dated RULED note and are open only for their build. Of the rows still
  waiting on him, almost every one maps onto a HALT class:
  - class 4, a check or pre-registration: CL-459, CL-467, CL-469, CL-516,
    CL-565, CL-588, CL-626, CL-656, CL-729;
  - class 7, a number: CL-361, CL-362, CL-559, CL-694;
  - class 1, money or an entitlement: CL-286;
  - class 3, scope: CL-697, CL-722;
  - class 5, append-only: CL-702.

  **The rows with no HALT class are about the governance process itself:**
  CL-105, CL-106, CL-683, CL-684, CL-685, CL-691. **So the burden is not
  unclassified asks. The classes are wide, and nothing graduates out of them.**

### CL-685: *"No weekly headline reports the trading outcome"*. **LIVE, with two figures restated.**

- **The code still reads as the row says.**
  - `adaptive_apex/alerts/activity.py` sends counts and the estate's own words.
    Its content rule 3 (R-CL514-1) bars every strategy figure: *"nothing here reads
    `data/tester/strategy_metrics.json`"*.
  - `adaptive_apex/reporting/l_emitter.py` renders the paper book with no weekly
    headline.
  - `--check headline` and `--check weekly` find no reporter of the trading outcome.
- **Measured: the paper book** (`data/tester/t1_state.jsonl`, newest step 2026-11-15).
  - The book holds **49 strategies, 35 of them holds** (`HOLD-`/`BH-` prefix). The
    row's figure stands.
  - 40 are held now.
- **A reader trap, found and fixed in the measurement.** A step is re-written by
  every replay: 806 of 954 (strategy, date) steps carry more than one row, and a
  replay writes `trades_this_step` 0. So "the last row per step" **under-counts**:
  it read 5 trades in all against 40 positions held. The trades below take the
  **maximum** per step. They agree exactly with a second reader, which counts
  changes in `held`.

  | ISO week | trades (all) | timing trades | timing legs that traded | legs stepped |
  |---|---|---|---|---|
  | 2026-W41 | 4 | 4 | 4 | 15 |
  | 2026-W42 | 3 | 3 | 3 | 15 |
  | 2026-W43 | 2 | 2 | 2 | 13 |
  | 2026-W44 | 3 | 2 | 2 | 47 |
  | 2026-W45 | 35 | 2 | 2 | 47 (34 hold entries, admitted 2026-10-29) |
  | 2026-W46 | 6 | 6 | 5 | 47 |

  So **the timing book trades about 2 to 6 times a week across 14 timing legs.** The
  row's "six trades in twenty-two days" is restated: it was a narrower reading, and
  W46 alone has six.
- **Measured: creation** (`data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl`).
  - **No pass since 2026-10-29**, and that day's 34 passes were all buy-and-hold.
  - The newest **timing** pass is in 2026-W40.
  - The loop is judging: 648 failures in W46.
  - **Creation's yield of timing strategies has been zero for about six weeks.**
- **Measured: forward evidence**, the paper legs' `bar_equity` run through
  `testing/evidence_sizing.evidence_sizing`, which is the reader `evidence_sizing` is.
  - Of 49 legs, 46 are `UNSIZED_BELOW_FLOOR` and 3 are `NO_EVIDENCE`.
  - Forward bars: median 10, maximum 36. Two legs are past the ruled 30-bar floor
    (`dynamic_envelope.MIN_FORWARD_OBS`).
  - These counts are a **lower bound**. They come from the `bar_equity` field,
    which the rows carry only since a later release. The legs have stepped since
    2026-W36, so their true forward length is longer for the older legs. The
    station 5 reader must take its bars from `forward_exposure.bar_path`, not
    from this field.
  - 2 legs have a rolling lower-95 edge above zero (HOLD-CAH.US-1d, S-BG-7903).
    That figure is reported and gates nothing.
  - **ARCH-06 §43 G6-2 is met by 0. Structurally it must stay 0** until a leg
    reaches `G62_WINDOW_BARS = 1260` forward bars (F178 / CL-704, RULED, addendum
    1198), which is about five years.

  **So "strategies with measured edge", read as §43 defines edge, is a number that
  cannot move before about 2031.** This is the most important fact for the ruling.

---

## 2. What each row's remedy would re-open (break-test items 6 and 7, done early)

| row | settled ruling it touches | existing module it would duplicate |
|---|---|---|
| CL-683 | the tier order as *"a priority, not a block"* (Hussain 2026-11-12, under addendum 1169); station 3's tier definition | `tools/fold_clusters.py` `tier`; the row tags; `tools/register_order.py --freed` |
| CL-684 | **X24 / `config/delegation_interval.yaml`** (ratified 2026-10-06). The file is the operator's and *"a change here is a governance act (ARCH-06 §51's route), never a build"*. Any delegated class is an amendment of it and is **his act**, not engineering's | `delegation_interval.yaml` `earned_authority`; `adaptive_apex/health/governance_interval.py` (`HC.governance.interval`); `alerts/rulings.py` |
| CL-685 | **R-CL514-1 (ii)**: figures on the Telegram channel are *"a separate later build that amends rule 3"*. A count of strategies with an edge reads strategy metrics, so it is that amendment. **§43 G6-2** (CL-704, addendum 1198) defines edge, and a headline must not redefine it | `alerts/activity.py` (its funnel line); `reporting/l_emitter.py`; `testing/evidence_sizing.py` |

---

## 3. Research, graded (scale per `config/delegation_interval.yaml` `research_grades`)

The sources are cited from the literature as known. They were **not re-read in this
session** and none is quoted verbatim. The contributions are paraphrased, and
station 5 re-reads the primaries before any build.

| grade | source | bears on | contributes |
|---|---|---|---|
| A | Little, *A Proof for the Queuing Formula L = λW*, Operations Research 1961 | 683 | throughput of a pipeline is set by its slowest stage; work in progress before that stage only waits |
| B (sells consulting and books) | Goldratt, *The Goal* (1984) and the Theory of Constraints | 683 | name the ONE constraint; capacity spent anywhere else does not raise output. It shaped station 3's "the constraint first" wording; practitioner, self-published method |
| B (sells consulting and books) | Reinertsen, *The Principles of Product Development Flow* (2009) | 683 | measure queues and cost of delay, not activity; a capacity share is only useful against a measured queue at the constraint |
| A (contrary) | Goodhart (1975); Campbell, *Assessing the Impact of Planned Social Change* (1979) | 683, 685 | a measure made a target degrades. A "trading share" counted by tags would be met by re-tagging; a headline counted in trades would be met by trading more often |
| A | Kerr, *On the Folly of Rewarding A, While Hoping for B*, AMJ 1975 (already in R-GOV) | 683, 684 | the classifier cannot be the agent being budgeted: whoever tags a cluster "trading" must not be the session whose capacity the tag protects |
| A | Aghion & Tirole 1997; Dessein 2002; Alonso & Matouschek 2008 (already in R-GOV) | 684 | delegate what the principal would rubber-stamp; the interval is defined on the act; it widens as the agent's bias shrinks relative to its information |
| A (contrary) | Parasuraman & Manzey, *Complacency and Bias in Human Use of Automation*, Human Factors 2010 | 684 | a high acceptance rate is ALSO what automation complacency looks like. 95% acceptance does not prove that engineering's bias is small; it may show the review has thinned. This is why the overturn record alone cannot graduate a class |
| A | Parasuraman, Sheridan & Wickens, *A Model for Types and Levels of Human Interaction with Automation*, IEEE SMC-A 2000 | 684 | automation level is set PER FUNCTION, not once for the agent; a middle level, "acts and informs after", fits a class with a good record and reversible acts |
| A | Bailey & López de Prado, *The Sharpe Ratio Efficient Frontier*, J. Risk 2012 (MinTRL) | 685 | the track record needed to confirm a Sharpe at 95% is years for realistic Sharpes. It is the same reason G6-2's window is 1,260 bars, and why an edge headline on forward data reads 0 for a long time |
| A | Harvey, Liu & Zhu, *... and the Cross-Section of Expected Returns*, RFS 2016 | 685 | a backtest pass under many trials is not measured edge; counting creation passes as "edge" would overstate it |
| B (sells consulting) | Kaplan & Norton, *The Balanced Scorecard* (1992) | 685 | pair a LAGGING outcome measure with LEADING drivers, so a slow outcome is not read as no progress |

**Reconciliation.**
- **The code** runs a tier and a wave order and no constraint. It has a ratified
  delegation interval whose graduation route was never used, and a paper book that
  trades about 4 times a week.
- **The vault and the ledger** carry the intent. Trading-first was taken and the
  delegated classes were asked for. CL-577 shows him declining to decide routine
  method.
- **The research** says to name the one constraint, to delegate per function, to
  pair a lagging measure with leading ones, and to beware Goodhart and complacency.
- **Where they disagree, and why:**
  1. CL-684's premise. It is a **stale reading**: the classes were written on
     2026-10-06 and nobody used the graduation route.
  2. The row's "measured edge". This is an **assumption the estate's own ruling
     has overturned**: G6-2's window makes the forward count structurally zero.

---

## 4. Station 2 and 3: cluster and rank

- **Cluster.** The three rows share one premise, Hussain's 2026-11-12 direction,
  but they have three different owner modules:
  - CL-683: `dispatcher.py` and `fold_clusters.py`;
  - CL-684: `config/delegation_interval.yaml` (his file);
  - CL-685: `alerts/activity.py`.

  Station 2's rule ("two owner modules are two clusters") would split them. They
  stay as one research cluster only because they share one ruling premise. **Each
  builds alone once ruled.**
- **Rank.**
  - **CL-685 first.** It is the measurement the other two need: you cannot budget
    toward a constraint you cannot see move. It is tier 2 (no health check sees
    the outcome).
  - **Then CL-683.** It needs CL-685's stage figures to name the constraint.
  - **CL-684 last.** It is his amendment of his own file.

  **On today's figures the constraint is creation**: zero timing passes in about
  six weeks. The second constraint is the forward window, which no build shortens.

---

## 5. The three rulings, prepared (for amos-assistant to put to Hussain)

Each states its default and its basis. **None is resolved here (S10).**

**R-CL685-1: the weekly headline's definition and cadence.**
- Recommended: a FIVE-NUMBER LADDER, one per pipeline stage, every Monday for the
  ISO week just ended. Each number is a COUNT read through an existing reader:
  1. timing strategies created (creation passes, non-hold);
  2. timing legs in paper, and how many traded that week;
  3. paper trades that week, timing and hold apart;
  4. legs past the 30-bar forward floor, and of those, how many have a rolling
     lower-95 edge above zero, **labelled "not G6-2"**;
  5. **G6-2 met: 0 of N, window 1,260 bars**, carried every week.
- Basis:
  - Kaplan & Norton (B): leading figures beside the lagging one.
  - Bailey & López de Prado (A), and the ruled G6-2 window: the lagging number
    alone cannot move for years.
  - Monday and the ISO week are **chosen a priori**, to align with `iso_week`.
- Today's values: 0; 14 and 5; 6 timing + 0 hold; 2 past the floor (of 49 legs,
  maximum 36 bars, a lower bound), 2 with rolling lower-95 above zero; G6-2 0 of 49.
- Alternative: his original two numbers only, "strategies with measured edge" and
  "trades in paper". The first reads 0 until about 2031.
- **What it touches:** item 4 reads a strategy metric, so it is the R-CL514-1 (ii)
  amendment of content rule 3, and that is his to give with this ruling. Sending it
  is an existing channel, not a new external send.

**R-CL683-1: the basis for "blocking trading", and the capacity share.**
- Recommended basis: **a cluster blocks trading when its rows' owner modules sit on
  the stage that is today's CONSTRAINT.** The constraint is the earliest stage of
  the R-CL685-1 ladder whose own weekly count is zero or falling, read from that
  weekly record and never from a session's tag.
- Also recommended: the dispatcher reads that stage and a **pipeline class per
  cluster, derived from the owner-module paths** in the cluster's mechanism,
  **not chosen by the builder** (Kerr).
- Share: the assistant's 2026-11-12 advice was "most". The measured share is about
  48% by tag. Recommended: a **floor of 60% of hands** to trading-pipeline clusters,
  with constraint clusters handed first. This is **chosen a priori, grade E**: it
  is the smallest round majority above today's measured 48%. Re-read after four
  weekly headlines.
- Contrary (Goodhart): a share is gamed by classification. The derived class and
  the constraint read are the guard.

**R-CL684-1: the delegated decision classes.** This is an amendment of
`config/delegation_interval.yaml`, his file under §51's route.
- Recommended: run the file's OWN earned-authority route **per function**
  (Parasuraman-Sheridan-Wickens), not widen the HALT list's wording. Graduate to
  "act and inform after" only those sub-classes where:
  - (i) ~~he has ruled at least 20 times (the file's own rate-activation count for
    a class);~~ *(struck 2026-11-16, see the dated note at the end: the bar is 30)*
  - (ii) none was overturned or redirected;
  - (iii) the act is reversible inside the repo.
- On today's register, (i) and (ii) hold for **none** of the HALT classes taken
  whole (class 7 has 5 of 19 not bare). Candidates to MEASURE first are the rows
  in no HALT class: 36 ruled, 26 bare plus about 8 more read as accepts, and 2
  redirects (CL-74, CL-575).
- Complacency guard (Parasuraman & Manzey, A): a graduated class keeps a **random
  1-in-5 audit** in his sitting. The rate is **chosen a priori, E**. The first
  overturn returns the class, as the file already says.
- Also put to him: **CL-577's own words** (*"i shouldnt be deciding these things"*)
  as the instance the class "research method and gate design" was asked for.

---

## 6. Station 3 stops here (ruling-blocked)

- Not done, by design: the break-test MC (station 6), the plants, and any code.
- Ready for station 5 once ruled:
  - CL-685 extends `alerts/activity.py`, reading the measurement above. Its
    trades reader must take the max per step, or `held` flips, never the last row.
  - CL-683 adds a pipeline class derived from paths in `tools/fold_clusters.py`,
    and a constraint read in `dispatcher.pick_next`.
  - CL-684 is his edit of his file, then a reader in `alerts/rulings.py`.
- One finding is for the record now, not for a ruling. **Any reader of
  `t1_state.jsonl` trades that takes the last row per step under-counts by about
  13x.** It read 5 trades in all, against 66 by both other readers.
  - `l_emitter._paper_book` takes the last row per **strategy**, which is right
    for positions.
  - Whether any live reader counts trades that way is **not yet searched**. Station
    1 of the build owes that search (S4).

---

*Dated note, 2026-11-16 (session A5; R-CL684-1 RULED by Hussain, "yes", ledger note under addendum 1250, 393c3618; vault cell f00b903e; relayed by amos-assistant):* **the ruled count bar is 30 decisions, not the 20 drafted in section 5.** The 20 was this note's error. It came from the rate-activation clause of the alternative `config/delegation_interval.yaml` REJECTED (`overturn.rejected_alternative`, ">= 20 decisions"). The file's own governing text is `overturn.on_resolution.recorded_as`: skill *"reads UNMEASURED below 30 decisions"*. At 20, a class could graduate while its own record still read UNMEASURED.

What the R4 routing would have caught: step 3, the provenance and ITS SCOPE. The figure was taken from a clause that does not govern.

Everything else in R-CL684-1 stands as drafted:
- graduation per function;
- none overturned or redirected;
- reversible inside the repo;
- the shadow precondition;
- a random 1-in-5 audit;
- the first overturn returns the class;
- money, venue, compliance and external sends never graduate.

**Section 1's finding is unchanged, and the higher bar strengthens it:** with no class at 30 or more rulings and no overturn, nothing graduates on today's record. Build order unchanged: CL-685, CL-683, then CL-684.
