# R-CL859 — the CL-655 gate's design decision rests on one wall-clock ratio, and a suite test asserts it

Session A10, worktree wt-A10, 2026-11-20. F158-VRP-PATH-CACHE-KEY, row CL-859 (eng, no ruling), logged
by A1 on 2026-11-18. **RESEARCH ONLY in this commit.** The build claim was refused under CL-692 (one
cluster per context window: A10 built F119 in this window), recorded as CR-20261120T140046Z-10. It
resumes after a clear, from section 9.

## 1. Route (R4)

The claim, with its file and quote: `tests/test_cl655_vrp_path_key.py`
`test_gate_plants_red_and_twin_green` asserts *"assert body["decision"] == "D1_shipped""*. In
`scripts/mc_cl655_vrp_path_key.py` `run`, the decision is *"("D2" if "D2" in exact_designs and
designs["D2"]["S8"][0] == 0 and d2_overhead < 0.10 ...)"*, and `d2_overhead` comes from two `_walk_cost`
calls, each a best-of-15 `time.perf_counter()`.

- Step 1 (our cached data): the row's measurement (A1, 2026-11-18): failed twice in focused sets with 12
  workers and once in two isolated runs, each reading D2. Reproduced here (section 4).
- Step 2 (the failing thing's own docstring): *"I3 (a wall-clock ratio) is the gate's to read on a
  quiet machine and is not asserted here, where a loaded machine flaked it once."* The test already
  excludes one timing verdict, and asserts the decision, which rests on the same kind of quantity.
- Step 3 (the provenance and its scope): `research/R-CL655-vrp-path-key.md` section 7, the decision rule
  fixed before the run: *"prefer one that is also exact on S8 only if its added per-config cost is under
  10% of D1's whole walk."* The 10% is pre-registered. Its scope is the cost on a quiet machine; nothing
  in it says how a single noisy ratio is read.
- Step 4 (who consumes it): the suite (focused sets of every builder whose paths import
  `run_specifications`), and the gate's I6 digest (section 3, second finding).

The defect claim survives.

## 2. Check what exists (S3, S4)

- A grep across `scripts/` for `perf_counter` beside a decision: other MC gates time things, but this is
  the one whose timing feeds a value a test asserts.
- No shared helper in `adaptive_apex/` for a paired or interval timing comparison was found
  (`tools/capability_inventory.py --check benchmark` is to be run at build start, and recorded).

## 3. Differential (step 4)

- **G-a. The test asserts a timing-decided value.** Separated by the docstring: the same test already
  excludes I3 for exactly this reason.
- **G-b. The gate decides on a single unpaired ratio with no interval.** Both designs are timed
  SEQUENTIALLY (all of shipped's 15 repeats, then all of D2's), so load that changes between the two
  blocks moves the ratio, and a point estimate against a line has no notion of "not shown". Separated by
  measurement (section 4): quiet, the ratio sits 0.25-0.39, far from 0.10; loaded, it spans 0.057-0.797.
- **Second finding, found reading the code:** `decision` is inside the body hashed into `digest`
  (`run`, the `json.dumps(body)` before `cost_seconds_per_walk_1733` is added). So I6, *"two runs, one
  digest"*, ALSO rests on the wall clock: a timing flip between the two runs reads as non-determinism.
  The timing figures themselves were deliberately added after the hash; the decision was not.

Both G-a and G-b are real. G-a alone (drop the assertion) leaves the gate deciding on noise and I6
exposed; that is turning the check green (R3).

## 4. Measured on our stores

Measured 2026-11-20 ~13:50Z on this machine (64 logical CPUs), with `C:/t/a10/m859.py`, which calls the
gate's own `_walk_cost` for shipped and D2 at seed 655, 8 times quiet, then 8 times while 24 processes
spin. Derived from data:

| state | d2_overhead, 8 runs |
|---|---|
| quiet | 0.295, 0.306, 0.321, 0.245, 0.310, 0.312, 0.393, 0.311 |
| 24 burners | 0.797, 0.243, 0.416, 0.057, 0.324, 0.121, 0.668, 0.103 |

Quiet: never near the line (minimum 0.245). Loaded: 1 of 8 below 0.10 (0.057), two more within 0.03 of
it. The loaded spread is wide in BOTH directions, which is what an unpaired, sequential comparison under
drifting load produces.

## 5. Gap (R3)

**What is missing:** a cost comparison that knows when it cannot decide. The gate reads one unpaired
ratio as a fact, and its decision travels into a suite assertion and into the determinism digest.

**What the system does today in its absence:** on a loaded machine the same code reads D2, the suite
goes red on whoever's focused set includes it, and I6 can read RED with no code change.

## 6. Classification (step 6)

No money, venue order, universe, compliance, amendment, append-only rewrite or external send. The 10%
line is pre-registered and is NOT changed (R3: nothing about the check is changed to accommodate the
build). Reading "only if its added cost is under 10%" as "only if it is SHOWN under 10%" (an interval
bound below the line) is a reading of a pre-registered rule, engineering's (CL-655's own note: *"the
choice here ... is engineering's, made by a rule fixed before the run"*). It goes to amos-assistant as a
provisional with its break-test (addendum 718).

## 7. Pre-mortem (step 7)

- **(i)** Pairing does not cancel this machine's load, because load arrives in bursts shorter than one
  walk. Then the interval is wide and the rule reads D1 (the status quo) more often, never D2 falsely.
- **(ii)** D2 becomes genuinely cheaper after a code change, and the stricter reading refuses to pick it
  on a noisy machine. That is the conservative failure; a quiet run picks it. A negative case is owed:
  a design known cheap (D2 replaced by the shipped walk itself, overhead about 0) must read D2.
- **(iii)** The test still flakes because something else in `run` reads time. Checked: `cost`,
  `_hit_cost` and the decision are the only timing reads; the first two are already outside the digest.

## 8. Research (step 8)

Fetched 2026-11-20 by a research-leg agent. Every PDF came back as compressed data the fetcher could
not read, so each quote is from an abstract, an abstract page or an HTML rendering, as labelled. The
Georges percentages are second-hand (a blog quoting the paper) and are NOT leaned on.

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| A | Laaber, Scheuner, Leitner, Empirical Software Engineering 2019 (abstract, research.chalmers.se/en/publication/?id=511491) | "executing test and control ex-periments on the same instances (in randomized order)" "allows us to detect slowdowns of 10% or less with high confidence" | Cloud microbenchmarks (AWS, GCE, Azure), Wilcoxon and bootstrap intervals; the closest to our case, but cloud VMs, not a loaded local suite |
| A | Georges, Buytaert, Eeckhout, OOPSLA 2007 (abstract, dri.es) | "prevalent methodologies can be misleading, and can even lead to incorrect conclusions." | JVMs; best-of-N against 95% intervals. The "up to 16%" and "3%" figures were read only via a blog, unverified |
| A | Kalibera & Jones, ISMM 2013 (abstract, kar.kent.ac.uk/33611) | "We also show how to present results with an effect size confidence interval." | DaCapo and SPEC; nothing on run order read |
| A | Mytkowicz, Diwan, Hauswirth, Sweeney, ASPLOS 2009 (abstract) | "Our results demonstrate that measurement bias is significant and commonplace." The remedy: "setup randomization" | Bias from setup (link order, environment size), not drifting load |
| B | (an unreviewed preprint; nothing sold) Kalibera & Jones, arXiv 2007.10899 (ar5iv HTML) | "We propose to construct a confidence interval for the ratio of mean execution times." | An interval for a ratio of MEANS, not of minimums |
| B | (argues the other way; the authors maintain BenchmarkTools.jl, which uses this estimator) Chen & Revels 2016, arXiv 1608.04295 (ar5iv HTML) | "choosing the smallest timing measurement will choose the sample with the smallest magnitude of error"; "variations never reduce the run time" | One quiet benchmark with additive delay noise. It does not cover two designs timed one after the other while load drifts, which is our failure |

**Decided on A, shaped by B.** Laaber et al. (A) and Kalibera & Jones (A) support comparing designs on
the same machine in randomized (here: alternating) order and reading an interval, not a point. Georges
et al. (A) say single-number comparisons mislead. Chen & Revels (B, against) are right that the minimum
is the right estimator of ONE design's undisturbed time, and the build keeps best-of within each pair's
reading where useful; their model does not cover the cross-design drift our measurement shows. No
source was found for dropping the timing assertion alone (option c), which is consistent with R3.

**Reconciliation (step 9).** The code (what runs) decides on one unpaired ratio. The vault (what was
ruled) fixes the 10% line, pre-registered at CL-655, and is silent on how noise is read. The research
says a decision against a line needs paired or randomized runs and an interval. Why they disagree: an
unbuilt intent (the line was set on a quiet-machine reading; nothing said how a loaded one is read).

**Agreement:** the three legs agree that the 10% line stands and that a point ratio cannot be read
against it on a loaded machine. They disagree only on the estimator (minimum against an interval), and
our measurement, which shows drift between the two blocks, decides for the paired interval.

## 9. Proposed build, and the pre-registration owed BEFORE it (resume here after the clear)

Build (scripts/mc_cl655_vrp_path_key.py, tests/test_cl655_vrp_path_key.py):

1. `_paired_overhead(seed, repeats)`: warm both designs, then per repeat time one shipped walk and one
   D2 walk, alternating which goes first, and record the per-pair ratio. Return the sorted ratios.
2. The decision keeps the pre-registered rule and reads it on evidence: D2 only if it is exact on S1-S8
   AND the UPPER bound of a distribution-free interval for the median paired overhead is below 0.10;
   otherwise D1_shipped. The bound is chosen a priori: for n = 15, order statistics 4 and 12 bound the
   median at about 96.5% (binomial, n = 15, p = 0.5).
3. `decision` leaves the digest; the deterministic facts it rests on (`exact_designs`, D2's S8 count)
   stay in it. The interval is reported beside the cost figures.
4. The test asserts the deterministic facts and the decision FUNCTION on fixed ratio samples (a D2
   pick when the bound is under the line; D1 when it straddles), not the live timing decision, which
   is the gate's to read, as I3 already is.

Pre-registration (to commit BEFORE the first run): with 24 burners and quiet, 20 runs each of the old
point rule and the new interval rule. Plant RED: the old rule reads D2 at least once under load (we saw
1 in 8). Healthy GREEN: the new rule reads D2 0 times in both states. Negative case: with the cheap
design, the new rule reads D2 in every quiet run. Fixed seeds 655 and 20261111, plus a fresh one.

## 10. Pre-registration (committed with `scripts/mc_cl859_timing_rule.py` BEFORE either is run, and before the build)

Session A10, 2026-11-20 ~14:30Z, claim F158 granted at fa4805f8 (tree synced to 1df8812c). Inventory:
`tools/capability_inventory.py --check benchmark` lists 47 modules, none a paired or interval timing comparison;
`--check "paired timing"` matches nothing. The gate's own `_walk_cost` stays (it reports cost and feeds I3).

**10.1 What the build will add to `scripts/mc_cl655_vrp_path_key.py`, named here so the simulation can call it:**

- `_paired_overhead(seed, repeats=15, other=d2_content)`: one world as `_walk_cost` builds it; warm both designs;
  then per repeat k time one shipped walk and one `other` walk, the shipped one first when k is even and second
  when k is odd; return the SORTED list of per-pair ratios `(t_other - t_shipped) / t_shipped`. `other=None`
  times the shipped walk against itself (the cheap design of the negative case).
- `median_interval(ratios)`: for n = 15, order statistics 4 and 12 (1-indexed). Chosen a priori: their coverage of
  the median is P(4 <= B <= 11), B ~ Binomial(15, 0.5) = 1 - 2 x 576/32768 = 0.9648, so the upper bound alone
  misses high with probability 576/32768 = 0.0176. Any other n uses the same binomial construction.
- `decide(exact_designs, d2_s8_wrong, interval)`: "D2" only if D2 is exact on S1-S7, D2's S8 wrong count is 0, AND
  `interval[1] < 0.10`; else "D1_shipped" if D1_shipped is exact; else "none exact: drop". The 0.10 is CL-655's
  pre-registered line (`research/R-CL655-vrp-path-key.md` section 7), unchanged.
- `run`: the decision comes from `decide` on the paired interval; `decision` and the interval are written AFTER the
  digest is taken, beside the cost figures; `exact_designs` and D2's S8 count stay inside the digest.

**10.2 The simulation, `scripts/mc_cl859_timing_rule.py`.** For each seed (655, 20261111, and the run day as
`--seed`), and for each state (quiet, then with 24 spinning processes started 1 s before the first run), 20 runs.
Each run reads, in this order:

- **point rule** (HEAD's): `_walk_cost(None, seed)` then `_walk_cost(d2_content, seed)`; reads D2 when
  `(d2 - shipped) / shipped < 0.10` (D2's exactness facts are taken as true: they are seed-fixed and the gate's
  I1-I6 already pin them, so only the timing leg is simulated);
- **interval rule** (the build's): `decide(["D1_shipped", "D2"], 0, median_interval(_paired_overhead(seed)))`;
- **cheap design, interval rule**: the same with `_paired_overhead(seed, other=None)`.

**10.3 Bars, each a count over the runs above (60 per state, three seeds pooled):**

| Bar | Statement | Basis |
|---|---|---|
| J1 PLANT CAN FIRE (RED) | the point rule reads D2 at least once in the 60 loaded runs | derived from data: section 4 saw 1 in 8 loaded (0.057); at that rate P(0 in 60) = (7/8)^60 = 0.0003 |
| J2 HEALTHY (GREEN) | the interval rule reads D2 in 0 of 60 quiet AND 0 of 60 loaded runs | the true overhead measured 0.245-0.393 quiet (section 4), far above 0.10; a correct rule never picks D2 |
| J3 NEGATIVE CASE | the cheap design reads D2 under the interval rule in 60 of 60 quiet runs | its true overhead is 0; a rule that cannot pick a cheap design is a ban, not a reading (pre-mortem (ii)) |
| J4 reported, not a bar | point rule D2 count quiet; cheap design D2 count loaded; the interval widths, median and range per state | so the cost of the stricter reading is on the record |

**10.4 What each outcome means, fixed now.**

- All of J1-J3 hold: the interval rule is built as in 10.1 and the test asserts `decide` on fixed samples (section
  9 item 4). The reading "under 10%" = "shown under 10%" goes to amos-assistant as a provisional with this run.
- J1 fails (the point rule never flipped): the plant did not fire on this machine today, so the run cannot show the
  interval rule fixes anything; the result is recorded as such and the build's case rests on section 4 and on the
  I6 finding alone, stated so in the addendum. No re-run with more burners in the same act.
- J2 fails: the interval rule is NOT adopted. The build carries only the digest move and the test change; the
  interval rule's failure is recorded and goes to amos-assistant.
- J3 fails quiet: the rule is too strict to ever pick a cheaper design; it is NOT adopted, recorded, and goes to
  amos-assistant with the widths from J4.

Nothing in this section is changed after the first run; a correction is a dated note below it.

## 11. Results of the pre-registered run (prereg 5febc1b1), and what 10.4 says follows

Run 2026-11-20 ~14:15Z: `py -3.14 scripts/mc_cl859_timing_rule.py --seed 20261120` on the gate as at the working-tree
diff 9b997a1c over 5febc1b1 (section 10.1's three functions as named; `_paired_overhead`, `median_interval` and
`decide`'s logic are unchanged since, only `decide`'s docstring). Record kept whole:
`research/R-CL859-gate/mc_cl859_run1_5febc1b1.json`. Seeds 655, 20261111, 20261120; 20 runs each; 24 burners;
64 CPUs. Derived from data:

| Count of D2 picks, of 60 | quiet | 24 burners |
|---|---|---|
| point rule (HEAD's) | **9** | 1 |
| interval rule | 0 | 0 |
| cheap design, interval rule | **54** | 57 |

- **J1 HOLDS** (the plant fired): the point rule picked D2 once loaded (0.079), and NINE times "quiet" (-0.038 to
  0.099). The quiet state is this machine without my burners, not an idle machine: peer sessions run here. Section
  4's quiet reading (0.245-0.393, 8 runs) understated the point rule's error.
- **J2 HOLDS**: the interval rule never picked D2 (the lowest upper bound, 0.287, in both states).
- **J3 FAILS**: the cheap design was picked in 54 of 60 quiet runs, not 60. The highest upper bound for a design whose
  true overhead is 0 was 0.165 quiet (0.147 loaded); the interval widths' median was 0.115 quiet (0.052 loaded).
- **The gate reads RED. By 10.4 the interval rule is NOT adopted.** `run` still decides on the point ratio, passed to
  `decide` as `(p, p)`; the paired interval is computed and reported beside it. Which rule decides goes to
  amos-assistant (below). Nothing in section 10 was changed.

**Correction found while proving (a dated finding, not a change to section 10):** section 3's second finding and
pre-mortem (iii) said the decision was the only timing read inside the digest. **That was wrong.** `verdict` was in
the digest, and its **I3** (`cost["shipped"] <= 1.10 * cost["D0"]`) is a wall-clock ratio too. Found when the new
digest plant passed alone and failed under `-n 12`: the two runs' digests differed with every deterministic field
equal, because I3 flipped. Route step skipped: step 2 was read for the test's docstring, which names I3 as a
timing verdict, but the digest's body was not read field by field against it. The build moves I3 out of the digest
too (added back to `verdict` after the hash), and the plant now flips I3 as well as the decision.

**What the build does (R3), and what it does beyond the check:** the decision and I3 leave the digest, so I6 is
about the deterministic facts only; the test asserts those facts (both designs exact, D2's S8 count 0) and `decide`
and `median_interval` on fixed samples, never a live timing read. Beyond turning the test green: I6 no longer reads
RED under load on any gate run, the paired interval is on every record so the rule question can be read from
records, and `decide` is one function both rules go through.

**Plants and proof.** The three new tests fail on HEAD's gate (loaded into the test as the module, 3 failed); on the
build, `tests/test_cl655_vrp_path_key.py` 13 collected, 13 passed (10 before). Focused
(`tools/suite_time.py focused --run` on the three changed paths): 13 collected, 13 passed.

**The question for amos-assistant (a provisional, self-resolved to the status quo by 10.4):** the point rule
picked a design that is ~30% dearer in 10 of 120 runs (a wrong pick); the interval rule never did, but failed to
pick a free design in 6 of 60 quiet runs (a conservative miss that keeps the shipped design). Options: (P) keep the
point rule (as built now); (I) adopt the interval rule as pre-registered, accepting J3's miss rate; (I+) the interval
rule with more pairs (n 31: order statistics 10 and 22), which narrows the interval, pre-registered and re-run before
adoption. Recommendation: (I+), because a wrong pick changes shipped code and a miss does not, and narrowing is the
measured cure for J3 (widths 0.115). No line, scenario or threshold of CL-655 moves under any option.

**The CL-655 gate on the build** (`py -3.14 scripts/mc_cl655_vrp_path_key.py`, seed 655, 30 worlds, 2026-11-20
~14:30Z): GREEN, I1-I6 all true; decision D1_shipped; point overhead 0.946, paired interval 0.301-0.346.
