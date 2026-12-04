# R-CL616-7: the coordinator Stop hook's report-only week is over: switch it to blocking, or not?

F149-AGENT-ROLE-REGISTRY, row CL-616 (role 2, the coordinator). Session A5, worktree wt-A5, 2026-12-04.

## 1. The question

**The ruling, with its file and quote.** Dated note under ledger addendum 1182, 2026-11-13 (ledger c86eda07):
Hussain was asked *"report-only for one week, then blocking if the week's rate holds? (a) yes; (b) blocking from
the start; (c) not wired"* and answered *"a"*. The note's exit: *"After seven days the week's flags are labelled
and the switch to blocking is presented to him with the measured rate; it is not taken by this ruling."*

**The record.** `adaptive_apex/governance/experiment_exits.py` declares it as `EX-COORD-STOP-REPORT`. It has read
DUE since 2026-11-20 (12 days over at A15's addendum 1526). The coordinator told Hussain on 2026-12-02 that the
switch *"was to come to you. It never did."* (its own reply, row Q142 of the record). The hook has run report-only
since its wiring (`.claude/settings.json` 679fd0bb, 2026-11-13): Stop and UserPromptSubmit entries, each with
`--mode report`. Each mode is set per entry, so the two checks can be switched apart.

**The question.** On the week's measured rate, does the Stop check go to blocking, and does the bare-yes note?

**Four-step: step 1 of 4**

## 2. Step 1: each option broken alone on the stores

**What was measured (derived from data; all read-only, 2026-12-04):**
* **The record:** `data/governance/coordinator_checks.jsonl`, live tree, 177 rows, sha256 a9913363e980515e. 168
  one-question would-block rows and 9 bare-yes would-note rows, 2026-11-13T18:43 to 2026-12-03T13:23.
* **Labels:** two blind general-purpose readers labelled all 177 (shuffled with seed 20261204, no dates, the
  detector not named; `research/rcl616_7/extract_items.py`). They agreed on 164 of 177, Cohen's kappa 0.84. A5
  adjudicated the 13 disagreements. Labels: `research/rcl616_7/labels.json`.
* **Misses:** a third blind reader labelled a seeded sample of 60 of the 509 week turn ends the counter did NOT
  flag whose decision end carries a `?` (`research/rcl616_7/sample_unflagged.py`,
  `research/rcl616_7/unflagged_labels.json`).
* **Denominator:** end_turn replies in the 13 coordinator transcripts the record names.
* **CL-1062, found here and FIXED at bea114e9:** from 2026-11-20 the counter read the turn's own
  `STATE: WAITING-HUSSAIN` line as a second ask. The week is untouched by it; after the week, the fixed counter's
  labelled flags are 29 true of 33 (`research/R-CL1062-state-line-ask.md`).

| Measure | The pilot (A1, 2026-11-12, one reader, not blind) | The ruled week (11-13T18:43 to 11-20T18:44) |
|---|---|---|
| Turn ends | 2,676 in 25 days (107 a day) | 1,142 in 7 days (163 a day) |
| Flags | 121 (4.8 a day) | 101 (14.4 a day) |
| Precision | 63 of 70 labelled (0.90; Wilson 95% 0.81 to 0.95) | **83 of 101 (0.82; Wilson 0.74 to 0.88)** |
| False blocks a day | about 0.4 | **2.6** |
| Misses | 4 of 60 presentations | **12 of 60** sampled unflagged ends with a `?` (Wilson 0.12 to 0.32); 8 if one repeated two-part ask is one |
| Bare-yes notes | 37 in 25 days; about 10 of 14 sampled true | 8 in the week, 4 true; 9 overall, 5 true |

**Does the week's rate hold?** The precision is lower than the pilot's (0.82 against 0.90), but not distinguishably
so at this N (two-proportion z 1.42, two-sided p 0.155). The pilot's point estimate lies above the week's Wilson
upper bound (0.884). The flag rate is three times the pilot's, so false blocks run at 2.6 a day, not 0.4. **The
precision holds within its error; the false-block count does not.** Misses run at roughly 12 in 60, which scales to
about 70 to 100 in the week, against 83 true flags: the counter sees about half the two-ask endings.

**Was any harm recorded in the window?** The ledger after the ruling (line 99790 on) was searched for an ambiguous
"yes" incident (a bare yes read as two answers, bound to the wrong ask): none found. The hook guards against a harm
recorded three times between 2026-10-16 and 2026-11-12 (`coordinator_checks`' docstring) and not since, over the
20 days of the record. Absence searched, not proved.

### Option A. Switch the Stop entry to `--mode block` now (the fixed counter)
* It blocks about 12 true and 2.6 false endings a day at the week's rate. Each block is a forced extra turn that
  re-reads the coordinator's context: about 556k tokens a call, mostly cached
  (`research/R-CL616-role-2-coordinator.md` section 9.2). So about 8M cached tokens a day, of which about 1.4M are
  on false blocks.
* It cannot un-show the message: *"Hussain has already seen it"* (`coordinator_checks.stop_reason`). The block
  buys a follow-up that re-asks only the first ask. It does not prevent the multi-ask message.
* It misses about half the two-ask endings (a decision with no `?`, or two in one sentence).
* **Breaks on the false-block count, not on precision.**

### Option B. Keep both entries report-only (the status quo)
* Nobody reads the record: the exit sat DUE for 14 days. 83 true multi-ask endings reached Hussain in the week
  unchanged. The report mode was ruled as a week, not as a standing state.
* **Breaks: report-only for good is option (c) "not wired" in effect, which he did not choose.**

### Option C. Switch only the UserPromptSubmit entry to block (the bare-yes note), keep Stop reporting
* The note fires at the moment of harm: a bare "yes" after two or more open asks. It adds one line, about 45
  tokens, and no extra turn.
* It fired 9 times in 21 days, 5 true (Wilson 0.27 to 0.81). A false note costs one line of context and one
  clarifying question to Hussain.
* It does not reduce multi-ask messages. It makes the ambiguous answer safe instead.
* **Breaks on small N (9), and on no Stop decision being taken, which the ruling's exit asks for.**

### Option D. Switch both entries to block
* A's costs plus C's note.
* **Breaks where A breaks.**

### Option E. A second report-only week on the fixed counter, then present again
* The after-week data on the fixed counter already exist: 33 flags, 29 true (0.88; Wilson 0.73 to 0.95). A
  second week buys little evidence and puts the exit off again.
* **Breaks: it repeats R-CL989-1's lapse shape.**

**Four-step: step 2 of 4**

## 3. Step 2: graded sources, at each break

One research-leg run, 2026-12-04, on one question: what interruptive (blocking) checks may cost in false alarms,
and whether hard stops reduce the error they target. **Depth is stated per row.** Only the vendor's hooks reference
was read in full. The other pages were behind reCAPTCHA, paywalls or logins, so those rows quote the ABSTRACT and
claim no more than it does. A row reachable only as a search snippet is **NOT USED**.

| Grade | Depth | Source | Quote | Bears on |
|---|---|---|---|---|
| Vendor's own specification (Anthropic sells Claude Code; ungraded on A-E, read as B) | FULL | Claude Code hooks reference, code.claude.com/docs/en/hooks.md | *"`"block"` prevents Claude from stopping. Omit to allow Claude to stop"*; *"after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn."* | Options A and D. A block makes the MODEL continue on the `reason`. It does not interrupt Hussain, and nobody overrides it. Its whole cost is the extra turn, which is the token cost measured in step 1. The hook's own once-only rule (`stop_hook_active`) is tighter than the vendor's cap of eight. |
| A | ABSTRACT | van der Sijs, Aarts, Vulto, Berg, "Overriding of drug safety alerts in computerized physician order entry", JAMIA 2006;13(2):138-47 | *"Drug safety alerts are overridden by clinicians in 49% to 96% of cases."*; *"The alerting system may contain error-producing conditions like low specificity, low sensitivity"* | Options A and C. Low specificity is what gets an alert ignored. It gives **no precision cut-off**, so nothing here says 0.82 is too low. The setting is clinicians and soft alerts. |
| A (systematic review, PROSPERO CRD42017057262) | ABSTRACT | Powers, Shiffman, Melnick, Hickner, Sharifi, "Efficacy and unintended consequences of hard-stop alerts in electronic health record systems: a systematic literature review", JAMIA 2018;25(11):1556-66 | *"Hard stops were superior to soft stops in 3 of 4 studies."*; *"Hard stops can be effective and powerful tools in the CDS armamentarium"* ... *"they must be implemented judiciously with continuous user feedback informing rapid, iterative design."* | **ARGUES THE OTHER WAY** against B, C and E: a hard stop beat a soft one in most head-to-head trials. Its caveat (unintended consequences, workarounds) is the risk carried to step 3. The N is small (4 head-to-head studies), and the setting is clinical. |
| A (two randomised experiments, one study) | ABSTRACT | Menold, "Double Barreled Questions: An Analysis of the Similarity of Elements and Effects on Measurement Quality", J Official Statistics 2020;36(4):855-86 | *"respondents may understand the stimuli in a DBQ differently, and access one of them while disregarding the other"* | The harm itself: an answer to a two-part ask may answer one part only. That is why a bare "yes" after two asks is unsafe. It supports the rule. It gives no rate. |
| E | none | Strom et al. 2010, Arch Intern Med (a nearly-hard-stop RCT) | NOT USED: snippet only | None. Its reported effect and delays are second-hand. |

**What the sources settle, and what they do not.**
* **No source gives a false-alarm rate at which an interruptive check stops paying.** Any bar for "the rate holds"
  is therefore ours, chosen a priori or taken from a ruling. Step 3 takes it from a ruling.
* **The clinical override literature transfers only in part.** Here the block lands on the model, which cannot
  grow tired of it. A false block costs tokens and one extra message, not a person's attention. Hussain's
  attention is spent only by the follow-up message, true or false.
* **Powers's workaround finding has a direct analogue (E, worth pre-registering).** Under blocking, a coordinator
  may write its second ask without a question mark. That is exactly the counter's miss class, so the measured
  precision would hold while the misses grew. Step 4 registers a measure of it.

**Four-step: step 3 of 4**

## 4. Step 3: refine, and the recommendation

**What "the week's rate holds" can mean, with a basis.** Hussain's question was *"then blocking if the week's
rate holds?"*. No source in step 2 supplies a bar. The ledger already carries one he ruled for this same row
(CL-616): *"a model holds a judgement role only when the Wilson 95% lower bound of its pass rate on the drawn
history cases is at least 0.60"* (dated note, 2026-11-10, ledger line 97059). **That bar is used here by analogy,
chosen a priori**: the counter is a judge of one fact, and the same lower bound is asked of it. It is not a new
number. The week reads 83 of 101, lower bound **0.736**. The fixed counter after the week reads 29 of 33, lower
bound **0.727**. Both clear 0.60. The pilot's 0.90 is inside the week's error (step 1, p 0.155). **On the ruled
reading, the rate holds.**

**Refinements each option needs, from step 1's breaks and step 2's sources:**
* **A and D's cost is tokens, not Hussain.** A block makes the model continue (vendor's reference). About 14 blocks
  a day at the week's rate is about 8M mostly cached tokens a day, 1.4M of them on false blocks. At the
  after-week rate (fixed counter: 39 flags over 943 ends in about 13 days) it is about 3 a day. Hussain reads one
  short follow-up per block. A false block costs him one line that asks again.
* **The workaround risk (Powers, E) needs a measure, or blocking could look like a success while it hides asks.**
  Registered in step 4: re-sample 60 unflagged ends after one week of blocking, on the same pool rule. If the
  miss rate exceeds the week's upper bound (0.318), the asks have moved where the counter cannot see them, and
  that is reported.
* **C alone leaves the Stop decision untaken.** The exit asks for the switch with the measured rate. C answers a
  different question.
* **E is the same data a second time.** The fixed counter's after-week rows are already a second window.
* **B is (c) in effect.**

### Recommendation: **D, both entries to `--mode block`, with a one-week review registered now**
1. **His act:** in `.claude/settings.json`, change `"--mode", "report"` to `"--mode", "block"` on both
   `coordinator_stop.py` entries (Stop and UserPromptSubmit). It is a settings write, so it is his to type, as the
   wiring was (679fd0bb). No code changes: the block mode is built, and CL-1062's fix (bea114e9) is on HEAD.
2. **The review, seven days after his act, owed by whoever holds F149:**
   * label every `blocked` row as step 1 did (two blind readers, adjudicated);
   * re-sample 60 unflagged ends.
   * **Revert to report** (the settings line back, his act again) if either holds:
     * the blocks' Wilson lower bound is under 0.60 (the ruled bar);
     * the miss rate's point estimate is over 0.318.
   * Either way, the review goes to him with its numbers.
3. **Declared in `experiment_exits`** as a new trial window, the way R-CL989-1's trial 2 was, so the review cannot
   lapse silently the way this exit did. That is code, built at the review's landing, not before his word.

**Why D over C.** Powers (A, the opposing source) found hard stops beat soft notes in 3 of 4 trials. Here the hard
stop lands on the model, so it carries none of the clinical setting's alarm fatigue. Its cost is tokens, measured
above. C is kept inside D: the bare-yes note is the only check that fires at the moment of harm, and costs about
45 tokens.

**What would change it.** If Hussain weighs about 8M cached tokens a day as too dear, **C alone** is the fallback.
It costs almost nothing, and it guards the harm itself (a bare yes after two asks) without forcing follow-ups.

**Break of the recommendation, the seven items:**
* **Reused holdout:** the week was labelled after the counter was shaped on the pilot's transcripts, so the week
  is a fresh window. The after-week rows shaped CL-1062's fix; that fix has no free parameter.
* **Hindsight labels:** the readers were blind to dates and to the detector. The 13 adjudications and the 7 new
  flags were read by A5 alone, stated.
* **Small N per cell:** the bare-yes note rests on 9 rows. That is why it rides with D and is not the reason for D.
* **Uncounted trials:** none. One counter (with CL-1062's one fix) was read on one record.
* **Cost differences:** stated above in tokens. The pilot's figure of about 556k a call is the coordinator's
  measured context, not re-measured today.
* **A settled ruling it re-opens:** none. It completes c86eda07's exit and uses CL-616's ruled bar.
* **A module it duplicates:** none. The switch is a settings word, and the review reuses
  `experiment_exits`.

**Four-step: step 4 of 4**

## 5. Step 4: pre-registration

**The gate:** `scripts/mc_rcl616_7_stop_switch.py`, committed ALONE after this section and before any run. It
breaks the recommendation (D) on the stores. It reads only:
* the live record's first 177 rows, refusing other bytes (sha256 prefix a9913363e980515e);
* `research/rcl616_7/labels.json` (step 1);
* `research/rcl616_7/new_flag_labels.json`: the 7 flags the fixed counter adds after the week, read by A5 alone.

It imports the counter under test: HEAD's, or a plant's. It writes nothing; the caller redirects its JSON.

**The criteria, all registered here:**
* **K1.** The counter under test, run on every labelled one-question row's `decision_end`. Its flags' precision
  (true over flagged) has a Wilson 95% lower bound of at least **0.60** (CL-616's ruled bar, step 3):
  * in the week (11-13T18:43 to 11-20T18:44);
  * and after it. After the week, the flags also include the 7 transcript-only flags of `new_flag_labels.json`,
    counted only when the counter under test flags them on the transcript text.
* **K2.** Never twice in a row: `stop_reason(msg, stop_hook_active=True)` is None for every flagged row.
* **K3.** A seeded bootstrap (2,000 resamples) of the week's flagged rows puts the 5th percentile of precision at
  or above 0.60, at the fixed seed 20261204 and at a fresh seed given on the day (registered: 20261205).
* **Plants, each must exit RED with the named criterion failed:**
  * `--plant-prefix-counter`: the counter at 1eb1feb7, before CL-1062. Fails K1 after the week.
  * `--plant-double-block`: a counter that ignores `stop_hook_active`. Fails K2.
  * `--plant-flip-labels`: every TRUE label read FALSE and the reverse. Fails K1 and K3.
* **Healthy:** the clean run at both seeds exits 0, GREEN.

**Predictions** (from step 1's figures, before the gate exists):
* clean: K1 week lower bound 0.736, after 0.727; K3 5th percentile about 0.76; GREEN;
* prefix counter: after-week precision 26 of 67, lower bound about 0.28, RED on K1;
* double-block: RED on K2;
* flip-labels: week 18 of 101, RED on K1 and K3.

**Reading, registered:**
* all as predicted → D's evidence stands as step 3 states it;
* the clean run RED → D is withdrawn, and the ask goes as C;
* a plant GREEN → the gate cannot reject. The result is reported and NOT repaired in place (R3); a repair is a
  new pre-registration.

**Not tested by this gate, stated:**
* the forward week's blocks;
* the workaround measure. Both are the review's, after his act.

## 6. Step 4: results (registered at cb779174; gate 0b228558)

Run 2026-12-04 at 0b228558, each run's JSON in `research/rcl616_7/gate/` (stdout redirected; the gate writes
nothing).

| Run | Week (true of flagged, lower bound) | After the week | K2 double blocks | K3 p5 | Verdict | Predicted |
|---|---|---|---|---|---|---|
| clean, seed 20261204 | 83 of 101, 0.736 | 28 of 31, 0.751 | 0 | 0.752 | GREEN, exit 0 | GREEN |
| clean, seed 20261205 (fresh) | 83 of 101, 0.736 | 28 of 31, 0.751 | 0 | 0.762 | GREEN, exit 0 | GREEN |
| `--plant-prefix-counter` | 83 of 101, 0.736 | 26 of 67, 0.280 | 0 | 0.752 | RED on K1, exit 1 | RED on K1, about 0.28 |
| `--plant-double-block` | as clean | as clean | 127 | 0.752 | RED on K2, exit 1 | RED on K2 |
| `--plant-flip-labels` | 18 of 101, 0.116 | 3 of 31, 0.033 | 0 | 0.119 | RED on K1 and K3, exit 1 | RED on K1 and K3, 18 of 101 |

**Against the pre-registration's own reading.** All five runs came out as predicted. By the registered reading,
**D's evidence stands as step 3 states it.**

**One deviation, recorded and not repaired (R3).** The clean run counted 5 of the 7 transcript-only flags, where 7
were registered (`new_flags_counted` 5).
* The cause: the gate keys transcript turn ends by minute (`ts[:16]`), so two ends in the same minute overwrite
  each other and one of each pair is never looked up.
* The effect: the after-week cell reads 28 of 31 (lower bound 0.751) where 29 of 33 (0.727) was predicted.
* Both clear 0.60, and no criterion's verdict turns on it. The minute-keyed lookup is a fault in this gate only.
  A repair would be a new pre-registration, and none is owed while the verdict cannot move: even if both missing
  flags counted as false, 28 of 33 has a lower bound of 0.691.

**So the ask is R-CL616-7, recommendation D:**
* both `coordinator_stop.py` settings entries go to `--mode block` (his typed act);
* a one-week review follows, registered in step 3, with its two revert conditions;
* the fallback is C, the bare-yes note only.
