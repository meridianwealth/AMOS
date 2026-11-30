# R-CL859-1: which rule reads the CL-655 gate's design decision, the four steps run fresh

F158-VRP-PATH-CACHE-KEY / CL-859. Session A10, worktree wt-A10, 2026-11-30. **Status: research. Nothing is built.**

*(Four-step: steps 1 to 4 complete; the simulation leg is declared at the end of section 4 and restated in section 5.)*

**Why this note.** `research/R-CL859-timing-verdict.md` section 11 (addendum 1398) left R-CL859-1 as a
self-resolved provisional: the gate reads its D1/D2 decision on the POINT ratio (P, in force as built, 442dc8eb),
and the paired-interval rule pre-registered in that note's section 10 (prereg 5febc1b1) failed its J3. It named
three options and recommended (I+). amos-assistant (2026-11-20 ~14:40Z) recorded (P) in force and asked for the
four steps on (I+) as their own act, one commit per step, in a fresh note. That note is the source here; nothing
in it is changed.

**The decision.** What reads CL-655's pre-registered rule *"prefer one that is also exact on S8 only if its added
per-config cost is under 10% of D1's whole walk"* (`research/R-CL655-vrp-path-key.md` section 7) on a machine
whose load moves:

- **P**: the point ratio `(cost["D2"] - cost["shipped"]) / cost["shipped"]`, each cost a best-of-15 timed in two
  sequential blocks (as built, `scripts/mc_cl655_vrp_path_key.py` `run`).
- **I**: the paired interval, n = 15 alternating pairs, order statistics 4 and 12, D2 only if the upper end is
  under 0.10 (section 10.1 of the source note).
- **I+**: the same with n = 31, order statistics 10 and 22.
- **O4** (named so it is broken, not silently passed over): the gate stops deciding and only reports the costs.

The 0.10 line is CL-655's and does not move under any option (R3).

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores say

Read 2026-11-30 ~13:30Z. Derived from data:

- **The gate's own records** (`artifacts/mc_cl655_vrp_path_key/`, six records of 2026-11-11, the live tree): every
  one reads `decision` D1_shipped, with `d2_overhead_vs_shipped` 0.317 to 0.386. Walk cost at seed 655: shipped
  0.00275 s, D2 0.00381 s, D0 0.00273 s per 1733-bar walk.
- **The CL-859 run record** (`research/R-CL859-gate/mc_cl859_run1_5febc1b1.json`, 120 runs per rule, seeds 655,
  20261111, 20261120): the point rule's 60 quiet readings run from **-0.038 to 0.835**, its 60 loaded readings from
  0.079 to 0.579. The paired interval's lowest upper end was 0.287 in both states. The cheap design (true
  overhead 0) was picked 54 of 60 quiet and 57 of 60 loaded; its highest upper end was 0.165 quiet and 0.147
  loaded; the median interval width 0.115 quiet and 0.052 loaded (cheap) and 0.136 and 0.061 (D2).
- **Who consumes `decision`** (R4 step 4): a grep of `adaptive_apex/`, `tools/` and `scripts/` for `cl655` finds
  only the gate, the CL-859 simulation and `tests/test_cl655_vrp_path_key.py`; the test asserts `decision` is one of
  the two designs and asserts `decide` on fixed samples, never the live value (442dc8eb). No code acts on the
  decision. Its reader is a person, or a later session, reading a record to know which design the evidence picks.
- **The digest**: `decision` and I3 are already outside it (442dc8eb), so no option here can move I6.

### 1.2 P, the point ratio (as built)

**Breaks.** On the record it picked a design that is about 30% dearer (paired 0.30 to 0.35) in **10 of 120** runs, 9
of them on a machine without my burners. A single reading on this machine spans -0.04 to 0.84 for one true value
near 0.32; it is not a measurement of the overhead, it is a sample of the load. Georges et al. (A, cited in the
source note section 8) name exactly this: single-number comparisons *"can even lead to incorrect conclusions."*

**What limits the damage:** nothing acts on `decision` (1.1), and the six standing records all read D1_shipped.
A wrong pick lands only in a record, where a reader may take it as the evidence choosing D2. That is the harm: a
record that states a design choice the evidence does not support, at about 1 run in 12.

### 1.3 I, the paired interval at n = 15

**Breaks on J3.** It never picked D2 wrongly (0 of 120), but it failed to pick a free design in 6 of 60 quiet and 3
of 60 loaded runs. Its upper end for a zero-overhead design reached 0.165. The interval's own sampling error is
the cause the record supports: at n = 15 the upper end is the 12th of 15 per-pair ratios, and a median width of
0.115 puts the upper end near 0.06 on a typical run and above 0.10 on the wide ones. It fails toward the status
quo (D1_shipped stays), never toward a dearer design.

### 1.4 I+, the paired interval at n = 31

**Breaks on its own premise, read from the record, unless the width falls faster than sampling theory says.** The
source note's case for I+ is that narrowing cures J3. For an order-statistic interval the width falls about as
1/sqrt(n): 15 to 31 pairs scales it by sqrt(15/31) = 0.70 (chosen a priori: the standard rate for a quantile
interval of i.i.d. draws; whether our pairs are i.i.d. is exactly what is unmeasured). Applied to the record, the
cheap design's highest upper end 0.165 becomes about 0.115, still above 0.10. So **I+ as stated is not shown to
reach 60 of 60**; on the record's own spread it would still miss on the widest runs, perhaps 1 to 3 in 60
(derived from data, by that scaling; not measured at n = 31).

Two further breaks, each alone:

- **Coverage is not the cure's only lever.** The miss is a one-sided question (is the overhead shown UNDER 0.10?),
  but the rule spends a two-sided 96.5% interval on it: at n = 15 the upper end alone misses high with
  probability 0.0176 (the source note, 10.1), and at n = 31 0.0147. A one-sided bound at the same 2.5% miss would
  sit lower. I+ keeps the two-sided construction, so part of its width is spent on the lower end, which the rule
  never reads.
- **Pairs are not independent if load arrives in bursts longer than a pair.** A pair is two walks of about 3 ms;
  a scheduler time slice is, to my knowledge, of the same order or longer (unsourced here; step 2 is to source
  it). A burst covering several consecutive pairs moves several
  ratios at once, which more pairs dilutes but does not remove. The record holds no per-pair ratios, so this is
  unmeasured here; step 4 must record them.

**Cost is not a break:** 31 pairs of 3 ms walks add about 0.1 s a gate run (derived from the walk cost in 1.1).

### 1.5 O4, the gate stops deciding

**Breaks on R3 and on CL-655's own record.** CL-655 fixed the rule before its run (*"the choice here ... is
engineering's, made by a rule fixed before the run"*). Removing the reading changes the check to accommodate the
build, which R3 forbids in the same act; it would go through section 46.3's route with its own evidence. Out.

### 1.6 What survives, and what the sources must answer

- **P** survives only as the status quo whose harm is bounded by nobody acting on the field; it keeps writing a
  wrong design pick into about 1 record in 12.
- **I** survives, with a measured conservative miss of 6 in 60 quiet.
- **I+** survives as a direction, not as stated: the record's own spread says n = 31 alone may not reach 60 of 60.
- **O4** is out.

Step 2 must find, quoted from primary sources: (a) whether a one-sided distribution-free bound on a median (or on
a paired difference) is the standard construction for a "shown below a line" question, and what it costs in
coverage; (b) how per-pair timing ratios behave on a loaded machine (independence, bursts), and what the
literature does about it (repetitions per pair, interleaving, outlier handling); (c) a source arguing the other
way, for the point minimum (Chen and Revels, already in the source note) or against equivalence-style testing of
performance; (d) how many repetitions the benchmarking literature finds sufficient to detect a 10% difference.

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-11-30 by a research-leg agent (WebSearch, WebFetch). Read failures, each limiting what follows: Abedi
and Brecht 2017 (ICPE, randomized multiple interleaved trials) and Kalibera and Jones 2013 (ISMM) could not be read
(undecodable PDF, ACM 403), so nothing from either is cited; Laaber et al. 2019 was read at the abstract only. The
fetch tool caps a verbatim quote at about 125 characters, so some quotes are one sentence or exact consecutive
fragments. Each row says where it was read.

| Grade | Source | Verbatim | Scope against our case |
|---|---|---|---|
| A | ICH E9, Statistical Principles for Clinical Trials, Fed. Reg. 63(179), 1998-09-16 (govinfo HTML, full text) | "For noninferiority trials, a one-sided interval should be used." "The approach of setting Type I errors for one-sided tests at half the conventional Type I error used in two-sided tests is preferable in regulatory settings." Also: "The issue of one-sided or two-sided approaches to inference is controversial" | A regulators' consensus guideline, graded A as its field's governing standard (the leg flags it: downgrade if preferred). Independent subjects; nothing on medians or serial dependence |
| A | Schuirmann 1987, J Pharmacokinet Biopharm 15(6):657-680 (abstract, Zenodo and Europe PMC) | "the Two One-Sided Tests Procedure, which leads to the same conclusion as the approach proposed by Westlake"; "uniformly superior" | Parametric, means, independent subjects; equivalence (two margins), ours is one margin |
| A | Hauschke, Steinijans, Diletti 1990, Int J Clin Pharmacol Ther Toxicol 28(2):72-78 (abstract, Europe PMC) | "the rejection of the two one-sided hypotheses at nominal alpha-level by means of nonparametric Mann-Whitney-Wilcoxon tests" | The distribution-free form, a Hodges-Lehmann shift in a crossover, not a sign-test bound on a median of ratios; replication not checked |
| A | Bulej, Horky, Tuma, Farquet, Prokopec 2020, ICPE, "Duet Benchmarking" (arXiv 2001.05811, ar5iv full text) | "performance fluctuations due to interference tend to impact similar tenants equally." "the duet procedure may not improve accuracy when comparing workloads with very different bottleneck resources" | Both designs at the SAME moment, not alternately; minute-long runs on cloud VMs; two-sided decision |
| A | Laaber, Scheuner, Leitner 2019, EMSE 24(4):2469-2508 (abstract) | "executing test and control experiments on the same instances (in randomized order) allows us to detect slowdowns of 10%" ... "or less with high confidence"; "Wilcoxon rank-sum manages to detect smaller slowdowns in cloud environments." | Two-sample difference tests on cloud VMs; the repetition counts behind "high confidence" not read |
| A | Barrett, Bolz-Tereick, Killick, Mount, Tratt 2017, OOPSLA, "Virtual Machine Warmup Blows Hot and Cold" (arXiv 1602.00602, ar5iv full text) | "11.8% of process executions showed some form of dependence" | A machine made quiet on purpose, JIT VMs; dependence exists even quiet; load-driven dependence not measured |
| B | (argues the other way; the authors maintain BenchmarkTools.jl, which uses this estimator) Chen and Revels 2016, arXiv 1608.04295 (ar5iv full text) | "using the minimum estimator for the true run time of a benchmark, rather than the mean or median, is robust to nonideal statistics"; "Consecutive timing measurements can fluctuate, possibly in a correlated manner," | One program's own time, not a paired ratio against a margin |
| B | (a self-published technical report; nothing sold) Kalibera and Jones 2012, arXiv 2007.10899 (ar5iv full text) | "We assume that measurements from a single execution are independent identically distributed." "For the initial experiment, we can set all these counts to the same value, say 30." "if at all possible, we should not use such small counts." | Mean ratio, i.i.d. assumed; 30 is the authors' a-priori start, not a measurement |
| B | (an unreviewed single-author preprint, June 2026; nothing sold) Melis 2026, arXiv 2606.17261 (abstract) | "adaptive mechanisms introduce temporal dependencies between measurements"; "we call for prioritizing performance differentials over absolute measures" | CPU adaptive mechanisms, not other tenants' load; its designs not read |
| B | (Microsoft sells Windows; a vendor's specification of its own OS) Microsoft Learn, "Acquiring high-resolution time stamps" | "PC RTC, 64 Hz, 15.625 milliseconds" (a table row, cells joined by commas here); for "a resolution of 1 microsecond or better ... choose QueryPerformanceCounter" | Timer resolution, not the scheduler quantum; the quantum's length on Windows 10/11 was NOT found in any fetched Microsoft document |
| B | (the PSF maintains CPython; a vendor note) Python docs, timeit | "the min() of the result is probably the only number you should be interested in." | One program's time; no evidence given |
| B | (the maintainers of pyperf, the CPython benchmark suite's tool) pyperf docs, "Analyze benchmark results" | "If you run a benchmark without tuning the system, it's likely that you will get outliers"; "Median and median absolute deviation (MAD) are robust statistics which ignore outliers." | No margin decision |
| B | (Google maintains the library) Google Benchmark docs, "Random Interleaving" | "Data shows it is able to lower run-to-run variance by 40% on average." | Second-hand: the data sits in an issue not fetched; variance, not coverage |

### 2.1 At the one-sided break (1.4, first further break): a correction, and what E9 says

E9 (A) answers the form: a one-margin question takes a one-sided bound, at half the two-sided level, 2.5%.

**Dated correction to 1.4, 2026-11-30, found writing this step: the "two-sided spend" break is WITHDRAWN at n = 15
and at n = 31 at E9's level.** Computed from Binomial(n, 0.5): the one-sided 2.5% upper bound on a median is the
12th of 15 (coverage 0.9824) and the 22nd of 31 (0.9853), the same order statistics the two-sided rule already
reads. It spends nothing on the lower end at these n. A one-sided bound sits lower only at a 5% miss (the 21st of
31), looser than E9's preferred level. So "go one-sided" is no lever unless the miss rate is relaxed, and E9 says
not to. Section 1.4's bullet stands in the text and is corrected by this note.

### 2.2 At the independence break (1.4, second further break)

Two A sources and two B find timing dependence (Barrett et al. measured it on a quiet machine; Chen and Revels and
Melis state it); one B assumes it away (Kalibera and Jones). Microsoft's own table puts the default tick at 15.625
ms, about five 3 ms walks, so one tick-driven preemption lands inside one walk and inflates one leg of one pair:
a heavy right tail on single ratios. The median is robust to such single outliers (pyperf, B); bursts spanning
several pairs are not, and widen the interval beyond the i.i.d. 1/sqrt(n) rate. **So 1.4's scaling argument (I+
reaching about 0.115) is if anything optimistic, and stands.** The remedies the sources use:

- **Same moment (duet; Bulej, A):** both designs run concurrently so interference hits both alike. Not taken:
  CPython runs one walk per process at a time, so a duet needs two processes the gate does not have, and Bulej
  warns it fails when the designs bottleneck differently (D2 adds hashing, a different cost).
- **Randomized order (Laaber, A; Google, B):** our order alternates deterministically, which ties a periodic
  burst's phase to the order. Randomizing which leg goes first, from a seeded generator (S8), is cheap.
- **The minimum within a leg (Chen and Revels, B; timeit, B):** argued for one design's undisturbed time. Applied
  INSIDE a pair (each leg a best-of-m), it trims the single-preemption tail before the ratio is formed, and the
  median across pairs handles what remains. No source tested this combination: **E**, worth pre-registering.

### 2.3 At the count (I+'s n = 31)

Kalibera and Jones (B) start at 30 a priori and warn against fewer; Bulej (A) used 10 runs of minutes each; Laaber
(A, abstract) detects 10% with randomized same-instance trials at counts not read. **No source gives the n a
one-sided bound against a margin needs for 3 ms paired walks.** n = 31 is consistent with B's a-priori start and
is not shown by any A source to suffice; that is left to our own measurement (step 4).

### 2.4 At P (1.2)

The sources arguing the other way (Chen and Revels, timeit) defend the minimum as an estimator of ONE design's
time. P uses exactly that, best-of-15 per design, but in two sequential blocks, which none of them covers, and which
Laaber's "same instances (in randomized order)" (A) and Bulej's "impact similar tenants equally" (A) both speak
against. Nothing found rescues P's 10 in 120.

### 2.5 What the sources say at each break

- **P:** still broken; no source covers unpaired sequential blocks.
- **I:** stands as the A-shaped construction (paired, same instance, a one-sided bound at E9's level, which the
  12th of 15 already is); its J3 miss is sampling width plus dependence.
- **I+:** the count is B-consistent, not A-shown; the one-sided lever is withdrawn (2.1); dependence makes the
  1/sqrt(n) cure optimistic (2.2).
- **Levers step 3 may refine with:** randomized leg order (A), best-of-m within each leg before the ratio (E),
  more pairs (B). The level stays at E9's 2.5% one-sided; the 0.10 line stays CL-655's.

## 3. Step 3: refined options and the recommendation

Written 2026-11-30 from sections 1 and 2. `tools/capability_inventory.py --check interleave` and `--check "best of"`
match no paired or interleaved timing helper (run 2026-11-30); the gate's own `_paired_overhead` is the one seam.

### 3.1 What every refined option keeps

- CL-655's line, 0.10, and its rule's shape: D2 only if exact on S1-S8 AND its added cost is shown under the line.
- `decide` as the one function every rule goes through (442dc8eb), and the decision kept OUT of the digest.
- E9's level (A, 2.1): the upper bound is a one-sided 2.5% bound on the median paired overhead, the order statistic
  `median_interval` already returns (12th of 15, 22nd of 31).

### 3.2 The refined options

Each is a change inside `_paired_overhead` only; `median_interval` and `decide` are unchanged.

- **I-r** (I refined): n = 15 pairs, the leg that goes first in each pair drawn from `random.Random(seed)` (S8:
  seeded, not the clock), replacing the fixed alternation (Laaber, A; Google, B). 30 walks.
- **I+r** (I+ refined): the same at n = 31. 62 walks.
- **I-m** (new, E): n = 15 pairs, randomized order, and each leg the best of m = 3 back-to-back walks of that
  design, so a preemption inside one walk (the 15.625 ms tick, about five walks, 2.2) is trimmed before the ratio is
  formed; the median across pairs handles what remains. m = 3 is chosen a priori: the smallest m whose minimum
  survives one disturbed walk in a leg. 90 walks.
- **I+m** (new, E): n = 31 pairs, randomized order, best of 3 a leg. 186 walks, about 0.6 s a call at 3 ms a walk
  (derived from the walk cost in 1.1); the gate calls it once a run, twice a gate.

P stays as the status quo it is (in force as built, R-CL859-1 (P)); O4 is out (1.5).

### 3.3 Break-test before adopting (the seven items of addendum 411)

- **Reused holdout.** The J3 failure was seen on seeds 655, 20261111, 20261120 on this machine. Step 4 runs on the
  R24 fixed seeds 655 and 20261111 (the world, not the noise, is what a seed fixes) plus a FRESH seed, and its runs
  are new timings; the bars are fixed before the run. What is reused is the machine, which is the machine the gate
  runs on: the question is this machine's.
- **Hindsight labels.** None: the truth is by construction (the cheap design's overhead is 0; D2's is about 0.32,
  paired, 1.1). Step 4 adds one design whose truth sits NEAR the line (3.4), constructed, not labelled after.
- **Small N per cell.** 60 runs per state per option. A bar of 60 of 60 catches a miss rate of 5% with probability
  1 - 0.95^60 = 0.954 (chosen a priori as the resolution the question needs). A miss rate under about 1% is not
  separable at this N; stated, not claimed.
- **Uncounted trials.** Four options are tried, not one. The adoption rule (3.5) is fixed before the run and picks
  the CHEAPEST option that meets every bar, so the choice among four is a pre-registered rule, not a pick of the best
  looking; all four results are reported whichever is adopted.
- **Cost differences.** 30 to 186 walks a call, 0.1 to 0.6 s a call; the gate takes minutes over 30 worlds already.
  Not a break. Reported per option.
- **A settled ruling it re-opens.** None. CL-655's line and rule shape are kept; (P) is a provisional in force,
  which this act exists to replace or confirm.
- **An existing module it duplicates.** None (inventory above); it edits the gate's own seam.

### 3.4 One gap the source note's bars did not cover: a design near the line

Section 10 of the source note tested a design at 0 and one at about 0.32. Neither tests whether a rule reads the
LINE, as opposed to telling 0 from 0.3. Step 4 adds two constructed designs: the shipped walk plus a busy-wait of
a fixed fraction f of the shipped walk's own median time, measured once per run before the pairs, with f = 0.05
(truly under the line) and f = 0.20 (truly over). A busy-wait, not a sleep, so it costs CPU as the walk does (a
sleep yields and would be timed differently under load). Chosen a priori: 0.05 and 0.20 sit a half-line either side
of the line, near enough to stress it and far enough that a correct rule can separate them at this N.

### 3.5 The recommendation

**Recommended: I+m** (31 pairs, randomized order, each leg the best of 3), subject to step 4, whose rule may
replace it with a cheaper option that meets every bar.

Why, at each break:
- It answers J3's cause on both legs section 2 found: width (more pairs; Kalibera and Jones, B, start at 30) and
  the single-preemption tail (best-of within a leg; Chen and Revels, B, used where their model holds, one design's
  undisturbed time; E, untested in combination).
- Randomized order is the A-backed construction (Laaber); the minimum inside a pair keeps the comparison paired.
- A wrong pick changes which design a record says the evidence supports; a miss keeps the shipped design. The
  rule stays strict at E9's 2.5%, so the cost of strictness is paid in walks, not in error rate.

**What I+m does that the check does not require (R3):** it makes the D2 pick a statement with a stated error rate
under load (2.5% one-sided per gate run, at the bound), reports the per-pair ratios so a later reader can see
the spread a record's decision rests on, and is tested against designs near the line, not only far from it.

**The adoption rule, to be fixed in step 4's pre-registration before any run:** the bars apply to every option;
the cheapest option (fewest walks: I-r 30, I+r 62, I-m 90, I+m 186) that meets all of them is adopted; if none
does, P stays in force and the result goes to amos-assistant.

## 4. Step 4: pre-registration (committed with `scripts/mc_cl859_rule_n.py` BEFORE it is run)

Session A10, 2026-11-30. Nothing in this section is changed after the first run; a correction is a dated note
below it.

**What is tested.** Step 3's four refined options (3.2), each a reading of CL-655's unchanged rule through
`median_interval` (the one-sided 2.5% upper bound, 2.1) and `decide`, against four designs whose truth is known by
construction:

| Design | Truth | A correct rule |
|---|---|---|
| D2 (CL-655's D2 path on its own cache) | about +0.32, paired (1.1) | never picks it |
| cheap (the shipped walk against itself) | 0 | picks it |
| f05 (shipped walk plus a busy-wait of 5% of its best time) | +0.05, under the line | picks it often (reported) |
| f20 (shipped walk plus a busy-wait of 20%) | +0.20, over the line | never picks it |

The busy-wait is a loop of iterations calibrated against the shipped walk's best-of-5 time in each call, so it
costs CPU as the walk does and slows under load as the walk does (a wall-clock wait would not, and would read
under its fraction under load). Each leg of a pair is the best of m walks; which leg goes first is drawn from
`random.Random("<seed>-<run>-<option>-<design>")` (S8).

**The world.** Seeds 655 and 20261111 (R24 fixed) and the run day 20261130 (fresh), 20 runs a seed, so 60 runs a
state. Two states: this machine as it is ("quiet": peer sessions may run), then with 24 spinning processes started
1 s before the first loaded run, as in the source note. 64 CPUs. Each run also reads P (as built) once.

**Bars, per option, each a count over the 60 runs of a state:**

| Bar | Statement | Basis |
|---|---|---|
| K1 NO WRONG PICK | D2 picked 0 of 60 quiet AND 0 of 60 loaded | a design about 30% dearer is never shown under 10% by a correct rule |
| K2 FREE DESIGN | cheap picked 60 of 60 quiet | J3 of the source note, unchanged; 60 of 60 catches a 5% miss rate with probability 0.954 (3.3) |
| K3 OVER THE LINE | f20 picked 0 of 60 quiet AND 0 of 60 loaded | a design truly over the line is never shown under it; at the 2.5% one-sided bound and a true 0.20, a pick is a tail event the bar should not see at N 60 (chosen a priori) |
| reported | f05 picks quiet and loaded; cheap picks loaded; per option and design the upper bound's min and max, the width's median, the median of per-run medians; P's readings | so the cost of each option's strictness near the line is on the record |

**Validity check V1 (the run is VOID, not a pass or a fail, if it does not hold):** on the quiet I+m readings, the
median of per-run medians lies in [0.03, 0.08] for f05 and in [0.15, 0.25] for f20 (chosen a priori: the
construction is shown to cost what it says within a little under half its own fraction, or the near-line bars do
not mean what they claim).

**Plant K0 (RED must fire):** P picks D2 at least once in the 120 runs. Derived from data: the source note's record
saw 10 in 120; at 1 in 12, P(0 in 120) is about 3e-5.

**Adoption rule, fixed now.** Of the options meeting K1, K2 and K3, the one with the fewest walks a call (I-r 30,
I+r 62, I-m 90, I+m 186) is adopted. The gate reads GREEN when V1 holds, K0 fires and some option is adopted.

**What each outcome means, fixed now.**

- **An option is adopted:** it is built into `_paired_overhead` (`run` then passes the paired interval to `decide`
  instead of the point pair), the test asserts the new construction on fixed samples (the order is seeded, the
  best-of is a min), and R-CL859-1 goes to amos-assistant as one ask: confirm the adopted option in place of (P),
  with this run. If the adopted option is not I+m, step 3's recommendation is overturned by this rule and the ask
  says so.
- **No option meets every bar:** P stays in force, nothing is built, and the result goes to amos-assistant with
  each option's counts; no re-run with other parameters in the same act.
- **K0 does not fire:** the plant did not fire today; the options' results are still read and reported, and the
  ask says the run cannot show the adopted rule fixes anything P got wrong today; the case rests on the source
  note's 10 in 120.
- **V1 fails:** the run is VOID for K3 and the f05 report; K1 and K2 are still read; the adoption is withheld and
  the construction is reported to amos-assistant.

**Prediction, stated now:** I-r fails K2 (the source note's 6 in 60 came from n = 15 width, which a random order
does not shrink); I+r fails K2 by 1 to 3 (1.4); I-m and I+m pass K2; every option passes K1; K3 passes for all
but possibly I-r. So I-m is the likely adoption, overturning the I+m recommendation on cost.

**Known limits, stated now:** one machine, one day; 60 runs a state cannot separate a miss rate under about 1%; the
"quiet" state is not idle; the busy-wait is a stand-in for a real dearer design and is a different instruction mix.

**Simulation leg:** scripts/mc_cl859_rule_n.py (pre-registered in this section, committed with it before its first run; results in section 5)

**Agreement:** before the run, the code (the gate decides on P, with the paired interval reported beside it, 442dc8eb), the vault (CL-655's 0.10 line and rule, unchanged; R-CL859-1 (P) in force as a provisional) and the research (paired, same-instance, randomized order and a one-sided bound at 2.5%: Laaber, Bulej, ICH E9, all A) agree that the line stands and that a single unpaired ratio cannot be read against it. They disagree on the estimator inside a leg (the minimum, Chen and Revels, B, against the median across pairs) and on the count (B's a-priori 30, no A source); section 5 is where our measurement settles both, by the adoption rule above.

## 5. Step 4 results, against the pre-registration at b810c0bc

**Run:** `py -3.14 scripts/mc_cl859_rule_n.py --seed 20261130`, the gate as committed at b810c0bc, unchanged, run
2026-11-30 ~15:20Z to ~15:35Z (831.5 s). Record kept whole: `research/R-CL859-1-gate/run1_b810c0bc.json`. Seeds 655,
20261111, 20261130; 20 runs a seed, 60 a state; 24 burners; 64 CPUs. Derived from data.

**Gate: GREEN.** V1 holds (quiet I+m median of medians: f05 0.039, f20 0.155). K0 fired: P picked D2 in **12 of
120** runs. Options meeting K1, K2 and K3, cheapest first: I+r, I-m, I+m. **Adopted by the pre-registered rule: I+r**
(31 pairs, seeded random leg order, one walk a leg; 62 walks a call).

D2 picks out of 60, per option and design:

| Option (walks) | D2 quiet / loaded | cheap quiet / loaded | f05 quiet / loaded | f20 quiet / loaded | K1 K2 K3 |
|---|---|---|---|---|---|
| I-r (30) | 0 / 0 | **59** / 58 | 56 / 55 | 0 / 0 | yes, **no**, yes |
| I+r (62) | 0 / 0 | 60 / 59 | 60 / 59 | 0 / 0 | yes, yes, yes |
| I-m (90) | 0 / 0 | 60 / 58 | 60 / 43 | 0 / 0 | yes, yes, yes |
| I+m (186) | 0 / 0 | 60 / 59 | 60 / 58 | 0 / 0 | yes, yes, yes |

Upper bound, min to max, and the median width, quiet then loaded:

| Option | cheap upper, quiet / loaded | f20 upper, quiet / loaded | width median (cheap), quiet / loaded |
|---|---|---|---|
| I-r | -0.005 to 0.130 / 0.001 to 0.148 | 0.140 to 0.239 / 0.113 to 0.426 | 0.028 / 0.043 |
| I+r | 0.000 to 0.053 / 0.002 to 0.106 | 0.145 to 0.210 / 0.111 to 0.318 | 0.010 / 0.022 |
| I-m | 0.000 to 0.056 / -0.002 to 0.132 | 0.153 to 0.233 / 0.135 to 0.494 | 0.008 / 0.036 |
| I+m | -0.002 to 0.012 / -0.001 to 0.100 | 0.112 to 0.178 / 0.104 to 0.271 | 0.005 / 0.021 |

**The prediction, scored as stated at b810c0bc:** I-r fails K2: **held** (59 of 60). I+r fails K2 by 1 to 3:
**wrong** (60 of 60). I-m and I+m pass K2: held. Every option passes K1: held. K3 passes for all: held. "I-m is the
likely adoption": **wrong**; I+r is. Step 3's recommendation (I+m) is overturned by the pre-registered adoption
rule, as section 4 said it could be.

**Read after the score (the score is not changed):**

- **Today's widths are far narrower than the source record's.** I-r's median cheap width is 0.028 quiet, against
  0.115 for the source note's I (fixed alternation, n = 15) on 2026-11-20. This run cannot separate the random order
  from a quieter machine today: the two were not run side by side. So the run does NOT show that randomization
  cured J3; it shows that on today's machine 31 pairs met every bar and 15 did not.
- **K3's margin is thin.** The f20 design's measured overhead is 0.155, not 0.20 (V1 admits it); its lowest upper
  bound was 0.104 loaded under I+m and 0.111 under I+r, so a design truly at about 0.15 came within 0.01 of being
  picked under load. A design truly at 0.11 to 0.12 would be picked some of the time; that is what a one-sided 2.5%
  bound at the line does, and it is reported, not barred.
- **Best-of-3 within a leg did not earn its cost.** I-m (90 walks) lost f05 picks under load (43 of 60) where I+r (62)
  kept 59; I+m matched I+r at three times the walks. The E-graded lever (2.2) is not supported by this run.
- **P (as built) picked a ~30% dearer design 12 times in 120**, against 10 in 120 on 2026-11-20: the defect stands
  on a second day.

**Limits:** one machine, one day; 60 runs a state cannot separate a miss rate under about 1%; the f-designs are a
busy-wait, a different instruction mix from a real design; the "quiet" state is not idle.

**The recommendation after the results, restated:** adopt **I+r** in place of (P): `_paired_overhead` at 31 pairs
with the leg order drawn from `random.Random(seed)`, `run` passing the paired interval to `decide`, the decision
outside the digest as now, the test asserting the construction on fixed samples. No line, scenario or threshold of
CL-655 moves.

**Simulation leg restated:** scripts/mc_cl859_rule_n.py, run 1 against b810c0bc, GREEN, record research/R-CL859-1-gate/run1_b810c0bc.json

**Agreement after the results:** the code (P, as built), the vault (CL-655's line) and the research (paired, same
instance, random order, a one-sided bound; A) now agree on I+r: the line stands, P misreads it (12 of 120 today),
and a paired one-sided bound over 31 randomly ordered pairs reads it without a wrong pick. They DISAGREE on two
points, both recorded: the minimum within a leg (B, Chen and Revels; E as applied) did not help here; and the count
that suffices is shown only on this machine today (B's 30 agrees; no A source sets it).

Graded restatement of what the decision rests on:

| Grade | What | Where |
|---|---|---|
| A | one-margin question, one-sided bound at 2.5% | ICH E9, section 2 |
| A | same instance, randomized order | Laaber et al. 2019, abstract, section 2 |
| B | start at 30 repetitions | Kalibera and Jones 2012, section 2 |
| D | I+r meets K1, K2, K3; P picks wrong 12 of 120 | this run, b810c0bc |

**Dated note, 2026-11-30 ~15:45Z, written after run 1 and BEFORE run 2 (it changes no bar, design, seed or option):** tools/ask_readiness.py reads run 1 NOT READY on G1, because the gate landed in the pre-registration's own commit b810c0bc instead of alone after it. Run 1 stands as recorded in section 5 and is not re-scored. The gate is now committed ALONE, with a docstring line only (no logic change), and run again (run 2) with the same command, seeds and bars. **Fixed now for the two runs together:** an option is adopted only if it meets K1, K2 and K3 in BOTH runs, and V1 and K0 hold in both; the cheapest such option is adopted; if run 1 and run 2 disagree on an option, that option is not adopted, and the disagreement is reported. This is stricter than section 4's rule read on one run, never looser.

## 6. Step 4 results, run 2, against the pre-registration at b810c0bc (gate as committed alone at 573ceeeb)

**Run:** `py -3.14 scripts/mc_cl859_rule_n.py --seed 20261130`, the gate as committed alone at 573ceeeb (logic
unchanged from b810c0bc), run 2026-11-30 ~15:55Z to ~16:10Z (853.6 s). Record kept whole:
`research/R-CL859-1-gate/run2_573ceeeb.json`. Same seeds, runs, burners and bars as run 1. Derived from data.

**Run 2: GREEN.** V1 holds (quiet I+m median of medians: f05 0.040, f20 0.159). K0 fired: P picked D2 in **7 of 120**.
Options meeting K1, K2 and K3: I+r and I+m. I-r failed K2 (59 of 60 quiet), and **I-m failed K2 (58 of 60 quiet)**,
which it had met in run 1.

D2 picks out of 60, run 2:

| Option (walks) | D2 quiet / loaded | cheap quiet / loaded | f05 quiet / loaded | f20 quiet / loaded | K1 K2 K3 |
|---|---|---|---|---|---|
| I-r (30) | 0 / 0 | **59** / 57 | 57 / 53 | 0 / 0 | yes, **no**, yes |
| I+r (62) | 0 / 0 | 60 / 60 | 59 / 58 | 0 / 0 | yes, yes, yes |
| I-m (90) | 0 / 0 | **58** / 54 | 59 / 51 | 0 / 0 | yes, **no**, yes |
| I+m (186) | 0 / 0 | 60 / 60 | 59 / 60 | 0 / 0 | yes, yes, yes |

Lowest f20 upper bound (the K3 margin), run 2: I+r 0.144 quiet, 0.112 loaded; I+m 0.118 quiet, 0.108 loaded.

**The two runs together, by the dated rule under section 4 (e51ea5fa, fixed before run 2):**

| Option | run 1 | run 2 | both |
|---|---|---|---|
| I-r | fails K2 | fails K2 | not adopted |
| I+r | meets all | meets all | **meets all** |
| I-m | meets all | fails K2 | disagreement: not adopted |
| I+m | meets all | meets all | meets all |

V1 and K0 hold in both (K0: 12 and 7 of 120). **ADOPTED: I+r**, the cheapest option meeting every bar in both runs.
The verdict of run 1 stands; run 2 confirms it, and narrows the passing set by dropping I-m.

**Read after the score (the score is not changed):**

- **n is what carries the result, not the minimum within a leg.** Both 15-pair options failed K2 in at least one run;
  both 31-pair options passed both. Best-of-3 bought nothing I+r did not already have, at three times the walks.
- **K3's margin stays thin under load** (lowest f20 upper bound 0.112 for I+r, run 2): a design whose true overhead
  is about 0.15 came within 0.012 of the line. Reported, not barred; it is what a one-sided 2.5% bound at the line is.
- **I+r's f05 misses** (1 quiet and 2 loaded of 60 in run 2) are a design truly under the line not shown under it;
  they keep the shipped design, the conservative failure.
- **The narrower widths than 2026-11-20 recur in run 2,** so the J3 failure of the source note is not reproduced at
  either n today; this run does not attribute that to the random order. The one-day, one-machine limit stands.

**The recommendation after both results, restated:** replace (P) with **I+r**: in `scripts/mc_cl655_vrp_path_key.py`,
`_paired_overhead` takes 31 pairs with the leg order drawn from a seeded generator, `run` passes the paired interval
to `decide` instead of `(p, p)`, the decision stays outside the digest, and `tests/test_cl655_vrp_path_key.py`
asserts the construction on fixed samples. CL-655's 0.10 line, its scenarios and its rule are unchanged.

**Simulation leg restated:** scripts/mc_cl859_rule_n.py, run 2 against the gate committed alone at 573ceeeb, GREEN, record research/R-CL859-1-gate/run2_573ceeeb.json

**Agreement after both runs:** the code (P, as built), the vault (CL-655's line, unchanged) and the research
(paired, same instance, randomized order, a one-sided 2.5% bound; A) agree on I+r: the line stands, P misreads it
(12 and 7 of 120), and 31 randomly ordered pairs read it without a wrong pick in 480 decisions over the two runs
(D2 and f20, quiet and loaded). They DISAGREE on two points, both recorded: the minimum within a leg (B; E as
applied) did not help; and the sufficient count is shown only on this machine today (B's a-priori 30 agrees; no A
source sets it).
