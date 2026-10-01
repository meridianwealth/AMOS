# Successor prompt — charter UI track, resume from Addendum 311

Paste everything below the line into a fresh session opened in
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` with
`--add-dir C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter` and
`--add-dir ~/Documents/AMOS-vault`.

---

You are resuming the **charter UI track**. Read, in this order, before doing
anything: (1) `MILESTONE_LEDGER.md` **Addendum 311** in the OneClick repo — it is
the handover and carries five traps that will mislead you if skipped; (2)
`research/UI_BROKEN_LIST.md` in the charter repo — 69 measured defects, append-
only, correct by striking never rewriting; (3) `research/UI_BUILD_ORDER.md` —
what remains, tiered, plus two jobs deferred by ruling that you must not restart
without Hussain's word; (4) `research/R-UIFIX.md` — how the last block was
break-tested, and the finding that condemned its own first fix.

**Establish the baseline before any edit, and measure against it, never assume:**

    node scripts/sweep.js               -> 304 PASS / 2 FAIL   (2 is CORRECT — B-001/B-002, ruling-blocked)
    node scripts/charter_audit.js       -> AUDIT GREEN
    node verify/research/mc_adapter.js  -> MC GREEN (N=300)
    node verify/research/mc_render.js   -> MC-RENDER GREEN (PR1-PR4; needs no bridge running, spins its own on 8799)
    python scripts/check_contract.py    -> GREEN (goes RED on a second consecutive run — B-005, not a regression)

The bar is: sweep passes stay at 304 or rise, failures stay at 2 or fall, every
other gate stays GREEN. Run all five after **every** tier, not batched. If a
gate moves the wrong way, revert before the next edit.

**Method, ruled by Hussain 2026-09-18, per line of work:** graded research with
tiered sources → break-test the research (lie / die / drift) → if a superior
proposal emerges, Monte Carlo it → cross-check it misses no scenario the research
covered → only then implement → modular, step by step. Record a prediction
before running any harness; a pass that contradicts a written prediction is a
broken test, not a result. Resolve rulings yourself where research can settle
them and mark them self-resolved; where a ruling is genuinely Hussain's, surface
it and build the stated default. Check context before every build block; when
it is full, commit, append a ledger addendum, and report.

**Laws that bound every edit** (charter CLAUDE.md): the UI never computes truth —
facts flow from `state/L.json` via `/l.json`; `contract/` is read-only during
implementation, hook-enforced — propose `contract/changes/CR-###.md` and stop;
`ui/apex_v107.html` may be edited; every unwitnessed value carries `[SIM]`;
VERIFIED comes only from the venue. Never invent a number to remove a stub —
state the absence and put the key on the build order.

**Traps (full text in Addendum 311):** `dossC` and `dossReg` are deliberately
separate — `sweep.js:449` depends on `dossC`'s CATALOG50 contract; `vConst` is
dead code (dispatch is `X67={const:vVault}`); check every `vXxx=function(){…}`
override before editing a renderer — `feed67` had one carrying a second copy of
its rows and that copy was the one rendering; `pullL` now prunes absent keys to a
typed empty and records them in `LGONE` — do not restore `Object.assign` alone;
`gate4`'s 2 failures are pixel diffs whose baselines encode the old false text,
and re-approving them is Hussain's evidence act, not yours.

**Next, in order:** (1) the three rulings — E1 (the two sweep checks: retire, or
satisfy via the executor — never in one act), E5 (which stage vocabulary is
canonical; `stClass` is a bridge, not an answer), B1 (does the constitution
render the vault or does `CL9` stay a curated layer — **this gates D1's 51
strings; write them first and they get written twice**). (2) Tier A remainder:
A2 per-receipt chain hash, A3 kill-board distances, A4 merged portfolio, A5 run
store, A11 split the two dates out of `asOf` at the emitter. (3) Tier B, the
vault: 51 sections / 1,080 edges measured against 17 clauses / 12 edges in the
UI, zero overlap — the blocker on retiring Obsidian. (4) Tier C mechanisms.

Scope is the 69 in the register. **D-1 (ten unaudited pages) and D-2 (the
OneClick backend itself) are parked by ruling** — note, do not start.

Work is committed: charter `3e2f86d`, OneClick `403e8d1`. Nothing is uncommitted.
Add new register entries by appending; extend `mc_render.js`'s FORBIDDEN list
with every literal you remove, and add a `--plant-*` for every new property so
the harness is never theatre.

---

# SUCCESSOR PROMPT — resume from OneClick addendum 318 (written 2026-09-19)

You are resuming the charter UI track. Read, in this order, before doing
anything: (1) MILESTONE_LEDGER.md addenda 313–318 in the OneClick repo — the
handover chain for the last two days, each with dated defects and loose ends;
(2) research/UI_BROKEN_LIST.md, bottom-up from "DISPOSITIONS — 2026-09-18,
third session" — 73 entries, append-only, correct by striking never
rewriting; (3) research/UI_BUILD_ORDER.md, addenda 2–3 and the dated appends
— what remains; (4) research/R-RULINGS.md and research/R-RULINGS-BREAK.md —
how every ruling was researched, and which fixes a literal reading got wrong.

Baseline before any edit — measure, never assume:

    node scripts/sweep.js               -> 306 PASS / 0 FAIL (the RULED baseline since E1; 304/2 is history)
    node scripts/charter_audit.js       -> AUDIT GREEN
    node verify/research/mc_adapter.js  -> MC GREEN (N=300)
    node verify/research/mc_render.js   -> MC-RENDER GREEN, PR1–PR11 (bridge on 8799; ~4 min)
    python scripts/check_contract.py    -> GREEN; a second run is GREEN with a "seq unchanged" note (E2);
                                           RED only on a LOWER seq or an unchanged seq on a STALE emit
    OneClick: python -m pytest tests/ -q -> 4,559 passed / 7 skipped (use the 3.14 interpreter path in memory)

Bar: sweep stays 306/0 or better; every other gate stays GREEN; every plant
(--plant, --plant-stclass, --plant-rcp, --plant-vault, --plant-body,
--plant-key, --plant-walk, --plant-merge, --plant-register, --plant-dossc)
goes RED. Run mc_render runs SEQUENTIALLY, never two at once — they race on
the page file and produce false "plant did not apply". Run all gates after
every tier, not batched. If a gate moves the wrong way, revert first.

Method (ruled 2026-09-18, reaffirmed 2026-09-19): graded research → break-test
(lie / die / drift) → MC where a distribution exists → cross-check scenarios →
implement modular → a prediction WRITTEN before every harness run → a plant for
every new property → then BREAK-TEST THE RULING ITSELF: a ruling settles the
question, it does not make the fix correct (E2 and C-4.1 were both wrong as
literally built — R-RULINGS-BREAK). Check context before every build; commit
at block boundaries; report when full.

Laws (charter CLAUDE.md): the UI never computes truth; contract/ is read-only
and hook-enforced — propose contract/changes/CR-###.md (a FIXTURE key is a
contract key: charter_audit reads the in-file L); law 1 now has ONE read-only
exception, GET /vault/<note>.md, verbatim display only; every unwitnessed
value carries [SIM]; VERIFIED only from the venue; never invent a number to
remove a stub.

Traps learned this session (full text in the addenda):
- The page is CRLF on disk and mixes real characters with literal \uXXXX
  escapes on the same line; match by line identity in Python, never trust a
  register's prettified quotation of a line. The Bash heredoc strips
  backslashes — use chr(92) or the Write tool.
- check_invariants.py is GENERATED from gen_invariants.py on every contract
  check; edit the generator.
- `_cr_counts` reads a CR's HEAD (first 8 lines) for its status, not line 1.
- LFIX is captured at the first successful pull; keys the fixture never
  declared are deleted outright when absent, not emptied.
- The drift panel lives on HOME's desk panel (panelTog), not on records.
- mc_render's PR1a scans EVERY page on trial 0; a forbidden string must be
  measured on the page before it is listed (A13).
- `loops`, `inbox`, `tasks` items are closed by the schema; `vault.sections[]`
  items are not — additive per-section fields ride there without a CR.

Next, in order: (1) Tier C, starting with C1 the executor (MX-04) — E1's
BLOCKED intent waits on it, and mc_render (bridge-bearing) is where a venue
receipt can be fixtured honestly; research first, name the gap, plant. (2) C8b
(persist door values/thresholds in the judged rows) and B-036 (structured
sign-plan schema). (3) B5 / B6 (the 7 uncited and 6 unpinned vault sections).
(4) A3b, A12. (5) D1's depth strings against the 13 keyed sections. Rulings
still Hussain's: none open; C8 beyond its first shape and any new key need a
CR. D-1 (ten unaudited pages) and D-2 (the backend) stay parked by ruling —
note, do not start. Not yours in OneClick: modified health/full_assurance.py,
scripts/loop_background.py and two untracked research modules belong to the
concurrent backend session.

Work is committed: charter b9628d4, OneClick c08417a. Nothing of this track is
uncommitted.


---

# SUCCESSOR PROMPT — resume from OneClick addendum 323 (written 2026-09-19, fourth session)

You are resuming the charter UI track. Read, in this order, before doing
anything: (1) MILESTONE_LEDGER.md addenda 313–318 and **323** in the OneClick
repo (319–322 are the concurrent backend session's — not this track's);
(2) research/UI_BROKEN_LIST.md bottom-up from "DISPOSITIONS — 2026-09-19,
fourth session" (B-074/B-075/B-076 and C1) — 76 entries, append-only, correct
by striking; (3) research/UI_BUILD_ORDER.md addendum 4; (4)
research/R-C1-executor.md — how the executor was researched, the E1 tension
and how it was resolved without touching the check, the MC gate and its
plants; R-RULINGS.md and R-RULINGS-BREAK.md as before.

Baseline before any edit — measure, never assume:

    node scripts/sweep.js               -> 311 PASS / 0 FAIL (five C1 checks since 306/0)
    node scripts/charter_audit.js       -> AUDIT GREEN
    node verify/research/mc_adapter.js  -> MC GREEN (N=300, 11 keys incl. runs); --plant RED
    node verify/research/mc_render.js   -> MC-RENDER GREEN, PR1–PR12 (bridge on 8799; ~5 min); NEVER two at once
    python scripts/check_contract.py    -> GREEN twice (E2 note on the second); REPLAY compares bridge-assigned ids
    OneClick: python -m pytest tests/ -q -> see addendum 323 for the count (3.14 interpreter path in memory)
    OneClick: python scripts/mc_executor.py --n 200 -> MC-EXECUTOR GREEN (~18 min: real children);
              --plant-trust / --plant-witness (N=60, ~5 min each) -> RED naming I3 / I2

Plants that must go RED: --plant, --plant-stclass, --plant-rcp, --plant-vault,
--plant-body, --plant-key, --plant-walk, --plant-merge, --plant-register,
--plant-dossc, **--plant-runs**.

Method unchanged (ruled 2026-09-18/19): graded research → break-test →
MC where a distribution exists → scenario cross-check → modular build →
a WRITTEN prediction before every harness run → a plant per property →
break-test the ruling itself. Check context before every build; commit at
block boundaries; report when full.

Traps learned this session (full text in addendum 323 and the register):
- **127.0.0.1:8787 can carry TWO listeners** (`netstat -ano | findstr :8787`).
  An elevated stale `python` bridge (pid 11260 today) answers POSTs with
  pre-CR-032 code and cannot be stopped from a normal session (B-076). Check
  the listener count before trusting any live POST proof.
- `adApply()` inside a sweep block re-projects the DATABANK from the fixture L
  and shrinks the CSV export — refresh the one array you test (RUNS).
- mc_adapter's P1 trace: a joined string with no ≥3-char token ("36 s")
  traces to nothing — emit the number, add the unit at render.
- The replay drill compares ledger ids AS ASSIGNED by the bridge (CR-032).
- The page's POST body was the RCP row and every page signature had been
  refused 422 (B-074) — pinned now; do not restore `body:JSON.stringify(r)`.
- The executor daemon restarts on any change to its import closure (it is
  under daemon_manager); the emitter now takes an emit lock — a second
  writer must never bypass render_l.
- Bash heredocs mangle backslashes: write patch scripts with Write, raw strings.

Next, in order: (1) C8b (persist per-door values/thresholds in the judged
rows — creation loop's owner) and B-036 (structured sign-plan schema +
consumer); (2) B5 / B6 (the 7 uncited and 6 unpinned vault sections);
(3) A3b (per-strategy R-CL-16 distance); (4) D1's depth strings against the
13 keyed sections. Rulings surfaced, defaults built: CR-031 (`runs`) and
CR-032 (bridge-assigned ids) signatures; whether artefact-witness + chain
receipt may spell VERIFIED for a run; the a-priori poll / validity / timeouts.
D-1 and D-2 stay parked by ruling. Not yours in OneClick: the concurrent
backend session's modified files (health/, testing/, research/ modules,
data stores other than data/runs and data/receipts).

Work is committed: see addendum 323 for both hashes.

*Dated note, 2026-09-19:* addendum 323 committed as charter `9ae040f` and OneClick `890bd07`. C8b deferred this session on OWNERSHIP (loop_background.py is the concurrent backend session's, uncommitted), not evidence — resume it when that tree is committed. B-036 next.

*Dated update, 2026-09-19 (same session; addendum 324):* B-036 DONE — the
signed plan (CR-033 PROPOSED, `L.plan`, reader `reporting/plan_projection.py`,
MC gate `scripts/mc_plan_ledger.py` + `--plant-unbounded`, mc_render PR13 +
`--plant-plan`, live pass signed and revoked under a sample-pass requester).
Baseline now: **sweep 316/0** · mc_render PR1–PR13 · OneClick **4,669 / 7**.
New traps: the elevated "AMOS Loop Manager" task restarts any daemon whose
closure you edit within five minutes, invisibly — never put a heartbeat's
stamp or pid on the emit (metamorphic); a sweep string may not contain an
escaped apostrophe (the harness wraps its checks in a template literal); the
road renders into `#etaw`, read it there. Page ids are provisional
`inp-p…` until B-076 is cleared. Next in order: B5 / B6, A3b, D1's strings;
C8b when the backend session's loop_background.py is committed.

*Dated note, 2026-09-19:* addendum 324 committed as OneClick `97fe0b7` and charter `63b59a0`.

*Dated update, 2026-09-19 (same session; addendum 325):* A3b DONE — `L.stopouts`
(CR-034 PROPOSED), `testing/stopout_distance.py`, kill board bound, PR14 +
`--plant-stopout`. Baseline now: **sweep 318/0** · mc_render PR1–PR14 · OneClick
**4,678 / 7**. Every live paper leg is below the floors today; the row says so.
Next in order: B6, then D1's strings.

*Dated note, 2026-09-19:* addendum 325 committed as OneClick `4c54865` and charter `f3487c3`.

*Dated update, 2026-09-19 (same session; addendum 326):* B6 DONE by reading —
the vault walk was over-counting (B-077: other documents' section numbers,
recorded misnumberings, and its own module and pins); corrected, pinned, live
"pinned by no test" is 0. Baseline: sweep 318/0 · mc_render PR1–PR14 · OneClick
**4,682 / 7**. Next: D1's depth strings. B5 and C8b wait on the backend session's
tree being committed.

*Dated note, 2026-09-19:* addendum 326 committed as OneClick `3fd1c64` and charter `13beb42`.

*Dated update, 2026-09-19 (same session; addendum 327):* D1 DONE — why / alt /
enf depth-graded (153 new strings against the keyed sections; Technical kept);
sweep **321/0**; mc_render PR1–PR15 (`--plant-depth`). B-066 re-measured 0%.
Plants now: --plant, -stclass, -rcp, -vault, -body, -key, -walk, -merge,
-register, -dossc, -runs, -plan, -stopout, -depth. Next: C8b and B5 once the
backend session commits its tree; then D2 and the Tier C remainder (C2–C6,
C9–C11).

*Dated note, 2026-09-19:* addendum 327 committed as OneClick `49d3439` and charter `d8ca269`.

*Dated update, 2026-09-19 (same session; addendum 328):* C8b DONE — door
values persisted on the judged row, the ±1-step replay computed in the emitter
(declared steps, a priori); live rows already carry values (drawdown door
knife-edged: tighter → 0 of 4). Next: B5, then D2 and Tier C.

*Dated update, 2026-09-19 (same session; addendum 329):* B5 DONE — leg (d) of
the nightly's vault check files one section-keyed work order per uncited
ARCH-06 section (eight on the live dry read). The metamorphic pair flakes on
`trials.raw` while the creation loop judges at full speed (live-store class,
addendum 312) — expect it after any loop restart.

*Dated update, 2026-09-19 (same session; addendum 330):* D2 DONE — `L.lessons`
(CR-035 PROPOSED), per-record LEARN everywhere; sweep **327/0**; mc_render
PR1–PR16 (`--plant-lessons`). Tier D closed. Remaining: Tier C (C2–C6, C9–C11),
Q1/Q2, B-016's evidence-points class, B-076, and the five proposed CRs.

*Dated note, 2026-09-19:* B5 OneClick `c212590`; D2 OneClick `dd645b9`, charter `ac84395`.

*Dated update, 2026-09-19 (same session; addendum 331):* C4 DONE — the watcher
appends `data/health/watcher_cadence.jsonl` each cycle; `L.alive` reads median
and worst gaps over the last 288 rows (first live row at the watcher's next
cycle). Suite 4,700 / 7 / 0 on 4,707. Research for C5/C6 in
`research/R-C5C6-crew.md`.

*Dated update, 2026-09-19 (same session; addendum 332):* C5 + C6 DONE — `L.probes`
(CR-036) and `L.posts` (CR-037), both from `reporting/crew_projection.py`; the
supervisor band has probes; the feed's stamps are the ledgers' own. Sweep
**337/0**; mc_render PR1–PR18 (`--plant-probes`, `--plant-posts`); MC gate
`scripts/mc_crew_probes.py`. Suite 4,709 / 7 / 0 on 4,716. NEW: B-078 (a
page-side `L.learned=` literal with invented receipt ids; `lrnRecent` keyed on
stamp words) — next small item. Two harness notes: PR checks on CSS-uppercased
text must read innerHTML; never run mc_render while the suite runs (socket
exhaustion, ERR_NO_BUFFER_SPACE).

*Dated update, 2026-09-19 (same session; addendum 333):* B-078 DONE (page
side) — no page assignment to `L.learned`; `lrnAge` / `lrnCrew`; sweep
**341/0**; CR-038 PROPOSED (fixture rows' shape). Next: C2.

*Dated update, 2026-09-19 (same session; addendum 334):* C2 DONE — bounded
envelope `args` on the executor (`arg_rules`, refused before anything spawns),
CMD-007 (component check via the health checker's own monitors) and CMD-008
(module self-test via the importing tests), `L.probes.components` cards; sweep
**351/0**; mc_render PR1–PR19 (`--plant-check`); MC gate
`scripts/mc_command_args.py`; CR-039 PROPOSED. Next: B-031 (small), then C3 /
C10 / C11. The live executor daemon must be restarted by the elevated ensure
before the page's packet shows the argument rules.

*Dated note, 2026-09-19 (same session; addendum 334, live proof):* CMD-007
walked queued → executing → VERIFIED on the real page (8 s, rcp:60bb1bab96e1).
B-079 (ghost executor invisible to the manager's walker) FIXED in OneClick;
the packets now escape the map's words. B-076 answered again (provisional id
kept) — Hussain's.

*Dated update, 2026-09-19 (same session; addendum 335):* B-031 DONE — `PARTREP`
deleted; sweep **352/0**. Next small item: the engineer lens of the feed
(`fEngineer` literal incident rows); then C11 / C10 / C3.

*Dated update, 2026-09-19 (same session; addendum 336):* B-080 DONE — the
four non-owner feed lenses read emitted keys (engineer / scholar / investor /
family); sweep **358/0**. Remaining: C3 learners, C9 (behind C3), C10, C11;
Q1/Q2; B-016's class; B-076; CRs 031–039.

*Dated update, 2026-09-19 (same session; addendum 337):* C11 DONE —
`L.inboxState` (CR-040 PROPOSED): marks are signed preference records, newest
per key; sweep +5; mc_render PR1–PR20 (`--plant-inbox`); MC gate
`scripts/mc_inbox_state.py`. Remaining Tier C: C3, C9 (behind C3), C10.

*Session close, 2026-09-19 (fourth session, continued; addenda 331–337):*
DONE this continuation: C4, C5, C6, B-078, C2 (+ B-079), B-031, B-080,
C11. Baseline for the successor: sweep **363/0**, audit GREEN, mc_adapter
GREEN (13 keys), mc_render **GREEN PR1–PR20** (plants RED: probes, posts,
check, inbox), check_contract GREEN; OneClick suite **4,727 / 7 / 0 on
4,734**. CRs 031–040 PROPOSED for Hussain. Open: C3 (research first —
the five learner questions need a measurement store; the emitter refuses
to invent one), C9 behind C3, C10, Q1/Q2, B-016's evidence-points
currency, B-076 (stop pid 11260). Read `research/R-C2-check-runner.md`
and `R-C5C6-crew.md` for the shape of a build here; the traps are in the
OneClick session memory and in the ledger's dated notes. Never overlap
mc_render with the suite; write patches as files, never heredocs.

---

# SUCCESSOR INSTRUCTION BLOCK — written 2026-09-19 at the close of the fourth session (continued)

You are resuming the **charter UI track** across two repos:
- OneClick: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` (branch `m14/kc4-spa-and-library-backtesting`; last commit 9020dad)
- charter: `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter` (last commit 0d6562d)

Interpreter: `C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe` (the .venv is dead).

## 1. Read, in this order, before any edit
1. OneClick `MILESTONE_LEDGER.md` **addenda 331–337 and every dated note under them** (bottom-up).
2. Charter `research/UI_BROKEN_LIST.md` from the *"DISPOSITIONS — 2026-09-19, fourth session (continued): C4"* heading to the end (B-013, B-027, B-078, B-029/B-050, B-079, B-076 evidence, B-031, B-080, B-022/C11).
3. Charter `research/UI_BUILD_ORDER.md` addenda 12–18.
4. Charter `research/R-C5C6-crew.md` and `research/R-C2-check-runner.md` — the shape of a build on this track (research → break-test → MC → build → pins → live proof → docs → commit).
5. The dated session-close notes at the end of `research/SUCCESSOR_PROMPT.md`.

## 2. Baseline — verify it before you touch anything; if any gate differs, stop and record why
Run these sequentially, never overlapping (see §6):
- `node scripts/sweep.js` → **SWEEP GREEN, 363 PASS**
- `node scripts/charter_audit.js` → **AUDIT GREEN**
- `node verify/research/mc_adapter.js` → **MC GREEN** (P2 over 13 keys)
- `python scripts/check_contract.py` → **CHECK GREEN** (62 required keys; contract 1.11.0)
- `node verify/research/mc_render.js` → **MC-RENDER GREEN PR1–PR20** (~5 min; bridge on 8799). Plants that must go RED: `--plant-probes`, `--plant-posts`, `--plant-check`, `--plant-inbox`.
- OneClick `python -m pytest tests/ -q -p no:cacheprovider` → **4,727 passed / 7 skipped / 0 failed on 4,734 collected** (~17 min; run it in the background). `tests/test_l_metamorphic.py` may flake on live stores while the creation loop judges (addendum 312 class) — rerun it alone before calling it a regression.

## 3. What is DONE and must not be rebuilt (check `tools/capability_inventory.py --check <term>` first, every time)
C1 executor, C2 check runner (bounded envelope `args`; CMD-007 / CMD-008), C4 alive cadence, C5 crew probes (`L.probes`, incl. `components`), C6 crew posts (`L.posts`), C8b door values, C11 ledger-backed inbox state (`L.inboxState`), B-036 plan, A3b stop-outs, D1, D2, B-078, B-031, B-080, B-079 (ghost pattern). The emitter (`adaptive_apex/reporting/l_emitter.py`) carries every one of these keys; the read-side modules are `reporting/runs_projection.py`, `plan_projection.py`, `crew_projection.py`, `inbox_projection.py`. Never import the executor from the emitter (pinned by AST); reporting/ and health/ are observer prefixes.

## 4. What is OPEN — the order to work
1. **C3 learner report cards** — `L.learners` is `[]` and the emitter is RIGHT to refuse: the five `L.lq` questions (improving · disciplined · not overfitting · not frozen · forgets correctly) have no measurement store. **Research first**: what held-out drift, update cadence and forgetting curves the estate already measures (start with `data/forward/telemetry.jsonl`, `data/forward/lessons.jsonl`, `adaptive_apex/testing/`, the H32 loop-stage receipts in `data/health/loop_stage_snapshots.jsonl`), and whether any of the five can be scored honestly TODAY from those stores. Emit only what a store measures; state the rest as absent. This is the largest open build — do not start it with less than a fresh context.
2. **C9** learning-from-failures surface — behind C3.
3. **C10** crew shadow surfaces — the read-only inspectors (26 `moment()` toasts on the crew page; `CREWLIVE` is a literal pulse engine on the same row, recorded in R-C5C6 §6).
4. **Q1 / Q2** (build order "Open questions carried"), **B-016's evidence-points currency** (open ruling), **B-076** (Hussain: stop the stale elevated bridge, pid 11260 — it answered every live POST this session; runs completed under the page's provisional ids).
5. Surfaced but not yours to close: CR-031…CR-040 signatures (Hussain); the drawdown-door knife-edge reading (C8b); whether `bg_progress.jsonl` should gain a per-row stamp (CR-037); whether the inbox should gain an id (CR-040).

## 5. Standing rules that bind every edit (carried verbatim, as ruled)
- **R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any field, parameter, threshold or figure in the same breath as the figure itself: **primary source cited**, OR **"derived from data"** with the data named, OR **"chosen a priori"** with the reasoning. **Never blank.** *(Ruled by Hussain, 2026-08-05.)*
- **R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same response the evidence completes — not in a later summary. Every closed item carries a **dated disposition**. **Check the record for an existing disposition before raising a ruling; if one exists, do not re-ask.** *(Ruled by Hussain, 2026-08-05.)*
- **R3 — BUILD THE GAP, NOT THE CHECK.** Name the gap before starting; build what the gap needs, not the narrowest thing that turns a check green; state what the mechanism does that the check does not require; re-scoring gates the stage, not the build; **nothing about the check may be changed to accommodate the build** — a wrong check is §46.3's or §51's route, never taken in the same act as a build. *(Ruled by Hussain, 2026-08-11.)*
- Charter laws: the UI never computes truth (facts flow through `state/L.json`); `contract/` is read-only — propose `contract/changes/CR-NNN.md` and stop; a FIXTURE key is a contract key; every unwitnessed value carries [SIM]; VERIFIED only from the venue; the inputs ledger is append-only; local-only bridge; standing authority bounded or refused.
- OneClick: never regress a passing test; report collected alongside passed; edit test files by function identity only; full suite after each file changed; `MILESTONE_LEDGER.md`, `CLAUDE.md`, artifacts are append-only (strike with a dated note); no clock in a decision path; never log credentials; governance decisions are Hussain's — implement the stated default, mark provisional, surface.
- Method as ruled 2026-09-18/19: graded research → break-test the research → MC where a distribution exists → implement modular, step by step; self-resolve rulings with research and mark them; a planted sample pass proves a wire; never block a build on evidence, only on a ruling; check the context before every build and report when it is full.

## 6. Traps that cost this session gate reruns — avoid each on sight
- **A comment, a CR, or a ledger note that quotes a forbidden literal IS the literal.** mc_render scans page source (comments included) and the emitter renders CR text into `L.inbox`. Paraphrase; never quote a FORBIDDEN string anywhere.
- **Bash heredocs and `python -c "…"` mangle backslashes and swallow backticks.** Write every patch as a file with the Write tool and run it by path. The page is CRLF/LF mixed: anchor on single lines.
- **Bare-count checks:** `charter_audit.js` and `tests/test_claude_md_makes_no_stale_claims.py` fire on "CMD-007 checks" / "CMD-008 runs the tests". Never let a number abut a counted noun in CHARTER.md or CLAUDE.md.
- **Never run mc_render while the OneClick suite or a plant runs** (ERR_NO_BUFFER_SPACE); never edit the page while mc_render runs (it reloads the file). PR checks on CSS-uppercased text read innerHTML; the sweep sandbox has no innerText.
- **Elevated processes:** the scheduled "AMOS Loop Manager" ensure restarts any daemon whose closure you edit (invisible; pid churn — never emit a heartbeat's stamp or pid); a daemon's ghost is cleared only if its script is in `daemon_manager._unmanaged()`'s pattern (now every LOOPS script, pinned). Two listeners on 8787: count them before a live POST proof.
- **Absence claims** need the inventory + glob + newest-mtime search on record before they are said.

## 7. Per-build routine (what every DONE item above followed)
research note in `research/R-<item>.md` → `capability_inventory --check` → OneClick module + pins (+ MC gate with a plant that goes RED) → emitter key (+ `SLICE`, `SECTION_SOURCES`, a stated absence, never an omitted key) → page reads the key, states absence, computes nothing → sweep checks (+ FORBIDDEN / FORBIDDEN_SRC per A13: list a literal only where it can be measured) → mc_render PR + plant → CR-NNN PROPOSED + CHARTER.md index line → live proof on the real page (`verify/research/live_proof_*.js` are the templates) → register disposition, build-order addendum, ledger addendum with dated verdict notes and hashes → commit each repo by explicit path list (never the concurrent session's files, never `data/`).

## 8. When your context is full
Stop at a commit boundary. Append the suite line, the gate verdicts and both hashes as dated notes under the current addendum; append a dated line here; report. Nothing half-built.

*Dated update, 2026-09-19 (fifth session; OneClick addendum 338):* C3 DONE —
`L.learnerCards` (CR-041 PROPOSED): the H32 receipts folded per learner
(newest heavy day, five answers with an explicit unmeasured state, the
estate's word); `learners` derived from the same fold; the creation analyzer
names all five questions and grades the tier budget from its own plan
ledger; `scripts/run_learner_measurement.py` files a same-day measurement
marked manual; MC gate `scripts/mc_learner_cards.py`. Baseline for the
successor: sweep **371/0**, audit GREEN, mc_adapter GREEN, mc_render **GREEN
PR1–PR21** (plants RED: probes, posts, check, inbox, learners),
check_contract GREEN; OneClick suite **4,738 / 7 / 0 on 4,745**. Remaining
Tier C: C9 (now unblocked — research first: what "what was learned" means per
failure class against `L.lessons`, `L.learned`, the H33 escalation receipts
and the new cards), C10. Read `research/R-C3-learner-cards.md` for this
build's shape. New trap: the sweep's check template strips a backslash
before a slash — no `<\/span>` regex in a sweep check; count with split().

*Dated update, 2026-09-19 (fifth session; OneClick addendum 339):* C9 DONE —
`L.failureLearning` (CR-042 PROPOSED): one line per failure-response
mechanism from its own record, learned only where the effect is measured;
on the strategies page under A9/A10; sweep **376/0**; mc_render PR22
(`--plant-fl`); MC gate `scripts/mc_failure_learning.py`. Remaining Tier C:
C10 (the read-only inspectors — 26 `moment()` toasts on the crew page and
the `CREWLIVE` literal pulse engine; research first: which inspectors have a
store to read). Verdicts and hashes: ledger addendum 339's dated notes.

*Session close, 2026-09-19 (fifth session; addenda 338-339):* DONE: C3 (learner report cards, CR-041) and C9 (failure learning, CR-042), each researched, break-tested, MC-gated, live-proven, committed. Baseline for the successor: sweep **376/0**, audit GREEN, mc_adapter GREEN, check_contract GREEN, mc_render **GREEN PR1-PR22** (plants RED: probes, posts, check, inbox, learners, fl); OneClick suite **4,747 / 7 / 0 on 4,754**. Hashes: OneClick c17ecfc / 1bc7d36 (C3), 7f65ce9 / 29c6f51 (C9); charter 73a478d (C3), a163128 (C9). Open: C10 (research first - the crew page inspectors and CREWLIVE), Q1/Q2, B-016, B-076 (pid 11260 still listening beside 13204), CRs 031-042 for Hussain. Stopped on context at a commit boundary; nothing half-built.

*Dated addition, 2026-09-20 (follow-ups consolidated):* the open work after
C3 and C9 is now ONE table — `research/UI_BUILD_ORDER.md` **addendum 21**
(F1–F12): C10; Q1/Q2; five learners with no analyzer; a lessons-resolution
mechanism; the H33 root ↔ gap-class ruling; CMD-009; retiring the curated
`remedy`/`effects`; B-016; B-076; the CR signatures; the emitter's paused
writer. Read that table before choosing the next build; do not reconstruct
the list from the research notes.


---

# SUCCESSOR INSTRUCTION BLOCK — written 2026-09-20 at the close of the fifth session (C3 + C9)

You are resuming the **charter UI track** across two repos:
- OneClick: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` (branch `m14/kc4-spa-and-library-backtesting`; last commit b8f0385)
- charter: `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter` (last commit ba03273, plus the commit that carries this block)

Interpreter: `C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe` (the .venv is dead). Bash is Git Bash: forward slashes.

## 1. Read, in this order, before any edit
1. OneClick `MILESTONE_LEDGER.md` **addenda 338–339 and every dated note under them** (bottom-up).
2. Charter `research/UI_BUILD_ORDER.md` **addendum 21** — the ONE table of open work (F1–F12: class, what exists, source, default order). Do not reconstruct the open list from anywhere else.
3. Charter `research/UI_BROKEN_LIST.md` from the heading *"DISPOSITIONS — 2026-09-19, fifth session: C3"* to the end (B-053, B-060 (2)).
4. Charter `research/R-C3-learner-cards.md` and `research/R-C9-failure-learning.md` — the shape of a build on this track, and the first-contact and anchor traps each one hit.
5. The dated close notes at the end of this file (2026-09-19 fifth session, 2026-09-20 follow-ups).

## 2. Baseline — verify before you touch anything; if any gate differs, stop and record why
Run these sequentially, never overlapping:
- `node scripts/sweep.js` → **SWEEP GREEN, 376 PASS**
- `node scripts/charter_audit.js` → **AUDIT GREEN**
- `node verify/research/mc_adapter.js` → **MC GREEN** (P2 over 13 keys)
- `python scripts/check_contract.py` → **CHECK GREEN** (62 required keys; contract 1.11.0; the live emit carries 69 keys — additive keys are expected)
- `node verify/research/mc_render.js` → **MC-RENDER GREEN PR1–PR22** (~5 min, alone). Plants that must go RED, one at a time: `--plant-probes`, `--plant-posts`, `--plant-check`, `--plant-inbox`, `--plant-learners`, `--plant-fl`.
- OneClick `python -m pytest tests/ -q -p no:cacheprovider` → **4,747 passed / 7 skipped / 0 failed on 4,754 collected** (~11 min; background). `tests/test_l_metamorphic.py` flakes when `bg_failures.jsonl` or the hunt plans grow between its two builds (addendum 312 class; twice on 2026-09-19): rerun it alone before calling it a regression, and never run the manual learner measurement while the suite runs.

## 3. DONE — never rebuild (run `tools/capability_inventory.py --check <term>` first, every time)
C1, C2, C3, C4, C5, C6, C8b, C9, C11, B-036, A3b, D1, D2, B-078, B-031, B-080, B-079. Read-side modules: `adaptive_apex/reporting/{runs,plan,crew,inbox,learner}_projection.py` and `reporting/failure_learning.py`; the emitter never imports the executor (pinned by AST). Every emitted key states its absence; none is omitted. `learners` (CR-015) is DERIVED from `learnerCards` — never rebuild a live analyzer call into the emit path.

## 4. OPEN — the order is addendum 21's default order; Hussain may reorder
1. **F1 · C10 crew shadow surfaces** (B-014) — research first: of the 26 crew-page controls that are `moment()` toasts and the `CREWLIVE` literal pulse engine, which inspectors have a store to READ (read-only surfaces of stores that exist), which are honestly "not wired". Nothing on the crew page may claim a check ran or a value changed unless a store says so. Do not start it with less than a fresh context.
2. **F2 · Q1** (why `L.tasks` is always empty — a diagnosis) and **F3 · Q2** (how many registry parts are measured — a measurement).
3. **F4 · the five learners with no analyzer** — one per session; allocator slot-score weights first (its scheduler exists). Each is a measurement build: research the store, name the unmeasured, emit only what a store measures (the C3 shape). `L.learnerCards.unmeasured_learners` names them live.
4. **F5 · a lessons-resolution mechanism** — 949 lessons filed, 0 resolved; research what "resolved" means per cause (intake_mismatch, data_revision) before any build.
5. **F7 · CMD-009** (the learner measurement from the run room) — small; the runner exists (`scripts/run_learner_measurement.py`); add the executor map entry with its `arg_rules` (the C2 shape), a PR and a plant.
6. Hussain's, not yours: **F6** (H33 process roots ↔ findings gap classes — a ruling), **F8** (retire the curated `remedy`/`effects` — a CR after CR-042 is signed), **F9** (B-016), **F10** (B-076: stop pid 11260; two listeners on 8787 — count them before any live POST proof), **F11** (CR-031 … CR-042 signatures). Implement the stated default, mark provisional, surface; never resolve.
7. **F12** the emitter's paused writer (2026-09-19 19:36–19:56, seq minted once with no L.json write) — observed, not diagnosed; only if it recurs.

## 5. Standing rules that bind every edit (carried verbatim, as ruled)
- **R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any field, parameter, threshold or figure in the same breath as the figure itself: **primary source cited**, OR **"derived from data"** with the data named, OR **"chosen a priori"** with the reasoning. **Never blank.** *(Ruled by Hussain, 2026-08-05.)*
- **R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same response the evidence completes — not in a later summary. Every closed item carries a **dated disposition**. **Check the record for an existing disposition before raising a ruling; if one exists, do not re-ask.** *(Ruled by Hussain, 2026-08-05.)*
- **R3 — BUILD THE GAP, NOT THE CHECK.** Name the gap before starting; build what the gap needs, not the narrowest thing that turns a check green; state what the mechanism does that the check does not require; re-scoring gates the stage, not the build; **nothing about the check may be changed to accommodate the build** — a wrong check is §46.3's or §51's route, never taken in the same act as a build. *(Ruled by Hussain, 2026-08-11.)*
- Charter laws: the UI never computes truth (facts flow through `state/L.json`; the page assigns no status and grades nothing); `contract/` is read-only — propose `contract/changes/CR-NNN.md` and stop; a FIXTURE key is a contract key; every unwitnessed value carries [SIM]; VERIFIED only from the venue; the inputs ledger is append-only; local-only bridge; standing authority bounded or refused.
- OneClick: never regress a passing test; report collected alongside passed; edit test files by function identity only (append new functions; never span-replace); full suite after each build; `MILESTONE_LEDGER.md`, `CLAUDE.md`, artifacts are append-only (strike with a dated note); no clock in a decision path; never log credentials; governance decisions are Hussain's.
- Method as ruled 2026-09-18/19: graded research → break-test the research → MC where a distribution exists → implement modular, step by step; self-resolve rulings with research and mark them; a planted sample pass proves a wire; never block a build on evidence, only on a ruling; check the context before every build and report when it is full.

## 6. Traps that cost this session gate reruns — avoid each on sight
- **First contact with a live store.** `bg_data_gate.json` carries `untestable_cells` as a LIST; one `int()` crashed every emit in a targeted run (51 failures, one cause). Sample the real row before typing a field; accept the shape you sampled. This is the estate's own H33 class (schema assumed, not sampled) — it recurs.
- **The page is CRLF/LF mixed and carries real characters where you expect escapes.** Anchor on ONE line; where the page has "—" use the character, where it has `\u00b7` use the escape. A multi-line anchor failed once more this session; an escaped dash failed once. An assert before the write is what kept both harmless.
- **The sweep evals its checks from a template that strips a backslash before a slash.** No `<\/span>` regex inside a sweep check; count with `split()`. (mc_render checks are plain JS and may use regexes.)
- **The parts page draws the learners as a glance GRID** (one glyph span per answer, question and state in the span's `title`); the row list is crew67's shelf. Aim a check at the site the page actually renders; when in doubt call the renderer directly (`lrnRows()`).
- **Heredocs and inline `python -c` mangle backslashes and swallow backticks.** Write every patch as a file and run it by path. Count the outcome with Python, not a shell grep, when the token contains a backslash.
- **Bare-count checks** (`charter_audit.js`, `tests/test_claude_md_makes_no_stale_claims.py`) fire when a number abuts a counted noun. Run the CLAUDE.md test alone after any CLAUDE.md append.
- **Never run mc_render while the suite or a plant runs; never edit the page while mc_render runs; a plant edits the live page file until it restores it** — run the live proof only after the plant has exited and the token is back (count it).
- **A quoted forbidden literal IS the literal** (source scan and the inbox emit renders CR text). "nine report cards" is on the FORBIDDEN list; paraphrase.
- **Elevated processes:** the scheduled ensure restarts any daemon whose closure you edit (the emitter picked up both new keys within minutes, unasked); a ghost is cleared only if its script is in `daemon_manager._unmanaged()`'s pattern; never emit a heartbeat's stamp or pid.
- **Absence claims** need inventory + glob + newest-mtime on record before they are said; the writer pause above was recorded as OBSERVED for exactly that reason.

## 7. Per-build routine (what C3 and C9 followed)
research note `research/R-<item>.md` (what exists, measured; the gap named; alternatives break-tested; what the mechanism does that no check requires; recorded-not-built) → `capability_inventory --check` → OneClick module + pins (+ an MC gate with a plant that goes RED) → emitter key in `SLICE` + `SECTION_SOURCES` + `build_l`, a STATED absence never an omitted key → page reads the key, states absence, computes nothing → sweep checks → mc_render PR + plant → `CR-NNN.md` PROPOSED + CHARTER.md index line → live proof on the real page (`verify/research/live_proof_c3.js`, `live_proof_c9.js` are the templates; a manual measurement that lands and moves the page is the strongest proof) → register disposition, build-order addendum, ledger addendum with dated verdict notes and hashes, a CLAUDE.md pointer row → commit each repo by explicit path list (never the loops' `data/` or `state/`, never another session's files) → hashes note, committed.

## 8. When your context is full
Stop at a commit boundary. Append the suite line, the gate verdicts and both hashes as dated notes under the current addendum; add a row to addendum 21 for anything you surfaced; append a dated line here; report. Nothing half-built.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 340):* C10 DONE —
`L.crewActivity` (CR-043 PROPOSED): the crew page's activity from the crews'
own ledgers (per crew three figures, the newest rows with stamps verbatim and
the ledger's repeat count, rows per day ending at the STORE's newest day, each
with its source), the incident / drill / quarantine from the health estate's
own records, two ruled dated boundaries; `CREWLIVE`, the random sparks, the
fictional incident, "41 s" and the literal heartbeat medians are gone. B-014's
count was stale (102 controls, 2 honest toasts today). Baseline for the
successor: sweep **391/0**, audit GREEN, mc_adapter GREEN, check_contract
GREEN (62 required; 71 live), mc_render **GREEN PR1–PR23** (plants RED:
probes, posts, check, inbox, learners, fl, crew); MC gate
`scripts/mc_crew_activity.py` 300 GREEN / clock-day plant RED 300. Tier C is
closed. Next: addendum 21's order from F2 (Q1 — `L.tasks` was NOT empty on
2026-09-20: one task, the twelve draft CRs; start the diagnosis there), F3,
F4 (allocator slot-score weights first), F5, F7; F13 (home-page literals) and
F14 (sub-day stamps) are new rows in build order addendum 22. New trap: a
forbidden-source entry must be grepped across the WHOLE page before listing —
two crew-page literals also lived on the home page and the first run went RED
on them. Suite line and hashes: ledger addendum 340's dated notes.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 341):* F2 / Q1
ANSWERED and BUILT — `L.tasks` was empty exactly when no CR was unsigned (its
only source); `reporting/owner_tasks.py` now adds the OPEN work orders whose
newest closure-chain row is fix class I (input from Hussain) — one today,
eleven days old. Sweep **393/0**; MC gate `scripts/mc_owner_tasks.py`. No
page change, so mc_render was not re-run for this item (PR1–PR23 GREEN
stands from C10). Next: F3 (Q2), F4, F5, F7.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 342):* F3 / Q2
MEASURED and BUILT — `L.partCoverage` (CR-044 PROPOSED): 112 of 388 parts
are named by a capability the health estate grades (Make 11/116, Prove
12/120); the row sits under the registry on the parts page. Sweep **397/0**;
mc_render PR24 + `--plant-cov`; MC gate `scripts/mc_part_coverage.py`. New
trap: the page carries OVERRIDDEN definitions (`function vParts` and the
first `crew67` are shadowed by later `x=function` redefinitions) — locate the
live function with `String(fn).includes(...)` in the sweep's environment
before patching "the page function" (F16). Next: F4 (allocator slot-score
weights first), F5, F7.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 343):* F4 first
learner DONE — the allocator's card exists (`health/allocator_learning.py`,
its own module; disciplined measured, not_frozen gradable only with
evidence pending, the rest named; MC gate `scripts/mc_allocator_learning.py`,
vacuous-green plant RED). No page change; sweep 397 stands. Uncovered
learners now four. Next: edge map regime weights (research first), then
F5, F7.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 344):* F7 DONE —
CMD-009 `run.learners` (CR-045 PROPOSED): the learner measurement from the
run room; the learners shelf stages it; sweep **402/0**; mc_render PR25 +
`--plant-measure`. The executor's `command_map.json` refreshes only when
the daemon restarts (the ensure) — a served map without CMD-009 is a
restart not yet happened, never an absent command. Next: F5 (research
first), then the four remaining learners one per session.

*Dated update, 2026-09-20 (sixth session; OneClick addendum 345):* F5 DONE —
lesson resolution as its own append-only store written by the tester loop
(`testing/lesson_resolution.py`); the lessons ledger never carried a
`resolved` field (C9's line read one — corrected); live: 209 of 976 closed.
No page change; sweep 402 and mc_render PR1–PR25 stand. Every BUILD row of
addendum 21 assigned to this session is done (F1, F2, F3, F4-first, F5,
F7). Next session: the four remaining learners one per session (edge map
regime weights first), then F13–F21 by class. Session close notes and
hashes: ledger addenda 340–345.

*Session close, 2026-09-20 (sixth session; addenda 340–345):* DONE: C10 (crew activity, CR-043), F2/Q1 (tasks answered and built), F3/Q2 (part coverage, CR-044), F4 first learner (allocator), F7 (CMD-009, CR-045), F5 (lesson resolution) — each researched, break-tested, MC-gated where a distribution existed, live-proven, committed. Baseline for the successor: sweep **402/0**, audit GREEN, mc_adapter GREEN, check_contract GREEN (72 live keys), mc_render **GREEN PR1–PR25** (plants RED: probes, posts, check, inbox, learners, fl, crew, cov, measure); OneClick suite **4,783 / 7 / 0 on 4,790**. Hashes: OneClick 464a59c/b117cd9 (C10), 6b9b352 (F2), 48d3239 (F3), c46174f (F4), 32eec8f (F7), 9331b01 (F5); charter 55190af, 9606c97, 4dbdeb0, b404410, 70031e7. Open: F4's four learners one per session (edge map regime weights next, research first), F6/F8/F9/F10/F11 (Hussain), F12 conditional, F13–F21 (build order addenda 22–27). Two listeners still on 8787 (pids 11260, 13204). Stopped at a commit boundary; nothing half-built.

*Dated update, 2026-09-22 (seventh session; OneClick addenda 346–347):* THE
WALKER (F40) is built and is now the first gate to run after any page change:
`node verify/walk/mc_walk.js` (RED on a finding at a NEW SITE), `--baseline` to
re-record deliberately, `--mc N` for stability, five plants that must go RED.
Read `research/R-F40-walker.md` §7–§11 before changing a check: eight defects
in the checks themselves were found by RUNNING it, and three reproducibility
findings shaped it (serve, do not mutate; seed the page's randomness; key a
finding on its SITE, never its digits). It found six real defects in its first
hour (B-081…B-086; five fixed as F41–F46, one struck). Census 1,507 over 20
pages × 5 lenses — eight of the ten D-1 pages carry the largest counts, and
that census is what the ten-page walk starts from. F23 / X1 is also done: no
digit of a series R-A1 distrusts is published. Baseline for the successor:
sweep **413/0**, audit GREEN, mc_adapter GREEN, check_contract GREEN,
mc_render **GREEN PR1–PR25**, walk GREEN, OneClick suite **4,811 / 7 / 0 on
4,818**. Next: F22 the contract bump, then F9, F6, F8, F24, F25, then the
ten-page walk.

*Dated update, 2026-09-22, same session (OneClick addendum 351):* **F8, F25, F24
and F53 done.** F8 is CR-047 PROPOSED, not applied — the ruling was conditional
on CR-042, which signed, and the act a ruling on `contract/` requires is a change
request. F25 makes the metamorphic flake structurally impossible: both sides of
the comparison read ONE frozen snapshot of `data/` (`tests/frozen_stores.py`),
with a third pin that appends to a store between the builds and fails without the
freeze. F24 gave the walker a **seventh check** — horizontal overflow — and a
**baseline per width**.

**The standing gate list now has two walks, and both must be run after any page
change:**

    node verify/walk/mc_walk.js                  -> WALK GREEN @1600px (baseline.json)
    node verify/walk/mc_walk.js --width 390      -> WALK GREEN @390px  (baseline-390.json)

Six plants must go RED, one at a time: `--plant-literal-date`,
`--plant-static-number`, `--plant-toast`, `--plant-claim`, `--plant-heading`,
`--plant-overflow` (the last at either width).

F53 is what the seventh check found in its first hour: the trade page was 112px
wider than a 390px viewport **and 46px wider than a 1600px one**. Read
`research/R-F40-walker.md` §13 before touching a tab strip — three plausible
fixes were measured and rejected, one of which would have clipped a popup. The
page now measures 0px at both widths under both lenses. The two fixed sites were
dropped from the 390px baseline **surgically**, never by re-baselining.

Baseline for the successor: sweep **419/0**, audit GREEN, check_contract GREEN at
1.12.0 (71 required keys), mc_render **GREEN PR1–PR25**, **walk GREEN at 1600 and
at 390**, OneClick suite **4,819 passed / 7 skipped / 0 failed**. Next: F13, F16,
F21, F15, F17, then F26/F27, then the four remaining learners (edge map regime
weights first) and the ten-page walk, one page per session, each starting from its
census.

*Dated update, 2026-09-22, same session (OneClick addendum 352):* **F13 done, and
it was four times larger than its row.** Read `research/R-F13-home-literals.md`
before the next literal row: the method that found the extra was reading what
SURROUNDS a named literal, and strengthening the gate FIRST so its holes are
proven by a RED rather than asserted.

What it found beyond the four literals it was given: two live explainer popups
contradicting the very rows they open from; four dead explainers carrying five
wrong figures; **B-089**, a five-row rulings register of the page's own with two
rows stamped `yesterday` and `today` — B-070 at a second site, hidden its whole
life because the forbidden literal missed by one capital letter; and `hc()`
never returning "up" because the good-words regex wanted `on track` while the
emitter writes `on-track`.

**Two gate holes are closed.** PR1a now opens, reads and closes every explainer
popup (B-071's lesson, applied to the surface it was never applied to). Both
forbidden lists now compare a **distinctive** phrase — three or more words,
eight or more characters — with case and punctuation runs normalised, while a
short code token still requires an exact match. That split was not guessed: the
first version fired on three entries that named no defect, and the rule that
separates prose from a code token is the one the near-miss scan used.

**Open, named, measured: F55 / B-090** — the walker reported identical findings
before and after this build on the three pages it changed. It cannot see a
relative stamp, a short date, or a qualitative claim about the whole estate.
The third is the register's most common class and is worth an eighth check.

Baseline: sweep **427/0**, audit GREEN, check_contract GREEN at 1.12.0 (71
required keys), mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390**,
OneClick suite **4,819 / 7 / 0**. Next: F16, F21, F15, F17, then F26/F27 and
F55.

*Dated update, 2026-09-22, same session (OneClick addendum 353):* **F16 done, and
the row's premise was false.** "A later definition of the same name means the
earlier body is dead" is not true in this page: it **decorates**, with twenty-odd
lines of the form `X=(f=>function(){return f()+aisle([...]);})(X)`, and a
decorator reads the current value. Deleting all fourteen shadowed definitions on
the row's premise made the sweep refuse to parse the file. The corrected
criterion, and the one the new gate carries, is that a definition is dead only if
the name is **never read between its body and the next plain replacement** — and a
mention in a comment is not a read.

**A new standing gate:** `node verify/dead_code.js` → DEAD-CODE GREEN, with
`--list` to see all nine surviving shadowed definitions and why each survives, and
`--plant` which must go RED. Run it after any page edit that moves a function.

Five bodies removed (12,588 chars) plus the write-only `APARTS` / `adParts()`
adapter path. The proof that nothing observable changed: the walker's census over
20 pages × 5 lenses × 8 kinds, run cleanly before and after against the same
served ledger, **identical, 0 cells differing**.

**B-091, found while assembling that proof:** the walker used to write its census
during a `--plant` run, so a census committed after the usual plant sweep carried
the planted finding. Fixed. If you compare a census against a committed one and
see a difference you cannot explain, check that the committed one was not a plant
run — before this fix, several were.

Baseline: sweep **427/0**, audit GREEN, **dead_code GREEN**, check_contract GREEN
at 1.12.0, mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390**, OneClick
suite **4,819 / 7 / 0**. Next: F21, F15, F17, then F26/F27 and F55.

*Dated update, 2026-09-22, same session (OneClick addendum 354):* **F21 done, and
the bind was not where the row put it.** The page already rendered per-item
resolution; the emitter was reading `resolved` off the lessons ledger, which by
design carries no such field — F5 put resolutions in their own store for exactly
that reason. Thirteen resolutions with dated evidence had been sitting unread in
a store already listed as a source of the key.

**The lesson worth carrying forward: check whether a ledger REPEATS before you
render a count of it.** Both forward stores re-file every cycle. 1,023 rows carry
53 distinct lessons, one filed 88 times; 209 resolution rows carry 13 ids. Every
count drawn from those rows was a filing count wearing the word "lesson", and the
cause mix was wrong in the same way (data revisions read 27%, are 15%).
`count`/`n` now count distinct lessons and `rows` carries the filing volume
beside them.

Baseline: sweep **427/0**, audit GREEN, dead_code GREEN, check_contract GREEN at
1.12.0, mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390**. Next: F15,
F17, F26/F27, F55.

*Dated update, 2026-09-30, eighth session (OneClick addenda 456, 457; build order
addenda 43, 44):* **the walk went RED on an unchanged HEAD, and the gate was
wrong — in a way that was HIDING defects, not inventing them.**

`tokens.js` cut a token's context as 28 **characters** either side and stripped
the digits only afterwards, so a neighbouring number's digit width displaced
letters and moved the skeleton of the token beside it. Since `mc_walk` matches a
base token to the perturbed renders **by that key**, a token whose key moved read
as *"bound"* and was never listed. `staticNums` **1120 → 1283** on the same
unchanged page: **one static figure in eight was being excused because a number
near it changed width.** Both baselines re-recorded, all eight plants RED,
`--mc` GREEN, and `--selftest` now pins five invariants through the real
`findingsFor` path — two of which are RED on the old code.

**The lesson worth carrying forward, and it is the one the last handover tried to
give me:** *first ask whether the gate is right.* It is not enough to reproduce
on HEAD. Read what the check CLAIMS about itself and test that claim directly —
the false invariant was written in a comment and in `R-F40-walker.md` §11, in
plain words, and had been wrong since the day it was written.

**F17 is REFUTED, not done, and the next session should not re-scope it.** The row
asked for a module ↔ spec-component map. Measured before building: the two
derivable channels reach 32 of 50 components between them, and of the **6 that
both reach, only 2 share a single module** — well below the ≈0.73 precision the
traceability literature already calls insufficient for automation. The reason is
architectural: **a component is graded from its RECORD.** `monitors.WIRINGS` maps
each of the fifty to the store its receipt is judged against, and a store is
written by a handful of modules, so the other ~400 parts are invisible to
component grading **by construction, not by omission.** The fifty component
receipts can never be a PART-coverage ladder however the map is built.

Built instead: `health/component_implementation.py` — candidate links carrying
their own disagreement rate, and the two omissions NAMED (18 of 50 components no
module can be joined to; 421 of 496 parts no component names). Nothing emitted:
a fourth ladder on `L.partCoverage` needs CR-044, which is **itself unsigned**,
and stacking an unsigned change on an unsigned change is how a contract stops
meaning anything. **One ruling waits on Hussain** — close F17 as refuted and
re-label the receipts as *record* coverage (the default, implemented, re-opens
nothing), or commission a hand-vetted declaration, which re-opens H35a's
*"derive-never-hand-maintain, H35a's rule"*.

**Two traps that cost me time, both cheap to avoid.** A `RULINGS:` / `FILES.`
line must be **line-initial and unbolded** — `**RULINGS:**` matches nothing, and
addendum 456 went in red because of it before `test_done_index.py` caught it on
457. And a non-ASCII character in an addendum TITLE crashes
`tools/verify_citations.py` on its own console echo *after* verifying, which
reads like a failure and is not.

**The OneClick suite is not a fixed baseline while the other session is working.**
Measured three times this session with no OneClick change from me: 2 failing at
19:38, **3 at 19:55** — the third being a duplicate addendum number `{454}` that
appeared between two runs. Subtract theirs before attributing anything.

Baseline: sweep GREEN, audit GREEN, dead_code GREEN, check_contract GREEN at
1.12.0, mc_render GREEN PR1–PR25, walk **GREEN at 1600 (1,281 sites) and 390
(1,107 sites)** — re-baselined deliberately for the key-format change, each
followed by an immediate re-run at zero drift. Next: **F14, F18**, then F26/F27.

*Dated update, 2026-10-01, continued (OneClick addenda 458, 462 and the dated
correction to 458; build order addenda 45, 46):* **F14 and F18 done. All three
named rows are closed, and all three turned out to be mis-scoped in the same
direction — the bind was never where the row put it.**

**F14** asked for sub-day crew activity, saying three crews of four lack an
hour. Measured: **TWO** stores carry an hour and **both are DATA DATES**.
`fabric_ledger.occurred_at` sits fourteen months ahead of its own write date on
some rows; `bg_failures.run_on` carries `2022-10-14 02:00` on a row whose
`interval` is `1h` — **the hour is the data BAR's**. A series from either would
plot when the MARKET was, clustered at bar boundaries: plausible and entirely
wrong. So **zero of four crews stamp their own activity.** Built
`health/activity_stamps.py`: the decoys are DECLARED by name, a bare date is
refused, and the gate draws nothing below 95% coverage because **a chart's shape
is what a reader takes from it**.

**And then I got F14's own wiring wrong, which is the most useful thing in this
note.** I stamped one row per loop CYCLE while the page's LO day series counts
FABRIC LEDGER rows — 1,510 against 6, coverage 0.2%, **unable ever to reach the
threshold**. The gate refused correctly and that refusal HID the defect, because
its reason read as *wait longer*. **A wired crew that can never draw is worse
than an unwired one: it looks like progress.** Fixed with a per-store filter and
a delta stamp on `entry_id`.

**F18** asked for a structured counterfactual table because "the scheduler
records prose". It records a **CONSTANT** — an unconditional literal, identical
on every batch, and `write_batch`'s guard checks only that the field is
non-empty. Meanwhile `candidate_table` already held every scored candidate
including the losers' scores, so the table was a **derivation, not a
measurement**. The one real gap explains the constant: `schedule` receives
incumbents as **strategy IDs only**, so no incumbent is ever scored at decision
time and the contest the prose describes cannot be evaluated even in principle.
There are also **zero `ALLOC-` batches** — proved on planted ones.

**The habit to carry, which earned itself three times in one session:**
F17's bind was architectural, F14's was a decoy field, F18's was unextracted
data — and my own F14 wiring was a wrong population. **When you are sure you
know where a figure comes from, measure it anyway.** Twice this session a check
went red and the CHECK was wrong (the walker's site key; the F18 margin
invariant); twice a build looked finished and was pointed at the wrong store.
Run it, don't read it.

**Open follow-ons, each its own act, none blocking:** F14's three unwired crews
(MA's seam is `scripts/loop_background.py`, PR's the tester progress writer,
HE's the harness ledger — and **check each one's population against
`crew_activity` first**); F18's incumbent-score caller contract; F17's one
ruling. Two ledger traps found the hard way: **read the addendum number in the
SAME act as the write** (I collided on 459; the concurrent session reached 461
mid-session), and **a `## Addendum ~~n~~ m` heading is INVISIBLE to the citation
checker** — put the live number in the heading and the struck one in the body.

Baseline: sweep GREEN, audit GREEN, dead_code GREEN, check_contract GREEN at
1.12.0, walk GREEN at both widths. OneClick suite **5,694 collected / 5,684
passed / 7 skipped / 3 failed**, and all three failures are pre-existing and not
this session's: the REG-36b seam-rate tripwire, the availability TRANSIENT
tripwire, and the 15-vs-16 replay. Next: F26/F27 (yours), then F47 → F32/F34.

*Dated close, 2026-10-01 (OneClick addenda 465, 470, 472 and the dated
correction to 458):* **everything this session opened is now closed. Nothing is
handed over half-built.**

**F17 is RULED and CLOSED as refuted** (Hussain, verbatim: *"the useful half
where the code for a component is missing is good. signing that"*). The fifty
component receipts are **record** coverage, H35a stays unamended, and the signed
half now prints nightly — `COMPONENT IMPLEMENTATION (F17): 18 of 50 spec
components have NO implementing module…`. It **leads with the absence**, because
all fifty carry a graded receipt every night and a component implemented by
nothing still reads as graded; it **names** them so it is a work list, and it
**files nothing** because that is the operator's call.

**F14's three remaining crews: only ONE should have been wired.** §8 said "three
crews, two lines each" and that was wrong twice. **PR wired** — and it stamps
per CYCLE, the shape that was *wrong* for LO, because its day series counts ~25
progress rows a day while LO's counts ~1,500 fabric acts. **Same mechanism,
opposite correct answer, decided by the population and not by the pattern.**
**MA refused**: its only day field spans 2022–2026, so it is a DATA date and
coverage against it is meaningless however the stamp is written. **HE declined**:
all 939 receipts a day are the nightly checkers and not one is a WATCH row, so an
hourly series is one bucket at the daemon's scheduled hour — the schedule, not
information — at ~50MB a year. **What would reverse each refusal is written
down**, so neither gets re-litigated.

**F18's follow-on: there was no caller to change.** `testing.scheduler.allocate`
has exactly one importer and it is its own test — **the deployment scheduler is
built and has never run**, which is why there are zero `ALLOC-` batches.
Changing the signature would have been designing against an imaginary caller, so
the requirement is **stated at the seam** with two pins, one of which asserts the
derivation's reason and the seam's requirement name the same cause.

**A third state nothing in the estate measures, found on the way:
implemented-but-never-invoked.** F17's line links modules to components by store
references and label citations — both satisfied by code that merely exists.
Neither looks at **call sites**, so component 43 will never appear in the
unimplemented list and is right not to. Recorded as a limitation, not escalated.

**A new shared-tree trap, and the handover only warned about one direction.**
*"Commit by explicit path list, never `git add -A`"* stops you sweeping up their
files. It does **not** stop them sweeping up yours: the concurrent session's
`44c9395` carried my addendum 470's text, because the ledger sat uncommitted in
the shared tree for the fifteen minutes a suite run takes. **No care on your
side can close that window — so shorten it: append the addendum, run the fast
ledger tests, and commit the ledger FIRST and separately, before the code.**
That is what 472 did.

Final baseline: sweep GREEN, audit GREEN, dead_code GREEN, check_contract GREEN,
walk GREEN both widths. OneClick suite **5,745 collected / 5,735 passed / 7
skipped / 3 failed**, and **none of the three is this session's** — the ibkr
what-if preview is the concurrent session's gateway-login work, the metamorphic
seq failure is the known flake, and both PASS in isolation; the third is the
15-vs-16 replay the first handover already named. Next: F26/F27 (yours), then
F47 → F32/F34.

---

# SESSION HANDOVER — 2026-10-01, eighth session

Everything is committed. The charter tree is clean; the OneClick tree carries
only live daemon state, the concurrent session's files, and
`Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`, **which was already dirty when
this session started** — it is not mine, leave it. Nothing is unpushed.

## Start here, in this order

1. **Run the six gates.** The walk baselines were re-recorded on 2026-09-30 and
   again carry only ~2 days of tolerance. If the walk goes red, **read §2 of
   this handover before attributing anything**.
2. **Read `MILESTONE_LEDGER.md` bottom-up** for the newest `READY FOR NEXT
   MILESTONE` / addendum. **The concurrent session reached 480 while I worked
   and moved roughly 15 addenda in one session** — it is fast, and it is in both
   repos.
3. **Then take F34's build.** It is fully scoped below and in build order
   addendum / OneClick addendum 480. It is the only thing queued for you.

## 1. What is waiting on HUSSAIN — surface it, do not take it

| | |
|---|---|
| **F32's re-base** | `python scripts/t0_rebase.py --strategy S-BG-7685 --date 2026-09-11 --recomputed 0 --reason "..." --by Hussain --on <date>` — fix class D. The mechanism was built 2026-09-13 and **has never been run**. Until it runs, c34 stays RED and 15 data-revision lessons cannot close |
| **F26** | DECISION — the dossier's report card never opens live; delete the section or key it to something that exists |
| **F27** | CR — the fixture's nine invented learner rows (a fixture key is a contract key) |
| **CR-043/044/046/047/048** | signatures. **Nothing may reach the page until these are signed**, which is why this session emitted no `L.` key at all |

## 2. THE HABIT THAT EARNED ITSELF FOUR TIMES — read this before anything

**Four rows this session had a wrong premise, and in every case the bind was
somewhere other than where the row put it.** This is not bad luck; it is how
these rows are written.

* **F17** — asked for a module↔component map. The receipts measure **records**,
  not code, so the ladder it wanted cannot exist. Closed as refuted, ratified.
* **F14** — said three crews of four lack an hour. **Two fields carry an hour
  and both are DATA DATES**: `occurred_at` sits fourteen months ahead of its own
  write date, `bg_failures.run_on` carries the data BAR's hour. A chart from
  either would have plotted when the market was.
* **F18** — said "the scheduler records prose". It records a **CONSTANT**, and
  `candidate_table` already held the losers' scores, so the table was a
  derivation. And there is **no caller** to change.
* **F34** — said the bands are stale and should be re-based. **Every alarming
  series is a cumulative total**, so the level alarms forever by construction,
  and a re-base would collapse five of them to a **zero-width band**. The row's
  own prescription is refuted by the data it cites.

**And twice a CHECK went red and the CHECK was wrong:**

* the **walker's site key** was not digit-proof, and the cost was a FALSE
  NEGATIVE — `staticNums` 1120 → 1283, one static figure in eight silently
  excused. Its own docstring and `R-F40-walker.md` §11 both asserted the
  invariant that was false.
* **c34** graded every row of an **append-only** ledger, so one data revision
  ever made it RED forever. A check whose verdict cannot move carries no
  information.

**So: when you are sure you know where a figure comes from, measure it anyway.
And when a gate goes red, reproduce on HEAD and then test what the check CLAIMS
ABOUT ITSELF — the false invariant will be written down in plain words.**

I also got one of my own builds wrong in exactly this way: the F14 LO wiring
stamped **one row per loop cycle** against a day series counting **~1,500 fabric
acts** — coverage 0.2%, unable ever to reach its threshold. **The gate refused
correctly and that refusal HID the defect**, because its reason read as *wait
longer*. A wired crew that can never draw is worse than an unwired one.

## 3. F34 — your build, fully scoped

**Do not re-base.** See §2. The correct instrument is the **increment**, and the
estate already has it: `rows_per_day` metrics sit in
`data/health/productive_baselines.json` beside the level ones.

1. Re-wire the **19 alarming level metrics** to their increment in
   `adaptive_apex/health/monitors.py`'s metric functions; reuse the
   `rows_per_day` twin where one exists.
2. **Handle zero increment explicitly** — a store that stops filling must
   **ALARM** (that is the funnel-starvation signal the estate wants), not
   collapse to a zero-width band.
3. **Do not migrate the existing baselines.** An increment is a different
   measurement and must start its own, reading UNMEASURED for six days and
   saying so. Differencing the stored levels is the honest shortcut but it
   inherits every gap in the level series — measure before trusting it.
4. Four pins, including **the zero-width-band refutation**, so nobody
   re-proposes the re-base.

Leave `SIGMA_LIMIT`, `XMR_CONSTANT`, `BASELINE_FLOOR` and `PROVISIONAL_FLOOR`
alone. The dispersion arithmetic was never the problem.

## 4. After F34

**F32b** — `t0_parity` files its lesson as `T0-PARITY-{sid}-{data_date}` where
`data_date` is **the day the CHECK ran**, not the day the revision happened. One
revision mints a new lesson every day: **427 `data_revision` rows across 15
distinct ids, all for one flip.** F20's dedupe capped the re-filings but cannot
collapse genuinely distinct ids. Keying on the FLIP date makes it one lesson
forever. Its own act — it moves the id space F20 and F21 just worked.

Then **F47** (behind F32/F34), **F12** only if it recurs, then the four learners
and the ten-page walk.

**F14's MA and HE are REFUSED, not unbuilt** — do not re-litigate them. MA
becomes wireable the day its rows carry a **write date**; HE becomes worth wiring
the day the harness ledger carries rows written **outside** the nightly run.
Both conditions are recorded in `R-F14-subday-activity.md` §12.

## 5. Shared-tree traps — one of them is new

* **`git add` by explicit path, never `-A`.** Standing rule, and it stops you
  sweeping up their files.
* **IT DOES NOT STOP THEM SWEEPING UP YOURS, and that is new.** Their commit
  `44c9395` carried my addendum **470**'s text, because the ledger sat
  uncommitted for the fifteen minutes a suite run takes. No care on your side
  closes that window. **Shorten it: append the addendum, run the two fast ledger
  tests, and commit the LEDGER FIRST AND SEPARATELY, before the code.** That is
  what 472, 478 and 480 did.
* **Read the addendum number in the SAME ACT as the write.** I collided on 459
  having read it minutes earlier; they had moved to 461.
* **`## Addendum ~~n~~ m` is INVISIBLE to the citation checker**
  (`citation_check.ADDENDUM_HEAD` is `^## Addendum (\d+)\b`, and a leading `~`
  does not match), so a renumbered addendum escapes verification and its number
  resolves to another entry. **Live number in the heading, struck one in the
  body.** Addendum 316 is a pre-existing instance.
* **`RULINGS:` and `FILES.` must be line-initial and UNBOLDED.** `**RULINGS:**`
  matches nothing — addendum 456 went in red on exactly that.
* **A non-ASCII character in an addendum TITLE** crashes
  `tools/verify_citations.py` on its own console echo *after* verifying. Keep
  titles ASCII; a traceback there is not a verification failure.
* **Write patch scripts with Write, never a heredoc.** A heredoc ate a backslash
  level and left an invisible backspace character in the ledger, which I had to
  hunt down and strip.

## 6. Baseline as I leave it

Six gates: sweep GREEN · charter audit GREEN · dead_code GREEN ·
check_contract GREEN at 1.12.0 · mc_render GREEN PR1–PR25 · walk GREEN at 1600
(1,281 sites) and 390 (1,107 sites), **both re-baselined 2026-09-30 for the
key-format change**, each followed by an immediate re-run at zero drift.

OneClick suite: **5,781 collected / 5,773 passed / 7 skipped / 1 failed.** The
one failure is
`tests/test_opportunity_disposition.py::test_the_live_replay_shows_fifteen_at_detection_not_twenty_two`
— the 15-vs-16 replay the first handover already named as not ours.

**A suite delta is not evidence about your change until you subtract theirs.**
During this session the failure count went 2 → 3 → 28 → 12 → 1 with almost none
of it mine. When in doubt, **stash your changes and run the suspects as a
focused subset, then restore and run them again** — twice this session that
turned an argument into a measurement.

New MC gates this session, all GREEN with every plant RED:
`scripts/mc_component_implementation.py` (300 worlds, 5 plants),
`scripts/mc_activity_stamps.py` (400 worlds, 8 invariants, 6 plants),
`scripts/mc_allocator_counterfactual.py` (400 worlds, 6 invariants, 5 plants),
and `node verify/walk/mc_walk.js --selftest` (5 site-key invariants).

**One last thing, about plants.** Two of mine were no-ops on their first
spelling — one because the module had defence in depth, one because my own
invariant was wrong rather than the code. **Both times the gate said so instead
of passing.** A plant that does not create the hole proves nothing, and a gate
that cannot tell you that is worse than no gate. Check that each plant actually
goes RED for the reason you intended.
