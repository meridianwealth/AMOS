"""I52 HC-GOV-INTERVAL — how long each self-resolved ruling has waited for
the owner, and whether the owner's sitting can even SEE it (CL-93).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Since 2026-10-02 rulings have been
self-resolved under delegation and "listed for the sitting"
(research/R-GOV-delegation-interval.md §5). Nothing reports how long they
have waited, and — measured 2026-10-05 — the sitting cannot see most of them:
`adaptive_apex/alerts/rulings.py` reads a ledger RULINGS line only when it
says "raised", and reads the closure build order not at all, so R-1..R-24
and the self-ruled lines of addenda 506 and 592 reach no queue. CL-93's
evidence said "the sitting presents every item"; for these it presents none.
Two misreadings (addenda 561, 567) were caught by the owner's questions, not
by the structure — which is what a sitting is for, and what an invisible
provisional cannot get.

**WHAT THIS DOES.** Enumerates the provisionals from their OWN records — the
R-ids defined in vault `05-build/health-checker-closure-build-order.md`
(whose §6 says every one "reads as self-resolved until his confirm"), and the
ledger addenda whose RULINGS line MAKES a self-resolution (self-ruled,
self-resolved, provisionally applied, RESOLVED-PROVISIONAL — not one that
only refers to an earlier one, nor "none self-resolved"). Each is dated by
its own record (the section's "dated addition", the addendum's header). A
provisional is SETTLED by the owner's ticket on it (the sitting's own ledger)
or by a later ledger sentence that names it with a confirm or ratify verb and
no waiting word. One receipt, `HC.governance.interval`, in SHADOW (H68: no
sitting has yet scored a provisional, so the question has no prospective
record):

  AMBER  some provisional awaiting confirm is INVISIBLE to the sitting — the
         sitting's queue neither carries it nor mentions it, and no ticket
         settles it. No number decides this: invisibility is the defect,
         and the age is REPORTED, never thresholded.
  GREEN  every waiting provisional is in front of the sitting.

It also states the overturn rate (tickets on provisionals answered OTHER, of
those answered) — UNMEASURED while none is answered, never 0 (R4 clause c) —
and the leg it cannot grade yet: a HALT-class act taken without a ruling
needs the HALT list, which is X24's and unratified, so that leg is SKIPPED
and named.

*Dated note, 2026-11-19 (CL-824, F20, session A8; research/R-CL824-halt-leg.md):* the two sentences
about X24 in this docstring ("unratified", and "filed, not built" below) were true at CL-93's build and
went stale: X24 was RATIFIED 2026-10-06 (addendum 602), and the routing half was ruled in addendum 718
(CL-105) and built in the rulings queue. The receipt now reads `config/delegation_interval.yaml`
(`interval_facts`): the sitting cap K through `alerts.rulings.capacity_k`, the estate's one reader, and
the HALT list, refused unless its ids are exactly the keyword reader's 1-8. An unreadable file prints
UNREADABLE with the reason, never a stale word and never a fallback number. The HALT-class leg NAMES
every waiting provisional whose FULL RULINGS paragraph hits a never-graduate class (1, 2, 3, 6) by
`earned_authority.halt_classes_of`, and counts the rest; it does NOT grade. Hand-read 2026-11-19, the
keyword reader was wrong on 4 to 7 of the 9 never-graduate hits among 39 waiting provisionals, so it is
not a grader (provisional R-CL824-1; a measured false-alarm rate is CL-812's).

**WHAT IT DOES NOT DO.** It does not add anything to the sitting's queue:
the sitting sends to the owner's phone, and an external send is on the
proposed HALT list (X24), so routing the invisible ones is filed, not built.
It does not decide whether a self-resolution was right. It does not write
the register (HC-39d).
"""
from __future__ import annotations

import datetime as _dt
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from adaptive_apex.governance.earned_authority import DELEGATION_PATH, HALT_KEYWORDS, RULED_NEVER, halt_classes_of
from adaptive_apex.governance.vault_path import vault_root as _vault_root

from .ledger import CheckReceipt

QUESTION = "HC.governance.interval"
COMPONENT = (50, "Harness itself")      # the estate's governance of its own build, as fix_loop's receipts


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)
DEFAULT_VAULT = str(_vault_root())     # F100: the one resolver
BUILD_ORDER_REL = os.path.join("05-build", "health-checker-closure-build-order.md")
LEDGER_FROM = 500        # the delegation chain began at 498/501 (2026-10-02); the sitting reads from the same

_RID = re.compile(r"(?<![\w-])R-(\d+)(b?)(?![\w-])")
_RANGE = re.compile(r"(?<![\w-])R-(\d+)\s*(?:\.\.|–|—|-|to)\s*R-(\d+)(?![\w-])")
_DATED = re.compile(r"dated addition,\s*(\d{4}-\d{2}-\d{2})", re.I)
_OPENED = re.compile(r"\bOpened (\d{4}-\d{2}-\d{2})")
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
_WITHDRAWN = re.compile(r"\bwithdrawn\b", re.I)
_MADE = re.compile(r"self[- ](ruled|resolved)|provisionally applied|RESOLVED-PROVISIONAL", re.I)
_NEGATED = re.compile(r"\bnone\b[^.;]{0,20}\bself[- ]resolved", re.I)
#: CL-105: a negator governs a self-resolution only when it stands within four PLAIN words of it ("Nothing was
#: self-resolved", "no ruling was needed or self-resolved", "not self-resolved", "No self-resolved ruling").
#: A parenthesis or other punctuation breaks the chain, so addendum 1090's "(..., not holidays) and R-F89-2
#: (...) self-resolved" stays a provisional. Measured on the ledger 2026-11-18: the old rule counted 16
#: negated lines as waiting provisionals (research/R-CL105-presentation-route.md section 7)
_NEAR_NEGATOR = re.compile(r"\b(?:no|none|nothing|not|neither|nor)\b(?:[ ,]+[\w'-]+){0,4}[ ,]*$", re.I)


#: CL-1523 (F35, session A12, 2026-12-23; research/R-CL1523-provisional-wording.md): the ledger's wording since the
#: build-provisional route (ledger 0766b79b) is "PROVISIONAL R-CLn-k ... for Hussain's review", which `_MADE` never
#: read. A structured ruling id (R-CL978-1, R-F94-1, R-F14L-1, R-CL244-12), and the word PROVISIONAL in capitals,
#: as the ledger writes the status. The id and the word must share a clause: no `.` or `;` between them, at most
#: `PROV_CHARS` characters apart (80, A13's gate reader in scripts/mc_cl1459_ask_carrier.py, kept as gated).
_SRID = re.compile(r"(?<![\w-])R-[A-Z][A-Z0-9]*-\d+[a-z]?(?![\w-])")
_PROV_WORD = re.compile(r"\bPROVISIONAL\b")
PROV_CHARS = 80


def provisional_rids(line: str) -> Set[str]:
    """CL-1523: the structured R-ids this text names beside the word PROVISIONAL, in the same clause."""
    out: Set[str] = set()
    for m in _PROV_WORD.finditer(line):
        lo = max(line.rfind(".", 0, m.start()), line.rfind(";", 0, m.start()), m.start() - PROV_CHARS, -1) + 1
        ends = [x for x in (line.find(".", m.end()), line.find(";", m.end())) if x != -1]
        hi = min(ends + [m.end() + PROV_CHARS])
        out.update(_SRID.findall(line[lo:hi]))
    return out


#: CL-1562 (F345, session A13, 2026-12-24; research/R-CL1562-ratified-provisionals-settle.md): the ids an older-
#: wording provisional DEFINES in its RULINGS line, "R-CL530-1:", "**R-CL282-1:**", "**R-CL544-1**:",
#: "R-CL638-1 (provisional)" or "R-X-n —": an id followed by its own colon, parenthesis or dash. An id merely
#: mentioned ("This opens R-F72-3's hole") is not the provisional's and never settles it.
_DEF_RID = re.compile(r"(?<![\w-])\**(R-[A-Z][A-Z0-9]*-\d+[a-z]?)\**\s*(?::|\(|—|–)")


def defined_rids(line: str) -> Set[str]:
    """CL-1562: the structured R-ids this RULINGS text defines (see `_DEF_RID`)."""
    return set(_DEF_RID.findall(line))


def made_provisional(line: str) -> bool:
    """CL-105: does this RULINGS text MAKE a self-resolution? True when any occurrence of the making words is
    not governed by a near negator (the old `_NEGATED` rule is kept as one case of it)."""
    if _NEGATED.search(line):       # kept a hard veto: 722, 1070, 1096 say "every self-resolved ... ratified;
        return False                # none self-resolved" (measured 2026-11-18, the note's section 11)
    return any(not _NEAR_NEGATOR.search(line[:m.start()]) for m in _MADE.finditer(line))


#: CL-105 (addendum 718, clause 2): a provisional that has been researched AND break-tested stands as built,
#: IN FORCE, AWAITING PRESENTATION. The block must NAME its break test: a gate script path, or a "Break test"
#: heading or bold lead. The bare word "break-tested" is a claim, not a test, and reads UNTESTED: asked, and
#: its session owes the break test (718: "since theyve gon through research and break testing" is the condition)
IN_FORCE, UNTESTED = "IN_FORCE", "UNTESTED"
#: Each form below is one the ledger uses to carry a break test's EVIDENCE (measured on addenda 1096-1305,
#: 2026-11-18, the note's section 11): a gate script; a heading or bold lead; "Break test:" with its result;
#: "break-tested (400 worlds ...)" with its measure; "the break test dropped/found ..." with its finding
_BREAK_TEST = re.compile(r"scripts/mc_\w+\.py|^\W*Break[- ]test|^#+[^\n]*\bbreak[- ]test|\bBreak[- ]test\s*:"
                         r"|\bbreak[- ]tested\s*\(\s*\d|\bthe break[- ]test (?:dropped|found|broke|showed|moved|"
                         r"passed|failed)\b", re.I | re.M)


def standing(block: str) -> str:
    """CL-105: the 718 standing of a waiting provisional, read from its own record's text."""
    return IN_FORCE if _BREAK_TEST.search(block or "") else UNTESTED
#: past tense only: "his confirm" and "proposed for confirm" are the WAITING
#: noun (both on the live ledger, at R-18 and R-24, and both read as settled
#: by the first form of this rule — the dangerous direction, hiding a ruling
#: that waits)
_CONFIRM = re.compile(r"\b(confirmed|ratified)\b|\bRESOLVED \(Hussain", re.I)
_WAITING = re.compile(r"\b(await\w*|pending|still|until|unsat|queued|not yet|unconfirmed|unratified|to be)\b", re.I)
#: the whole RULINGS paragraph, not its first line: addendum 506's wraps and
#: names R-20 on its second line, which a one-line read counted twice
_RULINGS_LINE = re.compile(r"^RULINGS[.:]\s*(.*?)(?:\n\s*\n|\Z)", re.M | re.I | re.S)
_HEADER = re.compile(r"^## Addendum (\d+)", re.M)


@dataclass(frozen=True)
class Provisional:
    id: str              # "R-7", "R-6b", or "ADD-592"
    source: str          # "build_order" | "ledger"
    made_on: Optional[str]
    text: str
    standing: str = "UNTESTED"   # CL-105: IN_FORCE when its own block names a break test (`standing`)
    ruling_text: str = ""        # CL-824: the WHOLE RULINGS paragraph; `text` is cut at 300 for display
    rids: Tuple[str, ...] = ()   # CL-1523: the R-ids this addendum FIRST named PROVISIONAL (settled by their rulings)


def _ids_in(text: str) -> Set[str]:
    """Every R-id named in ``text``, ranges expanded ("R-1..R-24")."""
    out = {f"R-{m.group(1)}{m.group(2)}" for m in _RID.finditer(text)}
    for m in _RANGE.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if 0 < a <= b <= a + 100:
            out.update(f"R-{k}" for k in range(a, b + 1))
    return out


def build_order_provisionals(text: str) -> List[Provisional]:
    """The R-ids the closure build order DEFINES, dated by the section that
    first names each; a withdrawn one is left out (it is not awaiting)."""
    opened = _OPENED.search(text)
    date = opened.group(1) if opened else None
    first: Dict[str, Tuple[Optional[str], str]] = {}
    for para in re.split(r"\n\s*\n", text):
        h = _DATED.search(para) if para.lstrip().startswith("#") else None
        if h:
            date = h.group(1)
        for m in _RID.finditer(para):
            rid = f"R-{m.group(1)}{m.group(2)}"
            if rid not in first:
                first[rid] = (date, para.strip()[:300])
    out = []
    for rid, (d, para) in first.items():
        # the id BEFORE the word is the one withdrawn: "R-6 withdrawn for R-6b"
        # withdraws R-6 and names its successor
        withdrawn = re.search(re.escape(rid) + r"(?![\w-])[^.]{0,40}" + _WITHDRAWN.pattern, text, re.I)
        if not withdrawn:
            out.append(Provisional(rid, "build_order", d, para))
    return sorted(out, key=lambda p: (int(re.sub(r"\D", "", p.id)), p.id))


def _addenda(ledger_text: str) -> List[Tuple[int, str]]:
    parts = _HEADER.split(ledger_text)
    return [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


#: CL-1216 (F35, session A2, 2026-12-11; `research/R-CL1216-addendum-own-date.md`): an addendum's OWN date is the one
#: its title ENDS with, "(session A3, worktree wt-A3, 2026-12-03)". A title quoting an earlier data, ruling or build
#: date first aged its provisional from that date (ADD-1573 read 2012-03-19, age 5,378). Measured on 1,689 addenda:
#: 61 re-dated; consecutive-addendum date inversions fall from 59 to 4. A title without a trailing date keeps the
#: old reading (the first date in the first three lines).
_TRAILING_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})\)?\**\s*$")


def _addendum_date(body: str) -> Optional[str]:
    lines = body.strip().splitlines()
    m = _TRAILING_DATE.search(lines[0]) if lines else None
    if m:
        return m.group(1)
    head = "\n".join(lines[:3])
    m = _ISO.search(head)
    return m.group(0) if m else None


def ledger_provisionals(ledger_text: str, known_ids: Iterable[str] = ()) -> List[Provisional]:
    """Addenda whose RULINGS line MAKES a self-resolution. A line that names
    an R-id the build order already defines is a reference to it, not a
    second provisional."""
    known = set(known_ids)
    seen: Set[str] = set()       # CL-1523: every R-id an earlier addendum already named PROVISIONAL
    out = []
    for n, body in _addenda(ledger_text):
        if n < LEDGER_FROM:
            continue
        m = _RULINGS_LINE.search(body)
        if not m:
            continue
        line = " ".join(m.group(1).split())
        prov = provisional_rids(line)
        new = prov - seen
        seen |= prov
        # CL-1523: the current wording makes a provisional only where it names an R-id PROVISIONAL that no earlier
        # addendum did; a line naming only earlier ones refers to them, so one ruling is presented once
        if not (made_provisional(line) or new):
            continue
        if _ids_in(line) & known:
            continue
        # CL-1562: a provisional the making words made, naming no new R-id beside PROVISIONAL, is settled by the
        # ids it DEFINES; before, it carried none and no ruling of its own ids could settle it (ADD-1159)
        rids = new or defined_rids(line)
        out.append(Provisional(f"ADD-{n}", "ledger", _addendum_date(body), line[:300], standing(body), line,
                               tuple(sorted(rids))))
    return out


#: CL-105: ONE act ratifying every provisional up to a bound. Addendum 1096: "every self-resolved provisional
#: on the ledger through addendum 1095 RATIFIED"; addendum 722's header: "EVERY self-resolved provisional
#: ruling on record RATIFIED ... of 48 addenda from 581 to 712". The bound is the act's own: "through
#: addendum N", else "from A to N", else the act's own number less one
_BLANKET = re.compile(r"\bevery self[- ]resolved provisional\b[^\n]{0,240}?\bratified\b", re.I)
_THROUGH = re.compile(r"\bthrough addendum (\d+)", re.I)
_FROM_TO = re.compile(r"\bfrom (\d+) to (\d+)\b")


def blanket_bounds(ledger_text: str) -> List[Tuple[int, int]]:
    """(the act's addendum, the highest addendum it ratifies) for every blanket ratification on the ledger.
    Read from the act's header line and its RULINGS paragraph only, so a later sentence QUOTING one is not one."""
    out = []
    for n, body in _addenda(ledger_text):
        head = body.strip().splitlines()[0] if body.strip() else ""
        m = _RULINGS_LINE.search(body)
        for text in (head, " ".join(m.group(1).split()) if m else ""):
            if not _BLANKET.search(text):
                continue
            t, ft = _THROUGH.search(text), _FROM_TO.search(text)
            bound = int(t.group(1)) if t else int(ft.group(2)) if ft else n - 1
            out.append((n, min(bound, n - 1)))
            break
    return out


#: how far before a confirm verb the thing it confirms may stand
GOVERN_CHARS = 80
_ADD_REF = re.compile(r"\baddendum (\d+)\b", re.I)


def _governed(window: str, ledger: bool) -> Set[str]:
    """The ids a confirm verb at the END of ``window`` governs: the NEAREST
    reference before it (a range counts as one reference). "RULING R-23
    RESOLVED … under R-24" confirms R-23 and not R-24 — the live case that
    showed a sentence-level match is too coarse."""
    if ledger:
        refs = list(_ADD_REF.finditer(window))
        return {f"ADD-{refs[-1].group(1)}"} if refs else set()
    spans = [(m.start(), m.end()) for m in _RANGE.finditer(window)]
    spans += [(m.start(), m.end()) for m in _RID.finditer(window)
              if not any(a <= m.start() < b for a, b in spans)]
    if not spans:
        return set()
    a, b = max(spans)
    return _ids_in(window[a:b])


def _sentence_hits(text: str, ledger: bool) -> List[Set[str]]:
    """The ids each confirm verb of ``text`` governs, one set per verb, in a sentence with no waiting word."""
    out: List[Set[str]] = []
    for sentence in re.split(r"(?<=[.;])\s+|\n", text):
        if _WAITING.search(sentence):
            continue
        for v in _CONFIRM.finditer(sentence):
            ids = _governed(sentence[max(0, v.start() - GOVERN_CHARS):v.start()], ledger)
            if ids:
                out.append(ids)
    return out


_HITS_CACHE: Dict[Tuple[str, bool], object] = {}


def _confirm_hits(ledger_text: str, ledger: bool):
    """CL-1342 follow-up (F35, session A2, 2026-12-21): the ledger's confirm hits, derived ONCE per ledger text.
    ``confirmed_in_ledger`` re-split the whole ledger for every provisional (147 calls, 55 s of 100 on the live
    ledger, measured 2026-12-21), which put CMD-006's emit past its 120 s limit once L.json read the presentation
    list. For a ledger provisional the hits are kept per addendum: every body but the first begins after the
    newline before its `## Addendum` header, so splitting each body alone gives the sentences of their join."""
    # CL-1495 (F35, session A2, 2026-12-21): keyed on the text itself, not on the salted builtin hash() of it,
    # which the CL-134 census refuses and which two different ledgers could share. A str caches its own hash,
    # and a hit on the same object is an identity check, so this costs no re-read of the ledger.
    key = (ledger_text, ledger)
    if key not in _HITS_CACHE:
        if len(_HITS_CACHE) >= 4:
            _HITS_CACHE.clear()
        _HITS_CACHE[key] = ([(k, _sentence_hits(body, True)) for k, body in _addenda(ledger_text)] if ledger
                            else _sentence_hits(ledger_text, False))
    return _HITS_CACHE[key]


#: CL-1523: the form the ledger records Hussain's word on a structured R-id in: "R-CL768-1 RULED by Hussain, ...",
#: "R-CL244-12 RULED option (A)" (measured: research/cl1523/measure_readers.out). RULED in capitals only, as the
#: ledger writes the status; a negator in the few words before the verb ("never RULED", "not RULED") voids it.
_RID_CONFIRM = re.compile(r"\bRULED\b|\b(?i:confirmed|ratified)\b")
_VERB_NEGATED = re.compile(r"\b(?:not|never|no)\b(?:\W+\w+){0,2}\W*$", re.I)
#: a sentence that says the id is NOT ruled settles nothing, wherever the verb stands (measured on the live
#: ledger, addendum 1182: "R-CL652-2 (PSLV, SPPP, GLTR read as ratified under addendum 137) is presented
#: separately and is not ruled by this note" read R-CL652-2 settled until this, research/cl1523/audit_settles.out)
_NOT_RULED = re.compile(r"\b(?:not|never)\s+(?:yet\s+)?(?:been\s+)?(?:ruled|ratified|confirmed)\b", re.I)
#: a ruling recorded as PART of the question leaves the rest open: "R-CL96-1 RULED in part: ..." (addendum 1717)
_PARTIAL = re.compile(r"\b(?:RULED|ratified|confirmed)\s+(?:in\s+part|partly|for\s+part)\b", re.I)
_RID_HITS_CACHE: Dict[str, List[Tuple[int, Set[str], Set[str]]]] = {}


def _rid_confirm_hits(ledger_text: str) -> List[Tuple[int, Set[str], Set[str]]]:
    """CL-1523: per addendum, (the structured R-ids a ruling verb governs, the R-ids a sentence still holds OPEN).
    Ruled: the NEAREST R-id within GOVERN_CHARS before the verb, in a sentence with no waiting word. Open: an R-id
    named in a sentence with a waiting word or the word PROVISIONAL that no verb there rules ("R-CL77-2 W1b as a
    whole is still PROVISIONAL", addendum 1931, beside its partial ruling). Derived once per ledger text."""
    if ledger_text not in _RID_HITS_CACHE:
        if len(_RID_HITS_CACHE) >= 4:
            _RID_HITS_CACHE.clear()
        out = []
        for k, body in _addenda(ledger_text):
            ids: Set[str] = set()
            held: Set[str] = set()
            for sentence in re.split(r"(?<=[.;])\s+|\n", body):
                if "R-" not in sentence:
                    continue
                if _WAITING.search(sentence) or _NOT_RULED.search(sentence) or _PARTIAL.search(sentence):
                    held |= set(_SRID.findall(sentence))
                    continue
                ruled = _ruled_in(sentence)
                ids |= ruled
                if _PROV_WORD.search(sentence):
                    held |= set(_SRID.findall(sentence)) - ruled
            if ids or held:
                out.append((k, ids, held))
        _RID_HITS_CACHE[ledger_text] = out
    return _RID_HITS_CACHE[ledger_text]


def _ruled_in(sentence: str) -> Set[str]:
    """CL-1523: the R-ids a ruling verb in this sentence governs: the NEAREST R-id within GOVERN_CHARS before it,
    not negated just before the verb, and not with the verb inside a parenthesis opened after that R-id."""
    out: Set[str] = set()
    for v in _RID_CONFIRM.finditer(sentence):
        before = sentence[max(0, v.start() - GOVERN_CHARS):v.start()]
        refs = list(_SRID.finditer(before))
        if not refs or _VERB_NEGATED.search(before):
            continue
        between = before[refs[-1].end():]
        if between.count("(") > between.count(")"):
            continue                      # the verb is inside a parenthesis about something else
        out.add(refs[-1].group(0))
    return out


#: CL-1562: a dated note appended inside an addendum, after its RULINGS line ("*Dated note under addendum 1139,
#: 2026-11-11 (session amos-assistant): R-CL530-1 RATIFIED by Hussain ...*").
_OWN_NOTE = re.compile(r"^\W*Dated (?:note|correction|addition)\b", re.I)
_OWN_CACHE: Dict[str, Tuple[Dict[int, str], Dict[int, Set[str]]]] = {}


def own_note_rulings(ledger_text: str, n: int) -> Set[str]:
    """CL-1562: the R-ids ruled by dated notes inside addendum `n`'s own body, AFTER its RULINGS line, read with
    the same sentence rules as `_rid_confirm_hits` (a waiting, not-ruled or partial sentence holds its ids open,
    and an id held open in any of those notes is not ruled by them). The RULINGS line and the text before it
    are never read here, so a provisional's own words cannot settle it."""
    if ledger_text not in _OWN_CACHE:
        if len(_OWN_CACHE) >= 4:
            _OWN_CACHE.clear()
        _OWN_CACHE[ledger_text] = (dict(_addenda(ledger_text)), {})
    bodies, cache = _OWN_CACHE[ledger_text]
    if n not in cache:
        body = bodies.get(n, "")
        m = _RULINGS_LINE.search(body)
        ruled: Set[str] = set()
        held: Set[str] = set()
        for para in (body[m.end():] if m else "").split("\n"):
            if not _OWN_NOTE.match(para):
                continue
            for sentence in re.split(r"(?<=[.;])\s+", para):
                if "R-" not in sentence:
                    continue
                if _WAITING.search(sentence) or _NOT_RULED.search(sentence) or _PARTIAL.search(sentence):
                    held |= set(_SRID.findall(sentence))
                    continue
                ruled |= _ruled_in(sentence)
        cache[n] = ruled - held
    return cache[n]


def rid_settled(ledger_text: str, rid: str, after: int, own: Iterable[str] = ()) -> bool:
    """CL-1523: is this R-id ruled after addendum `after`, and not held open by any LATER or equal sentence? The
    newest ruling must be strictly newer than the newest open mention; a tie (one addendum that rules part and
    keeps part open, as 1931 does R-CL77-2) reads open, the safe direction for a list that asks.

    CL-1562: `own` names ids ruled by a dated note inside addendum `after` itself (`own_note_rulings`); such a
    ruling stands between `after` and the next addendum, so any later open mention still outranks it."""
    last_ruled = last_open = 0.0
    if rid in set(own):
        last_ruled = after + 0.5
    for k, ids, held in _rid_confirm_hits(ledger_text):
        if k <= after:
            continue
        if rid in ids:
            last_ruled = max(last_ruled, k)
        if rid in held:
            last_open = max(last_open, k)
    return last_ruled > last_open


def confirmed_in_ledger(ledger_text: str, p: Provisional) -> bool:
    """A later sentence confirms it: a past-tense confirm verb whose nearest
    preceding reference (within GOVERN_CHARS) is this provisional, in a
    sentence with no waiting word.

    CL-1523: a provisional that FIRST named R-ids PROVISIONAL is also settled when EVERY one of them reads ruled
    after it (`rid_settled`); one ruled of two leaves it waiting."""
    if p.source == "ledger":
        n = int(p.id.split("-")[1])
        if any(p.id in ids for k, hits in _confirm_hits(ledger_text, True) if k > n for ids in hits):
            return True
        own = own_note_rulings(ledger_text, n) if p.rids else set()     # CL-1562: its own dated notes too
        return bool(p.rids) and all(rid_settled(ledger_text, r, n, own) for r in p.rids)
    return any(p.id in ids for ids in _confirm_hits(ledger_text, False))


def _ticket_state(tickets: Sequence[dict], pid: str) -> Optional[str]:
    """The newest disposition on this provisional, by item id or by the
    ticket's own text naming it; None if never answered."""
    state = None
    for t in tickets:
        if t.get("kind") != "ticket":
            continue
        text = " ".join(str(t.get(k) or "") for k in ("item", "title", "waits_on", "formulation"))
        named = t.get("item") == pid or (pid.startswith("R-") and pid in _ids_in(text))
        if named:
            state = t.get("disposition")
    return state


def _visible(queue_items: Sequence[object], pid: str) -> bool:
    for it in queue_items:
        if getattr(it, "id", None) == pid:
            return True
        text = " ".join(str(getattr(it, k, "") or "") for k in ("title", "waits_on", "proposed"))
        if pid.startswith("R-") and pid in _ids_in(text):
            return True
    return False


def _age(made_on: Optional[str], run_on: str) -> Optional[int]:
    if not made_on:
        return None
    return (_dt.date.fromisoformat(run_on) - _dt.date.fromisoformat(made_on)).days


def assess(run_on: str, *, build_order_text: str, ledger_text: str,
           queue_items: Sequence[object], tickets: Sequence[dict],
           presented: Optional[Set[str]] = None) -> dict:
    bo = build_order_provisionals(build_order_text)
    led = ledger_provisionals(ledger_text, [p.id for p in bo])
    blankets = blanket_bounds(ledger_text)
    rows = []
    for p in bo + led:
        state = _ticket_state(tickets, p.id)
        n = int(p.id.split("-")[1]) if p.source == "ledger" else None
        settled = state in ("ACCEPT_DEFAULT", "OTHER", "ALREADY_RULED", "SESSION") \
            or (n is not None and any(n <= bound < act for act, bound in blankets)) \
            or confirmed_in_ledger(ledger_text, p)
        # CL-105 (addendum 718): on the generated presentation list (rulings.presentation_list) is in front of
        # the assistant without being asked on the phone. `presented` is that list's ids, READ, so an item the
        # list drops is invisible here; without it (a pure call) the list's own rule stands in
        on_list = (p.id in presented) if presented is not None else p.standing == IN_FORCE
        rows.append({"id": p.id, "source": p.source, "made_on": p.made_on,
                     "age_days": _age(p.made_on, run_on), "ticket": state, "standing": p.standing, "text": p.text,
                     "settled": settled, "visible": settled or on_list or _visible(queue_items, p.id),
                     "halt_classes": sorted(halt_classes_of(p.ruling_text or p.text))})
    waiting = [r for r in rows if not r["settled"]]
    invisible = [r for r in waiting if not r["visible"]]
    untested = [r for r in waiting if r["standing"] != IN_FORCE]
    answered = [r for r in rows if r["ticket"] in ("ACCEPT_DEFAULT", "OTHER")]
    overturned = [r for r in answered if r["ticket"] == "OTHER"]
    return {"rows": rows, "waiting": waiting, "invisible": invisible, "untested": untested,
            "answered": len(answered), "overturned": len(overturned)}


class HaltListUnavailable(RuntimeError):
    """X24's HALT list could not be read as ratified: the leg says so and grades nothing."""


def halt_list(path: Optional[str] = None) -> Tuple[int, ...]:
    """CL-824: the ids of `halt_classes` in X24's ratified file. Refused unless they are exactly the keyword
    reader's ids (1-8): a re-ratified list with a class the reader cannot see would be read silently short."""
    p = path or DELEGATION_PATH
    try:
        import yaml
        with open(p, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
    except OSError as e:
        raise HaltListUnavailable(f"{p} unreadable ({type(e).__name__})") from e
    except Exception as e:                                   # a YAML error of any kind
        raise HaltListUnavailable(f"{p} does not parse ({type(e).__name__})") from e
    hc = (doc or {}).get("halt_classes") if isinstance(doc, dict) else None
    ids = tuple(sorted(c.get("id") for c in hc if isinstance(c, dict))) if isinstance(hc, list) else ()
    if ids != tuple(sorted(HALT_KEYWORDS)):
        raise HaltListUnavailable(f"{p}: halt_classes ids {list(ids)} are not the keyword reader's 1-8")
    return ids


def interval_facts(path: Optional[str] = None) -> dict:
    """CL-824: what the receipt reads from X24's ratified file. Never raises: a failed read is carried as its
    reason, so the receipt says UNREADABLE instead of crashing the nightly or printing a fallback."""
    from adaptive_apex.alerts import rulings as _r
    out = {"path": path or DELEGATION_PATH, "halt": None, "halt_error": "", "k": None, "k_error": "",
           "cadence": None}
    try:
        out["halt"] = halt_list(path)
    except HaltListUnavailable as e:
        out["halt_error"] = str(e)
    try:
        out["k"] = _r.capacity_k(path)
    except _r.CapacityUnavailable as e:
        out["k_error"] = str(e)
    if out["k"] is not None:
        try:
            import yaml
            with open(out["path"], encoding="utf-8") as fh:
                c = ((yaml.safe_load(fh) or {}).get("sitting") or {}).get("cadence_days")
            out["cadence"] = c if isinstance(c, int) and not isinstance(c, bool) and c >= 1 else None
        except Exception:                                    # the cadence is reported, never a decision input
            out["cadence"] = None
    return out


def _interval_text(a: dict, facts: Optional[dict]) -> str:
    """CL-824: the HALT-class leg and the sitting cap, as read. Reported, never graded (R-CL824-1)."""
    if facts is None:
        return "HALT list and sitting cap: not read by this call (interval_facts not passed)"
    w = a["waiting"]
    if facts["halt"] is None:
        halt = f"HALT list: UNREADABLE — {facts['halt_error']}"
    else:
        named = [r for r in w if set(r.get("halt_classes", ())) & RULED_NEVER]
        other = [r for r in w if r.get("halt_classes") and r not in named]
        halt = (f"HALT list: {len(facts['halt'])} classes (X24, ratified 2026-10-06, addendum 602) || HALT-class "
                f"leg, REPORTED NOT GRADED (keyword reader, grade D; hand-read 2026-11-19 wrong on 4-7 of 9; "
                f"R-CL824-1): {len(named)} of {len(w)} waiting provisionals hit a never-graduate class "
                f"{sorted(RULED_NEVER)}"
                + (": " + ", ".join(f"{r['id']} {r['halt_classes']}" for r in named[:30]) if named else "")
                + f"; {len(other)} hit only classes 4, 5, 7 or 8")
    if facts["k"] is None:
        cap = f"sitting cap K: UNREADABLE — {facts['k_error']}"
    else:
        n, k = len(w), facts["k"]
        cad = f" at a cadence of {facts['cadence']} day(s)" if facts["cadence"] else ""
        cap = (f"sitting cap K = {k} (X24, ratified): {n} waiting need {-(-n // k)} sittings{cad} "
               f"if nothing new arrives")
    return f"{halt} || {cap}"


def _fmt(r: dict) -> str:
    age = f"{r['age_days']}d" if r["age_days"] is not None else "undated"
    return f"{r['id']} {age}"


def receipt_from(run_on: str, a: dict, shadow: bool = False, interval: Optional[dict] = None) -> CheckReceipt:
    w, inv = a["waiting"], a["invisible"]
    ages = [r["age_days"] for r in w if r["age_days"] is not None]
    oldest = f"oldest {max(ages)} days" if ages else "no dated provisional"
    rate = (f"overturn {a['overturned']} of {a['answered']} answered"
            if a["answered"] else "overturn rate UNMEASURED — no provisional answered at a sitting yet")
    if inv:     # the question is what the sitting can SEE; UNTESTED ones are named below, not graded (CL-105)
        outcome = "AMBER"
        head = (f"{len(inv)} of {len(w)} provisionals awaiting confirm are INVISIBLE to the sitting "
                f"({oldest}): " + ", ".join(_fmt(r) for r in inv[:30])
                + (f", +{len(inv) - 30} more" if len(inv) > 30 else ""))
    else:
        outcome = "GREEN"
        head = f"{len(w)} provisionals awaiting confirm, every one in front of the sitting ({oldest})"
    shown = [r for r in w if r.get("standing") == IN_FORCE]
    un = a.get("untested", [])
    head += (f" || {len(shown)} IN FORCE on the presentation list (addendum 718); {len(un)} UNTESTED, asked, "
             f"their sessions owe the break test" + (": " + ", ".join(_fmt(r) for r in un[:30]) if un else ""))
    detail = f"{head} || {rate} || {_interval_text(a, interval)}"     # CL-824: read, not "unratified"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it "
                                      "would read AMBER: " + detail)
    note =(f"vault {BUILD_ORDER_REL}; MILESTONE_LEDGER.md from addendum {LEDGER_FROM}; "
            f"the sitting's queue and tickets (adaptive_apex/alerts/rulings.py); "
            f"{interval['path'] if interval else 'config/delegation_interval.yaml (not read by this call)'}")
    return _receipt(run_on, outcome, note, detail)


def interval_receipt(run_on: str, repo: str = ".", vault: Optional[str] = None,
                     shadow: bool = False) -> CheckReceipt:
    vault = vault or DEFAULT_VAULT
    bo_path = os.path.join(vault, BUILD_ORDER_REL)
    led_path = os.path.join(repo, "MILESTONE_LEDGER.md")
    if not os.path.exists(bo_path) or not os.path.exists(led_path):
        return _receipt(run_on, "SKIPPED", f"{bo_path}; {led_path}",
                        f"a record is absent: {'build order' if not os.path.exists(bo_path) else 'ledger'}")
    from adaptive_apex.alerts import rulings as _r
    a = assess(run_on,
               build_order_text=open(bo_path, encoding="utf-8", errors="replace").read(),
               ledger_text=open(led_path, encoding="utf-8", errors="replace").read(),
               queue_items=_r.queue(repo, vault, exclude_ticketed=False),
               tickets=_r.tickets(repo),
               presented={p["id"] for p in _r.presentation_list(repo, vault, run_on=run_on)})
    return receipt_from(run_on, a, shadow=shadow, interval=interval_facts())
