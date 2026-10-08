# R-F45 — a cited file is one a clone of the tree can carry, not one under a code root

*2026-10-08. Cluster `F45-CITATION-ARTIFACTS-PATH`: CL-145, tier 3, class K05,
diagnosed by -10 and logged by the F41 session (addendum 641, dated addition).
A CHECK repair under R3, taken as its own act. No ruling is needed or taken; the
criterion below is an engineering reading of R1/R4's form requirement and is
surfaced in the addendum.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller (say what) · **C** marketing or anecdote · **E**
worth pre-registering here.

---

## 1. Station 1 — the row re-measured

Measured 2026-10-08 on the live ledger and on every ledger commit (616), with
existence judged against **each commit's own tree** (`git ls-tree`), not today's.

| The row said | Measured | Outcome |
|---|---|---|
| `unresolvable_paths` reports a tracked `artifacts/` script as missing | confirmed: 4 spans in the live ledger (addenda 620, 641, 642, 643), all tracked, all refused | LIVE |
| it fails "every sitting whose script lives under `artifacts/`" | confirmed on history: **6** ledger commits had the newest-addendum path test RED for this reason alone (620 ×1, 642 ×1, 643 ×4) | LIVE |
| the contradiction "sits in `unresolvable_paths` alone" | **understated.** The same docstring ("naming no file that exists") was also false for a bare basename naming TWO code files: 4 spans in addendum 43 (`base.py` names four files) read as missing, in 18 ledger commits | WIDER — same function, same contradiction |
| (not stated) | `_basename_map` cached ONE global, so `resolve_code_path(tok, other_root)` answered bare basenames from whichever tree was scanned first. No caller passes another root (searched `adaptive_apex/`, `scripts/`, `tools/`, `tests/`), so it was latent; the F45 gate's temporary trees would have read the wrong one | LATENT — fixed, behaviour for `REPO_ROOT` unchanged |
| cluster note's remedy: "asks whether the file EXISTS (tracked)" | two readings in one parenthesis. Break-tested below: "exists" passes git-ignored files (262 of 262 in the gate); "tracked" as a block refuses a file written for the addendum and not yet added (274 of 274) | REMEDY RE-SHAPED |

**The other flagged spans are correctly flagged** and stay refused: 23 MISSING
(files moved to `legacy/` after the addendum, third-party paths such as
`zipline/finance/commission.py`, and session-scratchpad scripts — the CL-60
shape F24 folded in addendum 640).

**Blast radius, derived from data:** of 944 distinct code files cited across
the live ledger, **0 are git-ignored and 0 untracked** (git `check-ignore` on
bytes, with and without `--no-index`). So the IGNORED refusal refuses no
citation that resolved before. The first run of this measurement read 0 for
the wrong reason — see §4.

## 2. Research

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Klein, Van de Sompel, Sanderson, Shankar et al. 2014, *Scholarly Context Not Found: One in Five Articles Suffers from Reference Rot*, PLOS ONE 9(12):e115253 (read at journals.plos.org) | quoted: *"We find one out of five STM articles suffering from reference rot, meaning it is impossible to revisit the web context that surrounds them some time after their publication."*; *"If such a snapshot can be retrieved anywhere, it must be in one of the various web archives around the world."* | a citation is durable only if the cited material sits in a shared archive. Here the archive is git: an IGNORED file is refused because no clone will ever have it |
| A | Zittrain, Albert & Lessig 2014, *Perma: Scoping and Addressing the Problem of Link and Reference Rot in Legal Citations*, Harvard Law Review Forum 127:176 (editor-reviewed, own measurement, agrees with Klein) | quoted: *"more than 70% of the URLs within the above mentioned journals, and 50% of the URLs within U.S. Supreme Court opinions suffer reference rot"*; Perma.cc exists *"to integrate the preservation of cited material with the act of citation"* | the preservation belongs AT the act of citation — for this ledger, the commit that carries the addendum. That is the step §5 pre-registers |
| B | Collberg, Proebsting & Warren 2015, *Repeatability and Benefaction in Computer Systems Research*, Univ. Arizona TR 14-04 (self-published by the authors, who sell nothing; the CACM 2016 version could not be fetched — CITED AND NOT QUOTED for that text) | quoted: *"For 32.3% of these papers we were able to obtain the code and build it within 30 minutes"*; an author's reply: *"Unfortunately, I have lost some data when my laptop was stolen last year."* | "on one machine's disk" is the state in which the code behind results was lost. Argues against reading "exists on disk" as enough |
| A | Sandve, Nekrutenko, Taylor & Hovig 2013, *Ten Simple Rules for Reproducible Computational Research*, PLOS Comput Biol 9(10):e1003285 (guidance, peer-reviewed) | quoted: *"Rule 4: Version Control All Custom Scripts"*; *"Rule 5: … as long as the full process used to produce a given result is tracked, all intermediate data can also be regenerated."* | a cited SCRIPT belongs in version control; a regenerable output need not, if its producer is. The gate reads `.py` spans only, so it governs scripts |
| B | Sadowski, Aftandilian, Eagle, Miller-Cushon & Jaspan 2018, *Lessons from Building Static Analysis Tools at Google*, CACM 61(4) (Google's own internal data, from the team that built the tools) — **argues the other way** | quoted: a compiler-time check should *"produce no effective false positives (the analysis should never stop the build for correct code)"*; *"If the ratio for an analyzer goes above 10%, the Tricorder team disables the analyzer until the author(s) improve it."* | a check that BLOCKS must refuse no correct work. The newest-addendum test runs BEFORE the commit, when a new evidence file is untracked by construction, so "tracked or refused" would refuse correct work every time. CL-145 itself is a false refusal of exactly this kind |
| B | lychee README (open-source link checker, sells nothing), github.com/lycheeverse/lychee | quoted: *"directory links are considered valid as long as the directory exists on disk."* | practitioner tools implement "exists on disk". It is the easy reading, not the durable one; it shaped nothing here |
| — | Johnson, Song, Murphy-Hill & Bowdidge 2013, ICSE — CITED AND NOT QUOTED (the PDF did not fetch) | — | shapes nothing |

**Where the research says to be careful:** the reference-rot studies measure
URLs on the open web, which no one controls; a repository's own working tree
is controlled by the citing party, so the rot is slower and the remedy (commit)
is cheaper. The direction carries; the rates do not.

## 3. Reconciling code, vault and research

- **Code:** one resolver, `resolve_code_path`, scoped to the code roots and
  used by `done_index.py` to credit rows. `unresolvable_paths` borrowed it to
  answer a different question. **Vault / ledger:** CL-145's row and the
  cluster note name the contradiction; the rulings sittings write their
  break-tests under `artifacts/rulings_sitting_<date>/` (addenda 620, 642,
  643), and F24 (addendum 640) folded evidence that lived only in a
  scratchpad. **Research:** durable means preserved in the shared archive
  (A); a blocking check must not refuse correct work (B, opposing).
- **Why they disagreed:** not a stale document — a function reused for a
  question it was never scoped to answer. The scope was right for
  `done_index`; the reuse was the defect.
- **The reconciled picture:** two tiers, each source governing its own place.
  The test BLOCKS on *"a file git would carry"* — inside the repo, on disk,
  not ignored, exactly one file — which refuses no correct work (Sadowski),
  and refuses the one state no commit can fix (IGNORED; Klein, Collberg).
  UNTRACKED resolves and is NAMED by `tools/verify_citations.py` ("commit it
  with the addendum"), which is Zittrain's preservation-at-citation applied
  as advice, because the moment it can be enforced without false refusals is
  the commit, not the suite (§5).

## 4. Break test and simulation — `scripts/mc_f45_citation_paths.py`

300 worlds per run, each a fresh git repository in a temporary directory with
a random mix of nine kinds of citation (code, bare code basename, tracked
evidence, untracked, ignored, ambiguous basename, missing, `../` escape, bare
evidence basename), and one addendum citing them; truth from construction.

| rule | seed 20261008 | errors |
|---|---|---|
| F45 `path_states` | 2,426 citations | **0** (GREEN); seed 20261009: 2,457 citations, 0 |
| plant: pre-F45 (code roots only) | 2,426 | **538** false refusals: evidence 264, untracked 274 (RED) |
| plant: "the file exists" | 2,426 | **262** false passes, all ignored (RED) |
| plant: "tracked or refused" | 2,426 | **274** false refusals, all untracked (RED) |

Two runs on the fixed seed are byte-identical (no path, pid or clock in the
record). The real-ledger leg: every span the pre-F45 rule resolved still
resolves (0 regressed); 4 spans resolve as EVIDENCE.

**Replay over all 616 ledger commits, against each commit's own tree** (`scripts/measure_f45_citation_history.py`, output `artifacts/measure_f45_citation_history.txt`)**:** the
F45 rule turns exactly **6** newest-addendum REDs GREEN — all the instance —
and turns none GREEN → RED (61 commits stay RED, almost all because the ledger
was committed before the code it cites: 80 such citations landed in a later
commit).

**Defects in my own work found by running it, not by reading it:**

1. **The ignore check passed every ignored file in a batch on Windows.** In
   text mode each `\n` written to git's stdin became `\r\n`, so git read every
   path but the last with a trailing `\r` and matched no rule. Found by the
   new test file's first run; `_git_lines` now writes bytes. My first blast-
   radius measurement (0 ignored of 944) used the same text-mode call, so it
   read 0 for the wrong reason; re-measured on bytes, still 0, now honestly.
2. **The basename cache ignored its root** (§1) — the gate's temporary trees
   would have been answered from the real repo's scan.
3. **A docstring edit left a SyntaxError in `citation_check.py` for about a
   minute** (~14:00). The F44 session's history replay read HEAD's copy
   through a shim and was unaffected; my own baseline suite was running and
   may have collected through that window — recorded in the addendum.

## 5. What this does NOT close — pre-registered (E)

**An UNTRACKED evidence file can still reach a commit without its file.** The
suite cannot refuse it without refusing correct work; the commit can. The
estate's commit path for the ledger is `tools/stage_ledger.py` over
`adaptive_apex/governance/ledger_stage.py`, another act's module. The
pre-registered experiment: a staging check that refuses when the newest
addendum cites an UNTRACKED or unstaged evidence file, measured first on the
616-commit history for false refusals (the 80 split-commit citations above are
the population it must not refuse when the code arrives in the same push).
**Not built here** — R3, its own act — and logged through the intake door.

**Agreement:** the three legs agree. The A sources say the cited material must
be preserved in the shared archive; the B opposing source says a blocking
check must refuse no correct work; the measurement says the reconciled rule
refuses nothing that resolved before (0 of 944) and resolves only the
instance on history (6 commits); the simulation shows each one-sided reading
fails in its own direction (262 false passes, 274 false refusals) while the
reconciled rule makes 0 errors in 2,426 citations on each of two seeds.
