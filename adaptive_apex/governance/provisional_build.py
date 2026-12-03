"""PROVISIONAL BUILDS of ruling-held clusters — who may build before Hussain rules, and on what (F247 / CL-947).

THE DIRECTION. Hussain, 2026-11-20 (ledger note 0766b79b): *"the ones waiting on a ruling by me. they should
get built on with provisional rulings using four step methods and then i will be looking at them once done"*,
confirmed in the stated form with *"yes for 1"*: each ruling-held cluster's ask is taken through the four
steps; its recommended option is built as a PROVISIONAL and he reviews it after; the claim tool is fixed FIRST
so that a provisional build may start only once its four-step note reads READY on `tools/ask_readiness.py`;
and three kinds still wait for him after their four steps, before any build: anything touching Sharia
screening or its claims (S13, G1-CERT), anything changing live orders or money (venue execution, sizing, kill
switches), and the ARCH-06 ratifications of F203. Unchanged: a build lands on the working line only, and
nothing reaches the standing loops until he adopts a release (F109).

THE GAP THIS CLOSES (R3). The claim tool refused every ruling-held cluster unless he typed
`--no-ruling-check`, and the dispatcher never handed one already researched, so the direction had no route;
and the override that was the only way through checked neither the note nor the three kinds.

WHAT THIS DOES. `admit` is the one decision both routes ask (`tools/fold_claim.py` at a claim,
`adaptive_apex/governance/dispatcher.py` through the tools that read the world for it):
  * every blocking row is cited, by its own id, by at least one note offered;
  * every note offered reads READY on the ask-readiness check (`ask_readiness.check`, the four steps in order,
    read from the note's own git history);
  * `kept_kinds` finds none of the three kinds in the cluster.
It never grants on its own: the claim route records the admission on the claim row (`provisional`), so his
later review can list every provisional build from the claims ledger.

THE KEPT KINDS ARE READ BY WORDS, grade D. A keyword is not a reading (as `earned_authority` says of its own
HALT classes). The reading is deliberately WIDE and fails toward him: a false hit costs a wait for his word, a
miss costs a provisional build of a kind he kept, so every open row of the cluster is read (its tag, its whole
text, its ruling cell), and an unreadable row keeps the cluster. Measured 2026-11-20 on the live sitting: it
keeps 10 of 32 ruling-held clusters (research/R-F247-claim-ruling-check.md, "Own measurement");
`earned_authority.HALT_KEYWORDS` classes 1-3, wider still, would keep 17 and refuse most of the direction.

Pure except `readiness_of`, which reads git through `ask_readiness`. No clock.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Container, Dict, Iterable, List, Optional, Sequence, Tuple

#: The F203 cluster: the ARCH-06 ratifications he kept (0766b79b, the third kind).
KEPT_CLUSTERS: Tuple[str, ...] = ("F203-",)

#: Register tags that ARE one of the kept kinds: compliance and Sharia (the first), the live path (the second).
KEPT_TAGS = frozenset({"SHARIA", "COMPLIANCE", "LIVE", "LIVE PATH", "LIVE ORDER", "LIVE MONEY"})

#: The first kind, by word: Sharia screening or its claims (S13, G1-CERT).
SHARIA_WORDS = re.compile(
    r"\b(sharia|shari'?ah|halal|haram|g1-?cert|purification|aaoifi|screened|screening|compliant|"
    r"compliance|riba|gharar|look-?through)\b", re.I)

#: The second kind, by word: live orders or money (venue execution, sizing, kill switches).
MONEY_WORDS = re.compile(
    r"\b(live orders?|live money|real money|venue execution|venue orders?|order sender|order path|"
    r"sizing|position size|kill[- ]switch(?:es)?|capital|kelly|notional|allocation|fiat|deposit|"
    r"entitlement)\b", re.I)

_TAG = re.compile(r"^\s*\*\*\[([A-Z0-9 /&-]+)\]\*\*")


def tag_of(fault_cell: str) -> Optional[str]:
    """The register row's leading tag (`**[LIVE]** ...` -> "LIVE"), or None."""
    m = _TAG.match(fault_cell or "")
    return m.group(1).strip() if m else None


def kept_kinds(cluster: str, rows: Dict[str, Optional[Sequence[str]]]) -> List[str]:
    """Why `cluster` is one of the three kinds Hussain kept, one line each; [] when it is none.

    `rows`: each OPEN row id of the cluster -> its register cells (None when the row cannot be read, which
    keeps the cluster: a row nobody could read cannot be shown to be outside the kinds)."""
    out: List[str] = []
    if any(cluster.startswith(p) for p in KEPT_CLUSTERS):
        out.append(f"{cluster} is F203, the ARCH-06 ratifications he kept")
    for rid, cells in sorted(rows.items()):
        if cells is None:
            out.append(f"{rid}: its register row could not be read, so it cannot be shown outside the kept kinds")
            continue
        tag = tag_of(cells[1] if len(cells) > 1 else "")
        if tag in KEPT_TAGS:
            out.append(f"{rid}: tagged [{tag}]")
        text = " ".join(cells)
        for name, pat in (("Sharia screening or its claims", SHARIA_WORDS),
                          ("live orders or money", MONEY_WORDS)):
            hits = sorted({m.group(0).lower() for m in pat.finditer(text)})
            if hits:
                out.append(f"{rid}: {name} ({', '.join(hits[:4])})")
    return out


def cites_row(text: str, row: str) -> bool:
    """Does `text` cite row `row` ("CL-401" or "401") by its own id: CL-401 or CL401, leading zeros free,
    never as part of a longer id. The dispatcher's reading (CL-751), restated here so this module imports
    nothing from the loops' import closure."""
    num = str(row).upper().replace("CL-", "").replace("CL", "").lstrip("0") or "0"
    if not num.isdigit():
        return False
    return re.search(r"(?<![A-Za-z0-9])CL-?0*" + re.escape(num) + r"(?!\d)", text or "") is not None


@dataclass
class Admission:
    admitted: bool
    rows: List[str] = field(default_factory=list)          # the blocking rows built past
    notes: List[str] = field(default_factory=list)         # the READY notes it stands on
    refusals: List[str] = field(default_factory=list)      # why not, one line each
    kind: str = "held"                                     # F272 / CL-1043: "self-resolved" on a NOT_OWED row

    def record(self) -> dict:
        """What the claim row carries (`provisional`)."""
        out = {"rows": list(self.rows), "notes": list(self.notes),
               "ruling": "0766b79b", "review": "Hussain reviews every provisional build after it lands"}
        if self.kind != "held":
            out["kind"] = self.kind
        return out


def admit(cluster: str, blocking: Sequence[str], open_rows: Dict[str, Optional[Sequence[str]]],
          notes: Iterable[str], *, text_of: Callable[[str], Optional[str]],
          ready: Callable[[str], Tuple[bool, List[str]]]) -> Admission:
    """Pure given its readers. May `cluster`, held by `blocking`, be built PROVISIONALLY on `notes`?

    `open_rows`: every open row of the cluster -> its register cells (the kept-kind reading reads them all);
    `text_of(note)`: the note's text, None when absent; `ready(note)`: (READY?, findings)."""
    notes = sorted(dict.fromkeys(n for n in notes if n))
    blocking = sorted(dict.fromkeys(blocking))
    refusals: List[str] = []
    if not blocking:
        return Admission(False, refusals=["no ruling holds this cluster: it is built as an ordinary claim"])
    kinds = kept_kinds(cluster, open_rows)
    if kinds:
        refusals.append("one of the three kinds Hussain kept (ledger 0766b79b), so it waits for his ruling "
                        "after its four steps: " + "; ".join(kinds))
    if not notes:
        refusals.append("no four-step note offered (--provisional NOTE)")
    texts = {}
    for n in notes:
        t = text_of(n)
        if t is None:
            refusals.append(f"{n}: not found")
            continue
        texts[n] = t
        ok, findings = ready(n)
        if not ok:
            refusals.append(f"{n}: NOT READY on the ask-readiness check ({'; '.join(findings[:3]) or 'no reason given'})")
    for r in blocking:
        if not any(cites_row(t, r) for t in texts.values()):
            refusals.append(f"{r}: no offered note cites it, so its four steps are not shown")
    if refusals:
        return Admission(False, rows=blocking, notes=notes, refusals=refusals)
    return Admission(True, rows=blocking, notes=notes)


# ----------------------------------------------------------------------------------------------------------------
# F272 / CL-1043: SELF-RESOLVED readings. Hussain, 2026-12-03: "How are builders able to solv the rulings and build
# on it without going throughthe four step method?" Above, readiness is read only where a ruling HOLDS the cluster
# (its Needs-a-ruling cell asks him), and only once, at the claim. A builder who self-resolves a reading
# (R-CLn-k, PROVISIONAL) on a row whose cell reads 'no' took an ordinary claim, and a note READY at the claim could
# fall NOT READY before the close (CL-914). What follows keys the check on what the BUILD CITES, not on the cell,
# and is read again at the close (`handoff_check.provisional_readiness`, inside check A), at the commit it closes.
# ----------------------------------------------------------------------------------------------------------------

#: A ruling-ask id: R-CL989-2, R-F256-1 (a trailing letter allowed), never part of a longer token.
SELF_ID = re.compile(r"(?<![A-Za-z0-9-])R-(?:CL|F)\d+-\d+[a-z]?(?![A-Za-z0-9])")


#: A clause that says HE gave the ruling: the id it names is his, not self-resolved.
HIS_RULING = re.compile(r"\b(?:RULED|RATIFIED|CONFIRMED)\b[^.;]{0,20}\bby (?:Hussain|him)\b", re.I)


def self_resolved_ids(addendum_text: str = "", provisionals_text: str = "", *,
                      his: Container[str] = ()) -> List[str]:
    """The ruling-ask ids a build declares SELF-RESOLVED, in first-seen order: each id in a clause of the
    addendum's RULINGS paragraphs (its own and each dated note's, struck text removed, split by the sitting's
    own `_clauses`) that carries the sitting's own provisional cue (`alerts.rulings._LEDGER_PROVISIONAL_CUE`:
    self-resolved, provisional, awaiting his confirm) and does not say he ruled it; and every id the hand-off's
    PROVISIONALS section names. `ruling_sentence` is NOT used: it reads what is put TO him (a raise) and reads a
    build's bare declaration "PROVISIONAL R-CL989-2" SILENT (measured on that text, 2026-12-03).

    F272 / CL-1051 (session A15, 2026-12-03): an id in `his` is never returned. `his` is the set of ids the
    ledger records as Hussain's ruling (`his_ruled_ids`, read through `adopt_authority.ruled_index`, the one
    owner). The same-clause test above sees only the clause that self-resolves; a ruling he gave LATER, in a
    dated note or another addendum (R-CL483-1, self-resolved in 1180's RULINGS and RATIFIED in the note under
    1180), was read self-resolved, and a close asked a four-step note of a ruling that was his: measured on
    832dbb53, 34 addenda from 1100 and 42 ids. Empty `his` keeps the old reading, which fails closed."""
    from adaptive_apex.alerts import rulings as RL
    out: List[str] = []
    for para in RL.rulings_paragraphs(addendum_text or ""):
        for clause, _cont in RL._clauses(para):
            if RL._LEDGER_PROVISIONAL_CUE.search(clause) and not HIS_RULING.search(clause):
                out.extend(SELF_ID.findall(clause))
    out.extend(SELF_ID.findall(provisionals_text or ""))
    return [i for i in dict.fromkeys(out) if i not in his]


def his_ruled_ids(ledger_text: str) -> frozenset:
    """F272 / CL-1051: every ruling-ask id the ledger records as Hussain's ruling, read by
    `adopt_authority.ruled_index` (its RULINGS segments and dated notes, struck text removed). Pure."""
    from adaptive_apex.governance import adopt_authority as AA
    _blocks, by_id, _by_add = AA.ruled_index(ledger_text or "")
    return frozenset(i for i in by_id if i and SELF_ID.fullmatch(i))


def readiness_owed(ids: Sequence[str], notes: Sequence[str], claim_notes: Sequence[str] = (), *,
                   text_of: Callable[[str], Optional[str]],
                   ready: Callable[[str], Tuple[bool, List[str]]]) -> Tuple[bool, List[str]]:
    """Pure given its readers. (holds?, one line per finding) for a build that declares `ids` self-resolved,
    cites `notes`, and was claimed PROVISIONAL on `claim_notes`:
      * each id is carried (its own id, in its text) by at least one note offered, and one carrier reads READY;
      * each claim note reads READY NOW: a note READY at the claim and NOT READY at the close fails (CL-914).
    No id and no claim note: holds, nothing owed. A note that cannot be read is NOT READY (fail closed)."""
    every = list(dict.fromkeys(list(notes) + list(claim_notes)))
    texts: Dict[str, Optional[str]] = {n: text_of(n) for n in every}
    verdicts: Dict[str, Tuple[bool, List[str]]] = {}

    def v(n: str) -> Tuple[bool, List[str]]:
        if n not in verdicts:
            verdicts[n] = (False, ["not found"]) if texts.get(n) is None else ready(n)
        return verdicts[n]
    bad: List[str] = []
    for i in ids:
        carriers = [n for n in every if texts.get(n) is not None and SELF_ID.search(texts[n] or "")
                    and i in SELF_ID.findall(texts[n] or "")]
        if not carriers:
            bad.append(f"{i}: self-resolved, and no note the build cites carries it, so its four steps are not "
                       "shown (cite its four-step note in the addendum or the hand-off)")
        elif not any(v(n)[0] for n in carriers):
            n = carriers[0]
            bad.append(f"{i}: its note {n} is NOT READY on the ask-readiness check ("
                       + ("; ".join(v(n)[1][:3]) or "no reason given") + ")")
    for n in claim_notes:
        ok, why = v(n)
        if not ok:
            bad.append(f"{n}: READY at the provisional claim, NOT READY now ("
                       + ("; ".join(why[:3]) or "no reason given") + ")")
    return (not bad), bad


def admit_self_resolved(cluster: str, open_rows: Dict[str, Optional[Sequence[str]]], notes: Iterable[str], *,
                        text_of: Callable[[str], Optional[str]],
                        ready: Callable[[str], Tuple[bool, List[str]]]) -> Admission:
    """F272 / CL-1043: `--provisional NOTE` on a cluster NO ruling holds (every Needs-a-ruling cell reads 'no').
    It was ignored without a word; now the same three conditions as `admit` hold, with the rows the notes cite
    in place of the blocking rows: each note READY, each note cites an open row of the cluster, and the cluster
    is none of the kept kinds (a self-resolved reading on a kept kind is still his)."""
    notes = sorted(dict.fromkeys(n for n in notes if n))
    refusals: List[str] = []
    kinds = kept_kinds(cluster, open_rows)
    if kinds:
        refusals.append("one of the three kinds Hussain kept (ledger 0766b79b): a self-resolved reading on it "
                        "waits for his ruling after its four steps: " + "; ".join(kinds))
    if not notes:
        refusals.append("no four-step note offered (--provisional NOTE)")
    cited: List[str] = []
    for n in notes:
        t = text_of(n)
        if t is None:
            refusals.append(f"{n}: not found")
            continue
        ok, findings = ready(n)
        if not ok:
            refusals.append(f"{n}: NOT READY on the ask-readiness check ({'; '.join(findings[:3]) or 'no reason given'})")
        rows = [r for r in sorted(open_rows) if cites_row(t, r)]
        if not rows:
            refusals.append(f"{n}: cites no open row of {cluster}, so it is not this cluster's four steps")
        cited.extend(rows)
    cited = sorted(dict.fromkeys(cited))
    if refusals:
        return Admission(False, rows=cited, notes=notes, refusals=refusals, kind="self-resolved")
    return Admission(True, rows=cited, notes=notes, kind="self-resolved")


def readiness_of(repo: str, rev: str = "HEAD") -> Callable[[str], Tuple[bool, List[str]]]:
    """`ready(note)` read by `ask_readiness.check` at `rev` of `repo`. An unreadable note is NOT READY."""
    from adaptive_apex.governance import ask_readiness as AR

    def ready(note: str) -> Tuple[bool, List[str]]:
        try:
            v = AR.check(repo, note, rev)
        except Exception as exc:                       # noqa: BLE001 - said, and NOT READY
            return False, [f"UNREADABLE: {type(exc).__name__}: {exc}"]
        return bool(v.ready), list(v.findings)
    return ready


def dispatch_reader(live: str) -> Callable[[str, Sequence[str], Sequence[str]], Admission]:
    """F247 / CL-947: `admit_for(cluster, blocking, notes)` for the dispatcher, read at the LIVE root (where
    committed notes land and the sitting is read). Given to `dispatcher.read_world` by the two tool routes
    (`tools/dispatch.py`, `tools/close_queue.py`), as the research record is (CL-751), so the dispatcher, which
    is in the loops' import closure (CL-731), imports nothing new. A failure inside is the caller's to name."""
    import os

    from adaptive_apex.alerts import rulings as RL
    from adaptive_apex.governance.vault_path import vault_root

    cells: Dict[str, List[str]] = {}

    def _cells() -> Dict[str, List[str]]:
        if not cells:
            for c in RL._fault_rows(str(vault_root())):
                cells[c[0].strip("| *")] = list(c)
        return cells

    def _text(p: str) -> Optional[str]:
        try:
            with open(os.path.join(str(live), p), encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return None

    ready = readiness_of(str(live))

    def admit_for(cluster: str, blocking: Sequence[str], notes: Sequence[str],
                  open_rows: Sequence[str] = ()) -> Admission:
        ids = sorted(set(open_rows) | set(blocking))
        rows = {i: _cells().get(i) for i in ids}
        return admit(cluster, blocking, rows, notes, text_of=_text, ready=ready)
    return admit_for
