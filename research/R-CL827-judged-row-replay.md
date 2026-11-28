# R-CL827 — a judged verdict that cannot be replayed from its own row

*Session A10, worktree wt-A10, F09-LOOP-RECORD-UNTIMED, hand #4, 2026-11-19. Dispatched from batch B-7
(Hussain, 2026-11-19: "yes"). Sections are appended in the order the drill reached them; nothing above a
later section is edited except by dated strike.*

## 1. Route (R4, the defect claim with its file and its quote)

**The claim** (vault `05-build/open-items.md`, row CL-827): *"A judged G1 pass cannot be replayed from its
own row: AZN.US stoch_rsi (S-BG-22042, judged 2026-11-02, G1 PASSED) re-judged on BYTE-IDENTICAL consumed
rows reads G1 FAILED, and the row carries nothing that names which other input or code moved."* The locus is
`scripts/loop_background.py` `judge_survivor` and the row it returns.

Each step of the routing, in order:

1. **Our own cached data.** The live `data/loop_state/bg_failures.jsonl` holds one S-BG-22042 row. Its
   `data.consumed.digest` is `499b9975a4064bf3` over 3,279 bars, 2003-08-13..2026-11-02. The keys
   `convention_version`, `fill_convention` and `sample_reading` read `null`.
2. **The failing thing's own docstring.** `judge_survivor`'s docstring says of `fill_plan`: *"`None` (a
   direct caller, a test) is the same close, as before the ruling, and the block says so."* So the judge
   itself declares that a call without a plan prices every decision at the next close.
3. **Provenance and its scope.** The row's `record` block is `{"run_id": "bg-20261029T004529Z-85588",
   "judge_start_seq": 10812, ...}`. `loop_record.py` says of that block: *"WHEN and WHICH for the judged
   row: the run, the intent's seq it joins to"*. Its scope is the run, not the code and not the inputs.
4. **Who consumes the value.** A8's re-judge (`scripts/mc_f12_station_rejudge.py`, `_judge`) passed
   `fill_plan=lb._judge_fill_plan(...)` and computed `trips` from a flip count. Both are TODAY's inputs. The
   row did not say what the original call took.
5. **The store that records what happened.** `data/loop_state/bg_events.jsonl`, the run_start of
   `bg-20261029T004529Z-85588`: *"code": "r20261028-c10a975:6c8c414df2a044cb"*. **This step answers the
   code half.** The verdict was written by release r20261028-c10a975 (commit c10a9752). That release is
   still on disk under `releases/`, and `tools/release.py verify` reads it VERIFIED.
6. **The ledger.** A8's record (`research/R-F12-station-four-step.md` §12) reads: *"The cause is not
   identified, because the harness keeps no door for a passed row. This is a finding, not explained (R4
   clause (b))."*

**What the routing settles.** The code IS attributable today, but only through a join (row `record.run_id`
→ journal `run_start.code` → release id) that no tool performs and no reader was told about. The row
names no input other than the series. So the claim survives for INPUTS and is half-wrong for CODE. That
correction goes into the gap below, and the row text is not trusted whole (S15).

## 2. Own measurement (drill step 10, measured on this tree's releases, store named)

Script `research/R-CL827-gate/rj827.py` (it prints its result; run as `py -3.14 -I rj827.py <release root> R|N|F > out_X.json`), with its outputs `out_R.json`, `out_N.json` and `out_F.json`
beside it. How each arm was run:

- Each arm is one fenced process, using `counterfactual_cost_rejudge._init_worker`'s sandbox and
  `write_fence` (every arm `hermetic: true`).
- Each arm reads the live market cache read-only and is cut at 2026-11-02.
- Labels come from each release's own `filtered_labels`.
- The cost is the row's recorded 14.02 bps round trip, and the candidate is `GRIDS[family][1]`.

| arm | code | fill plan | digest | G1 | MinTRL (needs ≤ 752) | kc1 | kc3 (threshold) |
|---|---|---|---|---|---|---|---|
| recorded row | r20261028-c10a975 (journal) | — | 499b9975a4064bf3 | PASSED | 750.0578861040899 | 1.3648636714306333 | 14.556289275375763 (12.970857780220696) |
| **R** | release r20261028-c10a975 | none (the judge took none) | 499b9975a4064bf3 | **PASSED** | **750.0578861040899** | **1.3648636714306333** | **14.556289275375763 (12.970857780220696)** |
| **N** | release r20261119-784e31a | none (`fill_plan=None`) | 499b9975a4064bf3 | **PASSED** | 711.65 | 1.3649 | 14.556 (12.971) |
| **F** | release r20261119-784e31a | the loop's `_judge_fill_plan` | 499b9975a4064bf3 | **FAILED** | 2,367.7 | 0.961 | 7.482 (12.005) |

**What the table shows:**

- **R reproduces the recorded row to the last printed digit on every door.** The judge is deterministic on
  its own code and inputs, and the data did not move.
- **N** shows that today's code, given the inputs the original call took, still passes. MinTRL moved
  750→712. That is consistent with CL-362's constant mix, which A8's §12 measured lowering MinTRL on every
  finite row.
- **F** shows that adding ONE input, the fill plan (CL-476, R-CL476-1, ledger addendum 1019), is what turns
  the verdict to FAILED. It reproduces A8's kc1 0.96 and kc3 7.48. A8's MinTRL of 2,775 was under arm O's
  old mix, and F is 2,368 under the new one.

**Attribution: INPUT** (a judge input that did not exist when the row was judged). It is not data and not
a code defect.

**One stray write, stated.** The first run wrote its three `out_*.json` into the two release roots,
because the script `chdir`ed before resolving the output path. They were moved out at once. Both releases
then read `VERIFIED` (`tools/release.py verify`), and the second release's environment read *"OK — 6343
hashed files as built"*. The script now resolves the output first.

## 3. Differential (drill step 4)

- **D-a: the row lacks code identity.** Partly refuted by step 5. A release run's code is named by the
  journal join. A WORKING-TREE run's `run_start.code` is the release id (None) plus a sha256 of
  `loop_background.py` ALONE. That covers one file of the judge's closure, against the nine A8 proved.
  So code is attributable for release runs and NOT for tree runs.
- **D-b: the row lacks the judge's non-series inputs.** Confirmed by measurement: the single input that
  flips AZN is not on the row in any form. The row's `fill_convention` key is null because the code
  predated it, and nothing marks that as "no plan". The other inputs that reach a door are also absent:
  - `trips`;
  - the candidate (a station row records members, not the cited point);
  - the labels and their labeller version;
  - `capture_per_trip_bps` and `cost_basis`;
  - `order_charge`;
  - whether `fold_select` was supplied;
  - `bars_per_year`.
- **D-c: nondeterminism or data drift.** Refuted by arm R: identical to the last digit, and the digest is
  equal.
- **D-d: no replay route exists.** Confirmed. Rebuilding the judge's inputs took a hand-written harness
  (`rj827.py`), and A8's harness rebuilt them with TODAY's defaults. Nothing joins a row to its code or
  replays it on that code.

The evidence that separates them: R vs F at fixed data separates D-c from D-b; the journal join
separates D-a's two halves.

## 4. Gap (R3, named before the build)

**What is missing:**
- (1) The judged row records no inputs manifest. A reader cannot tell which of the judge's arguments a
  verdict stood on, nor that an argument was ABSENT (a pre-ruling call) rather than default.
- (2) No mechanism joins a row to the code that judged it. The join exists in the stores
  (`record.run_id` → `run_start.code`) but is performed by nothing.
- (3) No route replays a judged row on its recorded code and recorded inputs and attributes a
  disagreement to data, input or code.

**What the system does today in their absence.** A re-judge rebuilds inputs from today's defaults, finds a
disagreement, and records it as unexplained (A8 §12). Its V0 then excludes the row by name. A verdict of
record stands unauditable.

**What the mechanism does that the check does not require.** The check is "AZN's disagreement is
explained". The mechanism makes EVERY future judged row replayable by naming each input's identity. It
names a missing input as missing, never as a default. It attributes by swapping one factor at a time, on
any row, by tool.

## 5. Classification (drill step 6)

Recording plus a read-only replay tool. None of the STOP classes apply:
- no money, no venue order, no universe or compliance change;
- no §51 or §46.3 amendment, no append-only rewrite, no external send;
- **no new number in a decision path.** The inputs block is RECORDED and gates nothing, and `final` reads
  none of it.

K-class: the record's own completeness (F09's mechanism). No ruling is needed.

## 6. Pre-mortem (drill step 7) — "it failed in a month: why?"

1. A new judge argument is added and nobody adds it to the manifest, so the manifest silently goes
   incomplete. **Guard:** a test walks `judge_survivor`'s signature and refuses any parameter the
   manifest does not name.
2. The manifest records a digest of a fill plan, but the replay cannot REBUILD the plan from the digest,
   because the vendor's OHLCV file moved. **Guard:** the replay reports `INPUT_UNREBUILDABLE` with both
   digests, never a verdict on a different plan.
3. The replay runs today's code against an old release's inputs and calls a code change an input change.
   **Guard:** attribution is a fixed ladder of arms, each with one factor moved, and an arm that cannot be
   run is reported, never skipped.
4. The row grows too large (F58 measured a 9,293-byte widest row). **Guard:** digests, never payloads,
   for the series-sized inputs (labels, fill plan).
5. A strict reader raises on the new key (the CL-372 failure). **Guard:** the readers of the judged-row
   stores are checked in the focused set.

## 7. Reconciliation (drill step 9) — code, vault and research

- **Code** (what runs): `run_identity.py` (F107, addendum 859) already records per-run code identity for
  the HEALTH ledger. It does so by byte-offset claims, *"never a key on receipt rows"*. The creation loop
  is not one of its writers. Its own `run_start.code` names the release.
- **Vault** (what was ruled): addendum 717 ruling 1, *"Every record row carries the release id"*; addendum
  859, identity per run and never on the row (ruled for the health ledger; R-F107-1 met 717 through the
  join).
- They AGREE once the join is performed. Code identity stays per run, which is what the journal already
  does. **This build adds no code key to the judged row**, and resolves code through the join. The INPUTS
  are per row by nature: two rows of one run take different inputs. So an inputs block on the row is not
  what 859 forbade, which is identity on the row.
- **Research**: section 8, from the graded research leg.

## 8. Research, graded (drill step 8)

Fetched by a research-leg agent on 2026-11-19, which quoted from the source where it could render one.
The estate's own notes grade some of these differently. R-F107 grades Sandve B and the Sacred paper "A-".
R-CL135 and R-CL484 grade Sandve A. R-CL36-79 grades PROV-DM B, and R-CL652 grades it A. Those splits are
carried here, not resolved.

| Grade | Source | Quote | Scope / limit |
|---|---|---|---|
| A | Sandve, Nekrutenko, Taylor, Hovig 2013, *Ten Simple Rules for Reproducible Computational Research*, PLoS Comput Biol 9(10) e1003285 — grade note: (peer-reviewed; expert rules, not a replicated measurement; the estate splits A/B) | Rule 1: *"For every involved step, you should ensure that every detail that may influence the execution of the step is recorded."* Rule 3: *"As a minimum, you should note the exact names and versions of the main programs you use."* | Says WHAT to record, not how to attribute a difference. "Every detail that may influence" has no completeness test. That is pre-mortem item 1, which this build answers with a signature walk. |
| B | Sacred, the tool's own documentation, "Collected Information" — grade note: (open-source, self-described by its authors; they sell nothing, and it is not a measurement) | *"automatically discovers the python sources of an experiment and stores them alongside the run"*; *"also tries to auto-discover the package dependencies"* | Identity is recorded PER RUN, not per output row, which is what addendum 859 ruled and what the journal's `run_start` already does. Its "tries to" makes discovery best-effort. |
| A | W3C PROV-DM, Recommendation 2013-04-30, §5.1.3-5.1.4 — grade note: (a consensus standard; the estate splits A/B) | *"Usage is the beginning of utilizing an entity by an activity. Before usage, the activity had not begun to utilize this entity and could not have been affected by the entity."* | The shape of the manifest: the judge (activity) USED these inputs (entities) and GENERATED the row. It names no list and no digest. |
| A | Collberg & Proebsting 2016, *Repeatability in Computer Systems Research*, CACM 59(3) (**the other way**) — grade note: venue; the figures are SECOND-HAND (the publisher returned 403; read via the AcaWiki summary and the project page) | *"32% repeatable by team in less than 30 minutes"* of *"601 Papers"* | Recorded identities do not guarantee a re-run is possible: shared code often fails to build. The limit of its scope: third-party code. Here the code is our own frozen release, kept on disk and verified. The disk is the dependency, so the replay must report a release that is NOT on disk as UNREPLAYABLE, never substitute. |
| C | Drummond 2009, *Replicability is not Reproducibility: Nor is it Good Science*, ICML workshop (**the other way**) — grade note: (a position argument with no measurement; read in the author's own summary) | *"Simply replicating an experiment would add nothing."* | It concerns whether a scientific claim is supported, not why two runs of a verdict differ. Not leaned on. |
| A | Zeller & Hildebrandt 2002, *Simplifying and Isolating Failure-Inducing Input*, IEEE TSE (abstract), and Zeller, *The Debugging Book*, "Reducing Failure-Inducing Inputs" — grade note: (the paper) / **B** (the author's own textbook) | *"it also isolates the difference between a passing and a failing test case"*; *"Delta Debugging also assumes that the function under test is deterministic"* | Isolation by swapping holds only under determinism. That is why the replay's FIRST arm is recorded code plus recorded inputs, which must reproduce before any swap is read. Arm R did reproduce. |
| E | One-factor-at-a-time attribution under INTERACTING factors — grade note: (no source found) | — | Unsourced. The attribution ladder therefore reports which single swap reproduces the disagreement, and says INTERACTION when no single swap does, rather than assigning blame. |

**Reconciliation, completed.**
- The research (Sacred, per run; PROV, usage per activity) agrees with addendum 859's split: code identity
  per run, inputs per judged activity.
- Collberg's break is answered by the release model (CL-244): the code that judged a row stays on disk,
  verifiable. Where it does not, the tool says so.
- Delta debugging's determinism condition is met on this row by measurement (arm R), and is checked first
  on every replay.

## 9. Simulation leg (drill step 13)

No figure, threshold or policy moves. The inputs block is recorded and gates nothing, and the replay tool
is read-only. So step 13's trigger does not fire and there is no `mc_` gate. The plants (step 12) are
tests:
- RED: a row without the manifest replays as UNATTRIBUTABLE, naming the missing inputs.
- GREEN twin: a row with the manifest attributes.
- The AZN figures run through the attribution ladder must read INPUT `fill_plan`.

**Agreement:** the code (arm R reproduces exactly on the release the journal names), the vault (addendum
859: identity per run; 717: the release id reachable from every row) and the research (Sacred per run;
PROV usage; delta debugging's determinism first) AGREE on the shape:
- code by the per-run join;
- inputs by a per-row manifest;
- determinism checked before any swap.

They DISAGREE in two places:
- the A/B grade of Sandve and PROV across the estate's notes, carried and not resolved;
- whether a one-factor ladder is sound when inputs interact. No source settles this (E), so the tool
  reports INTERACTION rather than guessing.

## 10. Build (drill step 17) and the re-score (written after the build, 2026-11-19)

**What was built:**
- `adaptive_apex/research/judged_replay.py`: the manifest, the code join and the ladder.
- The `inputs` block on every judged row, in `scripts/loop_background.py` `judge_survivor`.
- `scripts/replay_judged_row.py`: the three fenced arms, read-only, printing their result.
- `tests/test_cl827_judged_replay.py`: 16 tests. The plant and its twin are
  `test_plant_row_without_manifest_is_unattributable_not_nondeterministic` and
  `test_twin_row_with_manifest_blames_the_judge`. Both fail on HEAD: the module does not exist there.

**What the mechanism does that the check does not require (R3).** The check was AZN's disagreement. The
mechanism covers every future judged row:
- each of its 16 door-moving inputs is recorded by identity;
- an absent input is recorded as absent;
- a signature walk refuses a new judge argument that is not in the manifest;
- the code is joined per run;
- the replay is a command on any strategy id, not a harness per case.

**The re-score.** `py -3.14 scripts/replay_judged_row.py S-BG-22042` (today-root `releases/current`,
r20261118-9af1181):
- the code join reads ATTRIBUTED to r20261028-c10a975;
- arm R PASSED with MinTRL 750.0578861040899, identical to the row;
- arm N PASSED (711.65);
- arm F FAILED (2,367.7).

Attribution: **INPUT, `fill_plan`**, with every input named RECONSTRUCTED, because the row predates the
manifest. The tool reaches by command what §2 reached by hand. The verdict moved: A8's §12 "not
identified" is now attributed.

*Dated correction, 2026-11-19, same session, before any commit of the build. Sections 8 and 9 said the
ladder "reports INTERACTION when no single swap does". Building it showed that with two-state verdicts
the ladder always ends at REPRODUCES, CODE or INPUT: if N differs from the recorded verdict and F differs
from N, F equals the record. A verdict-level interaction therefore cannot arise. The unsourced case (E)
is today's inputs moving in MORE than one field at once. That case is now reported as INPUT with `joint:
True` and the fields named, and is never split. Sections 8 and 9's sentence stands above as written,
corrected here.*
