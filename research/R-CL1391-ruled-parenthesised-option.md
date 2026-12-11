# CL-1391 — "RULED (A) by Hussain" is not read as a ruling

F35-SITTING-RULING-ROUTE / CL-1391, session A2, worktree wt-A2, 2026-12-10. Logged by A10 (vault 20005d31, door
lines c2709f9d); joined to F35 by amos-assistant. Eng row, no ruling. Built in the F35 build, which waits on the
F35 claim (CL-1083's kept-kinds refusal; Hussain's word asked through amos-assistant).

**Simulation leg (planted run):** tests/test_cl1391_ruled_option_letter.py

## Route

The claim: `adaptive_apex/governance/ruling_record.py` line 144,
`_RULED_BY = re.compile(r"\b(ruled|ratified)\s+by\s+Hussain\b", re.I)`, does not match a ruling with an option letter
between the verb and "by". Addendum 1431's RULINGS segment reads `CL-814's R-CL814-2 RULED (A) by Hussain, *"yes"*,
ledger note d374390f under addendum 1421`, and it is not a ruled segment. `adopt_authority.ruled_index` therefore
omits R-CL814-2, and close check A reads his ruling as self-resolved.

Step 2 (the docstring) answered it. `is_ruled_segment` is *"The one test both RULINGS-line readers apply"*, and its
verb admits nothing between "ruled" and "by". Step 4 (the consumer): `provisional_build.HIS_RULING` (line 168) allows
up to 20 characters, `[^.;]{0,20}`, between the verb and "by". The two owners of "did Hussain rule this" disagree.
By R4 (a), that contradiction IS the finding.

## Differential

1. **The verb is too narrow** (this row): an option letter in parentheses breaks the match.
2. **The writers are malformed:** the ledger should never write "RULED (A)". Refuted: that form is in the record four
   ways, `RULED (A)`, `(R)`, `(a)` and `(b)`, written by several sessions, and S6 forbids rewriting it.
3. **Only 1431 is affected:** refuted by the measurement below, which also finds 1345.

## Gap (R3)

What is missing: a ruled-verb reading that admits the record's own option-letter form. What happens today without
it: two RULINGS segments ruled by Hussain read as unruled, so the rows and ruling ids they rule stay owed or
self-resolved on every reader of `ruled_segments`.

## Classification

Eng. It is a reader of the record, not a decision on money, orders, the universe or compliance, and it adds no new
number to a decision path. It does change what `ruled_segments` returns, which the CL-394 gate (N7) and three
others freeze. Those gates are re-scored in the same build, and none is re-pointed in the same act (R3).

## Pre-mortem

Assume the fix failed within a month. Likely causes:
- the wider pattern admits a negated or hypothetical form ("not RULED (A) by Hussain"). `verb_negated` must keep
  applying to the wider match;
- it admits a non-option parenthesis that is not a ruling ("RULED (in part) by Hussain"). The partial reader must
  still see "in part";
- a gate that pins the reader went RED, and nobody re-scored it.

## Measurement on our stores

Measured on this tree, derived from data: `MILESTONE_LEDGER.md` at the synced HEAD, script kept in the session's
temp dir and restated here. The wider verb is
`\b(ruled|ratified)\s+(?:\([^()\n]{1,24}\)\s+)?by\s+Hussain\b`, with `verb_negated` still applied.
- Ruled segments today: 327.
- Gained by the wider verb: **2**, at 1345 (`CL-62 RULED (a) by Hussain on 2026-11-19, verbatim "recommendation
  takena and yes send the research out"`) and 1431 (R-CL814-2).
- 1368, named in the hand, is NOT gained, and correctly so: its line opens `none yet in this addendum` and only
  reports a ruling made in note fbdf37fe.
- Forms in the record: `RULED (A)`, `(R)`, `(a)`, `(b)` by Hussain.
- Gates that read the verb, to be re-scored before landing: `scripts/mc_cl382_ruling_quote.py`,
  `scripts/mc_cl394_ruled_negation.py`, `scripts/mc_cl413_partial_scope.py`, `scripts/mc_r_cl1082_1_answered_later.py`,
  and `scripts/mc_r_cl1082_1_run2.py`.

## Sources

Read by the estate before, at full text, and quoted in the notes named; not re-fetched for this row, which reuses
the two readers' own grounds and adds no new claim to them.

| Grade | Source | Where the estate quotes it | Bears on |
|---|---|---|---|
| A | Chapman et al. 2001, *J Biomed Inform* 34:301-310 (NegEx) | `research/R-CL394-ruled-negation.md` line 45 | the option-letter verb keeps `verb_negated`: "not RULED (A)" stays unruled |
| A | Farkas, Vincze, Mora, Csirik and Szarvas 2010, CoNLL-2010 shared task (ACL W10-3001) | `research/R-CL413-partial-scope.md` line 55 | a partial word's scope; his quotation is not the record's sentence (CL-1422) |
| A | Vincze 2013, IJCNLP, argues the other way | `research/R-CL413-partial-scope.md` line 57 | uncertainty can be discourse-level: his quote saying a part is open is the stated known limit |

## Reconciliation

The code: two readers with two verb windows. The vault: the row, OPEN, eng. The research: CL-394's NegEx scope
(`research/R-CL394-ruled-negation.md`) governs negation of the verb and is unchanged. They agree that "RULED (A) by
Hussain" is his ruling, and disagree only in the strict reader's window. The cause is the third kind in the build
method: an assumption that the verb is always adjacent to "by", which the record has overturned.

## Plan, for the build

- Widen `_RULED_BY` to the measured pattern, with an option-letter group only: one to three letters, digits or
  roman numerals. "(in part)" stays out, because `_RULED_PART_BY` owns it.
- Plants: 1431's segment reads ruled (RED on HEAD); `not RULED (A) by Hussain` stays unruled (twin); `RULED (in
  part) by Hussain` stays out of `ruled_segments`.
- Re-score the five gates above; any that moves is recorded, and none is re-pointed in this act.

**Agreement:** the route, the measurement and the two owners agree that the record's option-letter form is a
ruling. They DISAGREE only on 1368, which the measurement shows is correctly not a ruling.

## CL-1422, joined 2026-12-11: a partial word inside his quote drops a ruled segment

Logged from A15's draft (vault 52e59f38, door lines b2fa80da; K05, eng, no ruling); joined to F35 by amos-assistant,
to be built with CL-1391.

**Route.** `ruling_record.whole_reading` refuses a segment with a partial word (`is_partial`, `_PARTIAL`, which matches
`\bprovisional\b`). Addendum 1591's segment reads `CL-920 RULED by Hussain, *"provisional accepted"* (R-CL920-1: ...)`.
The only partial word is inside his quotation, so his ruling reads as not whole. Step 2, the docstring of
`_BODY_OPEN` (line 542), already states the rule for dated notes: *"read in the record's OWN words only: his quoted
words saying "the rest is still open" are his, never the record's partial claim (CL-313, pinned by CL-638's ...)"*.
The RULINGS-segment reader does not apply it. Two readers disagree, which is R4 (a).

**Measured on this tree, derived from data** (`MILESTONE_LEDGER.md` at the synced HEAD): `whole_reading` drops 13 of
the ruled segments. One is dropped ONLY because of a partial word inside a quotation, 1591's (CL-920). The other 12
carry a partial word in the record's own words and stay refused.

**Gap.** A partial-word test applied to the record's own words only, in `whole_reading` as in the note reader.
Today, his quoted word decides that his ruling is partial.

**Plan.** `whole_reading` tests partial words on the segment with his quotations (`*"..."*` and plain `"..."`) set
aside, as `_BODY_OPEN` does. Plants:
- 1591's shape reads whole (RED on HEAD);
- twin: `CL-X RULED by Hussain, *"yes"*; part 2 still open.` stays refused;
- the record's own `provisional` outside a quote stays refused.
The same five gates are re-scored, together with CL-1391.

**Pre-mortem.** His quote could itself say a part stays open ("yes to part 1, part 2 later"), and the record would
then read whole. That is CL-313's accepted rule for notes: his words are not the record's partial claim, and a
session writing the record states the part in its own words. Recorded as the known limit.

**Agreement:** the measurement and the note reader's own rule agree. One segment moves, 1591's, and nothing else.

## Build, 2026-12-11: the plan changed at the focused set

*Dated note, 2026-12-11 (session A2):* the plan above widened `_RULED_BY`. The focused set read one failure on it:
`tests/test_ruled_negation.py::test_the_fix_only_removes_acceptances_on_the_whole_ledger`, *"AssertionError:
('1345', ['CL-62'])"*. That is CL-394's pin that `ruled_segments` only ever REMOVES acceptances. By S1 and R3 the
check stays as it is, and the build changed. It follows CL-971's precedent (`reference_segments`, *"Kept apart
from `ruled_segments`, whose contract CL-394 pins"*):
- `_RULED_BY` is unchanged;
- a new `ruling_record.option_segments(block)` returns each option-letter ruling made explicit, as `RULED by
  Hussain (option A)`;
- `ledger_rules`, `ruled_rows`, `adopt_authority.addendum_rulings` and the CL-1082 finder read it beside
  `ruled_segments`.

**Measured on the whole ledger, HEAD's `ruling_record` against the build**
(`research/f35_runs/rescore/diff_readers.py`, output beside it):
- `ruled_rows`: 267 to 268. It gains CL-920 (CL-1422's 1591) and loses none. CL-814 moves to its newer
  addendum.
- `adopt_authority.ruled_index`: 515 to 517. It gains CL-814 and R-CL814-2, which is CL-1391's own consequence,
  cured.
- CL-62 at 1345 is not gained by `ruled_rows`, because 1345's segment carries his words in plain quotes, not
  `*"..."*`, and the binding there is unchanged.
