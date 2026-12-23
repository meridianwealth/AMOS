# R-F257 vote reference — the machine probe's MACHINE/GATE vote compares two reference machines (four steps)

**Four-step: step 4 of 4**

Session A12, worktree wt-A12, F257-CLOSE-QUEUE-BACKLOG hand #12. The row is drafted for the door at
`research/data/R-F257-reclose/fault_draft_vote_reference.json` (provisional id CL-1634; the door issues the real id
when it writes the row). The finding that raised it is section 6 of `research/R-CL1087-machine-speed-baseline.md`
(commit 4b16a7dae). This is research only: no code has changed.

## 1. Step 1 — route, what exists, the gap, measured on our stores (2026-12-23)

**The claim, with its file and quote (R4 form).** `adaptive_apex/health/machine_probe.py` `vote`: *"MACHINE when
either part slowed at least as much as the breach overran, else GATE"*, coded as
`MACHINE if max(r["cpu"], r["file"]) >= overrun else GATE`. The vote reads wrong on the live record (the receipts
are quoted below).

**Route (R4, in order).**
1. Our cached data. `data/health/harness_ledger.jsonl` holds the `HC.gates.budget_breach` receipts for 2026-12-18..23,
   and every one carries the vote tail. `data/health/machine_probe.jsonl` holds 13 probe lines.
2. The failing thing's own docstring: quoted above. "Slowed" is measured against the probe's own baseline
   (`baseline`: the median of the first 7 readings, i.e. 2026-12-08..14).
3. Provenance and its scope. The overrun is computed in `gate_budgets.machine_vote_tail` as
   `x.min_after / x.entry.measured`, and `entry.measured` is the budget comment's "measured N s, recorded DATE".
   Its scope is the machine on that date: 2026-10-28 for mc_f12_station, mc_f21_commit_route, mc_f46_register_shape
   and mc_f56_done_credit, and 2026-11-18 for mc_f91_session_accountability (`release_gates.GATE_BUDGETS_S`,
   lines 242-251). So the two operands are taken on different reference machines, and the probe's reference is
   the one CL-1087 measured as about 2x slower.
4. Who consumes the value: a person reading the receipt. By design no verdict, budget or alarm reads the vote
   (note section 5).
5. The store of what happened: step 1 above. The receipts read GATE for mc_f12_station (1.87x), MACHINE for
   mc_f21_commit_route (0.35x), mc_f56_done_credit (0.01x) and mc_f91_session_accountability (0.37x).
6. The ledger. Addendum 1648 records R-CL1087-1 as PROVISIONAL, with the trial as a by-design LIMIT. No later
   addendum reads the vote.
- **Answered at step 3, under clause (a):** two owners contradict. CL-1087's evidence cell says mc_f12_station is
  2.44x on unchanged gate code, i.e. the machine; the vote says GATE every night. That contradiction is the finding.

**A second cause, found reading `gate_budgets.read` (not in the draft; it goes into the differential).**
`min_after` is the minimum over EVERY finished run after the first TIMEOUT. A RED that fails fast, or a smoke run,
also counts as finished. So an overrun of 0.01x (mc_f56_done_credit: about 19 s against a measured 1,898 s) is not
the gate running faster. It is a short run that is not comparable with the measurement. The same `min_after` feeds
the receipt's own "after = N x the recorded measurement" text, which predates CL-1087.

**What exists (S3).** `tools/capability_inventory.py --check "machine vote"` and `--check "rebaseline"` both
return no module. The vote lives only in `machine_probe.vote` and `gate_budgets.machine_vote_tail`. No other
module attributes a budget breach to the machine.

**The gap (R3, named before any build).** What is missing: a vote whose two operands share one reference. Either
the overrun is restated against the probe's own baseline period (the gate's run time on the baseline nights), or
the probe is tied to each budget's recorded date. And the vote must have a comparable-run filter, so that a fast
RED is not read as a speed. What the system does today without it: it prints, every night, a MACHINE or GATE
attribution that is wrong in both directions on the live record. No decision reads it, so the harm is a misled
reader, which is exactly the misreading CL-1087 was logged to stop.

**Measured on this tree.** The figures are derived from data, from the live stores named in step 1. The trial
reader is `research/data/R-F257-reclose/read_cl1087_trial.py`, and its output is
`research/data/R-F257-reclose/cl1087_trial_read.txt`.

Steps 2 (graded sources), 3 (options broken, recommendation) and 4 (pre-registration, then the gate) are owed.

## 2. Step 2 — graded sources (2026-12-23)

**No new external source was fetched.** The question is the one `research/R-CL1087-machine-speed-baseline.md`
section 2 graded: how a fixed probe may attribute a slowdown. That note's rows were re-read in FULL TEXT on
2026-12-22 under addendum 1833 (its dated note, with sha256 prefixes). They are cited here by that note's row number
and depth, and they are not re-graded. Where a row was not read in full, it is marked so here.

| Grade | # (CL-1087 s2) | Source | Depth (per the 12-22 re-read) | What it says about THIS gap |
|---|---|---|---|---|
| A | 2 | Georges, Buytaert, Eeckhout, OOPSLA 2007 | full text (`3b8c18d3fc1e`) | without rigour, "prevalent methods ... can even lead to incorrect conclusions"; a comparison is only as sound as the like-for-like of its two sides |
| A | 3 | Kalibera & Jones, ISMM 2013 | full text (`b50fb85079cb`) | repeat where the uncertainty arises, and compare like runs. A single minimum mixes run kinds; a fast RED is not a repetition of the measured run |
| A | 4 | Bulej et al., Duet Benchmarking, ICPE 2020 | primary | the reference and the measured run must share one time and one machine for the ratio to cancel the machine's noise; it fails when the two stress different resources |
| B (MongoDB sells the database the tests serve, and the post markets its CI) | 6 | Ingo & Daly, MongoDB blog | primary | the canary runs BESIDE every task, so canary and task share one reference; a moved canary triggers a rerun, not a correction |
| B (Vuetify sells a UI framework; the PR tunes its own CI) | 7 | Vuetify PR #749 | primary | **argues the other way:** 87 to 99.9% of noise is per-benchmark, so no single machine scalar can attribute a per-gate slowdown, whatever its reference |
| E | 9 | load conditioning | none found | E: our own measurement (CL-1087 s6) shows the FILE part tracking gate slots held (0.83x at 0 slots, 1.12x at 4) |

**Graded leg.** Rows 2, 3 and 4 are A and were read in full. Row 6 is B and shapes the design. Row 7 is B and
argues the other way.

**What they settle.**
- **Decide on A (2, 4):** the vote is unsound as built, because its two operands are not taken on a shared
  reference. A canary is read against a measured run from the SAME time window (4, and 6 as B), never against a
  measurement from another machine state.
- **Decide on A (3):** the overrun must come from runs comparable to the measurement. A finished GREEN of the same
  gate is comparable; a RED that stopped early is not.
- **Arguing the other way (7):** even with one reference, a single probe ratio may not attribute a per-gate
  slowdown, because most noise is per gate. So a fixed vote may be the wrong form, and a "no vote" option must be
  broken in step 3.
- **E, own measurement:** the FILE part is load-confounded (CL-1087 s6). Any vote that uses FILE must carry the
  load beside it, or leave FILE out.

## 3. Step 3 — the options broken, and the recommendation (2026-12-23)

**Own measurement first** (derived from data: the live `data/governance/gate_verdicts.jsonl`, read by
`research/data/R-F257-reclose/measure_vote_runs.py`, output `research/data/R-F257-reclose/vote_runs.txt`).
Each gate's GREEN-run median is compared between the probe's baseline window (12-08..14) and the nights after
(12-15..23):
- mc_f12_station: 8,287 s then 7,907 s (0.95x).
- mc_f21_commit_route: 1,733 s then 1,662 s (0.96x).
- mc_f46_register_shape: 1,563 s then 1,665 s (1.07x).
- mc_hunt_by_shape: 3,646 s then 3,835 s (1.05x).
- mc_f102_averaged_trading: 11,962 s then 12,174 s (1.02x).
- mc_f56_done_credit: 794 s then 1,036 s (1.30x).
- mc_f91_session_accountability: baseline GREEN n = 1, so no ratio.

Against each budget's recorded measurement the same medians are about 2.0x (mc_f21: 1,733 against 867 s) to 2.6x
(mc_f12: 8,287 against 3,142 s). The REDs after the window run 28 to 38 s. These are the "0.01x" and "0.03x"
overruns.

**So:** since 12-08, neither the machine (the probe, CPU ±3%) nor most gates moved. The October-to-December
doubling happened before the probe existed, and the probe cannot attribute it.

**The options.**
- **O1, same-window vote.** The gate's GREEN median after the baseline window, against its GREEN median inside the
  window, compared with the probe ratio over the same nights. Both operands then share one reference (A: sources
  2 and 4).
- **O2, tie the probe to each budget's date.** Dropped: no probe reading exists before 2026-12-08, so it is
  impossible.
- **O3, comparable runs only.** The overrun is taken from GREEN runs (their median), never from the fastest finished
  run (A: source 3). This alone fixes the 0.01x readings, but not the reference mismatch. Folded into O1.
- **O4, no vote.** Print the probe ratio and the gate's ratio side by side, with their reference dates, and no
  attribution word (B: source 7 argues for this). Kept as the fallback.
- **O5, the October comparison.** Keep printing the overrun against the budget's measurement, but with NO vote
  word, stated as "before the probe: not attributable". It is folded into O1 as its second half.

**RECOMMENDED: O1 with O3 and O5, PROVISIONAL (R-F257-V-1, self-resolved under addendum 718; Hussain's to confirm).**
- Per breached gate, the line carries two things:
  - `since baseline`: the gate's GREEN median after the window against its median inside it, with n on each side,
    beside the probe's CPU and FILE ratios and the night's slots held. The vote word is MACHINE or GATE only when
    each side has at least 3 GREEN runs, else `NO VOTE (n)`.
  - `vs measured`: the GREEN median against the budget's recorded measurement, with no vote word.
- The vote rule is unchanged in form: MACHINE when a probe part moved at least as much as the gate. Its operands
  now share a reference.
- **"At least 3" is chosen a priori:** it is the fewest runs whose median is not one run (source 3's repetition
  principle). No figure in a decision path moves, because the vote decides nothing (note section 5 of CL-1087).
- **FILE is printed with its load.** It votes only when the night's slots held equal the baseline median's
  (E: own measurement, CL-1087 s6). Otherwise the line reads `FILE n/a (load)`.

**What the mechanism does that a check would not require (R3).** It says WHICH reference each figure is taken on,
and it refuses a vote it cannot support (NO VOTE by count, FILE out under unlike load). A check that only made
mc_f12_station read MACHINE would require neither.

**Break test, the seven items.**
1. *Reused holdout:* the baseline window forms both references, by design. The trial nights 12-18..23 that
   exposed the defect are NOT the gate's test: step 4 plants synthetic nights and replays the whole record.
2. *Hindsight labels:* the truth used for mc_f12_station (the machine) comes from CL-1087's code-identity evidence
   (unchanged gate code), not from this vote's output.
3. *Small N per cell:* mc_f91 has n = 1 in the baseline window and reads NO VOTE. That is the rule working, not a
   failure.
4. *Uncounted trials:* five options, all counted above, and one dropped as impossible.
5. *Cost differences:* none. It only reads; it adds no probe work and holds no slot.
6. *A settled ruling it re-opens:* none. R-CL1087-1's "votes, never divides" stands. No budget (addenda 937 and 984)
   is touched.
7. *An existing module it duplicates:* none (step 1's inventory). It edits `machine_probe.vote` and
   `gate_budgets.machine_vote_tail` and adds no module.

**What would overturn it.** If the replay in step 4 shows the same-window vote flipping night to night on gates
whose GREEN medians are flat, the per-gate noise argued by source 7 dominates, and O4 (no vote) is the build.

## 4. Step 4 — pre-registration, committed alone before any gate or build code (2026-12-23)

(The marker above stays at step 3 until the gate lands: R-24 (c) admits a gate path only once that file exists in the tree.)

**A gap step 3 left, closed here before any code: STEADY.** When the gate's same-window ratio is about 1 and so is
the probe's, step 3's rule ("MACHINE when a probe part moved at least as much as the gate") reads MACHINE: a
1.00x probe is at least a 0.98x gate. Neither moved, so the honest word is STEADY. **The band is the ±10% that
CL-1087's pre-registration already uses for materiality (its section 4). It is reused, not new.** A gate ratio
at or under 1.10 reads STEADY, and only above it does the vote speak.

**The rule, fixed.** For each breached gate, on night N:
- `g` = the median of the gate's GREEN runs on the nights after the probe's baseline window, through N, divided by
  the median of its GREEN runs inside the window. Each side needs n of at least 3, else `NO VOTE (n_in/n_after)`.
- `c` and `f` = the probe's CPU and FILE ratios on N. `f` counts only when the night's slots held equals the
  baseline window's median slots held; otherwise it reads `FILE n/a (load)`.
- The vote:
  - STEADY when g is at most 1.10.
  - Otherwise MACHINE when max(c, f counted) is at least g.
  - Otherwise GATE.
- `vs measured` = the gate's GREEN median through N divided by the budget's recorded measurement. It is printed
  with its date and NO vote word.
- RED and TIMEOUT runs never enter a median.

**Gate:** `scripts/mc_f257_vote_reference.py` (R24 literal) runs the build's pure functions on synthetic records.
Every plant must read RED on today's `vote`/`machine_vote_tail` (the naive reader) and as stated on the build:
- **P1, the machine slowed after the window:** probe CPU 2x, gate GREEN 2x. Reads MACHINE.
- **P2, the gate grew:** probe 1x, gate 2x. Reads GATE.
- **P3, fast REDs:** GREEN flat, REDs at 2% of the measurement. Reads STEADY; no fast RED enters a median.
  Today it reads MACHINE at "0.02x".
- **P4, too few runs:** 1 GREEN in the window. Reads NO VOTE.
- **P5, FILE under unlike load:** FILE 2x, slots 4 against a baseline median of 0, gate 2x. FILE reads n/a, and the
  vote is GATE (CPU 1x).
- **P6, the slowdown predates the probe (the mc_f12_station case):** gate GREEN 2.6x against the measurement and
  flat against the window, probe 1x. Reads STEADY, with `vs measured 2.6x` printed and no vote word. Today it reads
  GATE.
- **Twin T1:** no breach. No line at all.
- **Twin T2:** everything flat with a breach. Reads STEADY.
- **Replay R:** the live record for nights 2026-12-08..23 (`gate_verdicts.jsonl` and `machine_probe.jsonl`, read
  from the live tree). It prints each breached gate's vote per night. **Overturn rule (from step 3):** if a gate
  whose GREEN median moves less than 10% night to night flips between MACHINE and GATE on more than 2 of the
  replayed nights, O4 (no vote) is the build instead.
- **Seeds:** 257 and 1634 fixed, plus the run day as the fresh seed. If the run day equals a fixed seed, the
  fresh leg is owed (CL-1004). Factors are jittered ±5% around each plant's value.
- **VOID** if a plant reads wrong, a twin speaks, or a plant reads correctly on the naive reader. A repair goes
  under a new pre-registration, never in place.

**Plant tests:** `tests/test_f257_vote_reference.py` holds P1-P6 and T1-T2 as test nodes, and they are run on HEAD
first (RED) before the build.

**Harm stop:** none is needed. The vote changes no outcome, budget or alarm (CL-1087 s5), and this build keeps it
that way.

**Agreement:** the code leg (two references, and a minimum over finished runs that includes REDs), the record leg
(GREEN medians flat against the window and about 2-2.6x against October) and the research leg (A: compare on one
reference with like runs) agree that the vote needs a shared reference and comparable runs. They disagree on
whether any single-ratio vote can attribute per-gate noise (source 7, B). That is why replay R carries the
overturn rule.

## 5. Step 4 results — the gate run against section 4 (2026-12-23)

**Read against the pre-registration at 3150a3655 and the gate at 3e6c1ce9e.** The gate had one correction before
any scored seed, at 029324ca5: its synthetic verdict rows carried the day under the wrong key. It was found on the
unscored smoke seed 1, and no rule moved. Record:
`artifacts/f257_vote_reference/gate_20261223_seeds_257_1634_fresh_20261223.json`. Console:
`research/data/R-F257-vote/gate_run.txt`.

- **VERDICT RED. Seed 257 is VOID; seeds 1634 and 20261223 (fresh, the run day) PASS.**
- **What voided it.** On seed 257, P1 (the machine slowed after the window) reads GATE: the gate is 2.04x and the
  probe 1.96x CPU and 1.98x FILE. The machine and the gate moved by the same factor, and ±5% jitter decides the
  strict comparison `max(parts) >= g`. **The rule has no tolerance on its own comparison, so a true machine
  slowdown reads GATE about half the time.** CL-1087's old vote had the same edge: its plant P1 avoided it only by
  planting the probe at 2.2x against an overrun of 2.0x.
- Every other plant read as stated on all three seeds, and today's reader was wrong on every plant on every seed.
  T1 printed no line, and T2 read STEADY.
- **Replay R (live record, 2026-12-08..23): no overturn.** No gate flips MACHINE<->GATE.
  - mc_f12_station, mc_f21_commit_route, mc_f46_register_shape, mc_f102_averaged_trading, mc_hunt_by_shape,
    mc_executor and mc_f100_vault_readers read STEADY from 12-19 on. Their October figure is printed with no vote
    word.
  - mc_f56_done_credit reads GATE (GREEN median 1.30x the window, probe about 1.0x), and so do mc_cl460_label_drift
    (from 12-21) and mc_f151_hook_upkeep.
  - mc_f91_session_accountability and five others read NO VOTE by count.
  - Through 12-13 every gate reads BASELINE FORMING. On 12-14..18 every gate reads NO VOTE, because no after-window
    GREEN runs exist yet.
- **Plant tests on the build:** 18 collected, 17 passed. The failure is P1 at seed 257, the same edge
  (`research/data/R-F257-vote/plants_on_build.txt`). On HEAD all 10 F257 nodes were RED
  (`research/data/R-F257-vote/plants_on_head.txt`).

**Where a build does not move the verdict, that is the finding (R3):** the same-window reference is right (the
replay is stable and no plant other than P1 failed), but a vote between two noisy ratios needs a tolerance.

## 6. Repair pre-registration, committed alone before the repair (2026-12-23)

**One change, nothing else:** MACHINE when `max(parts) >= g / BAND`, i.e. the probe explains the gate's move to
within the same ±10% band. Otherwise GATE. **BAND is reused (1.10), not new.** Everything else in section 4
stands: the plants, twins, replay, overturn rule and seeds 257 and 1634, plus the run day.
- **P1 must read MACHINE** on all seeds.
- **P2 (probe 1.0x, gate 2.0x)** must still read GATE: 1.0 < 2.0/1.1.
- **P5 (CPU 1.0x, gate 2.0x, FILE n/a)** must still read GATE.
- **A new plant, P7 (the gate grew a little more than the machine):** probe 1.5x, gate 2.0x, so 1.5 < 2.0/1.1 =
  1.82. It must read GATE. This keeps the tolerance from swallowing a gate that grew beyond the machine.
- VOID rule as in section 4.

## 7. Step 4 results after the repair (2026-12-23)

**Simulation leg:** scripts/mc_f257_vote_reference.py

**Read against the repair pre-registration at d313aaf09 (section 6) and the gate at e2f9fc6f6.** Record:
`artifacts/f257_vote_reference/gate_20261223_repair_seeds_257_1634_fresh_20261223.json`. Console:
`research/data/R-F257-vote/gate_run_repair.txt`.
- **VERDICT GREEN. Seeds 257, 1634 and 20261223 (fresh) all PASS.**
  - P1 reads MACHINE on every seed, the edge that voided section 5.
  - P7 (probe 1.5x, gate 2x) reads GATE on every seed, so the tolerance does not swallow a gate that grew beyond
    the machine.
  - P2-P6 read as before, and today's reader is wrong on every plant on every seed. T1 prints no line, and T2
    reads STEADY.
- **Replay R: no overturn.** The words are unchanged from section 5 on the live record: no gate's ratio sat in
  the new tolerance zone.
- **Plants on the build:** `tests/test_f257_vote_reference.py` together with `tests/test_cl1087_machine_probe.py`:
  19 collected, 19 passed (`research/data/R-F257-vote/plants_on_repair.txt`).

**Agreement (final):** the code, record and research legs agree that the vote needs one reference, GREEN runs
only, and a tolerance on its comparison (section 5 found the tolerance empirically; it is the band CL-1087
already used). The legs still disagree on source 7 (B): whether any single-ratio vote can attribute per-gate
noise. On our record the replay shows no flips, so the vote stands, and the overturn rule keeps watching through
the 14-night read of the CL-1087 trial.

**RULINGS:** R-F257-V-1 is PROVISIONAL, self-resolved under addendum 718, and is Hussain's to confirm.
