# R-CL1512 — a spot commodity's class is read from the universe's own `commodity:` key (F90 / CL-1512, session A12, 2026-12-22)

No ruling is asked. amos-assistant, 2026-12-22, on the row: *"engineering design, not a ruling"* (vault
`05-build/open-items.md`, CL-1512). `scripts/fix_loop.py take CL-1512` refuses (*"not a live row in the
queue (state absent); only the checker opens rows"*), so the diagnosis and the contract are written here,
as the ledger's precedent for door-logged rows does (addendum under F233 / CL-1348).

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-1512): *"The asset class of a spot metal is read from a
code list (`SPOT_METAL_ISO_CODES`), not from the universe's own `commodity:` key: two owners of one fact"*,
and *"a commodity the universe declares outside that list would class as fx"*.

  * Step 1, our cached data: `data/cache/catalogue_forex.json` (eodhd `exchange-symbol-list/FOREX`, fetched
    2026-09-09, 942 pairs). 27 pairs are not two ISO 4217 codes; one of them, `XBRUSD`, has a base no ISO
    code names. 8 pairs have an ISO-metal base (`XAGEUR`, `XAGUSD`, `XAUAUD`, `XAUCAD`, `XAUEUR`, `XAUUSD`,
    `XPDUSD`, `XPTUSD`), and the universe lists only the four `USD` ones. So the vendor sells a `.FOREX`
    instrument the code list cannot see, and the claim's second half is a real path, not a hypothetical.
  * Step 2, the failing thing's docstring: `adaptive_apex/testing/asset_access.py` `class_from_suffix`:
    *"It is a fallback and not the authority: a suffix is a spelling, and class is a property of the
    asset."* The code list sits inside the fallback, so the module's own rule already says it must not be
    the only owner.
  * Step 3, the provenance and its scope: the code list cites ISO 4217 Table A.1. Read in full (section 7):
    List One codes exactly four metals (Gold XAU, Silver XAG, Platinum XPT, Palladium XPD) and no other
    commodity. The provenance is right, and its SCOPE is metals only. The claim survives step 3.
  * Step 4, who consumes the value: `resolve_access` (paper: the class picks the side cost),
    `research/cell_cost.py` (creation's cost fallback), `health/watcher.py` and `reporting/l_emitter.py`
    (reporting). A wrong class is a wrong fee in the first two.
  * Step 5, the store: the hand universe `config/instrument_universe.yaml` carries `commodity:` on 11 rows:
    the four `.FOREX` metals and seven `.US` funds (`USO`, `UNG`, `CPER`, `WEAT`, `CORN`, `CANE`, `GSG`).
    The machine-written universes carry none (synced: 0, discovered: 0, measured on the live tree).
  * The step that answered: step 3. The claim SURVIVES as a latent defect: no wrong value today (section 6),
    and a declared spot commodity off the list would be charged as fx.

**R4 clause (a), a contradiction found on the way:** the `commodity:` key does not mean one thing. On a
`.FOREX` row it names the instrument's class (the row IS spot gold); on `USO.US` it names a fund's EXPOSURE
(the row is a listed security, priced as equity). Reading the key naively would move seven funds from
equity to commodity, and a commodity without a schedule BLOCKS in paper. This is a finding, recorded, and
it shapes the build (section 3).

## 2. Differential

  * (a) The class owner is missing for a declared spot commodity off the ISO list: the universe declares,
    nothing reads the declaration. Evidence for: `asset_class_of` reads the registry and the suffix, never
    the universe; the vendor catalogue carries `XBRUSD`.
  * (b) The code list is simply incomplete and should be extended. Evidence against: ISO 4217 codes no
    other commodity, so there is nothing to extend it WITH; any added code would be ours, a second hand
    file under another name.
  * (c) The universe key should REPLACE the list. Evidence against: the vendor sells four ISO-metal crosses
    the universe does not list (`XAUEUR` and others); with the list gone they would read fx. Two owners
    with an order, not one owner, is what the data supports.
  * Chosen: (a), with (c)'s evidence keeping the list as the fallback.

## 3. Gap (R3)

**Missing:** a reader of the universe's own `commodity:` declaration in the class authority, and a record
of WHICH owner decided a class. **Today:** a spot commodity the universe declares off the ISO list classes
fx by suffix, and nothing can say whether a class came from a schedule, a code list or a spelling.

**What the mechanism does that the check does not require:** it names the deciding owner on every class
(`class_basis`: `schedule`, `universe`, `iso4217`, `suffix`); it scopes the key to spot spellings, so the
seven fund rows stay equity; it re-reads a hand-file edit without a restart (mtime-keyed cache); and it
falls back to exactly the pre-build answer when the hand file cannot be read, never blocking a class the
parse can give.

## 4. Classification

The class picks the paper side cost, so this sits on a cost path. No number moves: measured, 0 of 1,258
universe symbols change class (section 6), so no fee moves today. No money, venue order, universe
membership, compliance status, amendment, append-only rewrite, external send or new number in a decision
path. Within the delegation interval. Whether a commodity is TRADEABLE stays G26 / `witnesses.py`'s and is
untouched.

## 5. Pre-mortem

  * The key reclasses a fund (`USO.US`) and blocks it in paper: guarded by `_SPOT_SPELLINGS` (fx, commodity,
    unsuffixed) and the twin `test_TWIN_a_fund_row_carrying_commodity_stays_equity`.
  * A machine-written universe starts carrying `commodity:` and the hand-only read misses it: pinned by
    `test_the_machine_writers_never_emit_a_commodity_key`, which goes red and names the move to
    `universe_files.load_universe`.
  * The read happens every call and slows a loop: one `stat` per call, the parse cached per mtime.
  * The default root is wrong under a release: `live_root.root_of(__file__)` is the release root, whose
    `config/` is the commit's frozen hand file, which is what the release model says the hand file is.
  * A torn or missing hand file raises inside a loop: caught, `({}, reason)` returned, the code list and the
    parse answer as before.

## 6. Measurement on our stores

Measured 2026-12-22 on this tree's code against the LIVE tree's merged universe
(`universe_files.load_universe("C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")`, scratchpad
`measure_1512.py`): **1,258 symbols; 0 change class** (`asset_class_of(s, universe={})` against the default
read). Bases: 47 `schedule`, 3 `universe` (XAG, XPT, XPD; XAU is registered, F12), 1,208 `suffix`. The
merged universe's `commodity:` rows are 11, exactly the hand file's. The vendor catalogue figures are
section 1, step 1.

## 7. Sources, graded (A/B/C/E scale, addendum 411)

| Grade | Source | What it says | Bearing |
|---|---|---|---|
| A | ISO 4217 List One (SIX, maintenance agency), `list-one.xml`, `Pblshd="2026-09-17"`, fetched 2026-12-22, read in full, sha256 33139b438657d1ce | the X-codes are XAD, XAF, XAG, XAU, XBA, XBB, XBC, XBD, XCD, XCG, XDR, XOF, XPD, XPF, XPT, XSU, XTS, XUA, XXX; the only commodities among them are *"Gold"* (XAU), *"Silver"* (XAG), *"Platinum"* (XPT), *"Palladium"* (XPD) | the code list is right and its scope is four metals: it cannot class any other spot commodity |
| B | EODHD `exchange-symbol-list/FOREX`, our cache `data/cache/catalogue_forex.json`, 2026-09-09 (EODHD sells the data feed) | 942 pairs, among them `XBRUSD` and eight ISO-metal pairs | the vendor spells at least one off-list instrument as a currency pair, and sells metal crosses the universe does not list |

**The other way** (addendum 411's requirement): the case for keeping the code list as the sole owner is that
an externally maintained standard is stable and cannot be mistyped, while a hand-typed key can. No external
source arguing it was read in full; under addendum 1833 none is cited from memory, and a source is OWED
through amos-assistant. The argument is taken on its merits here: it is why the list stays (as the
fallback, and the agreement test `test_the_universe_and_the_iso_list_agree_on_every_spot_metal_row` fails
if the hand file drops a metal's key).

Decided on A (the list's scope) and our own measurement; shaped by B (the vendor's off-list code).

## 8. Reconciliation

  * Code (what runs): schedule, then suffix; the suffix parse holds the ISO list; the universe is never read
    for class.
  * Vault (what was ruled): CL-301 left *"whether the parse should read the universe's own `commodity:` key
    rather than a code list"* OPEN under a FOLDED_DONE disposition; CL-1512 carries it.
  * Research (what is known): ISO codes four metals and nothing else.
  * Disagreement and why: the vault's wording ("rather than") reads as REPLACE; the vendor catalogue shows
    replace would lose four metal crosses, and the hand file shows the key means exposure on fund rows. Cause:
    an assumption the data has since overturned (that the key means class everywhere and the universe lists
    every metal). Decided on the reconciled picture: universe on spot spellings, then the list, then the
    suffix.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1512_metal_class_from_universe.py. No figure, threshold or
policy moves (0 of 1,258 classes move), so no `mc_` gate is owed. Plants: a declared spot commodity off
the list (`XCUUSD.FOREX`), the vendor catalogue's own off-list code (`XBRUSD.FOREX`), an unsuffixed declared
spot symbol. Twins: a fund row with the key stays equity, a crypto row stays crypto, the four ISO metals stay
commodity with or without the key, a currency pair stays fx, a schedule still wins, an unclassable symbol
still returns None, an unreadable hand file falls back to the pre-build answer.

## 10. Break-test (the seven items)

Reused holdout, hindsight labels, small N per cell, uncounted trials: none apply, nothing is fitted or
judged. Cost differences: none today (0 classes move); the first declared off-list spot commodity would be
priced by its own schedule or BLOCKED (F90 / CL-301's ruled rule, addendum 831), never at the fx class
figure. A settled ruling it re-opens: R-F90-1 (addendum 831, a metal pays its OWN schedule) is kept and is
now reachable for a declared commodity off the list; G13 CP-ASSET-CLASS (schedule first) is kept. An
existing module it duplicates: the hand file is located through `universe_files.hand_path` and the root
through `live_root.root_of`; no new path literal, no second merge.

## 11. Triangulation

**Agreement:** code, vault and research agree that the ISO list cannot class a spot commodity it does not
code, and that the universe already declares the class. They disagree on REPLACE against ADD: the vault's
row says "rather than", the vendor catalogue and the fund rows say the list must stay as a fallback and the
key must be scoped to spot spellings. Section 8 attributes the disagreement to an overturned assumption;
the build adds the universe as an owner, ordered before the list, and names the deciding owner.

## 12. Contract (step 11, written here: the row is not live in the fix-loop queue)

  * WILL go quiet: a spot commodity the hand universe declares classes `commodity`, basis `universe`.
  * Must NOT move: every class the live universe resolves today (0 of 1,258 move, pinned by
    `test_every_hand_universe_class_is_unchanged_by_the_universe_read`); the four ISO metals; fund rows stay
    equity; G13's schedule-first order.
  * By: the build commit (2026-12-22).

## 13. Built (session A12, 2026-12-22, base bc85ae8f)

`adaptive_apex/testing/asset_access.py`: `universe_commodities(root=)`, `class_basis(...)` (schedule,
universe, iso4217, suffix), `asset_class_of` delegating to it with new optional `universe=` and `root=`;
`class_from_suffix` and `SPOT_METAL_ISO_CODES` unchanged. Tests: `tests/test_cl1512_metal_class_from_universe.py`,
15 collected, 15 passed; 13 of the first 14 red on HEAD's module (run before the build; the one green is the
machine-writer source pin), and the 15th, added after, calls `class_basis`, which HEAD lacks.
