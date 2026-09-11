# External Kernel Audit — Protocol v1

**Status: SET UP, WAITING FOR EXTERNAL AGENT** (flagged 2026-09-11,
ledger addendum 258; non-blocking — estate work continues; the flag
clears when the first engagement runs). Drafted by the kernel's author,
to be EXECUTED only by an auditor independent of that author on the
estate's own H51 fingerprint axes — which is the entire point: the
strongest available machine independence is a DIFFERENT MODEL (the
`model_id` axis; a fresh session of the same model shares model-shaped
blind spots, Knight–Leveson's lesson operationalized by our own test).
Basis: NASA IV&V independence, DO-178C verifier≠author, Nemeth 2001 via
H55a. Cadence: quarterly at M3+, or on Hussain's call.

## Who may audit

An agent satisfying ALL of: (a) different model family from the
kernel's author of record; (b) no authorship of any audited act; (c)
read access to repo + vault + ledger; (d) writes ONLY its audit report
— never code, never the ledger, never the vault.

## The auditor's own discipline (the estate's law applies to it)

- Every material challenge carries a COMPETING HYPOTHESIS with its own
  evidence path (H55a) — bare objections score as TOKEN_OBJECTION.
- Findings are claims: truth level + status per SAS-§2/§3; UNKNOWN
  where evidence is absent; no manufactured citations (GROUNDED class).
- The auditor's findings earn authority by vindication (H55a's ledger
  pattern): its first engagement's findings are evidence, not verdicts,
  until Hussain rules on them.

## First engagement scope (bounded, ~one session)

1. **The self-graded claims**: re-derive 10 randomly chosen constants
   pinned in `tests/test_standards_reconstruction.py` from the raw
   sources; any mismatch is a finding.
2. **The sims' honesty**: re-run the four design_sims with fresh eyes;
   check each pre-registered decision rule was not edited after
   results (git history is the oracle).
3. **The blindness ledger's blind spot**: name three fault classes the
   v10 build could NOT detect (the auditor's competing-hypothesis
   obligation applied to coverage) — with a proposed planted world for
   each.
4. **The firewall**: attempt to construct a path by which a done-measure
   could reach a learner input despite the pin (adversarial, paper-only).
5. **Report**: findings with evidence, graded, plus a one-page summary
   for Hussain's sign-off. The report lands as a file; the kernel's
   author may respond but never edit it.

## Standing flag

`WAITING-FOR-EXTERNAL-AGENT` — surfaced in the assurance report's
limitations line until the first engagement completes. This flag never
blocks estate work (operator ruling, 2026-09-11).
