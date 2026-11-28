# F91 / CL-339 — pre-registration addendum 11, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code change
below. Its SHA-1 goes into `prereg_addendum11_sha1.txt` beside it.

## The defect (CL-339)

`closing_addendum` and `_heads_cluster` treat a heading as naming a cluster
whenever the cluster's bare F-number appears ANYWHERE in the heading's first
line. On the live ledger, F91 is read from addendum 805, F74's. Its heading
says "so the F91 verifier (R-F91-7) can read it". So A and L verify F91's
close against prod-f7's cited commits and LEFTOVERS.

## The rule

A heading HEADS cluster K when either:
- K's full key appears in the heading line, or
- K's F-number is the FIRST standalone F-number in the heading's subject (the
  text after the first em dash; the whole line when there is none).

A "standalone" F-number is not glued to a letter, digit or hyphen, so the
`F67` inside `R-F67-1` is not one. `closing_addendum` and `_heads_cluster`
share this one rule. The body fallback (the full key in the text) is
unchanged.

## Plants

| Plant | Must read |
|---|---|
| Q10: the cluster's own addendum, then a LATER one headed by another cluster whose heading mentions this cluster's F-number second | A reads the cluster's own addendum |
| Q10 twin: a later addendum whose heading STARTS with "F91's follow-up" | A reads the later addendum |
| Q10b: `R-F67-1 RULED ... for F14` | the heading heads F14, not F67 |
| Q10c: the close-only path (`builder_addendum`), with a report naming 805 and 785 | 785 is taken; 805 is not headed by the cluster |
| live twin: F91 at HEAD with `--no-tests` | A reads addendum 785 |

On HEAD's code Q10 and Q10c must be RED.

## Measured before the code

At e18ce04, among the fold era's headings (addendum 580 on), the first-F rule
drops F91 from 805, F88 from 813, F70 from 761 and seven more mentions. It
keeps every true head sampled (639, 683, 736, 743, 763, 766, 782, 787, 792,
797, 816).
