"""Is a register row's fix in the code the standing loops RUN? F295 / CL-1285.

THE GAP, NAMED BEFORE THE BUILD (R3). A row's Status moves to FIXED when its build lands on the
working line; the standing loops run the ADOPTED release (`releases/current`, CL-244), exported
from an earlier commit and adopted later, by Hussain's act. Nothing recorded, per row, whether the
build it cites is an ancestor of that release, so FIXED meant "on the line" and every reader of the
register read it as "in effect". Measured 2026-12-24 (research/R-CL1285-fixed-not-adopted.md §5):
325 of 1,091 FIXED rows cite only builds the adopted release r20261207-0ba5bb7 does not contain,
65 more cite some, and no Status field, reader or digest line said so.

WHAT THIS DOES, and what the check does not require.
  `reach_of`     one row's REACH, derived from git ancestry and never hand-entered: LIVE (every
                 cited commit is in the adopted release), NOT_ADOPTED (none is, at least one is on
                 the line), PARTLY, OFF_LINE (cited commits on no line the live tree holds: a
                 worktree branch that never landed, or a rewritten one), UNCITED (no repo commit
                 cited, so unproven either way, never read as LIVE).
  `carried_by`   for a row not yet live, the newest BUILT, unadopted release that holds every
                 outside commit: what adopting it would make live. The check asked only for the gap
                 to be named; this tells the adopter what a given adoption buys.
  `describe` / `digest_lines`  the daily digest's line (`alerts/rules.py` `digest`): counts by
                 reach, the adopted release and its commit, the carrying release, the first rows.
  `read_census`  the git layer: three rev-lists and one cat-file batch, not a call per row.

WHAT IT DOES NOT DO. It writes no Status cell and adds no Status word: reach changes by an
ADOPTION act, not by a row edit, so a stored word would be stale the moment a release is adopted
(the same reason deployment trackers derive "deployed" from the deployed SHA's ancestry; §3 of the
note). It does not change any reader's OPEN reading: a FIXED row not yet adopted is built work
waiting on adoption, and reading it OPEN would hand finished work to a builder again
(`tests/test_cl1285_fix_adoption.py` pins `red_routing.row_reads_open`). It reads no clock. A
cited commit squashed or cherry-picked onto the line under another id reads OFF_LINE, said, never
LIVE. Vault hashes in a Status cell do not resolve in the repo and are dropped (disclosed in §5).
"""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import AbstractSet, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

LIVE, NOT_ADOPTED, PARTLY, OFF_LINE, UNCITED = "LIVE", "NOT_ADOPTED", "PARTLY", "OFF_LINE", "UNCITED"
STATES = (LIVE, NOT_ADOPTED, PARTLY, OFF_LINE, UNCITED)

#: A commit that changes ONLY these paths is a RECORD, not code a loop runs: research notes,
#: artifacts, tests and Markdown. CHOSEN A PRIORI: a release exports the whole tree but `data/`
#: and `legend/` (`release.EXCLUDE_TREES`), yet no standing loop imports a test or executes a note,
#: so such a commit outside the release cannot make a fix absent from what runs. Measured reason
#: (note §5): CL-990's cell cites its build ac1a667a (in the release) and the research commit
#: db2041f8 (not), and read PARTLY without this.
RECORD_PREFIXES = ("research/", "artifacts/", "tests/")
RECORD_SUFFIXES = (".md",)


def is_record_path(path: str) -> bool:
    p = path.replace("\\", "/")
    return p.startswith(RECORD_PREFIXES) or p.lower().endswith(RECORD_SUFFIXES)


#: How many not-live rows the digest names before it gives the rest as a count. CHOSEN A PRIORI to
#: keep one digest inside Telegram's 4,096 characters, as `alerts.rules.DIGEST_NAMED_MAX` is; it
#: decides only how much is printed, never a state.
NAMED_MAX = 12

_STRUCK = re.compile(r"~~.*?~~", re.S)
_HEX = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
_WORD = re.compile(r"[A-Z][A-Z_-]*")


def _live_text(cell: Optional[str]) -> str:
    return _STRUCK.sub("", cell or "").strip().lstrip("*_ ")


def status_word(cell: Optional[str]) -> str:
    """The Status cell's first word, struck text removed, upper-cased ("" when none)."""
    m = _WORD.match(_live_text(cell).upper())
    return m.group(0) if m else ""


def cited_tokens(cell: Optional[str]) -> List[str]:
    """Hex tokens of 7-40 characters in the Status cell's live (unstruck) text, first-seen order."""
    return list(dict.fromkeys(_HEX.findall(_live_text(cell))))


@dataclass(frozen=True)
class Reach:
    row: str
    word: str
    state: str
    cited: Tuple[str, ...]          # resolved repo commits, full ids
    outside: Tuple[str, ...]        # on the line, not in the adopted release, changing code
    record_only: Tuple[str, ...]    # on the line, not in the adopted release, changing only records
    off_line: Tuple[str, ...]       # on no line the live tree holds
    carried_by: Optional[str]       # newest built release holding every outside commit


def reach_of(row: str, word: str, commits: Sequence[str], *, adopted: AbstractSet[str],
             line: AbstractSet[str], built: Sequence[Tuple[str, AbstractSet[str]]] = (),
             record: AbstractSet[str] = frozenset()) -> Reach:
    """One row's reach. `adopted` and `line` are the commit sets reachable from the adopted
    release's commit and from the live tree's HEAD; `built` is (release id, its reachable set),
    newest first; `record` the commits that change only records (`is_record_path`). A record
    commit outside the release is set aside, never counted as the fix: a row citing nothing
    else reads UNCITED, not LIVE."""
    allc = tuple(dict.fromkeys(commits))
    rec = tuple(c for c in allc if c not in adopted and c in line and c in record)
    cs = tuple(c for c in allc if c not in rec)
    inside = [c for c in cs if c in adopted]
    outside = tuple(c for c in cs if c not in adopted and c in line)
    off = tuple(c for c in cs if c not in adopted and c not in line)
    if not cs:
        state = UNCITED
    elif len(inside) == len(cs):
        state = LIVE
    elif not inside and not outside:
        state = OFF_LINE
    elif not inside:
        state = NOT_ADOPTED
    else:
        state = PARTLY
    carried = None
    if outside and not off:
        carried = next((rid for rid, s in built if all(c in s for c in outside)), None)
    return Reach(row, word, state, allc, outside, rec, off, carried)


def reaches(rows: Iterable[Tuple[str, str]], resolve: Callable[[List[str]], Mapping[str, Optional[str]]],
            *, adopted: AbstractSet[str], line: AbstractSet[str],
            built: Sequence[Tuple[str, AbstractSet[str]]] = (),
            records: Optional[Callable[[List[str]], AbstractSet[str]]] = None) -> List[Reach]:
    """Every row whose Status does not read OPEN (the readers' own reading), with its reach.
    `resolve` maps tokens to full commit ids, None for a token that names no repo commit."""
    rows = [(r, c) for r, c in rows if not _live_text(c).upper().startswith("OPEN")]
    toks = sorted({t for _, c in rows for t in cited_tokens(c)})
    sha = dict(resolve(toks)) if toks else {}
    outside = sorted({s for s in sha.values() if s and s not in adopted and s in line})
    record = frozenset(records(outside)) if (records and outside) else frozenset()
    out = []
    for r, c in rows:
        commits = [sha[t] for t in cited_tokens(c) if sha.get(t)]
        out.append(reach_of(r, status_word(c), commits, adopted=adopted, line=line, built=built,
                            record=record))
    return out


@dataclass(frozen=True)
class Census:
    adopted_release: Optional[str]
    adopted_commit: Optional[str]
    line_commit: Optional[str]
    built: Tuple[str, ...]          # built, unadopted releases newer than the adopted one, newest first
    reaches: Tuple[Reach, ...]

    def counts(self, word: Optional[str] = None) -> Counter:
        return Counter(r.state for r in self.reaches if word is None or r.word == word)


# ------------------------------------------------------------------ the git layer -----------------

def _git(repo, args: List[str], env, inp: Optional[str] = None) -> str:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       input=inp, env=env, check=True)
    return p.stdout


def _resolver(repo, env) -> Callable[[List[str]], Dict[str, Optional[str]]]:
    def resolve(toks: List[str]) -> Dict[str, Optional[str]]:
        out = _git(repo, ["cat-file", "--batch-check=%(objectname) %(objecttype)"], env,
                   "".join(t + "^{commit}\n" for t in toks)).splitlines()
        got: Dict[str, Optional[str]] = {}
        for t, line in zip(toks, out):
            p = line.split()
            got[t] = p[0] if len(p) == 2 and p[1] == "commit" else None
        return got
    return resolve


def _recorder(repo, env) -> Callable[[List[str]], frozenset]:
    """The commits, of those given, whose every changed path is a record (one `git log --stdin`)."""
    def records(shas: List[str]) -> frozenset:
        out = _git(repo, ["log", "--no-walk=unsorted", "--stdin", "--name-only", "--format=@%H", "-m",
                          "--first-parent"], env, "".join(s + "\n" for s in shas))
        paths: Dict[str, List[str]] = {}
        cur = None
        for line in out.splitlines():
            if line.startswith("@"):
                cur = line[1:].strip(); paths.setdefault(cur, [])
            elif line.strip() and cur:
                paths[cur].append(line.strip())
        return frozenset(c for c, ps in paths.items() if ps and all(is_record_path(p) for p in ps))
    return records


def _reachable(repo, rev: str, env) -> frozenset:
    return frozenset(_git(repo, ["rev-list", rev], env).split())


def register_rows(vault=None) -> List[Tuple[str, str]]:
    """(CL-n, Status cell) for every CL row of the fault log whose Status can be read."""
    from adaptive_apex.governance.id_registry import build_index
    rows = []
    for i in build_index(vault).issuances:
        if i.prefix != "CL":
            continue
        try:
            rows.append((f"CL-{i.local}", i.cell("Status")))
        except Exception:                               # noqa: BLE001 - a row of unknown shape cites nothing
            continue
    return rows


def _stamp_commit(folder: Path) -> Optional[str]:
    try:
        with open(folder / "RELEASE.json", encoding="utf-8") as fh:
            return str(json.load(fh).get("commit") or "") or None
    except (OSError, ValueError):
        return None


def read_census(live, *, rows: Optional[Iterable[Tuple[str, str]]] = None, vault=None,
                env: Optional[Mapping[str, str]] = None) -> Census:
    """The census against the live tree's adopted release. Raises `LookupError` when no release is
    adopted or its stamp names no commit: no adopted release is a condition to say, never "all live"."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance.git_env import scrubbed
    env = dict(env) if env is not None else scrubbed()
    live = Path(live)
    state = LR.release_state(live)
    cur = state.get("current")
    if not cur:
        raise LookupError(f"no adopted release in {live / LR.STATE_REL}")
    rdir = LR.releases_dir(live)
    adopted_commit = _stamp_commit(rdir / cur)
    if not adopted_commit:
        raise LookupError(f"the adopted release {cur} carries no readable commit in {rdir / cur / 'RELEASE.json'}")
    head = _git(live, ["rev-parse", "HEAD"], env).strip()
    adopted, line = _reachable(live, adopted_commit, env), _reachable(live, head, env)
    built: List[Tuple[str, frozenset]] = []
    for folder in sorted((p for p in rdir.iterdir() if p.is_dir() and p.name != cur and p.name != LR.CURRENT_LINK),
                         key=lambda p: p.name, reverse=True):
        c = _stamp_commit(folder)
        if c and c not in adopted and c in line:
            built.append((folder.name, _reachable(live, c, env)))
    rs = reaches(register_rows(vault) if rows is None else rows, _resolver(live, env),
                 adopted=adopted, line=line, built=built, records=_recorder(live, env))
    return Census(cur, adopted_commit, head, tuple(b for b, _ in built), tuple(rs))


# ------------------------------------------------------------------ the words ---------------------

def describe(c: Census, named: int = NAMED_MAX) -> List[str]:
    fx = c.counts("FIXED"); n_fx = sum(fx.values())
    allc = c.counts()
    lines = [f"fixes in the code the loops run: adopted release {c.adopted_release} "
             f"({(c.adopted_commit or '?')[:9]}), line {(c.line_commit or '?')[:9]}; "
             f"{fx[NOT_ADOPTED]} of {n_fx} FIXED rows cite only builds it does not contain, "
             f"{fx[PARTLY]} some, {fx[OFF_LINE]} only builds on no line, {fx[UNCITED]} no repo commit"]
    others = {s: allc[s] - fx[s] for s in (NOT_ADOPTED, PARTLY)}
    if any(others.values()):
        lines.append(f"  other finished words (BUILT, DONE, CLOSED, ...): {others[NOT_ADOPTED]} not adopted, "
                     f"{others[PARTLY]} partly")
    waiting = [r for r in c.reaches if r.state in (NOT_ADOPTED, PARTLY)]
    if c.built:
        by = Counter(r.carried_by for r in waiting)
        lines.append("  built, not adopted: " + ", ".join(f"{b} would make {by[b]} live" for b in c.built)
                     + f"; {by[None]} wait on a release not yet built")
    else:
        lines.append(f"  no built release carries any of the {len(waiting)}: a release must be built first")
    if waiting:
        shown = ", ".join(r.row for r in waiting[:named])
        lines.append(f"  not live: {shown}" + (f" and {len(waiting) - named} more" if len(waiting) > named else ""))
    return lines


def digest_lines(root: str, *, vault=None) -> List[str]:
    """The digest's lines for the live tree that owns `root`; one UNREAD line when it cannot read."""
    try:
        from adaptive_apex.governance.live_root import live_root
        return describe(read_census(live_root(root), vault=vault))
    except Exception as e:                                  # noqa: BLE001 - said, never silent
        return [f"fixes in the code the loops run: UNREAD ({e!r})"[:240]]
