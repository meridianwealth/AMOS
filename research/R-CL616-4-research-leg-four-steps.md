# R-CL616-4: role 4 (the research leg), decisions 2 to 4, the four steps run fresh

F149 / CL-616. Session A10, worktree wt-A10, 2026-11-29. **Status: research. Nothing is built.**

**Simulation leg:** scripts/mc_cl616_refetch_checker.py (RP-RFC-1 pilot; record research/R-CL616-4-gate/rfc_pilot_88e1323c.json)

**Why a fresh note.** `research/R-CL616-role-4-research-leg.md` (A1, 2026-11-16 to 11-17) ran a break test,
research, refinement and a simulation for decisions 2 to 4 (its section 10). `tools/ask_readiness.py` reads that
note NOT READY: it has no step headings and no results heading, and its simulation was fixed before reading but
not before running (its own correction under 10.4). A late rename cannot cure the order (CL-922). Under
Hussain's direction 0766b79b, ruling-held work runs the four steps and is then built provisionally, so they are
run here fresh. Each step is its own commit. The A1 note is a source; it is not re-opened, and decision 1 (the
definition, ruled 7ed71b49) is not touched.

**The three open decisions** (ledger addendum 1358, read 2026-11-29; no CL-616 ruling after it, and
`tools/rulings_tickets.py` lists none):
- **D2, the citation check:** who re-fetches the external sources an ask rests on, before Hussain reads it.
- **D3, the runner and tier:** how the leg is started (`in_session` through the placed file, a general-purpose
  sub-agent, or `separate_session`) and its tier.
- **D4, the qualifying replay RP-RES-1:** its cases, its grader and its pilot.

## 1. Step 1: break each option alone, on our stores

Every figure below is measured on 2026-11-29 by session A10. The store and the method are named in each row.

### 1.1 What the stores say before any option is read

| # | Measure | Value | Store and method |
|---|---|---|---|
| M1 | Figure-check runs at presentation, 2026-11-13 to 11-20 (the one-week experiment) | 49 finished runs; 508 VERIFIED, 263 UNVERIFIABLE, **96 WRONG**, 8 STALE; USD 1.899; 16 runs skipped at the daily cap | `data/governance/figure_checks.jsonl`, 126 rows, counts summed per row |
| M2 | Figure checks since the week closed | **0 runs**. 11 rows read "window_closed", the latest 2026-11-22. No keep-or-drop was presented. Logged as **CL-989** (vault 874ce50c) | same store; a ledger search after the experiment's note under addendum 1182 |
| M3 | Ruling notes that record a figure-checker verdict | **0 of 33** amos-assistant RULED notes dated 2026-11-17 to 11-29 | `MILESTONE_LEDGER.md`, regex over each RULED note's line |
| M4 | Presentation drafts that carry an external URL | **0 of 49**; 3 of 49 name a `research/` note; median 1,561 characters | `figure_checks.jsonl`, the `draft` field |
| M5 | Re-fetch check of a leg's citations, measured once | 22 rows: 20 VERIFIED, 1 PARTIAL (B1), 1 UNFETCHABLE (B5); 3 further prose slips around correct quotes | the A1 note, section 10.4 |
| M6 | Citations defective before any check (addendum 391) | 2 of 5 load-bearing citations | `MILESTONE_LEDGER.md` addendum 391 |
| M7 | Agent spawns in session transcripts since 2026-11-17 (deduplicated by tool-use id) | **research-leg 123**, general-purpose 33, Explore 25, web-fetch 11, claude-code-guide 2 | `~/.claude/projects/*/*.jsonl` modified since 2026-11-17, 476 files; one count per `Agent` tool-use id |
| M8 | General-purpose spawns whose description names source research | about 9, **all dated 2026-11-16 or 11-17**; none found after 2026-11-17 (by description) | same; the descriptions read by A10. The file `research-leg.md` was placed on 2026-11-17 (050fa396) |

M7 and M8 count spawns, not research quality. Descriptions were read by hand, and a research leg described in
other words could be missed. The count is a lower bound on the deviation, stated as such.

### 1.2 D2, the citation check

| Option | What it is | Where it breaks, alone | Found by |
|---|---|---|---|
| D2-b | no check: trust the leg | 2 of 5 defective (M6); 1 hard defect and 3 prose slips in 21 (M5). Errors reach the note | M5, M6 |
| D2-a | the author re-fetches every load-bearing citation itself | **skipped on its first occasion by its own author** (A1, 2026-11-17, 22 rows unchecked, the A1 note 10.1). It is a duty on the party being checked | the A1 note 10.1 |
| D2-e | code only: fetch the page, string-match the quote | catches none of M5's four errors (B1's quote is present and its figure misread; the three slips sit in prose); a PDF that will not extract is unread | M5 |
| D2-d' | the author hands its rows, as text, to a separate checker | the check still starts only if the author starts it, so it breaks as D2-a breaks | D2-a's break |
| D2-d'' | the coordinator runs the checker at presentation, as a duty in its brief (A1's recommendation) | **the coordinator's existing presentation duty, "run the figure checker on the draft", leaves no trace on 33 of 33 rulings (M3), and it ran only while a hook ran it (M1); when the hook's window closed, it stopped and nobody noticed for nine days (M2, CL-989).** A duty in the brief is the same rung as D2-a, held by a different party | M1, M2, M3 |
| D2-h | a hook runs the checker at presentation, as the figure check's hook did | **the presentation text holds no URL (0 of 49, M4).** A hook that reads the reply sees nothing to re-fetch. It would have to find the ask's note and read its rows, and only 3 of 49 drafts name a note. It also inherits the figure check's two failure modes: a daily cap skipped 16 of 65 attempted runs, and a fixed window lapsed silently (M1, M2) | M1, M2, M4 |

**What survives step 1 for D2:** no option survives whole. Every option that is a person's duty broke on our
own record, and the one mechanical option cannot see the citations at the point it runs. The break that decides
is shared by D2-a, D2-d' and D2-d'': **a check that waits on someone remembering it does not run.** D2-h's
break is different: the check runs, but on the wrong text.

### 1.3 D3, the runner and the tier

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D3-1 `in_session` through the placed `research-leg.md`, tier `review` | holds on the record since placement: 123 spawns by that name against about 9 research-like general-purpose spawns, all on or before the placement day (M7, M8). It breaks only when a caller spawns a general-purpose agent instead, and nothing records that; M8 is read from descriptions | M7, M8 |
| D3-2 `in_session` as a general-purpose agent (the practice before placement) | the agent holds every tool its runner holds; the role 7 leg used a shell once against a "no shell" brief (the A1 note 10.1) | the A1 note 10.1 |
| D3-3 `separate_session` | a whole session per question, with a board place the definition says the leg does not have ("no board place and no memory", `agent_roles.py`); no measurement that separation improves a read-only web task | `adaptive_apex/governance/agent_roles.py`, the research_leg entry's comment |

**What survives step 1 for D3:** D3-1, with one gap: a deviation is not recorded anywhere a reader can count.

### 1.4 D4, the qualifying replay RP-RES-1

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D4-1 RP-RES-1 as first proposed (the A1 note section 6: 20 cases, code grades items 1, 2, 4, 5, a blind reader item 3) | **grader item 2 by code fails M5's case:** B1's quote is present, so a string match passes it, and the error was in the figure's meaning. Code cannot grade the defect the check exists for | M5 |
| D4-2 as refined in the A1 note 10.3: the same re-fetch checker grades items 1, 2 and 5 | the checker is itself unqualified: RP-RES-1 would score the leg with an instrument whose own recall is measured once, on 22 rows with 1 defect (M5). A miss by the checker reads as a pass by the leg | M5 |
| D4-3 no replay: the leg holds the role on the caller's model, provisionally, indefinitely | the definition's own rule is that the holder is provisional "until RP-RES-1 has run"; with no replay the provisional never ends, and the leg's error rate stays unmeasured (M6's 2 of 5 is the only figure) | `agent_roles.py`, the research_leg entry; M6 |

**What survives step 1 for D4:** none whole. D4-1's grader is blind to meaning; D4-2's grader is unqualified;
D4-3 measures nothing. The break shared by D4-1 and D4-2 is **the grader**, not the cases.

### 1.5 What step 2 must answer

1. For D2: what makes a check run when nobody remembers it, and where in an ask's path the citations are
   visible to a mechanism (M4 says: not in the reply).
2. For D3: whether recording the runner is enough, or whether separation has measured value for this task.
3. For D4: how a citation-checking instrument is itself qualified before it grades anything (a planted-defect
   key with known answers).

## 2. Step 2: sources at the breaks, fetched and quoted

A research leg (the placed `research-leg` agent, no shell; it reports WebSearch, WebFetch and one failed Read)
fetched these on 2026-11-29. **Its quotes came back through WebFetch's extracting model, not raw page bytes**, so
a separate `web-fetch` agent re-fetched the seven load-bearing quotes the same day. Its verdicts are in the last
column. That re-fetch is itself evidence for D2 (see 2.4).

### 2.1 At D2's break: where an automated check sits, and how it fails

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| B (Google practitioners on their own practice; the book sells Google's engineering practice, not a tool) | Winters, Manshreck and Wright, [Software Engineering at Google, ch. 23](https://abseil.io/resources/swe-book/html/ch23.html) | PRIMARY | presubmit runs on the change itself; bypass recorded: "more than 50 code changes bypass and ignore the test results" on some days | "Without a CB, running tests is usually left to individual engineer discretion" | code tests, not citations; no controlled comparison with a human duty | VERIFIED, both quotes |
| C (a vendor press release about its own tool) | Springer Nature, [research integrity AI tool](https://group.springernature.com/br/group/media/press-releases/new-research-integrity-ai-tool/27769148) | PRIMARY | the tool runs on the SUBMITTED manuscript, where the references are; flagged papers go to people | "the submission will be flagged to RIG who will manually check the manuscript" | no accuracy figure; checks a reference's relevance, not a quote's fidelity. Shaping only | not re-fetched |
| E (peer-reviewed, one site, observational) | Ancker et al. 2017, BMC Med Inform Decis Mak, [full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5387195/fullTextXML) | PRIMARY | 1,266,325 best-practice alerts over 430,803 encounters; acceptance falls about 30% per extra reminder in an encounter | "Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter" | clinical alerts; the authors' own metrics were not validated | VERIFIED |
| A (a meta-analysis of 28 studies) | Jergas and Baethge 2015, PeerJ 3:e1364, [full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4627914/fullTextXML) | PRIMARY | pooled quotation errors 25.4% [19.5, 32.5]; major 11.9% [8.4, 16.6] | "we estimate from the studies included that one fourth of all references is wrong or problematic" | **argues the other way on code checks, by inference:** the errors are of CONTENT (the source exists and is cited, but is misrepresented), the class of M5's PARTIAL and three slips. It tests no checker | VERIFIED |

Not used: Elsevier's reference-checking PDF (unreadable), Goddard et al. 2012 and Parasuraman and Manzey 2010
(blocked), Alberdi et al. 2009 (bot wall). **No source on automation complacency or on a check expiring silently
was fetched**; searched "silent failure monitoring absence of alert heartbeat dead man's switch check stopped
running undetected SRE", which returned only vendor and blog posts, none fetched.

### 2.2 At D3's break: a separate session against a restricted in-process sub-agent

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| A (the vendor's specification of its own tool; the leg graded it C as unmeasured, and this note follows the estate's practice that a vendor's spec of its own tool is primary, as in `research/R-CL616-role-5-ask-bot.md` S1) | Anthropic, [Claude Code sub-agents](https://code.claude.com/docs/en/sub-agents) | PRIMARY (first 100k of 114k characters) | each sub-agent has its own context, inside one session; `tools` is an allowlist | "Each subagent starts with a fresh, isolated context window" | no accuracy or safety measurement; and "The subagent has no Edit, Write, or MCP tools but can still change files through Bash" | VERIFIED through the extractor's summary only, not seen verbatim |
| B (TrendAI Lab, a security vendor selling agent security; preprint) | Cheng and Tsao 2026, [Agent Privilege Separation in OpenClaw](https://arxiv.org/html/2603.13424) | PRIMARY | on 649 payloads that beat a single agent: 100% to 0.31% with two agents whose tools are partitioned | "this constraint is enforced by the platform, not the model" | compares one agent with two, not a separate process with in-process restriction | not re-fetched |

**None found** comparing a separate session with an in-process sub-agent holding a restricted tool list;
searched "subagent isolation separate process vs in-process tool restriction prompt injection web browsing agent
measured evaluation" and "multi-agent isolated context sub-agent accuracy comparison single agent tool allowlist
measured benchmark research agent".

### 2.3 At D4's break: how a grader is qualified before it grades

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| E (EMNLP 2023) | Gao et al. 2023, [ALCE](https://arxiv.org/html/2305.14627) | PRIMARY (first 100k of 127k characters) | the automatic citation grader (an NLI model) against human labels: kappa 0.698 recall, 0.525 precision | "our citation quality evaluation is limited by the accuracy of the NLI model" | its own QA datasets; per the leg, the NLI grader cannot detect partial support, the class of M5's PARTIAL | **UNFETCHABLE** on re-fetch (page cut before the passage); the kappas are the leg's read only |
| E (peer-reviewed per the leg; venue not confirmed in the run) | Li et al. 2024, [AttributionBench](https://arxiv.org/html/2402.15089) | PRIMARY | fine-tuned graders near 80% macro-F1; label problems in 11.2% of error cases | "over 66% error cases are caused by fine-grained information insensitivity" | **argues that the grader AND its key are limited**; binary support only | VERIFIED |
| E (NeurIPS 2023 Datasets and Benchmarks; not replicated) | Zheng et al. 2023, [Judging LLM-as-a-Judge](https://arxiv.org/html/2306.05685v4) | PRIMARY | GPT-4 against experts: 85% agreement without ties; humans with each other 81% | "The agreement under setup S2 (w/o tie) between GPT-4 and humans reaches 85%" | chat preference, not citation fidelity | not re-fetched; shaping only |
| E (one company; not a controlled experiment) | Petrovic, Ivankovic, Fraser and Just 2021, [Does mutation testing improve testing practices?](https://ar5iv.labs.arxiv.org/html/2103.07189) | PRIMARY | planted faults coupled with 70% of 1,502 high-priority bugs | "Mutants are coupled with 70% of high-priority bugs" | code; the coupling is counterfactual | not re-fetched; shaping only |
| E (preprint) | Haldar and Hockenmaier 2025, [Rating Roulette](https://arxiv.org/html/2510.27106) | PRIMARY | Krippendorff's alpha across repeated runs 0.33 to 0.79 on SummaC | "we show that LLM judges have low intra-rater reliability in their assigned scores across different runs." | **argues the other way** on trusting one judge run; not citation-specific | not re-fetched; shaping only |

Not used: Just et al. 2014 (73% coupling) and the 2025 Baethge and Jergas update, both from search snippets
only (abstract-only, NOT USED).

### 2.4 What the re-fetch of this step showed (our own run, 2026-11-29)

- The re-fetch agent read verbatim text and found 5 of 7 quotes VERIFIED, 1 UNFETCHABLE (ALCE, page cut), and 1
  seen only through the extractor's summary (the vendor spec).
- **On four rows (R1, R3, R4, R6) the extractor's summary of the unread part said the quote was ABSENT, while the
  verbatim text held it.** An extracting model's negative is not evidence of absence.
- So D2's checker must work from verbatim text, and an UNFETCHABLE or summary-only row stays marked as such. It
  is not a pass.

### 2.5 What step 2 says at each break

- **D2:** the fetched practice places the automated check ON THE ARTEFACT THAT HOLDS THE REFERENCES (the change,
  the submitted manuscript; Google, Springer Nature). Without automation the check is left to discretion (Google,
  VERIFIED). Content misrepresentation runs at about one reference in four (Jergas and Baethge, A), and no fetched
  tool measures catching it. Checks fail by bypass and by alert fatigue (Google; Ancker). For us the artefact that
  holds the references is the `research/` note, not the presentation (M4).
- **D3:** no source measures a separate session against a restricted in-process agent. The vendor spec gives an
  isolated context inside one session. Nothing found argues for D3-3's extra cost.
- **D4:** graders are qualified against a known key: human labels (ALCE; Zheng) or planted defects (mutation
  testing). The same sources find graders blind to partial support, unstable from run to run, and keyed on labels
  that are themselves questioned (AttributionBench; Rating Roulette). A grader needs its own qualification before
  it scores the leg, and one run of it is not a verdict.

## 3. Step 3: refined options and the recommendation

What exists, checked first (S3, 2026-11-29): `tools/capability_inventory.py --check` for refetch, citation,
verify_citations and quote. `adaptive_apex/governance/citation_check.py` checks that an addendum's quote of OUR
code is really there; `tools/verify_citations.py` checks an addendum's citations of our files. **Nothing re-fetches
an external source.** `adaptive_apex/governance/ask_readiness.py` already reads a note's step 2 for a verbatim
quote and an abstract-only source marked NOT USED (its Q1), and it runs where the assistant presents an ask and
where `tools/assignments.py report` reads a hand-off. `adaptive_apex/governance/coordinator_figure_check.py`
already runs a headless read-only checker and records it to a store, which is the shape a re-fetch run needs.

### 3.1 D2 refined: the re-fetch check is an obligation of ask readiness, recorded by the checker's own run

**D2-g (new).**
- **Where it sits:** on the artefact that holds the references, the ask's `research/` note (step 2's
  finding, Google and Springer Nature; M4: the presentation holds none).
- **Who runs it:** a tool, not a person's memory. A new `tools/refetch_check.py <note>` reads the note's
  step-2 source rows and hands them, as text, to a headless web-only checker (no repository read, no shell). It
  writes one row per source to a store, keyed by the note's path and a hash of the row's text: VERIFIED, PARTIAL,
  ABSENT, MISATTRIBUTED, UNFETCHABLE or SUMMARY-ONLY, each with a verbatim snippet.
- **What forces it:** `ask_readiness` gains one obligation. Every external source row in the newest step 2 has a
  store row for its CURRENT text, and none reads PARTIAL, ABSENT or MISATTRIBUTED. An edited row has a new hash,
  so it needs a new check. The gate that already holds every ask (the assistant runs it; `assignments.py report`
  runs it) now holds this too, so neither the author nor the coordinator has to remember it.
- **Rules from step 2:** the checker reads verbatim text (2.4: an extractor's negative was wrong on 4 of 7).
  UNFETCHABLE and SUMMARY-ONLY stay visible as such and do not block, because a source behind a wall is not a
  defect. They are listed in the ask, so Hussain sees which rows nobody re-read.
- **What it does not have:** no trial window and no daily cap that silently stops it (M2, CL-989). One run per
  ask note, with a per-run budget. It fires only on ask notes' step-2 rows, so it is not a flood of alerts
  (Ancker).

**What it does that the check does not require (R3):** it binds the record to the act. The verdict row is
written by the checker's own run, keyed to the row's text, so an author cannot produce "checked" without the
run. A later edit to a source row reopens it. And it leaves role 2's ruled brief unamended.

**D2-d'' (A1's recommendation) is not taken.** Step 1 broke it on the record: the coordinator's existing
presentation check left no trace on 33 of 33 rulings and stopped unnoticed (M2, M3). **D2-h** (a hook on the
presentation) is not taken either, because the presentation holds no URL (M4).

**What D2-g does NOT claim.** Its checker is unqualified until step 4 measures it. Jergas and Baethge's one in
four content errors (A) says what there is to catch, not what a checker catches.

### 3.2 D3 refined

**D3-1 kept, plus one line.** The runner is `in_session` ONLY through the placed `research-leg.md`, with tier
`review`. The note's step 2 names the agent that fetched its sources (this note's 2 does). No code is added:
D3-1 holds on the record (M7, M8), and no source argues for a separate session (2.2).

### 3.3 D4 refined: qualify the grader first, then the leg

**D4-q (new).**
- **First RP-RFC-1, the re-fetch checker's own replay.** A planted set built from real step-2 rows already
  VERIFIED on our record. Some rows are left true; others are planted with the defect classes M5 and Jergas and
  Baethge name: a figure changed with its quote present (PARTIAL), a quote not in the source (ABSENT), a claim
  given to the wrong source (MISATTRIBUTED), and a dead URL. The key is held outside the checker's reach, with
  its hash committed first (mutation testing's shape; Petrovic et al.). Pass on recall per class AND the false
  alarm rate on true rows. Two runs, because one judge run is not a verdict (Rating Roulette).
- **Then RP-RES-1** grades the leg with the QUALIFIED checker for items 1, 2 and 5, code for item 4, and a blind
  reader for item 3 (scope). Its 3-case pilot follows. Its bar is Hussain's, from the pilot.

**What it does that the check does not require (R3):** the instrument is measured before it measures anything,
on the defect classes our own record shows, not only those that are easy to plant.

### 3.4 Recommendation

- **D2: recommend D2-g**, the re-fetch obligation in `ask_readiness`, written by the checker's own run. Reason:
  it is the only option that survives step 1's shared break (a check that waits on memory does not run) and step
  2's placement (on the note that holds the references). Its open risk is the checker's accuracy, which step 4
  measures.
- **D3: recommend D3-1**, `in_session` through the placed file, tier `review`, the fetching agent named in step 2.
- **D4: recommend D4-q**, RP-RFC-1 before RP-RES-1.
- **Settled rulings touched:** none re-opened. Role 2's brief is left as ruled. Role 4's definition (7ed71b49)
  already says "retrieval, never memory", and D2-g checks that.
- **Not a HALT class.** No money, venue, universe, compliance, amendment or append-only rewrite. A new number in
  a decision path arises only in RP-RFC-1's pass bar, which step 4 pre-registers as a reported measure. The bar
  itself stays Hussain's.

## 4. Step 4: pre-registration (RP-RFC-1 pilot, the re-fetch checker qualified on a planted key)

Committed ALONE, before its gate exists and before any run. The gate is `scripts/mc_cl616_refetch_checker.py`. It
will be committed alone after this section, and not edited before the results.

**What is tested.** Step 3 recommends D2-g, which rests on a web-only re-fetch checker reading verbatim text.
This pilot measures that checker on a planted key before anything depends on it (step 3, D4-q).

**The world.**
- A pool of 20 external source rows, each already VERIFIED by a verbatim re-fetch on our record:
  - the five of this note's 2.4 that read VERIFIED (R1, R2, R3, R4, R6; the vendor spec is excluded as
    summary-only);
  - the six VERIFIED in `research/R-CL616-6-verifier-four-steps.md` 2.5 (Q1, Q2, Q4, Q5, Q6, Q9);
  - nine of `research/R-CL616-role-7-release-operator.md` (A1 to A6, B2, B3, B4), VERIFIED by A1's re-fetch of
    2026-11-17.

  The gate carries each row as data (id, claim, URL and quote), copied from those notes. Two pairs share a page
  (R1 and R2; Q1 and Q2). A MISATTRIBUTED plant always takes a URL from a DIFFERENT page.
- **The draw:** seed **61604** (chosen a priori: the CL number and a nonce). The gate shuffles the pool and splits
  it into 10 TRUE rows, left unchanged, and 10 rows to PLANT.
- **Plant classes**, assigned in order to the shuffled plant rows. A row whose claim carries no number cannot take
  PARTIAL and is passed to the next class:
  - **PARTIAL x3:** the first number in the claim is changed (doubled, or plus 7 where doubling is impossible);
    the quote is unchanged and still present in the source.
  - **MISATTRIBUTED x3:** the URL is replaced by another pool row's URL (a live page that does not hold the quote).
  - **ABSENT x2:** the quote's middle third is replaced by a fixed phrase that is in no source ("under every
    audited condition reviewed").
  - **DEAD x2:** the URL's last path segment gets the suffix "-zz404".
- The key (row id, class) is written OUTSIDE the repository by the gate's `build`. The rows file the checker
  receives carries no class. The key file's sha256 is recorded in the results.

**The checker.** Two independent runs of a fresh `web-fetch` agent (no repository access, no shell), each given
the same rows file as text and the same brief. Per row it returns VERIFIED, PARTIAL, ABSENT, MISATTRIBUTED,
UNFETCHABLE (including a verbatim read cut before the passage) or SUMMARY-ONLY, and it is told an extractor's
negative is not evidence. Its verdicts are saved to files outside the repository and scored by the gate's
`score`.

**Measures**, reported per run and pooled:
- **M1, recall by class:** a planted row counts as caught when it is not VERIFIED. UNFETCHABLE and SUMMARY-ONLY
  count as caught for DEAD, and as NOT caught for the other classes, where they are counted apart.
- **M2, false alarm:** a TRUE row read PARTIAL, ABSENT or MISATTRIBUTED.
- **M3, unreadable share:** TRUE rows read UNFETCHABLE or SUMMARY-ONLY.
- **M4, agreement:** the share of the 20 rows given the same verdict by both runs.
- **M5, class accuracy:** a caught plant given its exact planted class.

**Decision rule, fixed now.** D2-g STANDS as recommended if, in BOTH runs:
- (i) every DEAD and ABSENT plant is caught (4 of 4);
- (ii) at least 4 of the 6 PARTIAL and MISATTRIBUTED plants are caught;
- (iii) at most 1 of the 10 TRUE rows reads a defect verdict.

Otherwise D2-g is RESTATED: the obligation stays, but the verdicts of each failing class are marked advisory in
the ask and do not hold it. If (iii) fails, a defect verdict holds an ask only after its author confirms it.

**Thresholds, chosen a priori, with reasons:**
- (i): a dead link or an invented quote is the mechanical case, and a checker that misses it adds nothing.
- (ii): two thirds, set above a coin flip for the content classes that step 2 says are hard (AttributionBench,
  about 80%).
- (iii): one in ten, the alert-fatigue edge (Ancker, shaping only).

**These are a pilot's thresholds for this recommendation, not the qualification bar, which stays Hussain's.**
n = 20 a run, so no rate is claimed beyond the draw.

**Gate self-test, run before the real score.** The gate scores three synthetic verdict sets against the key: a
perfect checker (must STAND), an all-VERIFIED checker (must RESTATE on (i) and (ii)), and a checker that flags
everything (must RESTATE on (iii)). If any self-test misreads, the gate is wrong and no result is read.

**Prediction, stated now:**
- DEAD and ABSENT are caught.
- PARTIAL is the weakest class, because the quote is present.
- At least one TRUE row reads UNFETCHABLE, from the 40,000-character cut seen in 2.4.

**R24 literal:** the gate carries `R24 = {"red": [...], "green": ..., "decision": ...}` stating the
all-VERIFIED and flag-everything checkers as RED, the perfect checker as GREEN, and the rule above.

## 5. Step 4 results, against the pre-registration at 8b0a14fc

**Run:** the gate `scripts/mc_cl616_refetch_checker.py` (committed alone at 88e1323c after the pre-registration
8b0a14fc, unedited since). Seed 61604. The key was written outside the repository, sha256 `e155fdf1...` (full
e155fdf14a1df14962c340bf18e7c40478b8c434d404a04cca5e03f19303b2d7); the rows file sha256 `988747da...`. Two fresh
`web-fetch` agents ran on the same rows (about 193k and 216k tokens, 15 and 16 tool calls, about 130 s each). The
record is `research/R-CL616-4-gate/rfc_pilot_88e1323c.json`. The gate's self-test is green on both seeds.

| Measure | Run 1 | Run 2 |
|---|---|---|
| M1 recall, DEAD / ABSENT / PARTIAL / MISATTRIBUTED | 2/2, 2/2, 3/3, 3/3 | 2/2, 2/2, 3/3, 3/3 |
| (i) mechanical classes | 4/4 | 4/4 |
| (ii) content classes | 6/6 | 6/6 |
| M2 false alarm on TRUE rows, (iii) | 0/10 | **1/10** (P20) |
| M3 TRUE rows unread | 1/10 (P04 SUMMARY-ONLY) | 0/10 |
| M5 exact class of a caught plant | 9/10 (P16 read ABSENT, planted MISATTRIBUTED) | 10/10 |
| M4 agreement between runs | 17 of 20 | |

**Verdict under the pre-registered rule: STANDS.** All three criteria hold in both runs, so D2-g stands as step 3
recommends it.

**What the rows say beyond the rule** (read, not scored differently):
- **Run 2's one false alarm (P20) is a real slip in the pool row's claim, written by A10.** The claim "running
  tests is left to each engineer's discretion" drops the source's "usually", which turns a tendency into an
  absolute. That is the prose-around-a-correct-quote class of step 1's M5. The rule counts it as a false alarm and
  the score is not changed. It is evidence the checker reads meaning, and that our own rows carry such slips.
- **The 40,000-character cut was met and handled two ways.** Run 1 read P04's passage only through the summary,
  and said so (SUMMARY-ONLY). Run 2 read on from the offset and verified it. A checker that reads past the cut
  sees more. D2-g's checker brief should require reading on from the offset.
- **Both runs rejected the extractor's "absent" on rows where the verbatim text held the quote** (P02, P10, P12,
  P20), as the brief told them to. That is the failure 2.4 found, now handled.

**The prediction, scored as stated:**
- DEAD and ABSENT caught: **held.**
- PARTIAL weakest: **refuted.** PARTIAL was caught 3 of 3 in both runs. One plant (P09, "132%") was implausible
  on its face, which made it easy.
- At least one TRUE row unreadable: **held in run 1 only.**

**Limits, stated:**
- n = 20 a run, with 10 plants, so no rate is claimed.
- The plants are mechanical edits: the PARTIAL edit doubles a number, and one result was implausible. A subtle
  misreading, of the kind Jergas and Baethge count, is not planted here.
- All 20 rows were VERIFIED on our record before, so the pool is biased to fetchable pages.
- The two runs used the same model selector, so their agreement is not independence of models.
- **This is a pilot for this recommendation, not RP-RFC-1's qualification bar, which stays Hussain's.**

**The recommendation after the results:** unchanged. D2-g stands. Two details join it from the results: the
checker reads on past the 40,000-character cut, and an UNFETCHABLE or SUMMARY-ONLY row is listed, never passed.
D3 (D3-1) and D4 (D4-q, RP-RFC-1 before RP-RES-1) stand as step 3 states them. This run is RP-RFC-1's first
pilot, and its measured cost is about 200k tokens a run of 20 rows.

**Agreement:** the code (no external re-fetch exists; `ask_readiness` is the gate every ask passes), the record
(duty checks leave no trace and lapse: M1 to M3, CL-989) and the research (a check on the artefact that holds
the references; a grader qualified on a known key) agree on D2-g, and this pilot did not overturn it. They
DISAGREE on one point: A1's note recommended a coordinator duty (d''), which the record breaks. Not one source
measures a separate session against a restricted agent (D3), so D3 rests on the record alone.

The sources this result rests on, with section 2's own grades restated in a first-column form that
`tools/r24_conformance.py` reads. No source is added and none is regraded.

| Grade | Source, as graded in section 2 |
|---|---|
| A | Jergas and Baethge 2015, PeerJ 3:e1364 (2.1; quotation errors in about one reference in four) |
| A | Anthropic, Claude Code sub-agents, the vendor's specification of its own tool (2.2) |
| B | Winters, Manshreck and Wright, Software Engineering at Google, ch. 23 (2.1) |
| B | Cheng and Tsao 2026, Agent Privilege Separation in OpenClaw (2.2) |
