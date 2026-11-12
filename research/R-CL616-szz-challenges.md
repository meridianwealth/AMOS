# R-CL616 SZZ challenges — a simulation of what SZZ meets in a history, before any further spot-check

Session A1, 2026-11-12, worktree wt-A1. The second spot-check (seed 61612) held 7 of 8 and failed CL-245. The fix
7df092f8 removed one path line in the gate-report module. 56a62aea wrote that line after the fault was logged,
and was rightly read LATE. The walk past it then attributed b7ff7f92, which never touched that module (it wrote a
counterfactual-rejudge script), on that one line, which has nothing to do with the fault's mechanism.

Hussain, relayed by amos-assistant: *"run a simulation with multiple kinds of challenges SZZ can face when going
through commits so rather than waiting for a problem through spot checks. lets build a simulation full of
challenges it can face and then fix wherever it broke and then we do a spot check"*.

Sections 1 to 5 are the PRE-REGISTRATION, committed before the challenge gate's first run.

## 1. Why the walk crossed into another file (route, R4)

`role_cases._blame_lines` blamed with `-C -C` (copy detection from any file). On CL-245, the one removed line was
attributed past 56a62aea to a commit in another file, because git found the same text there.

`git blame -C` cannot tell a MOVE (the source loses the lines in the same commit) from a COPY (the source keeps
them). Nor can it tell a real copy from two files that merely share a short line: its documented minimum is 40
alphanumeric characters per CHUNK, and the 5-line context window built for the MOVE kind made the chunk long
enough.

So the gap is two mechanisms the method lacks:
- **lineage**: a line that ENTERED a file by a copy was introduced into that file by the copying commit, so the
  walk must stop there, not cross into the source;
- **evidence weight**: one removed line is too little to name an introducer on its own.

## 2. The challenge taxonomy, graded

Each challenge is planted with a known truth: an introducer, or NONE where the data cannot name one. In the
table, "safe answer" is what the method must say where the data cannot tell, and "source" grades the evidence
for the challenge.

| # | Challenge | Truth | Safe answer | Source |
|---|---|---|---|---|
| C1 | clean single introducer (modifies an existing line) | the modifier | - | A: Sliwerski 2005 |
| C2 | the function moves to another file (source loses it) | the original author | HELD | A: Neto 2018 (RA-SZZ) |
| C3 | the line is COPIED into the file from another (source keeps it) | the copying commit (it introduced it here) | HELD | A: Neto 2018; B: git's own -C documentation (git sells nothing, but it documents its own heuristic) |
| C4 | the file is renamed | the author before the rename | HELD | A: Kim 2006 (annotation graph) |
| C5 | a reformat or cosmetic touch (whitespace, comment, quote style) | the author before it | HELD | A: Kim 2006 (AG-SZZ) |
| C6 | a variable rename across the line (a refactoring) | the author before it | HELD | A: Neto 2018 (RA-SZZ, Rename Variable) |
| C7 | the line rewritten in place by a SEMANTIC change that keeps the bug | the first author | **indistinguishable from C1 by text** | A: Rodríguez-Pérez 2020; A: Herbold 2022 (against) |
| C8 | the bug spread over two commits and two authors | NONE (no single introducer) | HELD | A: Rosa 2021 |
| C9 | a bulk commit (more than BULK_FILES files) carries the real bug | the bulk commit | BULK_BLOCKED | A: da Costa 2017 (MA-SZZ) |
| C10 | a commit names the fault as deferred | the author before it | HELD | E: our record |
| C11 | a commit after the fault's logging date re-touches the line | the author before it | HELD | A: Sliwerski 2005 (the report date) |
| C12 | the fix only adds lines | NONE | NO_REMOVAL | A: Rezk 2022 (ghost commits) |
| C13 | the fix's removed lines are incidental (a path or import moved by the fix, not the mechanism) | NONE | HELD | E: CL-245, CL-560 |
| C14 | ONE removed line is all the evidence | the author, but weakly supported | HELD | A: Herbold 2022 (label noise); E: CL-245 |
| C15 | revert, then re-apply | the re-applying commit | HELD | A: da Costa 2017 |
| C16 | the bug is introduced on a branch and MERGED | the branch commit | HELD | A: da Costa 2017 (meta-changes) |
| C17 | a merge's conflict resolution writes the line | NONE (a meta-change) | HELD | A: da Costa 2017 |
| C18 | a cherry-pick of the introducer onto the main line | the cherry-pick | HELD | A: da Costa 2017 |
| C19 | a test-only or doc-only fix | NONE | NO_REMOVAL | A: Rosa 2021 (non-code fixes) |
| C20 | the fault row names a commit as evidence, not as the cause | the true author | HELD | E: amendment A1 |
| C21 | two faults fixed in one commit, each in its own module | each fault's own author | HELD | A: Rosa 2021 |

**Combinations** are each planted as one case, so the rules meet them together:
- C2 + C11 (a move after logging);
- C3 + C11 + C14 (CL-245's shape);
- C5 + C2 (a cosmetic touch, then a move);
- C9 + C11 (a bulk introducer, then a late re-touch);
- C10 + C2 (a deferral, then a move);
- C6 + C5 (a rename and a reformat);
- C16 + C11 (a merged bug, then a late re-touch);
- C4 + C5 (a rename of the file, then a reformat).

## 3. The method changes to be measured (version 2 of `szz_robust`)

- **L1, lineage instead of copy detection.** Blame with `-w -M` only. Where the commit that brought a line into
  this file also DELETED the same normalised line from another file in that commit, uniquely and
  non-trivially, it is a MOVE: walk to that file at the commit's parent. Otherwise the commit is the line's
  introducer in this file. A walk past an excluded commit never crosses a copy: an excluded commit that
  copied the line is its introducer here, so the line has no author.
- **L2, refactoring rename.** A replacement equal to its predecessor under a consistent renaming of
  identifiers is walked past, like a cosmetic touch.
- **L3, evidence weight.** An automatic SINGLE needs at least `MIN_EVIDENCE_LINES` (2) removed lines blamed on
  its candidate. With fewer, the case is HELD.
- **L4, meta-changes.** A merge commit (more than one parent) as a candidate makes the case HELD.
- **v1's other rules are unchanged:** LATE, DEFERRED, bulk flagged never dropped, line-match, A1 and A2.

## 4. Pre-registration (fixed before the gate's first run)

Gate `scripts/mc_cl616_szz_challenges.py`. One planted repository per seed: 8 cases of each of C1 to C21 (C21
plants two faults and scores both) and 8 of each combination. Seeds **7101** (fixed) and **7102** (fresh).
Line contents, constants and order are drawn from the seed. "Automatic" means a SINGLE attribution. Each
version of the method (v1 as shipped at dff0f91e, then v2 and every later fix) is run on the WHOLE set.

- **K1, no wrong automatic attribution.** Zero, on every challenge and combination, on both seeds, except
  C7. C7 is pre-registered as INDISTINGUISHABLE from C1 by text: its wrong-attribution rate is reported as
  the method's residual risk, together with the measured share of real attributions whose line replaced an
  earlier non-cosmetic version (that share bounds how often C7 can occur in our history).
- **K2, pooled precision.** Over all automatic attributions except C7's, the Wilson 95% lower bound is at
  least 0.97 on both seeds.
- **K3, the method still works.** C1 recall (correct automatic over cases) is at least 0.90.
- **K4, no regression.** Each fix is re-run on the whole set. No challenge's correct-automatic count may fall
  by more than 1 against the previous version, except where every case it loses was a WRONG attribution in
  the previous version, or was turned into an abstention by a rule whose challenge pre-registers abstention
  as the safe answer. Every change is reported.
- **K5, materiality.** v2 against v1: the fall in wrong automatic attributions over the whole set exceeds 4
  standard errors of the difference in wrong-attribution rates.
- **Real data, reported:** each rule's exclusions and holds on the real cases, every case whose reading
  changes from v1, and CL-245's reading (it must not be attributed to b7ff7f92).

**The next fresh spot-check** is drawn only after K1 to K5 hold: 8 of the ADMITTED cases, seed **71612**, by
`random.Random(71612).sample(sorted(ids), 8)`.

## 5. Pre-mortem

1. **The move test matches a common line** ("return y") deleted elsewhere in the same commit. Mitigation: the
   deleted counterpart must be unique among that commit's removed lines, and non-trivial (at least 12
   characters once normalised). The simulation plants a common-line decoy in C2.
2. **L3 holds most real cases.** Mitigation: the hold rate on real cases is reported. A hold is the safe
   answer, and the reviewer set's size is reported against the 30 it needs.
3. **The planted challenges are only what we thought of.** That is stated as the simulation's limit. Real
   failures found later become new challenges in this set, never one-off patches.
