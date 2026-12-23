r"""Record a ruling ONCE, from the ledger, everywhere it must be read (CL-307, addendum 773).

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
Hussain rules through his assistant session. The addendum lands in
`MILESTONE_LEDGER.md` within minutes, with a `RULINGS:` line reading
`one ruled by Hussain <date>, verbatim above (CL-nnn, ...)`. Two readers decide
whether that row still blocks a build:

- the rulings sitting, `adaptive_apex/alerts/rulings.py` `queue`;
- the cluster board, `tools/fold_clusters.py --status`, whose "blocked by" IS
  `queue`.

Both read ONLY the vault register's hand-written Needs-a-ruling cell. That cell
is free text and its reader `ruling_cell` is structural. On 2026-10-16:
- two cells had their `**YES** — ...` lead REPLACED by "RULED ... by Hussain"
  and read UNREADABLE (CL-279, CL-284);
- two were never written and read OWED (CL-143, CL-72).

Four ruled rows read as blockers for about 18 hours, and nothing handed any of
them to a session (fault CL-307; the dated note under addendum 773).

WHAT THIS DOES
===============
One call per ruling (`record`), driven by `tools/record_ruling.py`:

(a) READ THE RECORD. Addendum N is on disk. One of its `RULINGS:` segments
    (split on `;` OUTSIDE parentheses — addendum 724's line holds one inside
    them) reads "ruled|ratified by Hussain" and names each row EXACTLY
    (`CL-27` never matches `CL-279`). Its body quotes him (`*"..."*`). Else
    REFUSED.
(b) WRITE THE CELL FROM IT, in the sitting's convention:
    - the lead `**YES** — <clause>`, recovered from the cell's own `- was:`
      tail or from the newest vault commit whose row still starts `**YES**`;
    - then ` *Dated note <on> (Hussain, via <by>):* RULED (ledger addendum N):
      "<quote>"`. The addendum number goes BEFORE the quote: `ruling_cell`
      returns 200 characters of the clause, and the sitting's own ledger check
      reads the number from that clause.
    A cell already carrying a dated RULED note citing N is left unchanged.
(c) PROVE IT READS. On the candidate bytes, in a throwaway vault copy:
    - `ruling_cell` reads RULED (OWED with `still_open`);
    - `queue` no longer holds the row (still holds it, with `still_open`).
    Else REFUSED, nothing written.
(d) WRITE.
    - The working copy and a HEAD-plus-mine commit, through a private index
      read from HEAD, change ONLY column 7 of the named rows.
    - `register_shape.diagnose` reads SOUND on every version.
    - Every other line is byte-identical.
    - The ref moves by compare-and-swap.
    - Then `queue` is re-read on the real vault.
(e) HAND IT ON, through the F91 assignments ledger (prod-18's; never a second
    one) — see `assign`.

DETERMINISM: the date is threaded in; nothing reads a clock.

CL-313 (2026-10-19, session prod-07; `research/R-CL313-ruling-anchor.md`)
==========================================================================
Two shapes of a recorded ruling reached no row:

(1) A ruling recorded as a DATED NOTE under an older addendum carries no
    RULINGS line. `ruled_segments` read RULINGS lines only, so `ruled_rows`
    (the board's "LEDGER SAYS RULED, CELL DOES NOT") never saw it and the
    writer refused it at step (a). Measured on the live ledger, addenda 500
    on: 42 of the 53 notes that record a ruling by Hussain carry no RULINGS
    line. `note_rulings` reads a note in ONE STRUCTURED SHAPE, fixed before
    its precision was measured (the pre-registration): the italic head span
    says RULED / RATIFIED / CONFIRMED, its SUBJECT names the row, the note
    attributes the word to Hussain and quotes him, and the head is not
    partial. Anything else is not a ruling to this reader — a prose reading
    is an audit line, never a retirement (CL-242's own finding).
(2) A RULINGS line that names a BUILD and no row. `anchors` classes every
    ruled record by what it names — a row, a ruling id OF a row or of a
    cluster, a register row, a sitting item, an unresolvable id, or nothing
    — and `unanchored` lists the last two until a dated note in the item
    form (`ADD-N ANCHORED TO CL-n` / `ROW L73` / `BUILT (addendum M)`) disposes
    of each. The list shrinks only by a written act; `draft_row` composes the
    door draft for a new row and the door refuses it until a session names
    the owner module and the cluster (HC-39d: the door is the only writer).

And a third, found by running the writer against the live register: four
ruled cells carried the RULED note in the working copy and not at vault HEAD,
and `Plan.changed` read the working copy only, so the commit was skipped and
HEAD kept saying OWED. `changed` now reads both.

CL-394 (2026-10-26, session prod-8a; `research/R-CL394-ruled-negation.md`)
===========================================================================
A segment whose OWN words say the verb did not happen was read as a ruling:
`_RULED_BY` matched "None ruled by Hussain" mid-segment (644, 793 — only a
segment that STARTS with "none" was excluded), and a struck `~~... RATIFIED by
Hussain ...~~` span cut by `split_top` at its `;` (799). `verb_negated` reads
the verb's own CLAUSE (ConText's scope: back to the last clause end or
termination word, Harkema et al. 2009), refuses a negation or hypothetical
trigger within six words of it (NegEx's window, Chapman et al. 2001), sets
pseudo-triggers and code spans aside, and `rulings_body` drops struck text
before the split. A segment is ruled when at least one of its verbs is
affirmed. The fix only REMOVES acceptances; on the ledger it removes exactly
644, 793 and 799's struck part, and refuses none of 345 verb hits that is a
real ruling. Its residual, chosen fail-closed: a content negation within six
words and joined by a comma ("does not restart ..., as ruled by Hussain") is
refused — none on the record.

CL-413 (2026-10-28, session prod-e0; `research/R-CL413-partial-scope.md`)
==========================================================================
`is_partial` searched the WHOLE segment, so a partial word in ANOTHER sentence
("None self-resolved.", "R-ECON-2 still owed") refused a ruling that is whole:
10 of 156 ruled segments on the ledger. `whole_reading` scopes the partial word
to its SENTENCE (CoNLL-2010's in-sentence scope) and is the one reader all three
consumers call (`ledger_rules`, `ruled_rows`, `adopt_authority`). A segment with
no partial word reads exactly as before. The refusal had been shielding two
defects, which the scoped reading must not let through: the block's first quote
binding as his word (CL-384's fallback, unruled, so a scoped reading binds only
its OWN quote), and ids from other sentences riding along (R-F21-2..6, CL-342),
so ids come only from ruled, partial-free sentences, an id-less qualifier
sentence refuses (the anaphor guard), and `_CL_ID` no longer reads `CL-15`
inside `R-CL-15`. Residual, fail-closed: a partial word in the ruled sentence
itself (850's "replay owed", 722's ruled content). R-CL413-1, provisional.

CL-638 (2026-11-11, session A8; `research/R-CL638-partly-ruled-row.md`)
=======================================================================
A row recorded `--still-open` under addendum N could never take N's LATER ruling of the open part:
`build_cell` left every cell citing N unchanged, and `ledger_rules` bound N's FIRST ruling (CL-616:
1122's three notes, "recommendation taken", "yes", "a"). `newest_ruling` reads the last whole ruling
of the row in N's block, a candidate only if its own words, his quotes set aside, neither defer nor
stay partial; `plan` passes `closes_open` for that pick alone, and `build_cell` then appends it to a
cited cell that still reads OWED. `ledger_rules` and `ruled_rows` are unchanged.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

OPEN_ITEMS_REL = os.path.join("05-build", "open-items.md")
OPEN_ITEMS_GIT = "05-build/open-items.md"
NEEDS_COL = 7                                   #: the fault log's `Needs a ruling` column
QUOTE_MAX = 200                                 #: `ruling_cell` returns clean(seg, 200)
HISTORY_DEPTH = 300                             #: vault commits walked to recover a lead

_ADDENDUM = re.compile(r"(?ms)^## Addendum (\d+)\b.*?(?=^## Addendum \d+\b|\Z)")
_RULED_BY = re.compile(r"\b(ruled|ratified)\s+by\s+Hussain\b", re.I)
#: CL-1391 (F35, session A2; `research/R-CL1391-ruled-parenthesised-option.md`): an OPTION LETTER between the verb
#: and "by" is the record's own form ("RULED (A) by Hussain", 1345 and 1431; four forms on the ledger, measured).
#: Letters or digits only: "(in part)" stays `_RULED_PART_BY`'s. Read by `option_segments`, never by `_RULED_BY`,
#: whose acceptances CL-394's pin freezes (`tests/test_ruled_negation.py`: the reader only ever REMOVES them)
_RULED_OPTION_BY = re.compile(r"\b(ruled|ratified)\s+\(([A-Za-z]{1,3}|\d{1,3})\)\s+by\s+Hussain\b", re.I)
_NONE_LEAD = re.compile(r"^\s*none\b", re.I)
_QUOTE = re.compile(r'\*"(.+?)"\*', re.S)
#: never inside a ruling id: 622's `R-CL-15` amends a ruling and rules no fault row CL-15 (CL-413)
_CL_ID = re.compile(r"(?<![\w-])CL-(\d+)\b")
#: a segment that rules only PART of a row, or says part is still open, retires nothing
_PARTIAL = re.compile(
    r"self-resolved|\bprovisional\b|until his confirm"
    r"|(?:\b(?:rulings?|still|remains?))\s+(?:\S+\s+){0,2}?open\b|\bowed\b"
    r"|\b(?:link|part|leg)s?\s+\d", re.I)
#: CL-500 (2026-11-03): a ruling that DEFERS part of the decision back to him. Addendum 1006 ruled CL-246
#: "yes" with "the fake and catch bars set by him after reading it", and no partial word matched, so the
#: writer recorded the row RULED whole and the sitting retired a row that still owes him the bars. Measured
#: on the whole ledger 2026-11-03: this form matches one RULINGS segment, 1006's
#: (research/R-CL498-500-ruling-record-gaps.md). It is deliberately NOT a `_PARTIAL` word: that would change
#: what `ruled_rows` retires, which the CL-394 gate's N7 freezes, and a frozen check is never re-pointed in
#: the same act as a build (R3). It acts at the two places a deferral can do harm instead: the WRITER refuses
#: to record such a ruling whole (`plan`), and `rulings.record_gaps` lists a cell recorded whole before
#: CL-703 (2026-11-13): the third form, a question put to him AGAIN at a named occasion. Addendum 1060 ruled
#: CL-221 "yes" with "the futures eligibility question raised again by the assistant once the first strategies
#: are promoted to T2 and Stage 1 is exited"; neither form above matched, the cell was recorded RULED whole and
#: the dispatcher handed the cluster he had stood down. Measured on the whole ledger 2026-11-13 (repo 309cf184):
#: this form matches one RULINGS sentence, 1060's; a looser "waits/held ... until" form matched three more that
#: defer no row's question (836, 843, 1052), so it was not taken (research/R-CL703-deferred-to-occasion.md).
_DEFERRED = re.compile(
    r"\b(?:set|decided|chosen|ruled|fixed|named)\s+by\s+(?:him|hussain)\s+(?:only\s+)?(?:after|once|when|later)\b"
    r"|\b(?:his|hussain's)\s+to\s+(?:set|decide|rule|choose)\s+(?:after|once|when|later)\b"
    r"|\b(?:raised|asked|put|brought|handed|taken\s+up)\s+(?:\w+\s+){0,5}?again\b[^.;]{0,120}?"
    r"\b(?:once|when|after|at|until)\b", re.I)

# ----------------------------------------------- CL-394: a verb its own clause negates
_STRUCK = re.compile(r"~~.*?~~", re.S)
#: NegEx's pre-negation triggers that occur in this estate's prose, and ConText's hypothetical ones
_NEG_TRIGGER = re.compile(
    r"\b(?:none|not|never|nothing|no|neither|nor|nobody|if|unless|until|whether|awaiting|pending|before)\b"
    r"|\b(?:yet\s+)?to\s+be\b|\b(?:would|will|should|could)\s+be\b", re.I)
#: phrases that carry a trigger and do not negate (ConText's pseudo-triggers take precedence)
_NEG_PSEUDO = re.compile(r"\bno\s+longer\b|\bnot\s+only\b|\bnot\s+just\b|\bno\s+doubt\b", re.I)
#: where a clause ends: punctuation, a dash, a quotation, or a termination word (ConText's "but")
_CLAUSE_END = re.compile(r"[.;:!?—–()\"“”]|\s-\s|\b(?:but|however|although|except|whereas)\b", re.I)
_CODE_SPAN = re.compile(r"`[^`]*`")
#: NegEx's scope, in words before the verb (chosen a priori from Chapman et al. 2001; measured below
#: it on the record, research/R-CL394-ruled-negation.md section 4)
NEG_WINDOW_WORDS = 6


def verb_negated(text: str, start: int) -> bool:
    """True when the verb starting at `start` is negated or hypothetical in its OWN clause: a trigger
    within `NEG_WINDOW_WORDS` words before it, after its clause's last end, pseudo-triggers and code
    spans set aside. A negation in the ruled CONTENT, behind a dash, is another clause (CL-394)."""
    pre = text[:start]
    cuts = [m.end() for m in _CLAUSE_END.finditer(pre)]
    clause = pre[cuts[-1]:] if cuts else pre
    clause = _NEG_PSEUDO.sub(" ", _CODE_SPAN.sub(" ID ", clause))
    return bool(_NEG_TRIGGER.search(" ".join(clause.split()[-NEG_WINDOW_WORDS:])))


def affirmed(seg: str) -> bool:
    """At least one ruled-by-Hussain verb in `seg` that its own clause does not negate."""
    return any(not verb_negated(seg, v.start()) for v in _RULED_BY.finditer(seg))


def is_ruled_segment(seg: str) -> bool:
    """The one test both RULINGS-line readers apply (`ruled_segments`, `anchors`)."""
    return bool(_RULED_BY.search(seg)) and not _NONE_LEAD.match(seg) and affirmed(seg)


def rulings_body(line: str) -> str:
    """A RULINGS line's body with struck text removed BEFORE the split: a strike that spans a `;`
    otherwise leaves its first half reading as a ruling (799, CL-394)."""
    body = line.split(":", 1)[1] if ":" in line else ""
    return _STRUCK.sub(" ", body)


class RulingRefused(Exception):
    """Nothing was written; the message says why."""


# ----------------------------------------------------------------- (a) the record
def addendum_block(ledger_text: str, n: int) -> Optional[str]:
    for m in _ADDENDUM.finditer(ledger_text):
        if int(m.group(1)) == int(n):
            return m.group(0)
    return None


def split_top(text: str, sep: str = ";") -> List[str]:
    """Split on `sep` at parenthesis depth 0 only."""
    out, depth, cur = [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


#: CL-971: a segment that rules BY REFERENCE to the segment before it ("CL-59, CL-76 and CL-97's built provisionals
#: RATIFIED on the same words", 1095; "CL-560 RULED by the same words", 1116 — the only two on the ledger, measured)
_BY_REFERENCE = re.compile(r"\b(?:ruled|ratified)\s+(?:on|by|with)\s+the\s+same\s+(?:words?|answer|reply)\b", re.I)


def by_reference(seg: str, prev: str) -> Optional[str]:
    """CL-971 (F35, session A2; `research/R-CL971-by-reference.md`): `seg` made explicit when it rules by reference
    to `prev`, the ruled segment just before it on the same RULINGS line: Hussain's attribution and `prev`'s ONE
    quote are written into it, so every reader binds it as it binds `prev`. None when `seg` is not such a segment,
    its verb is negated, or `prev` carries no quote or more than one (which words are "the same" cannot be read)."""
    m = _BY_REFERENCE.search(seg)
    if not m or verb_negated(seg, m.start()) or not is_ruled_segment(prev):
        return None
    qs = _distinct_quotes(prev)
    if len(qs) != 1:
        return None
    return f'{seg.strip()} [ruled by Hussain by reference to the segment before: *"{qs[0]}"*]'


def ruled_segments(block: str) -> List[str]:
    """The `RULINGS:` segments of one addendum that say Hussain RULED something."""
    segs = []
    for line in block.split("\n"):
        if not line.startswith("RULINGS"):
            continue
        for seg in split_top(rulings_body(line)):
            if is_ruled_segment(seg):
                segs.append(seg.strip())
    return segs


def reference_segments(block: str) -> List[str]:
    """CL-971: the segments that rule BY REFERENCE to the ruled segment before them, made explicit (`by_reference`).
    Kept apart from `ruled_segments`, whose contract CL-394 pins (`tests/test_ruled_negation.py`: the negation
    reader only ever REMOVES acceptances from the older reader); `ledger_rules` and `ruled_rows` read both."""
    segs = []
    for line in block.split("\n"):
        if not line.startswith("RULINGS"):
            continue
        parts = split_top(rulings_body(line))
        for i, seg in enumerate(parts):
            if i and not is_ruled_segment(seg) and (ref := by_reference(seg, parts[i - 1])):
                segs.append(ref)
    return segs


def option_segments(block: str) -> List[str]:
    """CL-1391: the `RULINGS:` segments that rule by an OPTION LETTER ("CL-814's R-CL814-2 RULED (A) by Hussain,
    *"yes"*", 1431), made explicit as "RULED by Hussain (option A)" so every reader binds them as it binds a ruled
    segment. Kept apart from `ruled_segments`, as CL-971's `reference_segments` is, because CL-394's pin freezes
    that reader's acceptances. A negated or hypothetical verb, a "none" lead or an already-ruled segment is not
    one. Measured 2026-12-11: two on the ledger, 1345 (CL-62) and 1431 (R-CL814-2)."""
    segs = []
    for line in block.split("\n"):
        if not line.startswith("RULINGS"):
            continue
        for seg in split_top(rulings_body(line)):
            s = seg.strip()
            if not s or is_ruled_segment(s) or _NONE_LEAD.match(s):
                continue
            hits = [v for v in _RULED_OPTION_BY.finditer(s) if not verb_negated(s, v.start())]
            if hits:
                v = hits[0]
                segs.append(s[:v.start()] + f"{v.group(1)} by Hussain (option {v.group(2)})" + s[v.end():])
    return segs


_RULING_ID = re.compile(r"\bR-CL(\d+)-\d+\b")


def names_row(seg: str, row: str, *, ruling_ids: bool = False) -> bool:
    """`CL-279` exactly; with `ruling_ids`, also a ruling id OF the row (`R-CL48-1`),
    which rules a PART of it and so never retires it (only a still-open write takes it)."""
    want = row.upper().replace("CL-", "")
    if any(m.group(1) == want for m in _CL_ID.finditer(seg)):
        return True
    return ruling_ids and any(m.group(1) == want for m in _RULING_ID.finditer(seg))


def is_partial(seg: str) -> bool:
    """Whether the segment carries a partial word ANYWHERE. Readers ask `whole_reading`, which scopes it (CL-413)."""
    return bool(_PARTIAL.search(seg))


# ----------------------------------------------- CL-413: the scope of a partial word is its sentence
#: a sentence ends at . ! ? followed by whitespace and a capital, an emphasis, a bracket or a code span (or at the
#: end); "e.g. the", "0.25", "v1.7" and "§51" do not end one (`sentences` also skips parentheses, code and quotes)
_SENT_END = re.compile(r"[.!?](?=\s+[A-Z*(`\[]|\s*$)")
#: the closing formula that says nothing is partial ("None self-resolved."), the one id-less partial sentence that
#: qualifies nothing; anything else id-less with a partial word qualifies the ruling before it (the anaphor guard)
_NOTHING_PARTIAL = re.compile(
    r"^\s*(?:none|nothing)\s+(?:(?:was|were|is|are)\s+)?(?:self-resolved|provisional|owed)\s*[.!]?\s*$", re.I)
_ANY_ID = re.compile(r"(?<![\w-])CL-\d+\b|\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")
_PLAIN_OWN_QUOTE = re.compile(r'(?<!\*)"([^"\n]{1,200})"(?!\*)')


def sentences(seg: str) -> List[str]:
    """`seg` split at its sentence ends, never inside parentheses, a code span or a quotation."""
    out, cur, depth, code, quote = [], [], 0, False, False
    for i, ch in enumerate(seg):
        cur.append(ch)
        if ch == "`":
            code = not code
        elif code:
            continue
        elif ch in "\"“”":
            quote = not quote
        elif quote:
            continue
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch in ".!?" and depth == 0 and _SENT_END.match(seg, i):
            out.append("".join(cur)); cur = []
    out.append("".join(cur))
    return [s for s in out if s.strip()]


def own_quote(text: str) -> Optional[str]:
    """The ruled sentences' OWN quote of his words: `*"..."*`, else a plain `"..."`. Never the block's (CL-384's)."""
    m = _QUOTE.search(text) or _PLAIN_OWN_QUOTE.search(text)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else None


@dataclass
class WholeReading:
    """What a ruled RULINGS segment rules WHOLE: the text its ids are read from, and the quote that binds."""
    text: str
    quote: Optional[str]
    quote_refused: str = ""
    scoped: bool = False        #: True when sentence scope admitted it (CL-413); False is the unchanged path


#: his quotations, emphasised or plain: set aside before a partial word is looked for (CL-1422)
_HIS_QUOTES = re.compile(r'\*"[^\n]*?"\*|"[^"\n]{1,200}"')


def own_words(text: str) -> str:
    """CL-1422 (F35, session A2): `text` with HIS quotations set aside. A partial word inside his words (1591's
    *"provisional accepted"*) is his, never the record's partial claim: the rule `_BODY_OPEN` already states for
    dated notes (CL-313). Measured 2026-12-11: of 13 ruled segments `whole_reading` refused, this changes 1591's
    alone. Known limit: his quote saying a part stays open reads whole; the record states the part in its own words."""
    return _HIS_QUOTES.sub(" ", text)


def whole_reading(seg: str, block: str) -> Optional[WholeReading]:
    """CL-413 (2026-10-28, session prod-e0; `research/R-CL413-partial-scope.md`).

    A segment with no partial word reads as it always did: the whole segment, `segment_quote`'s quote. One WITH a
    partial word was refused whole; now its partial word is scoped to its SENTENCE (the CoNLL-2010 hedge-scope
    convention). It is admitted for the ids of its ruled, partial-free sentences only, and:
    - an id any partial sentence names is never read from it (619's CL-115, 820's CL-342);
    - an id-less partial sentence other than "None self-resolved." qualifies the ruling before it and refuses the
      segment (the anaphor guard, Vincze 2013: a qualifier need not name what it qualifies);
    - it binds only the ruled sentences' OWN quote, never the block's first: that fallback is CL-384's, unruled,
      and a citation without its own quote ("verbatim there", 776) would shadow the quoted ruling it cites.
    Fail-closed residual: a partial word in the ruled sentence itself refuses it, even where it qualifies the work
    ("replay owed", 850) or is the ruled content (722)."""
    if not is_partial(own_words(seg)):
        q, why = segment_quote(seg, block)
        return WholeReading(seg, q, why)
    units = sentences(seg)
    partial_units = [u for u in units if _PARTIAL.search(own_words(u))]
    for u in partial_units:
        if not _ANY_ID.search(u) and not _NOTHING_PARTIAL.match(u):
            return None
    whole = [u for u in units if u not in partial_units and is_ruled_segment(u)]
    if not whole:
        return None
    text = " ".join(u.strip() for u in whole)
    named = bool(_ANY_ID.search(text))
    for pid in {m.group(0) for u in partial_units for m in _ANY_ID.finditer(u)}:
        text = re.sub(rf"(?<![\w-]){re.escape(pid)}\b", "ID", text)
    if named and not _ANY_ID.search(text):
        return None             # every id it rules is qualified elsewhere: it rules nothing whole (never ADD-N)
    q = own_quote(text)
    if not q:
        return None
    return WholeReading(text, q, "", scoped=True)


def verbatim_quote(block: str) -> Optional[str]:
    m = _QUOTE.search(block)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else None


def segment_quote(seg: str, block: str) -> Tuple[Optional[str], str]:
    """(quote, why refused) for ONE ruled segment — CL-382 (F35, ruled in ledger addendum 870).

    A segment carrying its own *"..."* binds THAT quote. One without falls back to the
    block's first quote, as before, unless the block's ruled segments carry two or more
    distinct quotes: then which one is the row's cannot be read, and it is REFUSED, never
    guessed. Measured 2026-10-23 on the ledger: 6 of 49 whole-row pairs bound another
    ruling's quote by position (863, 864, 851 among them), and none of the 25 quote-less
    segments sat among two distinct quotes, so the refusal changes no past reading."""
    own = _QUOTE.search(seg)
    if own:
        return re.sub(r"\s+", " ", own.group(1)).strip(), ""
    distinct = {re.sub(r"\s+", " ", q).strip() for s in ruled_segments(block) for q in _QUOTE.findall(s)}
    if len(distinct) >= 2:
        return None, (f"the segment carries no quote of its own and the ruled segments carry "
                      f"{len(distinct)} distinct quotes: which is this row's cannot be read")
    return verbatim_quote(block), ""


# ------------------------------------ CL-1066: a many-ruling segment pairs each row with ITS OWN clause's quote
#: a PART of a row ruled in its own sentence ("CL-616 RULED in part by Hussain, *"..."*"): read only where a
#: part is asked for (`--still-open`), never by `ruled_segments`, whose reading the CL-394 gate freezes
_RULED_PART_BY = re.compile(r"\b(ruled|ratified)\s+(?:in\s+part\s+)?by\s+Hussain\b", re.I)


def _distinct_quotes(text: str) -> List[str]:
    return list(dict.fromkeys(re.sub(r"\s+", " ", q).strip() for q in _QUOTE.findall(text)))


def row_clause(seg: str, row: str, *, ruling_ids: bool = False) -> Optional[Tuple[str, Optional[str], str]]:
    """CL-1066 (F35, session A2; `research/R-CL1066-clause-quote-pairing.md`): (clause, quote, why refused) for
    `row` in a RULINGS segment that carries TWO OR MORE distinct quotes of his; None for any other segment,
    which reads exactly as before (`segment_quote`, `whole_reading`).

    Addendum 1609's line rules ten rows in ten sentences, each with his own words, and no `;` between them, so
    the whole line was one segment and every row bound its FIRST quote (CL-695 read "yes" for "dont adopt it,
    so your recommendation basically"). A row now binds the quote of the ONE ruled sentence that names it
    (Hussain's verb in that sentence, `sentences` never splitting inside a quotation or parentheses). It is
    REFUSED, never guessed, when no ruled sentence names it, when two do, or when its sentence carries no
    quote or two distinct ones (1609's "CL-748 and CL-781 ... *"yes"* and *"recommendation taken"*": which
    quote is which row's is a reading of order, not of the record). With `ruling_ids` (a part is asked for)
    a sentence ruled "in part by Hussain" names its row too."""
    if len(_distinct_quotes(seg)) < 2:
        return None
    verb = _RULED_PART_BY if ruling_ids else _RULED_BY
    hits = [s.strip() for s in sentences(seg)
            if verb.search(s) and not _NONE_LEAD.match(s)
            and any(not verb_negated(s, v.start()) for v in verb.finditer(s))
            and names_row(s, row, ruling_ids=ruling_ids)]
    if len(hits) != 1:
        return ("", None, (f"the segment carries {len(_distinct_quotes(seg))} distinct quotes and "
                           f"{'no' if not hits else len(hits)} ruled sentence(s) of it name {row.upper()}: "
                           "which quote is this row's cannot be read (CL-1066)"))
    qs = _distinct_quotes(hits[0])
    if len(qs) == 1:
        return hits[0], qs[0], ""
    return hits[0], None, (f"the ruled sentence naming {row.upper()} carries "
                           f"{'no quote' if not qs else f'{len(qs)} distinct quotes'}: "
                           "which is this row's cannot be read (CL-1066)")


@dataclass
class LedgerRuling:
    addendum: int
    row: str
    segment: str
    quote: str
    date: str = ""              #: the ruling's own date (a note's, never the block's)
    source: str = "RULINGS"     #: RULINGS | NOTE
    quote_refused: str = ""     #: why no quote could be bound to this row (CL-382); `quote` is then ""
    clause: str = ""            #: CL-1066: the row's OWN ruled sentence, where its segment rules several


# ------------------------------------------------- (a') a dated note that records a ruling (CL-313)
_NOTE_START = re.compile(r"^\*Dated (?:note|correction|addition)\b", re.M)
#: the italic head span: `*Dated note ...*`, bold (`**x**`) allowed inside, a hard line-wrap allowed
#: (the ledger wraps at ~110 columns: five of 665's heads wrap — measured), closed by a single `*`
_NOTE_HEAD = re.compile(r"^\*((?:Dated (?:note|correction|addition))\b(?:[^*\n]|\n(?!\n)|\*\*[^*\n]*\*\*)*?)\*(?!\*)")
_NOTE_RULED = re.compile(r"\b(?:RULED|RATIFIED|CONFIRMED)\b")
_NOTE_ATTRIB = re.compile(r"\bby Hussain\b|\(Hussain\b|Hussain,\s*(?:verbatim|in session)|(?i:his answer,? verbatim)"
                          r"|Hussain's (?:word|answer|ruling)|Hussain(?:'s)? verbatim")
_NOTE_STILL_HIS = re.compile(r"remains? Hussain's|remains? his\b|still his\b|still OWED|his to rule", re.I)
#: `provisional` marks a PART only as the ruling's own qualifier — `(RULED, provisional)`; a note that
#: LIFTS a provisional flag (665's CL-30) rules the row whole (measured on the labelled set)
_NOTE_PARTIAL = re.compile(r"sub-rulings?\s+\d|decisions?\s+\d|\((?:i{1,3}|iv|v)\)|question\s+\d|\bpart\b"
                           r"|still\s+OWED|RULED,\s*provisional|provisional\s*\)|with an? \S+ condition|\bnarrowed\b", re.I)
_NOTE_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_PLAIN_QUOTE = re.compile(r'"([^"\n]{2,})"')
_NOTE_SUBJECT_SPLIT = re.compile(r":\s|\s[—–]\s|\s-\s")


def _note_subject(head: str) -> str:
    """The text after the head's first `: ` or ` — `: what the note is ABOUT. A `(CL-196)`
    context before the dash names the fold the note belongs to, never the row it rules."""
    m = _NOTE_SUBJECT_SPLIT.search(head)
    return head[m.end():] if m else ""


def note_rulings(block: str, addendum: int) -> List[LedgerRuling]:
    """The dated notes of one addendum block that record a ruling of a row WHOLE, in the one
    structured shape the pre-registration fixed (module docstring). A note that fails a
    clause is NOT a ruling here; `note_ruling_misses` says which clause, for the audit."""
    out: List[LedgerRuling] = []
    for seg, head, k in _notes(block):
        rec = _note_record(seg, head, addendum, k)
        if rec is not None:
            out.append(rec)
    return out


def _notes(block: str) -> List[Tuple[str, str, int]]:
    """(note text, head span, ordinal) for every dated note in a block."""
    starts = [m.start() for m in _NOTE_START.finditer(block)]
    out = []
    for k, s in enumerate(starts, start=1):
        e = starts[k] if k < len(starts) else len(block)
        seg = block[s:e]
        h = _NOTE_HEAD.match(seg)
        out.append((seg, h.group(1) if h else "", k))
    return out


def note_clause_failed(seg: str, head: str) -> str:
    """'' when the note is a structured ruling; else the FIRST clause it fails, by name."""
    if not head:
        return "no italic head span"
    if not _NOTE_RULED.search(head):
        return "head does not say RULED / RATIFIED / CONFIRMED"
    if all(verb_negated(head, m.start()) for m in _NOTE_RULED.finditer(head)):
        return "head negates the ruled word"                     # CL-394: "R-X is NOT RULED"
    if _NOTE_STILL_HIS.search(head):
        return "head says the ruling remains his"
    if not _NOTE_ATTRIB.search(seg):
        return "not attributed to Hussain"
    if not (_QUOTE.search(seg) or _PLAIN_QUOTE.search(seg)):
        return "no verbatim quote"
    return ""


#: CL-1066: "R-CL616-7 only ...; R-CL616-4, R-CL616-5 and R-CL616-6 stay open" in a one-row note's body rules a
#: PART of the row, though its head names the row whole (1609's third note, measured)
_BODY_PARTIAL = re.compile(r"\b(?:question|sub-ruling|decision)\s+\d+\s+of\b", re.I)
#: read in the record's OWN words only: his quoted words saying "the rest is still open" are his, never the
#: record's partial claim (CL-313, pinned by CL-638's `test_break_his_quoted_words_...`)
_BODY_OPEN = re.compile(r"\b(?:stays?|remains?|still)\s+(?:\S+\s+){0,2}?open\b|\bin\s+part\b", re.I)
_ITEM_SUBJECT = re.compile(r"^\W*(ADD-\d+(?:\.[\w]+)*|RT-\d+)\b")


def _ruled_clauses(subject: str) -> str:
    """The clauses of a head's subject that carry the ruled word. `R-F66b-1..5 RATIFIED; CL-262
    found, logged and FIXED` names CL-262 in a clause that rules nothing (707, measured)."""
    return " ; ".join(c for c in re.split(r";", subject) if _NOTE_RULED.search(c))


def _note_record(seg: str, head: str, addendum: int, k: int) -> Optional[LedgerRuling]:
    if note_clause_failed(seg, head):
        return None
    subject = _note_subject(head)
    # `ADD-572 RULED: CL-02 at line ...` rules the sitting ITEM and cites rows as evidence; a row
    # is ruled by a note only when the row IS the subject (676 and 678, measured)
    item = _ITEM_SUBJECT.match(subject)
    ids = [] if item else [f"CL-{m.group(1)}" for m in _CL_ID.finditer(_ruled_clauses(subject))]
    ids = list(dict.fromkeys(ids))
    q = _QUOTE.search(seg)
    quote = re.sub(r"\s+", " ", (q.group(1) if q else _PLAIN_QUOTE.search(seg).group(1))).strip()
    d = _NOTE_DATE.search(head)
    rec = LedgerRuling(int(addendum), ids[0] if ids else "", head.strip(), quote,
                       date=d.group(1) if d else "", source=f"NOTE{k}")
    body = seg[len(head) + 2:][:300] if head and seg.startswith("*" + head) else seg[:300]
    own = _PLAIN_QUOTE.sub(" ", _QUOTE.sub(" ", body))                          # CL-1066: his words set aside
    rec.partial = bool(_NOTE_PARTIAL.search(head) or _BODY_PARTIAL.search(body)   # type: ignore[attr-defined]
                       or _BODY_OPEN.search(own))
    rec.ids = ids                                           # type: ignore[attr-defined]
    rec.item = item.group(1) if item else ""                # type: ignore[attr-defined]
    return rec


def note_ruling_misses(block: str, addendum: int) -> List[dict]:
    """Every dated note that mentions RULED / RATIFIED / CONFIRMED and Hussain somewhere but is
    NOT a structured ruling: the clause it fails. An audit line for a session (CL-242's
    rule: prose is routed by a person, never retired by a reader)."""
    out = []
    for seg, head, k in _notes(block):
        if not (_NOTE_RULED.search(seg) and "Hussain" in seg):
            continue
        why = note_clause_failed(seg, head)
        if why:
            out.append({"addendum": int(addendum), "note": k, "clause": why, "head": clean_head(head or seg, 120)})
    return out


def clean_head(text: str, n: int) -> str:
    t = re.sub(r"\s+", " ", re.sub(r"[*`]+", "", text)).strip()
    return t if len(t) <= n else t[: n - 1] + "…"


def fell_back(seg: str, quote: Optional[str], scoped: bool = False) -> bool:
    """CL-384 (F111; the reader change APPROVED by Hussain, "yes", dated note under ledger
    addendum 1007, built by session prod-07): True when a RULINGS reading's quote is the
    BLOCK's first quote and not the segment's own — `segment_quote`'s fallback. A sentence-scoped
    reading (CL-413) binds only its own quote, so it never falls back."""
    return bool(quote) and not scoped and not _QUOTE.search(seg)


def _same_addendum_note(block: str, n: int, row: str, allow_partial: bool) -> Optional[LedgerRuling]:
    """CL-384: the first structured dated note of THIS addendum that rules `row` (whole, unless
    `allow_partial`). It wins over a RULINGS reading that fell back; never over one with its own
    quote, and never where no note rules the row."""
    for rec in note_rulings(block, n):
        if row.upper() in rec.ids and (allow_partial or not rec.partial):      # type: ignore[attr-defined]
            return LedgerRuling(n, row.upper(), rec.segment, rec.quote, date=rec.date, source=rec.source)
    return None


def ledger_rules(ledger_text: str, row: str, *, addendum: Optional[int] = None,
                 allow_partial: bool = False) -> List[LedgerRuling]:
    """Every addendum whose RULINGS line — or whose structured dated note (CL-313) — rules
    `row` WHOLE, with a verbatim quote. A RULINGS reading whose quote fell back to the block's
    first is replaced by a same-addendum note ruling the row, where one exists (CL-384)."""
    out = []
    for m in _ADDENDUM.finditer(ledger_text):
        n = int(m.group(1))
        if addendum is not None and n != int(addendum):
            continue
        block = m.group(0)
        q = verbatim_quote(block)
        hit = None
        fallback = False
        if q:
            for seg in ruled_segments(block) + reference_segments(block) + option_segments(block):  # CL-971, CL-1391
                if allow_partial:
                    if names_row(seg, row, ruling_ids=True):
                        rc = row_clause(seg, row, ruling_ids=True)        # CL-1066: the row's own clause
                        sq, why = (rc[1], rc[2]) if rc else segment_quote(seg, block)   # CL-382
                        hit = LedgerRuling(n, row.upper(), seg, sq or "", date=_segment_date(seg),
                                           quote_refused=why, clause=rc[0] if rc else "")
                        fallback = fell_back(seg, sq)
                        break
                    continue
                wr = whole_reading(seg, block)                # CL-413: partial scoped to its sentence
                if wr is not None and names_row(wr.text, row):
                    rc = row_clause(wr.text, row)                         # CL-1066: the row's own clause
                    sq, why = (rc[1], rc[2]) if rc else (wr.quote, wr.quote_refused)
                    hit = LedgerRuling(n, row.upper(), seg, sq or "", date=_segment_date(seg),
                                       quote_refused=why, clause=rc[0] if rc else "")
                    fallback = fell_back(seg, sq, wr.scoped or rc is not None)
                    break
        if hit is not None and (fallback or not hit.quote):
            # CL-384: a note of THIS addendum ruling the row wins over a RULINGS reading that fell back to the
            # block's first quote; CL-1066: and over one that could bind no quote of its own to the row
            hit = _same_addendum_note(block, n, row, allow_partial) or hit
        if hit is None:
            for rec in note_rulings(block, n):
                if row.upper() in rec.ids and (allow_partial or not rec.partial):      # type: ignore[attr-defined]
                    hit = LedgerRuling(n, row.upper(), rec.segment, rec.quote, date=rec.date, source=rec.source)
                    break
        if hit is not None:
            out.append(hit)
    return out


def newest_ruling(block: str, n: int, row: str) -> Optional[LedgerRuling]:
    """CL-638 (F35, session A8; `research/R-CL638-partly-ruled-row.md`): the NEWEST record in addendum
    `n`'s block that rules `row` WHOLE, by position in the block. `ledger_rules` binds the FIRST, which
    is right for the reading the CL-382 / CL-394 / CL-413 gates freeze and wrong for one question only:
    whether a later note under the same addendum has ruled the part a `--still-open` write left open.
    The candidates are `ledger_rules`' own binding (a RULINGS segment, with CL-384's note precedence)
    and every structured note that rules the row and is not partial; the one placed last wins. The
    ledger is appended under one lock (`tools/fold_pending/append_addendum.py`), so block order is a
    total order of when each was recorded: the last-writer register of Shapiro et al. (2011), on a
    timestamp that cannot tie. A partial note is never a candidate.

    A candidate must also CLOSE in its own words: its whole text, with his quoted words set aside
    (CL-313: a quotation is his, never the record's claim), carries no deferral (`_DEFERRED`, CL-500)
    and no partial or still-open word (`_PARTIAL`). Found by this fold's break test on the real 1122:
    without its last note, the newest was "RULED, amended", whose body says "the bar itself is set by
    Hussain when prod-3d brings the result", and the note reader (head and 300 body characters) reads
    it whole. Excluding it leaves the row OWED and on his queue, which is the fail-closed direction."""
    starts = [m.start() for m in _NOTE_START.finditer(block)]

    def note_text(k: int) -> str:
        return block[starts[k - 1]: starts[k] if k < len(starts) else len(block)]

    def closes(text: str) -> bool:
        own = _QUOTE.sub(" ", text)
        return not (_DEFERRED.search(own) or _PARTIAL.search(own))

    first = ledger_rules(block, row, addendum=n)
    cands: List[Tuple[int, LedgerRuling]] = []
    if first and first[0].quote and not first[0].quote_refused:
        h = first[0]
        k = int(h.source[4:]) if h.source.startswith("NOTE") and h.source[4:].isdigit() else 0
        if h.source == "RULINGS":
            # CL-1066: a row paired with its own sentence closes or stays open in THAT sentence's words
            pos, text = block.find(h.segment), h.clause or h.segment
        else:
            pos, text = (starts[k - 1], note_text(k)) if 0 < k <= len(starts) else (-1, h.segment)
        if closes(text):
            cands.append((pos, h))
    for rec in note_rulings(block, n):
        if rec.partial or row.upper() not in rec.ids or not rec.quote:          # type: ignore[attr-defined]
            continue
        k = int(rec.source[4:])
        if not closes(note_text(k)):
            continue
        cands.append((starts[k - 1], LedgerRuling(n, row.upper(), rec.segment, rec.quote, date=rec.date,
                                                  source=rec.source)))
    if not cands:
        return None
    return max(cands, key=lambda c: c[0])[1]


def newest_part(block: str, n: int, row: str) -> Optional[LedgerRuling]:
    """CL-968 (F35, session A2; `research/R-CL945-note-citation.md`): the NEWEST record in addendum `n`'s block
    that rules `row` or a PART of it, with a quote, by position (the CL-638 total order). `ledger_rules` with
    `allow_partial` binds the FIRST, so a second part ruled in a later note under the same N (1422's two
    notes for CL-910, R-CL99-3 then R-CL99-1) was never written. Read only for a `--still-open` write."""
    starts = [m.start() for m in _NOTE_START.finditer(block)]
    cands: List[Tuple[int, LedgerRuling]] = []
    first = ledger_rules(block, row, addendum=n, allow_partial=True)
    if first and first[0].quote and not first[0].quote_refused:
        h = first[0]
        k = int(h.source[4:]) if h.source.startswith("NOTE") and h.source[4:].isdigit() else 0
        cands.append((starts[k - 1] if 0 < k <= len(starts) else block.find(h.segment), h))
    notes = _notes(block)
    for rec in note_rulings(block, n):
        if row.upper() in rec.ids and rec.quote:                                 # type: ignore[attr-defined]
            k = int(rec.source[4:])
            seg, head, _k = notes[k - 1]
            # only his words as the record MARKS them: an italic *"..."* or a quote in the note's own head. The
            # note reader's fallback (the first plain "..." anywhere) took prose on 7 of the 16 pairs where this
            # differs from the first binding ("didnt get it" at 1182, "pending CL-403" at 1162), measured
            if not (_QUOTE.search(seg) or _PLAIN_QUOTE.search(head)):
                continue
            cands.append((starts[k - 1], LedgerRuling(n, row.upper(), rec.segment, rec.quote, date=rec.date,
                                                      source=rec.source)))
    return max(cands, key=lambda c: c[0])[1] if cands else None


def _segment_date(seg: str) -> str:
    m = re.search(r"\b(?:ruled|ratified)\s+by\s+Hussain\s+(?:in session\s+)?(\d{4}-\d{2}-\d{2})", seg, re.I)
    return m.group(1) if m else ""


def ruled_rows(ledger_text: str) -> Dict[str, LedgerRuling]:
    """Row id -> the NEWEST addendum ruling it whole, by a RULINGS line or a structured dated
    note (CL-313). One pass, for the sitting. Within one addendum, a binding whose quote fell back
    to the block's first is replaced by that addendum's own note ruling the row (CL-384)."""
    out: Dict[str, LedgerRuling] = {}
    for m in _ADDENDUM.finditer(ledger_text):
        n, block = int(m.group(1)), m.group(0)
        fell = set()                                  #: rows THIS addendum bound by the fallback (CL-384)
        segs = ruled_segments(block) + reference_segments(block) + option_segments(block)  # CL-971, CL-1391
        q = verbatim_quote(block) if segs else None
        if q:
            for seg in segs:
                wr = whole_reading(seg, block)                # CL-413: partial scoped to its sentence
                if wr is None:
                    continue
                many = len(_distinct_quotes(wr.text)) >= 2    # CL-1066: each row binds its own clause
                if not wr.quote and not many:
                    continue                                  # CL-382: a refused quote retires nothing
                for cid in _CL_ID.finditer(wr.text):
                    rid = f"CL-{cid.group(1)}"
                    rc = row_clause(wr.text, rid) if many else None
                    sq = rc[1] if rc else wr.quote
                    if not sq:
                        continue                              # CL-1066: a row no own quote binds retires nothing
                    if rid not in out or out[rid].addendum < n:
                        out[rid] = LedgerRuling(n, rid, seg, sq, date=_segment_date(seg),
                                                clause=rc[0] if rc else "")
                        if fell_back(seg, sq, wr.scoped or rc is not None):
                            fell.add(rid)
        for rec in note_rulings(block, n):
            if rec.partial:                                                      # type: ignore[attr-defined]
                continue
            for rid in rec.ids:                                                  # type: ignore[attr-defined]
                if rid not in out or out[rid].addendum < n or rid in fell:
                    fell.discard(rid)
                    out[rid] = LedgerRuling(n, rid, rec.segment, rec.quote, date=rec.date, source=rec.source)
    return out


# ------------------------------------------- (e2) the record gaps the CL-307 list cannot see (CL-498, CL-500)
#: CL-498 (2026-11-03): a RULINGS sentence saying a row's question STANDS as ruled, or was ruled on an earlier
#: date. Such a ruling was given before the sitting existed and carries no fresh verbatim quote, so
#: `ruled_rows` (which binds only from a quote, CL-382) never binds it, and a stale `**YES**` cell is asked
#: again: CL-62, ruled 2026-08-14 by R-TB-3 and R-TB-4 (addenda 588 and 768). REPORT-ONLY: it retires nothing,
#: because a sentence without his words is not a ruling the sitting may act on. It names the two owners
_STANDING = re.compile(
    r"\b(?:stands?|remains?)\s+(?:as\s+)?ruled\b|\balready\s+ruled\b|\bwas\s+ruled\s+(?:on\s+)?\d{4}-\d\d-\d\d", re.I)


def _rulings_sentences(ledger_text: str):
    """(addendum, sentence) for every sentence of every RULINGS line, struck text removed."""
    for m in _ADDENDUM.finditer(ledger_text):
        n, block = int(m.group(1)), m.group(0)
        for line in block.split("\n"):
            if not line.startswith("RULINGS"):
                continue
            for seg in split_top(rulings_body(line)):
                for sent in sentences(seg):
                    yield n, sent.strip()


def _named_by(pattern: "re.Pattern", ledger_text: str) -> Dict[str, Tuple[int, str]]:
    """Row id -> (the NEWEST addendum, its sentence) for every sentence naming the row in which `pattern`
    matches and its own clause does not negate it."""
    out: Dict[str, Tuple[int, str]] = {}
    for n, sent in _rulings_sentences(ledger_text):
        if not any(not verb_negated(sent, p.start()) for p in pattern.finditer(sent)):
            continue
        for cid in _CL_ID.finditer(sent):
            rid = f"CL-{cid.group(1)}"
            if rid not in out or out[rid][0] < n:
                out[rid] = (n, sent)
    return out


def standing_rulings(ledger_text: str) -> Dict[str, Tuple[int, str]]:
    """CL-498: rows a RULINGS sentence says STAND as ruled (no fresh quote; report-only)."""
    return _named_by(_STANDING, ledger_text)


def deferred_rulings(ledger_text: str) -> Dict[str, Tuple[int, str]]:
    """CL-500: rows a RULINGS sentence rules while deferring part of the decision back to him."""
    return _named_by(_DEFERRED, ledger_text)


# ------------------------------------------------------------ (f) where does a ruling LAND (CL-313)
ANCHOR_ROW, ANCHOR_RULING_ROW, ANCHOR_RULING_CLUSTER, ANCHOR_REGISTER, ANCHOR_ITEM, ANCHOR_UNRESOLVED, ANCHOR_UNANCHORED = (
    "ROW", "RULING_ID_ROW", "RULING_ID_CLUSTER", "REGISTER", "ITEM", "UNRESOLVED", "UNANCHORED")
ANCHORS_FROM = 500            #: addenda before this are history, as the sitting reads them (rulings.LEDGER_FROM)
_R_CL = re.compile(r"\bR-CL-?(\d+)-\d+\b")
_R_F = re.compile(r"\bR-F(\d+)[a-z]?-\d+\b")
_R_OTHER = re.compile(r"\bR-[A-Z]{2,}\d*[a-z]?-\d+\b|\bR-\d+\b")
_REGISTER_ID = re.compile(r"\b([A-Z]\d{2}[a-z]?)\b|(#\d+)\b")
_ITEM_ID = re.compile(r"\b(ADD-\d+(?:\.[\w]+)*|RT-\d+)\b")
#: the disposition a session writes, on a dated-note line, in the item form the sitting reads; one
#: line may anchor several ids (665's six topic notes in one note — the first form, which asked for
#: the word "note" within 200 characters of EACH id, read only the first of them, 2026-10-19)
_ANCHOR_LINE = re.compile(r"\bDated (?:note|correction|addition)\b", re.I)
_ANCHOR_DISPOSED = re.compile(
    r"\bADD-(\d+)(\.(?:r|note)\d+)?\s+(?:ANCHORED TO|CARRIED BY|BUILT AS|BUILT|ROW)\b"
    r"[^\n]{0,40}?((?:CL-\d+|[A-Z]\d{2}[a-z]?|#\d+|addendum \d+|[\w./-]+\.(?:md|py|yaml))(?:[^\n]{0,20}?(?:CL-\d+|[A-Z]\d{2}[a-z]?))*)")


@dataclass
class Anchor:
    id: str                 #: ADD-N, ADD-N.rK (the K-th RULINGS paragraph) or ADD-N.noteK
    addendum: int
    source: str             #: RULINGS | NOTEk
    text: str
    klass: str
    targets: List[str] = field(default_factory=list)
    disposed: str = ""      #: the owner a dated note named, or ""


def _cluster_numbers() -> Dict[int, str]:
    try:
        fc = _fold_clusters_module()
    except Exception:
        return {}
    out: Dict[int, str] = {}
    for c in fc.CLUSTERS:
        m = re.match(r"F(\d+)", c.key)
        if m:
            out.setdefault(int(m.group(1)), c.key)
    return out


def classify_anchor(text: str, cluster_numbers: Optional[Dict[int, str]] = None) -> Tuple[str, List[str]]:
    """(class, targets) for one ruled record's OWNER text — the RULINGS segment, or a note's head."""
    cn = cluster_numbers if cluster_numbers is not None else _cluster_numbers()
    rows = [f"CL-{m.group(1)}" for m in _CL_ID.finditer(text)]
    if rows:
        return ANCHOR_ROW, sorted(set(rows), key=lambda r: int(r[3:]))
    rr = [f"CL-{m.group(1)}" for m in _R_CL.finditer(text)]
    if rr:
        return ANCHOR_RULING_ROW, sorted(set(rr), key=lambda r: int(r[3:]))
    fm = [int(x) for x in _R_F.findall(text)]
    if fm and all(x in cn for x in fm):
        return ANCHOR_RULING_CLUSTER, sorted({cn[x] for x in fm})
    items = [m.group(1) for m in _ITEM_ID.finditer(text)]
    if items:
        return ANCHOR_ITEM, sorted(set(items))
    reg = [a or b for a, b in _REGISTER_ID.findall(text)]
    if reg:
        return ANCHOR_REGISTER, sorted(set(reg))
    if fm or _R_OTHER.search(text):
        return ANCHOR_UNRESOLVED, sorted(set(_R_OTHER.findall(text)) | {f"R-F{x}" for x in fm})
    return ANCHOR_UNANCHORED, []


def anchor_dispositions(ledger_text: str) -> Dict[str, str]:
    """`ADD-N[.part]` -> the owner a dated note named for it (`ANCHORED TO CL-n`, `ROW L73`,
    `BUILT (addendum M)`). Per line, so a note under another addendum never disposes of this one
    unless it NAMES this id."""
    out: Dict[str, str] = {}
    for line in ledger_text.split("\n"):
        if "ADD-" not in line or not _ANCHOR_LINE.search(line):
            continue
        for m in _ANCHOR_DISPOSED.finditer(line):
            out[f"ADD-{m.group(1)}{m.group(2) or ''}"] = m.group(3).strip()
    return out


def anchors(ledger_text: str, *, cluster_numbers: Optional[Dict[int, str]] = None,
            since: int = ANCHORS_FROM) -> List[Anchor]:
    """Every ruled record from `since` on, classed by what it names. REPORT-ONLY: nothing here
    retires a queue item; a blocker clears only through the writer (the act-2 refutation,
    honoured from the start)."""
    cn = cluster_numbers if cluster_numbers is not None else _cluster_numbers()
    disp = anchor_dispositions(ledger_text)
    out: List[Anchor] = []
    for m in _ADDENDUM.finditer(ledger_text):
        n, block = int(m.group(1)), m.group(0)
        if n < since:
            continue
        k = 0
        for line in block.split("\n"):
            if not line.startswith("RULINGS"):
                continue
            k += 1
            for seg in split_top(rulings_body(line)):
                if is_ruled_segment(seg):
                    aid = f"ADD-{n}" if k == 1 else f"ADD-{n}.r{k}"
                    klass, targets = classify_anchor(seg, cn)
                    out.append(Anchor(aid, n, "RULINGS" if k == 1 else f"RULINGS{k}", seg.strip(), klass, targets,
                                      disp.get(aid, "")))
        for rec in note_rulings(block, n):
            aid = f"ADD-{n}.{rec.source.lower()}"
            klass, targets = classify_anchor(_note_subject(rec.segment) or rec.segment, cn)
            out.append(Anchor(aid, n, rec.source, rec.segment, klass, targets, disp.get(aid, "")))
    return out


def unanchored(ledger_text: str, *, cluster_numbers: Optional[Dict[int, str]] = None,
               since: int = ANCHORS_FROM) -> List[Anchor]:
    """The rulings on the record that NAME NO OWNER and that no dated note has anchored: a ruled
    build nobody holds (CL-313). A session routes each — an anchor note, or a row through the door."""
    return [a for a in anchors(ledger_text, cluster_numbers=cluster_numbers, since=since)
            if a.klass in (ANCHOR_UNRESOLVED, ANCHOR_UNANCHORED) and not a.disposed]


def draft_row(ledger_text: str, addendum: int, *, on: str, by: str, anchor_id: Optional[str] = None,
              cluster: Optional[str] = None, assign_to: Optional[dict] = None) -> dict:
    """A door draft (`tools/log_fault.py --draft`) for an unanchored ruling. The door REFUSES it
    as composed: `where` and `owner_module` are `<<FILL ...>>` placeholders (no resolving path,
    so WHERE_NO_PATH and OWNER_MODULE fail) and `cluster` must be chosen. A session fills them;
    the door stays the only writer of a row."""
    hits = [a for a in unanchored(ledger_text) if a.addendum == int(addendum)
            and (anchor_id is None or a.id == anchor_id)]
    if not hits:
        raise RulingRefused(f"addendum {addendum} has no unanchored ruling"
                            + (f" with id {anchor_id}" if anchor_id else ""))
    a = hits[0]
    block = addendum_block(ledger_text, addendum) or ""
    quote = verbatim_quote(block) or ""
    d = {
        "fault": (f"**[GOVERNANCE]** A ruling RECORDED and OWNED BY NO ROW: ledger addendum {int(addendum)} "
                  f"rules *{clean_head(a.text, 160)}* and names no fault row, register row or cluster, "
                  f"so nothing carries its build"),
        "where": "`<<FILL: the module whose code the ruled build changes>>`",
        "today": (f"the ruling is on the record (addendum {int(addendum)}) and no row, cluster or session "
                  f"holds it; the board shows nothing blocked and nothing waiting"),
        "evidence": (f"read {on} by tools/record_ruling.py --open-row: addendum {int(addendum)}'s ruling "
                     f"\"{clean_head(a.text, 200)}\" reads {a.klass} to ruling_record.anchors (targets "
                     f"{a.targets or 'none'}); Hussain, verbatim: \"{clean_head(quote, 160)}\""),
        "why": ("a ruled build nobody holds is the failure addendum 773 rules against, and it is worse "
                "than a blocked one: nothing shows it waiting (CL-313)"),
        "owner": "eng",
        "needs_ruling": "no",
        "fault_class": "K09",
        "class_comment": f"a ruled build with no row (addendum {int(addendum)}), opened from the ruling",
        "owner_module": "<<FILL: the first backticked path in where>>",
    }
    if cluster:
        d["cluster"] = cluster
    else:
        d["cluster"] = "<<FILL: an existing cluster key, or replace with new_cluster>>"
    if assign_to:
        d["assign_to"] = dict(assign_to)
    return d


# ----------------------------------------------------------------- (b) the cell
def row_cells(line: str) -> List[str]:
    return line.split(" | ")


def find_row(text: str, row: str) -> Tuple[int, str]:
    prefix = f"| **{row.upper()}** |"
    hits = [(i, l) for i, l in enumerate(text.split("\n")) if l.startswith(prefix)]
    if len(hits) != 1:
        raise RulingRefused(f"{row}: {len(hits)} rows in the fault log, expected exactly one")
    return hits[0]


def _lead_ok(cell: str) -> bool:
    """The cell leads with YES — bold or not, with a clause or bare (CL-45's cell is the one word;
    the sitting strips the stars before it reads the lead, so the writer accepts what the sitting
    accepts; found 2026-10-19 by the first live run, which refused CL-45 and CL-51).

    CL-641 (F27, 2026-11-11): the regex that restated that contract was narrower than the sitting —
    it refused `**YES**:` (CL-616, CL-618) and a struck lead `~~no~~ **YES** — ...` (CL-203,
    CL-465, live), each routed to Hussain and unrecordable. The contract is now the sitting's own
    predicate, so the two cannot drift again."""
    from adaptive_apex.alerts.rulings import yes_lead
    return yes_lead(cell)


def no_lead(cell: str) -> bool:
    """CL-876: the cell's LIVE lead reads `no`, as the sitting reads it (struck text and markup set aside)."""
    from adaptive_apex.alerts.rulings import _lead_parts
    return bool(re.match(r"no\b", _lead_parts(cell)[0], re.I))


def _cited(cell: str, n: int) -> bool:
    for seg in re.split(r"\bDated (?:disposition|note|correction)\b", cell)[1:]:
        if re.search(r"\bRULED\b", seg) and re.search(rf"\baddendum\s+{int(n)}\b", seg):
            return True
    return False


def recover_lead(cell: str, history: Callable[[], Iterable[str]]) -> str:
    """The original `**YES** — ...` cell: as it is, from its own `- was:` tail,
    or from the newest historical version (`history` yields cells, newest first; read lazily,
    so the walk stops at the first that holds it, CL-999)."""
    if _lead_ok(cell):
        return cell
    k = cell.find(" - was: ")
    if k >= 0 and _lead_ok(cell[k + len(" - was: "):]):
        return cell[k + len(" - was: "):]
    for old in history():
        if old and _lead_ok(old):
            return old
    raise RulingRefused("the cell's `**YES** — ...` lead is gone and neither its own "
                        "`- was:` tail nor the vault's history holds it")


def _short(q: str, n: int = QUOTE_MAX) -> str:
    q = q.replace("|", "/").replace("~~", "")
    if len(q) <= n:
        return q
    cut = q[: n - 1].rsplit(" ", 1)[0]
    return cut + "…"


def carries_quote(cell: str, quote: str) -> bool:
    """Whether the cell's live (unstruck) text already carries this quote as the writer writes it."""
    return f'"{_short(quote)}"' in _STRUCK.sub(" ", cell or "")


def build_cell(cell: str, *, addendum: int, quote: str, on: str, by: str,
               still_open: str = "", history: Callable[[], Sequence[str]] = lambda: (),
               closes_open: bool = False, deferred_to: str = "", source: str = "", adds_part: bool = False) -> str:
    """`source` (CL-945) is the binding record's own: `NOTEk` names the dated note that holds the ruling, which
    the citation then carries (`ledger addendum N, its note k of <on>`; never the words "dated note", which `rulings._DISPOSITION` splits a cell at), so a reader following it lands on the
    note and not on addendum N's own build. The number still reads `addendum N` (the sitting's ledger check)."""
    if deferred_to and _cited(cell, addendum):
        # CL-703: a cell recorded RULED whole from N before the DEFERRED state existed takes N's deferral as a
        # newer disposition (the newest that speaks governs, `rulings.ruling_cell`); a cell already DEFERRED
        # is left exactly as it is, which keeps every re-run a no-op
        from adaptive_apex.alerts.rulings import DEFERRED, ruling_cell
        if ruling_cell(cell)[0] == DEFERRED:
            return cell
    elif _cited(cell, addendum):
        # CL-638: a cell citing N that still reads OWED is the writer's own `--still-open` form. A later
        # WHOLE ruling under the same N that CLOSES in its own words (`closes_open`: `plan` passes it
        # only for `newest_ruling`'s pick), with a quote the cell does not carry, closes the open part:
        # the note is appended and the newest disposition governs (`rulings.ruling_cell`). Anything
        # else citing N is left exactly as before, which keeps every re-run a no-op.
        from adaptive_apex.alerts.rulings import OWED, ruling_cell
        if still_open:
            # CL-968: a LATER part ruled under the same N is appended with what is still open now, only where
            # `plan` passes `adds_part` (it found that part by `newest_part`), the CL-638 pattern; any other
            # still-open write citing N, the same quote again, or a cell N already closed is left as it is
            if not adds_part or carries_quote(cell, quote) or ruling_cell(cell)[0] != OWED:
                return cell
        elif not closes_open or ruling_cell(cell)[0] != OWED or carries_quote(cell, quote):
            return cell
    # CL-876: a row logged `no` and ruled later (FIX_DRILL step 6 parks it: compliance, money, an amendment) has
    # no `**YES**` lead to recover and needs none; its own lead is kept and the ruling is appended to it
    base = (cell if no_lead(cell) else recover_lead(cell, history)).rstrip()
    k = source[4:] if source.startswith("NOTE") and source[4:].isdigit() else ""
    where = f"ledger addendum {int(addendum)}" + (f", its note {k} of {on}" if k else "")     # CL-945
    note = (f' *Dated note {on} (Hussain, via {by}):* RULED ({where}): '
            f'"{_short(quote)}"')
    if still_open:
        note += f"; {still_open.strip().rstrip('.')}"
    if deferred_to:
        from adaptive_apex.alerts.rulings import DEFERRED_WORDS      # the reader owns the spelling (CL-703)
        note += f"; {DEFERRED_WORDS} {deferred_to.strip().rstrip('.')}"
    cell = base + note + "."
    if "|" in note or "\n" in cell:
        raise RulingRefused("the note would break the row (a pipe or a newline)")
    return cell


def set_cell(line: str, value: str) -> str:
    c = row_cells(line)
    if len(c) != 10:
        raise RulingRefused(f"the row has {len(c)} cells, expected 10")
    c[NEEDS_COL] = value
    return " | ".join(c)


# ----------------------------------------------------------------- vault git
def _git(vault: str, *args, env=None, input_bytes: Optional[bytes] = None) -> bytes:
    r = subprocess.run(["git", "-C", vault, *args], capture_output=True, env=env,
                       input=input_bytes)
    if r.returncode != 0:
        raise RulingRefused(f"git {' '.join(args[:2])}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def head_text(vault: str) -> Tuple[str, str]:
    head = _git(vault, "rev-parse", "HEAD").decode().strip()
    return head, _git(vault, "show", f"{head}:{OPEN_ITEMS_GIT}").decode("utf-8")


def history_cells(vault: str, row: str, depth: int = HISTORY_DEPTH) -> Callable[[], Iterator[str]]:
    """The row's Needs-a-ruling cell in each historical version, newest first, read LAZILY.

    CL-999 (F35, 2026-11-30): this walk ran `git show` on every one of `depth` versions of the 2.6 MB
    fault log before `recover_lead` read any, so a row with no lead cost 303 spawns (133 s profiled,
    364 s measured on the live vault). Now one `git log -G` names the commits in the same window whose
    diff touches the row's own line; only those versions, and the window's oldest (whose row may be
    older than the window), can differ, so only those are shown, newest first, and the walk stops
    at the first that holds the lead (`recover_lead` consumes it lazily). The window, the order and
    the refusal are unchanged. LIMIT: on a history with merges, `git log -G` reads no diff of a merge
    commit, so a row changed ONLY in a merge's own resolution is read at its side commits' versions
    (the vault's open-items log carried no merge in its newest 300 commits, measured 2026-11-30)."""
    def walk() -> Iterator[str]:
        hs = _git(vault, "log", f"-n{depth}", "--format=%H", "--", OPEN_ITEMS_GIT).decode().split()
        if not hs:
            return
        # the row's own line, whole id: `| **CL-1** |` never matches CL-10 (bracket classes read the
        # same as basic or extended regex)
        rid = re.escape(row.upper()).replace("\\-", "-")
        pat = rf"^[|] [*][*]{rid}[*][*] [|]"
        touched = set(_git(vault, "log", "--format=%H", "-G", pat, f"{hs[-1]}..{hs[0]}", "--",
                           OPEN_ITEMS_GIT).decode().split())
        for h in hs:
            if h not in touched and h != hs[-1]:
                continue
            try:
                t = _git(vault, "show", f"{h}:{OPEN_ITEMS_GIT}").decode("utf-8")
                _, line = find_row(t, row)
            except RulingRefused:
                continue
            yield row_cells(line)[NEEDS_COL]
    return walk


# ----------------------------------------------------------------- (c) the proof
def queued_ids(repo: str, vault_text: str, queue_fn=None) -> set:
    """Row ids the sitting holds, read on `vault_text` in a throwaway vault."""
    if queue_fn is None:
        from adaptive_apex.alerts import rulings as RL
        queue_fn = RL.queue
    d = tempfile.mkdtemp(prefix="ruling_record_")
    try:
        p = os.path.join(d, OPEN_ITEMS_REL)
        os.makedirs(os.path.dirname(p))
        with open(p, "wb") as fh:
            fh.write(vault_text.encode("utf-8"))
        return {str(getattr(i, "id", "")) for i in queue_fn(repo, d)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ----------------------------------------------------------------- the plan
@dataclass
class Plan:
    addendum: int
    rows: List[str]
    quote: str
    cells: Dict[str, Tuple[str, str]] = field(default_factory=dict)   #: row -> (before, after) on the working copy
    head: str = ""
    head_after: str = ""
    wc_after: str = ""
    queued_after: set = field(default_factory=set)
    still_open: str = ""
    shared_index_note: str = ""
    wc_note: str = ""                                                 #: CL-1571: landed, but the WC write refused
    wc_before: str = ""
    skip: frozenset = frozenset()
    head_cells: Dict[str, str] = field(default_factory=dict)          #: row -> the cell at vault HEAD before
    on: str = ""                                                      #: the date the note carries
    deferred_to: str = ""                                             #: CL-703: the occasion the question waits on
    quotes: Dict[str, str] = field(default_factory=dict)              #: CL-1066: row -> the quote ITS record binds

    @property
    def changed(self) -> List[str]:
        """Rows whose cell moves in the WORKING COPY or at HEAD. Found 2026-10-19 (CL-313's
        build): four live cells carried the note in the working copy only, read UNCHANGED,
        and the commit was skipped; `wc_only_changed` is the plant."""
        out = []
        for r, (a, b) in self.cells.items():
            if a != b or ("wc_only_changed" not in self.skip and self.head_cells.get(r, b) != b):
                out.append(r)
        return out


def plan(repo: str, vault: str, addendum: int, rows: Sequence[str], *, on: str, by: str,
         still_open: str = "", queue_fn=None, wc_text: Optional[str] = None,
         ledger_text: Optional[str] = None, _skip=frozenset(), deferred_to: str = "") -> Plan:
    """Steps (a)-(c). Raises RulingRefused; writes nothing. `_skip` is for the gate's plants.

    `deferred_to` (CL-703) records a ruling that holds the row's question to a named later occasion: the cell
    reads DEFERRED, so the sitting does not ask it (R2) and the dispatcher does not hand its cluster."""
    from adaptive_apex.alerts.rulings import DEFERRED, NOT_OWED, OWED, RULED, ruling_cell
    from adaptive_apex.governance import register_shape as RS

    if still_open and deferred_to:
        raise RulingRefused("--still-open and --deferred-to together: a part owed NOW is asked now; "
                            "record one or the other")
    if deferred_to and ("|" in deferred_to or "\n" in deferred_to):
        raise RulingRefused("--deferred-to would break the row (a pipe or a newline)")

    rows = [r.strip().upper() for r in rows if r.strip()]
    if not rows or any(not re.fullmatch(r"CL-\d+", r) for r in rows):
        raise RulingRefused(f"rows must be fault-log ids (CL-nnn): {rows}")
    if ledger_text is None:
        with open(os.path.join(repo, "MILESTONE_LEDGER.md"), encoding="utf-8") as fh:
            ledger_text = fh.read()
    block = addendum_block(ledger_text, addendum)
    if block is None:
        raise RulingRefused(f"addendum {addendum} is not in the ledger on disk")
    quote = verbatim_quote(block)
    dated = on
    closers: set = set()                         #: rows whose newest ruling in N closes in its own words (CL-638)
    parts: set = set()                           #: rows whose NEWEST part under N `newest_part` found (CL-968)
    per_row: Dict[str, Tuple[str, str, str]] = {}  #: row -> (quote, date, source) of the record ruling IT (CL-1066)
    if "rulings_check" not in _skip:
        for r in rows:
            hits = ledger_rules(ledger_text, r, addendum=addendum, allow_partial=bool(still_open))
            if not hits:
                notes = note_ruling_misses(block, addendum)
                raise RulingRefused(f"addendum {addendum}'s RULINGS line does not rule {r} "
                                    f"(segments: {ruled_segments(block) or 'none'}"
                                    + (f"; notes not read: {[x['clause'] for x in notes]}" if notes else "") + ")")
            if hits[0].quote_refused:
                raise RulingRefused(f"addendum {addendum} rules {r}, but no quote can be bound to it: "
                                    f"{hits[0].quote_refused} (CL-382); restate the ruling with its "
                                    "quote on the RULINGS line")
            if not still_open and not deferred_to and r in deferred_rulings(block):     # CL-500, CL-703
                raise RulingRefused(f"addendum {addendum} rules {r} while deferring part of the decision back "
                                    f"to him ({deferred_rulings(block)[r][1][:140]}); record it with "
                                    "--still-open naming what is deferred, so the row stays on his queue, or, "
                                    "where the ruling holds the question to a named later occasion, with "
                                    "--deferred-to naming the occasion, so it is neither asked nor handed "
                                    "until then")
            if deferred_to and r not in deferred_rulings(block):            # CL-703: the deferral is HIS
                raise RulingRefused(f"--deferred-to: addendum {addendum}'s RULINGS line defers nothing of {r}; "
                                    "a row is held from the dispatcher only on his ruling's own words")
            # the record that rules THIS row supplies the quote and the date: a note's own (CL-313). Kept PER ROW
            # (CL-1066): one `quote` carried across the loop wrote the LAST row's words into every row's cell
            rq, rd, rs = hits[0].quote or quote, hits[0].date or on, hits[0].source
            if not still_open and not deferred_to:   # CL-638: the NEWEST whole ruling of the row in N
                nw = newest_ruling(block, int(addendum), r)
                if nw is not None and nw.quote:
                    rq, rd, rs = nw.quote, nw.date or rd, nw.source
                    closers.add(r)
            elif still_open:                         # CL-968: the NEWEST part ruled under N, not the first
                np_ = newest_part(block, int(addendum), r)
                if np_ is not None:
                    rq, rd, rs = np_.quote, np_.date or rd, np_.source
                    parts.add(r)
            per_row[r] = (rq, rd, rs)
            if len(per_row) == 1:
                quote, dated = rq, rd
    if not quote:
        raise RulingRefused(f"addendum {addendum} quotes no ruling verbatim (*\"...\"*)")
    head, htext = head_text(vault)
    if wc_text is None:
        with open(os.path.join(vault, OPEN_ITEMS_REL), "rb") as fh:
            wc_text = fh.read().decode("utf-8")
    for label, t in (("HEAD", htext), ("working copy", wc_text)):
        rep = RS.diagnose(t)
        if rep.verdict != RS.SOUND:
            raise RulingRefused(f"the register at {label} is {rep.verdict}: {rep.cause}")
    # the note is dated by the RULING (its RULINGS segment, or the note's own head), never by the
    # day it is recorded
    if "rulings_check" in _skip:
        for seg in ruled_segments(block):
            if _segment_date(seg):
                dated = _segment_date(seg)
                break
    on = dated
    p = Plan(addendum=int(addendum), rows=rows, quote=quote, head=head, still_open=still_open,
             skip=frozenset(_skip), on=on, deferred_to=deferred_to)
    p.quotes = {r: (per_row[r][0] or quote) for r in rows if r in per_row}
    wl, hl = wc_text.split("\n"), htext.split("\n")
    for r in rows:
        wi, wline = find_row(wc_text, r)
        hi, hline = find_row(htext, r)
        before = row_cells(wline)[NEEDS_COL]
        p.head_cells[r] = row_cells(hline)[NEEDS_COL]
        rq, ron, rs = per_row.get(r, (quote, on, ""))
        rq, ron = rq or quote, ron or on
        if "keep_lead" in _skip:
            after = before if _cited(before, addendum) else before + (
                f' *Dated note {ron} (Hussain, via {by}):* RULED (ledger addendum {int(addendum)}): '
                f'"{_short(rq)}".')
        else:
            after = build_cell(before, addendum=addendum, quote=rq, on=ron, by=by,
                               still_open=still_open, history=history_cells(vault, r),
                               closes_open=r in closers, deferred_to=deferred_to, source=rs,
                               adds_part=r in parts)
        p.cells[r] = (before, after)
        wl[wi] = set_cell(wline, after)
        hl[hi] = set_cell(hline, after)
        cls, clause = ruling_cell(after)
        want = OWED if still_open else DEFERRED if deferred_to else RULED
        if no_lead(before) and not still_open and not deferred_to and "requeue_check" not in _skip:
            # CL-876: the sitting never asked a `no` row and reads it NOT_OWED after the write too; what the
            # write must prove is that the cell now CITES N, so the ledger route can read the ruling there
            if cls != NOT_OWED or not _cited(after, addendum):
                raise RulingRefused(f"{r}: a `no` row would read {cls} after the write, or not cite addendum "
                                    f"{addendum}: {clause}")
            continue
        if cls != want and "requeue_check" not in _skip:
            raise RulingRefused(f"{r}: the cell would read {cls}, not {want}: {clause}")
        if not still_open and not re.search(rf"\baddendum\s+{int(addendum)}\b", clause) \
                and "requeue_check" not in _skip:
            raise RulingRefused(f"{r}: the clause the sitting reads does not carry addendum {addendum}")
    if "whole_file" in _skip:                    # the plant: a split-and-rejoin rewrite of every row
        wl = [" | ".join(c.strip() for c in l.split("|")) if l.startswith("| **CL-") else l for l in wl]
        hl = [" | ".join(c.strip() for c in l.split("|")) if l.startswith("| **CL-") else l for l in hl]
    p.wc_before, p.skip = wc_text, frozenset(_skip)
    p.wc_after, p.head_after = "\n".join(wl), "\n".join(hl)
    for label, t in (("HEAD-plus-mine", p.head_after), ("working copy", p.wc_after)):
        rep = RS.diagnose(t)
        if rep.verdict != RS.SOUND:
            raise RulingRefused(f"the {label} after the edit would be {rep.verdict}: {rep.cause}")
    if "whole_file" not in _skip:
        _prove_only_rows(wc_text, p.wc_after, rows)
        _prove_only_rows(htext, p.head_after, rows)
    p.queued_after = queued_ids(repo, p.wc_after, queue_fn)
    if "requeue_check" not in _skip:
        for r in rows:
            held = r in p.queued_after
            if held and not still_open:
                raise RulingRefused(f"{r} would STILL be in the sitting's queue after the write")
            if still_open and not held:
                raise RulingRefused(f"{r} would LEAVE the queue though '{still_open}' says part is open")
    return p


def _prove_only_rows(before: str, after: str, rows: Sequence[str]) -> None:
    a, b = before.split("\n"), after.split("\n")
    if len(a) != len(b):
        raise RulingRefused("the line count changed")
    allowed = {f"| **{r}** |" for r in rows}
    for x, y in zip(a, b):
        if x != y and not any(x.startswith(p) for p in allowed):
            raise RulingRefused(f"a line other than the named rows would change: {x[:80]}")
        if x != y:
            cx, cy = row_cells(x), row_cells(y)
            if [c for i, c in enumerate(cx) if i != NEEDS_COL] != [c for i, c in enumerate(cy) if i != NEEDS_COL]:
                raise RulingRefused(f"a cell other than Needs-a-ruling would change: {x[:80]}")


# ----------------------------------------------------------------- (d) the write
#: CL-1570: how many times the working-copy write rebuilds onto bytes a writer OUTSIDE the door's
#: lock moved between its read and its replace, before it refuses. Chosen a priori: every writer
#: of the register that this estate ships takes the lock, so one rebuild covers a stray editor
#: save; a file still moving after three is a writer in a loop, and refusing says so by name.
WC_REBUILDS = 3


def _door_lock(lock=None):
    """CL-1570: the fault door's own lock (under the LIVE root, CL-657), the one the door,
    `tools/register_order.py` and `tools/residual_backlog.py` already take around every write
    of the register's working copy. Taken from its owner, `adaptive_apex/governance/door_lock.py`,
    never through the door module: HC-39d (`tests/test_fault_intake.py`
    `test_nothing_unattended_can_call_the_door`) forbids this package importing the door, and
    the door re-exports the same lock (F35 follow-up, 2026-12-23). Read at call time, so a
    test's `monkeypatch` of `door_lock.DOOR_LOCK` is honoured."""
    from adaptive_apex.governance import door_lock as DL
    return DL.door_lock(lock if lock is not None else DL.DOOR_LOCK)


def _build_wc(now: str, p: Plan) -> str:
    if now == p.wc_before:
        return p.wc_after                       # nothing moved since the plan: the planned bytes
    lines = now.split("\n")                     # a peer wrote since: the named cells onto THEIR bytes
    for r in p.rows:
        i, line = find_row(now, r)
        lines[i] = set_cell(line, p.cells[r][1])
    return "\n".join(lines)


def _replace_wc(path: str, data: bytes) -> None:
    from adaptive_apex.runtime.durable_replace import replace
    tmp = path + ".ruling_record.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    replace(tmp, path)


def _write_working_copy_locked(vault: str, p: Plan) -> Optional[Tuple[bytes, bytes]]:
    """The write itself; the CALLER holds the door's lock. Returns (the bytes replaced, the bytes
    written), or None when the working copy already carried the cells."""
    from adaptive_apex.governance import register_shape as RS
    path = os.path.join(vault, OPEN_ITEMS_REL)
    for _attempt in range(WC_REBUILDS + 1):
        with open(path, "rb") as fh:
            raw = fh.read()
        now = raw.decode("utf-8")
        built = _build_wc(now, p)
        if built == now:
            return None
        if "whole_file" not in p.skip:
            _prove_only_rows(now, built, p.rows)
        rep = RS.diagnose(built)
        if rep.verdict != RS.SOUND:
            raise RulingRefused(f"the working copy after the edit would be {rep.verdict}: {rep.cause}")
        with open(path, "rb") as fh:            # CL-1570: compare before the replace
            if fh.read() != raw:
                continue                        # a writer outside the lock moved it: rebuild onto it
        data = built.encode("utf-8")
        _replace_wc(path, data)
        return raw, data
    raise RulingRefused(f"the register's working copy changed during each of {WC_REBUILDS + 1} writes, "
                        "by a writer outside the fault door's lock; nothing written by this write")


def _restore_wc(vault: str, p: Plan, wrote: Tuple[bytes, bytes]) -> None:
    """CL-1571: undo this module's working-copy write after a refused landing; the caller holds
    the door's lock. When the file is still exactly what was written, the bytes it replaced go
    back whole. When a writer outside the lock moved it since, only each named row's line that
    is still this write's line goes back to its line before the write; their bytes are kept."""
    before, written = wrote
    path = os.path.join(vault, OPEN_ITEMS_REL)
    with open(path, "rb") as fh:
        now = fh.read()
    if now == before:
        return
    if now == written:
        _replace_wc(path, before)
        return
    nt, bt, wt = now.decode("utf-8"), before.decode("utf-8"), written.decode("utf-8")
    lines = nt.split("\n")
    for r in p.rows:
        i, line = find_row(nt, r)
        if line == find_row(wt, r)[1]:
            lines[i] = find_row(bt, r)[1]
    _replace_wc(path, "\n".join(lines).encode("utf-8"))


def write_working_copy(vault: str, p: Plan, *, lock=None) -> None:
    """The named cells onto the working copy AS IT IS NOW (a peer may have written
    since the plan), built whole before the open, replaced durably.

    CL-1570 (F35, 2026-12-23): under the fault door's lock (`_door_lock`), so a door row
    cannot land between this read and this replace and be erased (CL-1567 was, 03:17Z: the
    window is ~2.5 s on the 4.3 MB register, research/cl_f35_wc/measure_wc_window.out); and
    the bytes are compared again just before the replace, so a writer that skips the lock
    is rebuilt onto (at most `WC_REBUILDS` times), never overwritten."""
    with _door_lock(lock):
        _write_working_copy_locked(vault, p)


def commit(vault: str, p: Plan, *, message: str, author_env: Optional[dict] = None,
           session: Optional[str] = None, lock=None) -> str:
    """The HEAD-plus-mine blob THROUGH THE COMMIT ROUTE
    (`adaptive_apex/governance/safe_commit.py`, `--repo` form, CL-241 / F21): its revert
    refusal and `Commit-Route: safe_commit` trailer apply to the vault commit too, so the
    nightly's `HC.governance.commit_route` does not name it (it did, before 2026-10-19: the
    writer's first form landed a private-index commit with no trailer). The ref moves by
    compare-and-swap inside the route, so a moved HEAD refuses.

    CL-1571 (F35, 2026-12-23): a refusal leaves the working copy as it found it. The working
    copy used to be written first and left written, so a `vault HEAD moved` or commit-route
    refusal left ruled cells in it that HEAD did not carry (CL-100, CL-894, CL-1154, committed by
    hand at vault 07e9d0ff). Now: HEAD is checked BEFORE anything is written; the working copy
    is still written before the landing, because the route refuses a blob that drops a line HEAD
    and the working copy both carry (measured: it refused this module's first, commit-first form
    of this fix); and if the route then refuses, or anything raises before the ref moves, the
    bytes this write replaced are put back (`_restore_wc`). The HEAD check, the write, the
    landing with its merge-forward, and any restore all run inside ONE hold of the fault door's
    lock (CL-1570), so no door row lands between them."""
    from adaptive_apex.governance import safe_commit as SC
    fd, blob_path = tempfile.mkstemp(prefix="ruling_record_blob_", suffix=".md")
    os.close(fd)
    try:
        with open(blob_path, "wb") as fh:
            fh.write(p.head_after.encode("utf-8"))
        with _door_lock(lock):
            head_now = _git(vault, "rev-parse", "HEAD").decode().strip()
            if head_now != p.head:
                raise RulingRefused(f"vault HEAD moved ({p.head[:8]} -> {head_now[:8]}): re-plan")
            old_blob = _git(vault, "rev-parse", f"{p.head}:{OPEN_ITEMS_GIT}").decode().strip()
            wrote = _write_working_copy_locked(vault, p)
            try:
                try:
                    sp = SC.plan(vault, [], blobs={OPEN_ITEMS_GIT: blob_path}, base=p.head,
                                 session=session or "record_ruling", estate=False)
                    if sp.reasons:
                        raise RulingRefused("the commit route refused: " + "; ".join(sp.reasons))
                    new = SC.land(vault, sp, message)
                except SC.Refused as e:
                    raise RulingRefused(f"the commit route refused: {e}")
            except BaseException:
                if wrote and _git(vault, "rev-parse", "HEAD").decode().strip() == p.head:
                    _restore_wc(vault, p, wrote)          # not landed: nothing of this write stays
                raise
    finally:
        if os.path.exists(blob_path):
            os.unlink(blob_path)
    # the shared index: a stale entry would revert these rows on the next plain commit
    staged = _git(vault, "ls-files", "-s", "--", OPEN_ITEMS_GIT).decode().split()
    p.shared_index_note = ""
    if staged and staged[1] == old_blob:
        err = SC.sync_index(vault, [OPEN_ITEMS_GIT])
        if err:
            p.shared_index_note = f"the shared index could not be re-pointed: {err}"
    elif staged:
        p.shared_index_note = ("the shared index holds a STAGED version of the register that is "
                               "neither HEAD nor this commit; a plain commit from it would revert "
                               "these rows — left untouched, said here")
    return new


# ----------------------------------------------------------------- (e) hand it on
@dataclass
class Assignment:
    state: str                 #: ADDED | HANDED | UNASSIGNED
    cluster: str
    session: str = ""
    note: str = ""


def _fold_clusters_module():
    import importlib.util
    import sys
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fc = sys.modules.get("_fold_clusters_rr")
    if fc is None:
        spec = importlib.util.spec_from_file_location("_fold_clusters_rr", os.path.join(here, "tools", "fold_clusters.py"))
        fc = importlib.util.module_from_spec(spec)
        sys.modules["_fold_clusters_rr"] = fc           # its dataclasses resolve through sys.modules
        spec.loader.exec_module(fc)
    return fc


def cluster_of(row: str) -> str:
    """The fold_clusters cluster whose rows hold this id."""
    fc = _fold_clusters_module()
    num = row.upper().replace("CL-", "")
    hits = [c.key for c in fc.CLUSTERS if num in c.rows]
    if len(hits) != 1:
        raise RulingRefused(f"{row} is in {len(hits)} clusters ({hits}); expected exactly one")
    return hits[0]


def assign(row: str, *, addendum: int, by: str, on: str, session: Optional[str],
           root=None, cluster: Optional[str] = None) -> Assignment:
    from adaptive_apex.governance import assignments as A
    if cluster is None:
        try:
            cluster = cluster_of(row)
        except RulingRefused as e:
            if session:
                raise
            # a row in no cluster (CL-105 on 2026-10-19) can be recorded; it is handed to nobody,
            # and that is said rather than raised after the cell is already written
            return Assignment("UNASSIGNED", "", note=f"no cluster holds the row ({e}); the nightly flags it")
    # the `ruled` event (CL-314, addendum 792, built as `record_ruled`): the record that a row was
    # ruled, which the nightly reads against the assignments — written whether or not a session is
    # named. The first form looked for a function named `ruled` and never found one (2026-10-19).
    # F74 / CL-510 (session A6, 2026-11-18): the owner is checked BEFORE anything is written, and a refusal of
    # the assignments layer reaches the caller as a RulingRefused, the one exception this layer promises
    # (tools/record_ruling.py catches it and no other). Before, the `ruled` event was written first, so a second
    # session's assign was refused by that layer's duplicate check as an AssignmentRefused that crashed the tool,
    # and an owner refusal came after a write.
    owner = A.open_owner(cluster, root) if session else None
    if session and owner is not None and owner != session:
        raise RulingRefused(f"{cluster} is OPEN to {owner}; the row inherits that owner — "
                            f"close it first to hand it to {session}")
    ruled = getattr(A, "record_ruled", None) or getattr(A, "ruled", None)
    if callable(ruled):
        try:
            ruled(cluster, row, addendum=int(addendum), by=by, on=on, root=root)
        except A.AssignmentRefused as e:
            raise RulingRefused(f"the assignments ledger refused the ruled record: {e}") from e
    if not session:
        return Assignment("UNASSIGNED", cluster, note="no session named: the nightly flags it")
    try:
        if owner == session:
            A.add_row(cluster, row, by=by, on=on, root=root)
            return Assignment("ADDED", cluster, session)
        A.hand(cluster, session, by=by, on=on, rows=[row], root=root,
               why=f"ruled, ledger addendum {int(addendum)}")
    except A.AssignmentRefused as e:
        # the ruled event above IS written (the nightly reads it against the assignments); the hand is not
        raise RulingRefused(f"the ruling is recorded, but the hand was refused: {e}") from e
    return Assignment("HANDED", cluster, session)
