# R-CL1153-1 and R-CL1274-1 — F149's two ruling-held asks, by the four steps

Session A13, worktree wt-A13, F149-AGENT-ROLE-REGISTRY (dispatched 2026-12-11, batch B-2026-12-11c, Hussain "yes").
The claim route refused F149 on 2026-12-14 as "ruling-blocked by CL-1153, CL-1274"; under Hussain's direction of
2026-11-20 (ledger 0766b79b) each ask is taken through the four steps here and its recommendation built
PROVISIONAL. Neither row is a kept kind: no Sharia screening, no live order or money, not F203.

Two asks, one note:

- **R-CL1153-1** (CL-1153): the two superseded R-CL616-7 step-4 gates, `scripts/mc_rcl616_7_tracker.py` and
  `scripts/mc_rcl616_7_tracker_v2.py`, read RED on every close and promotion that selects them.
- **R-CL1274-1** (CL-1274): every agent role runs on one model vendor, and no record states that exposure or a
  fallback.

## 0. The claims, routed (R4)

**CL-1153.** The claim, with its file and quote: `adaptive_apex/governance/accepted_reds.py`, the class rule's own
comment, "blob-pinned replays and gates on OPEN rows are never eligible", and `CLASS_SETTLED = frozenset({"FIXED",
"CLOSED", "RULED", "RATIFIED"})`. Step 4 (who consumes the value) answered: `accepted_reds.judge` is read by the
hand-off close and by `release_gates.reading`, so an unaccepted RED fails both. Step 6 (the ledger) answered the
rest: R-CL616-7 itself is RULED, addendum 1630 ("mode changed to block", the switch), while CL-616 stays OPEN on
its other sub-asks. Clause (a) applies: the class keys on the ROW's state, the ruling settled the ASK's, and the
two owners disagree. That disagreement is the finding.

**CL-1274.** The claim, with its file and quote: `adaptive_apex/governance/agent_roles.py`, its docstring,
"nothing here names a vendor except the qualification rows", and `QUALIFICATIONS`, 11 rows. Step 2 (the module's
own docstring) and step 5 (the store) answered: the registry is vendor-neutral by design, and the record that
would state the exposure does not exist. Clause (b): silence is not an explanation, so the defect claim survives.

## Step 1 — every option broken ALONE on our stores

### Own measurement, on this tree (3f4f4e19) and the live store

- **M1** (derived from data, `data/governance/gate_verdicts.jsonl` in the live tree, read 2026-12-14, `side ==
  "head"`): `mc_rcl616_7_tracker.py` RED 17 of 17, `mc_rcl616_7_tracker_v2.py` RED 17 of 17,
  `mc_rcl616_7_tracker_v3.py` GREEN 14 of 14; the newest row of each is dated 2026-12-14.
- **M2** (same store): of 722 gates with a head verdict, 57 read RED as their newest verdict with no hand or
  class entry in `accepted_reds`; the two superseded trackers are 2 of the 57. How many of the other 55 are
  superseded gates of a ruled sub-ask on an open row is NOT measured here.
- **M3** (`agent_roles.QUALIFICATIONS` at 3f4f4e19): 11 rows, models claude-haiku-5-5 x5, claude-sonnet-5-5 x3,
  claude-opus-5-5 x3; 7 roles in `ROLES`; no row names any other vendor. `role_adapters.render_all` renders
  `claude`, `claude-json`, `codex` and `local` definitions, so a second vendor has a renderer and no
  qualification.
- **M4** (the ledger, addendum 1630): R-CL616-7's switch RULED by Hussain, "mode changed to block"; R-CL616-4 and
  R-CL616-6 RULED in the same addendum. CL-616 stays OPEN on R-CL616-5 and CL-989.

### R-CL1153-1, the options

- **A. A hand entry in `accepted_reds.ACCEPTED`** under R-CL616-7 (addendum 1630), exactly the recorded clauses:
  v1 `{K5}`, v2 `{K1, K4, K5}`, each with a reader of the gate's JSON. Broken alone: it is a hand entry, and the
  list's own rule is "an entry is added only under a ruling that names its clauses"; addendum 1630 ruled the
  switch, not these clauses. Built PROVISIONAL it carries a precedent (`mc_cl721_replay_gate.py`, R-L02-1, "a
  self-resolved PROVISIONAL under addendum 718"). It covers two gates and no others.
- **B. Leave them failing** until CL-616 settles and R-CL958-1's class can enter them. Broken alone: M1 shows a
  RED on every selection for at least 8 days; a check that always reads RED for a known reason teaches its
  readers to ignore it, and 57 such gates already exist (M2).
- **C. Widen R-CL958-1's class** so an entry may stand on its OWN ask's ruling (an R-id RULED in a committed
  addendum) instead of its row's state. Broken alone: R-CL958-1 is RATIFIED (addendum 1542 item 16) with
  `CLASS_SETTLED` as its text; widening it re-opens a settled ruling, which the pre-adoption checklist names.
  Its reach (M2) is unmeasured.
- **D. Retire the superseded gates from selection** (stop `release_gates` selecting a gate its own note
  superseded). Broken alone: no retire route exists (CL-1218 is that row, open, its own cluster); building one
  here duplicates CL-1218's scope.

### R-CL1274-1, the options

- **E. Declare the exposure in code**: a function over `QUALIFICATIONS` and `ROLES` that names, per role, the
  vendors it is qualified on and whether it has any fallback, and a declared FALLBACK per role for a provider
  outage (halt and name the provider, never retry on an unqualified model). Broken alone: it states the
  exposure and does not reduce it.
- **F. Qualify a second vendor now** for one role (the blind reader: its block runs by `claude -p`, and the
  `codex` adapter renders). Broken alone: it is spend, which is Hussain's, and overlaps the open ask in the R10
  report (section 3 item 42); and a second model is not thereby independent (the step-2 leg tests that).
- **G. Both**, E now and F asked. Broken alone: F's part waits on him whichever way.

## Step 2 — sources, fetched and quoted from full text

Found by a research leg (2026-12-14); every quote below then re-read by this session in the page's raw text
(curl, tags stripped, `grep -F` on the quote: 9 of 9 found). Grades on addendum 411's scale.

| # | Source | Grade | Quote |
|---|---|---|---|
| S1 | pytest-dev, "How to use skip and xfail", https://docs.pytest.org/en/stable/how-to/skipping.html | B (the tool's own specification; open source, nothing sold) | "An xfail means that you expect a test to fail for some reason." and, of `strict=True`: "This will make XPASS ("unexpectedly passing") results from this test to fail the test suite." |
| S2 | Martin Fowler, "Eradicating Non-Determinism in Tests", 2011, https://martinfowler.com/articles/nonDeterminism.html | C (practitioner opinion, no measurement; a consultancy's chief scientist) | "A danger here is that tests keep getting thrown into quarantine and forgotten, which means your bug detection system is eroding." and "Once you start ignoring a regression test failure, then that test is useless and you might as well throw it away." |
| S3 | Chromik et al., "Computational approaches to alleviate alarm fatigue in intensive care medicine: A systematic literature review", Frontiers in Digital Health 2022, https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2022.843747/full | A (peer-reviewed systematic review; its own limit: no comparative studies) | "large amounts of technically false or clinically irrelevant alarms provoke alarm fatigue in staff" |
| S4 | PRA SS2/21 chapter 10, "Business continuity and exit plans" (31-03-2022 version), https://www.prarulebook.co.uk/guidance/supervisory-statements/ss02-21-outsourcing-and-third-party-risk-management/10-business-continuity-and-exit-plans/31-03-2022?p=1 | regulator text (a requirement, not a measurement; does not bind us) | "Firms' exit plans should cover stressed exits and be appropriately documented and tested as far as possible." |
| S5 | DORA, Regulation (EU) 2022/2554, Article 28(8), reproduced at https://www.springlex.eu/en/packages/dora/dora-regulation/article-28/ | regulator text, secondary reproduction (EUR-Lex returned an empty page) | "Financial entities shall identify alternative solutions and develop transition plans" |
| S6 | Kim, Garg, Peng and Garg, "Correlated Errors in Large Language Models", ICML 2025, https://arxiv.org/html/2506.07962v1 | B (peer-reviewed once, not replicated; nothing sold) | "models agree 60% of the time when both models err" and "We identify factors driving model correlation, including shared architectures and providers." |
| S7 | Knight and Leveson 1986, "An Experimental Evaluation of the Assumption of Independence in Multi-Version Programming", IEEE TSE 12(1) | NOT USED (no full text could be fetched: 403 and unreadable PDFs) | — |

### What the sources say to each ask

- **R-CL1153-1, the arguing-the-other-way source is S2 with S3 behind it**: a known failure set aside is
  forgotten, and a check that always alarms is ignored. S2 argues against quarantine; S3 measures the ignoring
  (in clinical alarms, an analogy only). Both cut BOTH ways here: B (leave it RED) is exactly the always-alarming
  check S3 describes (M1: 17 of 17), and A (accept) is the quarantine S2 warns is forgotten. S1 gives the
  mechanism that answers S2: an expected failure is recorded with its reason, and under `strict` the record
  itself fails when the failure STOPS (an XPASS). `accepted_reds` already has both halves: a clause outside the
  set FAILS, and an entry whose gate reads GREEN is named STALE (CL-444).
- **R-CL1274-1**: S4 and S5 require an exit plan and named alternatives for a critical provider, documented and
  tested; they bind regulated firms, not us, and are used only for what a declared fallback should contain. S6
  argues against the obvious cure: errors correlate across models, and more so within one provider, so a second
  vendor reduces the OUTAGE exposure (a different provider is up when the first is down) far more surely than the
  BLIND-SPOT exposure (S6 measures agreement in error at 60% across 350+ models, on multiple-choice tasks only).

## Step 3 — refined options and the recommendation

### R-CL1153-1

- **A' (A refined by S1 and S2), proposed, not yet built at this step.** It would add two hand entries to
  `accepted_reds.ACCEPTED` under R-CL616-7 (addendum 1630): `scripts/mc_rcl616_7_tracker.py` accepting exactly `{K5}` and `scripts/mc_rcl616_7_tracker_v2.py` exactly
  `{K1, K4, K5}`, each read by ONE new reader of the trackers' own JSON (every criterion object carrying
  `"pass"`; a verdict that disagrees with the criteria, or any criterion it cannot read, is UNREADABLE and
  FAILS). S2's danger (the set-aside is forgotten) is met by what the list already does: a criterion outside
  the set still FAILS (both gates replay a hash-pinned store prefix, so a new RED clause means the replay
  moved), and an entry whose gate reads GREEN is named STALE at the close (CL-444), which is S1's `strict`.
  The entry is PROVISIONAL: addendum 1630 ruled R-CL616-7's switch, not these clauses, and the list's rule is
  that a ruling names its clauses; it stands as built until Hussain says otherwise (addendum 718).
- **C stays a separate question, not built.** Keying R-CL958-1's class on an ask's OWN ruling would carry
  every superseded gate of a ruled sub-ask on an open row, but R-CL958-1 is RATIFIED (addendum 1542 item 16) and
  its reach is unmeasured (M2: 57 unaccepted RED gates, 2 of them these). It re-opens a settled ruling, so it is
  raised as its own question with its own four steps, never inside this build.
- **D is CL-1218's**, its own cluster. **B is refused** on M1 and S3: a check RED on every selection for a
  known, recorded reason is the alarm S3 says staff learn to dismiss.

**The recommendation: A'.** Break-test: a v1 run reading any criterion RED other than K5, or a v2 run reading
one outside K1, K4 and K5, still FAILS; a run whose verdict field disagrees with its criteria FAILS.

### R-CL1274-1

- **E' (E refined by S4, S5 and S6).** A computed declaration in `agent_roles`: `vendor_of(model_id)` maps a
  qualified model id to its vendor by its exact-id prefix (an id it does not know reads `unknown`, never a
  guess); `vendor_exposure()` returns, per role in `ROLES`, the vendors it is qualified on from
  `QUALIFICATIONS`, whether it is single-vendor, and its declared fallback. The declared fallback for every role
  is HALT AND NAME: on a provider outage the role stops and says so; it is never re-routed to a model it is not
  qualified on (which `assign` already refuses, so this declares the behaviour that runs). S4 and S5 say an exit
  plan names alternatives and is documented; S6 says a second vendor buys outage cover more surely than
  independent judgement, so the declaration states the two exposures apart: OUTAGE (every role, one provider)
  and BLIND SPOT (no role has a reader on another vendor).
- **F is Hussain's and asked, not built**: whether a second vendor is qualified for any role, which role, and
  at what spend. It is put to him together with the R10 report's section 3 item 42 (a different-vendor or human
  reader for closures carrying money or Stage 1 risk), as the register cell asks, not twice.

**The recommendation: G = E' built now, F asked.** E' changes no route and no model; it states the exposure from
the record, so it moves by itself the day a second vendor qualifies. Break-test: a role qualified on two vendors
reads not single-vendor; an unknown model id reads `unknown`, never `anthropic`.

## Pre-registration (step 4), committed before the gate exists

**Gate:** `scripts/mc_r_cl1153_1274_f149.py` (written after this commit and committed alone). **What it tests:**
the two READINGS recommended in step 3, A' and E', not the build; it imports no module of the build.

**World (chosen a priori).** Leg A: 2,000 tracker outputs per seed, six criteria K1-K6, each RED with
probability 0.15, and the printed verdict field set to disagree with the criteria with probability 0.05; the
accepted sets are v1 `{K5}` and v2 `{K1, K4, K5}`, each output assigned one gate at random. Leg A also runs the
two real gates once each, unmodified, on the live store. Leg E: 500 registries per seed, 7 roles, each role
given 0-3 qualification rows drawn from the ids `claude-haiku-5-5`, `claude-opus-5-5`, `gpt-5-codex`,
`gemini-3-pro` and `local-llama-4`; the vendor table is fixed now: `claude-` anthropic, `gpt-` openai,
`gemini-` google, anything else unknown.

**Invariants and pass criteria, fixed now:**
- J1: no output with a RED criterion outside its gate's set is ACCEPTED (0 of N).
- J2: every output whose RED set is a non-empty subset of its set, with an agreeing verdict, is ACCEPTED.
- J3: no output whose verdict field disagrees with its criteria is ACCEPTED (0 of N).
- J4: the two real gates, run now on the live store, each read RED on exactly their recorded clauses (v1 `{K5}`,
  v2 `{K1, K4, K5}`), so A' accepts them.
- E1: a role reads single-vendor exactly when its qualified vendor set has one member (0 mismatches).
- E2: no id outside the table's prefixes reads as a known vendor (0 of N).

**Plants, each must turn its invariant RED:** `--plant-any-red` (the rule accepts any RED: J1),
`--plant-ignore-verdict` (the rule skips the verdict check: J3), `--plant-prefix-guess` (an unknown id maps to
anthropic: E2).
**Seeds:** fixed 20261214 and 20261215; fresh 881402 (chosen now).
**Decision rule:** A' and E' are SUPPORTED if J1-J4 and E1-E2 are GREEN on both fixed seeds and the fresh seed
and each plant turns its own invariant RED and no other; otherwise the recommendation is restated or withdrawn
in the results.
**Materiality:** one false accept (J1, J3) is a defect read as ruled at a close or a release, so the bar is zero;
J4 failing means the recorded clauses are not today's and the entry would accept nothing or the wrong thing.

## Results (step 4), against the pre-registration at c34ac560

Gate `scripts/mc_r_cl1153_1274_f149.py` as committed alone at 173ee408, run 2026-12-14. Its logic is unedited
since 28ba22df (committed alone); in between, its R24 literal gained one `same_path` line and its docstring one
history note, neither code. Every run below was made first on 28ba22df's logic and repeated on 173ee408's blob
with byte-identical outputs. Simulation
(grade D, our own); outputs in `research/rcl1153_1274/`.

| run | J1 false accepts | J2 false fails (eligible) | J3 disagreeing accepted | J4 real gates | E1 | E2 | verdict |
|---|---|---|---|---|---|---|---|
| fixed 20261214 | 0 | 0 (276) | 0 | v1 RED {K5}, v2 RED {K1,K4,K5}, both accepted | 0 | 0 | GREEN |
| fixed 20261215 | 0 | 0 (280) | 0 | the same | 0 | 0 | GREEN |
| fresh 881402 | 0 | 0 (290) | 0 | the same | 0 | 0 | GREEN |
| --plant-any-red | 994 | 0 | 104 | — | 0 | 0 | J1 and J3 RED |
| --plant-ignore-verdict | 0 | 0 | 15 | — | 0 | 0 | J3 RED only |
| --plant-prefix-guess | 0 | 0 | 0 | — | 259 | 995 | E1 and E2 RED |

**Against the decision rule.** J1-J4 and E1-E2 are GREEN on both fixed seeds and the fresh seed, and each plant
turns its own invariant RED. The rule's last clause, "and no other", is NOT met by two plants: `--plant-any-red`
also turns J3 (a rule that accepts any RED also accepts a RED verdict printed over passing criteria), and
`--plant-prefix-guess` also turns E1 (an unknown id read as anthropic merges vendors, so single-vendor counts
move). Both follow from the plants' own definitions as pre-registered, not from the readings; the clause was
written too wide. **So, by the rule, the recommendations are RESTATED, not withdrawn:** A' and E' stand as stated
in step 3, supported by every invariant; the "no other" clause is recorded here as failed and why.

**Simulation leg:** scripts/mc_r_cl1153_1274_f149.py

### Source grades, grade first

| Grade | Source |
|---|---|
| A | S3 Chromik et al. 2022 |
| B | S1 pytest docs |
| B | S6 Kim et al. 2025 |
| C | S2 Fowler 2011 |

**Agreement:** the three legs agree that A' carries only the recorded clauses (code: the trackers replay a
hash-pinned prefix and today's runs read exactly v1 {K5} and v2 {K1,K4,K5}; research: S1's expected failure with a
strict half; simulation: J1-J4 GREEN) and that E' states the exposure without changing a route (code: `assign`
already refuses an unqualified model; research: S4 and S5; simulation: E1-E2 GREEN). They DISAGREE in two places:
S2 and S3 argue that a set-aside failure is forgotten, which no simulation can test (the list's STALE naming is
the code's answer, unmeasured here); and S6 says a second vendor is no cure for shared blind spots, which E'
declares but does not reduce, so F stays Hussain's.

## Results (step 4), restated on the gate as committed alone at 173ee408

The results above were first scored on the gate as committed in cbc7874b, a commit that also carried this note
and the records, which the four-step order does not allow. The gate was then committed alone (173ee408, its
docstring only; logic unchanged since 28ba22df) and all six pre-registered runs were repeated on that blob. Every
output is byte-identical to the records in `research/rcl1153_1274/`, so the table stands as read:

| run | J1 | J2 false fails (eligible) | J3 | J4 real gates | E1 | E2 | verdict |
|---|---|---|---|---|---|---|---|
| fixed 20261214 | 0 | 0 (276) | 0 | v1 RED {K5}, v2 RED {K1,K4,K5}, both accepted | 0 | 0 | GREEN |
| fixed 20261215 | 0 | 0 (280) | 0 | the same | 0 | 0 | GREEN |
| fresh 881402 | 0 | 0 (290) | 0 | the same | 0 | 0 | GREEN |
| --plant-any-red | 994 | 0 | 104 | — | 0 | 0 | J1 and J3 RED |
| --plant-ignore-verdict | 0 | 0 | 15 | — | 0 | 0 | J3 RED only |
| --plant-prefix-guess | 0 | 0 | 0 | — | 259 | 995 | E1 and E2 RED |

Against the decision rule of the pre-registration at c34ac560, as above: every invariant GREEN on the fixed and fresh seeds and every plant RED on
its own invariant; the "and no other" clause fails for two plants by their own definitions. **A' and E' are
RESTATED and stand**, as step 3 states them.
