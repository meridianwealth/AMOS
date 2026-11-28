# R-F168 — the four-step redo of the sent-back provisionals (CL-683 (b), (c); CL-684 (a)-(d); the CL-755 pair)

Session A5, worktree wt-A5, 2026-11-17. Sent back by Hussain, *"send the rest for four step
method"* (amos-assistant's ledger note 96ac4339, with the order given in the method
memory: (1) break-test EACH option alone, (2) fetch the sources and QUOTE them, (3) refine and
recommend, (4) pre-register, commit, then simulate). **Each step is its own commit.** Every
provisional stays in force as built until he rules.

The eight questions, as built and sent back:

| Q | Row | The provisional as built | Built in |
|---|---|---|---|
| Q1 | CL-683 (b) | "falling across four weeks" = the last four weekly records STRICTLY decreasing | 0b24ff89, `trading_constraint.falling` |
| Q2 | CL-683 (c) | a pipeline/estate tie is ESTATE; tests, `mc_` gates and config do not vote | 0b24ff89, `trading_constraint.pipeline_class`, `UNCLASSIFIED_PREFIXES` |
| Q3 | CL-684 (a) | an answer that is not a plain accept is UNREAD and blocks graduation until a person reads it | bc584827, `earned_authority._standing` |
| Q4 | CL-684 (b) | a decision counts in EVERY HALT class its text hits; an item in two classes is asked | bc584827, `standing`, `route` |
| Q5 | CL-684 (c) | a CHANGE dated on or after `since` returns a graduated class; an UNREAD does not | bc584827, `graduated_standing` |
| Q6 | CL-684 (d) | `config/delegation_interval.yaml` `version` stays 1, with a dated AMENDED block | bc584827 |
| Q7 | CL-755 | ZERO EOL tolerance: any kept line re-terminated is refused unless named with `--allow-eol-rewrite PATH` | 4d7969bf, `safe_commit.plan` |
| Q8 | CL-755 | a DRIFTED working copy (kept lines re-terminated against HEAD) is refused, not healed | 4d7969bf, `safe_commit.plan` |

CL-683 (a) and (d) were RATIFIED in the same note and are not reopened here.

---

## Step 1 — break-test each option ALONE, measured on our stores

Everything below was measured read-only on 2026-11-17 between 16:50Z and 17:10Z. The scripts
are under the session scratchpad, and their logic is restated here so the figures can be
recomputed:
- the weekly ladder was back-measured with `reporting/trading_headline.measure(live, day=M)` for
  the 31 Mondays 2026-04-20..2026-11-16;
- the board is `tools/fold_clusters.CLUSTERS` at 4fa2d460, with the live assignments ledger;
- his record is `earned_authority.decisions_from_vault()` on the live vault;
- the EOL census is `safe_commit.byte_change` over git's own record, plus `git diff --numstat`
  in every tree.

### Two faults found while measuring, logged through the door

- **CL-817** (F168, K06; vault 06adce38, code da3d8f64). `trading_headline.measure`'s as-of
  filter admits t1 rows with no `last_date`, and each of the 49 legs' first rows has none. So
  every leg counts in every past week: stage 2 back-measures at 14 timing legs from 2026-W16,
  months before any leg was in paper. **Consequence for Q1:** stage 2 cannot be back-measured,
  and as built it is a STOCK that can only rise. "Falling" can never fire on it.
- **CL-820** (F21, K05; vault c352f587). `commit_guard._encode_preserving` gives every line the
  merge brings in the copy's MAJORITY ending, not the committed one. Measured: the shared
  tree's ledger differs from HEAD 7d45fd94 by 103 line endings and no text. 102 of those lines
  are A1's CL-771 CARRIES lines, stored LF and written CRLF on disk. **Consequence for Q8:**
  the drift CL-755 set out to stop still happens, so the refusal is live and lands on the next
  shared-tree committer.

### Q1 — what "falling across four weeks" means

The real series, back-measured (stage 1 = timing passes created; stage 3 = timing trades;
stage 4 = timing legs with an early lower-95 above zero; stage 2 is excluded by CL-817):

```
stage 1  W35..W46: 4 4 4 5 2 4 0 0 0 0 0 0      (0 in W16..W34)
stage 3  W36..W46: 1 2 1 6 2 4 3 2 2 2 6
stage 4  W46: 1                                   (0 before)
ruling's own example (stage 3): 4 3 2 2 2 6
```

Weeks each option flags (zero weeks excluded, since "zero" names them first anyway):

| Option | Rule | stage 1 | stage 3 | ruling example | Break, measured or by construction |
|---|---|---|---|---|---|
| F1 (shipped) | last 4 strictly decreasing | none | none | none | **Blind to steps and ties.** 10,5,5,5 (a halving that holds) never fires. At weekly counts of 2-6, ties are common, so three strict falls in a row are rare. The earlier note (§10) measured a true halving caught 1-19%. On the ONE real decline in the record (stage 1, W40→W41), the collapse was 4→0 in one week: the zero rule caught it, and no falling rule could have warned before it. |
| F2 | last 4 non-increasing, last < first | none | W44, W45 | weeks 3, 4 | **Fires on the ruling's own example of noise** (4,3,2,2), which is what the ruled change was made to stop. On stage 3 it flags W44/W45, which were followed by 6 in W46. |
| F3 | week-on-week drop | W39 | W38, W40, W42, W43 | weeks 1, 2 | **What the ruling REJECTED** (2 of 5 transitions on its example). It flags 4 of 10 stage-3 weeks, and every flag was followed by a rise within two weeks. |
| F4 | Mann-Kendall S over the last 4 at α 0.05 | = F1 | = F1 | = F1 | **Identical to F1 at n = 4.** The smallest one-sided p over 4 points is 1/24 = 0.042, reached only by S = -6 (strictly decreasing, no ties). A ranked test buys nothing at this window. |
| F5 | mean of the last 4 ≤ 0.5 × mean of the prior 4 | none | none | none | **Blind for the first 8 records**, and it needs a NEW number (0.5), HALT class 7. It also fires on regression to the mean after a burst: stage 3's W39 = 6 inflates its own baseline. |
| F6 | Poisson rate test, last 4 vs prior 4, one-sided p ≤ 0.05 | none | none | none | **Blind for 8 records; underpowered** at these counts: with 8 vs 16 events, p = 0.076, so a halving of a rate-4 stage is not significant. It needs α, a new number. |
| F8 | OLS slope < 0 over the last 4 | W39, W40 | W42..W45 | weeks 3, 4 | **The sign alone is a coin flip on flat noise** (just under 0.5 per week by symmetry, ties reading zero). It flags 4 of 10 stage-3 weeks. |

**Separating finding:** on this estate's only real decline, every falling rule was silent and
"zero" did the work. A falling rule's job is the slow decline that has not reached zero yet,
and at 2-6 events a week no 4-record rule sees one with a false-alarm rate as low as F1's.
**The stock/flow split is the break none of the options addresses.** Stages 1 and 3 are FLOWS
(events in the week). Stages 2, 4 and 5 are STOCKS (legs standing at the week's end). A stock
falling three weeks running means legs are being lost, which is a different event from a flow
that is noisy. Today all five go through one rule.

### Q2 — the class of a tie, and who votes

On the board (197 clusters; 157 hands since 2026-11-12):

| Option | Pipeline clusters | Ties | Hand share | Break |
|---|---|---|---|---|
| V1 (shipped): tie = estate; tests, `mc_`, config abstain | 103 | 5 | **0.478** | The five ties carry 13 hands (8.3 points of share). **Two ties are table gaps, not true ties.** F204's `scripts/run_live_loop.py` is the live loop's own script but is unlisted, while `adaptive_apex/run_live_loop.py` is stage 3. F165's `scenarios/apex_harness_m11.py` is the paper-test harness. With the table right, F204 is 2-0 pipeline. |
| V2: tie = pipeline | 108 | 5 | **0.561** | A one-path change reclassifies a cluster. F203 (`governance/authority.py` against `runtime/universe_applicability.py`, 6 hands) is an architecture-ratification cluster, and V2 calls it trading. |
| V3: fractional (on / (on + off)) | 104.4 | n/a | **0.521** | No tie to decide, and a share that moves smoothly. **But "constraint clusters first" needs a yes/no class** to order by, so V3 measures the floor and cannot order. |
| V4: tests and `mc_` gates vote (estate) | 94 | 13 | **0.439** | Measured in the build (R-CL683 §11): a cluster's own gate and tests vote AGAINST its mechanism, 13 ties, and pipeline work reads as estate. Rejected in the build for this reason. |
| V5: config votes (estate) | 101 | 7 | 0.478 | Two more ties. A parameter file is read by a module that already votes, so config counts that module twice. |

Seven clusters have no voting path at all (F39, F42, F55, F100, F123, F130, F173). Every option
puts them in the estate by default, and none says so.

**Separating finding:** the tie rule moves the measured share by up to 8 points, which is the
same order as the floor's own margin. 0.48 against 0.60 is 12 points. Half of the ties come from
the table, not from the rule.

### Q3 — an answer that is not a plain accept (CL-684 (a))

His record: 115 ruled decisions (2026-10-03..2026-11-17, none undated). The reader reads 92 as
ACCEPT, 19 as UNREAD and 4 as CHANGE. Class 4 (gates and checks) has n = 45, with 6 unread and
0 changes.

| Option | Class 4 verdict | Break |
|---|---|---|
| A1 (shipped): UNREAD blocks until a person reads it | NEEDS_READING | **His reading cannot reach the code.** He read class 4's six as accepts (ledger 13089836), but `earned_authority` reads only the vault's quotes, so class 4 stays NEEDS_READING however often he reads. ~~**The UNREAD pile is partly the reader's error:** of the 19, three are empty or not his words ("three routes open — the hold/premium route (CL-74)" quotes a document; "proposed values"; "ruled"), because the reader takes the FIRST quotation in the disposition.~~ *(struck 2026-11-17 ~17:35Z, step 3, A5: re-read each answer in its vault disposition. CL-74's, CL-89's and CL-249's quotes ARE his words, read UNREAD because they are not plain accepts; the two empty ones are rulings with no quotation, UNREAD by the module's own documented rule. No answer was misattributed.)* |
| A2: UNREAD dropped from n (count only what was read) | ELIGIBLE (39 read ≥ 30) | A hidden redirect inside an unread answer ("yes with two conditions", "yes. but who displays that headline?") is never weighed, and the class graduates on a record that contains it. |
| A3: UNREAD counted as accept | ELIGIBLE | Same as A2, and worse: a conditional "yes" counts as evidence FOR delegation. |
| A4: UNREAD counted as change | NOT_ELIGIBLE | Reader errors ("", "ruled") and plain-with-action accepts ("yes and log that fault as well", "keep it") become overturns, and no class ever graduates. |

~~**A break common to all four (the reader, not the rule):** the CHANGE detector is a keyword list too. CL-577's *"i shouldnt be deciding these things..."* is a request to delegate, and it reads as an OVERTURN ("shouldnt"), which makes its classes NOT_ELIGIBLE for good. No option above lets a person correct a misread.~~ *(struck 2026-11-17 ~17:35Z, step 3, A5: CL-577's full answer, "i shouldnt be deciding these things. there have to be multiple rules and they have to be well, researched,tested, break tested, simulated and added", REDIRECTS the recommendation's form, which the ruling's "overturned or redirected" counts. Reading it as a CHANGE is defensible, not shown to be a misread.)*

### Q4 — one decision, several classes (CL-684 (b))

59 of 115 decisions (51%) hit two or more classes; 36 hit exactly one; 20 hit none.

| Option | Class 4 n | Class 7 n | Break |
|---|---|---|---|
| B1 (shipped): counts in every class hit; a multi-class item is asked | 45 | 55 | **Asymmetric.** The record counts multi-class decisions as evidence, but `route` never delegates a multi-class item. 32 of class 4's 45 are multi-class, so the class would reach the bar on evidence of a kind it may never act on. |
| B2: counts only in its first (lowest-id) class | 25 | 12 | The class depends on the order of the keyword table, which is arbitrary, and it hides the 1-to-3 pattern (money words beside gate words). |
| B3: counts only single-class decisions (consistent with `route`) | 13 | 12 | **Symmetric, but slow:** about 2 a week, so no class reaches 30 for about 8 weeks. Measured, not assumed. |
| B4: as B1, and a multi-class item routes on when ALL its classes are graduated | 45 | 55 | It delegates a combination he has never ruled on as a combination, which reads against "ambiguity: HALT", the file's own rule. |

### Q5 — what returns a graduated class (CL-684 (c))

No class is graduated (`spec.graduated` is empty), so this rule has never acted. Its inputs are
measured instead.

| Option | Break |
|---|---|
| C1 (shipped): a CHANGE on or after `since` returns it; an UNREAD does not | **The return signal is SAMPLED.** After graduation he sees only the 1-in-5 audit, so a change is seen at a fifth of the rate. A redirect hidden in an unread answer is never weighed. ~~Of the 4 changes on record, at least 1 (CL-577) is a misread, which as built would also RETURN a class wrongly (a safe-side error).~~ *(struck 2026-11-17 ~17:35Z, step 3, A5: CL-577's full answer, "i shouldnt be deciding these things. there have to be multiple rules and they have to be well, researched,tested, break tested, simulated and added", REDIRECTS the recommendation's form, which the ruling's "overturned or redirected" counts. Reading it as a CHANGE is defensible, not shown to be a misread.)* |
| C2: an UNREAD after `since` also returns it | ~~Reader noise returns a class: 3 of the 19 unread are empty or not his words.~~ *(struck 2026-11-17 ~17:35Z, step 3, A5: re-read each answer in its vault disposition. CL-74's, CL-89's and CL-249's quotes ARE his words, read UNREAD because they are not plain accepts; the two empty ones are rulings with no quotation, UNREAD by the module's own documented rule. No answer was misattributed.)* Corrected break: a terse but real accept ("ruled", "proposed values") after graduation would return the class. |
| C3: a change anywhere in the record returns it (no `since`) | The same as C1 in practice: a class with an earlier change is NOT_ELIGIBLE and cannot have been put to him. It differs only if he graduates a class against its own record. |
| C4: C1, plus every post-graduation item is put to him in shadow for the first K | It needs a NEW number (K), HALT 7, and it spends his sitting, which is what graduation was for. |

### Q6 — the file's version (CL-684 (d))

`grep` for readers of `version` in `config/delegation_interval.yaml` across adaptive_apex/,
tools/ and scripts/: **none**. The file says `version: 1` (line 24), with the AMENDED block at
line 189.

| Option | Break |
|---|---|
| D1 (shipped): stays 1, dated AMENDED block | **The number says nothing.** Two different files carry the same version, and no reader can tell them apart, because none reads it. |
| D2: bump to 2 | A version bump is "a deliberate governance act" (G1's own wording, for ARCH-06), and the ruling named none. Nothing reads it either, so it changes no behaviour. |
| D3: no version field; the AMENDED blocks and git are the version | It removes a field he ruled into the file's form. |

**Finding:** with no reader, Q6 is a labelling question with no behaviour behind it. Step 4 has
nothing to simulate for it.

### Q7 — zero EOL tolerance (CL-755)

From the census (R-CL755 §8): 9 of 691 modified text paths over 400 route commits re-terminated
kept lines, all of them MILESTONE_LEDGER.md. Two were deliberate (393c3618, the LF to CRLF form
change; 6fc9e308, the repair), and seven were accidents (660b60e5 and six merge-forward drifts of
1 to 71 lines). Since 4d7969bf: 103 commits and 138 text paths, **0** committed EOL rewrites, and
one message names the override.

| Option | Of the 9: refused | Of the 9: landed silently | Break |
|---|---|---|---|
| E1 (shipped): zero tolerance, named override | 9 (2 deliberate need the flag) | 0 | A deliberate form change costs one flag. **A false refusal comes from drift the route itself made (CL-820).** |
| E2: warn only | 0 | 9 | It is what `+1 -0` already was. 660b60e5 landed under a printed warning-sized line. |
| E3: tolerance k lines (k ≥ 71 lets the six drifts land) | 2 | 7 | It needs a new number. Every accident above was ≤ 71 lines except the one that mattered, and a k that admits the six admits blame damage on up to k lines. |
| E4: refuse on append-only records only, warn elsewhere | 9 (all were the ledger) | 0 | The same verdicts on this census. **But the census is single-file**: a CRLF re-render of a code file (the vault's Obsidian re-renders, R-register) would pass with a warning. |
| E5: auto-heal: commit HEAD's ending for each kept line, silently | 0 refused | 9 healed | **It commits bytes the committer did not see**, against the dry-run pin ("commit them unchanged"), and it makes a deliberate form change impossible without a flag anyway. |

### Q8 — a drifted copy refused (CL-755)

Measured now, across 11 trees: **one true drift**, the shared tree's ledger, 103 lines, all from
CL-820's mechanism. The other four apparent drifts (wt-A3's research note, and the shared tree's
benchmark.py, fold_clusters.py and the presentation list) are autocrlf checkout endings that git's
clean filter folds. `git diff --numstat` reads 2/0, 1/1 and 42/0, so they are not drift.

| Option | Break |
|---|---|
| G1 (shipped): refused until healed, with the remedy named | **Live today:** the next shared-tree working-copy ledger commit is refused for drift the route made itself (CL-820). amos-assistant's notes go as HEAD-plus-mine and heal it as a side effect, so the refusal bites only a session that commits the copy. |
| G2: heal and commit (HEAD's ending per kept line, then the committer's lines) | The same as E5: unseen bytes. It also hides CL-820-type defects, because the drift never surfaces. |
| G3: warn and commit | It re-lands the drift in HEAD: the seven accidents of the census. |
| G4: refuse, and the route OFFERS the healed blob (writes it, prints the `--blob` line) | The committer still acts, and it sees the bytes. **No break found on the census**; it costs one re-run. It is a new option, not one that was sent back, so it goes to step 3. |

**Step 1 closes with these candidates for step 2's research:**
- Q1: the stock/flow split and the small-count power limit.
- Q2: table gaps against rule effects, and the no-vote clusters.
- Q3-Q5: ~~the reader's misreads,~~ *(struck in step 3: none shown)* and a route by which his reading reaches the code.
- Q4: the evidence/route asymmetry.
- Q7/Q8: the route making its own drift (CL-820), and G4.

---

## Step 2 — the sources, fetched and QUOTED from their own text (2026-11-17, ~17:10-17:25Z)

Each source below was read in this session, from the page or PDF named, and is quoted from
there. Nothing is carried over from another note unread: git's two pages were re-read rather
than taken from R-CL755 §6. Grades follow addendum 411:
- **A**: peer-reviewed or normative
- **B**: practitioner, self-published (the seller is named)
- **C**: anecdote
- **E**: worth pre-registering

A source that was found but could not be read in full is NAMED and does not decide anything.

### For Q1 (a decline at small weekly counts; stock against flow)

| Grade | Source, as read | Quote | Bearing at the break |
|---|---|---|---|
| A (normative, US gov.) | NIST/SEMATECH e-Handbook of Statistical Methods §6.3.2 (itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm) | trend rule: *"6 in a row trending up or down. 14 in a row alternating up and down"*; *"Adding the WECO rules increases the frequency of false alarms to about once in every 91.75 points, on the average"*, against false alarms *"every 371 points"* for the ±3σ rule alone | The standard run rule for a trend asks for **six** in a row, not four, and every added rule BUYS false alarms. Four strict falls is a shorter run than SPC practice uses. F1's quietness is the price of that trade, and its weakness is the trade's other side. |
| A (normative) | NIST e-Handbook §6.3.2.3, CUSUM (pmc323.htm) | CUSUM charts are *"more efficient in detecting small shifts in the mean of a process"*, better *"when it is desired to detect shifts in the mean that are 2 sigma or less"*; out of control *"the charted CUSUM points will eventually drift"* | **What a run rule cannot do, an accumulator can.** A held step (10, 5, 5, 5; F1's blind spot) keeps adding up. The cost is an in-control level and a reference value: two NEW numbers (HALT 7). |
| A (peer-reviewed), **NOT READ IN FULL** | Davis & Woodall 1988, "Performance of the control chart trend rule under linear shift", J. Quality Technology 20(4) 260-262 (citation confirmed in Woodall's CV) | not quoted: the publisher is paywalled and the aggregator page was bot-walled | **The source that argues the other way: a trend RULE may be the wrong instrument altogether.** A secondhand summary says it adds false alarms without significant power. That summary is not leaned on. |
| B (US EPA's own free software, ProUCL; no commercial interest) | clu-in.org, "Revised Part 2 Q&A ProUCL 2020 Webinar", Q106 (PDF text) | *"Mann-Kendal test can be used with as little as 4 data points, however the power of test is low. This means that you may not detect the trend even if it is present"* | **Step 1's F4 finding, independently stated.** At n = 4 a ranked trend test is legal and weak. |
| A (peer-reviewed) | Little 2011, "Little's Law as Viewed on Its 50th Anniversary", Operations Research 59(3) 536-549 (PDF text) | *"the average number of items in a queuing system, denoted L, equals the average arrival rate of items to the system, λ, multiplied by the average waiting time of an item in the system, W. Thus, L = λW"* | **The stock/flow split, formally.** A stage's STOCK (legs standing, L) is its inflow RATE times how long a leg stays (W). A falling stock means fewer arrivals OR shorter stays; a falling flow means fewer arrivals only. Stages 2, 4 and 5 are L; stages 1 and 3 are λ. One rule over both reads two different events as one. |

### For Q2 (a tie, and who votes)

| Grade | Source, as read | Quote | Bearing |
|---|---|---|---|
| A (peer-reviewed, ESEC/FSE 2011; abstract, Microsoft Research page) | Bird, Nagappan, Murphy, Gall & Devanbu, "Don't Touch My Code! Examining the Effects of Ownership on Software Quality" | *"measures of ownership such as the number of low-expertise developers and the proportion of ownership for the top owner have a relationship with both pre-release faults and post-release failures"* | **Ownership is measured as a PROPORTION, not a majority vote.** That supports V3 for MEASURING the share. It says nothing on how to ORDER, and the proportion's definition was not reached in full text. |

Kerr 1975 (class derived, never labelled) is RULED in R-CL683-1 (2) and is not reopened.

### For Q3-Q5 (reading his answers; what returns a class)

| Grade | Source, as read | Quote | Bearing |
|---|---|---|---|
| A (peer-reviewed, J. Exp. Psych.: General 144, 2015; Wharton PDF text) | Dietvorst, Simmons & Massey, "Algorithm Aversion: People Erroneously Avoid Algorithms After Seeing Them Err" | *"people more quickly lose confidence in algorithmic than human forecasters after seeing them make the same mistake"*; participants who saw it perform were *"less likely to choose it over an inferior human forecaster. This was true even among those who saw the algorithm outperform the human"* | **The source that argues AGAINST "the first change returns".** Withdrawing delegation on ONE error is the documented bias. But R-CL684-1 RULED "the FIRST change of a recommendation returns it to review". The ruled words stand, so this source bears only on what COUNTS as a change (the misreads of Q3/Q5), never on the ruled demotion. |
| **NOT READ** | Lee & See 2004, "Trust in Automation", Human Factors 46(1) | not quoted: the four copies found were behind a login, a certificate error and a cookie wall | Named; calibration of trust is NOT claimed from it. |
| **NOT READ** | Parasuraman & Riley 1997, "Humans and Automation: Use, Misuse, Disuse, Abuse", Human Factors 39(2) | not quoted: restricted access | Named; not used. |

No source was found and read on reading a free-text ruling by machine. The reader is grade D,
our own, and ~~step 1 measured its error directly: 3 of 19 UNREAD are not his words, and 1 of 4 CHANGE is a request to delegate.~~ *(struck in step 3: see the corrections under Q3 and Q5; the reader's errors were not shown)* **That record, 92 / 19 / 4, is the evidence for Q3-Q5.**

### For Q6 (the file's version)

| Grade | Source, as read | Quote | Bearing |
|---|---|---|---|
| A (normative spec) | Semantic Versioning 2.0.0, semver.org | *"Software using Semantic Versioning MUST declare a public API."*; *"MAJOR version when you make incompatible API changes"* | **A version number means something only against a declared consumer.** The file has none (step 1). Under the spec's own precondition, no bump is owed or meaningful until a reader exists. |

### For Q7/Q8 (EOL tolerance; a drifted copy)

| Grade | Source, as read | Quote | Bearing |
|---|---|---|---|
| A (normative; local git 2.53.0 docs, git-config.html, re-read) | `core.safecrlf` | *"committing a file followed by checking out the same file should yield the original file in the work tree. If this is not the case for the current setting of core.autocrlf, Git will reject the file. The variable can be set to "warn", in which case Git will only warn about an irreversible conversion but continue the operation."*; *"A file that contains a mixture of LF and CRLF before the commit cannot be recreated by Git."* | **Git ships BOTH a reject mode and a warn mode** for its own byte round-trip, so warn (E2) is not a straw man. Git says a MIXED file is exactly the one it cannot recreate, and the ledger is mixed. |
| A (normative; git-scm.com/docs/gitattributes, re-read) | `text`, `text=auto` | *"Line endings are normalized to LF in the index every time the file is checked in"*; *"If it is text and the file was not already in Git with CRLF endings, line endings are converted ... Otherwise, no conversion is done"*; *"the text files containing CRLFs should be normalized"* | **The source that argues the other way.** Git's remedy is to normalise once, after which every EOL question vanishes. Here that is a wholesale rewrite of an append-only record (HALT 5), the deferred ledger-EOL-form question. |
| A (IETF RFC 9413, "Maintaining Robust Protocols", 2023) | §2, §2.1, §4.1, §4.2 | *"negative consequences to interoperability accumulate over time if implementations silently accept faulty input"* (§2); *"ignoring faulty or ambiguous input is almost always the incorrect solution to the problem"* (§2.1); *"These errors can become entrenched"* (§4.1); *"Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later"* (§4.2) | **FOR refusal (E1/G1) and AGAINST a silent heal (E5/G2):** a tolerated drift conceals its producer. Measured here: CL-820 was found because the copy stood to be refused. A silent heal would have hidden it. |
| A (the same RFC, its limit) | RFC 9413 §5.1 | stateless endpoints *"might need to silently discard these messages"* where an error response is itself a risk | Intolerance has a cost where refusing does harm. Here a refusal stops one commit and names its remedy, so this limit does not bind. |

**Step 2 closes with this reading of the sources against the breaks:**

| Q | Finding |
|---|---|
| Q1 | The sources agree with the measurement: a 4-point run rule is quiet and weak (NIST, ProUCL). An accumulator sees a held step (NIST, CUSUM). Stocks and flows are different objects (Little). |
| Q2 | Proportion is the literature's measure (Bird et al.), but an order still needs a class. |
| Q3-Q5 | The evidence is ~~our own measured misreads~~ *(struck in step 3: none shown)* his own record, 92 / 19 / 4. The one source read (Dietvorst) warns against over-reacting to one error. That bears on what counts as an error, not on the ruled demotion. |
| Q6 | A version with no consumer is empty (semver). |
| Q7/Q8 | Git ships both reject and warn. The IETF's current guidance is against tolerating faulty input. Git's own normalisation remedy is deferred as HALT 5. |

---

## Step 3 — refine, and recommend with the reason from steps 1-2 (2026-11-17 ~17:40Z)

**A correction first (R4 clause a, against my own step 1).** Step 1 said the CL-684 reader
misattributes answers and that CL-577 was a misread. Both claims are struck in place above.
Re-reading each answer in its own disposition shows the quotes ARE his words: CL-74 *"three
routes open..."*, CL-89 *"proposed values"*, CL-249 *"ruled"*. CL-577 REDIRECTS the
recommendation, so it counts as a change.

The step I skipped was R4 step 5, *the store that records what actually happened*: I read the
reader's output, not the disposition it read. **So no fault is logged for the reader.** The
UNREAD pile is non-accept answers, and the reader is doing what it was built to do.

### Q1 — "falling across four weeks"

**A new option from the breaks, R1d: the last FOUR records are ALL BELOW the lowest of the FOUR
before them.** Until eight records exist, F1 stands.

| Break (step 1 or 2) | F1 (shipped) | R1d |
|---|---|---|
| A held step (10,10,10,10 → 5,5,5,5; 6,6,6,6 → 3,3,3,3) | silent (ties) | **fires** |
| A slow decline (10, 9, ..., 3) | fires | fires |
| The ruling's noise example 4,3,2,2,2,6 | silent | **silent** |
| One burst week (4,4,4,4,4,4,12,4,4,4,4) | silent | **silent**: a burst raises the window's max, not its min |
| The real stage 1 and stage 3 series W16..W46 | silent | **silent** |
| A new number | none | **none**: "four" is ruled, and the comparison has no constant |
| Blind start | none | first 8 records (F1 covers them) |

Why R1d is put forward:
- It reads the ruled words literally: four weeks, falling below the four before.
- Under no change, for i.i.d. continuous counts, P(four new all below four old) = 4!·4!/8! =
  1/70 ≈ 0.014 per week, below F1's 1/24 ≈ 0.042. It is a precedence statistic, chosen a
  priori, grade E until simulated.
- It accumulates across a whole window, as NIST's CUSUM does, without CUSUM's two new numbers.

F5, F6 and CUSUM are dropped. Each needs a new number (HALT 7), and F6 is underpowered at these
counts.

**Stock against flow (Little).** R1d serves both without a second rule:
- For a STOCK, "falling" means legs LOST and none regained.
- For a FLOW, it means fewer arrivals.
- **Stage 2's stock is unmeasurable until CL-817 is built.**

**Recommendation: R1d with the F1 fallback, IF step 4's pre-registered simulation confirms it.**
Otherwise F1 stays.

### Q2 — a tie, and who votes

**The votes stay as built** (tests, `mc_` gates and config abstain). V4 makes 13 ties and V5
counts a reader twice (step 1), and nothing in step 2 argues the other way.

**Two of the five ties are TABLE GAPS.** `scripts/run_live_loop.py` (the live loop's script) is
missing from `STAGE_PATHS`; with it added, F204 is pipeline. The module's own limit says the
table *"needs an entry when a pipeline module lands outside it"* (R-CL683 §14), so this is
maintenance inside the ruling, built later with a test. A further gap: a locus written with a
line suffix (`scripts/plant_strategies.py:180-181`, row 85) does not match its exact table entry.

**A new option, V6: a tie is broken by the cluster's OWN ROWS.** Each CL row's owner module (the
first backticked path of its Where cell, suffix stripped) votes. It is still derived from paths
and never chosen by the builder (R-CL683-1 (2)). Measured on the five ties:

| Tie | Rows' loci: stage / estate / no vote | V6 | V1 |
|---|---|---|---|
| F06 (2 hands) | 3 stage 1 / 0 / 3 | **pipeline** | estate |
| F22 (2) | 6 / 18 / 11 | estate | estate |
| F165 (2) | 0 / 1 / 0 | estate | estate |
| F203 (6) | 2 / 4 / 0 | estate | estate |
| F204 (1) | 1 stage 3 / 0 / 0 | **pipeline** | estate |

The share moves 0.478 → 0.497. The two clusters V6 moves are the two whose defects, by their own
rows, sit in pipeline modules: F06 is the trial registry and the hold route; F204 is the kill
switch.

V3 (fractional) is NOT recommended for the floor share. The floor and the order would then read
two different classes, which is one fact in two places (K05).

The 7 no-vote clusters are estate by default under every option. The dispatcher's line should
name them.

**Recommendation:** break a tie by its rows' loci (V6); a tie that remains is estate; the votes
stay as built; add `scripts/run_live_loop.py` to stage 3; name the no-vote clusters.

### Q3 — an answer that is not a plain accept (CL-684 (a))

**Recommendation: A1 as built (unread blocks), plus a ROUTE for his reading.** Today his reading
cannot reach the code: ledger 13089836 read class 4's six as accepts, and class 4 still reads
NEEDS_READING.

The route is a `readings:` list in the AMENDED block of `config/delegation_interval.yaml`. Each
entry holds a decision id, his reading (`accept` or `change`) and the ledger note it was given
in, and `earned_authority` applies it before `answer_kind`. Writing the list is HIS act through
the assistant, like every edit of that block; the module only reads it.

A2 and A3 are rejected: a conditional "yes" would count FOR delegation. A4 is rejected: "ruled"
would count as an overturn.

Measured: with the six readings applied, class 4 reads ELIGIBLE (45 ruled, 0 changes, 0 unread),
matching his reading. ELIGIBLE means a narrow function would be put to him; nothing graduates.

### Q4 — one decision in several classes (CL-684 (b))

**Recommendation: B1 as built for the class SCREEN** (it is wide, and errs toward asking),
**plus symmetry at the moment of graduation.** When a narrow function is PUT TO HIM, its record
is counted on SINGLE-class decisions only. Only those match items that `route` could ever
delegate, since a multi-class item is always asked.

Measured: class 4 has 13 single-class decisions and class 7 has 12. Neither is at 30, so no
graduation is near; that is the honest figure.

B2 is rejected because its class is an artifact of keyword order. B4 is rejected because it
delegates combinations he never ruled on as combinations.

### Q5 — what returns a graduated class (CL-684 (c))

**Recommendation: C1 as built.** The FIRST change on or after `since` returns the class, as RULED
in R-CL684-1. Dietvorst argues the other way, but against a ruled word, so it is recorded and not
applied.

An UNREAD after graduation does not return the class (C2 is rejected: "ruled" would return it).
It waits for his reading through Q3's route, and a reading of `change` then returns the class by
C1.

Stated as a limit: the return signal is SAMPLED at the ruled 1-in-5 audit. At a true change rate
p, the expected number of acted items before the first audited change is 5/p, which is about 50
at p = 0.1. This is analytic.

### Q6 — the file's version (CL-684 (d))

**Recommendation: D1 as built, with one line added under `version:`.** The line says that no
reader reads the number and that the dated AMENDED blocks are the record of change. Semver's own
precondition ("MUST declare a public API") means a version number carries nothing without a
consumer, and a bump is G1's act, which the ruling did not name. Nothing to simulate.

### Q7 — zero EOL tolerance (CL-755)

**Recommendation: E1 as built.** It is git's strict mode, and what RFC 9413 §2.1 and §4.2 ask
for. On the census it caught 7 of 9 accidents, and each of the 2 deliberate changes cost one
flag. There have been 0 committed rewrites in the 103 commits since.

The others fail:
- E2 is what landed 660b60e5.
- E3 needs a number above 71.
- E4 leaves code files to a warning.
- E5 commits bytes nobody saw.

**The false refusal is CL-820, a defect, and it is fixed there, not by loosening E1.**

### Q8 — a drifted copy (CL-755)

**Recommendation: G4, which is G1 plus the remedy WRITTEN.** The refusal stands (RFC 9413), and
it is what surfaced CL-820. On refusing, the route also writes the healed HEAD-plus-mine blob and
prints the exact `--blob PATH=FILE --base SHA` line. The committer sees the bytes and re-runs.

G2 and G3 are rejected (step 1). G4 is a small build on the refusal path, after CL-820, for his
yes.

### What step 4 simulates

| Q | Treatment | Why |
|---|---|---|
| Q1 | **F1 against R1d**, with F2 and F3 as known-bad references | Monte Carlo |
| Q2 | V1 against V6 | Deterministic; measured above |
| Q3-Q6 | none | The record is the evidence, and Q5's limit is analytic |
| Q7/Q8 | replay | E1 and G4 on git's record, and CL-820's fix on the shared-tree merge, once CL-820 is built |

---

## Step 4a — PRE-REGISTRATION (committed before any simulation code exists; 2026-11-17 ~18:00Z)

**A correction to step 3, Q3, before the pre-registration.** Step 3 said "with the six readings
applied, class 4 reads ELIGIBLE". Class 4's six unread are CL-249, CL-284, CL-380, CL-560,
CL-565 and CL-718. His 13089836 reading covers five of them as accepts. **CL-718 was RE-RULED in
the same note** (comparator d adopted) rather than read as an accept. So the figure holds only
if the re-ruling's answer reads as an accept once it reaches the vault's newest disposition.
Stated, not assumed.

### What is simulated: Q1 only

The other questions are deterministic or analytic (step 3's table).

**The rules compared** (`trading_constraint.falling`'s contract: a series of weekly counts in,
a bool out):
- **F1** (shipped): the last 4 records strictly decreasing.
- **R1d** (refined): the last 4 records all below the minimum of the 4 before them. With fewer
  than 8 records, F1.
- References, expected to fail: **F2**, non-strict 4 with a net fall; **F3**, week-on-week.

A week is SCORED only when its newest count is non-zero, because "zero" names the stage first
in `constraint` whatever the falling rule does.

**The worlds.** Each run is 34 weekly records, Poisson counts, with 4,000 runs per cell:

| World | Truth | Scored on |
|---|---|---|
| W1 flat | rate λ ∈ {2, 4, 6, 10} throughout | weeks 9-34: every flag is FALSE |
| W2 held step | λ for weeks 1-16, λ/2 from week 17, held | detection = any flag in weeks 17-22 |
| W3 linear decline | λ for weeks 1-16, falling linearly to λ/2 by week 24, held | detection = any flag in weeks 17-26 |
| W4 burst | λ throughout, except week 16 at 3λ | false alarm = any flag in weeks 17-24 |
| W5 stock | a STOCK: legs enter Poisson(1)/week, each leaves w.p. q/week; q = 0.05 throughout (healthy) / q = 0.25 from week 17 (losing) | healthy: weeks 9-34 flags are false; losing: detection = any flag in weeks 17-24 |
| W6 the record | the back-measured stage 1 and stage 3 series, W16..W46 (step 1) | flags counted and reported, not gated |

The seeds are 7, 11 and 683, plus one FRESH seed drawn when the script is first run and recorded
in the artifact.

**The decision rule** (chosen a priori, grade E; FALSE_MAX 0.10 is carried from
`scripts/mc_cl683_trading_constraint.py`). R1d is ADOPTED only if ALL of the following hold on
EVERY seed:
1. W1: R1d's false-alarm rate per scored week is ≤ 0.10 at every λ, and ≤ F1's + 0.01.
2. W4: R1d's burst false alarm is ≤ F1's + 0.02 at every λ.
3. W2: R1d's held-step detection is ≥ F1's + 0.20 at λ ∈ {4, 6, 10}.
4. W3: R1d's decline detection is ≥ F1's at every λ.
5. W5: R1d's loss detection is ≥ F1's, and its healthy false alarm is ≤ 0.10.

Otherwise F1 stays as built, and the note says which clause failed.

**The gate must be able to say no.** F3 is the plant: on W1 it must read RED, with a
false-alarm rate above 0.10 at some λ, on every seed. If it does not, the gate is broken and its
verdict is void.

**The scenario-coverage check after the run:** each break in step 1 maps to a world.
- held step → W2
- slow decline → W3
- burst / regression to the mean → W4
- stock vs flow → W5
- the ruling's own example and the real series → W6 (checked deterministically in step 3)
- ties at small λ → W1 at λ = 2

No break of step 1 is left without a world.

**The artifact:** `artifacts/mc_f168_falling_rule.json`; the script:
`scripts/mc_f168_falling_rule.py`. Results are reported in step 4b, citing this commit's hash.

---

## Step 4b — RESULTS of the pre-registered simulation (pre-registration 57fb886e; 2026-11-17 ~18:15Z)

`scripts/mc_f168_falling_rule.py` was run once, as pre-registered, on seeds 7, 11 and 683 and the
fresh seed 1870011 (`artifacts/mc_f168_falling_rule.json`).

**VERDICT: KEEP F1.** The plant F3 reads RED on every seed, so the gate is valid. R1d FAILS
clause 3 (held-step detection ≥ F1's + 0.20) at λ = 4 and λ = 6 on all four seeds, and passes
every other clause on every seed. Seed 7 below; the other seeds agree to about ±0.02.

| λ | Rule | flat false / week | held step caught | decline caught | burst false |
|---|---|---|---|---|---|
| 2 | F1 | 0.003 | 0.005 | 0.017 | 0.043 |
| 2 | R1d | 0.005 | 0.054 | 0.065 | 0.040 |
| 4 | F1 | 0.014 | 0.079 | 0.119 | 0.144 |
| 4 | R1d | **0.007** | 0.208 (**+0.13, below +0.20**) | 0.181 | **0.065** |
| 6 | F1 | 0.019 | 0.164 | 0.218 | 0.172 |
| 6 | R1d | **0.008** | 0.333 (**+0.17, below +0.20**) | 0.260 | **0.068** |
| 10 | F1 | 0.023 | 0.267 | 0.307 | 0.202 |
| 10 | R1d | **0.009** | 0.530 (+0.26) | 0.393 | **0.076** |

The stock world (W5):

| Rule | healthy false / week | loss caught |
|---|---|---|
| F1 | 0.009 | 0.552 |
| R1d | 0.020 | 0.841 |

References: F2's flat false alarm is 0.07-0.08 and its burst false alarm 0.39-0.44. F3's flat
false alarm is 0.32-0.46, which is the RED plant. W6 (the record): F1 and R1d flag nothing on
stage 1, stage 3 or the ruling's example, while F2 and F3 flag the same weeks as step 1.

**What this says, stated without re-deciding it.** On these worlds R1d is BETTER than F1 on
every other measure:
- about half the flat false-alarm rate at λ ≥ 4;
- about half the burst false alarm;
- more declines caught;
- 0.84 against 0.55 on a losing stock.

It catches more held steps everywhere, but not by the +0.20 margin chosen a priori at λ 4 and 6.
**The pre-registered rule says KEEP F1, and that stands.** Lowering the margin now would be
fitting the gate to the result, an uncounted trial (break-test item 4).

**What goes to Hussain on Q1:**
- F1 stays as built, by the pre-registered verdict.
- R1d is recorded as a candidate that beat F1 on four of five clauses and missed the fifth's
  margin.
- If he wants R1d considered, that is a NEW pre-registration with its own reasoned margin,
  counted as a second trial. It is never a re-read of this run.
- Separately, whatever rule stands, stage 2 cannot be read until CL-817 is built.

**The scenario-coverage check:** every step-1 break has a world, and each world returned a
measurement on every seed. Nothing the research covered is missing. NIST's CUSUM was dropped
in step 3 for its new numbers, so it is a dropped option, not an unsimulated one.

### The redo's recommendations, all eight (for Hussain through amos-assistant, one by one)

| Q | Recommendation | Moves the built behaviour? |
|---|---|---|
| Q1 CL-683 (b) | **Keep F1**, as built (step 4b). R1d is recorded as a candidate. | no |
| Q2 CL-683 (c) | Votes as built. **A tie is broken by its rows' own loci (V6)**, then estate. Add `scripts/run_live_loop.py` to stage 3. Name the no-vote clusters in the dispatcher's line. | yes: the share 0.478 → 0.497 |
| Q3 CL-684 (a) | Unread blocks, as built, **plus a `readings:` list** by which his reading reaches the code. | yes: a new route; nothing graduates by itself |
| Q4 CL-684 (b) | The B1 screen as built, **plus single-class counting at the moment a function is put to him**. | yes: at the graduation ask only |
| Q5 CL-684 (c) | C1 as built (RULED first-change). An unread waits for his reading. The 1-in-5 sampling limit is stated: 5/p items. | no |
| Q6 CL-684 (d) | `version` stays 1, with one line saying no reader reads it. | a comment only |
| Q7 CL-755 | Zero tolerance as built. The false refusal it caused was CL-820, fixed at the source. | no |
| Q8 CL-755 | **G4**: refuse as built, AND write the healed blob and print the exact `--blob` line. | yes: the refusal path |
