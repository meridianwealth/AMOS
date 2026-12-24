r"""PROMOTION — the LIVE-READY line of ARCH-06 §28 v1.7, clauses 28.A–28.C
(ledger addenda 929, 931 and 932, ruled by Hussain 2026-10-28; fault CL-426,
cluster F119-S28-RELEASE-FLOW).

THE GAP, NAMED (R3). Before this module nothing named a commit fit to run.
`tools/release.py build` exported whatever commit it was given and ran its
gate AFTER the export, so three releases (r20261020-0f2d6e1, r20261020-2cda514,
r20261027-21e165f) were exported and then read FAIL, and no session starting
new work could see whether the line behind it was green. Ruling 717's "a tested
commit" had no ref, tag or record.

WHAT THIS DOES.
  `LIVE_READY_REF`  `refs/heads/live-ready`: moved ONLY by `promote`, ONLY by a
                    fast-forward (compare-and-swap on the old value), ONLY to a
                    commit whose gate record PASSES on that commit's own bytes.
  the tag           one immutable annotated tag per promotion,
                    `live/r<YYYYMMDD>-<sha7>` (the release-id form), its message
                    naming the commit, its tree and the gate record's digest.
                    A tag is never re-pointed (git-tag(1)); an existing name
                    refuses the promotion.
  the chain         `data/governance/promotion_acts.jsonl`, the receipt chain's
                    format on its own locked file (as `release_acts.jsonl` is):
                    one row per attempt — PROMOTE, FAIL (with every failing node
                    attributed by changed module, 28.D) or REFUSED (lineage or
                    bytes). The row is written BEFORE the tag and the ref, the
                    estate's intent-first rule (`runtime/order_event_log.py`): a
                    ref moved without a row and a row without a moved ref are
                    both named by the nightly reader (CL-427).
  the verdict       `verdict` is a PURE function of a gate record (28.B):
                    the sealed suite RAN in both lanes with its partition whole;
                    every failing test or gate is CARRIED BY NAME with an OPEN
                    fault id; the carried set is a SUBSET of the last
                    promotion's (shrink-only, 28.B / R-GIT-3); the changed
                    modules' simulation gates read PASS or NONE (UNGATED,
                    INCOMPLETE and FAIL refuse — the release gate's own reading,
                    `release_gates.reading`); the decision replay was RECORDED
                    (RUN, or NONE when there is no current release).
  lineage           a commit that is not a descendant of the line's anchor is
                    REFUSED: the anchor is the live-ready tip, or, while the line
                    is ABSENT, the CURRENT release's commit — so the first
                    promotion cannot rewind what the loops already run.

WHY THE LINE IS NOT SEEDED (measured 2026-10-28, at amos-assistant's request
to measure before seeding at 556c49d7). The current release r20261017-556c49d
read PASS against "self (first release)": no simulation gate ran (the field is
absent from its stamp), its replay read NONE, and it has no build row on the
release-acts chain (it predates F109). Seeding live-ready there would write a
promotion row for a gate that never ran, which 28.A(ii) forbids. The anchor
rule above gives the same no-rewind property without that claim. The line is
therefore ABSENT until the first commit passes.

REFUSAL TEXT names the clause (`CLAUSE`), so a refused session meets the rule
at the act.

LIMITS, stated. With one Windows account, a `git branch -f live-ready` or a
`git tag -f` past this module is DETECTED by the nightly reader, never
prevented (28.G, R-GIT-6). A gate record is trusted as the record of what ran:
the digest proves the record was not edited after the row, not that the suite
it summarises was honest.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance import git_env

#: The clause every refusal names (amos-assistant's request, 2026-10-28).
CLAUSE = "ARCH-06 §28.A–28.B (v1.7, ledger addendum 932)"
#: Chosen a priori: a branch ref, so `git log live-ready` and the research
#: note's own wording (R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md §4.5, "git
#: branch -f live-ready") name the same thing. Moved only here.
LIVE_READY_REF = "refs/heads/live-ready"
LIVE_READY = "live-ready"
TAG_PREFIX = "live/"
ACTS_REL = os.path.join("data", "governance", "promotion_acts.jsonl")
#: The carried set lives IN THE COMMIT (read with `git show`), so it is a
#: function of the bytes being promoted, never of a working tree.
CARRIED_REL = "config/promotion_carried.json"

PROMOTE, FAIL, REFUSED = "promotion", "promotion_fail", "promotion_refused"
#: F119 / CL-953: an attempt killed before its verdict (its marker outlived its pid). Not a verdict.
LOST = "promotion_lost"
PASS = "PASS"
#: `release_gates.reading` statuses a promotion accepts: a PASS, or NONE —
#: nothing changed that a gate is owed for (docs, config, records only).
MC_ACCEPTED = ("PASS", "NONE")
#: The replay statuses that mean "recorded" (28.B): RUN, or NONE when no
#: current release exists or it predates the replay script.
REPLAY_ACCEPTED = ("RUN", "NONE")
GATE_PREFIX = "gate:"
#: Each failing node's message is kept to this many characters on the chain
#: row (chosen a priori: enough to read the assertion, small enough that a
#: 100-failure FAIL row stays under ~60 KB).
MESSAGE_CHARS = 300


class PromotionRefused(Exception):
    """Nothing moved. The message names the clause and the reason."""


def refusal(reason: str) -> str:
    return f"REFUSED under {CLAUSE}: {reason}"


# ------------------------------------------------------------ digests
def canonical(obj) -> bytes:
    """The receipt chain's canonical form (sorted keys, compact, ASCII)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def record_digest(record: Mapping) -> str:
    return hashlib.sha256(canonical(dict(record))).hexdigest()


# ------------------------------------------------------------ git
def _git(repo, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=check, env=git_env.scrubbed(), encoding="utf-8", errors="replace")


def resolve_commit(repo, rev: str) -> str:
    return _git(repo, "rev-parse", "--verify", f"{rev}^{{commit}}").stdout.strip()


def tree_of(repo, commit: str) -> str:
    return _git(repo, "rev-parse", "--verify", f"{commit}^{{tree}}").stdout.strip()


def live_ready_tip(repo) -> Optional[str]:
    r = _git(repo, "rev-parse", "--verify", "--quiet", f"{LIVE_READY_REF}^{{commit}}", check=False)
    return r.stdout.strip() or None


def is_ancestor(repo, older: str, newer: str) -> bool:
    return _git(repo, "merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


def tag_name(commit: str, on: str) -> str:
    """`live/r<YYYYMMDD>-<sha7>`, the release-id form (`release.release_id_for`)."""
    return f"{TAG_PREFIX}r{on.replace('-', '')}-{commit[:7]}"


def tags(repo) -> Dict[str, str]:
    """{tag name: the commit it peels to} for every `live/` tag."""
    out = _git(repo, "for-each-ref", "--format=%(refname:strip=2) %(*objectname) %(objectname)",
               f"refs/tags/{TAG_PREFIX}", check=False).stdout
    res = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            res[parts[0]] = parts[1] or parts[2]
        elif len(parts) == 2:              # a lightweight tag: no peeled object
            res[parts[0]] = parts[1]
    return res


def tag_message(repo, name: str) -> str:
    return _git(repo, "tag", "-l", "--format=%(contents)", name, check=False).stdout


# ------------------------------------------------------------ the chain
def acts_path(live) -> Path:
    return Path(live) / ACTS_REL


def read_acts(live) -> Tuple[List[dict], dict]:
    """(rows, posture) of the promotion chain; posture is the receipt verifier's."""
    from adaptive_apex.reporting import receipts as RC
    p = acts_path(live)
    post = RC.verify(str(p))
    rows, _torn = RC._read_rows(str(p))
    return [r for r in rows if "_unparseable" not in r], post


def append_act(live, *, kind: str, event: dict, on: str) -> dict:
    """One row under the chain's lock. Raises ValueError on a chain that does
    not verify (a row on a broken chain would launder the break)."""
    from adaptive_apex.reporting import receipts as RC
    p = acts_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    return RC.append(str(p), t=on, kind=kind, event=event)


def last_promotion(rows: Sequence[dict]) -> Optional[dict]:
    hit = None
    for r in rows:
        if r.get("kind") == PROMOTE:
            hit = r
    return hit


def promotion_of(rows: Sequence[dict], commit: str) -> Optional[dict]:
    """The PROMOTE row for exactly `commit`, or None."""
    hit = None
    for r in rows:
        if r.get("kind") == PROMOTE and (r.get("event") or {}).get("commit") == commit:
            hit = r
    return hit


# ------------------------------------------------------------ the carried set
def read_carried(repo, commit: str) -> Tuple[List[dict], str]:
    """(entries, problem) of the carried set AS COMMITTED at `commit`. No file
    is an empty set; an unreadable file is a problem, never an empty set."""
    r = _git(repo, "show", f"{commit}:{CARRIED_REL}", check=False)
    if r.returncode != 0:
        return [], ""
    try:
        doc = json.loads(r.stdout)
    except ValueError as exc:
        return [], f"{CARRIED_REL} at {commit[:12]} is not JSON ({exc})"
    entries = doc.get("carried") if isinstance(doc, dict) else None
    if not isinstance(entries, list):
        return [], f"{CARRIED_REL} at {commit[:12]} has no `carried` list"
    return entries, ""


def stale_carries(entries: Sequence, folded: Iterable[str]) -> List[dict]:
    """The carried entries whose fault is FOLDED (F118 / CL-753, session A7, 2026-11-16).

    `folded` is the ids with a disposition (`id_registry.CL_DISPOSITION`'s keys, bare or `CL-n`). A fold makes
    its fault not open, and `carried_problems` then refuses every entry still citing it, so EVERY promotion of
    the head was refused until someone noticed (CL-595's ten world tests, folded 11-11, were still carried on
    11-16). `tests/test_cl753_carried_follows_fold.py` holds the committed set to this rule, and a fold's focused
    set reaches that test, so a fold that leaves a stale carry fails before it lands. `tools/carried.py` retires
    or re-points a fault's carries.

    (Dated correction, 2026-11-18, F118 / CL-841, session A7: "fails before it lands" did not hold. The commit
    route runs no test and folds land with "Tests: none run", so eight folds landed stale carries. The landing
    check is `carried_landing_reasons`, run by `tools/safe_commit.py`.)"""
    f = {str(x).replace("CL-", "") for x in folded}
    return [e for e in entries
            if isinstance(e, dict) and str(e.get("fault", "")).replace("CL-", "") in f]


ID_REGISTRY_REL = "adaptive_apex/governance/id_registry.py"


def disposition_keys(text: Optional[str]) -> Optional[set]:
    """`CL_DISPOSITION`'s keys READ FROM SOURCE, never imported (F118 / CL-841, session A7, 2026-11-18).

    A commit is judged on the bytes it lands, so the table is read from those bytes by AST, not from whatever
    module this process imported. No file is no folds (an empty set). `None` means UNMEASURED: the table is not a
    plain literal (a `**` spread, a non-constant key) or is mutated after its literal (`CL_DISPOSITION[...] =`,
    `.update`, `|=`), so its keys cannot be read without running the module, and are never guessed."""
    if not text:
        return set()
    import ast
    import re
    if re.search(r"CL_DISPOSITION\s*(\[|\.update\b|\|=)", text):
        return None
    try:
        body = ast.parse(text).body
    except SyntaxError:
        return None
    for n in body:
        t = n.target if isinstance(n, ast.AnnAssign) else (
            n.targets[0] if isinstance(n, ast.Assign) and len(n.targets) == 1 else None)
        if getattr(t, "id", None) != "CL_DISPOSITION":
            continue
        if not isinstance(n.value, ast.Dict) or any(k is None for k in n.value.keys):
            return None
        try:
            return {str(ast.literal_eval(k)) for k in n.value.keys}
        except ValueError:
            return None
    return None


def _carried_of(text: Optional[str]) -> Optional[List[dict]]:
    if not text:
        return []
    try:
        doc = json.loads(text)
    except ValueError:
        return None
    entries = doc.get("carried") if isinstance(doc, dict) else None
    return entries if isinstance(entries, list) else None


def carried_landing_reasons(texts: Mapping[str, Optional[str]],
                            head_of: Callable[[str], Optional[str]]) -> List[str]:
    """The commit route's refusals for a commit that would make a carry cite a FOLDED fault (F118 / CL-841).

    CL-753 holds the committed carried set to `stale_carries` with a TEST, and the commit route runs no test, so
    eight folds in nine days (replayed over 248 commits, `research/R-CL841-stale-carry-at-landing.md`) landed a
    stale carry and the next promotion was refused. This reads the pair the commit LANDS: `texts` is {path: the
    text it lands}, `head_of(path)` is HEAD's text. It runs only when the commit changes `id_registry.py` or the
    carried config. Only NEW stale entries refuse; one HEAD already carries is inherited, printed and never
    refused, so a peer's leftover does not block unrelated work. An unreadable side is said and refuses nothing:
    the promotion's own `carried_problems` stays the authority."""
    if ID_REGISTRY_REL not in texts and CARRIED_REL not in texts:
        return []

    def side(path: str, landed: bool) -> Optional[str]:
        return texts[path] if landed and path in texts else head_of(path)

    keys_new, keys_head = (disposition_keys(side(ID_REGISTRY_REL, x)) for x in (True, False))
    car_new, car_head = (_carried_of(side(CARRIED_REL, x)) for x in (True, False))
    if keys_new is None or car_new is None:
        print(f"  carried follows fold (CL-841): {ID_REGISTRY_REL} or {CARRIED_REL} could not be read from the "
              "landed bytes; not checked")
        return []
    pair = lambda e: (str(e.get("fault")), str(e.get("node")))  # noqa: E731
    before = ({pair(e) for e in stale_carries(car_head, keys_head)}
              if keys_head is not None and car_head is not None else set())
    now = stale_carries(car_new, keys_new)
    inherited = [e for e in now if pair(e) in before]
    if inherited:
        print(f"  carried follows fold (CL-841): {len(inherited)} stale carr{'y' if len(inherited) == 1 else 'ies'} "
              f"already at HEAD, inherited and not refused: "
              f"{', '.join(sorted({str(e.get('fault')) for e in inherited}))}")
    fresh = [e for e in now if pair(e) not in before]
    out = []
    for fault in sorted({str(e.get("fault")) for e in fresh}):
        nodes = [str(e.get("node")) for e in fresh if str(e.get("fault")) == fault]
        out.append(f"{CARRIED_REL} would carry {len(nodes)} node(s) citing {fault}, which this commit's "
                   f"CL_DISPOSITION folds ({', '.join(nodes[:3])}{' ...' if len(nodes) > 3 else ''}): the next "
                   f"promotion would be refused on it (CL-841). Retire or re-point it IN THIS COMMIT: "
                   f"py -3.14 tools/carried.py retire {fault} --why TEXT --session S --on DATE --write "
                   f"(or --to CL-m for an open fault that now names the failure), then add {CARRIED_REL}.")
    return out


def carried_problems(entries: Sequence, open_faults: Optional[Iterable[str]] = None) -> List[str]:
    """Every entry needs a `node` and a `fault` (`CL-n`); with `open_faults`
    given, the fault must be one of them. Duplicates are named."""
    out, seen = [], set()
    known = set(open_faults) if open_faults is not None else None
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or not e.get("node") or not e.get("fault"):
            out.append(f"carried entry {i} lacks a node or a fault id: {e!r}")
            continue
        if not str(e["fault"]).startswith("CL-"):
            out.append(f"carried {e['node']!r} cites {e['fault']!r}, not a fault id (CL-n)")
        elif known is not None and e["fault"] not in known:
            out.append(f"carried {e['node']!r} cites {e['fault']}, which is not an open fault")
        if e["node"] in seen:
            out.append(f"carried {e['node']!r} is listed twice")
        seen.add(e["node"])
    return out


# ------------------------------------------------------------ the gate record
#: CL-526 (F118, 2026-11-04): the keys of one gate's run kept on the record
#: for every selected gate that did not read GREEN, so a failed promotion is
#: attributed from its OWN record: RED, TIMEOUT and ERROR read differently,
#: and a TIMEOUT carries the budget it ran out.
RUN_KEYS = ("verdict", "rc", "seconds", "budget_s", "slot_wait_s")


def _runs(results: Mapping[str, Mapping]) -> Dict[str, dict]:
    out = {}
    for g, r in sorted((results or {}).items()):
        r = r or {}
        if r.get("verdict") == "GREEN":
            continue
        row = {k: r.get(k) for k in RUN_KEYS if k in r}
        tail = r.get("tail") if r.get("tail") is not None else r.get("why")
        row["tail"] = str(tail or "")[-MESSAGE_CHARS:]
        out[g] = row
    return out


def _trim(not_passed: Mapping[str, Mapping]) -> Dict[str, dict]:
    return {k: {"outcome": v.get("outcome"), "message": str(v.get("message") or "")[:MESSAGE_CHARS]}
            for k, v in sorted(not_passed.items()) if v.get("outcome") in ("failed", "error")}


def _replay_counts(replay: Mapping) -> Optional[Dict[str, int]]:
    """F308 / CL-1322: the replay's legs by status (`window_restart.diff_replays`'
    CHANGED / UNCHANGED / UNMEASURED) and their total; None where the replay ran
    no legs at all (UNRUN, NONE, FAILED). A RECORD: no verdict reads it."""
    legs = replay.get("legs")
    if not isinstance(legs, Mapping):
        return None
    out = {"measured": len(legs), "CHANGED": 0, "UNCHANGED": 0, "UNMEASURED": 0}
    for v in legs.values():
        st = (v or {}).get("status")
        out[st if st in out else "UNMEASURED"] += 1
    return out


def gate_record(*, commit: str, tree: str, base: Optional[str], sealed: Mapping,
                mc: Mapping, replay: Mapping, carried: Sequence[dict],
                attributions: Optional[Mapping[str, List[str]]] = None) -> dict:
    """The record a promotion stands on, trimmed to what the verdict reads
    and what a person needs to attribute a failure. Its digest is what the
    tag and the chain row carry."""
    lanes = {}
    for lane, r in (sealed.get("lanes") or {}).items():
        lanes[lane] = {"status": r.get("status"), "counts": r.get("counts"),
                       "failing": _trim(r.get("not_passed") or {})}
    part = sealed.get("partition")
    return {
        "commit": commit, "tree": tree, "base": base,
        "sealed": {"commit": sealed.get("commit"), "vault_commit": sealed.get("vault_commit"),
                   "lanes": lanes, "partition_ok": None if part is None else bool(part.get("ok"))},
        "mc": {"status": mc.get("status"), "failing": sorted(mc.get("failing") or []),
               "missing": sorted(mc.get("missing") or []), "green": len(mc.get("green") or []),
               "ungated": len(mc.get("ungated") or []), "selected": mc.get("selected"),
               "base": mc.get("base"), "head": mc.get("head"),
               # CL-474 (R-CL474-1): the gates RED by ruling and read ACCEPTED, 28.B's carried
               # nodes, and the one list the reading applied
               "accepted": sorted(({"gate": a.get("gate"), "ruling": a.get("ruling")}
                                   for a in (mc.get("accepted") or [])), key=lambda a: str(a["gate"])),
               "accepted_entries": {g: (e or {}).get("ruling")
                                    for g, e in sorted((mc.get("accepted_entries") or {}).items())},
               # CL-526: each non-GREEN gate's own run, and the gates read STATE (CL-424)
               # with the declared files the copy lacked
               "runs": _runs(mc.get("results") or {}),
               "state": {g: sorted(v) for g, v in sorted((mc.get("state") or {}).items())},
               "history": (lambda h: None if h is None else {
                   k: h.get(k) for k in ("commit", "clean", "error") if k in h})(mc.get("history"))},
        "replay": {"status": replay.get("status"), "against": replay.get("against"),
                   "changed": sorted(replay.get("changed") or {}),
                   # F308 / CL-1322: what the replay MEASURED, so `changed: []` over no legs
                   # reads differently from `changed: []` over every leg (all 42 failed
                   # promotions to 2026-12-24 carried `changed: []` with no count)
                   "legs": _replay_counts(replay)},
        "carried": [{"node": e.get("node"), "fault": e.get("fault")} for e in carried],
        "attributions": {k: sorted(v) for k, v in sorted((attributions or {}).items())},
    }


def failing_nodes(record: Mapping) -> List[str]:
    """Every failing test (both lanes) and every failing gate, by name."""
    names = set()
    for r in ((record.get("sealed") or {}).get("lanes") or {}).values():
        names.update((r.get("failing") or {}).keys())
    for g in (record.get("mc") or {}).get("failing") or []:
        names.add(GATE_PREFIX + g)
    return sorted(names)


@dataclass
class Verdict:
    status: str                               # PASS or FAIL
    reasons: List[str] = field(default_factory=list)
    new_failures: List[str] = field(default_factory=list)
    stale_carried: List[str] = field(default_factory=list)   # carried, now passing: delete it
    grown: List[str] = field(default_factory=list)           # carried here, not at the last promotion

    @property
    def ok(self) -> bool:
        return self.status == PASS


REQUIRED_LANES = ("hermetic", "live")


def accepted_problems(record: Mapping, previous_record: Optional[Mapping]) -> Tuple[List[str], List[str]]:
    """F118 / CL-474 (RULED by Hussain, R-CL474-1, ledger addendum 1010): (reasons, grown) for
    the gates the release gate read ACCEPTED, which are 28.B's carried nodes. Each must name the
    ruling its entry in the applied list names. Against the last promotion's record, the
    accepted set may grow only by a gate whose entry is NEW: one absent from that record's list,
    or listed there under another ruling. A gate already listed then, now RED again, grew the
    carried set without a new entry and is refused."""
    mc = record.get("mc") or {}
    acc = {a.get("gate"): a.get("ruling") for a in (mc.get("accepted") or []) if isinstance(a, dict)}
    entries = mc.get("accepted_entries") or {}
    reasons = [f"accepted gate {g} names {r}, but the list the reading applied names "
               f"{entries.get(g) or 'no entry'}" for g, r in sorted(acc.items()) if entries.get(g) != r]
    grown: List[str] = []
    if previous_record is not None:
        pmc = previous_record.get("mc") or {}
        prev_acc = {a.get("gate") for a in (pmc.get("accepted") or []) if isinstance(a, dict)}
        prev_entries = pmc.get("accepted_entries") or {}
        grown = sorted(g for g in set(acc) - prev_acc if prev_entries.get(g) == entries.get(g))
        if grown:
            reasons.append(f"the accepted (carried) set GREW by {grown} without a new entry: each was "
                           "already listed under the same ruling at the last promotion (28.B, R-CL474-1)")
    return reasons, grown


def verdict(record: Mapping, *, commit: str, tree: str,
            previous_carried: Optional[Iterable[str]] = None,
            open_faults: Optional[Iterable[str]] = None,
            previous_record: Optional[Mapping] = None) -> Verdict:
    """28.B on one gate record. `previous_carried` is the carried set of the
    last PROMOTE row (None: no promotion yet, so nothing to shrink from), and
    `previous_record` its gate record, against which the ACCEPTED gates are read
    (CL-474, `accepted_problems`)."""
    reasons: List[str] = []
    if record.get("commit") != commit or record.get("tree") != tree:
        reasons.append(f"the gate record is for commit {str(record.get('commit'))[:12]} tree "
                       f"{str(record.get('tree'))[:12]}, not {commit[:12]} tree {tree[:12]}: "
                       "a record for other bytes promotes nothing")
    sealed = record.get("sealed") or {}
    if sealed.get("commit") and sealed.get("commit") != commit:
        reasons.append(f"the sealed suite ran on {str(sealed.get('commit'))[:12]}, not {commit[:12]}")
    lanes = sealed.get("lanes") or {}
    for lane in REQUIRED_LANES:
        st = (lanes.get(lane) or {}).get("status")
        if st != "RAN":
            reasons.append(f"the sealed suite's {lane} lane reads {st or 'ABSENT'}, not RAN")
    if sealed.get("partition_ok") is not True:
        reasons.append(f"the sealed suite's lane partition reads {sealed.get('partition_ok')}, not whole")
    mc = record.get("mc") or {}
    if mc.get("status") not in MC_ACCEPTED:
        reasons.append(f"the changed modules' simulation gates read {mc.get('status')} "
                       f"(failing {mc.get('failing') or 'none'}, missing {mc.get('missing') or 'none'}); "
                       f"a promotion needs {' or '.join(MC_ACCEPTED)}")
    rp = record.get("replay") or {}
    if rp.get("status") not in REPLAY_ACCEPTED:
        reasons.append(f"the decision replay reads {rp.get('status')}, not recorded")
    carried = record.get("carried") or []
    reasons += carried_problems(carried, open_faults)
    carried_names = {e.get("node") for e in carried if isinstance(e, dict)}
    failing = failing_nodes(record)
    new = [n for n in failing if n not in carried_names]
    # a failing GATE carried by name excuses the gate's FAIL status above only
    # when every failing gate is carried and nothing else is wrong with mc
    # (a FAIL naming NO failing gate is never excused: `all([])` is vacuously
    # true, and was, until the parametrised test caught it)
    mc_fail_all_carried = (mc.get("status") == "FAIL" and not mc.get("missing")
                           and bool(mc.get("failing"))
                           and all((GATE_PREFIX + g) in carried_names for g in mc.get("failing")))
    if mc_fail_all_carried:
        reasons = [r for r in reasons if not r.startswith("the changed modules' simulation gates")]
    if new:
        reasons.append(f"{len(new)} failing node(s) not carried by name with a fault id: "
                       + ", ".join(new[:12]) + (" ..." if len(new) > 12 else ""))
    grown: List[str] = []
    if previous_carried is not None:
        prev = set(previous_carried)
        grown = sorted(carried_names - prev)
        if grown:
            reasons.append(f"the carried set GREW by {grown}: it may only shrink (28.B, R-GIT-3); "
                           "a new failure is fixed, not carried")
    acc_reasons, acc_grown = accepted_problems(record, previous_record)       # CL-474
    reasons += acc_reasons
    grown = sorted(set(grown) | {GATE_PREFIX + g for g in acc_grown})
    stale = sorted(carried_names - set(failing))
    return Verdict(PASS if not reasons else "FAIL", reasons, new, stale, grown)


# ------------------------------------------------------------ attribution (28.D)
def attribute(failing: Iterable[str], changed: Iterable[str],
              modules_of: Callable[[str], Iterable[str]]) -> Dict[str, List[str]]:
    """{failing node: the CHANGED modules it reaches}. `modules_of(node)`
    returns the repo-relative module files the node's test file (or gate)
    reaches; an empty list means no changed module is reached, which the
    record names as an unattributed failure."""
    ch = set(changed)
    return {n: sorted(set(modules_of(n)) & ch) for n in failing}


# ------------------------------------------------------------ the act
@dataclass
class Outcome:
    status: str                    # PROMOTE, FAIL or REFUSED
    commit: str
    row: Optional[dict] = None
    tag: Optional[str] = None
    reasons: List[str] = field(default_factory=list)
    verdict: Optional[Verdict] = None


def anchor(repo, live) -> Tuple[Optional[str], str]:
    """(the commit a promotion must descend from, where it came from)."""
    tip = live_ready_tip(repo)
    if tip:
        return tip, LIVE_READY
    from adaptive_apex.governance import live_root as LR
    cur = LR.release_state(live).get("current")
    st = LR.stamp(LR.releases_dir(live) / cur) if cur else None
    if st and st.get("commit"):
        return st["commit"], f"current release {cur}"
    return None, "none (no live-ready line and no current release)"


def lineage_problem(repo, commit: str, anc: Optional[str], source: str) -> str:
    if anc is None:
        return ""
    if commit == anc:
        return f"{commit[:12]} IS the {source} already: nothing to promote"
    if not is_ancestor(repo, anc, commit):
        return (f"{commit[:12]} does not descend from the {source} {anc[:12]}: the live-ready line is "
                "never rewound or re-pointed (28.A(ii))")
    return ""


def tag_body(commit: str, tree: str, digest: str, seq_hint: str = "") -> str:
    """The SUBJECT is exactly "promotion of <full sha>" — git reads a tag's
    subject as its whole first PARAGRAPH, so the blank line after it is
    load-bearing: `repo_watch`'s protected-ref table (CL-431, d6ba1c5d)
    recognises a promotion tag by that subject (measured: without the blank
    line it read PROTECTED_REF_UNRECOGNISED)."""
    return (f"promotion of {commit}\n\ntree {tree}\ngate-record-sha256 {digest}\n"
            f"clause {CLAUSE}\n{seq_hint}").rstrip() + "\n"


def promote(repo, live, commit: str, record: Mapping, *, on: str, session: str,
            open_faults: Optional[Iterable[str]] = None) -> Outcome:
    """Promote `commit` on `record`, or record why not. Never raises for a
    FAIL or a lineage refusal: both are rows. Raises PromotionRefused only
    when nothing could be recorded (a broken chain)."""
    full = resolve_commit(repo, commit)
    tree = tree_of(repo, full)
    digest = record_digest(record)
    rows, post = read_acts(live)
    from adaptive_apex.reporting import receipts as RC
    if post["posture"] not in (RC.VALID, RC.EMPTY):
        raise PromotionRefused(refusal(f"the promotion chain reads {post['posture']} ({post['reason']}); "
                                       "its repair is an operator act"))
    anc, source = anchor(repo, live)
    base_ev = {"commit": full, "tree": tree, "record_digest": digest, "session": session,
               "anchor": anc, "anchor_source": source}
    lp = lineage_problem(repo, full, anc, source)
    if lp:
        row = append_act(live, kind=REFUSED, event={**base_ev, "reasons": [lp]}, on=on)
        return Outcome(REFUSED, full, row, None, [refusal(lp)])
    last = last_promotion(rows)
    prev_carried = None if last is None else [e.get("node") for e in (last["event"].get("carried") or [])]
    v = verdict(record, commit=full, tree=tree, previous_carried=prev_carried, open_faults=open_faults,
                previous_record=None if last is None else last["event"].get("record"))
    if not v.ok:
        ev = {**base_ev, "reasons": v.reasons, "new_failures": v.new_failures, "grown": v.grown,
              "stale_carried": v.stale_carried, "record": dict(record)}
        row = append_act(live, kind=FAIL, event=ev, on=on)
        return Outcome(FAIL, full, row, None, [refusal(r) for r in v.reasons], v)
    name = tag_name(full, on)
    if name in tags(repo):
        lp = f"tag {name} already exists: a tag is never re-pointed or re-made"
        row = append_act(live, kind=REFUSED, event={**base_ev, "reasons": [lp]}, on=on)
        return Outcome(REFUSED, full, row, None, [refusal(lp)])
    old = live_ready_tip(repo)
    ev = {**base_ev, "tag": name, "old": old, "carried": list(record.get("carried") or []),
          "stale_carried": v.stale_carried, "record": dict(record)}
    row = append_act(live, kind=PROMOTE, event=ev, on=on)          # intent first
    _git(repo, "tag", "-a", name, full, "-m", tag_body(full, tree, digest, f"chain seq {row['seq']}"))
    # compare-and-swap: refuses if live-ready moved since `old` was read
    _git(repo, "update-ref", "-m", f"promote {name}", LIVE_READY_REF, full, old or ("0" * 40))
    return Outcome(PROMOTE, full, row, name, [], v)


def is_promoted(repo, live, commit: str) -> Tuple[bool, str, Optional[dict]]:
    """(promoted, why, row) for `tools/release.py build`: the commit has a
    PROMOTE row on a chain that verifies AND its tag exists and peels to it.
    The live-ready tip is not required: an older promoted commit stays
    exportable (a rollback target)."""
    from adaptive_apex.reporting import receipts as RC
    full = resolve_commit(repo, commit)
    rows, post = read_acts(live)
    if post["posture"] not in (RC.VALID, RC.EMPTY):
        return False, f"the promotion chain reads {post['posture']}", None
    row = promotion_of(rows, full)
    if row is None:
        return False, f"{full[:12]} has no promotion row on {ACTS_REL}", None
    t = row["event"].get("tag")
    if tags(repo).get(t) != full:
        return False, f"its promotion row names tag {t}, which does not peel to {full[:12]}", row
    if not is_ancestor(repo, full, live_ready_tip(repo) or full):
        return False, f"{full[:12]} is not on the live-ready line", row
    return True, f"promoted as {t} (chain seq {row['seq']})", row


# ------------------------------------------------------------ one attempt at a time (CL-427)
#: A control file, like a daemon's pid file: which promotion attempt is
#: running. Written exclusively by `attempt_lock`, removed when the attempt
#: ends; a file whose pid is dead is STALE and is replaced, never trusted.
ATTEMPT_REL = os.path.join("data", "governance", "promotion_attempt.json")


def attempt_path(live) -> Path:
    return Path(live) / ATTEMPT_REL


#: OpenProcess's two failures that answer the question (Microsoft, System Error Codes): the pid
#: names no process (87), or it names one this process may not open (5) -- which EXISTS (CL-1078).
_ERROR_ACCESS_DENIED = 5
_ERROR_INVALID_PARAMETER = 87
#: a writer's process is created BEFORE it writes its record; this much clock slack is allowed
#: (chosen a priori: the 2 s the estate's other create-time readers use, loop_record.process_alive
#: and daemon_manager._alive)
_CREATED_SLACK_S = 2.0


def _open_state(pid: int):
    """Windows: ("OPEN", exit_code_or_None, 0), ("NONE", None, err) when the pid names no process,
    or ("REFUSED", None, err) when it names one this process may not open, or another failure."""
    import ctypes
    import ctypes.wintypes as W
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = W.HANDLE
    h = k.OpenProcess(0x1000, False, int(pid))             # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        err = ctypes.get_last_error()
        return ("NONE" if err == _ERROR_INVALID_PARAMETER else "REFUSED"), None, err
    try:
        code = W.DWORD()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        return "OPEN", (int(code.value) if ok else None), 0
    finally:
        k.CloseHandle(h)


def _created_at(pid: int) -> Optional[float]:
    """The process's creation time (epoch s), or None when it cannot be read. psutil reads it
    for a process that refuses OpenProcess too (from the system's process list)."""
    try:
        import psutil
        return float(psutil.Process(int(pid)).create_time())
    except Exception:                                      # noqa: BLE001 - None is "not read"
        return None


def _pid_alive(pid: int, *, written_at: Optional[float] = None) -> bool:
    """Is the process `pid` running -- and, given `written_at` (when its record was written, epoch
    s), is it the record's writer? F118 / CL-1078: a process this session may not OPEN (another
    user's, an elevated S4U task's, CL-1049) EXISTS; only "no such process" reads as gone. A
    failure that cannot be told apart reads as running: every caller treats "dead" as licence to
    reap, record LOST or replace, and "running" only as wait. A pid alive now but created after
    `written_at` is a REUSED pid (LWN 794707), not the writer, and reads as gone; without
    `written_at`, or when the creation time cannot be read, a reused pid still reads as running."""
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        state, code, _err = _open_state(int(pid))
        if state == "NONE":
            return False
        if state == "OPEN" and code is not None and code != 259:     # STILL_ACTIVE
            return False
    else:
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass                                           # EPERM: it exists, it is not ours
        except OSError:
            return False
    if written_at is not None:
        ct = _created_at(int(pid))
        if ct is not None and ct > float(written_at) + _CREATED_SLACK_S:
            return False
    return True


def _written_at(p: Path) -> Optional[float]:
    try:
        return p.stat().st_mtime
    except OSError:
        return None


def running_attempt(live) -> Optional[dict]:
    """The attempt now running, or None (no file, or a STALE one)."""
    p = attempt_path(live)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if _pid_alive(int(doc.get("pid") or 0), written_at=_written_at(p)) else None


RUNS_DIR = os.path.join("data", "governance", "promotion_runs")


def lost_attempt(live) -> Optional[dict]:
    """F119 / CL-953: the marker of an attempt that was KILLED, or None. `attempt_lock` removes its
    marker on every ending a process sees (a pass, a failure, an exception), so a marker whose pid is
    dead was left by an ending it never saw: a restart, a kill. Read-only. The pid test is the one
    `running_attempt` uses, with its limit: a reused pid reads as running (LWN 794707).
    CL-1078: unless its creation time is read and is after the marker was written."""
    p = attempt_path(live)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or _pid_alive(int(doc.get("pid") or 0), written_at=_written_at(p)):
        return None
    out = dict(doc)
    try:
        out["marker_written"] = _dt_utc(p.stat().st_mtime)
    except OSError:
        out["marker_written"] = None
    log = Path(live) / RUNS_DIR / f"{doc.get('on')}.log"
    out["log"], out["log_last_written"], out["log_last_line"] = str(log), None, None
    try:
        out["log_last_written"] = _dt_utc(log.stat().st_mtime)
        lines = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
        out["log_last_line"] = lines[-1].strip()[:MESSAGE_CHARS] if lines else None
    except OSError:
        pass
    return out


def _dt_utc(ts: float) -> str:
    """A file's own mtime as UTC text: evidence of when the dead attempt last wrote, never a decision."""
    import datetime as _dt
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record_lost(live, doc: Mapping, *, on: str, found_by: str) -> dict:
    """One LOST row on the chain for the killed attempt `doc` (from `lost_attempt`), dated `on`, the
    day it was found; `started_on` is the day it began. It is never a verdict (THE DAY's attempt
    kinds stay PROMOTE, FAIL and REFUSED): it says the line went without one, and why."""
    ev = {"commit": doc.get("commit"), "started_on": doc.get("on"), "pid": doc.get("pid"),
          "session": doc.get("session"), "found_by": found_by,
          "marker_written": doc.get("marker_written"), "log": doc.get("log"),
          "log_last_written": doc.get("log_last_written"), "log_last_line": doc.get("log_last_line")}
    return append_act(live, kind=LOST, event=ev, on=on)


class AttemptRunning(Exception):
    """Another promotion attempt holds the lock; nothing was started."""


class attempt_lock:
    """`with attempt_lock(live, commit, on=..., session=...):` — one attempt
    at a time. Refuses (AttemptRunning) while a live attempt holds it."""

    def __init__(self, live, commit: str, *, on: str, session: str):
        self.p = attempt_path(live)
        self.doc = {"pid": os.getpid(), "commit": commit, "on": on, "session": session}

    def __enter__(self):
        self.p.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(str(self.p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                cur = running_attempt(self.p.parent.parent.parent)
                if cur is not None:
                    raise AttemptRunning(f"attempt on {str(cur.get('commit'))[:12]} by pid {cur.get('pid')} "
                                         f"(session {cur.get('session')}) is running")
                # F119 / CL-953: a stale marker IS a lost attempt (attempt_lock's own exit removes the
                # marker on every ending but a kill): record it on the chain BEFORE the marker goes
                stale = lost_attempt(self.p.parent.parent.parent)
                if stale is not None:
                    try:
                        record_lost(self.p.parent.parent.parent, stale, on=self.doc["on"],
                                    found_by=self.doc["session"])
                    except Exception as exc:        # noqa: BLE001 - a broken chain must not wedge the line
                        import sys
                        print(f"  CL-953: the lost attempt (pid {stale.get('pid')}) could NOT be recorded: "
                              f"{type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
                try:
                    os.remove(str(self.p))                    # stale: its pid is dead
                except OSError:
                    pass
                continue
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self.doc, fh)
            return self
        raise AttemptRunning(f"{self.p} could not be taken")

    def __exit__(self, *exc):
        try:
            doc = json.loads(self.p.read_text(encoding="utf-8"))
            if doc.get("pid") == self.doc["pid"]:
                os.remove(str(self.p))
        except (OSError, ValueError):
            pass
        return False


def attempts_on(rows: Sequence[dict], on: str) -> List[dict]:
    """Every attempt row (PROMOTE, FAIL, REFUSED) dated `on`."""
    return [r for r in rows if r.get("kind") in (PROMOTE, FAIL, REFUSED) and str(r.get("t")) == on]


# ------------------------------------------------------------ the line, as read at a hand (28.D)
def read_line(repo, live) -> dict:
    """What ARCH-06 §28.D (R-GIT-2) has the hand record: the working HEAD,
    the live-ready tip, the newest attempt and the current release. Read-only;
    every field is None when it cannot be read, never a guess."""
    from adaptive_apex.governance import live_root as LR
    out: dict = {"head": None, "live_ready": None, "newest_attempt": None, "current_release": None}
    try:
        out["head"] = resolve_commit(repo, "HEAD")
    except Exception:                               # noqa: BLE001 - a hand never fails on the read
        pass
    out["live_ready"] = live_ready_tip(repo)
    try:
        rows, _ = read_acts(live)
        att = [r for r in rows if r.get("kind") in (PROMOTE, FAIL, REFUSED)]
        if att:
            ev = att[-1].get("event") or {}
            out["newest_attempt"] = {"kind": att[-1]["kind"], "commit": ev.get("commit"),
                                     "on": att[-1].get("t"), "seq": att[-1].get("seq")}
    except Exception:                               # noqa: BLE001
        pass
    out["current_release"] = (LR.release_state(live) or {}).get("current")
    return out
