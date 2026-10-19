# F91 / CL-325 — pre-registration addendum 8, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code change
below. Its SHA-1 goes into `prereg_addendum8_sha1.txt` beside it.

## What addendum 7's live twin refuted

Addendum 7 took the builder to be the PREVIOUS assignment. On a replayed copy
of the live ledger, F21 has two hands:
- #1, prod-49, the builder, whose report was recorded 2026-10-17;
- #2, prod-07, an ordinary hand of 2026-10-19 that is still OPEN.

Marking it close-only means releasing #2 and handing again. The "previous
assignment" is then prod-07's, which built nothing. The twin read
`built_by adaptive-apex-oneclick-prod-07` and failed A, L and H. The plants
had passed because each one put the builder directly before the close-only
hand.

## The corrected rule

The builder is the NEWEST earlier assignment of the cluster that meets both
conditions:
- its own session has a five-section hand-off record for the cluster, dated
  on or after that assignment's hand date;
- it is not itself close-only. A close-only hand carries its own `built_by`
  and `built_on` forward instead, as before.

`hand(..., close_only=True)` reads the hand-off records under the same root.
If no earlier holder has reported a build, the hand is REFUSED and the refusal
says so. Everything else in addendum 7 stands.

## Added plant

| Plant | Must read |
|---|---|
| Q7g: s1 builds and reports; s2 gets an ordinary hand and is released unreported; close-only hand to s2 | `built_by` s1, and A, L and H pass on s1's build |
| Q7e (amended): a close-only hand where no earlier holder reported | REFUSED |

The live twin is re-run unchanged and must read A addendum 776, L PASS, and H
the builder's report of 2026-10-17. The live ledger's md5 must not change.
