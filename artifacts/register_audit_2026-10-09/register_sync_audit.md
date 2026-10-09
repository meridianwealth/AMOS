# Register sync audit — 2026-10-09 (read-only)

Scope: vault `05-build/open-items.md` (Seq table lines 81-302; fault log from line 541), `MILESTONE_LEDGER.md` addenda to 671, git, `data/health/fix_loop/`.
Nothing was written outside this scratchpad. Other sessions were editing concurrently (done_index.py modified, L43's script untracked), so the figures are as of this run.

## Measurements (tools run as shipped)

| Check | Result |
|---|---|
| Seq rows | 220: BUILT 162, RESOLVED 12, CLOSED 10 (settled 184); OPEN 30, BLOCKED 2, OPEN-NOT-BLOCKING 2, DEFERRED 1, PARTLY 1 (live 36). No duplicate Seq or id |
| `register_order.py --check` | `OK: all 220 rows match the computed order` — **Order column is not stale (Q5 clean)** |
| `done_index.py --false-dones` | `none — no BUILT claim in the registers lacks a commit` (Q2 clean). 163 verified (LINKED 112, TOUCH 51, NAMED 0); 1 CLAIMED-UNCOMMITTED (L43, designed window); 5 ROW-UNREADABLE (retired-items, declared in MISSHAPED_ROWS) |
| `tests/test_one_register.py` | 18 passed |
| `fold_clusters.py --check` | `OK — every open fault is in exactly one cluster`; 57 open faults, 112 dispositioned |
| CL_DISPOSITION | 112 entries; every target exists (2 are FOLDED_DONE by design: CL-89, CL-132) |
| Live Seq rows vs later ledger/code | none of the 36 live rows has its work built in a later addendum or in code (wiring for L01/L02/L21/G35/G36/I57/H2 checked in code: still absent) |
| `data/health/fix_loop/` | checker log 103 opened / 6 closed; `fix_queue.json` 87 OPEN (58 eng, 28 operator, 1 Hussain), TAKEN 0, PROVED 0, CLOSED_WITHOUT_PROOF 6; **`agent_events.jsonl` does not exist** |

## (A) Real defects

**A1 — Residue left inside settled rows is invisible to every "what is outstanding" reader (the sync issue Hussain is sensing).**
Fold rows are marked BUILT and their unfinished parts are written as prose ("Named and NOT done") in the same row. 60 settled rows carry such language; 135 residue items; 68 of those name no handle at all (no open CL, no live Seq, no ruling id, no cluster). By reading, roughly 25-30 of the 68 are buildable work; the rest are deliberate non-actions, pre-registered E items or rulings.
- open-items.md:270 L09 `CR-SCREEN-CORE`, Status BUILT, Blocked-on: *"(a) **The live loop is NOT wired to it** — `loop_background.py:1689` still runs `present = m_on > m_off`"*. Code today: `scripts/loop_background.py:2071  present = m_on > m_off`. Searched: no open CL and no live Seq row mentions screen_core / m_on (CL-22, CL-76, CL-113 all dispositioned, so `fold_clusters` counts them as folded).
- open-items.md:281 L22 `CR-HUNT-BY-SHAPE`: *"(a) the hunt is NOT WIRED into the live loop"*. No loop script references hunt_by_shape or mechanism_proposer.
- open-items.md:300 L42: *"the sweep is a CLI (`scripts/run_regime_proposals.py`), run once ... and not yet scheduled"*. No other script references it.
- Also L03 (loop_kk_queue.py:317 boundary), L06 (storage.py `_atomic_write_rows`, 17 readers outside the door), L19 (cash ledger leg, venue-held stop, probe endpoint, client-id echo), L13 (main() 220 vs 200), L31 (244 UNDETERMINED series, 134 sidecars), L33 (SERIES_SPEC migration), L40 (`monitors.c41` does not know RETIRED).
- R4: step 2 — `tools/register.py:89-93` `_is_settled`: *"Is this row done? Leading word only, so prose cannot settle a row"* — so prose cannot un-settle one either, and `register_order` writes `DONE`. Step 4 — every consumer (`register.py`, `register_order.py`, `fold_clusters.py`) treats the row or its CL ids as finished. Step 6 — ledger addendum 609 itself lists L09's open parts (*"(a) The live loop is NOT wired to the core ... its own act"*). Clause (b): no owner says where a residue goes, so it lives only in prose.
- Two conventions are in use: L01/L02 (open-items.md:262-263) stay **OPEN** with *"mechanism BUILT ... the live loop's wiring ... is NOT done"*; L03-L44 go **BUILT** with the residue in prose.

**A2 — I50 HC-GATE-CALIBRATION's Status contradicts its own Blocked-on cell.** open-items.md:240. Status: *"BLOCKED (researched to the ruling line, addendum 572 — three rulings prepared for Hussain, none resolved)"*. Blocked-on, same row: *"(CL-02 RULED 2026-10-07, addendum 622 ...) (CL-03 RULED 2026-10-07, addendum 623 ...) (CL-65 RULED 2026-10-07, addendum 624 ...) I49 first"*. I49 reads `BUILT 2026-10-06`, and L39 `CR-GATES-CAN-FAIL` (open-items.md:297) reads *"BUILT 2026-10-08 (addendum 661) — the four rulings of addenda 621-623 built exactly ... CL-65's figures derived and owed back to Hussain"*. R4 clause (a). `register_order.py --freed` lists I50 as freed. The only remaining content is CL-65's figures, which F02 tracks as an open fault (`fold_clusters`: *"F02 ...: open CL-65, CL-172"*).

**A3 — L21's blocker has finished, and `--freed` cannot see it.** open-items.md:279, Blocked-on: *"F19 — `scripts/loop_background.py` is held ALONE by F19 (prod-10)"*. `fold_clusters.py --cluster F19`: *"rows: CL-19 (0 of 1 rows open) ... OPEN — the work: none"*. CL-19 is folded as L13 `CR-SWEEP-STAGES` (BUILT, addendum 618). `F19` is not a Seq token, so the `--freed` report misses it. Check other clusters' file locks on loop_background.py before taking it.

**A4 — Y03 M14-E23 was never re-scoped after X23's ruling.** open-items.md:253 X23 (CLOSED 2026-10-04, addendum 562): *"`Y03 M14-E23`, which waited on it, must be re-scoped onto EODHD for ISUS or stay open on a stated absence"*. Y03 (open-items.md:145) reads plain `OPEN`, with sources 479/490/491 that predate the ruling, and no later addendum mentions it. R2: the evidence is complete and no disposition was proposed.

**A5 — four fault rows have a corrupted Status that reads OPEN.** open-items.md:561 CL-20 `OPEN ~~OPEN~~ BUILT 2026-10-07 (addendum 617), in shadow`; :625 CL-84 `OPEN ~~OPEN~~ FIXED (...)`; :629 CL-88 `OPEN ~~OPEN~~ FIXED 2026-10-07 (addendum 617)`; :633 CL-92 `OPEN ~~OPEN~~ PARTLY BUILT (...)`. Vault `git log -S` places all four in commit abaa697 (the L14 fold). The diff shows `| OPEN |` becoming `| OPEN ~~OPEN~~ BUILT ... |`: a strike was inserted and the word it was meant to replace was left in front. `done_index.declared_state` strips struck spans and reads the leading word, so it grades these OPEN, and CL-20 and CL-92 then appear in the PART-BUILT list. R4 step 5 (the vault's git) confirmed it.

**A6 — seven folded fault rows carry no trace of the fold.** Station 7 (fault-build-order.md:67-72) requires *"a dated 'folded as' note at the end of each fault row's Evidence cell"*, and only the disposition is test-enforced. No "folded", no "attached" and no target id or Seq appears anywhere in: CL-15 → L17 (:556), CL-19 → L13 (:560), CL-29 → L28 (:570, which does say NOT CLOSED), CL-76 → L09 (:617), CL-77 → L22 (:618), CL-100 → I53 (:641) and CL-114 → I59 (:655). Addendum 609 already named one of them: *"(c) CL-76's own fault row carries no 'folded as' note"*. A reader of the log sees OPEN with nothing pointing at the row.

**A7 — two owners contradict each other on how a register row is built and closed.** Clause (a): the contradiction is the finding.
- The register banner, open-items.md:6-11: *"Every row is built by that drill and no other way ... Your inbox is `scripts/fix_loop.py queue` ... **You never close a row:** the nightly checker closes it when its own detector reads GREEN for three run days"*. FIX_DRILL.md step 22 says the same.
- Practice and the fold method: fault-build-order.md station 7 writes *"the Seq row"* directly, and sessions set BUILT by hand. L43 and L44 were marked BUILT the day they were built. `agent_events.jsonl` does not exist, so no session has ever run `fix_loop.py take`, `prove` or `record`; the ledger has 0 such invocations.
- The checker cannot close a Seq row at all. `adaptive_apex/health/fix_loop.py:21-26`: *"THE REGISTER IS NOT WRITTEN (settled ruling, HC-39d ...) The checker 'takes away' in the stores it owns"*. Its rows are `FX-` work orders, none of which is in the Seq table. Its 87 open rows are a second open-items list that is rendered only as proposals (`fix_queue_register_rows.md`: *"review and commit by hand"*).
- In effect there are two tracks with two queues: CL faults → fold → Seq rows (about 40 built since 10-05), and health findings → `FX-` rows (0 taken). They never meet.

## (B) Designed behaviour that looks like drift

- **CL Status OPEN under a BUILT Seq row.** fault-build-order.md:78: *"status cell | 89 of 89 read OPEN | status is NOT a liveness signal"*. The fold is recorded in `CL_DISPOSITION`, and the ratchets pass. This was the 2026-10-08 false alarm, and it stays a non-defect. Only A5 and A6 are defects within it.
- **"BUILT, then closed after three GREEN days" is not a Seq-row state.** For Seq rows, BUILT is settled straight away (`SETTLED_STATUS` in `tools/register.py`, Order=DONE). The three-day close (`QUIET_DAYS = 3`) applies only to `FX-` rows in the checker's own log. Nothing is waiting on that lag.
- **`HC.fixloop.untaken` reads GREEN** (harness ledger, 2026-10-09: *"every one of the top 8 engineering rows is taken or under 7 days old"*). The oldest rows were opened 2026-10-06, and `UNTAKEN_DAYS = 7`, so the alarm is armed and should first fire around 2026-10-14.
- **L43 `CR-DONE-CREDIT` is CLAIMED-UNCOMMITTED** because `scripts/mc_f56_done_credit.py` and `research/R-F56-done-credit.md` are untracked. done_index calls this *"the window before that commit, not a false done"*.
- **Four of the five `--freed` rows are false positives** of a declared limit (register_order: *"reads DECLARED blockers only"*). X14 is held by *"a SPLIT, which is a governance act"* (Hussain's). Y03 matched Y02, but its real blocker is the entitlement wall (see A4). G23's cell says *"UNDECLARED DEPENDENCY RECORDED ... waits on the loop's first parked cell"*. G24's cell says the blocker was restated as permanent 400s (addendum 577).
- **L01/L02 read OPEN with the mechanism built.** This is reported by `done_index.part_built()` and is correct.
- **5 ROW-UNREADABLE rows** are in `retired-items.md`, declared in `MISSHAPED_ROWS`.

## (C) Unclear

- **Mixed CL Status vocabulary after a fold.** Of the 112 dispositioned rows, 40 read OPEN, 36 FIXED, 30 FOLDED, 2 CLOSED, and 1 each BUILT, PARTLY, NOT CLOSED and CHECKER. No owner sets the vocabulary. Station 1 defines only `CLOSED <date> (addendum N)`. This is harmless to the tools, but it is probably why the log reads as out of sync to a person.
- **Six open, undispositioned faults name a SETTLED Seq row in their Register-row cell:** CL-17 → G09/G20, CL-18 and CL-31 → X07 (CLOSED), CL-78 → I18, CL-85 → I06, CL-86 → I05 (all BUILT). They may already be fixed: the L14 fold found four of exactly this kind (CL-84/90/91/92, *"the rows that had already fixed them"*). They are pending station-1 re-verify, so not a defect yet.
- **Latent: two readers of "settled".** `tools/register.py` `_is_settled` uses `lstrip("*~ ")` and does not remove struck spans, so `~~OPEN~~ BUILT` reads OPEN. `done_index.declared_state` removes struck spans. Today 0 Seq rows differ between the two readings.
- **`register_order.py --write` edits the vault**, while HC-39d says *"no tool edits"*. Addendum 499 made the Order column GENERATED, so this is presumably a sanctioned exception, but it is not stated next to HC-39d.

## Fixes (A only)

| # | Fix | Whose |
|---|---|---|
| A1 | For each buildable residue, a session appends a live Seq row (or keeps the parent OPEN, as L01/L02 do), hand-written per HC-39d. **A rule that a BUILT row may not carry an untracked named residue (a child row or an open CL, or the row stays OPEN/PARTLY) is a register-convention change → Hussain.** A read-only tool that lists residues in settled rows (the inverse of `part_built()`) is engineering's and needs no ruling, since it emits and does not write | engineering (rows, tool) + **ruling** (the convention) |
| A2 | Re-state I50's Status: settle it as superseded by L39, with CL-65's figures left to F02/Hussain | engineering, hand edit |
| A3 | Restate L21's Blocked-on (F19 is done) after checking current cluster locks on loop_background.py | engineering, hand edit |
| A4 | Propose Y03's disposition (EODHD for ISUS, or open on a stated absence) per X23 | engineering proposes; the scope is already ruled |
| A5 | Remove the leading stray `OPEN ` from CL-20/84/88/92 under a dated note (the strike is already there) | engineering, hand edit |
| A6 | Append dated "folded as" notes to CL-15/19/29/76/77/100/114. Optionally extend `test_one_register` so a dispositioned row must name its target. That test change is a CHECK change and must be its own act (R3) | engineering |
| A7 | Decide whether the Seq table is built by the FIX_DRILL track, the fold track, or both, and whether `FX-` rows are ever admitted to it. Then correct the banner or FIX_DRILL step 22 by dated strike | **Hussain's ruling** (FIX_DRILL was ratified at addendum 587) |
