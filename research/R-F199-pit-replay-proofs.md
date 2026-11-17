# R-F199 — PIT replay proofs: CL-58 (lookahead, survivorship), CL-59 (snooping), CL-57 (path)

Session A1, worktree wt-A1, cluster F199-PIT-REPLAY-PROOFS (handed 2026-11-17 by
amos-assistant). Base: `ca956e2c`. This note is built up part by part; each part
is committed as it completes. Part 1 is CL-58's LOOKAHEAD half.

The cluster's shared mechanism (addendum 1288, `research/R-CL770-open-by-status.md`
line 88): `adaptive_apex/research/pit_replay.py` `replay_judged`, called once, by
`scripts/loop_background.py` `judge_survivor` (CL-721, record-only). Four open
items named there, each re-read in the code on 2026-11-17:

| item | the code, quoted | file:line |
|---|---|---|
| `timing_skill` has no production caller | defined, called only by `scripts/mc_pit_replay.py:280` | `pit_replay.py:285` |
| `candidate_basis` is a literal | `candidate_basis="pre-registered",` | `loop_background.py:2519` |
| admissibility never gets the fix date or map version | `adm = admissibility(res, first_look_on=look_on, first_look_id=look_id)` | `pit_replay.py:516` |
| the universe half has no caller | `departures.py` reached by nothing on the loop path | `prospecting/departures.py:115` |

---

## Part 1 — CL-58, LOOKAHEAD

### Route (R4, the seven steps, stopped where answered)

**The claim, with its file and quote.** CL-58 (vault `05-build/open-items.md:656`):
*"anti-lookahead is prevented by construction and PROVEN by nothing"*, and *"No
gate plants a leaked rule into a replay and requires the replay to reject it"*.

1. **Our own cached data.** The live replay ledger `data/trials/pit_replays.jsonl`
   DOES NOT EXIST in the live tree (searched `data/trials/` and a `find` over
   `Adaptive_Apex_OneClick_Prod/data` and `releases/`, 2026-11-17 17:2xZ). The
   current release is `r20261111-b88fad4` (`releases/current/RELEASE.json`,
   commit b88fad4a), and the wiring landed after it (`be63db59`, 2026-11-16). So
   **no replay has ever run in a standing loop.** That is not a defect of this
   cluster (the release is Hussain's adoption act), but it means nothing on our
   stores can either confirm or refute the claim. Not answered here.
2. **The failing thing's own docstring.** `pit_replay.py:58-66` says the
   lookahead double-check is two plants: `timing_skill` (REPORTED, *"never a
   gate"*) and the refusal of a `"full-series"` candidate. Neither looks at the
   rule. The refusal reads a string the caller supplies (step 4).
3. **Provenance and its scope.** `replay_window` calls the SHIPPED engine:
   `step_paper` -> `signals = _rule_signals(family, params, series)`
   (`testing/t1_paper.py:312`), and `judged_positions` -> `position_path` over
   the WHOLE series (`pit_replay.py:461-475`). **So the replay is NOT
   point-in-time by construction.** It computes every position from the full
   historical series in one pass. The live paper engine is prefix-safe only
   because the live series ends today. A replay hands the rule the future it
   is meant not to have.
4. **Who consumes the value.** The block goes onto the judged row,
   `decides: False` (`pit_replay.py:501`), and is read by no verdict (CL-721
   "a", ledger 98402954). `candidate_basis` is the literal `"pre-registered"`
   (`loop_background.py:2519`), while the judged object is the STATION
   (`JUDGED_OBJECT = "station"`, `loop_background.py:2122`), whose members are
   *"merged at 0.95 on the development span"* (`judge_survivor` docstring). So the
   literal misnames a dev-chosen object, and the full-series refusal can never fire
   from the loop.
5. **The store of what happened.** See step 1: empty.
6. **The ledger.** Addenda 454/459 ran the leak plant on the real JUDGE (36 of
   48 cells moved, 2 passes from 0). Addendum 581 built the replay. Neither
   ran a leaking RULE through the REPLAY.
7. **External research:** section "Research" below.

**Answered at step 3, and the claim SURVIVES (clause (b)).** No step returns
a mechanism that would reject a rule reading a later bar on the replay path.
The structural preventions CL-58 lists (R-TB-3, `step_paper` decide-at-t-1,
`filtered_labels`) are each real. But none of them stops a RULE FUNCTION from
indexing `s[i+1]`, because the replay hands it `s` whole.

### Check what exists (S3)

`tools/capability_inventory.py --check` run on `survivorship`, `delisted`,
`index_membership`, `point-in-time`, `departures`, `planted leak`,
`lookahead`, `truncation`, `prefix`, `future bar`, `peek` (2026-11-17). The
modules that bear on this part:

- **`adaptive_apex/research/rule_bench.py:132` `causal(fn, s, p, ...)`**: the
  estate's ONE prefix-invariance check. It recomputes the position at each
  decision bar with every later close moved (`_changed_future`, alternately
  x0.5 / x1.7) and counts bars that moved. It also has `decision_bars`
  (`:118`): *"A causality check on random cuts reads GREEN against a leak,
  because a leak moves the DECISIONS"*. Called only at rule ADMISSION
  (`scripts/run_rule_bench.py`, `mc_cl577_rule_programme.py`), never on the
  replay path. **This part reuses it; it does not write a second one.**
- `scripts/mc_cl473_swing_families.py:157-182`: the same check, written inline
  for one admission. History, not a module.
- `uu_finder.assert_causal` (`research/uu_finder.py:354`): causal check for a
  FEATURE function with a different signature. Not reusable here.
- `runtime/parameter_store.py:364/368` `data_lookahead_ok` and
  `selection_lookahead_ok`: knowledge-time checks on a stored parameter, not on
  a rule's bar reads.

### Differential (step 4)

| | candidate gap | evidence that separates it |
|---|---|---|
| **G1** | **The replay path computes positions from the whole series, and nothing on that path proves the rule ignores later bars** | `t1_paper.py:312` and `pit_replay.py:461-475` (step 3). `rule_bench.causal` exists and has no replay caller (S3) |
| G2 | The shipped rules leak, and the replay faithfully reproduces the leak | **Refuted on a random walk, measured below:** all 27 families with a grid, 20 decision-bar cuts each, **moved 0**. G1 stands without G2: the gap is the missing PROOF, not a known leak. But five families had **0 decision bars** on a price-only walk, so the walk could not see them (see Measurement) |
| G3 | The leak is in SELECTION (the candidate was chosen on the window), not in the rule | Real, and a different mechanism: addendum 454's plant. On the replay path it is guarded by the `"full-series"` refusal, which reads the caller's literal. Kept as **Part 2** (the derived `candidate_basis`), not folded into G1, because a prefix proof cannot see a selection leak and a basis check cannot see a rule leak |
| G4 | The aux inputs (volume, VIX, aux series) leak, not the price reads | Real and narrower: `station_positions` registers aux series WHOLE (`averaged_position.py:330`, `with_inputs`), so a price-only perturbation is blind to an aux read of a later date. **Folded into G1's mechanism**: the proof must cut the aux inputs at the same bar, or it is blind to these families |

`fix_loop.py diagnose` is recorded with G1 and alternatives G3, G4.

### Gap (R3)

**What is missing:** a proof, on the replay path, that the positions the replay
trades were decidable from data up to each bar. **What the system does today
in its absence:** it computes every position from the full series in one pass
(`_rule_signals` / `position_path`), labels the result "point-in-time", and
records it. A rule that reads `s[i+1]` would be replayed, recorded and
summarised exactly like an honest one. The only lookahead guard on the path
reads a string the caller supplies.

**What the mechanism does that the check does not require.** The check is
"a planted leak is rejected". The mechanism also:

- **proves each family once per CODE VERSION** (a fingerprint of the bytes of
  the module defining the rule), so an edit to a rule re-opens its proof;
- **cuts the aux inputs at the same bar**, so the families that read aux are
  proven, not passed over (G4);
- **records UNSEEN as distinct from PROVEN**: a family whose window held no
  decision bar has proved nothing, and is retried on the next cell instead of
  counting as clean (CL-58's own principle: *"a harness that cannot see
  leakage cannot guard it"*, `mc_cell_prediction.py:33`).

### Classification (step 6)

Not money, not a venue order, not the universe or compliance, not a §51/§46.3
amendment, not an append-only rewrite, not an external send. **The replay is
record-only** (`decides: False`, CL-721 "a" ratified, ledger 98402954), so a
refusal changes what the row RECORDS, never a verdict. The number of cuts K is
therefore not a number on a decision path. It is an engineering parameter of a
check, chosen by the simulation (Part 1's Simulation). **Not parked.**
Engineering's.

### Pre-mortem (step 7) — "it failed in a month: why?"

1. **It was too slow and someone thinned it to nothing.** bollinger_squeeze
   takes 105 s for 20 cuts (measured). Answer: the proof is computed once per
   (family, code fingerprint), not per cell, and is cached on a ledger.
2. **A data-dependent leak hid on the proving cell.** A rule that leaks only
   on gaps, or only on big moves, may show no moved bar on the one series it is
   proven on. Answer: the proof samples DECISION bars, not random ones
   (`rule_bench.decision_bars`). It records the series it was proven on. The
   simulation measures detection against a RARE leak, and K is set from that
   measurement, not chosen.
3. **The fingerprint missed an edit.** A rule's helper lives in another module.
   Answer: the fingerprint covers the module file of the rule function AND
   `scripts/run_specifications.py`; a station's arithmetic (`spec_ensemble`,
   `station_doors`, `averaged_position`) is proven by a test, not at runtime
   (below).
4. **Aux families read as PROVEN while unseen.** Answer: the UNSEEN state, and a
   cut of the aux inputs.
5. **The refusal broke the judge.** Answer: `replay_judged` never raises (its
   contract, `pit_replay.py:490`). A refusal is the block's state.

### Research (step 8), graded

The literature on snooping and replay is already graded and quoted in tree in
`research/R-CL57-59-pit-replay.md` §3 (Arnott, Harvey & Markowitz 2019; Bailey,
Borwein, López de Prado & Zhu 2017; White 2000; Nosek et al. 2018; Shumway 1997;
López de Prado; Masters 2020). It is cited here, not re-graded. What this part
leans on:

| Grade | Source | What it contributes here |
|---|---|---|
| A | Arnott, Harvey & Markowitz, JFDS 2019, Category #4, quoted at `R-CL57-59-pit-replay.md` §3: *"no true out-of-sample data exist; the only true out of sample is the live trading experience"* | **ARGUES THE OTHER WAY** against reading too much into this part. A lookahead proof makes a replay MECHANICALLY honest. It does not make it unseen information, and the block keeps `forward_evidence: False` (R-L02-2) |
| A | White, Econometrica 2000, quoted in the same table | the selection leak (G3) is data reuse, a different mechanism from a rule reading later bars. Supports keeping Part 2 separate |
| B (self-published; sells the book and its C++ code) | Masters 2020, *Permutation and Randomization Tests for Trading System Development* | the permutation test `timing_skill` runs. It tests timing against chance and **cannot detect lookahead**: a leaking rule shows GREAT timing. So `timing_skill` is not CL-58's lookahead plant, whatever the docstring at `pit_replay.py:58` says. It gets its caller as a REPORT, and the prefix proof is the plant |
| D | this tree's measurement (below) | the cost and the clean result that shape the design |

No external source was fetched for this part. The CL-59 four steps (Part 4)
fetch and quote their own sources, as Hussain asked.

### Reconciliation (step 9)

- **Code** (what runs): full-series signal computation on the replay path; a
  prefix check that exists and runs only at rule admission.
- **Vault** (what was ruled): CL-58 asks for two plants *"run on"* the replay.
  Addendum 581 built `timing_skill` as one of them.
- **Research** (what is known): permutation tests answer chance, not leakage
  (Masters' own framing). A prefix-invariance check is the direct test of a
  rule's causality.

**The disagreement, and why:** the vault's 581 counted `timing_skill` as a
lookahead plant. That was an **assumption the literature does not support**:
a leaking rule passes a permutation test more easily, not less. So one of
CL-58's two plants never tested lookahead at all. The reconciled design keeps
`timing_skill` as a REPORT (its caller is wired in this part) and makes the
prefix proof the lookahead plant.

### Measurement on our stores (step 10)

**Measured on this tree, 2026-11-17**, with
`C:\Users\info\AppData\Local\Temp\claude\...\scratchpad\t_causal2.py` (to be
persisted as `scripts/measure_f199_replay_causality.py` with its artifact,
by CL-60's rule). Synthetic 8,000-bar log-normal walk, seed 7.
`rule_bench.causal(rs.SINGLE[fam], s, rs.GRIDS[fam][1], max_cuts=20)` over
all 27 families with a grid:

- **moved 0 on all 27.** No shipped rule reads a later CLOSE on this walk.
- **cost of a 20-cut proof, per family:** median ~0.8 s; the tail is
  bollinger_squeeze 105.2 s, aux_trend 44.3 s, log_corridor 20.5 s,
  volume_spike 17.5 s, lead_lag 14.3 s, aux_extreme 13.9 s. One signal pass
  costs 0.001 s (ts_momentum) to 8.5 s (bollinger_squeeze).
- **five families had 0 decision bars**: dead_cat, intraday_momentum,
  low_vol_rank, nr7_close, vrp_timing. These read aux inputs or intraday
  structure a price walk does not supply. The check PASSED them by seeing
  nothing, which is the UNSEEN state above, measured.
- The live replay ledger holds **zero rows** (step 1). The live reservations
  store `data/trials/holdout_reservations.jsonl` holds 12 rows, all
  `reserved_on 2026-10-20`. The pool's REGISTERED trials run 2026-08 to
  2026-11 (113,201 rows, 963 instruments, 24 families). So every replay of an
  existing (instrument, family) reads WINDOW-CONTAMINATED: CL-59's finding,
  restated in today's numbers (Part 4).

### Simulation (step 13) — planned

`scripts/mc_f199_replay_lookahead.py`, with an `R24` literal: worlds of
random walks and drifted regimes, the real 27 families, and four leak plants
on the shipped `replay_judged` path:

- next-bar read;
- a series-end read (`s[-1]`);
- a full-series normalisation;
- a RARE leak: reads the next bar only when it moves more than 2 sigma.

Each plant must read RED (refused). Each honest twin must read GREEN
(replayed). K is set to the smallest value that catches the rare leak in every
world, on a fixed seed and a fresh one. It is then checked against the
scenarios the research covered.

### Break-test (step 14)

- **Reused holdout:** none. The proof reads no return.
- **Hindsight labels:** none.
- **Small N per cell:** the proof is per family, and UNSEEN is not PROVEN.
- **Uncounted trials:** none. A proof is not a look at performance.
- **Cost differences:** none. No cost is read.
- **A settled ruling it re-opens:** none. CL-721 "a" (record-only) stands, and
  R-L02-2 (never forward evidence) stands.
- **An existing module it duplicates:** `rule_bench.causal` is IMPORTED, not
  copied. The new code is the replay-path wrapper (aux cut, fingerprint,
  ledger, UNSEEN).

**Agreement:** the three legs agree that the rule-level leak is unproven on the
replay path and that a prefix check is the test for it: the code by its
full-series computation, the vault by CL-58's words, the research by the
permutation test's scope. **They DISAGREE on `timing_skill`**: addendum 581
counted it as a lookahead plant, and the research says it cannot be one. The
measurement adds what neither said: the shipped rules are clean on prices, and
five are unseen by a price-only check.

---

## Part 2 — `candidate_basis` derived, not declared (G3). To come.
## Part 3 — CL-58, SURVIVORSHIP: the point-in-time universe. To come.
## Part 4 — CL-59, SNOOPING: four steps, one commit per step, ruling for Hussain. To come.
