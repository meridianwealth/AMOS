# R-CL1302-1: staged adoption (require the shadow at adopt? partial adoption?)

Session A10, worktree wt-A10, F119-S28-RELEASE-FLOW / CL-1302, 2026-12-21.
The row's built half (the shadow on request, `tools/rollback_drill.py run --candidate`, and the nightly
`HC.release.rollback`) is in `research/R-CL1302-CL1303-release-pair-and-rollback-drill.md` and addendum 1785.
This note is the four steps for the half that note left open, because it changes WHEN a release reaches the
loops. Under the row that is Hussain's call.

**The question put to the sitting.** Should `adopt` change? Three ways it could:
- require the candidate-against-current shadow before it acts;
- print that shadow without requiring it;
- move the loops in stages instead of all at once.

Each option below is broken on our stores first (step 1). Then come the sources (step 2), the refined set and a
recommendation (step 3), and a pre-registered simulation (step 4).

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

Measured on this tree against the LIVE root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` (read-only there)
with `research/cl1302/measure_step1.py --on 2026-12-21`. The record is
`artifacts/cl1302_staged_adoption/step1_2026-12-21.json`. Derived from data, with the stores named on each line.

**The measurements.**

- **M1, every recorded one-pass run** (`artifacts/release_inventory/`). There are four:
  - 2b96bbe, 2026-10-17, hermetic: 11 loops, 860 s of loop time;
  - b88fad4, 2026-11-11: 14 loops, 1,054 s;
  - 9af1181, 2026-11-19: 15 loops, 1,079 s;
  - 784e31a, 2026-11-20: 15 loops, 1,305 s.
  - None exists for r20261207-0ba5bb7, the release adopted 2026-12-08. The times are loop time only; the
    estate copy each run makes is extra and is not in the record.
- **M2, the built `rollback_drill.compare` over each consecutive recorded pair.** `OTHER_FAILS` (the second
  release fails a loop the first runs) occurs **0 times in 3 pairs**.
  - 2b96bbe to b88fad4: 9 SAME_OK, 3 MISSING_IN_BASE (loops added) and 2 BASE_FAILS (regime and venue_fees
    were failing under the OLDER release).
  - b88fad4 to 9af1181: 13 SAME_OK, 1 added (bar_loop), and shared_watch SAME_FAIL (`exit 2` under both).
  - 9af1181 to 784e31a: 14 SAME_OK and shared_watch SAME_FAIL. **784e31a was the NO-GO candidate** (CL-960,
    CL-903). Its red was a test in the release review, not a loop. A shadow would have read it all clear.
- **M3, an error the exit code cannot see.**
  - The 2026-10-17 run fell inside CL-459 (the fabric's presence refresh raised on every cycle from 2026-10-08).
  - In that run, the fabric's one pass ended `exit 0`, and `ends_well` reads that as true.
  - The pass's own tail carries `presence_refresh_error`.
  - The fabric writes the failure onto its progress row ("loud, never fatal") and exits cleanly.
- **M4, the adopts** (`data/governance/release_acts.jsonl`).
  - There are five adopt acts on four releases: 10-29 (ADD-975), 11-11 (ADD-1130), 11-19 (ADD-1325, twice,
    around the accidental rollback, seq 10, by `<reason>`) and 12-08 (ADD-1651). Each cites Hussain's
    addendum.
  - The gaps are 13, 8 and 19 days. CL-844 records the 11-11 to 12-08 gap as a real cost: Stage-1 fixes "dark
    to the standing loops".
  - `releases.json` holds `current`, `previous`, `history` and `releases_dir`: ONE current release.
- **M5, the one loop fault on record that an adoption caused: CL-1155.**
  - The new creation outcome kind (F198) first reached `data/loop_state/bg_progress.jsonl` at row 533327,
    `2026-12-08T16:53:15Z`, run `bg-20261208T164530Z-55956`. That was eight minutes into the creation loop's
    first run on r20261207-0ba5bb7.
  - The fabric's `presence_refresh_error` naming that kind is on **247 cycles (246 at the first run the same afternoon; the store grows each cycle) of
    `data/prospecting/loop_progress.jsonl`, every one tagged `release: r20261207-0ba5bb7`**. The first is on
    2026-12-08 and the newest (the store's last row) on 2026-12-21: the fault is still on the live loops today.
  - `adaptive_apex/prospecting/presence_seeding.py` is **unchanged between 9af1181 and 0ba5bb7**
    (`git diff --stat` empty). The writer moved; the reader did not.
  - This is the third occurrence of the mechanism, after CL-459 and CL-839: new writer code meets old reader
    vocabulary on a shared store.

**The options, each broken alone.**

| Option | What it is | Breaks measured on our stores |
|---|---|---|
| **O1** status quo | the shadow exists on request (`run --candidate`); `adopt` neither requires nor prints it | **B1a:** nothing reads a candidate against current before the switch unless someone asks, and nobody has: M1 holds no record for 0ba5bb7. **B1b:** the one adoption fault on record (M5) was found by an audit reading on 2026-12-09, a day later, not by any release mechanism. CL-1248's loop-error reader (6732bd96, PROVISIONAL, not yet on a release) would now page it, but as a loop fault. Nothing would tie it to the adoption. |
| **O2** `adopt` refuses without a fresh candidate-against-current shadow | the built exit-code compare made a precondition of `adopt` | **B2a, it would not have caught the fault on record.** The fabric exits 0 with the error on its row (M3), so the verdict reads SAME_OK. And M5's trigger needs the creation loop to write the new kind first: the first such row came 8 minutes into a live run, while a creation pass in the shadow is cut at 180 s (M1: `terminated at budget` in all four runs). **B2b, recall on record is 0 of 1, and the precision evidence is empty:** OTHER_FAILS appears 0 times in 3 pairs (M2), including the NO-GO 784e31a. **B2c, cost:** about 18 to 22 minutes of loop time per release (M1), so twice that per pair, plus the copy. That runs on the one host the live loops use (the 14 loops killed on 2026-12-14, CL-1462, and the commit exhaustion that ended in the 2026-12-17 reboot, CL-1467). **B2d, it lengthens a lag already logged as a fault** (CL-844: adoption gaps of 8 to 19 days, M4). **B2e, it changes `tools/release.py adopt`, which is held by A4 (F118).** That is a sequencing fact, not a break of the idea. |
| **O3** `adopt` prints the pair, does not refuse | the same compare, advisory | **B3a, false assurance:** on the record it would have printed "all SAME_OK" before the one adoption that broke a loop (B2a). An all-clear that cannot see the fault class on record reads as evidence. Its words would have to say "exit codes of one pass on a copy". **B3b:** same cost as B2c whenever it is run; if a stale record is printed instead, the CL-1303 staleness rule applies (a record counts only on or after the current adoption). **B3c:** with no record for 0ba5bb7 (M1), it would print "no shadow" on every adopt until someone pays B2c. |
| **O4** partial adoption (a canary loop set first, the rest after one work unit) | two releases running at once, by loop | **B4a, the state model has one `current`** (M4). `daemon_manager.release_action` replaces any loop that runs "OTHER code than this release". A canary needs two current releases and a per-loop map: a new release model, not a flag. **B4b, it would not have contained M5.** The fault crossed through a shared store: the canary is the WRITER (creation), the victim is the READER (fabric), and the reader's code is the same in both releases. Creation-first produces CL-1155 exactly. Fabric-first catches nothing, because the new kind is not written yet. **B4c, it MAKES the class on record more likely:** mixed versions writing and reading one store at once is the M5 mechanism held open for the whole stage. **B4d:** there is one host and no traffic to split, so the canary's "small blast radius" is not small. Every loop shares `data/`. |
| **O5** post-adoption attribution (named here, broken here) | when a loop opens a recorded-error run, or ends unwell, after an adopt, before any clean cycle on the new release, the reading names the adoption and points at `HC.release.rollback`'s readiness | **B5a, it would have caught M5:** the error rows carry `release: r20261207-0ba5bb7` (M5), and CL-1248's `open_error_run` reads them. The attribution is a join on a field the rows already carry. **B5b, it depends on CL-1248**, which is PROVISIONAL (R-CL1248-1) and not yet on a release. **B5c, it acts AFTER the switch:** a fault is live until it is read (M5: found by an audit a day after the adopt, and still failing 13 days later on 2026-12-21). Attribution shortens time to cause, not time to detect. **B5d, the risk of duplicating a module:** CL-1248 already pages per episode. O5 adds only the adoption join and the rollback pointer, and it must reuse `loop_error`, not re-read the ledgers. **B5e:** is "a run that opens after an adopt" a new number? Only if a window is chosen. Keyed on the event (the first cycle tagged with the new release), it is not. |

**What step 1 settles before any source.**
- O2 and O3 read the wrong signal for the only fault class on record. They would have to read the loops' own
  recorded errors, not exit codes, to see it (M3).
- O4 is a new release model, and it holds open the very mixed-version state that produced M5.
- O5 is the only option that reads the fault on record. It works after the switch, not before.

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

Gathered 2026-12-21 by a research-leg reader that A10 briefed with the question and step 1's three findings
(the new writer meeting the old reader, a shadow that compares exit codes reading all clear, and mixed versions
under a canary). **How the text was read:** WebFetch could not parse the three PDFs, so their full text came
through the r.jina.ai text renderer, a third party. The quotes are as that renderer returned them, and were not
checked character by character against the PDFs.

**Grading.** None of the peer-reviewed sources has an independent replication that was fetched. Addendum 411's
**A** needs replication, so each is graded **"peer-reviewed, not replicated"**. That sits below A: it shapes
the decision, and no option is decided on it alone.

| # | Source (full text) | Grade | Quotes, verbatim as fetched | What it does not cover |
|---|---|---|---|---|
| S1 | Zhang et al., "Understanding and Detecting Software Upgrade Failures in Distributed Systems", SOSP 2021, https://www.cs.purdue.edu/homes/yonglezh/pub/upgrade-sosp21.pdf | peer-reviewed, not replicated | "About two thirds of upgrade failures are caused by interaction between two software versions"; "60% of incompatibility is centered on persistent storage data, while 40% is centered on network messages"; "Sometimes (18 cases), the symptom only occurs during the period of rolling upgrade"; "The majority (63%) of upgrade bugs were not caught before code release"; existing upgrade testing "only runs test cases against a single version of the system"; "Most (70%) upgrade failures have easy-to-observe symptoms like node crashes or fatal exceptions"; HDFS-15624 "added a new storage type NVDIMM in the middle of the enum class"; remedies "insert version IDs in any data that is written to storage", "pad the enum class with enough placeholder values" | 123 failures in 8 open-source multi-node systems, taken from public bug trackers. Not one host, not loops sharing JSONL. Its "easy-to-observe" means a crash or a fatal exception, and a caught error that exits 0 is outside that wording |
| S2 | Gunawi et al., "Why Does the Cloud Stop Computing?", SoCC 2016, https://ucare.cs.uchicago.edu/pdf/socc16-cos.pdf | peer-reviewed, not replicated | "UPGRADE is one of the largest root causes (16%)"; "a code push which behaved differently in widespread use than it had during testing"; "only 40% outage descriptions reveal root causes" | 597 public outage reports, 2009-2015, so subject to reporting bias. Its UPGRADE also counts hardware |
| S3 | Li et al., "Gandalf: An Intelligent, End-To-End Analytics Service for Safe Deployment in Cloud-Scale Infrastructure", NSDI 2020, https://www.usenix.org/system/files/nsdi20-paper-li.pdf | peer-reviewed, not replicated. Authored by Microsoft about its own Azure | "a simple change in one service, while causing no failure in that service, might break the contract with another service"; staged rollouts "may also miss latent issues such as memory leaks that happen hours after a rollout"; "92.4% precision and 100% recall" (data plane) | Millions of nodes. Its spatial correlation needs many hosts. The figures are self-reported |
| S4 | Google SRE Workbook, "Canarying Releases", https://sre.google/workbook/canarying-releases/ | **B**: Google sells cloud services, and its canary analysis is in-house | "Traffic teeing also doesn't adequately identify risk in stateful systems"; "The canary population and the control may share backends, frontends, networks, data stores"; "canary deployments are time-limited by design"; "you won't be able to detect all release-related defects until real traffic is hitting the service" | Assumes a large request population to split. Gives no figures |
| S5 | Google SRE Book, "Introduction", https://sre.google/sre-book/introduction/ | **B** (Google, as S4) | "SRE has found that roughly 70% of outages are due to changes in a live system" | **The figure is unsourced on the page** (no data, period or method), so it is not leaned on |
| S6 | Hilton, "CRE life lessons: practicalities of dark launching", Google Cloud Blog, 2017, https://cloud.google.com/blog/products/gcp/cre-life-lessons-practicalities-of-dark-launches | **B/C** (Google Cloud sells cloud; guidance with no measurement) | "A service with queries that mutate backend storage is far less easy"; disabling mutations "means that you're not getting a full measurement of the dark launched service" | Request-driven services. No recall figure |
| S7 | Fowler, "TolerantReader", 2011, https://martinfowler.com/bliki/TolerantReader.html | **C** (an essay with no measurement; Thoughtworks, a consultancy) | "be as tolerant as possible when reading data from a service"; "allow the provider to make any change that ought not to break your code" | No evidence of how well it works |
| S8 | Sato, "ParallelChange", 2014, https://martinfowler.com/bliki/ParallelChange.html | **C** (as S7) | "also known as expand and contract"; "during the migrate phase the supplier has to support two different versions"; "If the contract phase is not executed you might end up in a worse state than you started" | No measurement |
| S9 | Kubernetes, "Version Skew Policy", https://kubernetes.io/releases/version-skew-policy/ | **C** for efficacy (a vendor's policy for its own tool, not evidence) | "kubelet must not be newer than kube-apiserver" | Describes practice, not whether it works |

**Not used:**
- UpFuzz, NSDI 2026 (https://www.usenix.org/conference/nsdi26/presentation/han): **abstract only, NOT USED**.
- Liu et al., HotOS 2019, "What bugs cause production cloud incidents?": the PDF was not reached. **NOT USED.**
- A secondary talk summary of S1: **NOT USED**, superseded by S1 itself.
- Vendor pages on shadow traffic: **NOT USED** (C, selling the product).

**The sources that argue the other way.**
- S1 and S3 both argue against partial adoption (O4). In S1, mixed versions are a fault trigger in their own
  right: 18 of 123 cases appeared only during a rolling upgrade, and 60% of incompatibilities sit on persistent
  data. In S3, a change that breaks *another* component escapes a canary that watches only the changed one.
- S4 and S6 argue against a shadow as the gate (O2 and O3): it is weak exactly where state is shared or
  written.
- S1 also argues that the single-version testing which O2 and O3 would make a precondition misses the
  between-versions class.

**What the sources add to step 1 (each is read against our scope; none decides alone).**
- **For O2/O3:** S1's "single version" finding and S4/S6's statefulness caveat agree with B2a and B3a,
  measured here. S1's "easy-to-observe" class is crashes and fatal exceptions, and **our one fault on record is
  neither** (a raised error, recorded, exit 0, M3). That is A10's inference, not a source's: no fetched source
  measures a shadow's recall on a logged-and-continued error.
- **For O4:** S1's 18 rolling-upgrade-only cases and S3's contract break across services are the literature's
  form of B4b and B4c. S4's shared data stores weaken the comparison between canary and control. Every loop here
  shares `data/` (B4d).
- **For O5:** S3 shows that attributing incidents to a rollout works at scale (high self-reported precision
  and recall). Its spatial leg needs many hosts, which we lack. **On one host only the temporal leg is left**,
  which is O5's key: the first cycle tagged with the new release (B5e). S2 and S5 put change among the largest
  causes of outages (S5 unsourced, so S2's 16% carries it).
- **A reader-side remedy step 1 did not name (O6), surfaced here:** S1's peer-reviewed remedies are version
  IDs in stored data and enum placeholders. S7 and S8 (C) give the tolerant reader and expand-contract. All act
  on the READER of a shared store, where M5's mechanism sits, and not on the adoption act. Step 3 breaks O6 on
  our stores before any recommendation leans on it. S8 states its cost: an expand never contracted leaves
  things worse than before.

**Owed before this is READY.** The note was first committed 2026-12-21, after `refetch_record.OBLIGATION_FROM`.
R1 therefore owes a clean re-fetch verdict for each source row above. That is a checker spend, asked for
through amos-assistant, and it is not covered by addendum 1798's nine.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

Steps 1 and 2 are both landed (d23dc5cf, 673c148e) before this section. Two new facts were measured on the
live root on 2026-12-21, because the refined options needed them.

- **M6, the release tag on the loops' own ledgers.** `loop_stages.LOOPS` names three standing loops.
  - The newest rows of the tester (`data/tester/loop_progress.jsonl`) and the fabric
    (`data/prospecting/loop_progress.jsonl`) both carry `release: r20261207-0ba5bb7`.
  - **Creation's ledger (`data/loop_state/bg_progress.jsonl`) carries no `release` field on any row**: a count
    of `"release"` over the file returns 0. Its rows carry `t`, `run_id`, `outcome` and the other fields only.
- **M7, the adopt act's time.** The adopt acts in `data/governance/release_acts.jsonl` stamp `t` as a DATE only
  (seq 14: `"t": "2026-12-08"`, kind `release_adopt`). A row written on the adopt day cannot be placed before or
  after the switch from that record.
- **M8, the one fault class on record is already guarded at BUILD time, narrowly.**
  - CL-1155 is FIXED PROVISIONAL at 1973bd47 (R-CL1155-1, addendum 1662).
  - `tests/test_cl1155_presence_vocabulary.py` carries a writer contract: every cell outcome `mark()` can write
    must classify in the fabric's presence vocabulary.
  - 1973bd47 is **not in 0ba5bb7** (`git merge-base --is-ancestor` false), which is why M5's fault is still live.

**The refined options.**

| Option | Refined form | Breaks left |
|---|---|---|
| O1 | unchanged: the shadow on request | B1a and B1b stand. Nothing ties a post-adopt loop fault to the adoption |
| O2 | rejected | B2a (blind to the class on record, exit 0, M3), B2b (recall 0 of 1, precision evidence empty), B2c and B2d (cost and lag on the one host, CL-844). S1, S4 and S6 agree. **Not curable inside O2:** reading recorded errors instead of exit codes would still miss M5, because the trigger came 8 minutes into a live creation run and the shadow's creation pass is cut at 180 s (M1) |
| O3 | kept only as WORDING: when `run --candidate` is run, its printout says "exit codes of one pass on a copy; recorded errors and cross-loop vocabulary are not read" | B3a is cured by the words. B3b and B3c do not arise, because nothing runs or prints it at `adopt` |
| O4 | rejected | B4a (one `current`, a new release model), B4b and B4c (it holds open the mixed-version state M5 came from). S1 (18 of 123 rolling-upgrade-only failures) and S3 (cross-service contract breaks escape a canary) agree |
| **O5'** | **post-adoption attribution, keyed on the event**: when `loop_error.open_error_run` finds an open run on a loop, and that run's first row is on a release adopted later than the loop's last clean row, the reading (and `alerts.rules.loop_recorded_error`'s page) names the adoption and points at `HC.release.rollback`'s readiness. **Creation's progress rows gain the `release` field** that the tester and fabric already write (M6), so the join is on a field and never on a time | see below |
| O6 | the reader/writer vocabulary contract (S1's remedy, S7/S8's tolerant reader) | **It is not an adoption mechanism.** It acts at build time, and for the class on record it already exists (M8). A tolerant reader that skips an unknown kind would be WRONG here: `presence_seeding` raises on purpose, because its pre-registration enumerates the kinds and a silently skipped kind would bias the count. So the contract, not tolerance, is the fit. Generalising it from one vocabulary to every shared store is a separate gap (a census of writer kinds against reader vocabularies). It is named here as a candidate row and is not part of this ruling |

**O5', its breaks and how each is closed.**
- **B5b, it depends on CL-1248 (PROVISIONAL R-CL1248-1).** Closed by stating it: O5' only adds a join to
  `loop_error`'s reading. If Hussain reverts R-CL1248-1, O5' goes with it, and a test pins that it reads
  nothing that `loop_error` does not.
- **B5c, it acts after the switch.** Not curable, and stated: it shortens time to cause, not time to detect. M5
  went 13 days from adopt to today with the fault live. With O5' the first page would have named
  r20261207-0ba5bb7 and the rollback readiness on the day.
- **B5d, a duplicate module.** Closed: O5' re-reads no ledger. It reuses `open_error_run`'s run and the
  `release` field on the run's rows.
- **B5e, a new number?** Closed: the key is an event (the release on the run's first row against the release
  on the last clean row before it). It has no window and no count. `loop_error`'s own RUN_FLOOR, already
  provisional under R-CL1248-1, is unchanged.
- **B5f (new, M6 and M7): creation's rows carry no release, and the adopt act is dated to the day only.** A
  join by date would mis-attribute an adopt day's earlier failures. Closed by the writer change above: creation
  tags its rows as the tester and fabric do, so every loop in `LOOPS` is joined on a field. A pinned test fails
  if a loop in `LOOPS` writes a row without `release`.
- **B5g (new): a fault that starts on a release but is not caused by it** (a vendor outage the day after an
  adopt) is attributed to the adoption. Not curable by the join. It is mitigated by wording: the page says
  "first seen on release X, adopted D" and offers rollback readiness, never "caused by X". S3's
  temporal-correlation leg has the same limit, and S3 adds spatial evidence, which one host cannot have.

**The seven-item break-test, on O5'.**
- **Reused holdout:** none. Nothing is fitted.
- **Hindsight labels:** M5 is the only labelled case, and it shaped the option. Step 4's gate therefore plants
  cases that M5 is not: a pre-existing fault crossing an adopt, a fault on the adopt day, and a clean adopt.
- **Small N per cell:** recall on the record is 1 of 1. That is stated as N = 1 and not read as a rate.
- **Uncounted trials:** one trial, this one.
- **Cost differences:** none at adopt. A tag field per creation row is a few bytes.
- **A settled ruling it re-opens:** none. The ruled adopt act (ARCH-06 §28, addendum 932) is untouched, and
  `HC.release.rollback` (addendum 1785) is pointed at, not changed.
- **An existing module it duplicates:** `loop_error` (reused, not duplicated) and the CL-1155 writer contract
  (O6, not touched).

**Recommendation: O5', with O3's wording on the shadow when it is asked for; O2 and O4 rejected; O1 otherwise
unchanged.** The reason: O5' is the only option that reads the one adoption fault on record (M5), and it does so
on a field the loops already write, or (creation) will write. It needs no new number and no new release model.
It does not change WHEN a release reaches the loops, which is the part of CL-1302 that is Hussain's: the
ruling asked of him is to leave `adopt` as it is (no shadow required, no partial adoption). O6's general census
is named as a candidate row, not decided here.

Step 4 pre-registers a gate that replays planted adopt timelines through `open_error_run` with the O5' join
before anything is built.

## 4. Step 3 restated: O5's key corrected after M9

**Four-step: step 3 of 4, restated** (the section above stands, struck in its key only, as follows).

**M9, measured 2026-12-21 on `data/prospecting/loop_progress.jsonl` (live root).**
- Row 2401 is the fabric's last on r20261118-9af1181.
- Row 2402 is the first on r20261207-0ba5bb7, and it is **clean**.
- The error run begins at row 2403, the second cycle on the new release, because creation had not yet written
  the new kind.

**The break this finds in step 3's O5'.** Step 3 keyed the attribution on *"that run's first row is on a release
adopted later than the loop's last clean row"*. ~~a release adopted later than the loop's last clean row~~
**On M9 that key MISSES M5**: the last clean row before the run (2402) is already on the new release. Step 3's
own break-test listed "Hindsight labels: M5 is the only labelled case" and still did not replay the key on
M5's rows. That is drill step 14 skipped at step 3, and it is named here.

**O5'', the corrected key, still an event and still with no number.** An open error run on a loop is
attributed to an adoption when:
- its first row is on release R, the newest adopted release; and
- the loop has had **no earlier open error run whose first row is on R**.

That is, it is the loop's first error episode on the new release, however many clean cycles came before it.

**How O5'' behaves on each case:**
- **M5:** the first episode on 0ba5bb7 is attributed.
- **A fault running when an adopt lands** keeps its first row on the old release, so it is not attributed.
  That is correct: it predates the adopt.
- **The over-attribution (B5g) is bounded to one episode per loop per release**, with no window. A second
  episode on the same release is not attributed.
  - What this costs: if a later episode is the adoption's real fault and the first was not, the page names the
    adoption on the wrong episode.
  - The wording carries this: "first error episode on release X (adopted D)", never "caused by X".
- **B5f stands as step 3 closed it.** Creation's rows gain `release`, so the join is on a field for all three
  loops.

**The seven-item break-test, re-run on O5''.** It is unchanged from step 3 except hindsight labels. M5's own rows
are now replayed (M9). Step 4's gate plants the four cases M5 is not:
- a fault crossing an adopt;
- a clean adopt;
- a second episode on one release;
- a first episode many clean cycles after the adopt, which is attributed, and the cost is stated.

**Recommendation (restated): O5'' with O3's wording on the shadow when it is asked for. O2 and O4 are rejected,
and O1 is otherwise unchanged.** The reasons are step 3's. The key is corrected so that the one fault on record
is read.

## 5. Pre-registration of the R-CL1302-1 gate (2026-12-21, A10; before the gate exists)

**Four-step: step 4 of 4, pre-registration.** Steps 1, 2, 3 and 3-restated landed at d23dc5cf, 673c148e,
c49536d5 and e9f02046, all before this section.

**Gate:** `scripts/mc_cl1302_adopt_attribution.py`. It is committed ALONE after this section and before its
results. It builds nothing in `adaptive_apex/`. It carries O5'' as a pure function of a ledger's rows, and it
uses the BUILT `adaptive_apex/health/loop_error.open_error_run` to find each open run.

**R24 literal** (chosen a priori): `{"N": 400, "SEEDS": (1302, 20261221), "CYCLES": 60, "ADOPTS": (1, 3),
"K_MAX": 5, "RUN_LEN": (3, 8), "P_CROSS": 0.3, "P_INDEP": 0.4}`.
- **K_MAX:** the most clean cycles on a new release before its adoption fault opens. M9 measured 1; 5 leaves
  room for a loop slower than the fabric.
- **RUN_LEN:** starts at 3, `loop_error.RUN_FLOOR`, the shortest run the built reader caps or pages.
- **P_CROSS and P_INDEP:** chosen a priori so that every case occurs in every seed. Neither is a rate measured
  on the stores, because the stores hold one adoption fault.

**World.** Each world is one loop's ledger of CYCLES cycles. Each row carries `release` (the release in force)
and `cycle_on`.
- A world has ADOPTS adopts, at distinct cycles drawn uniformly, so the release changes there.
- **Adoption fault (plants):** after one adopt, chosen uniformly, a run of RUN_LEN error rows opens k clean
  cycles after the switch, with k uniform on 0..K_MAX.
- **Crossing fault:** with probability P_CROSS, a run opens on the old release 1 or 2 cycles before another
  adopt and continues across it.
- **Independent fault:** with probability P_INDEP, a run opens at a uniform cycle with no tie to any adopt.
- Runs never overlap. A clean row separates any two. Each world records the truth of every run: its kind, its
  release at onset, and whether it is the loop's first run on that release.

**Looks.** After every row the gate writes the ledger so far to a temporary file. It calls `open_error_run` on
that file and, if a run is open, applies O5'' once per run, at that run's first look.

**Arms.**
- **C1, plants:** every adoption fault that is the loop's first run on its release is ATTRIBUTED, at its first
  look.
- **C2, crossing:** no crossing fault is attributed. Its onset row is on the old release.
- **C3, second episodes:** no run that is not the loop's first on its release is attributed, whatever its kind.
- **C4, stated costs, reported and not scored:**
  - (a) independent faults attributed because they were a release's first episode (B5g);
  - (b) adoption faults missed because an independent fault took the release's first episode.
- **C5, module:**
  - On every look, `open_error_run`'s run (its length and `onset_offset`) equals the world's truth for the open
    run.
  - The O5'' verdict computed from the module's run equals the one computed from the world's rows.
- **C6, discrimination and replay:**
  - Step 3's superseded key, O5', misses at least one C1 plant per seed (k >= 1). That proves C1 is not passing
    on worlds where both keys agree.
  - **Live replay:** the fabric's rows 2395..2410 of `data/prospecting/loop_progress.jsonl` are copied read-only
    into a temporary file. On them O5'' attributes the run that opens at row 2403 to r20261207-0ba5bb7, and O5'
    does not.

**Pass:** on both seeds, C1 is 100%, C2 is 0, C3 is 0, C5 is 100% of looks, C6 is > 0, and the live replay is
attributed by O5'' and not by O5'. C4 is reported with its counts. **Anything less is a FAIL.** On a FAIL the
recommendation goes back to step 3, and nothing is built.

**What a PASS licenses.** The build of O5'' as stated in section 4: the join in `loop_error` and its two
consumers, and creation's rows gaining `release`. It goes to Hussain as R-CL1302-1, with the ruling asked of
him being to leave `adopt` unchanged.

## 6. Results of the R-CL1302-1 gate (pre-registration a123b8d8, gate 3541217c, 2026-12-21)

`py -3.14 scripts/mc_cl1302_adopt_attribution.py --out artifacts/cl1302_staged_adoption/gate_run.json`:

| Seed | C1 attributed / plants | C2 crossing attributed | C3 second episodes attributed | C4a independent firsts attributed | C4b plants not first | C5 agree / looks | C6 O5' missed plants | Pass |
|---|---|---|---|---|---|---|---|---|
| 1302 | 399 / 399 | **35 of 56** | 0 of 67 | 100 | 1 | 24000 / 24000 | 322 | **no** |
| 20261221 | 400 / 400 | **32 of 53** | 0 of 64 | 97 | 0 | 24000 / 24000 | 316 | **no** |

Live replay, fabric rows 2395..2410: the run opens at row 2403 on r20261207-0ba5bb7. **O5'' attributes it and
O5' does not** (pass).

**GATE RED, on C2 alone, on both seeds.** By the pre-registered rule this is a FAIL, the recommendation goes
back to step 3, and **nothing is built**.

**What the RED shows, read without changing the criterion.**
- **C2 as registered contradicts C4(a).** A crossing fault opens on the OLD release, before the adopt it
  crosses. At its first look the old release IS the newest. If it is the loop's first run on that release, it
  is exactly C4(a)'s independent-first case (B5g), and O5'' attributes it to the release it started on.
- By O5''s definition the release named is the onset row's, so the attribution names the OLD release and never
  the adopt the fault crosses. The gate did not record the named release per run, though, so **"never the
  crossed adopt" is read from the code (`o5pp` returns on `rows[onset]["release"]`), not measured**.
- The pre-registration's error was mine at step 4: C2 should have been stated against the adopt crossed, not
  against any attribution. Drill step 14 was skipped again, on the gate's own arms, and that is named here.
- **What did pass:**
  - C1: every adoption fault that was the first episode on its release was attributed (799 of 799).
  - C3: no second episode was attributed.
  - C5: the built `open_error_run` agreed with the world's truth on all 48,000 looks.
  - C6: O5' missed 638 plants.
  - The live replay passed.
- **The cost B5g is now visible in planted worlds:**
  - every independent fault that was a release's first episode (100 and 97);
  - about 60% of crossing faults.
  - The rates come from the a-priori P_INDEP and P_CROSS, **not from the estate**, and are not read as the
    estate's rate.

**Next (not in this act):**
- Step 3 is restated. It must decide whether O5'' should name the release only when the run opens on the
  release in force at its first look AND the adopt of that release is the newest act in
  `data/governance/release_acts.jsonl`. That is the same thing in a single-history world, so the real choice is
  whether B5g's cost is acceptable as wording.
- If a second gate run follows, it is a SECOND counted trial with its own pre-registration. Its C2 is stated
  against the adopt crossed, and the per-run named release is recorded.
- R-CL1302-1 is NOT READY to present.

## 7. Step 3 restated after run 1: B5g's cost carried as wording; the release named is the onset row's

**Four-step: step 3 of 4, restated after run 1** (sections 3 and 4 stand; this section restates the
recommendation in the light of section 6).

**What run 1 settled.**
- O5'''s key reads the one fault on record. The live replay passed.
- It attributes every adoption fault that is the first episode on its release (C1, 799 of 799).
- It never attributes a second episode (C3).
- It agrees with the built reader on every look (C5).
- What it costs is B5g. A release's first error episode is named against that release, whatever its cause: 100
  and 97 independent firsts, and the crossing faults that opened on the old release.

**The decision, refined.** Two ways to cut the cost were considered and each is broken here:
- **(i) Require a clean cycle on R before the onset.** This misses M5: row 2402 was clean, but M5's key is the
  first episode however many clean cycles come before it, and a k = 0 adoption fault has none. Broken: it
  loses C1's k = 0 plants by construction.
- **(ii) A window after the adopt.** This is a new number in a decision path (step 1, B5e). Broken.

**So the cost stays, and is carried by the WORDING the page already owes (B5g):** "first error episode on
release X (adopted D); rollback readiness: ...", never "caused by X". The release named is always the onset
row's release. A fault that crosses an adopt therefore names the release it started on, never the one it
crosses into. That is the property run 1's C2 should have tested.

**Recommendation (restated after run 1): O5'' unchanged, with the wording above; O3's wording on the shadow when
asked for; O2 and O4 rejected; O1 otherwise unchanged.** A second, counted trial (section 8) tests the property
stated here, and records the release named on every attributed run.

## 8. Pre-registration of the R-CL1302-1 gate, run 2 (2026-12-21, A10; before the run-2 gate exists)

**Four-step: step 4 of 4, pre-registration, run 2.** This is the SECOND counted trial on R-CL1302-1. Run 1's
pre-registration is a123b8d8 and its results are 4fa9f2c6, RED. Step 3 was restated at section 7, before this
section.

**Gate:** `scripts/mc_cl1302_2_named_release.py`. It is committed ALONE after this section and before its
results.
- It imports the world, `o5pp`, `o5p`, `write` and `live_replay` UNCHANGED from run 1's gate
  `scripts/mc_cl1302_adopt_attribution.py`, **pinned by git blob 3a2c51fc742457fe2f0056d870cbc4719125d350**.
  That gate is the gate under test; run 2's gate is the wrapper.
- R24, the worlds, the seeds and the looks are run 1's, with the same literal.

**Arms.**
- **D1 = run 1's C1:** every adoption fault that is a first episode is attributed, 100%.
- **D2, the corrected C2:** for every attributed run, the release named (the onset row's) equals the release in
  force at the onset. **No crossing fault names the release it crosses into.** Both are counted per run and
  must be 0 violations.
- **D3 = run 1's C3:** 0 second episodes attributed.
- **D4, reported and not scored:** independent firsts attributed, crossing faults attributed (to their own
  release), and plants that are not first. These are B5g's stated cost.
- **D5 = run 1's C5:** 100% of looks agree.
- **D6 = run 1's C6 and the live replay:** O5' misses > 0 plants per seed. The live replay is attributed by O5''
  and names r20261207-0ba5bb7.

**Pass:** D1 100%, D2 0 violations, D3 0, D5 100%, D6 as stated, on both seeds. **Anything less is a FAIL.** On
a FAIL, R-CL1302-1 goes to Hussain with both trials' results and the finding, and nothing is built.

## 9. Results of the R-CL1302-1 gate, run 2 (pre-registration 5b4861f1, gate 128a7d82, 2026-12-21)

`py -3.14 scripts/mc_cl1302_2_named_release.py --out artifacts/cl1302_staged_adoption/gate_run2.json`. It
imports run 1's gate unchanged (blob 3a2c51fc, as pinned).

| Seed | D1 attributed / plants | D2 attributed runs | D2 named ≠ onset release | D2 crossing named the release crossed into | D3 second episodes attributed | D4 independent firsts / crossing (own release) / plants not first | D5 agree / looks | D6 O5' missed | Pass |
|---|---|---|---|---|---|---|---|---|---|
| 1302 | 399 / 399 | 534 | 0 | 0 | 0 of 67 | 100 / 35 / 1 | 24000 / 24000 | 322 | yes |
| 20261221 | 400 / 400 | 529 | 0 | 0 | 0 of 64 | 97 / 32 / 0 | 24000 / 24000 | 316 | yes |

Live replay, fabric rows 2395..2410: the run opens at row 2403 on r20261207-0ba5bb7. O5'' attributes it and
names that release; O5' does not.

**GATE GREEN on run 2**, the second counted trial. Every arm passed on both seeds, as pre-registered at 5b4861f1.
Run 1 (4fa9f2c6) stays RED on the record. Two trials are counted.

**What GREEN licenses** (section 8): the build of O5'', within the limits below.
- What is built:
  - the join in `adaptive_apex/health/loop_error.py`, and its wording in `loop_stages.cap_for_recorded_failure`
    and `alerts.rules.loop_recorded_error`;
  - creation's progress rows gaining `release`;
  - a pinned test that fails when a loop in `loop_stages.LOOPS` writes a row without it.
- The ruling asked of Hussain is to leave `adopt` unchanged: no shadow required, no partial adoption.
- B5g's cost stands as wording, measured in planted worlds only (D4). It is not an estate rate.
- O5'' depends on R-CL1248-1, which is PROVISIONAL, and goes with it if that is reverted.

**Simulation leg (drill step 13).**
- Two pre-registered trials: run 1 RED, run 2 GREEN.
- Each ran on a fixed seed (1302) and a fresh one (20261221).
- Plants: adoption faults with k = 0..5 clean cycles before onset.
- Healthy twins: crossing faults, independent faults and second episodes.
- The live replay covers the one case on record.
- Scenarios the research covered and the gate does not:
  - S3's spatial correlation (one host);
  - S1's network-message incompatibilities (no messages here);
  - latent faults that open after a release's first episode (D4's stated cost).

**Agreement:** the three legs agree that partial adoption (O4) and a required shadow (O2) do not fit:
- the code: one `current` release, the exit-code compare;
- the stores: M2, M3 and M5;
- the research: S1, S3, S4 and S6.

They also agree that the fault class on record is cross-loop vocabulary, already guarded narrowly at build time
by CL-1155's contract (M8). **They disagree on one point:** the literature's attribution (S3) rests on spatial
evidence that one host lacks. O5'' therefore rests on the temporal leg alone, and its cost (B5g) is carried by
wording, not removed.

## 10. Dated note, 2026-12-22 (A10): section 2's sources re-read in full under addendum 1833

Hussain's rule of 2026-12-22 (ledger addendum 1833) is that a source counts only on its full text. The re-fetch
record (`research/R-CL1302-1-staged-adoption.refetch.json`, 37105e5b) reads S1-S3 UNFETCHABLE and S4-S9
SUMMARY-ONLY. Section 2's quotes came through a third-party text renderer and were never checked against the
originals. **What was done:** A10 downloaded each of the nine sources raw from the URL in section 2's table. It
extracted the three PDFs' text with pypdf 6.16.1 and stripped the six HTML pages of tags. It then checked every
quote in section 2 as a substring of that text, after normalising whitespace, curly quotes and hyphenation at
line breaks. The files stay in the session scratchpad and are not committed. They are cited by sha256 prefix:

| # | File read in full | sha256 prefix |
|---|---|---|
| S1 | upgrade-sosp21.pdf (712,845 bytes) | 8423e86e48b3 |
| S2 | socc16-cos.pdf (343,133 bytes) | 6eeca365c795 |
| S3 | nsdi20-paper-li.pdf (1,250,985 bytes) | f95e1e4eda45 |
| S4 | canarying-releases page | 2129ec6fefdb |
| S5 | sre-book introduction page | 276ea6ea9a75 |
| S6 | practicalities-of-dark-launches page | ef1a3eaa23a1 |
| S7 | TolerantReader page | 879cb9668a0a |
| S8 | ParallelChange page | 4d958f564dc7 |
| S9 | version-skew-policy page | 2ed0255ccf75 |

**Result: 25 of 26 quotes are present verbatim. Three corrections follow, and none moves a finding, the
recommendation O5'' or the gate.**

- **S6, one quote is wrong by a word.** Section 2 has *"means that you're not getting a full measurement of the
  dark launched service"*. The page reads: "This is safe, but it does mean that you're not getting a full
  measurement of the dark launched service". The quote is corrected to that text. Its sense is unchanged. The
  page's byline is "August 12, 2017 Adrian Hilton".
- **S3's authorship is stated too narrowly.** Section 2 says "Authored by Microsoft about its own Azure". The
  author line names Microsoft Azure and Microsoft Research authors, plus one academic, Peng Huang of Johns
  Hopkins University. The self-report caveat stands, because the system and the figures are Azure's own. The
  full text also scopes "92.4% precision and 100% recall" to data-plane rollouts, as section 2 says, and gives
  "94.9% precision and 99.8% recall" for control-plane rollouts.
- **S1's single-version quote is attributed too broadly.** Section 2 has *existing upgrade testing "only runs
  test cases against a single version of the system"*. The full text's subject is narrower: "the
  state-of-practice testing framework [18] used by modern distributed systems only runs test cases against a
  single version of the system". The quote stands. The claim is about that framework, and is read with that
  scope.

**Scope claims checked against the full text:**
- S1: "123 real-world upgrade failures that were previously reported by users in 8 widely" used systems.
- S2: "597 unplanned outages that occurred within a 7-year span from 2009 to 2015", drawn from "headline news
  and public post-mortem reports".

**Grades are unchanged.** No source gained a replication on reading: S1-S3 stay "peer-reviewed, not
replicated", and S4-S9 keep their B and C grades. **Nothing in section 2 is NOT USED for want of text.** Nothing
was asked of amos-assistant, because every source was open-access and has now been read in full. This note does
not re-run the R1 checker: its record stands as a record of its own fetch.

## 11. The build (2026-12-23, A15; R-CL1302-1 RULED by Hussain 2026-12-22, ledger addendum 1863, "ys")

**What was ruled and is built:** O5'' with its wording, O3's wording on the shadow, adopt unchanged, depending on
R-CL1248-1. This section is the drill's build leg for CL-1302. Sections 1 to 10 stand as written.

**Route (R4), the claim with its file and quote.** `tools/release.py` line 52: adopt is *"current and previous
swap. Same mechanism, one word"*. Every loop takes a release at once, and nothing names a post-adopt loop fault
against the adoption. Step 6 (the ledger) answered: addendum 1863 ruled the shape. The defect claim stands as the
register row states it. The ruled remedy is attribution after the switch, not a gate before it.

**Check what exists (step 3).** The inventory was run with `--check` for attribution, rollout and canary, and
returns data canaries only (row CL-1302's own measurement, re-read). The join reuses existing modules and adds no
new reader:
- `loop_error.open_error_run` (CL-1248) is the run;
- `live_root.stamp_row` (CL-244) is the field;
- `live_root.release_state` is the adopt day, read as `rollback_drill.adopted_on` reads it;
- `HC.release.rollback` (CL-1303) is the readiness it points at.

**Differential (step 4).**
- (a) The gap is a missing GATE before the switch (O2, O4). Rejected by sections 1 to 3, with B2a: the fault on
  record exited 0.
- (b) The gap is a missing JOIN between a loop's own failure record and the act that changed its code.
- (c) The gap is creation's rows lacking `release`, so no join is possible for one of three loops (M6).

(b) and (c) are both true and both built. M9's replay separates (a) from (b): the shadow pass is cut at 180 s,
and M5's trigger came 8 minutes into a live run.

**Gap (step 5, R3).** Missing: a reading that says an open error run is the loop's first error episode on a
release, and points at the rollback. Today, without it, CL-1248 pages "LOOP RECORDING ITS OWN FAILURE" for the
fabric's run of 301 cycles since 2026-12-08. The page does not say that the run opened on r20261207-0ba5bb7's
adoption day, as its second cycle on that release (M9). Creation's ledger has no `release` on any of its 555,881
rows, measured 2026-12-23.

**Classification (step 6).** No money, venue order, universe or compliance change. No §51 or §46.3 amendment, no
append-only rewrite and no external send. No NEW NUMBER in a decision path: O5'' is an event key (section 4), and
it moves no outcome (the census cap is AMBER, attributed or not). Ruled, so not parked.

**Pre-mortem (step 7): assume it failed in a month.**
- (i) A loop's newest rows lose `release`, and the reading goes silent. The pin
  `test_pin_every_standing_loop_progress_writer_stamps_the_release` catches a writer that drops it. A NEW loop in
  `loop_stages.LOOPS` with no writer listed fails the pin.
- (ii) A release's first episode is unrelated to the release (B5g), and the page misleads. The wording names the
  first episode, never a cause. This is stated and measured in planted worlds only (D4).
- (iii) Creation's release span grows, and the backward read slows the alerts poll. Measured below: about 0.2 s
  at today's rate, and 3.5 s in the worst case of the whole 119 MB.
- (iv) A release re-adopted after a rollback is named with its newest adopt day. That is correct, because that is
  when it became current again.

**What was built.**
- `adaptive_apex/health/loop_error.py`:
  - `_rows_backward` is the backward reader, now shared, with `open_error_run`'s reads and reading unchanged
    (pinned by `test_attribute_leaves_the_tail_reading_unchanged` and the CL-1248 tests).
  - `LoopErrorRun` gains `onset_release`, `newest_release` and `adoption`.
  - `first_on_release` is O5'' read backward through the onset release's span, stopping at the first row on
    another release.
  - `adopted_on` reads the release record. `attribute` sets the adoption. `adoption_line` is the one wording:
    "first error episode on release X (adopted D); rollback readiness: HC.release.rollback".
  - `loop_error_runs` attributes each run it returns.
- `adaptive_apex/alerts/rules.py` `loop_recorded_error`: the page carries the line second. The key is unchanged,
  so one episode is still one alert.
- `adaptive_apex/health/loop_stages.py`: `cap_for_recorded_failure` adds the line to its detail, with the
  outcome unchanged. `grade` attributes the census's run.
- `scripts/loop_background.py` `mark`: creation's rows are stamped through `live_root.stamp_row`, as the
  tester's `_progress` is (B5f).
- `adaptive_apex/governance/rollback_drill.py` `SHADOW_SCOPE`, printed on `tools/rollback_drill.py run
  --candidate`'s SHADOW line and written into its record: O3 kept as wording (B3a).

**What the mechanism does that the check does not require (R3).**
- The attribution is computed for every loop, not only the fabric the live replay reads.
- It names the adopt day from the release record, and says when that record is silent rather than guessing.
- It points every attributed page and census cap at the rollback readiness check.
- The shadow's all-clear now carries its own limit wherever it is printed or recorded.

**Contract (step 11, written here: `fix_loop.py` refuses CL rows, "not a live row in the queue", as under
addenda 1864 and 1984).**
- WILL GO QUIET: nothing. This is an attribution, not a fix of M5. M5's fault is CL-1155's, fixed at 1973bd47 and
  not yet on a release.
- WILL CHANGE by the next alerts poll on this code's release: the fabric's `loop_error` page carries "first error
  episode on release r20261207-0ba5bb7 (adopted 2026-12-08); rollback readiness: HC.release.rollback".
- MUST NOT MOVE: the page's key (`loop_error:<loop>:<onset_day>:<onset_offset>`), the census outcomes (AMBER
  exactly as before), and `open_error_run`'s fields and bytes read.
- BY: the first release built on or after this commit. A release is Hussain's act, so no date is set here.

**Measured on our stores (step 10), read-only, live root, at 898ae634 plus this build.**
- `loop_error_runs` finds one open run of RUN_FLOOR or more: the fabric, 301 cycles, onset 2026-12-08 at byte
  423711, onset and newest release r20261207-0ba5bb7. It is attributed, adopted 2026-12-08, in 0.026 s
  (`research/data/R-CL1302-1/live_attribution_898ae634.txt`). This is M5, read on the live ledger.
- Creation's worst case: a backward parse of all 555,881 rows (119,532,763 bytes) takes 3.5 s. The real span is
  1,125 to 2,595 rows a day since 2026-12-08 (`research/data/R-CL1302-1/worst_case_scan_creation.txt`). It is read
  only while a run of RUN_FLOOR or more is open.

**Plants and twins (step 12).** `tests/test_cl1302_adopt_attribution.py` was run on 898ae634 before the build:
15 failed and 3 passed (`research/data/R-CL1302-1/plants_on_head_898ae634.txt`).
- The 3 that passed are the tester and fabric pins, which already stamp `release`.
- Every plant failed, and so did the twins, which read fields that did not yet exist.
- The O3 plant was added after that run. It is RED on 898ae634 by construction, because HEAD's
  `rollback_drill.py` holds no `SHADOW_SCOPE` (0 occurrences).

After the build: 19 collected and 19 passed. With `tests/test_cl1303_rollback_drill.py` and
`tests/test_cl1248_loop_recorded_error.py`: 50 collected and 50 passed.

**Simulation (step 13).** The licence is section 9's run 2 GREEN (pre-registration 5b4861f1, gate 128a7d82). The
build's `first_on_release` is read on the same five shapes the gate planted (M5, a crossing fault, a second
episode, a first episode after many clean cycles, an earlier crossing run), as unit plants. No figure, threshold
or policy moves, so no new trial is counted.

**Break-test on the build (step 14).**
- Reused holdout, hindsight labels, small N per cell and uncounted trials: as section 9 states. No new trial.
- Cost: measured above.
- Settled ruling: it re-opens none. It is addendum 1863's ruled shape.
- Duplicated module: none. It reuses `open_error_run`'s reader, which is now shared, and `stamp_row`.

**Agreement (step 15):** the code (one `current`), the stores (M5 replayed live, attributed) and the ruling (O5''
with its wording) agree. The one disagreement is the one section 9 carries: the attribution rests on the temporal
leg alone.

**Simulation leg:** scripts/mc_cl1302_2_named_release.py (run 2, GREEN; run 1 scripts/mc_cl1302_adopt_attribution.py RED), declared by path on 2026-12-24 (A15) for tools/verify_citations.py's R-24 leg reader; sections 6 and 9 carry the runs.

### Break test F119-S28-RELEASE-FLOW#1
- attack the check's own claim :: `research/data/R-CL1302-1/live_attribution_898ae634.txt` (O5'' read on the live fabric ledger, M5, not on a plant) and `tests/test_cl1302_adopt_attribution.py` twins crossing-adopt, second-episode, earlier-crossing-episode and start-of-file (each a case where "first episode" could be claimed wrongly)
- include files I did not write :: `research/data/R-CL1302-1/focused_build.txt` (3266 tests over the seven paths' importers, among them tests/test_cl1248_loop_recorded_error.py and tests/test_f200_append_census.py, written by other sessions)
- vary the world size :: `research/data/R-CL1302-1/worst_case_scan_creation.txt` (the backward read over 119,532,763 bytes against the fabric's 522,153 in `research/data/R-CL1302-1/live_attribution_898ae634.txt`)
- try the obvious fix and show it is wrong :: `scripts/mc_cl1302_adopt_attribution.py` (the obvious key O5', "the clean row before the run is on another release", misses M5 on the live replay and 638 plants, section 6)
- run it where I did not write the tests :: `research/data/R-CL1302-1/focused_build.txt` (live lane, sealed and read-only, 45 tests not mine)
- reproduce on the unchanged code first :: `research/data/R-CL1302-1/plants_on_head_898ae634.txt`
- walk it on the AST, not on a string :: `tests/test_cl1302_adopt_attribution.py` (the writer pin and the O3 plant find functions, print calls and the record dict with ast.walk, not by grepping text)
