"""THE FOLD NOTE — what a builder declares a cluster's fold to be, for the close runner to apply (F140 / CL-676, step 1).

THE GAP. A fold is the builder's own hand edit of two shared files: `CL_DISPOSITION` in `id_registry.py`,
`FOLDED_CL_IDS` and the ratchet pin in `tests/test_one_register.py`. Every session folds into the same two files,
so folds collide, travel with peers' uncommitted lines and wait on claims (`research/R-CL676-close-does-the-fold.md`
measures it). CL-676 was RULED by Hussain, "yes" (ledger 1493bd2b): the close runner folds a PASSED cluster and
commits under its own declared name; builders commit only their fold note. This module is that note and its reader.
It writes nothing to the two files: the applier (step 2) and the runner (step 3) do.

THE NOTE. One NEW file per cluster, `adaptive_apex/governance/fold_notes/<CLUSTER>.json`, so no two builders ever
write the same file:

    {"schema": "fold-note-1", "cluster": "F140-CLOSE-COST", "session": "A9", "addendum": 1281,
     "dispositions": {"754": "DONE", "756": "DONE"}}

A disposition is `id_registry.FOLDED_DONE` or a register cluster row id (`CR-...`), the two kinds of value
`CL_DISPOSITION` holds today.

WHAT THE READER REFUSES (each a reason, never a silent drop):
  * a key outside the schema, a missing key, or a value of the wrong type;
  * a note whose `cluster` is not the cluster it is filed under;
  * an empty `dispositions`;
  * an id that is not a row of that cluster's current hand (`assignments.Assignment.all_rows`);
  * a value that is neither `FOLDED_DONE` nor a `CR-` row id (and, when the register's cluster rows are given, one
    that is not among them);
  * an id `CL_DISPOSITION` already holds with a DIFFERENT value. The same value is not refused: applying a note twice
    must change nothing (the applier's idempotence by id).

Pure apart from reading the note file and, in `check`, the assignments ledger and `id_registry`; no clock, no writes.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Set, Tuple

SCHEMA = "fold-note-1"
NOTES_REL = "adaptive_apex/governance/fold_notes"
KEYS = ("schema", "cluster", "session", "addendum", "dispositions")
_ID = re.compile(r"^[1-9][0-9]*$")
_CR = re.compile(r"^CR-[A-Z0-9][A-Z0-9-]*$")
_CLUSTER = re.compile(r"^F[0-9]+[A-Z0-9-]*$")
REPO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class FoldNote:
    cluster: str
    session: str
    addendum: int
    dispositions: Dict[str, str] = field(default_factory=dict)


def note_path(cluster: str, root=REPO) -> Path:
    return Path(root) / NOTES_REL / f"{cluster}.json"


def render(note: FoldNote) -> str:
    """The canonical text of a note: sorted keys, one trailing newline, so equal notes are equal bytes."""
    return json.dumps({"schema": SCHEMA, "cluster": note.cluster, "session": note.session,
                       "addendum": note.addendum, "dispositions": dict(sorted(note.dispositions.items(),
                                                                              key=lambda kv: int(kv[0])))},
                      indent=1, sort_keys=True) + "\n"


def parse(text: str) -> Tuple[Optional[FoldNote], List[str]]:
    """(the note, or None, and why not). Shape only; `refusals` judges it against the record."""
    try:
        d = json.loads(text)
    except ValueError as e:
        return None, [f"not JSON ({e})"]
    if not isinstance(d, dict):
        return None, ["not a JSON object"]
    why = [f"unknown key {k!r}" for k in sorted(set(d) - set(KEYS))]
    why += [f"missing key {k!r}" for k in KEYS if k not in d]
    if why:
        return None, why
    if d["schema"] != SCHEMA:
        why.append(f"schema {d['schema']!r} is not {SCHEMA!r}")
    if not isinstance(d["cluster"], str) or not _CLUSTER.match(d["cluster"]):
        why.append(f"cluster {d['cluster']!r} is not a cluster key")
    if not isinstance(d["session"], str) or not d["session"].strip():
        why.append("session is empty")
    if not isinstance(d["addendum"], int) or isinstance(d["addendum"], bool) or d["addendum"] < 1:
        why.append(f"addendum {d['addendum']!r} is not a ledger addendum number")
    disp = d["dispositions"]
    if not isinstance(disp, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in disp.items()):
        why.append("dispositions is not a map of id to disposition")
    if why:
        return None, why
    return FoldNote(d["cluster"], d["session"], d["addendum"], dict(disp)), []


def refusals(note: FoldNote, *, filed_as: str, cluster_rows: Iterable[str], disposition: Mapping[str, str],
             folded_done: str, cr_rows: Optional[Set[str]] = None) -> List[str]:
    """Why the record refuses this note; empty when it may be applied."""
    why: List[str] = []
    if note.cluster != filed_as:
        why.append(f"the note names {note.cluster!r} but is filed as {filed_as!r}")
    if not note.dispositions:
        why.append("no dispositions: a fold note folds at least one row")
    rows = {str(r) for r in cluster_rows}
    for n, v in sorted(note.dispositions.items(), key=lambda kv: (len(kv[0]), kv[0])):
        if not _ID.match(n):
            why.append(f"{n!r} is not a CL number")
            continue
        if f"CL-{n}" not in rows:
            why.append(f"CL-{n} is not a row of {filed_as}'s current hand")
        if v != folded_done and not _CR.match(v):
            why.append(f"CL-{n}: {v!r} is neither {folded_done!r} nor a register cluster row (CR-...)")
        elif cr_rows is not None and v != folded_done and v not in cr_rows:
            why.append(f"CL-{n}: {v!r} is not a register cluster row")
        held = disposition.get(n)
        if held is not None and held != v:
            why.append(f"CL-{n} is already folded as {held!r}; the note says {v!r}")
    return why


def line_notes(repo=None) -> Dict[str, str]:
    """F238 / CL-1563: every fold note COMMITTED at the working line's tip, cluster key -> its text, read from git in
    the live tree (`live_root.live_root`: a linked worktree answers its main tree, a release the tree its stamp
    names; the line is `worktrees.working_line`'s, read at one commit), never the caller's files. Two git processes
    for the whole board (`ls-tree`, `cat-file --batch`), so a reader that asks about every cluster pays once. Raises
    when no line can be read (not a tree, a detached main tree, an unreadable tip), so a reader names the unread
    note rather than reading every row open (R4 (b)).

    Why: the readers outside the close read the file on the disk of whichever tree ran them, and a tree behind the
    line read a landed fold as undone (2026-12-23, F03's queued close read REOPENED from a tree at d1709e87).

    F238 / CL-1626: moved here from `handoff_check.line_notes` (which now returns this), so `tools/fold_clusters.py`
    can read the notes without importing the close: this module, `live_root`, `worktrees` and `git_env` were already
    in the standing loops' import closure; `handoff_check` must not be (CL-731)."""
    import subprocess
    from adaptive_apex.governance import git_env
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import worktrees as W
    live = str(LR.live_root(repo if repo is not None else REPO))
    if not (Path(live) / ".git").exists():
        raise LookupError(f"{live}: not a git working tree, so no working line to read fold notes from")
    _ref, tip = W.working_line(live)                    # raises on a detached or unreadable line; both reads at one tip
    env = git_env.scrubbed()
    ls = subprocess.run(["git", "-C", live, "ls-tree", "-z", tip, "--", NOTES_REL + "/"], capture_output=True,
                        env=env)
    if ls.returncode != 0:
        raise LookupError(f"{live}: the working line {tip} cannot be read: "
                          f"{ls.stderr.decode('utf-8', 'replace').strip()}")
    blobs: List[Tuple[str, str]] = []
    for ent in ls.stdout.split(b"\0"):
        if not ent:
            continue
        meta, _, path = ent.decode("utf-8", "replace").partition("\t")
        parts = meta.split()
        name = path.rsplit("/", 1)[-1]
        if len(parts) == 3 and parts[1] == "blob" and name.endswith(".json"):
            blobs.append((parts[2], name[:-len(".json")]))
    if not blobs:
        return {}
    cat = subprocess.run(["git", "-C", live, "cat-file", "--batch"], capture_output=True, env=env,
                         input="".join(sha + "\n" for sha, _ in blobs).encode("ascii"))
    if cat.returncode != 0:
        raise LookupError(f"{live}: the fold notes at {tip} cannot be read")
    out, pos, notes = cat.stdout, 0, {}
    for sha, key in blobs:
        nl = out.index(b"\n", pos)
        head = out[pos:nl].split()
        if len(head) != 3 or head[1] != b"blob":
            raise LookupError(f"{live}: {key}'s fold note at {tip} reads {out[pos:nl]!r}")
        size = int(head[2])
        notes[key] = out[nl + 1:nl + 1 + size].decode("utf-8")
        pos = nl + 1 + size + 1
    return notes


def check(cluster: str, root=REPO, *, state=None, text: Optional[str] = None) -> Tuple[Optional[FoldNote], List[str]]:
    """Read `cluster`'s note under `root` and judge it against the assignments ledger and `CL_DISPOSITION`.

    F238 / CL-1563: `text` is the note's bytes read elsewhere (the blob committed at the working line's tip,
    `handoff_check.line_note_text`); given, the file under `root` is not read and the judgement is the same."""
    if text is None:
        p = note_path(cluster, root)
        if not p.is_file():
            return None, [f"no fold note at {p.relative_to(Path(root)).as_posix()}"]
        text = p.read_text(encoding="utf-8")
    note, why = parse(text)
    if note is None:
        return None, why
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import id_registry as IR
    cur = AS.current(cluster, state=state if state is not None else AS.load())
    rows = cur.all_rows if cur is not None else []
    if cur is None:
        why.append(f"{cluster} has no hand in the assignments ledger")
    why += refusals(note, filed_as=cluster, cluster_rows=rows, disposition=IR.CL_DISPOSITION,
                    folded_done=IR.FOLDED_DONE)
    return note, why
