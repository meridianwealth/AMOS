"""F109 CR-ADOPT-AUTHORITY, the checker's half — every adopt or rollback with
no matching ruling, and every place the release record contradicts itself
(CL-367, option A compensation 3, RULED by Hussain in ledger addendum 874).

THE GAP, NAMED BEFORE THE BUILD (R3). The release tool now refuses an adopt
whose `--by` does not resolve to a ruling naming the release, or whose stamp
no longer matches the digest its build recorded
(`adaptive_apex/governance/adopt_authority.py`). That binds only a session
that USES the tool. Every session runs as the same Windows account as the
loops, so a session can still edit the release state, re-point the `current`
junction, edit a stamp, call `release.adopt` from Python, or roll back with no
authority at all — and before this question nothing read any of it.

WHAT THIS DOES. One receipt a night, `HC.release.authority`, reading four
records that must agree — the release state (`data/governance/releases.json`),
the release-acts chain beside it, the `releases/current` junction, and the
stamps — plus the COMMITTED ledger and the rulings tickets:
- every adopt and rollback in the history, its authority RE-READ now (a ruling
  struck since the act is named) — legacy acts, written before F109, are read
  through the first ruling id their `by` or `why` names;
- every act after the chain's genesis carries the hash of its chain row, and
  every chain act is in the history (a hand edit of either is named);
- the history the genesis froze still hashes to its digest;
- the current release is the last act's, and the junction reaches it;
- the current release's stamp still has the digest its build, its adopt and
  the genesis recorded;
- the chain verifies, and its row at the PREVIOUS night's anchor still has the
  hash that night recorded (the receipt carries `ANCHOR seq=N head=H`): a
  consistent rewrite of the unsigned chain is caught from the next night on.
AMBER on any finding, GREEN otherwise (listing the acts read), SKIPPED when no
release was ever adopted and the chain is empty, ERROR when a record cannot be
read.

WHAT IT DOES NOT DO. It refuses, restores and restarts nothing. It cannot see
a forgery made and consistently re-chained before the first night anchors it,
nor a forged addendum committed to the ledger (the commit route's own record
names that commit). Born in SHADOW (H68): it measures and may not alarm until
the detector gate adopts it.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

from .ledger import CheckReceipt, LEDGER_BASENAME

QUESTION = "HC.release.authority"
COMPONENT = (50, "Harness itself")      # the estate's governance of its own build
_ANCHOR = re.compile(r"ANCHOR seq=(\d+) head=([0-9a-f]{64})")
_ID_IN_TEXT = re.compile(r"\b(?:ADD-\d+|RT-\d+|R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+)\b")


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def prior_anchor(health_root: str, before: str) -> Optional[Tuple[int, str]]:
    """(seq, hash) the newest earlier receipt of this question recorded."""
    path = os.path.join(health_root, LEDGER_BASENAME)
    best = None
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if QUESTION not in line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("question_id") != QUESTION or str(row.get("run_on")) >= before:
                    continue
                m = _ANCHOR.search(str(row.get("detail") or ""))
                if m:
                    best = (int(m.group(1)), m.group(2))
    except OSError:
        return None
    return best


def _token_of(act: dict) -> str:
    au = act.get("authority")
    if isinstance(au, dict) and au.get("token"):
        return au["token"]
    for k in ("by", "why"):
        m = _ID_IN_TEXT.search(str(act.get(k) or ""))
        if m:
            return m.group(0)
    return str(act.get("by") or "")


def audit(live, *, ledger_text: Optional[str] = None, tickets=None,
          anchor: Optional[Tuple[int, str]] = None) -> Tuple[List[str], List[str], dict]:
    """(findings, acts read, head) for the live tree `live`. Injectable for tests and gates."""
    from adaptive_apex.governance import adopt_authority as AA
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import release as R
    from adaptive_apex.reporting import receipts as RC
    live = Path(live)
    state = LR.release_state(live) or {}
    hist = state.get("history") or []
    rows, post = AA.read_acts(live)
    head = {"seq": rows[-1]["seq"], "hash": rows[-1]["hash"]} if rows and post["posture"] == RC.VALID else {}
    findings: List[str] = []
    acts: List[str] = []
    if post["posture"] not in (RC.VALID, RC.EMPTY):
        findings.append(f"the release-acts chain reads {post['posture']}: {post['reason']}")
    if anchor and rows:
        seq, h = anchor
        if seq >= len(rows):
            findings.append(f"the chain is SHORTER than the last anchor (seq {seq}, now {len(rows)} rows): rows removed")
        elif rows[seq].get("hash") != h:
            findings.append(f"the chain's row {seq} no longer has the hash the last night anchored "
                            f"({h[:12]}): the chain was rewritten")
    elif anchor and not rows:
        findings.append(f"the chain is EMPTY but a previous night anchored row {anchor[0]}: the chain was removed")
    # the genesis and the legacy prefix
    gen_len = 0
    if rows:
        g = rows[0]
        if g.get("kind") != AA.GENESIS:
            findings.append("the chain's first row is not a genesis")
        else:
            gen_len = int(g["event"].get("history_len") or 0)
            if AA.history_digest(hist[:gen_len]) != g["event"].get("history_digest"):
                findings.append(f"the {gen_len} act(s) the genesis froze no longer hash to its digest: "
                                "an act before the chain was edited, removed or inserted")
    elif hist:
        gen_len = len(hist)          # nothing chained yet: every act is legacy
    by_hash = {r.get("hash"): r for r in rows}
    chained = {r.get("hash") for r in rows if r.get("kind") in (AA.ADOPT, AA.ROLLBACK)}
    seen = set()
    blank_ledger = ledger_text is None
    if blank_ledger:
        ledger_text = AA.committed_ledger(live)
    if tickets is None:
        from adaptive_apex.alerts import rulings as RL
        tickets = RL.tickets(str(live))
    for i, act in enumerate(hist):
        kind = act.get("act")
        rid = act.get("release_id") or ""
        legacy = i < gen_len
        commit = act.get("commit") or (LR.stamp(LR.releases_dir(live) / rid) or {}).get("commit") or ""
        tok = _token_of(act)
        au = AA.resolve(tok, ledger_text=ledger_text, release_id=rid, commit=commit, tickets=tickets)
        acts.append(f"{act.get('on')} {kind} {rid} by {tok!r}: {au.status}" + (" (legacy)" if legacy else ""))
        if not au.ok:
            findings.append(f"{act.get('on')} {kind} of {rid} has no matching ruling: {tok!r} reads "
                            f"{au.status} ({au.reason})")
        rec = act.get("authority")
        if isinstance(rec, dict) and rec.get("status") == AA.AUTHORISED and not au.ok:
            findings.append(f"{act.get('on')} {kind} of {rid} was AUTHORISED when taken and is not now: "
                            "the ruling it cited changed on the committed record")
        if legacy:
            continue
        h = act.get("act_receipt")
        if not h or h not in by_hash:
            findings.append(f"{act.get('on')} {kind} of {rid} is in the state but not on the release-acts chain"
                            + (f" ({act.get('chain_error')})" if act.get("chain_error") else
                               ": the state was edited by hand"))
            continue
        seen.add(h)
        ev = by_hash[h].get("event") or {}
        if ev.get("release_id") != rid or by_hash[h].get("kind") != {"adopt": AA.ADOPT, "rollback": AA.ROLLBACK}.get(kind):
            findings.append(f"{act.get('on')} {kind} of {rid}: its chain row records another act")
    for h in sorted(chained - seen):
        r = by_hash[h]
        findings.append(f"the chain records {r.get('kind')} of {(r.get('event') or {}).get('release_id')} "
                        f"on {r.get('t')} that the state's history does not carry: the history was rewritten")
    # current, junction, stamp
    cur = state.get("current")
    if hist and cur != (hist[-1].get("release_id")):
        findings.append(f"the state names {cur} CURRENT but its last act was {hist[-1].get('act')} of "
                        f"{hist[-1].get('release_id')}: current was set by hand")
    if cur:
        rd = LR.releases_dir(live)
        link = rd / LR.CURRENT_LINK
        try:
            reaches = os.path.samefile(str(link), str(rd / cur))
        except OSError:
            reaches = None
        if reaches is False:
            findings.append(f"the {LR.CURRENT_LINK} junction does not reach {cur}: it was re-pointed by hand")
        st = LR.stamp(rd / cur)
        if st is None:
            findings.append(f"the current release {cur} has no stamp to check")
        else:
            d = AA.stamp_digest(st)
            b = AA.build_record(rows, cur)
            if b is not None and b["event"].get("stamp_digest") != d:
                findings.append(f"{cur}'s stamp no longer has the digest its build recorded: edited after its gate")
            last = next((a for a in reversed(hist) if a.get("release_id") == cur and a.get("stamp_digest")), None)
            if last is not None and last.get("stamp_digest") != d:
                findings.append(f"{cur}'s stamp no longer has the digest its {last.get('act')} recorded")
            if rows and rows[0].get("kind") == AA.GENESIS:
                gd = (rows[0]["event"].get("stamps") or {}).get(cur)
                if gd is not None and gd != d and b is None:
                    findings.append(f"{cur}'s stamp no longer has the digest the genesis attested")
            if b is None and not (rows and (rows[0]["event"].get("stamps") or {}).get(cur)):
                findings.append(f"{cur}'s stamp has no build record and no genesis attestation: nothing can "
                                "say whether its gate verdict is the one it was built with")
            acts.append(f"current {cur}: stamp checked against "
                        + ("its build record" if b is not None else
                           "the genesis attestation only (built before F109: attested as it stood, not at build)"
                           if rows and (rows[0]["event"].get("stamps") or {}).get(cur) else "nothing"))
    return findings, acts, head


def reading_for(live: str, *, ledger_text: Optional[str] = None, tickets=None,
                anchor: Optional[Tuple[int, str]] = None, run_on: str = "",
                health_root: Optional[str] = None) -> Tuple[str, str, str]:
    from adaptive_apex.governance import adopt_authority as AA
    from adaptive_apex.governance import live_root as LR
    state = LR.release_state(live) or {}
    note = f"release state, release-acts chain and current junction of {live}; the committed ledger"
    rows, post = AA.read_acts(live)
    if not (state.get("history") or rows):
        return "SKIPPED", note, "no release was ever adopted and the release-acts chain is empty"
    if anchor is None and run_on:
        anchor = prior_anchor(health_root or os.path.join(live, "data", "health"), run_on)
    findings, acts, head = audit(live, ledger_text=ledger_text, tickets=tickets, anchor=anchor)
    tail = (f"ANCHOR seq={head['seq']} head={head['hash']}" if head else "ANCHOR none (chain empty or broken)")
    body = f"{len(state.get('history') or [])} act(s): " + " | ".join(acts[-8:]) + f" || chain {post['posture']}, {len(rows)} row(s) || {tail}"
    if findings:
        return "AMBER", note, f"{len(findings)} finding(s): " + "; ".join(findings) + " || " + body
    return "GREEN", note, body


def authority_receipt(run_on: str, live: str = ".", shadow: bool = False, **kw) -> CheckReceipt:
    try:
        outcome, note, detail = reading_for(os.path.abspath(live), run_on=run_on, **kw)
    except Exception as exc:                     # a question never takes the nightly down
        return _receipt(run_on, "ERROR", "release state", f"{type(exc).__name__}: {str(exc)[:200]}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)
