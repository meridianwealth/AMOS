# R-CL1470 — why `mc_cl409_g4_intraday` reads RED: localised to CL-966 (F118, session A4, 2026-12-21)

F118-RELEASE-GATE-CLEARING, row CL-1470. Research only; nothing is built and nothing about the gate is changed (R3).

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, measured on our stores, and every option broken alone

### 1.1 The claim, with its file and its quote (R4)

`MILESTONE_LEDGER.md` addendum 1789's residual, the door row CL-1470: *"`mc_cl409_g4_intraday` reads RED on every
commit from 4f6d0408 (2026-11-19) and GREEN on every commit up to bd2750b6 (2026-11-17), with its gate file unchanged:
a code change in that 417-commit window moved a g4 per-seed invariant or plant"*. Routed below: step 1 (our own data),
and then the code at each commit. The row's own window is wrong, and so is its guess at the clause.

### 1.2 Which clause is red (measured on this tree, HEAD 5dac6165, 2026-12-21)

One full run as committed: `research/cl1470/head_run_2026-12-21.txt` (38 min 50 s).
- **Every invariant (I1-I7, deterministic) and every plant (P-stamped, P-unrel, P-silent, P-edge) is TRUE on all
  three seeds.** Sections C and D and decision A pass.
- **The red is decision B:** `{"B1_HOLD_over_END": false, ... "adopted": "B-END", "build_matches_decision": false}`.
  B1 (`scripts/mc_cl409_g4_intraday.py` `decide_b`) requires B-END's permissive rate to exceed B-HOLD's by at least
  0.05 (two-proportion p < 0.01) **in every seed x k cell**. Five of six cells clear it. **Seed 4090, k = 4 reads B-END
  49 of 999 (0.0490) against B-HOLD 0 of 243: one permissive count short of the margin.** B1 is false, so the decision
  adopts B-END, the shipped build is B-HOLD, and the gate reads RED.

### 1.3 It is deterministic

`research/cl1470/b_seed_driver.py` runs section B alone. Seed 4090 under `PYTHONHASHSEED` 0 and 1 reads the same
49 / 999 (`research/cl1470/b4090_hash0.json`, `b4090_hash1.json`). Hash-ordered iteration is not the cause.

### 1.4 The commit that moved it (each commit's code exported by `git archive`, never checked out)

`research/cl1470/find_flip.py` exports `adaptive_apex`, `scripts`, `config` and `tools` at a commit into the
scratchpad and runs section B there.
- bd2750b6 (the row's last GREEN): **53 / 999**. 4f6d0408 (the row's "first RED"): **53 / 999**, so above the margin.
  HEAD 5dac6165: **49 / 999**.
- **The row's window is wrong.** 4f6d0408's recorded RED was a base-side close run on 2026-12-09
  (`data/governance/gate_verdicts.jsonl`, side `base`, source `close`). Its own code reads above the margin, and its
  descendant 784e31aa read GREEN on 2026-11-19.
- No commit in bd2750b6..4f6d0408 touches the gate's import closure (`research/cl1470/closure.py`, 17 files). Nine
  commits after 4f6d0408 do. Over those nine (`research/cl1470/flip_over.py`): aa0f2359 reads 53, and **1e488098 reads
  49, so it is the first below the margin.**
- **1e488098 is F14 / CL-966 BUILT (session A11):** *"a weekend-stamped RETURN of a weekday instrument is folded into
  the next weekday before a return join, never read as a shared trading day"*. It changes `adaptive_apex/stats/alignment.py`
  (`fold_weekday_returns`) and `adaptive_apex/research/tail_correlation.py`, which is the return join behind the judge's
  g4 correlation. The gate's synthetic worlds carry weekend-stamped returns for weekday members, so after CL-966 the
  daily join (B-END) is slightly less permissive.

### 1.5 What this is, and what it is not

- **It is a ruled build moving a gate pinned on the old shipped behaviour**, the class CL-1095 found (addendum 1789),
  at a one-count margin. B-HOLD, the shipped arm, still reads 0 permissive in every cell. What fell is B-END's excess
  over it, in one cell, by one count.
- **It is not a defect in CL-966, and not a broken invariant or plant.**
- **Nothing about the check may change to accommodate the build (R3).** Re-registering the gate's B section on the
  post-CL-966 join, or re-reading B1's margin, is the §46.3 route with its own evidence and ruling. It is owed as
  CL-1470's four steps and is not taken here.

### 1.6 The options, each broken alone

| Option | Broken by (measured above) | Standing |
|---|---|---|
| O1 leave the gate as pre-registered; it reads RED | The red is true to its own rule. But it holds every release build's gate at FAIL on a one-count crossing that a ruled build (CL-966) caused, while the shipped arm (B-HOLD) reads 0 permissive in every cell | stands, at the cost of a standing red no fix can clear |
| O2 re-register section B on the post-CL-966 join (a new pre-registration, the same margin, a fresh run) | It is a change to the check after the build moved it, so it is the §46.3 route with its own ruling. A re-run on the same seeds would be read knowing seed 4090 sits at the margin (a reused holdout) unless fresh seeds are declared | stands, only by §46.3 with fresh seeds |
| O3 carry the gate onto the shipped path as addendum 1789 did for CL-1095's three gates | Here no arm is mis-pinned. B-END, B-HOLD and B-SPLIT all run through the shipped join; what moved is the margin's outcome. Carrying it would mean changing the decision, not the path | broken: it does not fit this case |
| O4 revert or narrow CL-966 so B-END reads 53 again | It undoes a ruled build to turn a gate green, which R3 forbids outright | refuted |

**What step 1 leaves.** O1 or O2. Each is a ruling on a pre-registered gate, not engineering's call.

## Limits

- One seed x k cell decides. Whether other seeds sit at the margin was not read beyond the gate's three.
- The exported runs read the live cache where the code reaches for it (`series_clock._cache_dir` through `live_root`),
  as the release gate does. Exports and the tree agree at HEAD (49 both).

**Simulation leg:** scripts/mc_cl409_g4_intraday.py

**Agreement:** the gate's own record (decision B red, every invariant and plant green) and the exported runs (53 at
aa0f2359, 49 at 1e488098 and at HEAD) agree on the cause: CL-966's weekend-return fold moved one count across B1's
margin. They disagree with the door row's window (4f6d0408), which a base-side close record produced and which its
own code does not reproduce.
