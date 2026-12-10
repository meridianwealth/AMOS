r"""EXTERNAL FINDINGS INTAKE — every finding of a commissioned external report, listed on receipt and read
against the fault register (F27 / CL-1262, session A10, 2026-12-10). PROVISIONAL R-CL1262-1: built on the
READY four-step note `research/R-CL1262-external-intake-four-steps.md` (recommendation R-a; gate
`scripts/mc_cl1262_intake.py`, pre-registered at 3b6a7ed5, results 7739a5df, O4 ADOPT). Whether every external
finding MUST receive a disposition, and who carries the intake, is Hussain's call; until he rules, the
receiving session seeds the list (today amos-assistant) and any session disposes an entry.

THE GAP, NAMED (R3). A fault entered the register only when a session drafted it; nothing recorded which
findings of an external report were taken in, covered, rejected or deferred. Measured 2026-12-10: of the 25
items CL-1262 names, 18 had no row of their own ten days after the 2026-11-30 report, and 7 of the 25 bare ids
(L02, B02, I09, L01, I04, E04, D03) are also register row ids, so a bare-id grep cannot tell coverage from
collision.

THE LIST. One JSON file per report under `governance/external_intake/<REPORT>.json`:
    {"report": "R01-EXT-2026-11-30", "title": ..., "received": "YYYY-MM-DD", "carried_by": "<session>",
     "source": "<where the report is>", "findings": [{"id": "K10", "text": "...", "disposition": "..."}]}
A disposition is PENDING (the default), `ROW CL-n` (logged from this finding), `COVERED CL-n` (an existing row
carries it), `REJECTED: <reason>` or `DEFERRED <YYYY-MM-DD>: <reason>`. Rejection carries its reason (GAO
Yellow Book 2018 para 9.52: auditors *"should explain in the report their reasons for disagreement"*).

THE READER (`intake_status`). One reading per finding: WRONG (a row the register does not hold, a withdrawn id,
a REJECTED without a reason of 20+ characters, a DEFERRED without a date, an unknown disposition), DUE (a
DEFERRED whose date has come; `on` is a parameter, never the clock), PENDING, or OK; CITED when a register row
carries the QUALIFIED id `<REPORT>:<ID>` (the door writes it), and `bare` naming rows that carry only the bare id
(candidates, never coverage).

THE DOOR'S PART (`tools/log_fault.py`). A draft's `sources` must be qualified ids a list holds; the door writes
them into the row's Evidence cell, and flips a PENDING entry to `ROW CL-n` inside its lock.

WHAT THE CHECK DOES NOT REQUIRE, and this does: the row asks for a route; this also reads every disposition
against the register, so a list that rots or names a dead row reads WRONG or PENDING by the reader, not by
someone happening to compare.

LIMITS, stated. Whether a COVERED row truly covers its finding is the disposer's claim. No alarm on a finding's
age is raised (that would be a new number; the reader reports, the ruling decides). Imports nothing from the
door (HC-39d).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from adaptive_apex.governance.fault_ids import WITHDRAWN_FAULT_IDS
from adaptive_apex.governance.row_relations import MIN_RELATION, QUAL_ID

REPO = Path(__file__).resolve().parents[2]
LISTS_REL = Path("governance") / "external_intake"
_REPORT = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)+$")
_FID = re.compile(r"^[A-Z]{1,3}\d{2}(?:\.\d{2})?$")
_DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
_ROW = re.compile(r"^(ROW|COVERED)\s+CL-(\d+)\b")
STATES = ("OK", "WRONG", "DUE", "PENDING")


class IntakeListInvalid(ValueError):
    """An intake list the reader cannot read as written."""


def lists_dir(repo: Path = REPO) -> Path:
    return Path(repo) / LISTS_REL


def list_problems(lst: Mapping) -> List[str]:
    """Every reason a list is unreadable: its report key, its fields, its finding ids."""
    out = []
    rep = str(lst.get("report") or "")
    if not _REPORT.match(rep):
        out.append(f"report {rep!r} is not a key like R01-EXT-2026-11-30 (a capital, then hyphenated parts)")
    for f in ("title", "received", "carried_by", "source"):
        if not str(lst.get(f) or "").strip():
            out.append(f"`{f}` is empty")
    if lst.get("received") and not _DATE.fullmatch(str(lst["received"])):
        out.append("`received` is not YYYY-MM-DD")
    seen = set()
    for f in lst.get("findings") or []:
        fid = str(f.get("id") or "")
        if not _FID.match(fid):
            out.append(f"finding id {fid!r} is not like K10, FP09 or W03.01")
        if fid in seen:
            out.append(f"finding id {fid} is listed twice")
        seen.add(fid)
        if rep and _REPORT.match(rep) and _FID.match(fid) and not QUAL_ID.fullmatch(f"{rep}:{fid}"):
            out.append(f"{rep}:{fid} does not read as a qualified id")
    if not lst.get("findings"):
        out.append("the list holds no findings")
    return out


def load_lists(repo: Path = REPO) -> List[dict]:
    d = lists_dir(repo)
    out = []
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        lst = json.loads(p.read_text(encoding="utf-8"))
        probs = list_problems(lst)
        if probs:
            raise IntakeListInvalid(f"{p.name}: " + "; ".join(probs))
        if p.stem != lst["report"]:
            raise IntakeListInvalid(f"{p.name}: the file is named for {p.stem}, the list for {lst['report']}")
        out.append(lst)
    return out


def known_ids(lists: Iterable[Mapping]) -> Dict[str, str]:
    """{qualified id: disposition} over every list."""
    return {f"{lst['report']}:{f['id']}": str(f.get("disposition") or "PENDING").strip()
            for lst in lists for f in lst["findings"]}


def unknown_sources(sources: Sequence[str], lists: Iterable[Mapping]) -> List[str]:
    """The qualified ids a draft cites that no list holds (or that do not read as qualified ids)."""
    known = known_ids(lists)
    return [s for s in sources if not QUAL_ID.fullmatch(str(s)) or s not in known]


def _cells_text(cells: Sequence[str]) -> str:
    return " ".join(cells[1:6])


def intake_status(lists: Sequence[Mapping], rows: Mapping[int, Sequence[str]], *, on: str,
                  withdrawn: Optional[Iterable] = None) -> List[dict]:
    """One reading per finding: OK / WRONG / PENDING / DUE, with CITED and the citing rows."""
    wd = {int(k) for k in (WITHDRAWN_FAULT_IDS if withdrawn is None else withdrawn)}
    texts = {n: _cells_text(c) for n, c in rows.items()}
    out = []
    for lst in lists:
        for f in lst["findings"]:
            qid = f"{lst['report']}:{f['id']}"
            citing = sorted(n for n, t in texts.items() if qid in t)
            bare_pat = re.compile(rf"(?<![\w:-]){re.escape(f['id'])}(?!\w)")
            bare = sorted(n for n, t in texts.items() if n not in citing and bare_pat.search(t))
            disp = str(f.get("disposition") or "PENDING").strip()
            m = _ROW.match(disp)
            state, why = "OK", ""
            if disp.startswith("PENDING"):
                state = "PENDING"
            elif m:
                n = int(m.group(2))
                if n in wd:
                    state, why = "WRONG", f"CL-{n} is withdrawn"
                elif n not in rows:
                    state, why = "WRONG", f"the register holds no CL-{n}"
            elif disp.startswith("DEFERRED"):
                d = _DATE.search(disp)
                if not d:
                    state, why = "WRONG", "DEFERRED names no date"
                elif d.group(1) <= on:
                    state, why = "DUE", f"deferred to {d.group(1)}"
            elif disp.startswith("REJECTED"):
                if len(disp.split(":", 1)[-1].strip()) < MIN_RELATION or ":" not in disp:
                    state, why = "WRONG", "REJECTED without a reason"
            else:
                state, why = "WRONG", f"unknown disposition {disp[:30]!r}"
            out.append({"id": qid, "state": state, "why": why, "disposition": disp,
                        "cited": bool(citing), "citing": [f"CL-{n}" for n in citing],
                        "bare": [f"CL-{n}" for n in bare]})
    return out


def mark_row(list_text: str, finding_id: str, cl_id: str) -> str:
    """The list's text with `finding_id`'s PENDING disposition set to `ROW <cl_id>`, re-written in the
    format `dump` writes (which `tools/external_intake.py seed` uses), so only that line changes.

    Raises when the finding is absent or not PENDING (a disposed finding is not overwritten by the door)."""
    lst = json.loads(list_text)
    hits = [f for f in lst["findings"] if f["id"] == finding_id]
    if not hits:
        raise IntakeListInvalid(f"{lst['report']} holds no finding {finding_id}")
    if not str(hits[0].get("disposition") or "PENDING").strip().startswith("PENDING"):
        return list_text
    hits[0]["disposition"] = f"ROW {cl_id}"
    nl = "\r\n" if "\r\n" in list_text else "\n"
    return json.dumps(lst, indent=1, ensure_ascii=False).replace("\n", nl) + nl


def dump(lst: Mapping, nl: str = "\n") -> str:
    return json.dumps(lst, indent=1, ensure_ascii=False).replace("\n", nl) + nl
