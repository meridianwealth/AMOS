# R-F45 — root files cited by bare name (CL-397), and struck citations that still read red (CL-581)

Session A10, worktree wt-A10, 2026-11-12. Dispatched from batch B-1 at A10's F160 submit. **RESEARCH ONLY.**
F45 is tier 3, and Hussain chose option 1 via amos-assistant: hands made before the CL-669 tier-gate fix follow the
gate. So no claim is taken and no code is written until amos-assistant says tiers 1 and 2 have finished. This note
covers drill stations 1 to 3 and the measurements. Stations 4 onward wait for the release.

## Route (R4)

**CL-397, an ABSENCE claim at step 2: a tracked root file reads MISSING.** The quote is from
`adaptive_apex/governance/citation_check.py` `path_states`: *"A bare basename resolves only among the code roots,
as before"*. The code path: a slash-less token goes to `_basename_map`, which walks `CODE_ROOTS`
(`adaptive_apex`, `scripts`, `tools`, `tests`) only, and `_evidence_rel` returns None for any token without a `/`.
The claim SURVIVES steps 1 to 6. The docstring states the scope and gives no reason for leaving root files out.
F45's earlier fold (CL-145) widened the slashed branch to evidence files and left the bare branch as it was.

**CL-581, a DEFECT claim at step 2: two owners disagree (clause a).**
- `path_states` reads every backticked span, struck or not. `CODE_PATH.findall(text)` runs on the raw addendum.
- The ledger stager refuses a correction that does not keep the HEAD words struck.
- So a struck wrong citation is read as a live one, and the newest-addendum test stays red until a later addendum
  becomes the newest.

Step 6, the estate's precedent: `tests/test_claude_md_makes_no_stale_claims.py`'s docstring, item 3, says
*"Struck text is deliberately exempt (see `_strip_retracted`) ... Scanning it would fire on every
correctly-executed correction and train everyone to ignore this test."* That rule covers its CLAIM checks. The
citation test is a claim check of the same kind: it asserts the cited file exists. It does not carry the exemption,
and no record says why not. Clause (b) applies: silence is not an explanation, so the defect stands.

## Check what exists

- `capability_inventory --check citation` names `citation_check.py` and `tools/verify_citations.py`. Nothing else
  resolves citations, because `done_index.py` imports this resolver.
- `_strip_retracted` exists only inside a test module, so it is not importable code to reuse. Building a stripper
  would be a second copy unless that one moves. That question is held for station 14.

## Measured on this tree (wt-A10 at a3f9d582, 2026-11-12)

- **Tracked `.py` files at the repository root: 14**, `conftest.py` and 13 `throwaway_*.py` scripts. Each was
  checked by `git ls-files` against the code roots. **0 of 14 has a namesake under a code root**, so resolving a
  bare name at the root as well would make no name newly AMBIGUOUS today.
- **Addenda on the live ledger: 1,107; 6 carry a struck backticked `.py` citation.** That is how often a struck
  citation has occurred in all. A strip changes only the newest-addendum reading.

## Differential (stations 1-3; not yet decided)

CL-397:
* **G1:** the bare branch also resolves `root / tok` as an EVIDENCE file, under the same `git check-ignore` and
  `ls-files` checks as a slashed evidence path, and a name found both at the root and under a code root reads
  AMBIGUOUS. This keeps `resolve_code_path`, which `done_index` credits rows by, unchanged, as CL-145's design
  required.
* **G2:** widen `CODE_ROOTS` to include the root. Rejected on reading: `done_index` would start crediting root
  scripts as code.

CL-581:
* **S1:** `path_states` drops `~~struck~~` spans before reading. A struck citation is withdrawn, as the precedent
  rules for claims. `tools/verify_citations.py` LISTS the struck tokens as withdrawn, so they stay visible and are
  never refused.
* **S2:** the stager allows the newest addendum's citation to be re-spelled in place. Rejected on reading: it
  re-opens the append-only rule (CLAUDE.md, standing rules), a settled ruling.
* **S3:** leave both alone and correct a bad citation by a dated note in a NEW addendum. That is today's only
  route, and it costs a red close for every session until the next addendum lands (CL-581's own evidence: F103's
  close).

Open for station 8: graded external sources on retraction marking in append-only records (S1's precedent is
internal), and one that argues against exempting retracted text.
