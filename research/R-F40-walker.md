# R-F40 — the walker: design, break-test of the design, MC plan

*2026-09-22. Build order F40 (addendum 30), ruled first before the ten-page
walk. Research → break-test → MC → build. Companion to
`research/R-UPLIFT-walker.md` (why: the five classes Hussain's walkthroughs
found and mine missed).*

## 1. What exists (measured)

- **Gates:** `mc_render.js` (PR1–PR25: forbidden literals by list, per-key
  absence and sensitivity, one property per build) with a scratch bridge on
  8799 (`APEX_STATE_DIR`, `serve(L)`, `settle(page)`); `sweep.js` (402 checks
  in a fake DOM, no layout, no fetch); `charter_audit.js`; `check_contract.py`
  + `check_invariants` (cross-key identities on L, not on rendered text);
  `playwright.config.js` one project at 1920×1080. Nothing walks every
  rendered token or every control on every page.
- **The page:** 20 pages (`X67` map plus the five lens maps), 5 lenses; a
  page is one `render()` into `#main`; sections are `.gh` heading divs (67
  in source) and `details.grow` shelves whose `summary .t` is the title
  (`shelf(title, sub, word, …)`); numbers are formatted by the page
  (`toLocaleString`, fixed decimals, `£`, `%`); the LIVE-ADAPTER copies some
  keys into page arrays at fetch time (`RUNS`, `POSTS`, `PENDR`, `APARTS`, via
  `adApply()`), not at render time.
- **The written purpose:** the in-page `apex-spec` (31 coverage rows, each
  an MX item with `m` (what it is for) and `map` (the keys that carry it));
  `design/apex_design.yaml` (every key's `consumed_by` page); the charter's
  laws. `page_contracts` in the spec are event topics, not key lists.

## 2. The design, as first proposed (R-UPLIFT §2, §5) — six checks

1 token provenance · 2 temporal diff · 3 control census · 4 total-claim
scan · 5 contradiction scan · 6 heading-versus-keys; RED against a baseline;
plants for each.

## 3. Break-test — a prototype on six live pages (2026-09-22) found three defects in the design

| Prototype result | What it broke | Correction |
|---|---|---|
| `unsourced` ≈ 0 on every page while `staticNums` listed "51", "6", "0", "288" | matching a token against the WHOLE served JSON string: any short number matches something (a "51" sits somewhere in 200 KB) | provenance matches a token against the served **leaf values** (each string and number of L, plus each number's formatted forms: thousands separators, fixed decimals, `£`, `%`) and against **array lengths** (a count of a list is a legitimate derived figure); a token inside a served string counts as sourced |
| ops page: run durations "3.248", "2.587" read static under an in-page perturbation of L | the adapter copies `runs.recent` into `RUNS` at FETCH time; an in-page `render()` after mutating `L` never touches the copy — the diff was blind to every adapter-fed surface | the temporal diff SERVES the perturbed L through the scratch bridge and reloads the page (mc_render's own mechanism), so the adapter copies move too |
| "51" (the vault's section count) read static on three pages | a value perturbation leaves every array length unchanged, so every count reads as a literal | the perturbation also appends a clone to every array (lengths +1) and shifts every date; a token that survives BOTH a value and a length change is static |
| `claims` matched copy ("Every handoff is a receipt") | a word scan cannot tell a claim from prose | the claim scan keeps only NUMERIC totals (`N/N`, `100 %`) and the three ruled state words beside a list (`all live`, `all fine`, `all calm`), and checks the denominator or the list length against a served count |
| controls: 791 "other" on parts | a crude handler classifier | the census classifies by the handler's END: a ledger write (`sign`/`opSign`/POST), a navigation (`nav(`), an inspector or UI state (`Inspect`, `doss`, `open`, `Tog`, `Set`, `render`), a toast only (`moment(` and nothing else), or nothing; every "toast only" and "nothing" is listed with its label; "other" is listed for classification, never counted as fine |
| heading-vs-keys not prototyped | needs a per-section key set | per section (a `.gh` heading and the DOM up to the next; each `details.grow` a sub-section), the served leaf values PRESENT in the section's text name the keys it renders; the heading's subject (a small lexicon: constitution/vault → vault; receipt → receipts; crew/health → probes, posts, crewActivity, heartbeats; money/pot/road → money; strategy → strategies; learner → learnerCards; command/run → runs; lesson → lessons …) must have a key of its domain present, else flagged; plus my judged line per section, written into the census, overrulable |

What the prototype confirmed: the crew page's two remaining toasts are the honest "being built" pair; the home page carries "£0", "0%" under `L.money` (served zeros, formatted) — a formatted zero must be sourced by value, which the corrected rule does.

## 4. MC plan (the proposal into Monte Carlo before the build)

`mc_walk.js --mc N`: N seeds; each seed a random perturbation (numbers × a
random factor in [1.1, 3], dates ± random 1–9 days, arrays +1 clone,
strings suffixed) served through the bridge; the walker runs on every page ×
lens; measured: (a) **detection** — each of five plants (a literal date, a
static number, a toast-only button, an "all live" with no population, a
heading whose section reads no key of its subject) must be listed in every
seed; (b) **stability** — the clean page's finding set must be IDENTICAL
across seeds (a finding that appears only under some perturbations is a
false positive of the perturbation, not of the page); (c) the baseline is
the seed-invariant set. GREEN = 5/5 plants detected in every seed and the
clean set stable; the gate then compares any later run to the baseline and
is RED on a NEW finding.

Scenarios the research covered that the MC must not miss: the adapter copies
(a plant inside `RUNS` text must be found — it is, because the diff serves);
formatted numbers (a plant of "1,124" where the served value is 1124 must
NOT be a finding); a legitimate count (a plant "51 sections" where the array
has 51 must not be a finding); a section citation ("§46.7", "CR-031") must
not be a finding (the allowlist of id patterns).

## 5. Modules (step by step)

`verify/walk/lib/tokens.js` (tokeniser + allowlist), `provenance.js`,
`temporal.js`, `controls.js`, `claims.js`, `contradictions.js`,
`headings.js` (with the subject lexicon and a `judged` field left for me);
`verify/walk/mc_walk.js` (the runner: `--baseline` writes
`verify/walk/baseline.json`, default mode compares, `--mc N`, `--plant-*`);
census per page × lens under `verify/walk/census/`. The walker never edits
the page except under a plant, and restores it.

## 6. What it does not do

It does not grade; it lists. It does not fix; the census is the input to the
page walk. And it is not the ten-page walk: that starts once this is GREEN.

## 7. Break-test of the BUILD, measured 2026-09-22 — seven defects in my own checks, each corrected

The prototype (§3) corrected the design. Building it exposed seven more, every one found by running the
walker against the live page and judging its output rather than by reading the code:

| # | The check said | The defect | Correction |
|---|---|---|---|
| 1 | 52 static numbers on 2 pages | the diff compared token VALUES, so a "0" anywhere made every "0" look static | anchored on the context SKELETON (the alphabetic characters a perturbation cannot change) |
| 2 | 9 controls do "nothing" (`gDo`, `cwsel`, `driftClick`) | the classifier read the onclick ATTRIBUTE; a named handler's body was never opened | the handler is resolved through the named function's own source, two deep, and judged on that |
| 3 | 0 toasts after (2) | resolving `moment`'s body found a repaint, so a pure toast read as an inspector | the ATTRIBUTE decides first when it is a bare toast; presentation helpers are never evidence of an act |
| 4 | "30 implemented and pinned" static | the array grew by a PERTURBED clone, which forms a new category and leaves every existing category's count alone | two perturbation modes - `clone` (catches literals) and `copy` (grows with unperturbed members so sub-category counts move); a token must be unchanged under BOTH |
| 5 | "13 governed by the register" static | the perturbation appended a marker, so a `startsWith` filter still matched and its count never moved | both ends of every string are marked, so prefix, suffix and equality filters all break |
| 6 | the heading plant escaped | sections were read from the DIRECT children of `#main`, so a heading the page's flow wrapper nests was invisible | every `.gh` is found wherever it sits; its section is the siblings up to the next `.gh` in its own parent |
| 7 | the heading plant still escaped | any leaf of the domain counted as an answer, and every domain carries today's date | only a DISTINCTIVE leaf counts: ≥20 characters and not a bare date or number |
| 8 | the home page's crew section flagged | `joints`, `loops`, `harmony` belonged to no domain, so the section that reads them looked empty | the lexicon knows them; a lexicon that does not know a key makes the section reading it look empty |

Two plants were also bad, and that is a finding about the plants, not the detector: one anchored on a control
of a page the walk was not walking, and one on a section that genuinely carries drift values. Both were
re-anchored onto sites the walk renders.

**Result on two pages (home, crew × 5 lenses): 68 findings → 14, of which 12 are real.** On the full
twenty, the same two precision fixes (behaviour-based control classification; dropping the bare-100%
claim) took the census from 1,576 to **1,549** and both noisy categories to **zero**: 25 dead controls
and 7 claims, every one of them a false positive, gone without losing a single real finding. Every one of the
five plants goes RED. `--mc 5` is GREEN: the finding set is identical under five different perturbations,
so nothing in it is an artefact of one seed.

## 8. What the walker found on its first two pages (the reason it exists)

1. **`723 hand-offs on the record` is computed by the page, and adds units that do not add.** `cwFindings()`
   runs `J.reduce((a,b)=>a+b.n,0)` over the four joints, whose counts are 120 targeting rows, 17 passes,
   13 strategies and 573 findings. Charter law 1 (the UI never computes truth) and a figure that means
   nothing. → register **B-081**.
2. **The home page's engineer lens still carries the fictional incident** — "Paper trader stopped silently,
   42 min" and "Cost model one family at 1.3× — re-price lands Fri" — the literals C10 removed from the crew
   page, in a second copy the C10 walk never saw. Its heading, "LAST INCIDENT — ROOT CAUSE ON RECORD",
   reads no incident key. → **B-082**, and F13 gains two literals.
3. **"silence for 15 min and this page screams"** while `L.alive.deadline` reads 5 min. → **B-083**.
4. **The crew page's bell badge reads 0 until the feed page has been rendered**: `cOwner()` reads `POSTS`,
   which only `feedPosts()` fills, so a fresh visit to the crew page shows 0 of 4 served crew posts.
   → **B-084**.
5. **"0 implemented but pinned by no test" can never be anything but 0**: the page filters the vault's
   sections for the state `implemented, pinned by no test`, and the emitter's vocabulary has no such
   value. A dead filter reading as a measured zero. → **B-085**.
6. **The crew page's investor lens is four literal rows under a crew heading** (the B-080 class, on a lens
   that fix did not cover). → **B-086**.
7. **"Your 2 inputs finish his pack"** — a literal count of the scholar's outstanding inputs. → F13.

None of these was found by reading the code, this session or in the five before it.

## 9. Stated limitations, measured

The walker lists; each limitation below is a place where its list is weaker than it looks, and every one is
measured rather than supposed.

1. **A legitimately-zero count cannot be told from a literal zero.** Neither moves when the ledger changes,
   so the temporal diff flags both. Measured on the first full census: **25 of 966** static findings (3%)
   are zero-valued. B-085 was written as a defect on exactly this mistake and struck the same day. Such
   findings are judged, never assumed.
2. **A count over a sub-category needs the perturbation to reach that category.** `copy` mode appends
   unperturbed copies of six spread members; a category whose members all sit between those six still will
   not move. The both-ends marker makes this rare (every equality and prefix filter breaks anyway), but it
   is not impossible.
3. **A figure the page derives from two keys is sourced by neither.** Provenance matches leaf values,
   formatted forms and array lengths; an honest derived figure (a difference, a percentage of a total) is
   listed as unsourced. That is the B-081 class and finding it was the point — but a legitimate derivation
   lands in the same list, and only the judged walk can tell them apart.
4. **The subject lexicon is a list, and a list can be short.** A heading whose domain is not in it is never
   checked; a key not in a domain makes the section that reads it look empty (measured: `joints`, `loops`,
   `harmony` were missing, and the home page's crew section was flagged until they were added).
5. **It reads one viewport at a time.** `--width` is supported; the standing gate runs 1600. A narrow walk
   is F24's row, not this one's.
6. **It cannot see a page that does not render.** A render error is recorded per page × lens (`errors`),
   and there are none today — but a page that throws lists nothing else, so an empty finding list for a
   page is not evidence of health until `errors` is empty too.

## 10. Two findings the FIX produced, both about method

**a. The MC plan had a gap, and the walker found it.** `--mc` proved the finding set stable across
perturbation SEEDS inside one process. It never proved it stable across separate RUNS. The trade and chart
pages build a simulated book and tape from `Math.random`, so a walk of an unchanged page reported **82 new
findings** whose only cause was fresh random draws. A baseline that cannot survive a re-run is not a
baseline. Closed by seeding the page's own randomness before every navigation: the walker measures
structure, not draws, and the simulated values stay listed as unsourced because that is what they are.
Proven: baseline written, immediate re-run **GREEN, zero drift**.

**b. A defect found at one site is a defect to search for.** B-081's fix landed on `cwFindings()` and the
census still carried "723 hand-offs" — the crew panel's own header computes the identical sum at a second
site. Only the re-walk showed it. The rule this session adds to the per-build routine: after fixing a site
the walker named, RE-WALK and confirm the finding is gone, rather than assuming the site was the defect.

**Final state of F40.** Six checks, six library modules, one runner. Census: **1,553 findings** over 20
pages × 5 lenses, with `nothing` and `claims` at zero and no render error. Baseline reproducible across
runs. Five plants, each RED. `--mc` GREEN across seeds. Home and crew, the two most-audited pages, carry
**7** findings between them, down from 14 before the fixes.

## 11. The third reproducibility finding: a finding's identity is its SITE

Seeding `Math.random` made the walk reproducible against an unchanged ledger. It was not enough. A fresh
emit alone then produced **60 new findings** — the trade page builds its simulated book from a base price
that moves with the data, so the digits at sites already in the baseline were all different.

The correction is conceptual, not cosmetic. **A finding names a site, not a number**: *"this place prints a
figure no key carries"* is the defect; which digits were there when the walk ran is not. The baseline is
therefore keyed on `page|lens`, the kind, and the alphabetic skeleton of the surrounding text — which
neither a perturbation nor a re-emit can change — while the full text stays in the census for reading.

Proven: baseline written, the emitter run again so the ledger genuinely changed, re-walk **GREEN, zero
drift**; and all five plants still **RED**, because a plant adds a site the baseline does not have.

**Final gate state, F40:** census **1,507** findings over 20 pages × 5 lenses; `nothing`, `claims`,
`contradictions` and `errors` at zero; reproducible across runs AND across emits; five plants RED; `--mc`
GREEN across seeds.
