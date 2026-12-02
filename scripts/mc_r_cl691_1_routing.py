r"""R-CL691-1 step 4: the three mechanisms of the recommendation, replayed and planted.

The gate pre-registered in `research/R-CL691-1-session-routing-four-steps.md`, section
"4. Step 4 — pre-registration" (8eacc842, H1 amended at 0ecefd33). It prints to stdout only; every planted repository
and transcript is made in a temporary directory that it removes.

    py -3.14 scripts/mc_r_cl691_1_routing.py

Exit 0 when every plant behaves (each RED fails its criterion, each GREEN passes); 1 otherwise.
C1 to C4 are printed and decide; C1f, C2r and C4t inform.

It carries the mechanisms AS SPECIFIED in the pre-registration (`untyped`, `digest`/`keep`,
`hook_drift`), because the build lands only after these results. The replay of P1 runs the
SHIPPED hook (`tools/hooks/prompt_pointers.py` `text_for`) with and without the skip.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools", "hooks"))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import pointer_file as pf  # noqa: E402
import prompt_pointers as pp  # noqa: E402

R24 = {
    "red": [
        "P1 with FORMS emptied fails C2 (a planted peer form is not skipped)",
        "L2 without the (session, uuid) key fails C3 (a second keep adds rows)",
        "H1 comparing raw bytes fails C4 (the LF-to-CRLF plant reads as drift)",
    ],
    "green": [
        "P1, L2 and H1 as specified pass C1, C2, C3 and C4",
    ],
    "same_path": "the replay runs the shipped text_for with and without the skip on the same prompt",
    "seeds": {"fixed": [691], "fresh": "none: nothing is sampled"},
}

PROJECTS = os.path.join(os.path.expanduser("~"), ".claude", "projects")
FIX_TIME = "2026-11-13T10:29:04"
REUSED_END = "2026-12-02T17:40:00"
FRESH_START = "2026-12-02T18:00:00"
FRESH_MIN = 20
FORMS = ("Another Claude session sent a message", "<cross-session-message",
         "<agent-message", "<task-notification>")
HOOK_PATHS = (".claude/settings.json", "tools/hooks")


# ------------------------------------------------------------------ P1
def untyped(prompt: str, forms=FORMS) -> bool:
    for line in (prompt or "").splitlines():
        s = line.strip()
        if s:
            return any(s.startswith(f) for f in forms)
    return False


def text_with_p1(prompt, pointers, forms=FORMS):
    if untyped(prompt, forms):
        return ""
    return pp.text_for(prompt, pointers)


# ------------------------------------------------------------------ L2
def digest(lines, source="?"):
    """(rows, bad): one row per `instructions` attachment; bad = [(source, line_no)]."""
    rows, bad = [], []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            bad.append((source, i))
            continue
        a = r.get("attachment") or {}
        if a.get("type") != "instructions":
            continue
        files = []
        for f in a.get("files") or []:
            if isinstance(f, dict):
                c = f.get("content") or ""
                files.append({"path": f.get("path"), "type": f.get("type"),
                              "sha256": hashlib.sha256(c.encode("utf-8")).hexdigest(),
                              "chars": len(c)})
        rows.append({"session": r.get("sessionId"), "uuid": r.get("uuid"),
                     "at": r.get("timestamp"), "tree": r.get("cwd"), "files": files})
    return rows, bad


def keep(store_path, rows, keyed=True):
    have = set()
    if os.path.exists(store_path):
        for line in open(store_path, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                have.add((d["session"], d["uuid"]))
    added = 0
    with open(store_path, "a", encoding="utf-8") as fh:
        for r in rows:
            k = (r["session"], r["uuid"])
            if keyed and k in have:
                continue
            fh.write(json.dumps(r, sort_keys=True) + "\n")
            have.add(k)
            added += 1
    return added


# ------------------------------------------------------------------ H1
def _git(tree, *args):
    return subprocess.run(["git", "-C", tree, *args], capture_output=True, text=True,
                          env=git_env.scratch_env(tree))


def hook_drift(tree, paths=HOOK_PATHS):
    """As amended (0ecefd33): content against HEAD after git's normalisation, plus untracked."""
    found = []
    for ln in _git(tree, "diff", "--name-status", "HEAD", "--", *paths).stdout.splitlines():
        if ln.strip():
            st, _, p = ln.partition("\t")
            found.append((st, p))
    for p in _git(tree, "ls-files", "--others", "--exclude-standard", "--", *paths).stdout.splitlines():
        if p.strip():
            found.append(("??", p))
    return found


def hook_drift_raw(tree, paths=HOOK_PATHS):
    """The RED plant: raw working bytes against HEAD's blob, ignoring git's normalisation."""
    found = []
    files = _git(tree, "ls-files", "--", *paths).stdout.split()
    for f in files:
        head = subprocess.run(["git", "-C", tree, "show", f"HEAD:{f}"], capture_output=True,
                              env=git_env.scratch_env(tree)).stdout
        try:
            work = open(os.path.join(tree, f), "rb").read()
        except OSError:
            work = b""
        if head != work:
            found.append((" M", f))
    return found


# ------------------------------------------------------------------ the replay data
def typed_prompts():
    """(reused, fresh, untyped_by_kind) from the estate transcripts."""
    reused, fresh = [], []
    others = []
    for f in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-*", "*.jsonl"))):
        try:
            recs = [json.loads(l) for l in open(f, encoding="utf-8", errors="replace") if l.strip()]
        except Exception:
            continue
        for r in recs:
            if r.get("type") != "user" or r.get("isSidechain"):
                continue
            k = (r.get("origin") or {}).get("kind")
            if not k:
                continue
            c = (r.get("message") or {}).get("content")
            if isinstance(c, list):
                if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                    continue
                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
            if not isinstance(c, str):
                continue
            ts = r.get("timestamp") or ""
            if ts < FIX_TIME:
                continue
            if k == "human":
                if ts < REUSED_END:
                    reused.append(c)
                elif ts >= FRESH_START:
                    fresh.append(c)
            elif k in ("peer", "task-notification"):
                others.append((k, c))
    return reused, fresh, others


# ------------------------------------------------------------------ criteria
def c1(prompts, pointers, forms=FORMS):
    diffs = [p[:60] for p in prompts if text_with_p1(p, pointers, forms) != pp.text_for(p, pointers)]
    return diffs


def c2_plants():
    plants = []
    for form in FORMS:
        body = form + ' from="x">\nhello there, a long peer report about commits' \
            if form.startswith("<") else form + ":\nhello"
        wrapped = "Another Claude session sent a message:\n" + (body if form.startswith("<") else "<cross-session-message from=\"x\">\nhi")
        for text in (body, wrapped):
            for eol in ("\n", "\r\n"):
                for lead in ("", "\n\n  "):
                    plants.append(lead + text.replace("\n", eol))
    twins = ["what does this quote mean\n<cross-session-message from=\"x\"> was in the log",
             "Another question: where is the cost registry",
             "why did the <task-notification> arrive twice today"]
    return plants, twins


def c3_planted(tmp, keyed=True):
    def att(session, uuid, files, cwd="C:/dev/AdaptiveApex/wt-X"):
        return json.dumps({"type": "attachment", "sessionId": session, "uuid": uuid, "cwd": cwd,
                           "timestamp": "2026-12-02T18:00:00Z",
                           "attachment": {"type": "instructions", "files": files}})
    F = lambda p, t, c: {"path": p, "type": t, "content": c}  # noqa: E731
    segs = [[F("C:/t/CLAUDE.md", "Project", "core one"), F("C:/m/MEMORY.md", "AutoMem", "mem one")],
            [F("C:/t/CLAUDE.md", "Project", "core two")],
            [F("C:/t/CLAUDE.md", "Project", "core three"), F("C:/m/MEMORY.md", "AutoMem", "mem three")]]
    lines = [att("s1", "u1", segs[0]), json.dumps({"type": "user"}), "{not json", att("s1", "u2", segs[1]),
             att("s1", "u3", segs[2])]
    rows, bad = digest(lines, source="planted.jsonl")
    expect = [[(f["path"], f["type"], hashlib.sha256(f["content"].encode()).hexdigest(), len(f["content"]))
               for f in s] for s in segs]
    got = [[(f["path"], f["type"], f["sha256"], f["chars"]) for f in r["files"]] for r in rows]
    store = os.path.join(tmp, "loads.jsonl")
    first = keep(store, rows, keyed)
    second = keep(store, rows, keyed)
    ok = got == expect and bad == [("planted.jsonl", 3)] and first == 3 and second == 0
    return ok, {"files_exact": got == expect, "bad": bad, "first_keep": first, "second_keep": second}


def c3_live():
    att = rows = unreadable = 0
    bad_lines = 0
    for f in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-*", "*.jsonl"))):
        try:
            lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            unreadable += 1
            continue
        r, bad = digest(lines, source=f)
        rows += len(r)
        bad_lines += len(bad)
        # Counted from the RAW text, independently of digest's parse: the unescaped substring
        # occurs only as a record's own attachment (inside a string it would be escaped).
        att += sum(1 for ln in lines if '"attachment":{"type":"instructions"' in ln)
    return {"attachments_seen": att, "digest_rows": rows, "unparseable_lines": bad_lines,
            "unreadable_files": unreadable}


def c4_planted(tmp, fn):
    repo = os.path.join(tmp, "repo")
    os.makedirs(os.path.join(repo, ".claude"))
    os.makedirs(os.path.join(repo, "tools", "hooks"))
    _git(repo, "init", "-q")
    _git(repo, "config", "core.autocrlf", "true")
    _git(repo, "config", "user.email", "gate@example.invalid")
    _git(repo, "config", "user.name", "gate")
    w = lambda p, b: open(os.path.join(repo, p), "wb").write(b)  # noqa: E731
    w(".claude/settings.json", b'{"hooks": {}}\n')
    w("tools/hooks/a.py", b"print('a')\n")
    w("tools/hooks/b.py", b"print('b')\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    res = {}
    res["clean"] = fn(repo)
    w("tools/hooks/b.py", b"print('b')\r\n")
    _git(repo, "update-index", "--refresh")
    res["crlf_only"] = fn(repo)
    w("tools/hooks/b.py", b"print('b')\n")
    w(".claude/settings.json", b'{"hooks": {"Stop": []}}\n')
    w("tools/hooks/a.py", b"print('A')\n")
    w("tools/hooks/new.py", b"print('new')\n")
    res["drift"] = fn(repo)
    names = {p for _, p in res["drift"]}
    ok = (res["clean"] == [] and res["crlf_only"] == []
          and names == {".claude/settings.json", "tools/hooks/a.py", "tools/hooks/new.py"})
    return ok, res


def main() -> int:
    pointers = open(os.path.join(HERE, "POINTERS.md"), encoding="utf-8").read()
    _p = pf.parse
    cache = {}
    pf.parse = lambda t: cache.setdefault(id(t), _p(t))
    behaved = True
    out = {"R24": R24}

    reused, fresh, others = typed_prompts()
    d_reused, d_fresh = c1(reused, pointers), c1(fresh, pointers)
    out["C1"] = {"reused_typed": len(reused), "reused_diffs": d_reused,
                 "fresh_typed": len(fresh), "fresh_diffs": d_fresh,
                 "PASS": not d_reused and not d_fresh}
    out["C1f"] = {"fresh_typed": len(fresh), "met": len(fresh) >= FRESH_MIN}

    plants, twins = c2_plants()
    skipped = [untyped(p) for p in plants]
    twin_served = [not untyped(t) for t in twins]
    red_c2 = [untyped(p, forms=()) for p in plants]
    out["C2"] = {"plants": len(plants), "skipped": sum(skipped), "twins_served": sum(twin_served),
                 "PASS": all(skipped) and all(twin_served)}
    out["C2_red_empty_forms_skipped"] = sum(red_c2)
    behaved &= out["C2"]["PASS"] and not any(red_c2)

    marked = [(k, untyped(c)) for k, c in others]
    missed = [c[:60] for (k, c), (_, m) in zip(others, marked) if not m]
    share = (sum(1 for _, m in marked if m) / len(marked)) if marked else 0.0
    out["C2r"] = {"peer_and_task": len(marked), "marked": sum(1 for _, m in marked if m),
                  "share": round(share, 4), "missed_first_60": missed[:40], "missed_n": len(missed)}

    tmp = tempfile.mkdtemp(prefix="mc_cl691_")
    try:
        for sub in ("a", "b"):
            os.makedirs(os.path.join(tmp, sub))
        ok3, d3 = c3_planted(os.path.join(tmp, "a"))
        red3, dr3 = c3_planted(os.path.join(tmp, "b"), keyed=False)
        out["C3"] = {"planted": d3, "PASS_planted": ok3, "red_unkeyed": dr3, "red_failed": not red3}
        behaved &= ok3 and not red3
        out["C3_live"] = c3_live()
        live = out["C3_live"]
        out["C3"]["PASS_live"] = live["digest_rows"] == live["attachments_seen"]
        out["C3"]["PASS"] = ok3 and out["C3"]["PASS_live"]

        ok4, d4 = c4_planted(os.path.join(tmp, "c"), hook_drift)
        red4, dr4 = c4_planted(os.path.join(tmp, "d"), hook_drift_raw)
        out["C4"] = {"planted": d4, "PASS": ok4, "red_raw": dr4, "red_failed": not red4}
        behaved &= ok4 and not red4
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        hook_drift(HERE)
        times.append((time.perf_counter() - t0) * 1000)
    out["C4t"] = {"median_ms": round(statistics.median(times), 1), "runs_ms": [round(t, 1) for t in times],
                  "this_tree_drift": hook_drift(HERE)}
    out["plants_behaved"] = behaved
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0 if behaved else 1


if __name__ == "__main__":
    raise SystemExit(main())
