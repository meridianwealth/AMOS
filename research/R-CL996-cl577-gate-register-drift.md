# R-CL996 — the CL-577 gate's nightly RED was a snapshot of a register a ruling moved

F142-RULE-BREADTH / CL-996, session A3, worktree wt-A3, 2026-12-02. Base 88437fee (synced from ed6ca500; none of
the gate's files moved between them). Row: vault `05-build/open-items.md` CL-996, logged from A6's census
(`research/R-CL958-promotion-reds-owners.md`).

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/mc_cl577_rule_programme.py` reads RED in every nightly promotion
since seq 15 (2026-11-21): the register row quotes *"VERDICT RED (5 of 8; plant=None; seed=20261106)"*, failing
I1 (*"checked 0 of 0 decision bars"*), I4 (*"nr7_close|SPY.US|1d wrong"*) and I5.

1. **Our own cached data** (`data/governance/gate_verdicts.jsonl`, live, read 2026-12-02): since 2026-11-21 the
   gate reads `release_gate` head RED 11, `close` head RED 9, `close` base GREEN 8, `attribution` head GREEN 30.
   R4 clause (a): two owners disagree (RED and GREEN on the same gate digest 34769b79), and that is the finding.
   Resolved at step 5 below: every GREEN `attribution` row I checked (feb4119f, 7b5b0979) is a commit of
   2026-11-13, before wave 3; every RED is a commit after 111def18.
2. **The failing thing's own docstring**: I5 says *"an empty cell owes research"*. Its code instead pins
   `cells[("1h", "crypto")] == rp.CLOSED` and `any(o.act == "RESEARCH" and (o.interval, o.market) == ("1d", "fx"))`:
   two STATES of the live register, not the rule.
3. **Provenance and its scope**: the gate was written 2026-11-06 (cee38277, CL-577) when 1d fx was empty. Its
   scope was the register as it then stood.
4. **Who consumes it**: `release_gates` (promotion, release build) and the close queue. A RED here FAILs the
   promotion (28.B) and no OPEN row, carry or accepted red covers it (`grep mc_cl577 config/` empty).
5. **The store that records what happened**: `config/rule_programme.yaml` at HEAD carries `abnormal_fall_fx`
   ADMITTED on fx 1d and 8h (111def18, F142 / CL-777 wave 3, 2026-11-18, my own build), and wave 4 (016c6e5f,
   2026-11-20) closed the remaining short cells. `rp.coverage` on it: 8h fx, 1d equity, 1d crypto, 1d fx FULL;
   the other 11 CLOSED with a reason. No cell is short, so `owed` is empty and I5 can never read GREEN again.
6. **The ledger**: CL-777 waves 3 and 4 are ruled (R-CL777-1 RATIFIED, ledger 6d451fde). The register moved by
   ruling; the gate did not move with it.

Answered at step 5. **I1 and I4 are a different finding** (clause (c) checked: the "checked 0" is not a declared
gap explaining a value; it is a measurement of an absent world): see section 6.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check`, run 2026-12-02: "rule programme" returns 4 modules, the owner
`research/rule_programme.py` (its `owed` and `coverage` are the register's one reading) and this gate; "owed"
returns 188 modules, the generic word; "harness error" returns none, which is not proof of absence, so the search
went on by Grep: `adaptive_apex/governance/release_gates.py` line 283 `HARNESS_ERROR_RC = 70`, the estate's one code
for "the gate's own harness failed before any check ran" (CL-449), already returned by mc_cl244_release_model,
mc_cl368_nightly_backup and mc_f100_vault_readers. Nothing new is built beside them; the gate uses both.

## 3. Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. The rule programme regressed (the register or `owed` is wrong) | promotion RED | `owed` is correct on a planted register with empty cells (section 6); the live register's short-cell count is 0 by ruled waves 3 and 4 | rejected |
| G2. The gate pins register STATES a ruling may move (I5) | I5's code; RED from the first promotion after 111def18; GREEN replays are pre-wave-3 commits | none found | **the gap** |
| G3. The gate's world drifted (I1 "checked 0", I4 "no listing record") | A6's census quote | on the live stores I1 checks 536 bars (moved 0, leak caught 43) and I4 is right on 18 of 18; 0 only in a worktree with no data/cache | a second, smaller gap: an absent world read as a verdict on the rule programme |

## 4. Gap (R3)

**Missing:** I5 checks a snapshot of the register, where the pre-registration (`R-CL577-rule-programme.md` line
44: *"owed RESEARCH rather than as finished"*) meant the rule that a short cell owes work. **Today, in its
absence:** every ruled change to the register that fills or closes 1d fx reds the promotion, so the rule programme
cannot grow without a false RED, and the red hides whether the programme or its gate is wrong. **Second gap:**
where the gate's world is absent it reads RED naming I1 and I4, which sent the census to "the gate's own drift".

**What the mechanism does that the check does not require.** It checks the rule on the LIVE register (every cell
FULL, or CLOSED with its reason and what reopens it, or owed work), which the snapshot never did. It PROVES the rule
on a planted register with 14 empty cells and 1 thin one, so the rule stays tested when the live register has no
short cell. A new plant (`noowe`) shows a broken `owed` still reads RED. And an absent world is named as such and
exits ERROR, never a pass and never a RED blamed on the rule programme.

## 5. Classification

Engineering. No money, venue order, universe, compliance, §51 or §46.3 amendment, append-only rewrite, external
send, or new number in a decision path: the gate is a check, the register and `owed` are unchanged. The row reads
`eng | no` ruling. The pre-registration's hashed files (I7) are not touched.

## 6. Measured on our stores (own-measurement leg)

Measured on this tree's code against the LIVE stores, read only (the world the promotion's estate copy carries:
`health/benchmark.make_estate_copy` copies `data/` without intraday files, so daily bars and
`catalogue_us_listing.json` are present). Files: `research/cl996/measure_cl996.py` (worktree world) and
`research/cl996/measure_cl996_live.py` (live world), outputs beside them.

- Worktree world (no data/cache): I1 checked 0 on all six series, leak caught 0; I4 nr7_close SPY "no listing
  record"; I5 owed []. This reproduces A6's quote exactly.
- Live world, HEAD code: I1 OK (checked 536 of 1,826 decision bars, moved 0, leak caught at 43); I4 OK (18 of 18);
  **I5 FAIL**, owed [] because no cell is short.
- Daily bars on the live store: SPY 6,000, AAPL 6,000, XOM 6,000, BTC 5,986, ETH 4,135.

So the promotion's RED is I5 alone (expected "7 of 8"); the census's "5 of 8" was a worktree run. The promotion
stores no per-invariant output for this gate (searched `promotion_acts.jsonl` and `close_runs/`), so this is
reproduced, not read off its record.

## 7. Simulation leg

**Simulation leg:** scripts/mc_cl577_rule_programme.py

The gate is the simulation. `research/cl996/gate_on_live_world.py` runs this tree's `main()` on the live world;
output `research/cl996/gate_on_live_world.out.txt`:

- unplanted: GREEN 8 of 8 on seeds 20261106 and 577 (fixed, R24) and 739952 (fresh: 2026-12-02's ordinal).
- every plant RED on exactly its invariant, both fixed seeds: leak I1, holiday I2, nocost I3, wide I4, fxback I4,
  reprop I5, **noowe I5 (new)**, nodoor I6.
- worktree world: `VERDICT ERROR ... no daily bars for AAPL.US, BTC-USD.CC, ETH-USD.CC, SPY.US, XOM.US`, exit 70.

Scenarios the old I5 covered and the new one keeps: a refused structure cannot return; a refusal without evidence
cannot stand; admitted families on record; 1d equity FULL (CL-577's own admissions); a short cell owes RESEARCH (now
on the planted register, and on the live one whenever a cell is short). Dropped: "1h crypto is CLOSED", a state of
the register; its replacement is the rule that a CLOSED cell carries its reason and what reopens it.

## 8. Research (graded)

Gate maintenance, not a model choice, so the sources are few. Cited from the literature as known, not re-read
this session.

| Grade | Source | Finding | Use |
|---|---|---|---|
| A | Claessen & Hughes, "QuickCheck", ICFP 2000 (peer-reviewed, widely replicated in practice) | state a property over inputs and test it on generated cases, rather than pinning outputs | shapes I5's rule-over-cells and the planted register |
| B | Meszaros, *xUnit Test Patterns* (2007), "Fragile Test" / "Overspecified" (practitioner book; sells the book and its pattern vocabulary) | a test pinning incidental state fails on legitimate change | names the defect |
| C | Snapshot ("golden") testing practice, e.g. the Jest docs | **argues the other way:** a snapshot catches unintended change a property misses | answered: the snapshot here caught a RULED change, and CL-577's own admissions stay pinned (1d equity FULL) |

Decided on A, shaped by B; C answered, not leaned on.

## 9. Reconciliation

Code (what runs): I5 pins two cell states. Vault (what was ruled): CL-777 waves 3 and 4 ratified, the register
moved. Research: pin properties, not incidental state. Disagreement between code and vault, cause: **an assumption
the record has since overturned** (1d fx empty), carried into a check as a constant. Reconciled: I5 checks the
rule, and CL-577's own admission stays pinned.

## 10. Pre-mortem

Assume this failed in a month. (i) A future wave opens a short cell and `owed` drifts: caught, since I5 now checks
every live cell. (ii) The promotion copy stops carrying daily bars: the gate reads ERROR, still FAILING, and names
the cause, so it is not silently green. (iii) Someone "fixes" a later red by editing `_PLANTED_SHORT`: the noowe
plant and `tests/test_cl996_rule_programme_gate.py` pin the planted rule's content (RESEARCH 1d fx).
(iv) `absent_world` reads 300 bars per series, about 1 s; measured within the gate's 15 to 20 s run.

## 11. Break test before adopting (addendum 411, seven items)

- Reused holdout: none, no fit.
- Hindsight labels: none.
- Small N per cell: none; the gate counts nothing statistical in I5.
- Uncounted trials: none; no strategy is judged.
- Cost differences: none.
- A settled ruling it re-opens: none. CL-777's waves stand; CL-577's admissions stay pinned; I7's hashed
  pre-registration is untouched.
- An existing module it duplicates: none. It reads `rp.owed` and `rp.coverage` and uses `HARNESS_ERROR_RC`.

## 12. Agreement

**Agreement:** the three legs agree. The code shows I5 pinning state, the record shows the ruled waves that moved
it, and the measurement shows I1 and I4 GREEN on the live world with I5 the only red. They DISAGREE with A6's census
on I1 and I4, because that run had no data/cache; the gate now says so itself.

## 13. Proof

- `tests/test_cl996_rule_programme_gate.py`: on 88437fee 9 collected, 7 failed (the plants), 2 passed (the
  twins); after the change 9 collected, 9 passed.
- Focused set, `tools/suite_time.py select --paths scripts/mc_cl577_rule_programme.py
  tests/test_cl996_rule_programme_gate.py --run`: 82 collected, 82 passed; live lane 1 collected, 1 passed.

## 14. Break test

The section `tools/breaktest_register.py prescribe` asked for, 2026-12-02. Script `research/cl996/break_test.py`,
output `research/cl996/break_test.out.json`.

### Break test F142-RULE-BREADTH#1
- attack the check's own claim :: `research/cl996/break_test.out.json` — a ruled reopening of a closed cell (1h crypto's closure dropped) leaves the new I5 GREEN with "RESEARCH 1h crypto" owed and nothing unaccounted; the claim "a ruled register change cannot red it" holds on a change the old I5 also pinned.
- include files I did not write :: `config/rule_programme.yaml` — the committed register (waves 3 and 4, 111def18 and 016c6e5f) and the live stores' daily bars and `data/cache/catalogue_us_listing.json`, read by `research/cl996/gate_on_live_world.py`.
- vary the world size :: `research/cl996/break_test.out.json` — five series present, one missing (XOM.US named), all present with no listing record (named); `research/cl996/gate_on_live_world.out.txt` on the whole live world and the empty worktree world.
- try the obvious fix and show it is wrong :: `research/cl996/break_test.out.json` — re-pinning today's states (15 cells FULL or CLOSED, owed empty) reads RED on the 1h crypto reopening ("obvious_fix_I5": false), the same false RED this row is about, one wave later.
- run it where I did not write the tests :: `tools/suite_time.py select --paths scripts/mc_cl577_rule_programme.py tests/test_cl996_rule_programme_gate.py --run` — 82 collected, 82 passed; live lane 1 of 1; and `tests/test_one_register.py` 19 of 19 after the fold (529c640f).
- reproduce on the unchanged code first :: `88437fee` — `research/cl996/measure_cl996_live.out.json`, I5 FAIL with owed [] on the live world, and the seven plants of `tests/test_cl996_rule_programme_gate.py` fail there while the two twins pass.
- walk it on the AST, not on a string :: NOT PERFORMED — the change reads the register through `rule_programme.programme_from` and `coverage`, typed objects, not text; no source is matched by string.
