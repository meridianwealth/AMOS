# R-CL1087 — a machine-speed baseline for the gates (F257 / CL-1087, session A9)

Four steps, PROVISIONAL: amos-assistant, 2026-12-07, *"CL-1087: yes, build it under F257 now (/build-method, four
steps, PROVISIONAL): the machine-speed baseline, and reporting the gates' slowdown."*

## 1. Step 1 — route, what exists, the gap, measured on our stores (session A9, 2026-12-07)

**Four-step: step 1 of 4**

**Route (R4).**
- **The claim** (register row CL-1087, logged by A7): *"On unchanged code the machine now runs the budgeted gates
  about 2x slower per unit of work than on 2026-10-28/29, when `release_gates.GATE_BUDGETS_S` was measured, and nothing
  measures or reports the machine's own per-unit cost."*
- **Its evidence:**
  - `mc_f12_station` at 8a6c5729 ran alone 10,752.2 s against 4,408.9 s on 11-10 (2.44x).
  - `mc_cl404_receipt_chain_anchor` per-world cost is equal at four code points, yet the whole gate took 2,095.4 s
    against 1,010.5 s (2.07x).
  - Source: `research/R-CL990-1-breach-cures-four-steps.md` sections 10 and 15.
- **Step 1 (our cached data) answers the absence half.** No store records the machine's speed. `gate_verdicts.jsonl`
  records each run's seconds, but no reference unit run beside it.
- **Step 2 (the failing thing's own docstring):** `adaptive_apex/health/gate_budgets.py` reads every breach against
  `GATE_BUDGETS_S`, which says `# measured <s> s, recorded <day>` per entry. Nothing in it normalises for the machine.
- **Clause (c):** the row's "cause UNMEASURED" explains the absence of a measurement, never the size of the slowdown.

**What exists (S3).**
- `tools/capability_inventory.py --check` on "machine speed", "calibration probe", "machine load", "per-unit cost",
  "budget breach" and "speed baseline" names nothing that measures the machine. Only `scripts/break_paper_cost_fix.py`
  matched "per-unit cost", and it is unrelated: a paper-trading cost break.
- `adaptive_apex/health/gate_budgets.py` (`HC.gates.budget_breach`) reads breaches.
- `release_gates.GATE_BUDGETS_S` holds the budgets (3x a solo run, 2026-10-28/29).
- `gate_verdicts.jsonl` carries `seconds`, `gate_digest` and `closure_digest` per run.

**Measured on this tree, derived from data** (`research/measure_cl1087_machine_index.py` over the live
`data/governance/gate_verdicts.jsonl`, GREEN runs of at least 20 s): **can the record itself give a machine index?**
A gate whose `gate_digest` and `closure_digest` are both unchanged is a fixed unit of work, so its time moves only with
the machine and its load.
- **Units seen on two or more days: 1,800.** Within a few days of each other they agree with the record: the
  `release_gate` source reads 1.00 to 1.17 against each unit's own first day, 11-21 to 12-07.
- **Across weeks they nearly vanish.** Units seen both in 11-09..11-11 and later number **6 on 11-26 (median 2.40x,
  p25 1.57, p75 2.84)** and **5 on 12-02 (2.75x, p25 2.21, p75 6.03)**, and none on any other day. A closure digest
  changes whenever any module it reaches changes, and the estate commits 100 to 400 times a day.
- **A chained index** (each day linked to a unit's last earlier day) reads 1.28 (11-10), 1.40 (11-11), 3.16 (11-29)
  and 3.60 (12-03). It skips days with under 5 links and compounds each skip: chain drift, a known bias of chained
  indices. It is not a measurement of the machine.

**Differential (step 4 of the drill).**
- (A) **The gap is a missing fixed reference.** Nothing that does not change is timed beside the gates, so slowdown
  cannot be separated from growth. Evidence for: the record's own fixed units thin to 5 or 6 within weeks, and those
  few read about 2.4 to 2.75x.
- (B) **The gap is missing load context.** The machine is not slower, it is busier (concurrent gate slots, closes,
  the promotion). Evidence for: A7's cl404 pool scaling (14 workers cost 1.4x per world, file I/O), and the slot waits
  in every promotion log.
- **What separates them:** a fixed probe run ALONE (no slot held) against the same probe run under the night's load.
  Neither is on record. Both are probably true, and the build must record which is which per run, not pick one.

**The gap (R3).** No fixed reference unit is timed on this machine. Every budget, breach and TIMEOUT is read as
the gate's own cost, and the machine's speed and load are invisible. Today, in its absence, a breach goes to a growth
build (CL-1021 to CL-1024 each began so), and the close queue's service rate falls with no reading of why.

**Classification (drill step 6).** Engineering. A measurement and a report, recorded beside the verdicts. It moves no
budget and changes no verdict. Normalising a budget by the index WOULD be a new number in a decision path: it is NOT
proposed here and would be its own ruling.

**Pre-mortem (assume it failed in a month: why).**
- The probe itself ran under load, so its index tracks load, not the machine. Mitigation: record the slots held
  alongside it.
- The probe measures CPU while the gates are I/O-bound, so the two diverge. Mitigation: the probe carries both a CPU
  part and a file part.
- Nobody reads it. Mitigation: `HC.gates.budget_breach` names the index beside each breach.

## 2. Step 2 — graded sources: a fixed probe, duet runs, and load context (session A9, 2026-12-07)

**Four-step: step 2 of 4**

Gathered by a research-leg agent this session. The depth read is stated per row: PRIMARY means full text, ABSTRACT
means abstract only, SECONDARY means search summaries.

| # | Source | Depth | Finding | Scope | Grade |
|---|---|---|---|---|---|
| 1 | Mytkowicz, Diwan, Hauswirth, Sweeney, ASPLOS 2009 (https://sape.inf.usi.ch/publications/asplos09.html) | ABSTRACT | "measurement bias is significant and commonplace"; remedies: causal analysis, setup randomisation | SPEC CPU2006 C, gcc/icc, Pentium 4/Core 2; not concurrent load | A |
| 2 | Georges, Buytaert, Eeckhout, OOPSLA 2007 (https://evaluate.inf.usi.ch/node/2) | ABSTRACT | prevalent methods "can even lead to incorrect conclusions" without statistical rigour | Java runtimes; no probes, no load | A |
| 3 | Kalibera & Jones, ISMM 2013 (https://evaluate.inf.usi.ch/node/364) | ABSTRACT | repetition where uncertainty arises; report an effect-size confidence interval | DaCapo, SPEC CPU, three platforms; not shared-machine load | A |
| 4 | Bulej, Horký, Tůma et al., "Duet Benchmarking", ICPE 2020 (https://arxiv.org/abs/2001.05811) | PRIMARY | pair runs at the same time, ratio by geometric mean: accuracy ~~5.0x better (DaCapo), 37.4x (SPEC 2017)~~ "2.3× to 12.5× (5.03× on average)" on ScalaBench and DaCapo and "23.8× to 82.4× (37.4× on average)" on SPEC CPU 2017 (re-fetch correction); ~~fails~~ "may not improve accuracy when comparing workloads with very different bottleneck resources" (re-fetch correction) | AWS, Travis, GitLab CI, Proxmox; not Windows, not Python | A (replication by the same group) |
| 5 | Laaber, Scheuner, Leitner, EMSE 2019 (https://research.chalmers.se/en/publication/?id=511491) | SECONDARY | cloud variability differs by benchmark and instance; rank tests detect smaller slowdowns | Java/Go micro on four clouds; figures second-hand | A (figures unread) |
| 6 | Ingo & Daly, MongoDB blog, "Reducing Variability in Performance Tests on EC2" (https://mongodb.com/blog/post/reducing-variability-performance-tests-ec2-setup-key-results) | PRIMARY | non-product "canary" benchmarks run beside every task decide whether a regression is real ~~, not to normalise~~ (a rerun when the canary moved) and help clean the data; the post describes no normalising by them (re-fetch correction); a canary caught the 30% Spectre/Meltdown drop | EC2 clusters | B (MongoDB sells a database) |
| 7 | Vuetify PR #749 (https://github.com/vuetifyjs/0/pull/749) | PRIMARY | **against normalising:** "Dividing by the scale roughly tripled the disagreement between measurements of identical code"; 87 to 99.9% of noise is per-benchmark, "no global scalar can touch"; replaced by a fixed host, median of 3, and a recorded environment fingerprint | 433 JS benches, one host | B (Vuetify sells a UI framework) |
| 8 | rustls ci-bench README (https://github.com/rustls/rustls/blob/main/ci-bench/README.md) | PRIMARY | instruction counts are low-noise but ~~blind to cache and I/O~~ do not count cache misses or branch mispredictions (re-fetch correction) | Rust on bare metal | C |
| 9 | recording load context per run and conditioning on it (NOT USED: no source found) | none found | Sources 6 and 7 record the environment; neither tests whether it explains the variance | | E |

**What the sources settle, and what they do not.**
- **Decide on A:** environment bias is real and common (1-3, 5). A same-time pair cancels shared noise, but only
  when the two stress the same resource (4).
  - Our measured case is exactly that failure mode: A7 found cl404 I/O-bound (14 workers cost 1.4x per world, file
    I/O). A CPU-only probe would track the wrong resource.
- **Let B shape:**
  - A probe works as a VOTE on whether a slowdown is the machine (6), not as a divisor (7). Dividing tripled the
    error on identical code.
  - The environment is recorded, not corrected for (6, 7).
- **Never lean on C:** source 8 is noted only for its blind spot.
- **E, owed a pre-registration:** whether recorded load (slots held, concurrent closes, the promotion running)
  explains a gate's slowdown on our machine. No source measured it.

**Arguing the other way (source 7):** a single scalar normalisation is the design most likely to mislead. It is the
design CL-1087's own wording ("per unit of work") invites, so it is NOT the build. That fits step 1's
classification: normalising a budget would be a new number in a decision path anyway.

## 3. Step 3 — the options broken, and the recommendation (session A9, 2026-12-07)

**Four-step: step 3 of 4**

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| (a) normalise budgets by a probe | budget x (probe now / probe baseline) | source 7: tripled the error on identical code; source 4: a probe on the wrong resource; a new number in a decision path (step 1) | **dropped** |
| (b) a canary probe that votes | a fixed workload with a CPU part and a FILE part, timed by the nightly ~~at its start~~ (at step 6zi, see the correction in section 5), compared with its own baseline; `HC.gates.budget_breach` prints the vote beside each breach | the probe runs under whatever load is up (pre-mortem 1); a single probe is n = 1 per night | **recommended, with (d)** |
| (c) duet re-time | the breaching gate's old commit run beside its new one | the right answer per gate (source 4) but costs two full gate runs per breach on the shared slots: the harm CL-946's shadow just met | kept as the by-hand route (A7's method), not built |
| (d) record the load | with each probe reading: gate slots held, closes running, promotion running | explains nothing alone (source 9, E) | **with (b)**, so (b)'s vote can be read against it |

**RECOMMENDATION: (b) + (d), PROVISIONAL R-CL1087-1.**
1. `adaptive_apex/health/machine_probe.py` (pure plus a timer seam). A fixed workload with two parts:
   - CPU: ~~a fixed hash and arithmetic loop~~ a fixed hash loop (correction, section 5) over generated bytes;
   - FILE: write, fsync, read and delete a fixed set of small files in a temporary folder on the estate's own disk,
     the I/O shape A7 found in cl404.

   It takes no gate slot.
2. `scripts/run_health_checker.py` runs it once per night at the START, before the batch launch and the promotion
   attempt. One record line goes to `data/health/machine_probe.jsonl` (locked append): the two part times, `run_on`,
   and the load at that instant (gate slot files held, close jobs RUNNING, the promotion attempt running).
3. **The baseline** is the median of the first 7 readings, each part on its own (a priori: a week, the smallest window
   that spans a weekend and a weekday load). It is never refit silently; a rebaseline is a dated act.
4. `HC.gates.budget_breach` stays as it is. It ADDS one line per night: "machine probe CPU xR, FILE yR against its
   baseline (load: n slots, m closes, promotion on/off)". Each breach carries the same vote: MACHINE when the FILE or
   CPU ratio is at least the breach's own overrun ratio, else GATE. A vote only: **no verdict, budget or alarm
   changes.**

**What it does that the check does not require (R3):** it names WHICH resource slowed and under what load, and it
records the machine nightly so a later break can be dated. A check would need only one number.

**Break-test (the seven items).**
- Reused holdout and hindsight: the baseline is the probe's own first week after landing; nothing is fit on history.
- Small N: one reading a night. The vote is read only after 7 nights; before that it prints "baseline forming".
- Uncounted trials: CL-1087's first design. Option (a) is dropped above and on record.
- Cost: seconds of CPU and file work, run once at the nightly's start; no gate slot.
- A settled ruling it re-opens: none. Budgets, `BUDGET_MULTIPLE` and the verdicts are untouched.
- An existing module it duplicates: none (step 1's inventory). It reads `gate_budgets`' readings and adds a line.
- What would overturn it: the probe disagrees with A7's by-hand re-times (option c). In the step 4 trial, the probe's
  ratio is read against the next by-hand duet re-time any session makes.

## 4. Step 4 — pre-registration, committed alone before any code (session A9, 2026-12-07)

**What is built** is section 3's (b)+(d), nothing more: `adaptive_apex/health/machine_probe.py`, the nightly's one
probe line, `data/health/machine_probe.jsonl`, and one vote line in `HC.gates.budget_breach`. It changes no verdict,
budget or alarm.

**Simulation leg:** scripts/mc_cl1087_machine_probe.py
- It runs the vote's pure functions on synthetic nights: probe parts against a baseline, and breach overruns.
- Plants (each must read RED on a naive reader that calls every breach the gate's own growth):
  - **P1 machine slowed:** CPU and FILE both 2x, a breach overrun 2x. The vote reads MACHINE.
  - **P2 I/O only:** FILE 2x, CPU 1x, breach 2x. The vote reads MACHINE through FILE, never cleared by CPU.
  - **P3 the gate grew:** probe 1.0x on both, breach 2x. The vote reads GATE.
  - **P4 baseline forming:** 6 readings. The vote reads "baseline forming", never a vote.
- **Twin:** probe 1.0x and no breach. No vote is printed for any gate.
- Seeds 1087 and 20261207 (fixed), and the run day (fresh). Each draws the factors around the plant's value
  (jitter ±5%).
- VOID if a plant reads wrong or the twin votes. A repair goes under a new pre-registration, never in place.

**The trial (read after landing, on the live record).**
- **Floor:** 14 nights after the build lands.
- **H1, it runs:** at least 12 of the 14 nights carry a probe line. (A priori: two missed nights allow for a reboot
  or a failed nightly, the record's own rate.)
- **H2, it agrees with a duet:** every by-hand duet re-time any session makes in the window (A7's method, option c) is
  read against the vote for that gate and night. At least 2 of every 3 must agree. With fewer than 3 duets, H2 is
  VOID by count and stated so.
- **Materiality:** if breaches continue while both probe ratios stay within ±10% of baseline all 14 nights, the
  machine is not the cause, and that is the finding (R3).
- **Harm stop:** if the probe line ever delays the nightly by more than 5 minutes, or holds a gate slot, it is
  removed.

**Agreement:** the code leg (`gate_budgets` reads breaches against fixed budgets), the record leg (byte-identical
units about 2.4 to 2.75x slower across weeks, N = 5 to 6) and the research leg (a canary votes, it does not divide)
agree that a fixed reference is missing. They disagree on what it can show: the research leg says a single scalar
cannot separate per-gate noise (source 7), and that a probe on the wrong resource misleads (source 4). Hence two
parts and a vote, never a divisor.

## 5. Step 4 results — the build and its gate (session A9, 2026-12-07)

**Read against the pre-registration 2590bb04 (section 4). Built as section 4 says, nothing more** (ab20a3b3):
- `adaptive_apex/health/machine_probe.py`;
- the nightly's probe line at step 6zi, before the batch launch and the promotion attempt;
- `gate_budgets.machine_vote_tail`.

No outcome, budget or alarm moves. The probe holds no gate slot. Its scratch files go under the system temporary
folder and are removed; nothing is written under `data/` but its one record line.
- **The CPU part was retuned before any reading.** 400 rounds timed 0.18 s on this machine, too short to time against
  scheduler noise, so `CPU_ROUNDS` is 4,000 (about 1.7 s). No probe line had been written, so no baseline moved.
- **One reading by hand, on 2026-12-07 under load:** CPU 0.18 s at 400 rounds, FILE 2.13 s. The load read 4 gate
  slots HELD, 2 closes RUNNING, promotion running. It is not recorded: the store starts at the first nightly.

**Proved.**
- `tests/test_cl1087_machine_probe.py`: 8 collected. RED on HEAD (module absent); on the build 8 passed.
- With the four store-write censuses (`test_f200_append_census`, `test_f98_store_writes`,
  `test_cl544_nul_tail_readers`, `test_cl731_loop_reach`, run by hand as CL-1091 requires) and both gate-budget test
  files: 93 collected, 93 passed.
- Focused (4 paths, 40 files): 440 passed, 0 failed. Live lane: 4 collected, 4 passed.

**The gate** (`scripts/mc_cl1087_machine_probe.py`, fc355cc1, committed alone). Run after its commit on seeds 1087
and 20261207: **GREEN.**
- P1 reads MACHINE, P2 MACHINE through FILE, P3 GATE, P4 BASELINE FORMING. The twin prints no vote
  (CPU 0.99 to 1.01x, FILE 1.03x).
- Before the commit it was smoke-run on unscored seed 1 only.
- **The fresh leg collapsed:** the run day 20261207 equals a fixed seed (CL-1004). It is owed on a later run day.

**What is not yet known:** the trial (14 nights: H1, H2, materiality) starts at the first nightly after landing.
The baseline forms over the first 7 of those nights, and until then the vote reads BASELINE FORMING.

RULINGS: R-CL1087-1 (a two-part canary probe that votes, never divides) is PROVISIONAL, self-resolved on this note.
No budget is normalised by it; doing so would be a new number in a decision path, and its own ruling.

*Dated correction, 2026-12-07 (session A9), found by `tools/verify_claims.py` reading section 3 against the build
(two claims WRONG):*
- Section 3 said the CPU part is ~~"a fixed hash and arithmetic loop"~~. The build is a sha256 loop only
  (`machine_probe.run`, `CPU_ROUNDS` rounds over 1 MiB).
- Section 3 said the probe is timed ~~"at its start"~~ of the nightly. The build runs it at step 6zi of
  `scripts/run_health_checker.py`: before the batch launch and the promotion attempt, as section 4 and the build say,
  not the nightly's first step.

Both are struck where they stand. Neither changes the design or the gate.
*Dated note, 2026-12-22 (addendum 1833, Hussain: "can we make sure if you need access to literature you ask instead of reading abstracts"; FIX_DRILL 33009f51; session A9, hand F28):* every external source below was re-read against FULL TEXT, downloaded raw and extracted locally (pypdf / HTML strip), cited by URL and sha256 prefix. A source counts only on its full text. Rows 1, 2, 3 and 5 are now read in full, and each quote or claim is FOUND or supported by the text. Row 1, Mytkowicz et al., ASPLOS'09 (`a630a6a2dd75`): read from a course-hosted copy (users.cs.northwestern.edu), because ACM refused automated download. That a course-hosted copy suffices is Hussain's to rule. Row 2, Georges et al., OOPSLA'07 (`3b8c18d3fc1e`, dri.es): FOUND p.1. Row 3, Kalibera & Jones, ISMM'13 (`b50fb85079cb`, kar.kent.ac.uk): the repetition claim is supported in paraphrase (p.2); "three platforms" is "three recent platforms" in the text. Row 5, Laaber et al., EMSE 2019 (`d0734e485634`, research.chalmers.se): the variability range (CV 0.03% to >100%) is on p.2, and rank tests detect smaller slowdowns (p.5, p.44). **Correction:** "four clouds" is loose. The paper measures THREE public clouds (AWS, GCE, Azure) plus an IBM Bluemix bare-metal comparison. The row's "figures second-hand" caveat is obsolete. Nothing the note decided moves.

*Same day, grading per amos-assistant's step-2 answer:* Mytkowicz is graded as a THIRD-PARTY (course-hosted) copy of the complete ASPLOS'09 paper.

## 6. The trial, read (session A12, F257 hand #12, 2026-12-23)

**Read against section 4, as pre-registered at 2590bb04; nothing in section 4 moves.** The trial floor (14 nights after the build landed on 2026-12-07) passed on 2026-12-21, and no session or row had read it. No OPEN row carried the reading, which addendum 1648's LEFTOVERS list as `LIMIT — by design`. Reader: `research/data/R-F257-reclose/read_cl1087_trial.py`, run on the live tree's `data/health/machine_probe.jsonl`. Output: `research/data/R-F257-reclose/cl1087_trial_read.txt` (derived from data, that store, 13 lines, 2026-12-08..23).

- **H1, it runs: FAIL by the fixed rule.** 11 of the 14 nights (2026-12-08..21) carry a probe line; the bar is 12. The missing nights are 2026-12-15, 16 and 17. The probe did not fail on those nights: the nightly did not finish. `data/health/nightly_task/task_results.jsonl` records no completed "AMOS Health Checker Nightly" run between 12-14 and 12-18, and the 12-17 run ended `non-zero result 0x1`. Also, `harness_ledger.jsonl` holds no `HC.gates.budget_breach` receipt for those three days. So the miss is the nightly's, not the probe's. H1 still reads FAIL: section 4 allowed two missed nights "for a reboot or a failed nightly", and there were three.
- **H2, it agrees with a duet: VOID by count.** A search of commit subjects 2026-12-08..22 for re-time, duet or solo-run work found no by-hand duet re-time of old beside new code (A7's method). What it found were A4's SOLO re-times under CL-1093/CL-1094 (1ac4c1d0c, 971b930ae), which re-measure budgets. They are not duets.
- **Materiality: NOT MET as written.** Breaches continued on every receipted night (12 BREACHED on 2026-12-07; the same gates on every night after). The CPU part stayed within ±3% of its baseline on all 11 read nights. **The FILE part did not stay within ±10%:** it was outside on 4 of the 11 nights (0.83x to 1.16x), and it tracks the load. With 0 gate slots held it reads 0.83 to 0.90x; with 4 held it reads 1.12x. After the window it read 1.26x (12-22) and 3.89x (12-23), both with 4 slots held. So the FILE part measures the night's contention as much as the machine, which section 2's source 4 warned of.
- **Harm stop: not met.** The probe takes about 3 s, holds no gate slot, and never delayed the nightly.

**The finding the trial was not built to look for (R3: where a build does not move the verdict, that is the finding).** The vote prints on every night 2026-12-18..23, and it reads the wrong way round. The cause is in `machine_probe.vote` and `gate_budgets.machine_vote_tail`. The overrun is "the fastest finished run after the first TIMEOUT / the entry's 2026-10-28/29 measurement", so it is measured against the October machine. The probe ratio is measured against the probe's own baseline, the median of 2026-12-08..14, which is the machine CL-1087 found about 2x slower than October. The vote compares the two as if they were taken on one machine. Section 4's plants P1 to P4 all assumed they were, and none had an overrun below 1.0x. The result, quoted from the receipts:
- mc_f12_station (overrun 1.87x) is voted **GATE** every night. CL-1087's own evidence cell says this gate is 2.44x on UNCHANGED gate code, i.e. it is the machine.
- mc_f21_commit_route (0.35x), mc_f56_done_credit (0.01x), mc_f91_session_accountability (0.37x) and mc_f46_register_shape (0.93x) are voted **MACHINE**. Each of these gates now finishes FASTER than its measurement, while the probe reads about 1.00x.

The vote changes no outcome (by design), so nothing was decided on it. Still, a reader is told the opposite of CL-1087's finding. Logged through the door as a new row of F257 (below). The reading here is the evidence. No fix is proposed in this section: the fix needs its own four steps.

**What this means for R-CL1087-1 (PROVISIONAL).** The probe half stands: it runs, and its CPU part is stable to ±3%. Two parts are not shown to work. The vote is wrong by construction (the new row), and the FILE part is load-confounded. The recommendation to Hussain therefore changes from "confirm" to: keep the probe, do not read the vote until the new row is built, and record the FILE part's load dependence as the trial's materiality finding.
