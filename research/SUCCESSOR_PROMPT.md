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
