# R-F45 (2) — a bare name can name a root file, and a struck citation is no citation

*2026-11-16, session A10, worktree wt-A10. Cluster `F45-CITATION-ARTIFACTS-PATH`,
rows CL-397 and CL-581, dispatched from batch B-3c (Hussain, 2026-11-16, "yes").
The first half of this cluster (CL-145, addendum 645) is
`research/R-F45-citation-artifacts-path.md`; read it first. This note covers
only the two rows that arrived after it.*

Grades: **A** peer-reviewed and replicated, or a normative specification ·
**B** practitioner-measured, self-published by a seller (say what) ·
**C** marketing or anecdote · **E** worth pre-registering here.

## Route (R4)

**CL-397, the claim with its file and quote.** `adaptive_apex/governance/citation_check.py`,
`_evidence_rel`, before this build: `if "/" not in tok: return None`; and
`unresolvable_paths`' own docstring says it returns spans *"naming no file a
clone of this tree can carry"*. A tracked root `conftest.py` is a file a clone
carries, and it was returned.

- Step 1, our own data: answered. Measured on this tree (below): 5 citations of
  `conftest.py`, in addenda 879, 1079, 1163, 1190 and 1229, read MISSING; `git ls-files`
  lists `conftest.py` at the root.
- Step 2, the docstring: it contradicts the behaviour (clause a), so the
  contradiction is the finding.

**CL-581, the claim with its file and quote.** The same module read every
backticked span, struck or not; `adaptive_apex/governance/ledger_stage.py`
refuses a correction that re-spells a HEAD line (*"strike the HEAD words"*).
Addendum 1100's corrector had to strike AND un-backtick the token, and says so
in the ledger: *"the bare name is struck, unbackticked because the checker
reads struck text"*.

- Step 2: `done_index.py` already says *"a STRUCK span, because the ledger's
  own rule is that struck text is retracted"*; `alerts/rulings.py` reads it
  the same way (*"struck text is not the claim"*). Two readers of one ledger
  disagreeing on what a strike means is clause (a): the finding, not a
  question of which owner is right.
- Step 6, the ledger: S6 makes the strike the correction, and CLAUDE.md says
  *"a retraction that merely quotes the wrong claim reads as the claim
  itself"* — the remedy it names is to strike it. The checker read a strike as
  the claim itself.

## Differential

| Candidate gap | Evidence that separates it | Verdict |
|---|---|---|
| CL-397 (a): the slash-less branch is scoped to code roots | the measurement: every MISSING bare token that is a real file is at the repo root (`conftest.py`); no root file shares a code basename | **the gap** |
| CL-397 (b): `resolve_code_path` should learn the root | `done_index.py` credits rows by it and its scope is code (CL-145 kept it so); a root conftest crediting a register row is a different question | rejected; `resolve_code_path` unchanged, tested |
| CL-581 (a): the citation reader does not know what a strike is | the replay: on the live ledger no struck backticked token exists at all, because the only way past the gate was to un-backtick it (bf112f0d) | **the gap** |
| CL-581 (b): the stager is wrong to demand the struck words stay | S6 is ruled and append-only; reopening it is a settled ruling (break-test item 6) | rejected |
| CL-581 (c): the newest-addendum test should skip dated notes | a note under an addendum is still a claim; mention-versus-citation is a language judgement the module's own docstring refuses | rejected |

## Gap

**CL-397:** nothing reads a bare name as a root file. Today a tracked root file
cited bare is refused as missing, and a session drops the backticks to get
past, which removes the citation the check exists to verify.

**CL-581:** nothing tells the citation reader that struck text is retracted.
Today a corrected citation stays refused while its addendum is newest; the
correction can only pass by losing its backticks, and a correction note that
names the wrong token in backticks re-arms the refusal.

What the mechanism does that the check does not require: (1) a struck span is
**named**, with what it names (`PathState.struck`, beside the real state), so a
retraction is visible rather than hidden; (2) a struck path or a struck quote
is **no basis for VERIFIED** in `verify()` — the quote gate gains the same
reading; (3) a root file sharing a code basename is AMBIGUOUS with both
candidates, never a silent pick; (4) the stager's F48 evidence check, which
asks `_evidence_rel`, now sees a bare root citation too, so an untracked root
file cited bare must travel with its addendum.

## Classification

None of money, a venue order, the universe, compliance, a §51/§46.3
amendment, an append-only rewrite, an external send, or a new number in a
decision path. A governance CHECK repair under R3, its own act. No ruling
needed: the register rows say `eng | no`.

## Pre-mortem

Assume this failed in a month. Why?

1. A session strikes a real, unresolvable citation to silence the gate with
   no replacement. Then the addendum names no live code file and reads EXEMPT.
   Mitigation in place: S6 requires a dated note with the replacement, and the
   struck token is now NAMED by `path_states` (and so by
   `tools/verify_citations.py`). Not refused: refusing a retraction re-creates
   CL-581.
2. A lone `~~` pairs with a later one and swallows live citations between —
   addendum 919 carries exactly this inside a code span. Code spans are masked
   first, strikes stop at a blank line and three tildes are not a strike (GFM);
   the naive-strike plant shows 250 false passes without this.
3. A root file comes to share a code basename and every bare citation of the
   code file starts failing as AMBIGUOUS. Measured: none today; the refusal
   names both candidates, so the fix is a path.

## Research

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A (normative spec) | GitHub Flavored Markdown Spec 0.29-gfm, §6.5 Strikethrough and §6.3 Code spans, github.github.com/gfm (read 2026-11-16) | quoted: *"Strikethrough text is any text wrapped in a matching pair of one or two tildes"*; *"Three or more tildes do not create a strikethrough"*; *"As with regular emphasis delimiters, a new paragraph will cause strikethrough parsing to cease"*; *"Code span backticks have higher precedence than any other inline constructs except HTML tags and autolinks."* | defines what a strike is, so the reader adopts the definition instead of a looser regex; the ledger renders through it |
| A | Schneider, Ye, Hill & Whitehorn 2020, *Continued post-retraction citation of a fraudulent clinical trial report, 11 years after it was retracted for falsifying data*, Scientometrics 125 (read via the University of Illinois news release; the paper itself did not fetch, CITED AND NOT QUOTED for its own text) | quoted from the release: *"The retraction was not mentioned in 96% of the 112 direct post-retraction citations"* | **argues the other way** on one point: retracted content keeps being consumed as if it stood, so a reader must not merely DROP retracted text — it must keep the retraction visible. Shaped the `struck` flag: named, not hidden |
| A | Sadowski et al. 2018, CACM 61(4), carried from the first F45 note | *"the analysis should never stop the build for correct code"* | a corrected, struck citation is correct work; refusing it is the false refusal CL-581 records |
| A | Klein et al. 2014, PLOS ONE, carried from the first F45 note | the cited material must be in the shared archive | a root file is in git like any other; the code-root scope was not a durability rule |

## Reconciliation

- **Code** runs one reader that took every backticked span as a claim and
  scoped bare names to code roots. **Vault/ledger** rules strikes as
  retractions (S6) and two sibling readers (`done_index`, `alerts/rulings`)
  already honour that; addendum 1100's note records the workaround. **Research**
  defines a strike (GFM) and warns that retracted content must stay visibly
  retracted (Schneider).
- **Why they disagreed:** an unbuilt intent. CL-145 widened the reader to
  "a file a clone can carry" by path and left the slash-less branch on its old
  scope; nobody taught this reader the strike rule the other two readers had.
- **Reconciled:** bare names resolve among code roots first, then the root
  file, AMBIGUOUS when both; struck spans are named and never judged, by GFM's
  definition with code-span precedence.

## Measured on this tree

Derived from data: the live `MILESTONE_LEDGER.md` at 49249c3f, 1,178 addenda,
read through `citation_check` (scratchpad script `m1.py`, re-runnable from the
build's commit):

- root `.py` files: 14; sharing a code-root basename: **0**
- bare tokens that are root files and read MISSING: **`conftest.py`, 5
  citations, addenda 879, 1079, 1163, 1190, 1229**
- addenda with an odd `~~` count: 1 (919, a lone `~~` inside a code span)
- strikes spanning a blank line: 0
- unresolvable set shrinking when struck text is dropped: **0**; `verify()`
  verdicts moving: **0**. The zero is the workaround, not health: no struck
  backticked token survives on the ledger because the gate refused every one.

## Simulation — `scripts/mc_f45_root_and_struck.py`

300 worlds, each a fresh git repository, eleven kinds of span, truth from
construction. Seed 20261116:

| rule | citations | errors |
|---|---|---|
| fixed (`path_states(...).refused`) | 2,395 | **0** GREEN |
| plant `--plant-pre-397` | 2,395 | **456** false refusals (root 228, root untracked 228) RED |
| plant `--plant-pre-581` | 2,395 | **437** false refusals (struck ambiguous 214, struck missing 223) RED |
| plant `--plant-naive-strike` | 2,395 | **434**: 250 false passes (live citations swallowed by a mis-paired `~~`), 184 false refusals RED |

Fresh seed 20261117: 2,429 citations, **0** errors, GREEN. Two runs on the fixed
seed are byte-identical. Real-ledger leg: **0** refusals added; **5** removed,
all `conftest.py` (addenda 879, 1079, 1163, 1190, 1229), each now EVIDENCE. The fixed-seed
record is `artifacts/mc_f45_root_and_struck.json`, written through
`gate_report.write_record`; its two temp-world write sites are declared in
`gate_report.NON_RECORD_SITES`. A separate
gate from `scripts/mc_f45_citation_paths.py` because that one writes an
append-only artifact on its default seed, which must keep reproducing.

Scenario coverage against the research: GFM's three strike rules each have a
twin test (paragraph end, three tildes, code-span precedence); Schneider's
point (retraction visible) has `test_plant_cl581_...` asserting the struck
token is named with its real state.

## Break-test before adopting

- reused holdout: none — the ledger replay is a regression leg, not a fit.
- hindsight labels: truth is by construction in the worlds; the real leg
  asserts only "no refusal added" and the measured instance.
- small N per cell: each kind is cited ~200 times per run.
- uncounted trials: one design, three plants, all reported.
- cost differences: none (no money path).
- a settled ruling it re-opens: S6 — it does not; it reads S6 as written.
  The stager is untouched.
- an existing module it duplicates: the strike reading exists as
  `_STRUCK` in `done_index.py`, `alerts/rulings.py`, `ruling_record.py` and
  `adopt_authority.py`, each `~~.*?~~`. Not imported: `done_index` imports this
  module (a cycle), and the naive form is the plant that fails here (addendum
  919). Recorded, not fixed in those modules: they read short cells and lines,
  where a lone code-span `~~` has not been measured.

**Agreement:** the legs agree. GFM (A) defines the strike this reader now
uses; Sadowski (A) and the measurement (5 refused `conftest.py` citations, and
the un-backticked workaround in 1100) say both refusals were of correct work;
the simulation shows each pre-fix reading fails in its own direction (456 and
437 false refusals) and the naive strike fails both ways (250 false passes),
while the fix makes 0 errors in 2,395 citations. Where they disagree:
Schneider (A) warns against hiding retractions, which a plain strip would do;
the reconciled reader names them instead.
