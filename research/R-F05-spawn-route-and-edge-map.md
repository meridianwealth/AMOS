# R-F05 — how a strategy was born is a closed, versioned ROUTE the door reads, and F20's values ride on the birth record

*Cluster F05-SPAWN-ROUTE-AND-EDGE-MAP, faults CL-42, CL-43, CL-47, CL-56, CL-143 (and CL-310, logged by this
build). Handed to session prod-2f by Hussain through amos-assistant on 2026-10-17 under addendum 773. Modules
`adaptive_apex/research/creation_route.py` (new), `adaptive_apex/research/spawn.py`,
`adaptive_apex/research/trial_registry.py` (record version 2), `adaptive_apex/research/family_mechanism.py`
(mech-v3), `scripts/loop_background.py` (`run_cell_pipeline`, `judge_survivor`); gate
`scripts/mc_f05_spawn_route.py`; tests `tests/test_f05_spawn_route.py`; vault `06-reference/glossary.md` §21.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured or authoritative, not replicated (say
which) · **C** marketing or anecdote · **D** this estate's own measurement · **E** a priori, worth pre-registering.

---

## §0 — Pre-registration (written 2026-10-17 before the recorded gate run; the first UNRECORDED run and what it changed are stated in §8)

**The gap, in one line per row.** CL-42: `spawn()` has no notion of a route, so the ruling of addendum 533 R4
(three routes OPEN, two SHUT) is a ledger sentence and not a property of the door. CL-43: the only carrier of a
strategy's birth is the prose of `origin_reference`; nothing can group on it. CL-56: `edge_map`'s VALUES never reach
the birth record — every spawn reads `w_form="flat"` and the loop computes the map at the judge. CL-143: two spawned
families have no ruled mechanism and `multi_spawn_permitted` RAISES on them where its docstring promises a refusal.
CL-47: "mechanism" means three things in three modules and the glossary defines none of the creation terms.

**The rule.** (1) A closed, versioned vocabulary `creation_route.ROUTES` (`route-v1`) where every entry carries a
STATUS (OPEN / SHUT / UNRULED) and the ruling that gives it. (2) `spawn()` takes `route` as a REQUIRED keyword with
no default; it admits OPEN, refuses SHUT and UNRULED by name quoting the basis, refuses a blank or unlisted name;
`cross-sectional` additionally requires the family's ruled mechanism to be cross_sectional (R-CL-27's first
condition, read from the table). (3) The route is frozen on `SpawnedStrategy` and written as a FIELD of the KC4 row
(`RECORD_FIELDS_V2 = RECORD_FIELDS + ("route",)`); a row without the key predates the version and reads UNRECORDED
in every fold, never a route and never None-as-answer. (4) A respawn carries its predecessor's route and refuses to
change it. (5) `regime_weight_values` (F20) is frozen on the record as the caller fitted it in sample; `None` is a
stated absence. (6) `FAMILY_MECHANISM` gains `stoch_rsi` and `vcp` as time_series under `mech-v3` dated 2026-10-16
(addendum 759), v1/v2 entries unchanged. (7) As its OWN act (R3): `multi_spawn_permitted` returns a refusal on an
unlisted family instead of propagating `MechanismMisuse`; `mechanism_of` keeps raising (the judge's contract).
(8) The three senses of "mechanism" are stated once (`spawn.ORIGINS`) and the vault glossary gains the creation
terms with their owners.

**The adoption rule.** The door and the record are adopted only if, on planted creation days through the REAL
`spawn()` into a temporary pool: every spawn row carries the route as a key (I1); the fold reproduces the planted
counts exactly and reads planted version-1 rows as UNRECORDED (I2); every SHUT / UNRULED / unlisted / blank attempt
is refused by name and writes no row (I3, I3b); the frozen F20 values equal the estimate passed (I4); a respawn
carries its route and an override is refused (I5); CL-143's sixteen are ruled and v1/v2 unchanged (I6); the check
half never raises (I7); two runs on one seed agree (I8) — each at 0 fails on every seed, fixed [5, 143] and the
run day. Five plants (a default route, a door that ignores status, a prose-only route, a table edited in place, a
propagated raise) must each go RED on at least one invariant on the same worlds.

**Prediction, fixed before running (D, from station 1):** the live pool's spawn registrations read UNRECORDED to a
row (no key exists), the judged rows carry no `mechanism` key (none was ever written), and the route fold is empty
until the deploy gate restarts the loop on committed code. Recorded whichever way.

**What is NOT built, stated beforehand:** no budget by route (CL-43's conditional ruling is owed only "if budget
is allocated by route"); no nominator for the hold/premium or bucket-verdict routes (F15's rows CL-74 / CL-75 own
them — this fold opens the DOOR they will walk through and records how many have walked, which is zero today); no
application of the regime weights (R-CL-09's default case stands; `regime_weight_test` applies, spawn records); no
rename of F17's literal `mechanism-cited` (it is the spec's word, v21 line 164 — a §51 act); no new mechanism
RULING beyond what addendum 759 gave (every further entry is Hussain's — see CL-310).

## 1. Gap (R3 — what is missing, and what the system does today in its absence)

| row | missing | today, measured on this tree (D) |
|---|---|---|
| CL-42 | a door that reads WHICH routes are open | `spawn()` freezes whatever reaches it; 20 non-test call sites in 20 files, one standing (`loop_background`, in `daemon_manager.LOOPS`), none naming a route; addendum 533 R4's "stay shut" binds nothing in code |
| CL-43 | a field a fold can group on | 169,599 pool rows, 19,922 spawn REGISTRATIONS (39,838 rows with the spawn basis counting resolutions), 0 with any route key; 39,718 open with the prose "background sweep"; folds exist by hunt ARM and by TIER, none by route |
| CL-56 | F20's values on the birth record | every spawn reads `w_form="flat"`; `regime_weights_in_sample` exists on 2,626 of 5,486 judged rows (written at the judge since F20's recording landed) and on no frozen record; `w_form` key absent on every judged row |
| CL-143 | a ruled mechanism for `stoch_rsi` and `vcp`; a refusal, not a raise, on an unlisted family | `mechanism_of` raised on both; the judge caught it and recorded None — but **no store carried the judge's reading**: 0 of 5,486 judged rows have a `mechanism` key (the Judgement object had it; the row writer never wrote it) |
| CL-47 | one statement of what "mechanism" means where | three owners (`known_knowns` citation, `edge_screen.hypothesis`, `family_mechanism` class); `glossary.md` returned only scenario-domain hits for effect / shape / family / strategy / mechanism / convention |

## 2. Route (R4), run 2026-10-17 in order

| step | what it says | outcome |
|---|---|---|
| 1 own cached data | `data/trials/kc4_pool.jsonl`, `data/loop_state/bg_passes.jsonl` + `bg_failures.jsonl` (`scratchpad/f05_station1.py`, figures in §1) | all five claims SURVIVE; CL-143's "two of sixteen verdicts record mechanism=None" was true of the Judgement object and of no store |
| 2 the failing thing's own docstring | `spawn.py`: *"W(REGIME): RECORDED, NOT ACTED ON ... recorded as a string"* — the FORM was recorded, the values never; `family_mechanism.py`: *"Unlisted family -> no mechanism ruled -> multi refused, never guessed"* — the code raises | both claims sharpen: the docstrings state the intent the code misses |
| 3 provenance and its scope | addendum 533 R4 (routes), addendum 759 (mech-v3), R-CL-04 (one Spawn carrying an origin), R-CL-09 (flat w default), R-CL-27 (mechanism flag, "and nothing else"), R-CL-05 (tier derived) | the fix changes shape once: R-CL-05 means the ROUTE cannot carry the tier's work either — it is a record, never a budget or a hurdle |
| 4 who consumes | `creation_feedback.tier_rerule` reads PROGRESS rows (tier); `hunt_allocation` reads arms; nothing reads a route (none exists); `regime_weight_test.run_station` reads `strategy.w_form` and has no live caller (row L21, blocked on F19) | nothing downstream moves when the route and the values are recorded — the change is to the record |
| 5 the store | the pool's `basis` prose, the judged rows (keys listed in §1) | the two-owner finding of CL-310 (§8) |
| 6 the ledger | 533 (R1–R5), 595 (L07: the origin lied for 38,540 rows), 627 (L22: UU lead built), 694 (F04: the RULE's family is filed), 759, 773 | bounded the cluster: KU intake and "new-information" are not birth routes (§4) |
| 7 external research | §5 | reached only after 1–6 |

## 3. Differential — two candidate gaps and what separates them

**(a) The routes are unwired because the NOMINATORS do not exist** (CL-74's hold route, CL-75's bucket verdict)
— then F05 should build nominators. **(b) The routes are unwired because the DOOR has no notion of a route** —
then any nominator built later would freeze a strategy nobody could tell apart from a sweep's. The evidence that
separates them: L07 (addendum 595) — a single literal passed for everyone produced 38,540 of 38,540 records reading
one tier; the loop's existing six alternative runners (`loop_first_pass`, `loop_kk_queue`, ...) already reach
`spawn()` and are indistinguishable from the sweep in the record. So (b) is the gap this cluster owns; (a) is F15's
(its rows carry their own YES rulings), and the honest reading of "nine of ten cannot reach spawn()" after 533 R4 is:
three MAY, by ruling, and the door must know which. Premature closure on (a) would have had this session build a
nominator in another cluster's files.

## 4. Classification and the ruling boundary

Inside the delegation interval: a record field, a door that reads a ruling already given, a versioned entry Hussain
already ruled (759), a check repair as its own act, glossary entries (vault reference, not ledger). Outside, and
NOT taken: opening or shutting any route (ruling — the vocabulary carries 533 R4 verbatim); a budget by route
(CL-43's conditional); any new mechanism entry (CL-310, raised); renaming the spec's F17 literal (§51). The
two routes CL-42 lists that are NOT births: *KU hypothesis intake* (a hypothesis admitted to the sweep's list is a
vocabulary act, 533 R1/R3, and its strategies are sweep-born) and *new-information* (the aux families spawn THROUGH
the sweep since F04). Both are mapped in `creation_route`'s docstring table so a reader of CL-42 finds them.

## 5. Pre-mortem — "the fix failed in a month: why?"

1. *A caller forgot the route and the door let it through.* Prevented in the signature: no default (plant
   `--plant-default-route`, I3b). 2. *A SHUT route was wired early and froze a strategy.* The door quotes 533 R4
   and refuses (I3). 3. *Someone grouped judged rows by route and found 0 — and read it as "no route is used".*
   The fold says UNRECORDED by count, and the note says the live rows predate the version (§0 prediction). 4. *The
   pool's reader broke on the 169,599 old rows.* `read` requires version 1's thirteen fields and reads `route` by
   `.get` — tested on a planted version-1 row. 5. *The F20 values recorded at spawn disagree with the judge's.* Both
   call `creation_feedback.regime_weights` on the same `dated[:dev_n]` window with `window_kind="in_sample"`; the
   judge's copy stays on the judged row, so a disagreement would be visible, not hidden. 6. *mech-v3 was edited
   rather than added.* v1/v2 entries pinned by literal (I6, plant `--plant-table-edited`). 7. *The nine families
   CL-310 names keep reading None and nobody notices.* The judged row now CARRIES the reading, and the gate's real
   leg lists them by name.

## 6. Research, graded

| # | source | grade | what it says, and what it does for this build |
|---|---|---|---|
| 1 | Arnott, Harvey & Markowitz, *A Backtesting Protocol in the Era of Machine Learning*, J. Financial Data Science 1(1), 2019 (SSRN 3275654, read in PDF) | **B** (peer-reviewed protocol paper; a protocol is not a replicated finding) | Category #1 *"Research Motivation — a) Establish an ex ante economic foundation"*; Category #2 *"Multiple Testing and Statistical Methods — a) Keep track of what is tried"*. The ROUTE is "how this was tried", recorded at the moment of trying; the protocol asks for exactly that record and for nothing to be decided from it after the fact |
| 2 | Nosek, Ebersole, DeHaven & Mellor, *The preregistration revolution*, PNAS 115(11), 2018 | **A** | *"Preregistration distinguishes analyses and outcomes that result from predictions from those that result from postdictions."* F20's values recorded BEFORE the pilot (in sample) are a prediction; the same values written only at the judge are a postdiction of what the judge saw. CL-56's fix is the timing, not the arithmetic |
| 3 | McLean & Pontiff, *Does Academic Research Destroy Stock Return Predictability?*, J. Finance 71(1), 2016 (97 predictors) | **A** (replicated: Jacobs & Müller 2020 JFE, international) | returns *"26% lower out-of-sample and 58% lower post-publication"*. How a predictor entered the record (published / in-sample found) PREDICTS its decay — the one empirical reason a route is worth recording as a key rather than prose |
| 4 | Lo & MacKinlay, *Data-Snooping Biases in Tests of Financial Asset Pricing Models*, RFS 3(3), 1990 | **A** — **the other way** | tests built from properties of the data mislead; *"the effects of this type of data snooping can be substantial"*. A route label protects nothing: a sweep-born and a lead-born strategy snoop the same data. Shapes the build: the route is a RECORD and never a hurdle, deflation (KC4) stays the protection, and `creation_route` allocates nothing |
| 5 | Goyal & Jegadeesh, *Cross-Sectional and Time-Series Tests of Return Predictability: What Is the Difference?*, RFS 31(5), 2018 | **A** | CS strategies are *"zero-net investment long/short"*, TS strategies *"take on a time-varying net long investment"*; the difference in individual stocks is *"largely due to this time-varying net long investment"*. The structural mechanism class is a REAL distinction with a measured consequence, which is why `low_vol_rank` (a rank within a set) is a decision and not an alias (CL-310 (iii)) |
| 6 | Moskowitz, Ooi & Pedersen, *Time series momentum*, JFE 104(2), 2012 | **A** | TS momentum *"focuses purely on a security's own past return"* against CS momentum's ranking against peers — the definition `family_mechanism`'s classes rest on; grounds the recommendation that the four aux families (one instrument conditioned on a feed) are time_series |
| 7 | ARCH-06 v1.6 / `amos_creation_loop_v21.yaml` lines 54–55, 164; addenda 533 R4, 595, 694, 759, 773; R-CL-04, R-CL-05, R-CL-09, R-CL-27 | estate record | the spec's edge_map station writes *"F20.regime_weight_values (recorded, not acted on)"* BEFORE spawn; spawn *"stamps: origin (mechanism-cited | lab-found)"* — the literal is the spec's |
| 8 | this build's own measurements (§1, §8) | **D** | — |
| 9 | the vocabulary's eleven names and three statuses; `harness` as a route | **E** | chosen a priori: the names are CL-42's ten mapped (§4) plus the sweep and the harness; the statuses are the three states a ruling can leave a route in |

**Reconciliation.** CODE: the door read no ruling, the record carried prose, the values were computed after the
fact, two families raised. VAULT: 533 R4 ruled the routes, 759 ruled the two mechanisms, R-CL-27 defines the
classes, CL-43's row itself says *"a record first, a budget key later"*. RESEARCH: record how a thing was tried
(1), at the time (2), because origin predicts decay (3) — but never let the label stand in for the statistic (4).
The three agree on a record-only route with no hurdle attached; where code disagreed with the vault (the door did
not know the ruling) the code changes, per CLAUDE.md.

**Agreement:** code / vault / research AGREE that the route is a record read at the door and never a budget or a
hurdle, and that F20's values belong on the pre-pilot record; they DISAGREE on nothing — the one open point is
whose key the mechanism table should be ruled under (CL-310), which is not a disagreement among the three legs but
a ruling none of them has.

## 7. Break-test before adopting (the checklist)

- **reused holdout** — none: the F20 values are fitted on `dated[:dev_n]`, the development window; `edge_map`
  refuses `held_out` by name and the loop passes `in_sample`.
- **hindsight labels** — the labels are the loop's FILTERED labels (`creation_feedback.marked`); `edge_map`
  refuses an unmarked key.
- **small N per cell** — a cell under `MIN_OBS_REGIME_CELL` (30) reads CANNOT-ESTIMATE, never 0.5; the record keeps
  the reason.
- **uncounted trials** — a refused route writes no row (I3) and a respawn is still one counted trial under its new
  id (R-CL-22); the route changes no count.
- **cost differences** — none enter.
- **a settled ruling it re-opens** — none: 533 R4 is carried verbatim, R-CL-27 is read not re-ruled, R-CL-05's
  signature pin holds (`tier` still not a parameter), R-CL-09's flat default stands.
- **a module it duplicates** — `capability_inventory --check "creation route"`: no module; `forward_feedback.ROUTES`
  and `data_gate.REMEDY_ROUTES` are other vocabularies (lesson routes, remedies) and are not touched.

## 8. Measured and simulated

**Station 1 (D, `scratchpad/f05_station1.py`, HEAD ce143ca):** pool 169,599 rows / 19,922 spawn registrations /
0 with a route key; judged 5,486 rows, `mechanism` key on 0, `route` key on 0, `regime_weights_in_sample` on
2,626, `w_form` on 0; 20 non-test files call `spawn()`, one standing.

**The first UNRECORDED gate run and what it changed (stated per the drill).** I6 first asked "every family the
loop's `EFFECTS` spawns has a ruled mechanism, under the judge's key" and read RED on 60 of 60 worlds: nine of
twenty-two families resolve to nothing under the key the judge uses (`G5Annotation(edge_class=family)`), because the
table is keyed by EFFECT name for six old entries and the F04 aux families have no entry at all. That is a RULING
(a versioned governance entry) and not this build's to take: it was logged through the door as **CL-310** (F05,
K16, needs a ruling, recommendation in the row and in the message to amos-assistant), I6 was re-scoped to what IS
ruled (CL-143's sixteen by effect name; v1/v2 unchanged), and the real leg reports the nine by name under
`effects.by_judge_key`. The vocabulary, the door, the record and the F20 field were not changed by this.

**The gate, three seeds × 200 worlds** (`scripts/mc_f05_spawn_route.py`): spawns 5,736 / 6,015 / 5,856; attempts
on SHUT / UNRULED / unlisted / blank routes 1,359 / 1,256 / 1,281 — every one refused by name, none wrote a row;
planted version-1 rows 1,209 / 1,161 / 1,244 — every one read UNRECORDED; respawns 533 / 540 / 552 — every one
carried its route, every override refused. I1–I6, I8 at 0 fails on all three seeds. **I7 read RED 200/200 before
the check repair** (the raise the docstring disowns) and GREEN after it — the recorded run is the one in the
addendum. Plants, each on its own invariant: `--plant-default-route` → I3b (and I2, I3); `--plant-shut-admitted` →
I3 (and I1, I2); `--plant-prose-route` → I1, I2; `--plant-table-edited` → I6; `--plant-raise` → I7.

**Real leg (recorded run `artifacts/f05_spawn_route_2026-10-17/result_mech_v3.json`, before the ruling):** the
live pool — 19,922 spawn registrations, `by_route` {} and UNRECORDED 19,922 (the §0 prediction held: no row
written before this fold is ever assigned a route); judged rows 5,486 with `mechanism` on 0 and `route` on 0 (the
loop writes both from its next restart onto committed code — the deploy gate decides when); EFFECTS 22 pairs: by
effect name 15 ruled at mech-v2, 17 at mech-v3; by the judge's key 13, nine unresolved (CL-310).

**CL-310 RULED the same day (Hussain, "accepted", addendum 779) — mech-v4 built in this fold.** The nine entries
enter `FAMILY_MECHANISM` under `mech-v4` dated 2026-10-17 as ruled: (i) `ts_momentum`, `stretch_reversion`,
`rsi_reversion`, `vrp_timing` time_series; (ii) `aux_trend`, `lead_lag`, `aux_extreme`, `volume_spike` time_series;
(iii) `low_vol_rank` cross_sectional — its multi stays refused by R-CL-27's second condition (no pooled conventions
ruled; pinned). v1–v3 entries unchanged (pinned by literal). I6 now also requires every family under the judge's key
to resolve; the recorded run after the ruling (`result.json`) reads 22 of 22 by effect name and 22 of 22 by the
judge's key. Plant F (nine resolve under the judge's key) RED on d032adc; twin F (v1–v3 unchanged) GREEN. The
label's only consequence under R-CL-27 is the multi permission, refused for all nine today, so no verdict and no
number moved — the break test as presented, now measured.

**Tests** (`tests/test_f05_spawn_route.py`, 26): on HEAD ce143ca in a throwaway worktree 20 FAIL (the plants and
the vocabulary pins) and 6 PASS (every twin); on the working tree 26 PASS once the glossary section exists.

## 9. What the mechanism does that the check does not require (R3)

- The door makes the OPEN set mechanically small — a route reaches the freeze point only through a name in the
  table — so the next nominator (F15's) is refused the day it is wired against a SHUT ruling, rather than freezing a
  strategy nobody ruled for.
- The vocabulary keeps SHUT and UNRULED apart: a reader can tell "Hussain said no" from "nobody asked".
- The pool's record version is explicit (`RECORD_FIELDS_V2`), so the next field is a version and not an argument.
- The judged row now carries the judge's mechanism reading at all — before, the Judgement held it and no store did.
- `ORIGINS` and the glossary give a future session the three senses in one place; the F17 literal's word is
  explained where it is consumed.

## 10. Limits and leftovers (every line tagged, addendum 700)

- ~~nine spawned families read `mechanism None` at the judge although seven have a ruled effect under another name —
  `RULING CL-310` (logged, F05, recommendation sent to amos-assistant 2026-10-17)~~ *(struck the same day: RULED,
  addendum 779, and BUILT as mech-v4 in this fold — see §8)*;
- the judge's `mechanism` reading on the nine families' EXISTING judged rows stays None (the rows predate both the
  key and the ruling) — `LIMIT - by the append-only rule; the next judgement of each cell records the ruled class`;
- the hold/premium and bucket-verdict routes are OPEN at the door and no nominator walks through them —
  `LIMIT - by design: the nominators are F15's rows CL-74 / CL-75, each carrying its own YES ruling answered by 533
  R4; the fold shows 0 by those routes until they are built`;
- the tester's registry and F25 carry no route — `LIMIT - the pass row now carries it; the intake is
  loop_tester's (another cluster's file) and copies it when that cluster next touches the row`;
- the 19,922 live spawn registrations read UNRECORDED for ever — `LIMIT - by the registry's own principle; assigning
  a route to a row written before the vocabulary would be inventing a record`;
- the route fold is empty and the judged rows carry no `mechanism` until the deploy gate restarts the creation loop
  onto committed code — `LIMIT - by design (F22)`;
- F17's literal keeps the spec's word "mechanism" for a citation — `LIMIT - a §51 act; documented in ORIGINS and
  the glossary instead`;
- a budget by route is not built — `LIMIT - CL-43's conditional ruling, owed only if budget is allocated by route`.
