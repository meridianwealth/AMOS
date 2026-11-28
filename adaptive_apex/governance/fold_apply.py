"""THE FOLD APPLIER — a fold note's text edits, PURE and byte-proved (F140 / CL-676, step 2).

CL-676 RULED by Hussain, "yes" (ledger 1493bd2b): the close runner folds a PASSED cluster from the builder's fold
note (`fold_note.py`, step 1) and commits under its own declared name (steps 3 and 4). This module is the edit
itself, separated from every act so it can be proved alone: text in, text out, no file, no git, no clock (the date
is a parameter, S8).

TWO PHASES, because the ratchet is measured on a tree that already carries the dispositions
(`tools/ratchet_pin.py`'s docstring: "run `measure` from the tree that carries the fold's dispositions"):
  1. `apply_dispositions(note, id_registry_text, test_text, on=...)` inserts each id into `CL_DISPOSITION`
     (`id_registry.py`) and `FOLDED_CL_IDS` (`tests/test_one_register.py`), with a comment naming the cluster,
     the session, the addendum and that the close runner folded it from the note.
  2. `apply_pin(test_text, measured, ...)` strikes the `UNFOLDED_CL_BASELINE` / `UNFOLDED_CL_VAULT` pair in place
     and writes the measured pair. `measured` is `id_registry.measure_pin`'s own result; this module never
     computes a count.

IDEMPOTENT BY ID. An id `CL_DISPOSITION` already holds with the same value is not inserted again; one held with a
DIFFERENT value REFUSES (`FoldRefused`), as the note's reader refuses it. An id present in only one of the two files
is inserted into the other alone. A note applied twice changes nothing the second time, and a pin already equal to
the measured one is left as it is.

BYTE-PROVED. Every edit is checked after it is made (`prove`): against the input, phase 1 may only INSERT exactly
the lines it meant to, and phase 2 may only replace the two pin lines with their struck form plus the new pair.
Each file keeps its own line ending (both are CRLF today). A proof that fails raises; nothing half-edited is
returned.
"""
from __future__ import annotations

import difflib
import re
from typing import Dict, List, Mapping, Sequence, Tuple

DISPOSITION_OPEN = "CL_DISPOSITION: dict = {"
FOLDED_OPEN = "FOLDED_CL_IDS = frozenset({"
_DISP_LINE = re.compile(r'^    "([0-9]+)": (FOLDED_DONE|"([^"]+)"),\s*(#.*)?$')
_FOLDED_LINE = re.compile(r'^    "([0-9]+)",')
_LIT = re.compile(r"^UNFOLDED_CL_BASELINE = (\d+)(.*)$")
_PIN = re.compile(r'^UNFOLDED_CL_VAULT = "([0-9a-f]+)"(.*)$')


class FoldRefused(ValueError):
    """The note cannot be applied as it stands; nothing was edited."""


def eol(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _block(lines: List[str], opener: str, closer: str) -> Tuple[int, int]:
    """(index of the opener line, index of its closing line)."""
    starts = [i for i, l in enumerate(lines) if l == opener]
    if len(starts) != 1:
        raise FoldRefused(f"{opener!r} found {len(starts)} times; expected once")
    for j in range(starts[0] + 1, len(lines)):
        if lines[j] == closer:
            return starts[0], j
    raise FoldRefused(f"{opener!r} has no closing {closer!r}")


def held_dispositions(id_registry_text: str, folded_done: str = "DONE") -> Dict[str, str]:
    lines = id_registry_text.split(eol(id_registry_text))
    a, b = _block(lines, DISPOSITION_OPEN, "}")
    out: Dict[str, str] = {}
    for l in lines[a + 1:b]:
        m = _DISP_LINE.match(l)
        if m:
            out[m.group(1)] = folded_done if m.group(2) == "FOLDED_DONE" else m.group(3)
    return out


def folded_ids(test_text: str) -> set:
    lines = test_text.split(eol(test_text))
    a, b = _block(lines, FOLDED_OPEN, "})")
    return {m.group(1) for l in lines[a + 1:b] for m in [_FOLDED_LINE.match(l)] if m}


def prove(old: str, new: str, *, inserted: Sequence[str] = (), replaced: Mapping[str, Sequence[str]] = None) -> None:
    """Raise unless `new` is `old` with exactly `inserted` lines added (in order) and each line of `replaced` (a
    whole old line) swapped for its listed lines; nothing else may differ, line endings included."""
    e = eol(old)
    if eol(new) != e or (e == "\n" and "\r\n" in new):
        raise FoldRefused("the edit changed the file's line ending")
    a, b = old.split(e), new.split(e)
    added: List[str] = []
    replaced = dict(replaced or {})
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            added += b[j1:j2]
            continue
        if tag == "replace":
            gone, put = a[i1:i2], b[j1:j2]
            want: List[str] = []
            for g in gone:
                if g not in replaced:
                    raise FoldRefused(f"the edit changed a line it does not own: {g[:80]!r}")
                want += list(replaced.pop(g))
            extra = put[len(want):] if put[:len(want)] == want else None
            if extra is None:
                raise FoldRefused("a replaced line was not replaced by what was meant")
            added += extra
            continue
        raise FoldRefused(f"the edit deleted {i2 - i1} line(s), e.g. {a[i1][:80]!r}")
    if replaced:
        raise FoldRefused(f"{len(replaced)} line(s) meant to be replaced were not")
    if added != list(inserted):
        raise FoldRefused(f"inserted {len(added)} line(s), meant {len(inserted)}")


def _sorted_ids(ids) -> List[str]:
    return sorted(ids, key=int)


def apply_dispositions(note, id_registry_text: str, test_text: str, *, on: str,
                       folded_done: str = "DONE") -> Tuple[str, str, List[str], List[str]]:
    """(new id_registry text, new test text, ids inserted somewhere, ids already folded the same way)."""
    held = held_dispositions(id_registry_text, folded_done)
    folded = folded_ids(test_text)
    for n, v in note.dispositions.items():
        if n in held and held[n] != v:
            raise FoldRefused(f"CL-{n} is already folded as {held[n]!r}; the note says {v!r}")
    why = f"{note.cluster} ({on}, {note.session}, addendum {note.addendum})"
    disp_add: List[str] = []
    test_add: List[str] = []
    applied: List[str] = []
    skipped: List[str] = []
    for n in _sorted_ids(note.dispositions):
        v = note.dispositions[n]
        did = False
        if n not in held:
            disp_add += [f"    # {why}: CL-{n} folded by the close runner from the cluster's fold note",
                         f'    "{n}": FOLDED_DONE,' if v == folded_done else f'    "{n}": "{v}",']
            did = True
        if n not in folded:
            kind = "FOLDED_DONE" if v == folded_done else v
            test_add.append(f'    "{n}",    # {kind} - folded by the close runner from the fold note of {why}')
            did = True
        (applied if did else skipped).append(n)

    def insert(text: str, opener: str, closer: str, add: List[str]) -> str:
        if not add:
            return text
        e = eol(text)
        lines = text.split(e)
        _a, b = _block(lines, opener, closer)
        new = e.join(lines[:b] + add + lines[b:])
        prove(text, new, inserted=add)
        return new

    return (insert(id_registry_text, DISPOSITION_OPEN, "}", disp_add),
            insert(test_text, FOLDED_OPEN, "})", test_add), applied, skipped)


def apply_pin(test_text: str, measured: Mapping, *, on: str, cluster: str, session: str, addendum: int) -> str:
    """Strike the ratchet pair and write the measured one; unchanged when the pin already says what was measured.
    `measured` is `id_registry.measure_pin`'s result: `count`, `pin`, and `left` / `arrived` when it had a pin."""
    e = eol(test_text)
    lines = test_text.split(e)
    lit = [i for i, l in enumerate(lines) if _LIT.match(l)]
    pin = [i for i, l in enumerate(lines) if _PIN.match(l)]
    if len(lit) != 1 or len(pin) != 1 or pin[0] != lit[0] + 1:
        raise FoldRefused("the ratchet pair is not one UNFOLDED_CL_BASELINE line followed by its UNFOLDED_CL_VAULT")
    old_lit, old_pin = lines[lit[0]], lines[pin[0]]
    count, vault = int(measured["count"]), str(measured["pin"])
    if not re.fullmatch(r"[0-9a-f]{40}", vault):
        raise FoldRefused(f"the measured pin {vault!r} is not a full commit id")
    held_count, held_vault = int(_LIT.match(old_lit).group(1)), _PIN.match(old_pin).group(1)
    if held_count == count and held_vault == vault:
        return test_text
    names = lambda key: ", ".join(f"CL-{n}" for n in measured.get(key) or []) or "none"   # noqa: E731
    new_lit = (f"UNFOLDED_CL_BASELINE = {count}   # {on} by the {cluster} fold (the close runner, for {session}, "
               f"ledger addendum {addendum}; left since the pin {held_vault[:7]}: {names('left')}; arrived: "
               f"{names('arrived')}) MEASURED with tools/ratchet_pin.py at vault {vault[:7]}")
    m = _LIT.match(old_lit)
    struck_lit = f"#: ~~UNFOLDED_CL_BASELINE = {m.group(1)}~~{m.group(2)}"
    struck_pin = f"#: ~~{old_pin}~~   # its pin, struck {on} by the {cluster} fold below"
    new_pin = f'UNFOLDED_CL_VAULT = "{vault}"'
    out = e.join(lines[:lit[0]] + [struck_lit, struck_pin, new_lit, new_pin] + lines[pin[0] + 1:])
    prove(test_text, out, replaced={old_lit: [struck_lit], old_pin: [struck_pin]}, inserted=[new_lit, new_pin])
    return out
