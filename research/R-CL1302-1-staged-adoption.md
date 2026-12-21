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
