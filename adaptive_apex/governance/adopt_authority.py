r"""WHO MAY ADOPT — the authority an adopt or rollback stands on, the gate
verdict it was built with, and the record of both. F109 / CL-367, option (A)
as RULED by Hussain (ledger addendum 874, "recommendation taken").

THE GAP, NAMED BEFORE THE BUILD (R3). `tools/release.py adopt` makes a release
the code every standing loop runs. Before this fold:
- `--by` was free text, so the record of who authorised a live code change was
  any string (the one real adopt reads `"by": "Hussain"`);
- the gate verdict `adopt` checked was read from `RELEASE.json` INSIDE the
  release folder, outside its manifest, which any session can edit to read PASS;
- `--interim` adopted a release whose gate did not pass, with no authority;
- nothing outside the state file recorded an adopt, and nothing at night read
  one. Every session and every loop runs as the same Windows account, so an
  access rule cannot tell them apart (research/SPLIT-backup-and-account.md §2).

WHAT THIS DOES — the three compensations, each in its honest form
(research/R-F109-adopt-authority.md carries the evidence for every choice):
(1) AUTHORITY. `resolve` reads an `--by` token against the COMMITTED ledger
    (HEAD of the live root, never the working copy: the dated, git-tracked
    entry is the record of a ruling, CLAUDE.md) and the rulings tickets:
      ADD-N     addendum N records a ruling by Hussain with his words quoted;
      R-...-n   a ruling id named in a RULINGS segment or a dated note that
                says Hussain RULED or RATIFIED it — struck text, a negated verb
                ("None ruled by Hussain"), a partial or provisional segment and
                an id only ASKED of him never resolve; ranges (`R-F66b-1..4`,
                `R-F105-1 to R-F105-5`) are expanded;
      RT-n      an un-reversed, un-superseded ticket whose disposition approves.
    And the authority must be BOUND to the act: its addendum (or ticket text)
    names the release id or the commit. A ruling about something else, or about
    another release, is UNBOUND and refused — a valid approval reused for a
    different artefact is the replay the literature names (in-toto; TUF).
(2) THE VERDICT AT BUILD. `record_build` appends the stamp's digest — the
    whole stamp, gate readings included, canonical JSON — to the release-acts
    chain the moment the build writes its last stamp field. `check_adopt`
    refuses a stamp whose digest differs, and a release with no build record
    (built before this fold, or by hand): rebuild it from its commit.
(3) THE RECORD. Every build, adopt and rollback is a row on a hash chain
    (`data/governance/release_acts.jsonl`, the receipt chain's own format and
    verifier, `adaptive_apex/reporting/receipts.py`, on its own file under a
    lock — the shared receipt chain's `append` is unlocked, and a lost race
    there would refuse every later fill receipt). The first row is a GENESIS
    that freezes the history and the stamps as they stood. The nightly
    (`adaptive_apex/health/release_authority.py`) reads the chain against the
    state, the junction and the stamps.

WHAT IT DOES NOT DO. It prevents nothing a session that ignores the tools can
do: the state file, the stamp, the chain and the ledger are all writable by the
one account. What changes is that a bypass leaves a contradiction the nightly
names, and a consistent forgery must rewrite an UNSIGNED chain before the next
night anchors its head. That is the ruled known gap — detected, not prevented.
A rollback is never refused on authority (break-glass): it is recorded and
named. Determinism: dates are threaded in; nothing reads a clock.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ACTS_REL = os.path.join("data", "governance", "release_acts.jsonl")
LEDGER_NAME = "MILESTONE_LEDGER.md"

#: chain row kinds
GENESIS, BUILD, ADOPT, ROLLBACK = ("release_genesis", "release_build", "release_adopt",
                                   "release_rollback")

#: authority readings — words, not booleans
AUTHORISED = "AUTHORISED"     # resolves, and names this release
UNBOUND = "UNBOUND"           # resolves to a ruling that does not name this release
UNRESOLVED = "UNRESOLVED"     # an id the committed record does not rule
FREE_TEXT = "FREE_TEXT"       # not an id at all
ABSENT = "ABSENT"             # no authority given (a library call, a pre-F109 act)

#: ticket dispositions that are the owner's yes (`adaptive_apex/alerts/rulings.py`
#: DISPOSITIONS); DEFER, ALREADY_RULED and SESSION authorise nothing by themselves
APPROVING_DISPOSITIONS = ("ACCEPT_DEFAULT", "OTHER")

_TOKEN_ADD = re.compile(r"^ADD-(\d+)$")
_TOKEN_RT = re.compile(r"^RT-\d+$")
_TOKEN_R = re.compile(r"^R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+$")
_ID = re.compile(r"\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")
_RANGE = re.compile(r"\b(R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)-(\d+)(?:\.\.|\s+to\s+\1-)(\d+)\b")
_STRUCK = re.compile(r"~~.*?~~", re.S)
#: Whether a ruled-by verb is negated, hypothetical or struck is read by ONE reader, the clause
#: reader `ruling_record.is_ruled_segment` / `verb_negated` (CL-394), which `ruled_segments` and
#: `note_rulings` apply before this module sees a segment. This module carried its own `_NEG`
#: guard until CL-406 (2026-10-27): a twenty-character window that refused real rulings the clause
#: reader keeps ("not only ... but RATIFIED", a content negation behind a dash) and caught nothing
#: the clause reader misses (`scripts/mc_cl406_adopt_negation.py`; `research/R-CL406-adopt-negation.md`).
_PLAIN_QUOTE = re.compile(r'"([^"\n]{1,200})"')
_RELEASE_ID = re.compile(r"^r\d{8}-[0-9a-f]{7}$")
#: a range wider than this is a typo or prose, never expanded (the widest ruled
#: range on the committed ledger is 8, `R-F86-1..8`; chosen a priori above it)
MAX_RANGE = 20


# ------------------------------------------------------------ digests
def canonical(obj) -> bytes:
    """The receipt chain's canonical form (sorted keys, compact, ASCII)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def stamp_digest(stamp: Optional[dict]) -> Optional[str]:
    """sha256 of the WHOLE stamp: a changed gate status, a changed failure
    list or a changed environment record each move it."""
    return None if stamp is None else hashlib.sha256(canonical(stamp)).hexdigest()


def history_digest(history: Sequence[dict]) -> str:
    return hashlib.sha256(canonical(list(history))).hexdigest()


# ------------------------------------------------------------ the committed record
def committed_ledger(git_root) -> Optional[str]:
    """`MILESTONE_LEDGER.md` at HEAD of `git_root`, or None when git cannot answer."""
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(git_root), "show", f"HEAD:{LEDGER_NAME}"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", errors="replace")


@dataclass
class Ruling:
    id: str
    addendum: int
    segment: str
    quote: str
    source: str            # RULINGS or NOTEk


def _ids_in(text: str) -> List[str]:
    out = list(dict.fromkeys(m.group(0) for m in _ID.finditer(text)))
    for m in _RANGE.finditer(text):
        a, b = int(m.group(2)), int(m.group(3))
        if 0 < b - a <= MAX_RANGE:
            out.extend(f"{m.group(1)}-{k}" for k in range(a, b + 1))
    return list(dict.fromkeys(out))


#: CL-1047 (F203, session A2, 2026-12-03): a ruled-by verb in a sentence, any case ("Not ruled here").
_RULED_WORD = re.compile(r"\b(?:ruled|ratified)\b", re.I)
#: a numbered item that LEADS with a row's ruling id: `2. R-CL790-1 (CL-790, ...)` (addendum 1542's shape)
_ITEM_LEAD = re.compile(r"^\s*\d+\.\s+(R-CL(\d+)-\d+)\b")


def _not_ruled_sentence(sentence: str) -> bool:
    """A sentence whose every ruled/ratified verb is negated in its own clause ("Not ruled here: R-CL881-1's
    refuse switch"). Read by `ruling_record.verb_negated`, the ONE negation reader (CL-394, CL-406)."""
    from adaptive_apex.governance import ruling_record as RR
    verbs = list(_RULED_WORD.finditer(sentence))
    return bool(verbs) and all(RR.verb_negated(sentence, v.start()) for v in verbs)


def _ruled_ids(text: str, block: str) -> List[str]:
    """The ids a RULINGS segment rules (CL-1047).

    Before CL-1047 this was `_ids_in(text)`: every R- id ANYWHERE in the segment, so addendum 1542's
    *"Not ruled here: R-CL881-1's refuse switch"* gave R-CL881-1 as its only ruling, and none of the 18
    rows the same line RATIFIES (CL-790 ... CL-984) resolved, nor any of their ruling ids. Now:
      * a sentence that says what is NOT ruled contributes no id;
      * the rows a kept sentence names (`CL-N`) are ruled ids in their own right;
      * a ruling id of a ruled row resolves where the addendum's numbered items LEAD with it
        (`2. R-CL790-1 (CL-790, ...)`), the shape 1542 states each ratified ruling in.
    A ruling id that appears only mid-sentence in the body (1542 item 6's R-CL989-2) is not reached: the
    stated limit, which fails closed (unresolved), never open."""
    from adaptive_apex.governance import ruling_record as RR
    kept = " ".join(s for s in RR.sentences(text) if not _not_ruled_sentence(s))
    rows = [f"CL-{m.group(1)}" for m in RR._CL_ID.finditer(kept)]
    row_nums = {r[3:] for r in rows}
    items = []
    for line in _STRUCK.sub(" ", block).split("\n"):
        m = _ITEM_LEAD.match(line)
        if m and m.group(2) in row_nums:
            items.append(m.group(1))
    return list(dict.fromkeys(_ids_in(kept) + rows + items))


def _quote(seg: str, block: str) -> str:
    from adaptive_apex.governance import ruling_record as RR
    q, _why = RR.segment_quote(seg, block)
    if q:
        return q
    m = _PLAIN_QUOTE.search(seg)
    return m.group(1).strip() if m else ""


def addendum_blocks(ledger_text: str) -> Dict[int, str]:
    """Addendum number -> its block with struck text removed. A number that
    occurs twice keeps BOTH bodies joined (the ledger carries old duplicates)."""
    from adaptive_apex.governance import ruling_record as RR
    out: Dict[int, str] = {}
    for m in RR._ADDENDUM.finditer(ledger_text):
        n = int(m.group(1))
        out[n] = out.get(n, "") + _STRUCK.sub("", m.group(0))
    return out


def addendum_rulings(block: str, n: int) -> List[Ruling]:
    """Every whole ruling by Hussain an addendum block records: its RULINGS
    segments and its dated notes in the one structured shape. A ruling with no
    id (`CL-367 RULED by Hussain`) is kept with id '' — it authorises as
    `ADD-N`, never as an id."""
    from adaptive_apex.governance import ruling_record as RR
    out: List[Ruling] = []
    for seg in RR.ruled_segments(block) + RR.option_segments(block):   # refused verbs stay out; CL-1391 option letters in
        wr = RR.whole_reading(seg, block)         # CL-413: a partial word scoped to its sentence
        if wr is None:
            continue
        q = wr.quote if wr.scoped else _quote(seg, block)     # a scoped reading binds its OWN quote only
        ids = _ruled_ids(wr.text, block) or [""]              # CL-1047: never an id out of a "Not ruled" clause
        out.extend(Ruling(i, n, seg.strip(), q, "RULINGS") for i in ids)
    for rec in RR.note_rulings(block, n):
        if getattr(rec, "partial", False):
            continue
        clauses = RR._ruled_clauses(RR._note_subject(rec.segment))
        ids = _ids_in(clauses) or [""]
        out.extend(Ruling(i, n, rec.segment.strip(), rec.quote, getattr(rec, "source", "NOTE")) for i in ids)
    return out


_INDEX_CACHE: Dict[str, Tuple[Dict[int, str], Dict[str, Ruling], Dict[int, List[Ruling]]]] = {}


def ruled_index(ledger_text: str):
    """(blocks, id -> newest ruling, addendum -> its rulings), cached by the text's digest."""
    key = hashlib.sha256(ledger_text.encode("utf-8")).hexdigest()
    if key not in _INDEX_CACHE:
        blocks = addendum_blocks(ledger_text)
        by_id: Dict[str, Ruling] = {}
        by_add: Dict[int, List[Ruling]] = {}
        for n in sorted(blocks):
            rs = addendum_rulings(blocks[n], n)
            if rs:
                by_add[n] = rs
            for r in rs:
                if r.id:
                    by_id[r.id] = r            # ascending order: the newest wins
        _INDEX_CACHE.clear()
        _INDEX_CACHE[key] = (blocks, by_id, by_add)
    return _INDEX_CACHE[key]


# ------------------------------------------------------------ resolution
@dataclass
class Authority:
    token: str
    status: str
    kind: str = ""                 # ADDENDUM | RULING | TICKET
    addendum: Optional[int] = None
    quote: str = ""
    segment: str = ""
    bound_by: str = ""             # what in the record names the release
    reason: str = ""

    @property
    def ok(self) -> bool:
        return self.status == AUTHORISED

    def to_json(self) -> dict:
        d = asdict(self)
        d["segment"] = d["segment"][:300]
        return d


def names_release(text: str, release_id: str, commit: str) -> str:
    """What in `text` names the release: its id, its full commit, or a word
    that is a 7+ hex prefix of the commit; '' when nothing does."""
    if release_id and re.search(rf"(?<![\w-]){re.escape(release_id)}(?![\w-])", text):
        return f"release id {release_id}"
    c = (commit or "").lower()
    if c:
        for m in re.finditer(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])", text):
            if c.startswith(m.group(1)):
                return f"commit {m.group(1)}"
    return ""


def _ticket_rows(rows: Iterable[dict]):
    rows = list(rows or ())
    reversed_ = {r.get("ticket") for r in rows if r.get("kind") == "reversed"}
    superseded = {r.get("supersedes") for r in rows if r.get("kind") == "ticket" and r.get("supersedes")}
    tickets = {r.get("ticket"): r for r in rows if r.get("kind") == "ticket"}
    return tickets, reversed_, superseded


def resolve(token: str, *, ledger_text: Optional[str], release_id: str, commit: str,
            tickets: Iterable[dict] = ()) -> Authority:
    """Read one `--by` token against the committed ledger and the tickets."""
    tok = (token or "").strip()
    if not tok:
        return Authority(tok, ABSENT, reason="no authority given")
    m_add, is_r, is_rt = _TOKEN_ADD.match(tok), bool(_TOKEN_R.match(tok)), bool(_TOKEN_RT.match(tok))
    if not (m_add or is_r or is_rt):
        return Authority(tok, FREE_TEXT, reason="not a ruling id (ADD-N, R-...-n) or a ticket id (RT-n): "
                                               "a name is not an authority")
    if is_rt:
        tix, rev, sup = _ticket_rows(tickets)
        t = tix.get(tok)
        if t is None:
            return Authority(tok, UNRESOLVED, "TICKET", reason="no such ticket")
        if tok in rev:
            return Authority(tok, UNRESOLVED, "TICKET", reason="the ticket was reversed")
        if tok in sup:
            return Authority(tok, UNRESOLVED, "TICKET", reason="the ticket was superseded by a later one")
        if t.get("disposition") not in APPROVING_DISPOSITIONS:
            return Authority(tok, UNRESOLVED, "TICKET",
                             reason=f"disposition {t.get('disposition')} is not the owner's yes")
        text = " ".join(str(t.get(k) or "") for k in ("title", "proposed", "formulation", "his_words"))
        bound = names_release(text, release_id, commit)
        return Authority(tok, AUTHORISED if bound else UNBOUND, "TICKET", None,
                         str(t.get("his_words") or "")[:200], text[:300], bound,
                         "" if bound else "the ticket does not name this release or its commit")
    if ledger_text is None:
        return Authority(tok, UNRESOLVED, reason="the committed ledger could not be read (git did not answer)")
    blocks, by_id, by_add = ruled_index(ledger_text)
    if m_add:
        n = int(m_add.group(1))
        rs = by_add.get(n) or []
        if n not in blocks:
            return Authority(tok, UNRESOLVED, "ADDENDUM", n, reason=f"no addendum {n} in the committed ledger")
        if not rs:
            return Authority(tok, UNRESOLVED, "ADDENDUM", n,
                             reason=f"addendum {n} records no whole ruling by Hussain")
        r = rs[0]
    else:
        r = by_id.get(tok)
        if r is None:
            return Authority(tok, UNRESOLVED, "RULING",
                             reason="no committed RULINGS segment or dated note records it RULED or RATIFIED "
                                    "by Hussain (provisional, asked, struck and negated mentions do not count)")
    if not r.quote:
        return Authority(tok, UNRESOLVED, "ADDENDUM" if m_add else "RULING", r.addendum, "", r.segment,
                         reason="the ruling carries no verbatim quote of his words")
    bound = names_release(blocks.get(r.addendum, ""), release_id, commit)
    return Authority(tok, AUTHORISED if bound else UNBOUND, "ADDENDUM" if m_add else "RULING",
                     r.addendum, r.quote, r.segment, bound,
                     "" if bound else f"addendum {r.addendum} does not name release {release_id} "
                                      f"or its commit: a ruling about another act authorises nothing here")


# ------------------------------------------------------------ the release-acts chain
def acts_path(live) -> Path:
    return Path(live) / ACTS_REL


def read_acts(live) -> Tuple[List[dict], dict]:
    """(rows, posture) of the chain; posture is the receipt verifier's."""
    from adaptive_apex.reporting import receipts as RC
    p = acts_path(live)
    post = RC.verify(str(p))
    rows, _torn = RC._read_rows(str(p))
    return [r for r in rows if "_unparseable" not in r], post


def _release_stamps(live) -> Dict[str, Optional[str]]:
    from adaptive_apex.governance import live_root as LR
    rd = LR.releases_dir(live)
    out: Dict[str, Optional[str]] = {}
    if rd.is_dir():
        for d in sorted(rd.iterdir()):
            if d.name == LR.CURRENT_LINK or not d.is_dir():
                continue
            st = LR.stamp(d)
            if st is not None:
                out[d.name] = stamp_digest(st)
    return out


def genesis_event(live) -> dict:
    """The history and the stamps AS THEY STAND, frozen as the chain's first
    row: a later edit to an older act or to an existing stamp then disagrees
    with it. It attests what was there, never that it was authorised."""
    from adaptive_apex.governance import live_root as LR
    hist = LR.release_state(live).get("history") or []
    return {"history_len": len(hist), "history_digest": history_digest(hist),
            "stamps": _release_stamps(live),
            "note": "frozen at the chain's first write (F109): attested here, not at build"}


def append_act(live, *, kind: str, event: dict, on: str) -> dict:
    """One row on the chain, under its lock; the genesis row first when the
    chain is empty. Raises ValueError on a chain that does not verify (the
    receipt verifier's rule: a row on a broken chain would launder the break)."""
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.reporting import receipts as RC
    p = acts_path(live)
    with pair_lock(str(p)):
        if RC.verify(str(p))["posture"] == RC.EMPTY and kind != GENESIS:
            RC.append(str(p), t=on, kind=GENESIS, event=genesis_event(live))
        return RC.append(str(p), t=on, kind=kind, event=event)


def record_genesis(live, *, on: str) -> dict:
    """The explicit first write (`tools/release.py genesis`). Refuses a chain
    that already has rows."""
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.reporting import receipts as RC
    p = acts_path(live)
    with pair_lock(str(p)):
        if RC.verify(str(p))["posture"] != RC.EMPTY:
            raise ValueError(f"{p} already has rows: a genesis is written once")
        return RC.append(str(p), t=on, kind=GENESIS, event=genesis_event(live))


def record_build(live, release_root, *, on: str) -> dict:
    """(2): the stamp's digest the moment the build wrote its last field."""
    from adaptive_apex.governance import live_root as LR
    st = LR.stamp(Path(release_root)) or {}
    ev = {"release_id": st.get("release_id"), "commit": st.get("commit"),
          "manifest_digest": st.get("manifest_digest"), "stamp_digest": stamp_digest(st),
          "gate_status": (st.get("gate") or {}).get("status")}
    return append_act(live, kind=BUILD, event=ev, on=on)


def build_record(rows: Sequence[dict], release_id: str) -> Optional[dict]:
    """The NEWEST build row for `release_id`, or None."""
    hit = None
    for r in rows:
        if r.get("kind") == BUILD and (r.get("event") or {}).get("release_id") == release_id:
            hit = r
    return hit


# ------------------------------------------------------------ the adopt check
@dataclass
class AdoptCheck:
    ok: bool
    authority: Authority
    stamp_digest: Optional[str]
    build_receipt: str = ""
    reasons: List[str] = field(default_factory=list)


def check_adopt(live, release_root, token: str, *, ledger_text: Optional[str] = None,
                tickets: Optional[Iterable[dict]] = None, git_root=None) -> AdoptCheck:
    """(1) and (2) for one adopt. `--interim` bypasses NEITHER: it names an
    adopt taken without the gate's PASS, and such an act needs the owner's
    authority more than a plain one, not less."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.reporting import receipts as RC
    rel = Path(release_root)
    st = LR.stamp(rel) or {}
    rid, commit = st.get("release_id") or rel.name, st.get("commit") or ""
    if ledger_text is None:
        ledger_text = committed_ledger(git_root or st.get("git_root") or live)
    if tickets is None:
        from adaptive_apex.alerts import rulings as RL
        tickets = RL.tickets(str(live))
    auth = resolve(token, ledger_text=ledger_text, release_id=rid, commit=commit, tickets=tickets)
    reasons: List[str] = []
    if not auth.ok:
        reasons.append(f"authority {auth.token!r} reads {auth.status}: {auth.reason}")
    rows, post = read_acts(live)
    digest = stamp_digest(st)
    rc = ""
    if post["posture"] not in (RC.VALID, RC.EMPTY):
        reasons.append(f"the release-acts chain reads {post['posture']} ({post['reason']}): "
                       "its repair is an operator act, and no adopt rides on a broken record")
    else:
        b = build_record(rows, rid)
        if b is None:
            reasons.append(f"{rid} has no build record on the release-acts chain: its gate verdict was not "
                           "recorded at build (a release built before F109, or by hand) — rebuild it from "
                           "its commit")
        else:
            rc = RC.receipt_id(b)
            if b["event"].get("stamp_digest") != digest:
                reasons.append(f"{rid}: the stamp's digest {str(digest)[:12]} differs from the one recorded "
                               f"at build {str(b['event'].get('stamp_digest'))[:12]} ({rc}): the stamp was "
                               "edited after its gate ran")
    return AdoptCheck(not reasons, auth, digest, rc, reasons)
