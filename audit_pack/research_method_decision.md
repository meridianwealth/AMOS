# Research method: decision for Hussain

The draft: `audit_pack/research_method.md` on `audit/2026-12`, git blob `8b00dceb505a4828d139d202dfaa571899561bd9`
(`git hash-object audit_pack/research_method.md` at commit d47addac). This file changes nothing in it, and records
no ruling.

## The tightenings the draft took from the `ask_readiness.py` docstring, searched for in `MILESTONE_LEDGER.md`

The docstring, and `research/R-CL769-ask-readiness.md` line 18, say the method was *"ruled (2026-11-14, tightened
2026-11-17, 2026-11-18, and 2026-11-19 on R-CL79-1)"*. Searched on 2026-12-04 (grep of the ledger for entries dated
2026-11-17 to 2026-11-19 naming the four steps, a step, a send-back, full text or own commit):

- **2026-11-17:** FOUND as a send-back, not as a restatement of the method. Addendum 1288, dated note at ledger
  line 104865, *"PROVISIONALS triaged by Hussain"*: the open provisionals *"SENT BACK for the four steps in order,
  "send the rest for four step method""*. It applies the method to provisionals; it does not state new rules for
  the steps.
- **2026-11-18:** NOT FOUND as Hussain's own words. The only entry is a relay: addendum 1308, ledger line 105926,
  *"pending the four-step method (Hussain's instruction, relayed 2026-11-18)"*. The instruction's text is not in
  the ledger.
- **2026-11-19 (R-CL79-1):** NOT FOUND as its own entry. The ledger holds the ruling made after the four steps
  were done (addendum 1327, dated note at ledger line 106983, *"R-CL79-1 RULED ... "yes for cl79-1""*), and
  addendum 1332 cites the four-step note `research/R-CL79-L05a-step-basis-four-step.md`. The send-back that the
  docstring says tightened the method is not recorded in the ledger.

So the specific rules added on those three dates (for example "each step in its own commit" and "quotes from full
text") are on record in code (`ask_readiness.py`, checks O1–O4, Q1, Q2, G1, C1), not in a ruling text.

## Options (Hussain's decision; nothing is chosen here)

1. **APPROVE as written.** The draft becomes the stated method, with its sources as listed.
2. **APPROVE with changes.** List each change, for example:
   - state the 2026-11-17/18/19 tightenings in Hussain's own words, as a new ruling, since the ledger lacks them;
   - say whether the code checks in `ask_readiness.py` (O1–O4, Q1, Q2, G1, C1) ARE the method or only enforce it;
   - say whether the R-24 two-way ratchet (addendum 549) is part of the research method or a separate rule.
3. **AUDIT AGAINST THE DRAFT.** The auditor treats `research_method.md` as unratified, and audits practice
   against it as a description, not a rule.

## Ruling

Hussain's ruling (verbatim): ________________________________________________

Date: ____________
