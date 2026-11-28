# R-CL80-81 — a spawn's frozen provenance says what actually produced it

*Opened 2026-10-06 by the fault-log fold's seventh cluster (`L07`
`CR-SPAWN-PROVENANCE`). Faults CL-80 and CL-81, owner module
`scripts/loop_background.py`'s spawn call site.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured or
authoritative-but-not-replicated (say which) · **C** marketing or anecdote ·
**E** worth pre-registering.

---

## 1. Route (R4), run today, in order

| step | what it says | outcome |
|---|---|---|
| 1 own cached data | `data/trials/kc4_pool.jsonl`, `data/loop_state/bg_progress.jsonl` | both claims survive; both figures move, and one the row left un-derived is now derived — §2 |
| 2 the failing thing's own docstring | `loop_background`'s own comment on the widened families: *"Ten close-only library families the daemon never spawned; all enter as known_unknown with stated mechanisms below"* | **the code contradicts its own stated intent.** The claim survives and sharpens |
| 3 provenance AND ITS SCOPE | addendum 111's `R-CL-05` | **the fix changes shape.** `_derive_tier` is RULED and correct; the defect is the loop lying to it — §4 |
| 4 who CONSUMES the value | `tier_budget.re_rule` is fed by `creation_feedback.tier_rerule(cf._jsonl(PROGRESS))` — the PROGRESS rows, which carry the CORRECT tier. Grep finds no reader of the frozen tier at all | **nothing consumes the frozen tier**, so this is a provenance defect, not a live-verdict defect. Said plainly rather than dramatised |
| 5 the store that records what happened | the pool's `basis` prose, parsed | §2 |
| 6 the ledger | `scripts/check_claim.py`: no mention. Addendum 111 found at step 3; `trial_registry.RECORD_FIELDS` found to be a CLOSED set | **it bounded the cluster**: CL-43's record half is EXCLUDED, §5 |
| 7 external research | §6 | reached only after 1–6 |

---

## 2. Leg 1 — MEASURED on this tree (`scripts/measure_spawn_provenance.py`, artefact `artifacts/measure_spawn_provenance.json`)

**Why a field grep finds nothing, and why the row's store reference is still
right.** `spawn()` freezes `origin`, `origin_reference` and `tier` on a
`SpawnedStrategy`, then registers a `Trial` whose only carrier for them is one
free-text field:

```
basis = f"spawned from shape {shape!r} via {map_version} (cutoff ...); "
        f"origin {origin}: {origin_reference}; tier {tier}"
```

So `kc4_pool.jsonl` has no `tier` key — 164,672 rows, one key-shape, `tier` not
among them. The tier is PROSE. Parsed:

| claim | the row says | MEASURED 2026-10-06 |
|---|---|---|
| CL-80, frozen tier | 18,598 of 18,598 `known_known` | **38,540 of 38,540** `known_known`, and `origin` is `mechanism-cited` on all 38,540 |
| CL-81, Faber citation | 11,328 of 18,598 | **23,406 of 38,540** |
| CL-81's split, *"not re-derived by hand"* | 6,672 on shapes other than `ma_cross` | **13,924** — stretch 7,394, breakout 4,094, oscillator_extreme 2,436 |

Both counts have roughly doubled with the store; **both claims' SHAPE is exactly
confirmed** (100% of frozen records read one tier), and the half the row
explicitly declined to derive is now derived and is more than twice its guess.

**THE CONTRADICTION, now measured on both sides (R4 clause a).** The row says
*"Two owners disagree"*. They do:

* the frozen records: **38,540 of 38,540 `known_known`**
* the loop's own progress rows: **`known_unknown` 12,928 / `known_known` 6,152**
  — 68% of attempts are known-unknown

Three owners actually agree and one disagrees. The loop computes the tier
correctly at `loop_background.py:1500`, again at `:1701`, and a third time into
the `ScreenRecord` at `:1645`/`:1653`; all three say `known_unknown` for the
widened families. Only the frozen record says otherwise, and it says otherwise
because of what the spawn call passes.

**FIVE places write the tier rule out** (`measure_spawn_provenance.py` §4, by
AST), three of which read the family and are correct. The sixth derivation,
`spawn._derive_tier(origin, mechanism_stated)`, **cannot see the family at all**
— and it is the authoritative one.

---

## 3. THE DEFECT, stated precisely, and it is ONE defect not two

The loop builds a `ScreenRecord` immediately before the spawn that already
carries the truth (`loop_background.py:1640-1664`):

* `faber_sma` → `tier="known_unknown"`, `hypothesis=FABER_HYP`
* `eff_name in KU_HYPS` → `tier="known_unknown"`, `hypothesis=ku_hyp` — **each
  family's OWN hypothesis, with its own grade**, unpacked into a local variable
  at `:1648`
* otherwise → `tier="known_known"`, `effect=effect.name`

Then the spawn call passes `origin="mechanism-cited"` unconditionally and
`FABER_HYP if tier == "known_unknown" else ...` — **so it claims a mechanism
citation for ten families whose citation it does not have, and substitutes
Faber's for all of them, with the right value sitting in a local variable three
lines away.**

CL-80 is the consequence for the tier; CL-81 is the consequence for the
reference. One cause: **the spawn call re-derives provenance the screen record
already owns, and gets it wrong.** That is the same shape as L03 (eighteen
owners of one boundary) and L05 (a record that did not state its own
comparison).

---

## 4. STATION 4 — a RULING governs this, and it REDIRECTS the fix

Addendum 111 (2026-08-26) records `R-CL-05`, verbatim:

> **The tier is DERIVED and cannot be supplied.** R-CL-05's derivation is
> computed from origin and mechanism (mechanism-cited → known_known; lab-found
> with a mechanism → known_unknown; without → unknown_unknown). A caller who
> could pass `tier=` would upgrade its own deflation hurdle; the parameter does
> not exist, and a test pins the signature.

Three consequences, and they change what may be built:

1. **`_derive_tier` is correct and ruled.** `mechanism-cited → known_known` IS
   the rule. The fix is not in `spawn`.
2. **The fix may NOT add a `tier=` parameter.** The absence is deliberate and a
   test pins the signature. Anything that lets the loop state its own tier
   re-opens a settled ruling.
3. **The fix is to pass a TRUTHFUL `origin`**, which is the rule's own input.
   `lab-found` with `mechanism_stated=True` derives `known_unknown` — exactly
   what all three correct owners already say.

### 4.1 The contrary argument, met rather than dodged

A reviewer can fairly say: *changing what the caller passes to influence the
derived tier is the very thing R-CL-05 closed.* The answer is directional, and
it is measurable rather than rhetorical.

`tier_budget.OPENING_SPLIT` is `known_known 0.50 / known_unknown 0.35 /
unknown_unknown 0.15`. R-CL-05's stated hazard is a caller who would *"upgrade
its own deflation hurdle"* — claim the more favourable position. **The loop has
been doing exactly that**: labelling 68% of its attempts as `known_known`, the
tier with the largest budget share, for families whose mechanism it cannot
cite. Correcting it moves those spawns from 0.50 to 0.35.

**The fix is self-penalising, not self-serving.** It removes a flattering
mislabel rather than installing one, which is the opposite of the gaming
R-CL-05 exists to prevent. No ruling is raised, and the direction is the reason.

---

## 5. WHAT THE RECORD BOUNDS OUT — CL-43 is EXCLUDED, on a ruled constraint

Station 2 first grouped CL-43 (*"No creation-route id on a strategy — nothing
can fold performance by how a strategy was born"*) with these two, because the
measurement shows its complaint exactly: `SpawnedStrategy` has twelve fields,
`Trial` has seven keys, and **none of `origin`, `origin_reference`, `tier` or
`shape` has its own key** — all four reach disk only inside `basis`.

But `trial_registry.RECORD_FIELDS` is a **closed set** and says so:

> Closed: a field absent from a row is a question never asked, and that must be
> distinguishable from an answer of None.

The module's docstring adds that a further member *"would be a governance act,
not a new member here"*. **So giving the provenance its own machine-readable
key is Hussain's, not engineering's**, and CL-43 stays open. This cluster makes
the prose TRUE; it does not make it groupable. That boundary was found at step
6, not assumed.

---

## 6. Leg 2 — the literature, graded, quotes read from source

| Grade | Source | Read | What it says |
|---|---|---|---|
| B | **ICMJE**, *Clinical Trial Registration* | **QUOTED from the ICMJE site** | registration is worthless when fields are filled uninformatively. Graded B and not A deliberately: it is an authoritative standard, not a replicated empirical result |
| A | Systematic review of registered vs published RCT outcomes (PMC4650202); Goldacre et al., **COMPare** | **CITED AND NOT QUOTED** — PMC served a reCAPTCHA and the Trials/Springer copy a login redirect. Any magnitudes come from search summaries, are NOT read from source, and shape nothing here | registry-to-report discrepancy is the norm, not the exception |
| A | **ARGUES THE OTHER WAY.** Pham & Oh, *Preregistration Is Neither Sufficient nor Necessary for Good Science*, J. Consumer Psychology 2021; Szollosi et al., *Is Preregistration Worthwhile?*, TiCS 2020 | **CITED AND NOT QUOTED** — both paywalled (Wiley 403; the TiCS text unreachable). Their position is stated in their titles and is taken seriously in §6.2 | structured pre-registration is neither sufficient nor necessary, and can displace the harder problem |
| C | the schema-on-read / "premature structure" trade argument | skimmed | NOT LEANED ON; listed so it is on record that it was looked at and graded |

### 6.1 The quoted source

ICMJE, *Clinical Trial Registration*:

> "all medical journal editors require registration of clinical trials in a
> public trials registry at or before the time of first patient consent for
> enrollment"

> "include the minimum acceptable 24-item trial registration data set"

and the clause that is this cluster exactly:

> "inadequate trial registrations missing any of the 24 data fields, those that
> have fields that **contain uninformative information**"

**This estate already cites that clause.** `trial_registry.MIN_BASIS_LENGTH`'s
own note reads: *"The ICMJE's own failure mode is not only a missing field but a
field 'containing uninformative information', and a registry that accepts 'test'
or 'n/a' as provenance has the fields without the guarantee."* The floor on
EFFORT was built from that sentence. **CL-80 and CL-81 are the same failure mode
one level up: the field is long, specific and wrong** — 23,406 records citing a
moving-average paper as the hypothesis for stretch, breakout and oscillator
strategies. A twenty-character floor cannot see that, and its own docstring says
so: *"It is a floor on EFFORT, not a check on truthfulness — nothing mechanical
reaches that."*

### 6.2 The contrary position, and what it actually changes

Pham & Oh and Szollosi et al. argue pre-registration is neither sufficient nor
necessary, and that it can displace attention from the harder problem. **Taken
seriously, it argues against building MORE registration machinery** — and that
is accepted here: this cluster adds no field, no schema, no vocabulary and no
check. It makes an existing record true. The contrary position is also the
reason CL-43 is left to a ruling rather than taken as an obvious improvement:
giving the route a closed vocabulary is exactly the "more machinery" move these
authors would question, and it should be argued on its own evidence.

Their stronger point lands too: **a truthful record is not a correct strategy.**
Fixing the provenance changes nothing about whether these sixteen families have
edge. Stated so the build is not oversold.

### 6.3 Honest limits of leg 2

- The only source I could QUOTE is a standard, graded B. The A-grade sources on
  both sides are cited and not quoted, and nothing here rests on their
  magnitudes.
- No source addresses the specific question of a *derived* classification whose
  input is supplied by the party it classifies. The directional argument in §4.1
  is the estate's own, from `OPENING_SPLIT`, not borrowed.

---

## 7. Reconcile — code, vault, research, and WHY they differ

| | says | why it differs |
|---|---|---|
| **code** | three owners compute the tier correctly; the spawn call passes `mechanism-cited` and Faber for everything | not staleness. The six original families ARE mechanism-cited, and the call was written when those were all there were. The ten widened families arrived later (*"WIDENED 2026-09-01 (operator: 'widen families, not lower bars')"*) with their own hypotheses in `KU_HYPS`, and the screen record was taught about them while **the spawn call was not** — a dependency landing after the caller, which is this estate's own most-measured cause |
| **vault / ledger** | `R-CL-05` rules the derivation and bars a `tier=` parameter; `RECORD_FIELDS` is closed; `OPENING_SPLIT` is a ruling | consistent, and together they give both the fix (pass a truthful origin) and its boundary (no new field) |
| **research** | a registry with uninformative fields has the fields without the guarantee; and more machinery is not obviously better | agrees with the ledger: make the existing record true, do not add to it |

Where all three agree: the frozen provenance must say what produced the
strategy. Where the ledger corrects the obvious fix: not by supplying the tier.
Where the research corrects the SCOPE: not by adding a field.

---

## 8. Before adopting — the standing checklist

| check | verdict |
|---|---|
| reused holdout | not applicable: no holdout is read, no strategy re-judged |
| hindsight labels | none — the origin is known at spawn time, from the screen record built moments earlier |
| small N per cell | 38,540 frozen records, 19,080 progress rows; the smallest named cell is 2,436 |
| uncounted trials | **none, and this is the one to watch**: the fix does not spawn, re-spawn or re-register anything, so the pool's trial count is untouched |
| cost differences | none |
| **a settled ruling it re-opens** | **NONE, and §4.1 is the argument.** `R-CL-05` bars supplying a TIER and requires a truthful ORIGIN; the change is self-penalising (0.50 → 0.35 budget share), the opposite of the gaming it guards against. `RECORD_FIELDS` stays closed |
| **an existing module it duplicates** | it REMOVES duplication rather than adding it: the tier rule is written out five times and the fix makes the spawn call read the one owner (`srec`) that the loop already trusts for `shape`. `tools/capability_inventory.py --check "spawn provenance"` returns nothing but the new measurement script |

---

## 9. Leg 3 — simulation

`scripts/mc_spawn_provenance.py`: planted controls over the shipped
`spawn()` / `_derive_tier` path and the loop's own `EFFECTS` / `KU_HYPS` tables,
with the two-way ratchet of addendum 495's shape. The invariants and plants are
in that script's own `R24` literal; the artefact is
`artifacts/mc_spawn_provenance.json`. Written and run BEFORE the fix, per the
break-test rule — and this programme has now had **nine** of its own checks
come back false, so each invariant is attacked on a known-good world before it
is trusted.

---

## 10. The verdict-moving part, named and measured

**Taken:** future spawns of the ten widened families and `faber_sma` freeze
`origin="lab-found"`, which derives `tier="known_unknown"`, and carry their own
hypothesis. On today's shape that is 68% of attempts moving from the 0.50 tier
to the 0.35 tier in the frozen record.

**Measured, so the size is not guessed: it moves NOTHING today.** Nothing reads
the frozen tier — `tier_budget` is fed from the progress rows, which already
carry the correct value (§1 step 4). So the budget, the deflation and every
gate are unchanged. The change is to what the record SAYS.

**NOT taken — the 38,540 records already on disk.** They keep their wrong
`basis` prose. `kc4_pool.jsonl` is an append-only pre-registration store, and
rewriting a registered trial's basis is precisely the outcome-switching the
registry exists to prevent. The correction is dated and forward-only, and the
old rows stay as evidence of what was claimed.

**NOT taken — a machine-readable route key** (CL-43, §5). Hussain's.

**NOT taken — the five duplicate derivations of the tier rule.** The fix makes
the spawn call read the owner; collapsing the other four touches
`loop_background`'s 1,496-line `main()` (CL-19), which this cluster did not
re-verify.

---

**Agreement:** all three legs agree the frozen provenance must state what
produced the strategy, and leg 1 shows ours does not on 38,540 of 38,540
records for the tier and 23,406 for the citation — with the correct values held
in a local variable three lines from the call that discards them. The legs
DISAGREE on how much machinery to add, and the disagreement set the scope: the
A-grade contrary sources argue pre-registration is neither sufficient nor
necessary, the closed `RECORD_FIELDS` set says a new field is a governance act,
and so the build adds nothing and only makes an existing field true. They
disagree a second time with the fault rows themselves, which read as a
live-verdict defect: step 4 shows nothing consumes the frozen tier, so the harm
is to the record a reviewer would rely on, not to any gate — and saying so is
worth more than the larger claim. Leg 1 is also the only leg that could have
told us the mislabel is self-FLATTERING (0.50 vs 0.35), which is what makes the
correction safe for engineering to make under `R-CL-05`; no amount of reading
would have.
