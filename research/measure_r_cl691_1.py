"""R-CL691-1 step 1: each option of CL-691 (F171) measured on this estate's own stores.

Read-only. Reads the Claude Code session transcripts of this estate
(~/.claude/projects/C--dev-AdaptiveApex-*/*.jsonl), POINTERS.md and git log.
Writes nothing: each pass prints its JSON to stdout, and the caller keeps it
where it chooses (R-CL691-1 kept them in the session scratchpad).

M1  the prompt hook by prompt ORIGIN (human, peer, task-notification,
    coordinator): (a) what the hook as it stands today WOULD inject, replayed
    on every prompt since the 14353a35 fix; (b) what it DID inject, from the
    hook_success attachments; (c) UPTAKE: after an injection, does any tool
    call in the next UPTAKE_CALLS tool calls of the same session name one of
    the served row's artefacts (a path or module the row points to)?
M2  the instruction-load record that already exists: the transcript's
    `instructions` attachment (files: path, type, content) per session segment.
M3  path-scoped CLAUDE.md: the POINTERS.md rows each module folder would carry
    (by the row's artefacts), their size, and the folders builder sessions
    actually touched (Read/Edit/Write file_path) per session.
M5  how often the hook files and .claude/settings.json changed, from git log.

UPTAKE_CALLS = 20 is chosen a priori: a pointer acted on is acted on within a
few tool calls of the prompt that drew it; 20 is generous, so uptake is an
UPPER bound on use and a lower bound on noise.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "hooks"))
from adaptive_apex.governance import pointer_file as pf  # noqa: E402
import prompt_pointers as pp  # noqa: E402

PROJECTS = os.path.join(os.path.expanduser("~"), ".claude", "projects")
FIX_TIME = "2026-11-13T10:29:04"          # 14353a35, the hook's noise fix
UPTAKE_CALLS = 20
HEAD = "POINTER THAT MAY GOVERN"

_parsed = {}
_orig_parse = pf.parse


def _cached_parse(text):
    k = id(text)
    if k not in _parsed:
        _parsed[k] = _orig_parse(text)
    return _parsed[k]


pf.parse = _cached_parse


def origin_of(row):
    o = row.get("origin") or {}
    k = o.get("kind")
    if k:
        return k
    return None


def prompt_text(row):
    c = (row.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return None
        return " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    return None


def tool_inputs(row):
    m = row.get("message") or {}
    out = []
    for x in m.get("content") or []:
        if isinstance(x, dict) and x.get("type") == "tool_use":
            out.append(json.dumps(x.get("input", {})))
    return out


def files_touched(row):
    m = row.get("message") or {}
    out = []
    for x in m.get("content") or []:
        if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name") in ("Read", "Edit", "Write"):
            p = (x.get("input") or {}).get("file_path") or ""
            out.append(p.replace("\\", "/"))
    return out


def folder_of(path):
    p = path.replace("\\", "/")
    m = re.search(r"AdaptiveApex/[^/]+/(.+)$", p)
    rel = m.group(1) if m else p
    if "/" not in rel:
        return None
    return rel.rsplit("/", 1)[0]


def main():
    pointers = open(os.path.join(ROOT, "POINTERS.md"), encoding="utf-8").read()
    rows, notes = pf.parse(pointers)
    files = sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-*", "*.jsonl")))
    m1 = collections.defaultdict(lambda: collections.Counter())
    m1_chars = collections.defaultdict(list)
    did = collections.defaultdict(lambda: collections.Counter())
    did_chars = collections.defaultdict(list)
    m2 = collections.Counter()
    folders_per_session = []
    sessions_seen = 0
    for f in files:
        try:
            recs = [json.loads(l) for l in open(f, encoding="utf-8", errors="replace") if l.strip()]
        except Exception:
            m2["unreadable_file"] += 1
            continue
        sessions_seen += 1
        seg_has_instr = None
        segs = 0
        touched = set()
        pending = []             # [kind, artefacts, calls_left, taken]
        last_kind = None
        for r in recs:
            a = r.get("attachment") or {}
            ts = r.get("timestamp") or ""
            if a.get("type") == "instructions":
                m2["instructions_attachments"] += 1
                for fi in a.get("files") or []:
                    if isinstance(fi, dict):
                        m2["type:" + str(fi.get("type"))] += 1
            if a.get("hookEvent") == "SessionStart" or (a.get("hookName") or "").startswith("SessionStart"):
                pass
            if r.get("type") == "user" and not r.get("isSidechain"):
                t = prompt_text(r)
                k = origin_of(r)
                if t is not None and k:
                    last_kind = k
                    if ts >= FIX_TIME:
                        m1[k]["prompts"] += 1
                        out = pp.text_for(t, pointers)
                        if out:
                            m1[k]["would_fire"] += 1
                            m1_chars[k].append(len(out))
                            hits = pf.search(pointers, t, limit=1)
                            arts = hits[0].row.artefacts if hits else ()
                            pending.append([k, arts, UPTAKE_CALLS, False])
            if a.get("type") == "hook_success" and a.get("hookEvent") == "UserPromptSubmit" \
                    and HEAD in str(a.get("content", "")) and ts >= FIX_TIME:
                kk = last_kind or "unknown"
                did[kk]["fired"] += 1
                did_chars[kk].append(len(str(a.get("content", ""))))
            if r.get("type") == "assistant" and not r.get("isSidechain"):
                ins = tool_inputs(r)
                for p in files_touched(r):
                    fo = folder_of(p)
                    if fo and not fo.startswith(".."):
                        touched.add(fo)
                for blob in ins:
                    b = blob.replace("\\\\", "/").replace("\\", "/")
                    for item in pending:
                        if item[2] > 0 and not item[3]:
                            if any(art and art in b for art in item[1]):
                                item[3] = True
                if ins:
                    for item in pending:
                        item[2] -= len(ins)
        for k, arts, _, taken in pending:
            m1[k]["uptake"] += int(taken)
            m1[k]["uptake_scored"] += 1
        folders_per_session.append(len(touched))
    # M3: rows per folder
    by_folder = collections.defaultdict(list)
    for r in rows:
        for art in r.artefacts:
            fo = art.rsplit("/", 1)[0] if "/" in art else None
            if fo and (fo.startswith("adaptive_apex") or fo.startswith("scripts") or fo.startswith("tools")):
                by_folder[fo].append(r)
    m3 = {fo: {"rows": len({x.line for x in rs}),
               "chars": sum(len(x.text) for x in {x.line: x for x in rs}.values())}
          for fo, rs in by_folder.items()}
    fps = sorted(folders_per_session)
    # M5
    def n_commits(paths):
        o = subprocess.run(["git", "log", "--since=2026-10-01", "--format=%h", "--"] + paths,
                           cwd=ROOT, capture_output=True, text=True).stdout.split()
        return len(o)
    res = {
        "fix_time": FIX_TIME, "uptake_calls": UPTAKE_CALLS, "transcripts": sessions_seen,
        "M1_replay_today": {k: dict(v, chars_median=(sorted(m1_chars[k])[len(m1_chars[k]) // 2] if m1_chars[k] else 0),
                                    chars_total=sum(m1_chars[k])) for k, v in m1.items()},
        "M1_recorded": {k: dict(v, chars_total=sum(did_chars[k])) for k, v in did.items()},
        "M2_instruction_record": dict(m2),
        "M3_rows_per_folder": dict(sorted(m3.items(), key=lambda kv: -kv[1]["chars"])),
        "M3_folders_touched_per_session": {"n": len(fps), "median": fps[len(fps) // 2] if fps else 0,
                                           "p90": fps[int(len(fps) * 0.9)] if fps else 0},
        "M3_pointer_rows": len(rows), "M3_rows_with_a_module_folder": len({x.line for rs in by_folder.values() for x in rs}),
        "M5_commits_since_2026_10_01": {"settings.json": n_commits([".claude/settings.json"]),
                                        "tools/hooks": n_commits(["tools/hooks"])},
    }
    print(json.dumps(res, indent=1, sort_keys=True))




def extra():
    """Second pass (R-CL691-1 step 1, the breaks the first pass raised):
    E1 an INDEX-only folder file (each row's question line and its artefacts, not the row);
    E2 how often a Read/Edit/Write touches a file that is EXACTLY a row's artefact (a path hook);
    E3 sessions that submit a close: did handoff_check run before the submit, in that session;
    E4 tool calls by any session that write under .claude/;
    E5 the recorded peer firings after the fix: when, and what the prompt began with;
    E6 transcript retention: the oldest transcript's first timestamp."""
    pointers = open(os.path.join(ROOT, "POINTERS.md"), encoding="utf-8").read()
    rows, _ = pf.parse(pointers)
    arts = collections.defaultdict(set)
    idx = collections.Counter()
    for r in rows:
        for a in r.artefacts:
            arts[a].add(r.line)
            if "/" in a:
                idx[a.rsplit("/", 1)[0]] += len(r.question) + len(a) + 8
    files = sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-*", "*.jsonl")))
    e2 = collections.Counter()
    e3 = collections.Counter()
    e4 = []
    e5 = []
    oldest = "9999"
    for f in files:
        try:
            recs = [json.loads(l) for l in open(f, encoding="utf-8", errors="replace") if l.strip()]
        except Exception:
            continue
        hc_seen = False
        last = None
        for r in recs:
            ts = r.get("timestamp") or ""
            if ts and ts < oldest:
                oldest = ts
            if r.get("type") == "user" and not r.get("isSidechain") and (r.get("origin") or {}).get("kind"):
                last = (r.get("origin") or {}).get("kind"), (prompt_text(r) or "")[:80]
            a = r.get("attachment") or {}
            if a.get("type") == "hook_success" and a.get("hookEvent") == "UserPromptSubmit" \
                    and HEAD in str(a.get("content", "")) and ts >= FIX_TIME and last and last[0] == "peer":
                e5.append((ts[:16], last[1][:60]))
            if r.get("type") != "assistant":
                continue
            for x in (r.get("message") or {}).get("content") or []:
                if not (isinstance(x, dict) and x.get("type") == "tool_use"):
                    continue
                inp = x.get("input") or {}
                if x.get("name") in ("Read", "Edit", "Write"):
                    p = (inp.get("file_path") or "").replace("\\", "/")
                    m = re.search(r"AdaptiveApex/[^/]+/(.+)$", p)
                    rel = m.group(1) if m else ""
                    if ts >= FIX_TIME:
                        e2["calls"] += 1
                        if rel in arts:
                            e2["exact_artefact"] += 1
                    if x.get("name") in ("Edit", "Write") and "/.claude/" in p and "/projects/" not in p:
                        e4.append((ts[:16], x.get("name"), p[-60:]))
                cmd = inp.get("command") or ""
                if "handoff_check" in cmd:
                    hc_seen = True
                if "close_queue.py submit" in cmd and ts >= "2026-11-20":
                    e3["submits"] += 1
                    e3["handoff_check_before"] += int(hc_seen)
                if re.search(r"(>|Set-Content|Out-File|cp |copy ).{0,80}\.claude[/\\]settings", cmd):
                    e4.append((ts[:16], "shell", cmd[:80]))
    res = {"E1_index_chars_per_folder": dict(idx.most_common()),
           "E2_path_hook_since_fix": dict(e2), "E3_close_submits_since_2026_11_20": dict(e3),
           "E4_writes_under_dot_claude": e4[-40:], "E4_count": len(e4),
           "E5_peer_firings_after_fix": e5, "E6_oldest_transcript_ts": oldest}
    print(json.dumps(res, indent=1))


def peer_diag():
    """E5, the attribution checked: for each recorded firing whose last ORIGIN-tagged prompt was a
    peer message, the queued_command attachments within six records either side, and whether the
    hook as it stands serves each. A firing next to a queued human prompt that the hook serves was
    that prompt's, not the peer message's (a queued prompt's own user record lands later)."""
    pointers = open(os.path.join(ROOT, "POINTERS.md"), encoding="utf-8").read()
    files = sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-*", "*.jsonl")))
    out = collections.Counter()
    for f in files:
        try:
            recs = [json.loads(l) for l in open(f, encoding="utf-8", errors="replace") if l.strip()]
        except Exception:
            continue
        last = None
        for i, r in enumerate(recs):
            if r.get("type") == "user" and (r.get("origin") or {}).get("kind"):
                last = r["origin"]["kind"]
            a = r.get("attachment") or {}
            if not (a.get("hookEvent") == "UserPromptSubmit" and HEAD in str(a.get("content", ""))
                    and (r.get("timestamp") or "") >= FIX_TIME and last == "peer"):
                continue
            queued = [str((recs[j].get("attachment") or {}).get("prompt") or "")
                      for j in range(max(0, i - 6), min(len(recs), i + 6))
                      if (recs[j].get("attachment") or {}).get("type") == "queued_command"]
            if any(pp.text_for(q, pointers) for q in queued):
                out["a_queued_human_prompt_it_serves"] += 1
            else:
                out["unexplained"] += 1
                out["unexplained_at:" + (r.get("timestamp") or "")[:16]] += 1
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--peer-diag":
        peer_diag()
    elif len(sys.argv) > 1 and sys.argv[1] == "--extra":
        extra()
    else:
        main()
