# R-CL80 — a spawn's origin is checked at its one owner, not stated by each caller (F05 / CL-80, session A1, 2026-12-04)

Hand: F05-SPAWN-ROUTE-AND-EDGE-MAP, row CL-80, batch B-2026-12-04 (Hussain, 2026-12-04: "thats okay create a new batch with those 8"). The row was re-opened by CL-770 (addendum 1288, under Hussain's "yes", ledger note f33d2db7). Its Status cell reads: *"Open: fixed in the creation loop; `loop_ku_pass.py`, `loop_ku_continue.py`, `loop_open_universe.py` and other side loops still pass the literal `mechanism-cited`"*. The earlier research on the same mechanism is `research/R-CL80-81-spawn-provenance.md` (L07, addendum 595). It is read and cited here, and not redone.

## 1. Route (R4, the defect claim with its file and quote)

**Claim:** a spawn can freeze `origin mechanism-cited` (and so `tier known_known`) for a strategy that cites no published effect. It still did after L07, in the live pool.

- **File and quote, the definition:** `adaptive_apex/research/spawn.py` `ORIGINS["mechanism-cited"]`: *"the strategy cites a PUBLISHED EFFECT from the known-knowns inventory ... Derives tier known_known."*
- **File and quote, the defect:** `scripts/run_bound_rejudge.py` `spawn_identity` returns *"(shape, origin) from the original's own REGISTERED episode row"*. The caller then passes `origin=ident[1]`, and `scripts/run_convention_recheck.py` does the same. So a re-check inherits the pre-L07 literal from the record it re-checks.
- **Steps 1 to 3 (cache, docstring, provenance):** the docstring defines the origin as an inventory citation. Nothing in `spawn()` checked it: the function tested only membership in `ORIGINS` and a non-blank reference.
- **Step 4 (consumer):** `grep` for readers of the frozen tier or origin (`strategy.tier`, the `tier ...` span of `basis`, `mechanism-cited` outside `spawn.py`) finds only `loop_first_pass.py`, which prints it. `tier_budget` is fed from the progress rows, as recorded in L07. So this is a provenance defect, not one that moves a verdict.
- **Step 5 (store):** the live pool is `data/trials/kc4_pool.jsonl`, measured in section 8.
- **Step 5 answered it, under clause (a).** The pool's rows contradict the inventory, which is that origin's owner.

## 2. Differential

- **(i) Stale register, nothing left open.** Ruled out. The side loops still carry the literal: 14 `origin=` sites in `scripts/` were a string literal or an inherited subscript at HEAD 1eb1feb7 (the plant `test_plant_no_production_script_states_or_inherits_an_origin` lists them).
- **(ii) Side loops only.** These are dormant: the last `S-CL-` spawn is dated 2026-08-28. They are runnable, but they are not what wrote the post-L07 rows.
- **(iii) No owner checks the claim.** Every caller states or inherits the origin, so each new caller and each re-check of an old record can repeat the defect. This is the one that fits the store: all 15 untruthful post-L07 rows come from the three re-check scripts (section 8).

(iii) is the gap. (ii) is a consequence of it.

## 3. Gap (R3)

**What is missing:** a check, at `spawn()`, that `mechanism-cited` names an inventory effect, and one derivation of the truthful origin for callers to use.

**What the system does today without it:**
- Each of 14 call sites states or inherits the origin.
- The re-checks lift `origin` from the original's pre-L07 basis prose.
- Three pilot predecessors are built directly as `SpawnedStrategy(origin="mechanism-cited", tier="known_unknown")`, so one record gives two answers.

**What the mechanism does that the check does not require:**
- It refuses at the owner for ANY future caller, not only the 14 sites the plant lists.
- It refuses a directly built record whose origin and tier disagree.
- It gives one derivation, `spawn.origin_for`, so no caller needs the inventory rule written out. Before this, the rule was written out in the loop, in `edge_screen`, and in each side loop.

## 4. Classification

Not a kept kind. The build touches no money, no venue order, no universe and no compliance. It writes no §51/§46.3 amendment and no append-only rewrite: the 9,507 historic rows keep their prose, forward-only as L07 ruled. It makes no external send and adds no new number to a decision path. The tier it corrects is consumed by nothing that decides (section 1, step 4).

R-CL-05 is obeyed, not re-opened. The tier stays derived and unsuppliable. What is now checked is the INPUT to the derivation. The correction is self-penalising (known_known carries 0.50 of the budget against known_unknown's 0.35), so it is the opposite of the gaming R-CL-05 guards against.

Engineering's.

## 5. Pre-mortem

Assume this failed in a month. Why?

- **(a)** A caller spawns a KK effect with no family, and the canonical family of its shape differs from the inventory's. `cross_sectional` is canonically `xs_momentum` while low volatility is `low_vol_rank`, so the spawn is refused. *Guard:* the creation loop passes `family=` for every KK effect, and `origin_for` then agrees. A refusal names the remedy.
- **(b)** A rule shares a KK shape and is filed under its own family (bollinger_squeeze on `breakout`). It is correctly lab-found now. If someone later "fixes" it by dropping `family=`, the canonical family would pass it as `breakout`. That residual is stated in section 10.
- **(c)** A dormant side loop is re-run and its pilot predecessor is refused. *Guard:* the predecessors now take `origin_for`, and their tiers already agreed with it.
- **(d)** The inventory gains an effect, and old spawns of that family read differently. That is intended: the origin is as of spawn.

## 6. Research, graded

The literature leg for the provenance question itself is in `research/R-CL80-81-spawn-provenance.md` §6 (ICMJE B, quoted; the COMPare/registry-discrepancy A sources and the Pham & Oh / Szollosi A sources arguing the other way, cited and not quoted, and it says so). It is carried, not redone.

The new question for this build is whether to check strictly at the one constructor or to trust each caller. A research leg read the following on 2026-12-04:

| Grade | Source | Depth | Quote, as read | Scope |
|---|---|---|---|---|
| B | RFC 9413, Thomson & Schinazi 2023 (IAB Informational; it promotes active protocol maintenance), https://www.rfc-editor.org/rfc/rfc9413.html | read | *"Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later."* | protocols between independent implementers; no data on internal registries |
| B, **ARGUES THE OTHER WAY** | RFC 1122 §1.2.2, the robustness principle, https://www.rfc-editor.org/rfc/rfc1122.html | read (the section) | *"Be liberal in what you accept, and conservative in what you send"* | hosts facing peers they do not control; RFC 9413 says this reading *"is no longer considered best practice in all scenarios"* |
| B as argument / C as evidence (personal blog, sells nothing) | Alexis King, "Parse, don't validate", 2019 | read | *"Doing that parsing up front, before acting on the data, can go a long way toward avoiding many classes of bugs"*; it calls scattered checking "shotgun parsing" | argument, no measurement |
| A- (peer-reviewed, correlational) | Kudrjavets, Nagappan & Ball, ISSRE 2006 | abstract only | *"with an increase in the assertion density in a file ... there is a statistically significant decrease in fault density"* | two Microsoft components; about assertion density, not where a check sits; the replication was NOT read |
| none | Meyer, "Applying design by contract", IEEE Computer 1992 | **not read, cited only** (scanned PDF) | none | his non-redundancy principle may favour the caller side; NOT leaned on |

**Decision basis:** nothing graded A settles where the check goes. The B sources favour one strict check at the boundary. The one source that argues otherwise (RFC 1122) is scoped to peers you do not control, and every caller here is the estate's own code. So the decision is shaped by B and made on our own measurement (section 8), which shows that the per-caller arrangement failed three times after L07. Meyer's possible objection, that a check should not be duplicated in caller and supplier, is met: the callers' own statements are REMOVED (each calls `origin_for`) rather than kept beside the new check.

## 7. Reconciliation

- **Code:** L07 fixed the one call it was handed. `spawn()` trusted every caller.
- **Vault:** the CL-80 cell, re-opened by CL-770, names the side loops.
- **Research:** favours one check at the owner.

Where they disagree, and why: the vault names the side loops, but the store shows they are DORMANT (last spawn 2026-08-28). The post-L07 writers are the re-check scripts, which no document named. The cause is an **unbuilt intent**: L07 fixed a call site, not the owner, so a new consumer of an old record (the CL-520 / CL-814 / CL-41 re-checks, written after L07) re-imported the defect. The register cell was right that the defect is open and incomplete about where it lives.

## 8. Own measurement (measured on this tree's live store, 2026-12-04)

Derived from data: `data/trials/kc4_pool.jsonl` in the live tree, read-only. The script was a scratchpad reader over `spawn.cites_inventory`, and its figures are carried here.

- 67,846 spawn rows parse. 29,006 of them are dated 2026-10-07 or later (post-L07).
- Rows reading `mechanism-cited` with no inventory effect of their shape and family: **9,507 in all**. 36 are `S-CL-*`, 9,456 are `S-BG-*` from before L07, and the rest are re-checks.
- **Post-L07: 15.** All 15 come from re-checks: `-PRE` 3 (`run_presample_rejudge`, last 2026-10-13), `-CC` 6 and `-CR` 6 (`run_convention_recheck`, last 2026-11-20). The families include stoch_rsi, macd, ma_cross, ma_crossover and divergence, all known-unknowns.
- The creation loop post-L07 writes **0** untruthful origins: `mechanism-cited` appears only on its five KK families.
- By L07's ruling, the historic rows stay as written (a pre-registration store is not rewritten).

## 9. Options, broken, and the choice

- **O1. Fix each of the 14 sites, no owner check.** This is L07's shape. It breaks on the measurement: the re-checks were written after L07 and re-imported the defect.
- **O2. Silently correct the origin inside `spawn()`.** Breaks: it hides which caller claimed what it cannot cite (RFC 9413's concealment point), and it rewrites a caller's stated input without telling it.
- **O3, CHOSEN. Refuse at `spawn()`, plus `origin_for` for callers, plus an origin/tier consistency check on a directly built record, plus all 14 sites moved to `origin_for`.**

Break-test for O3 (step 14):
- Reused holdout, hindsight labels, small N per cell, uncounted trials: none. No statistic is computed and no figure moves.
- Cost differences: none.
- A settled ruling it re-opens: R-CL-05. Obeyed, as section 4 says.
- An existing module it duplicates: the inventory check mirrors `edge_screen.ScreenRecord`'s known_known contract (shape match) at the spawn. It reuses `known_knowns.INVENTORY` and `shape_family_map.SHAPE_TO_FAMILY`, and adds no second table.

**No Monte Carlo.** No figure, threshold or policy moves. Origin is provenance, and nothing that decides consumes it (section 1, step 4).

**Simulation leg (planted run):** tests/test_cl80_spawn_origin_truth.py

Scenario coverage: the plants cover the four shapes of the defect, which are a literal on a KU family, a KK shape under another rule's family, a record whose origin and tier disagree, and an inherited origin. The twins cover a cited KK effect, a lab-found KU and a truthful respawn.

**Agreement:** code, vault and research agree that the origin must be truthful and that the side loops carry the literal. They DISAGREE on where the defect lives: the vault names the side loops, and the store names the re-checks, which no document named. The research is only B on the placement and favours the owner. The decision rests on our own store.

## 10. Stated limits, carried

- The 9,507 historic rows keep their prose (forward-only, L07).
- `cites_inventory` with `family=None` reads the shape's canonical family. A rule that shares a KK shape and is spawned WITHOUT `family=` would pass as the KK family. Every current KK caller either passes `family=` or spawns the inventory effect itself.
- `cites_inventory` tests (shape, family) against the inventory, not the citation text in `origin_reference`. A caller can still write a wrong citation for a right effect.

## 11. Contract (drill step 11)

- **Goes quiet:** no new `kc4_pool.jsonl` row dated after the landing reads `mechanism-cited` without an inventory effect of its shape and family. Measured by section 8's reader.
- **Must not move:** the creation loop's spawn count and tiers, which are already truthful.
- **By:** the next re-check run after landing.

## 12. Build and proof (2026-12-04)

- `adaptive_apex/research/spawn.py`:
  - `cites_inventory`, `origin_for`;
  - the refusal in `spawn()`;
  - `SpawnedStrategy.__post_init__`, which checks that origin and tier agree.
- 11 scripts move from a literal or `ident[1]` to `origin_for`: `loop_extended_pilots`, `loop_first_pass`, `loop_kk_queue` (2), `loop_ku_continue` (2), `loop_ku_pass`, `loop_open_universe` (2), `counterfactual_cost_rejudge`, `replay_judged_row`, `run_presample_rejudge`, `run_convention_recheck`, `run_bound_rejudge`.
- `tests/test_cl80_spawn_origin_truth.py`: 9 tests. On HEAD 1eb1feb7 the 5 plants FAIL and the 4 twins pass. With the build, all 9 pass.

### Break test F05-SPAWN-ROUTE-AND-EDGE-MAP#1
- attack the check's own claim :: the new refusal run over every post-L07 creation-loop row of the live pool (29,006 rows, 0 refused, so the loop is not stopped by it): `research/R-CL80-spawn-origin-owner.md` section 8, evidence@2596cb719d3a
- include files I did not write :: the AST plant walks every production script under `scripts/`, not only the sites I edited: `tests/test_cl80_spawn_origin_truth.py`
- vary the world size :: the whole pool (67,846 spawn rows, 9,507 untruthful) against the post-L07 slice (29,006 rows, 15 untruthful, all re-checks): `research/R-CL80-spawn-origin-owner.md` section 8
- try the obvious fix and show it is wrong :: O1, fix each call site with no owner check (L07's shape), broken by the re-checks written after L07 that re-imported the literal: `research/R-CL80-spawn-origin-owner.md` section 9
- run it where I did not write the tests :: the focused set over the changed files' consumers, 652 collected, 652 passed: `py -3.14 tools/suite_time.py focused --base 1eb1feb7 --run`
- reproduce on the unchanged code first :: 5 plants RED on 1eb1feb7, before any fix
- walk it on the AST, not on a string :: `_origin_args` in `tests/test_cl80_spawn_origin_truth.py` reads `origin=` keywords by `ast.walk`, so a comment or a string mentioning the literal is never counted
