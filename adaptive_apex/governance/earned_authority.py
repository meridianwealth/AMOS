"""Earned authority: which narrow classes of decision engineering may take and inform after (CL-684, F168).

THE RULING. Hussain, 2026-11-16, "yes" to R-CL684-1 (ledger note under addendum 1250, 393c3618), with the
count bar at 30: run `config/delegation_interval.yaml`'s OWN earned-authority route, per function. A narrow
sub-class graduates to "engineering acts and informs after" only when
  (i)   he has ruled on it at least 30 times (the file's own floor: skill "reads UNMEASURED below 30");
  (ii)  none of those rulings overturned or redirected engineering's recommendation;
  (iii) the act is reversible inside the repository;
and the record was made in SHADOW (a written recommendation before his ruling). A graduated class keeps a
random 1-in-5 audit in his sitting, and the FIRST change of a recommendation returns it to review. Money,
venue orders, universe and compliance, and external sends never graduate, whatever their record.

THE GAP THIS CLOSES (R3). The file has said since 2026-10-06 that a class "may be delegated once its record
was made in shadow", and no code read that clause: no class record was counted, no graduation could be
entered or refused, and no audit was drawn. So every non-HALT decision reached him one at a time with no
route out, however often he had accepted its kind.

WHAT THIS DOES THAT A CHECK WOULD NOT. It reads his whole ruled record, not a sample; it refuses an
illegal graduation in the file itself (a never-graduate class, a missing reversibility declaration), so a
bad edit delegates nothing instead of delegating wrongly; and a graduated class returns to review on its own
record, without anyone having to notice the overturn.

WHAT IT IS NOT. Graduation is HIS act: this module never adds a class. `standing` reports a class as
ELIGIBLE to be put to him, never as graduated. Classing a decision into a HALT class is by keyword, grade D
(research/R-F168-trading-first.md section 1 measured it the same way): a keyword is not a reading. The
keywords are deliberately wide, which errs toward MORE classes per item, and an item in several classes, or
in any never-graduate class, is asked. An answer that is not a plain accept (a single option letter, "yes
with two conditions", a question back) counts as UNREAD and blocks graduation until a person reads it,
because the file's own rule is "ambiguity: HALT".

Pure: no clock, no randomness (the audit draw is sha256 of a salt and the item id), files injectable.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

DELEGATION_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                               "config", "delegation_interval.yaml")

#: The ruling's never-graduate classes, by HALT id: money, a venue order, universe or compliance, an
#: external send. The file carries the same list; the loader refuses a file whose list drops any of these,
#: because the ruling says "whatever their record" and a file edit is not a ruling.
RULED_NEVER = frozenset({1, 2, 3, 6})

#: HALT-class keywords, grade D (one reading of the reason text, not a classification by a person). Wide on
#: purpose: a false hit adds a class, which can only make an item MORE likely to be asked.
HALT_KEYWORDS: Dict[int, re.Pattern] = {
    1: re.compile(r"\b(money|capital|allocat\w*|kelly|sizing|position size|entitlement|fraction|spend)\b", re.I),
    2: re.compile(r"\b(venue|broker|ibkr|kraken|order|orders|fill|fills|live trading|execution)\b", re.I),
    3: re.compile(r"\b(universe|sharia|compliance|compliant|halal|screen(?:ed|ing)?|admit\w*|eligib\w*)\b", re.I),
    4: re.compile(r"§\s?51|§\s?46\.3|46\.3|\b(amend\w*|architecture|gate|threshold|pre-?regist\w*|scenario|criterion|check)\b", re.I),
    5: re.compile(r"\b(append-only|rewrite|retire|delete\w*|strike|vintage)\b", re.I),
    6: re.compile(r"\b(telegram|external|e-?mail|publish\w*|send|sends|notify|message to)\b", re.I),
    7: re.compile(r"\b(number|figure|bar|bps|cost|parameter|window|floor|cap|bound|rate|threshold|alpha|q 0\.\d+)\b", re.I),
    8: re.compile(r"\b(bulk|renumber\w*|mechanical|across records|whole-file|pattern edit)\b", re.I),
}

#: A PLAIN accept of the recommendation: the whole answer is an agreement and nothing else.
_ACCEPT = re.compile(
    r"^\W*(?:yes|yees|yep|ok(?:ay)?|sure|agreed?|approved?|approve as recommended|confirm(?:ed)?|ratified|"
    r"go ahead|do it|recommendation (?:is )?(?:taken|accepted|ratified|approved)(?: and ruling given)?|"
    r"[A-Za-z0-9-]+'s recommendation is accepted|ratify(?:ing)? (?:it|all)|as recommended)\W*$", re.I)
#: Every word of the answer is agreement or a pointer to the item ("okay. approved", "your recommendation is
#: ratified", "yes for cl 481"). Measured 2026-11-17: these were read UNREAD by the phrase list alone. An
#: option letter ("a", "adopt d") is NOT here: which option was recommended is not in the answer.
_AGREEMENT_WORDS = frozenset(
    "yes yees yep ok okay sure agreed agree approved approve accepted accept recommendation recommendations "
    "recommended taken taking take your the is are all on and ruling given ratified ratify confirmed confirm "
    "as go ahead do it for cl".split())


def _all_agreement(w: str) -> bool:
    words = re.findall(r"[a-z]+|\d+", w.lower())
    return bool(words) and any(x in ("yes", "yees", "okay", "ok", "approved", "accepted", "ratified", "taken",
                                     "taking", "confirmed", "recommended") for x in words) \
        and all(x in _AGREEMENT_WORDS or x.isdigit() for x in words)


#: The option he picked is the one the record itself marked recommended: an accept. Read on the quoted
#: option text only ("(1) ... (recommended; ...)", measured on CL-686).
_PICKED_RECOMMENDED = re.compile(r"^\W*\(?[0-9a-z]\)?\s.*\(recommended\b", re.I | re.S)
#: Words that REDIRECT the recommendation. A hit anywhere makes the answer a change. Measured 2026-11-17 on
#: the 111 ruled rows: the wider list (no, not, but) read "yes. but who displays that headline?" (CL-685) and
#: "yes. and for the part where the market offers no edge" (CL-683) as changes; both are an accept with a
#: remark, which reads UNREAD (a person reads it), never ACCEPT.
_CHANGE = re.compile(r"\b(instead|switch\w*|reject\w*|shouldn'?t|shouldnt|don'?t|overturn\w*|retire|rather than|"
                     r"change it)\b", re.I)

ACCEPT, CHANGE, UNREAD = "ACCEPT", "CHANGE", "UNREAD"
NEVER, UNMEASURED, NOT_ELIGIBLE, NEEDS_READING, ELIGIBLE = (
    "NEVER", "UNMEASURED", "NOT_ELIGIBLE", "NEEDS_READING", "ELIGIBLE")
GRADUATED, RETURNED = "GRADUATED", "RETURNED"
NONE_CLASS = "none"


class SpecUnavailable(RuntimeError):
    """The earned-authority block could not be read as ruled: NOTHING is delegated, and the reason is said."""


@dataclass(frozen=True)
class Graduated:
    id: str
    halt_class: Optional[int]
    pattern: str
    since: str
    ruled: str

    def matches(self, text: str) -> bool:
        return bool(re.search(self.pattern, text or "", re.I))


@dataclass(frozen=True)
class Spec:
    min_rulings: int
    changes_allowed: int
    never: frozenset
    audit_one_in: int
    salt: str
    graduated: Tuple[Graduated, ...] = ()


@dataclass(frozen=True)
class Decision:
    """One ruling of his on the record: the row, the text it was about, and his words."""
    id: str
    text: str
    his_words: str
    day: str = ""


@dataclass(frozen=True)
class Standing:
    klass: str            # "1".."8" or "none" (a HALT id as text), or a graduated entry's id
    verdict: str
    ruled: int
    accepts: int
    changes: Tuple[str, ...]
    unread: Tuple[str, ...]
    why: str


# ------------------------------------------------------------------ the file --

def load_spec(path: Optional[str] = None) -> Spec:
    """`earned_authority.graduation`, `.audit` and `.graduated` from the operator's file, as ruled.

    Refuses (`SpecUnavailable`) on a missing or unparseable file, a bar below the ruled 30, a nonzero change
    allowance, a never-graduate list that drops any ruled class, an audit rate below 2, or a graduated entry
    that sits in a never-graduate class, lacks `reversible_in_repo: true`, or carries a pattern that does
    not compile. Never a default: a fallback would be a number of this module's own."""
    p = path or DELEGATION_PATH
    try:
        import yaml
        with open(p, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
    except OSError as e:
        raise SpecUnavailable(f"{p} unreadable ({type(e).__name__})") from e
    except Exception as e:
        raise SpecUnavailable(f"{p} does not parse ({type(e).__name__})") from e
    ea = (doc or {}).get("earned_authority") if isinstance(doc, dict) else None
    g = (ea or {}).get("graduation") if isinstance(ea, dict) else None
    a = (ea or {}).get("audit") if isinstance(ea, dict) else None
    if not isinstance(g, dict) or not isinstance(a, dict):
        raise SpecUnavailable(f"{p}: earned_authority.graduation or .audit is missing")
    bar, allowed = g.get("min_rulings"), g.get("changes_allowed")
    if isinstance(bar, bool) or not isinstance(bar, int) or bar < 30:
        raise SpecUnavailable(f"{p}: graduation.min_rulings is {bar!r}; R-CL684-1 ruled 30")
    if allowed != 0 or isinstance(allowed, bool):
        raise SpecUnavailable(f"{p}: graduation.changes_allowed is {allowed!r}; R-CL684-1 ruled none")
    never = g.get("never_graduate")
    if not isinstance(never, list) or not RULED_NEVER <= set(never):
        raise SpecUnavailable(f"{p}: graduation.never_graduate is {never!r}; it must hold {sorted(RULED_NEVER)}")
    one_in, salt = a.get("one_in"), a.get("salt")
    if isinstance(one_in, bool) or not isinstance(one_in, int) or one_in < 2 or not isinstance(salt, str) or not salt:
        raise SpecUnavailable(f"{p}: audit.one_in {one_in!r} / audit.salt {salt!r} is not a ruled audit")
    entries = ea.get("graduated")
    if entries is None:
        entries = []
    if not isinstance(entries, list):
        raise SpecUnavailable(f"{p}: earned_authority.graduated is {type(entries).__name__}, not a list")
    out: List[Graduated] = []
    for e in entries:
        if not isinstance(e, dict) or not e.get("id") or not e.get("pattern"):
            raise SpecUnavailable(f"{p}: graduated entry {e!r} lacks id or pattern")
        hc = e.get("halt_class")
        if hc is not None and (isinstance(hc, bool) or not isinstance(hc, int) or not 1 <= hc <= 8):
            raise SpecUnavailable(f"{p}: graduated {e['id']!r} halt_class {hc!r} is not 1-8 or null")
        if hc in set(never):
            raise SpecUnavailable(f"{p}: graduated {e['id']!r} is in never-graduate class {hc}")
        if e.get("reversible_in_repo") is not True:
            raise SpecUnavailable(f"{p}: graduated {e['id']!r} does not declare reversible_in_repo: true")
        try:
            re.compile(str(e["pattern"]))
        except re.error as err:
            raise SpecUnavailable(f"{p}: graduated {e['id']!r} pattern does not compile ({err})") from err
        out.append(Graduated(id=str(e["id"]), halt_class=hc, pattern=str(e["pattern"]),
                             since=str(e.get("since") or ""), ruled=str(e.get("ruled") or "")))
    return Spec(min_rulings=bar, changes_allowed=0, never=frozenset(never), audit_one_in=one_in, salt=salt,
                graduated=tuple(out))


# ------------------------------------------------------------- the reading --

def halt_classes_of(text: str) -> frozenset:
    """The HALT ids whose keywords the text hits (grade D); empty means "none of 1-8"."""
    return frozenset(k for k, rx in HALT_KEYWORDS.items() if rx.search(text or ""))


def answer_kind(his_words: str) -> str:
    """ACCEPT only for a plain agreement; CHANGE on a changing word; anything else UNREAD (ambiguity: HALT)."""
    w = (his_words or "").strip()
    if not w:
        return UNREAD
    if _ACCEPT.match(w) or _all_agreement(w):
        return ACCEPT
    if _CHANGE.search(w):
        return CHANGE
    if _PICKED_RECOMMENDED.match(w):
        return ACCEPT
    return UNREAD


_QUOTE = re.compile(r'"([^"\n]{1,600})"|“([^”\n]{1,600})”')


def his_ruling(seg: str) -> bool:
    """Whether one dated disposition records a ruling of HIS (CL-1158). Read as `rulings.ruling_cell` reads a
    disposition, on the cell's OWN words (a quotation is his words, never the cell's claim) before any
    DEFERRED occasion: a RULED word, and no self-resolved or provisional word. A partly-owed ruling ("RULED:
    "yes"; q2 still open") is still a ruling he gave, so `ruling_cell`'s still-open clause does not apply."""
    from adaptive_apex.alerts import rulings as RL      # call-time import: rulings imports this module
    own = RL._QUOTED.sub('"…"', seg or "").partition(RL.DEFERRED_WORDS)[0]
    return bool(RL._RULED_WORD.search(own)) and not RL._PROVISIONAL_WORD.search(own)


def decisions_from_vault(vault: Optional[str] = None) -> List[Decision]:
    """EVERY dated ruling of his on the fault log, oldest first within a row: one Decision per disposition
    `his_ruling` reads, with that disposition's first quotation as his words and its first date as its day.
    A disposition with no quotation gives an empty answer, which reads UNREAD: an unquoted ruling is not
    evidence of what he said.

    ~~Every fault-log row whose ruling cell reads RULED (or DEFERRED), with the first quotation in its
    NEWEST ruling disposition as his words~~ *(struck 2026-12-11, F168 / CL-1158, session A12:)* that kept
    one ruling per row, so a CHANGE followed by a later ruling on the same row never reached graduation's
    clause (ii), separate questions ruled apart counted once, and a row whose lead was later written `no`
    lost every ruling on it. Measured on the vault working copy 2026-12-11: of 201 dispositions carrying a
    RULED word, the newest-only reader read 157 and this reads 199, every one of the 157 among them; the two
    left out are a session's provisional note citing another row's ruling (CL-978) and an undated fragment
    whose only RULED word is inside a quotation (CL-30), neither read before
    (research/R-CL1158-every-ruling-read.md). `Decision.id` is the ROW, so several decisions may share it; a
    consumer that needs one per row groups by it."""
    from adaptive_apex.alerts import rulings as RL      # call-time import: rulings imports this module
    out: List[Decision] = []
    for c in RL._fault_rows(vault or RL.DEFAULT_VAULT):
        _lead, _head, disp = RL._lead_parts(c[7])
        rid, text = c[0].strip("| *"), " ".join([c[1], c[7]])
        for seg in disp:
            if not his_ruling(seg):
                continue
            q = [x or y for x, y in _QUOTE.findall(seg)]
            day = (re.search(r"\b(20\d\d-\d\d-\d\d)\b", seg) or [None, ""])[1]
            out.append(Decision(id=rid, text=text, his_words=q[0] if q else "", day=day))
    return out


def _standing(klass: str, ds: Sequence[Decision], spec: Spec, never: bool) -> Standing:
    kinds = [(d, answer_kind(d.his_words)) for d in ds]
    acc = sum(1 for _d, k in kinds if k == ACCEPT)
    ch = tuple(d.id for d, k in kinds if k == CHANGE)
    un = tuple(d.id for d, k in kinds if k == UNREAD)
    n = len(ds)
    if never:
        v, why = NEVER, "money, venue, universe/compliance or an external send: never graduates (R-CL684-1)"
    elif ch:
        v, why = NOT_ELIGIBLE, f"{len(ch)} ruling(s) changed the recommendation: {', '.join(ch[:5])}"
    elif n < spec.min_rulings:
        v, why = UNMEASURED, f"{n} of {spec.min_rulings} rulings"
    elif un:
        v, why = NEEDS_READING, f"{len(un)} answer(s) are not a plain accept and need reading: {', '.join(un[:5])}"
    else:
        v, why = ELIGIBLE, f"{n} rulings, all plain accepts: may be PUT TO HIM to graduate a narrow function"
    return Standing(klass=klass, verdict=v, ruled=n, accepts=acc, changes=ch, unread=un, why=why)


def standing(decisions: Sequence[Decision], spec: Spec) -> List[Standing]:
    """Per HALT class (and "none"), the record's standing against the ruled bar. A decision counts in every
    class its text hits."""
    by: Dict[str, List[Decision]] = {str(k): [] for k in sorted(HALT_KEYWORDS)}
    by[NONE_CLASS] = []
    for d in decisions:
        hit = halt_classes_of(d.text)
        for k in (sorted(hit) or [NONE_CLASS]):
            by[str(k)].append(d)
    return [_standing(k, ds, spec, k != NONE_CLASS and int(k) in spec.never) for k, ds in by.items()]


def graduated_standing(g: Graduated, decisions: Sequence[Decision], spec: Spec) -> Standing:
    """A graduated entry stands until the FIRST change of a recommendation in its own class on or after
    `since`; then it is RETURNED to review (the file's demotion rule), with no edit needed to say so."""
    mine = [d for d in decisions if g.matches(d.text) and (not g.since or not d.day or d.day >= g.since)]
    ch = tuple(d.id for d in mine if answer_kind(d.his_words) == CHANGE)
    if ch:
        return Standing(g.id, RETURNED, len(mine), len(mine) - len(ch), ch, (),
                        f"returned to review: {', '.join(ch[:5])} changed the recommendation")
    return Standing(g.id, GRADUATED, len(mine), len(mine), (), (), f"graduated {g.since} ({g.ruled})")


def audit_drawn(item_id: str, spec: Spec) -> bool:
    """The 1-in-N audit: fixed per item by sha256(salt + id), so neither the agent nor a clock picks it."""
    h = hashlib.sha256((spec.salt + "\x00" + str(item_id)).encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") % spec.audit_one_in == 0


def route(item_id: str, text: str, *, one_way: bool, spec: Optional[Spec],
          decisions: Sequence[Decision]) -> Tuple[str, str]:
    """("ask", why) or ("inform_after", entry id) for one queued item.

    Asked unless ALL hold: the spec loaded; the item is not one-way (criterion iii); it sits in no
    never-graduate class and in at most one HALT class (ambiguity: HALT); exactly one graduated entry
    matches it, of that class, and still stands on its record; and the audit did not draw it."""
    if spec is None:
        return "ask", "earned authority unreadable: nothing is delegated"
    if not spec.graduated:
        return "ask", "no class is graduated"
    if one_way:
        return "ask", "one-way: not reversible inside the repository"
    hit = halt_classes_of(text)
    if hit & spec.never:
        return "ask", f"in never-graduate class {sorted(hit & spec.never)}"
    if len(hit) > 1:
        return "ask", f"in {len(hit)} HALT classes {sorted(hit)}: ambiguity is a HALT"
    klass = next(iter(hit), None)
    ms = [g for g in spec.graduated if g.matches(text) and g.halt_class == klass]
    if len(ms) != 1:
        return "ask", ("no graduated class matches" if not ms else f"{len(ms)} graduated classes match: ambiguity")
    g = ms[0]
    if graduated_standing(g, decisions, spec).verdict != GRADUATED:
        return "ask", f"{g.id} was returned to review by its own record"
    if audit_drawn(item_id, spec):
        return "ask", f"{g.id}: drawn for the 1-in-{spec.audit_one_in} audit"
    return "inform_after", g.id


def report_lines(decisions: Sequence[Decision], spec: Optional[Spec]) -> List[str]:
    """The sitting's view: graduated classes and how near each HALT class is. A zero is not a refusal of
    delegation; it is a record not yet long enough."""
    if spec is None:
        return ["earned authority: UNREADABLE, nothing is delegated"]
    rows = standing(decisions, spec)
    open_ = [s for s in rows if s.verdict != NEVER]
    near = max(open_, key=lambda s: (s.verdict == ELIGIBLE, s.verdict == NEEDS_READING, s.ruled), default=None)
    grads = [graduated_standing(g, decisions, spec) for g in spec.graduated]
    head = (", ".join(f"{s.klass} {s.verdict}" for s in grads) if grads else "no class graduated")
    lines = [f"earned authority (R-CL684-1, bar {spec.min_rulings}): {head}"]
    if near is not None:
        lines.append(f"nearest: class {near.klass} {near.verdict}, {near.why}")
    return lines
