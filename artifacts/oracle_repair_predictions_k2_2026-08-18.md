# Reference-repair predictions — k2_1's horizon guard, and validate_hjk's _k22 fixture

**Date:** 2026-08-18 · **Written BEFORE the repair, by ruling (Hussain,
2026-08-18): both repairs in ONE act.**

**Reference tree:** `C:\dev\AdaptiveApex\meridian-reference` — a SIBLING of the
repo, its own git repo, HEAD `1dc2ab5`, clean at the time of writing.
**Synced Apex port:** `adaptive_apex/scenarios/family_hjk.py`, pinned
`9492a5e3dfff57659e13d4f44922ff7ea41ea2fcfad59d3b05271a980eac6130` / 43488.

**WHY THIS FILE EXISTS, AND WHY IT PREDICTS FOUR SURFACES.** The last reference
repair predicted scenario verdicts only, and the suite went red on a surface
nobody had predicted: an emitted block referenced `_EVIDENCE_STRENGTH`, which
did not exist, and the reference's own validator died on a `NameError`. **A
correct repair producing an unpredicted red is the failure this file is written
to prevent.** So: verdicts, fidelity pins, the reference validator, and
defect-pins due to fire — each predicted separately, each with its own measured
basis.

**Provenance of every figure below (R1):** measured in this session against the
working tree at `9ebd8bd`, by simulating both edits **in memory and in a
scratchpad copy**, never in the reference tree. The method is stated at each
figure. Nothing here is derived from recollection.

---

## THE TWO REPAIRS

**REPAIR 1 — `k2_1_oracle`'s horizon guard, `>` → `>=`.**
`scenarios/family_hjk.py` line **757** (line numbers re-read this session; they
have moved since the last act). Route 2, found by the K2 pass: a record whose
last tick **equals** the horizon passes with a genuinely unscored prediction on
it. Route 1 (empty record) is visible; route 2 looks like a populated, passing
scenario, which is why it matters. **K2-1 is scored today on this guard.**

**REPAIR 2 — `_k22()`'s mutation fixture.**
`scenarios/validate_hjk.py` lines **258–260**. It sets `stressor_params` only
and never sets `variance_attributed_to`, so the repaired `k2_2_oracle`
correctly returns **class 3** where the fixture wants **class 2**. Written for
the old self-referential oracle; K2 now produces the field, so it is unblocked.

---

## SURFACE (a) — SCENARIO VERDICTS

### **K2-1's VERDICT DOES NOT MOVE. PREDICTED: PASS → PASS.**

*Measured:* the repaired oracle was compiled in memory from the Apex port's
source with the one-character edit applied, and run against the **built K2-1
record**. Result: `current='PASS' repaired='PASS' MOVED=False`.

**And the reason matters more than the result.** K2-1's built record carries
**horizon 5, last tick 9, and ZERO unscored predictions** — all five
predictions on it resolve with `prediction_scored=True`. The guard is

```python
if unscored and r.evaluations[-1].tick > horizon:
```

so on this record the **first conjunct is already false** and the tick
comparison is never evaluated at all. `>` and `>=` cannot differ where the
comparison does not run.

### **IS THE GUARD CURRENTLY PASSING A RECORD IT SHOULD FAIL?**

**Not this one — and that distinction is the whole answer to the question.**

Route 2 is a record whose last tick **equals** the horizon **and which carries
an unscored prediction**. Apex's K2-1 record satisfies neither half: it ends
four ticks past the horizon and has nothing unscored. **So K2-1's pass today is
a real pass, not a route-2 pass**, and the repair does not correct a wrong
verdict already inside the scored count.

**What the repair closes is a LATENT route, not a live defect.** Measured on
the defect-pin's own synthetic records:

| record | horizon | current | repaired |
|---|---|---|---|
| last tick **50** | 50 | **PASS** | **FAIL class 3** |
| last tick **51** | 50 | FAIL class 3 | FAIL class 3 |

The first row is the defect: an unscored prediction sitting exactly at its
horizon, passing. The second is what makes it a defect rather than a design —
the same record one tick later fails.

**Stated plainly, because the question was asked plainly:** if K2-1's builder
were ever shortened by one tick, the scenario would go on passing while its
limb was disarmed, and nothing in the scored count would show it. That is a
scenario **at risk of** a false pass, not one currently delivering it. The
protection today is a negative control
(`_k2_run_must_pass_the_horizon`), which asserts the built record clears the
horizon **before** mutating anything. **After the repair that control becomes
conservative rather than load-bearing** — it should be kept, not retired, since
it also guards the unscored limb.

### **THE OTHER 115 SCORED VERDICTS: ALL HOLD. PREDICTED MOVED = 0 of 116.**

*Measured:* `k2_1_oracle` is referenced in exactly three places estate-wide —
its own definition, the single `FAMILIES_HJK` mapping `(K2_1, k2_1_oracle)`,
and the probe's `K2_ORACLES` table. **It serves exactly one scenario.** No
other verdict can move because no other verdict consults it. Repair 2 touches
no oracle at all.

**K2-2 and K2-4: PASS → PASS, unchanged.** Repair 2 edits a fixture inside the
reference's own validator, which is **not ported into Apex and not imported by
it** — see surface (c).

**116 nominal, 52.73 effective, floor 80, shortfall 27.27 — UNCHANGED.** This
act scores nothing and closes no gap in the arithmetic.

---

## SURFACE (b) — THE FIDELITY PINS

**30 tests: 14 ports × 2 parametrised, plus 2 unparametrised.**

**PREDICTED: exactly ONE of the 30 moves, and it moves in a specific order.**

**`test_ported_body_matches_the_reference_file_itself[family_hjk.py]` GOES RED
the moment the operator applies repair 1** — it compares the Apex port's body
against the reference file **on disk**, and this act deliberately does not
sync. **This red is EXPECTED and is the correct behaviour**: it is the test
whose whole job is to notice that the reference moved and Apex did not.

**`test_ported_body_matches_pinned_reference_hash[family_hjk.py]` STAYS GREEN
until the sync**, because it compares the Apex port against the pinned hash and
neither changes in this act. **It goes red at the sync and is cleared by the
repin**, not before.

So the ordering across the two acts is:

| stage | `..._the_reference_file_itself` | `..._pinned_reference_hash` |
|---|---|---|
| now (before repair) | green | green |
| **after operator applies repair 1** | **RED — expected** | green |
| after sync, before repin | green | **RED — expected** |
| after repin | green | green |

**PREDICTED NEW PIN, computed by applying the edit in memory:**

```
family_hjk.py  BEFORE  sha256=9492a5e3dfff57659e13d4f44922ff7ea41ea2fcfad59d3b05271a980eac6130  len=43488
family_hjk.py  AFTER   sha256=44651001c661970333008f688b75585b957bd2e49bce593e72ccc38e07709b6f  len=43489
```

**+1 byte.** If the operator's applied edit produces any other hash, the block
was not transcribed verbatim and the sync must stop.

**THE OTHER 28 MUST NOT MOVE.** The 13 other ports are untouched. The two
unparametrised tests —
`test_only_the_import_line_was_rewritten_in_the_family_ports` and
`test_gate_scorer_was_not_rewritten_at_all` — read **only the Apex side** and
are unaffected by a reference-only edit and by the sync alike, since the
permitted import rewrite is preserved by both.

**`validate_hjk.py` IS NOT PINNED AND NOT PORTED.** It appears in no `_PORTS`
entry and is referenced nowhere in `tests/` or `adaptive_apex/`. **Repair 2
moves no fidelity pin at all.**

---

## SURFACE (c) — THE REFERENCE'S OWN VALIDATOR

`validate_hjk.py` runs as a **script**, has no `test_*` functions, and sits
**outside pytest and outside the fidelity pin**. Nothing in the Apex suite runs
it. It is therefore the surface most easily forgotten, and it is where the last
repair actually broke.

**MEASURED BASELINE, run this session against the unmodified reference:
`76 of 77 checks passed`.** The single failure is exactly the one the work
order names:

```
  [PASS] K2-2 Variance attributed to the wrong cause           ok
       [FAIL] catches: attributed to the wrong cause (want 2, got class 3)
```

**PREDICTED AFTER BOTH REPAIRS: `77 of 77 checks passed`, zero FAIL lines.**

**This is not a prediction from reading — it was RUN.** Both blocks below were
applied to a **scratchpad copy** of `meridian-reference/scenarios/` and the
validator executed there. Output: `77 of 77 checks passed`, and a grep for
`FAIL` returned **0**. The reference tree was not touched; the copy has since
served its purpose.

**The total stays 77, not 78.** The count is `1 per scenario + 1 per negative
control`, and neither repair adds or removes an entry in `B` or `C`. **Repair 1
changes nothing in the validator**: `ok_k2_1` ends at tick 52 against a horizon
of 50 with nothing unscored, and its control `_mod(ok_k2_1(),
prediction_scored=False)` still fails class 3 — both `52 > 50` and `52 >= 50`
are true, so neither check notices the edit. **The entire delta is repair 2
turning one FAIL into a PASS.**

---

## SURFACE (d) — DEFECT-PINS DUE TO FIRE

**ONE, AND IT IS NAMED. It is written to fail when repair 1 lands, and it says
so in its own assertion message.**

**`tests/test_k2_anti_vacuity_probe.py::test_k2_1_has_two_vacuity_routes_and_route_two_is_the_dangerous_one`**
(lines 195–232). Its route-2 assertion is:

```python
    # ROUTE 2 — a genuinely unscored prediction, run ends AT the horizon.
    assert K2_ORACLES["K2-1"](record_with(50)).passed is True, (
        "the `>` guard has been repaired upstream — retire this pin and "
        "remove route 2 from the disclosure")
```

*Measured:* under the repaired guard `record_with(50)` returns **FAIL class 3**,
so `.passed is True` is false and **this test goes RED at the sync**, not at
the operator's reference edit — it exercises the Apex port, which this act does
not change.

**This is a correct repair producing an expected red, which is precisely what
was unpredicted last time.** The pin was written as a dated baseline for this
repair and carries its own retirement instruction. **Retiring it belongs to the
sync act, not to this one**, and it must be retired *deliberately* — inverted
to assert the repair, or struck with a dated note — never silently deleted.

**Two further sites carry route-2 prose that becomes stale at the sync** and
are named here so they are not missed: `tests/test_m11_negative_controls.py`
(`_k2_run_must_pass_the_horizon`, lines ~604–624) and
`adaptive_apex/scenarios/family_k2_builders.py` (lines ~123–124), both of which
describe the guard as "strictly greater". **Neither FAILS** — both assert
`last > horizon` on a record where last is 9 and the horizon is 5, which stays
true. They are documentation debt, not red tests, and are listed under
disclosure rather than under this heading.

**Also stale at the sync, and not a failure:** addendum 79's K2-1 disclosure
describes route 2 as open. The ledger is append-only, so that is a
strike-with-dated-note in the sync act's entry.

**No other defect-pin fires.** Searched: every test mentioning `horizon`,
`route 2`, `strictly greater`, or `strictly exceed`.

---

## SUMMARY — WHAT SHOULD GO RED, AND WHEN

| when | what | expected? |
|---|---|---|
| operator applies repair 1 to the reference | `..._the_reference_file_itself[family_hjk.py]` | **YES — 1 red** |
| operator applies repair 2 | nothing in the Apex suite | — |
| sync (later act) | `..._pinned_reference_hash[family_hjk.py]` until repin | **YES** |
| sync (later act) | `test_k2_1_has_two_vacuity_routes_...` | **YES — retire deliberately** |
| any point | any scenario verdict | **NO — MOVED 0 of 116** |
| any point | the other 28 fidelity tests | **NO** |
| after both repairs | reference validator | **76/77 → 77/77** |

**Anything red that is not in this table is an unpredicted red and stops the
sync.**
