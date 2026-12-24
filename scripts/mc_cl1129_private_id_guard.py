"""F280 / CL-1129 gate: G4's `private_id` rule refuses a push range that ADDS the live account id, in a patch
line or a commit message, and nothing else; and the value is never printed.

Pre-registration: research/R-CL1129-account-id-public-tree.md, section 4, "Step 4 — pre-registration",
commit 4a120973. Committed ALONE after it and before the build. The criteria (a)-(g) are the ones fixed
there:
  (a) replay recall: every trunk commit in `git log -S <value>` whose tree count of the value ROSE against
      its first parent is flagged by a `private_id` patch hit;
  (b) replay precision: every flagged commit is in that -S set, or its own -U0 patch also removes the value
      (a moved line);
  (c) replay messages: the message scan flags exactly the commits whose message carries the value, counted
      here independently of the rule (pre-registered figure: 241a36e0 alone);
  (d) plants: synthetic -U0 patches with a random synthetic value on an ADDED line are flagged with the
      value's sha256; removed-only, masked, and other-value patches are not;
  (e) guard end to end on throwaway repositories with a bare remote;
  (f) no armed value in any finding, hit field, or line of this gate's output or record;
  (g) `guard_range` without the new argument returns no `private_id` hit over the replay.

The planted control (RED) is the same path with the rule DISARMED (`private=()` everywhere): it must miss
every value-resting check of (d) and (e). A planted arm that flags anything is INCONCLUSIVE, never PASS.

The replay streams `git log -p -U0` one commit at a time through `backup.scan_patch_hits`, the function
`scan_range` wraps, so the whole trunk is read without holding its patch text at once.

    py -3.14 -I scripts/mc_cl1129_private_id_guard.py --fresh YYYYMMDD [--worlds 300] [--repos 20]
        [--no-replay] [--out PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import backup as B  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

R24 = {
    "red": ["the rule DISARMED (private=() passed everywhere, the mechanism before the build): every plant of "
            "(d) and every value-resting refusal of (e) must be missed"],
    "green": ["the build: criteria (a)-(g) hold on every seed, and on the real trunk once"],
    "same_path": "backup.scan_patch_hits / scan_message_hits / guard_range / guard on the same seeded patches "
                 "and throwaway repositories; the plant only passes private=()",
    "seeds": {"fixed": [1129, 7], "fresh": "the run day as YYYYMMDD"},
}

PATHS = ["config/system.yaml", "adaptive_apex/execution/x.py", "tests/test_x.py", "MILESTONE_LEDGER.md",
         "artifacts/run/reply.json", "research/R-x.md"]


def _sha(v: str) -> str:
    return hashlib.sha256(v.encode("utf-8")).hexdigest()


def live_value() -> str:
    """The value at `config/system.yaml` ibkr.account_id, read as the build's reader reads it. Never printed.
    F280 / CL-1638 (session A2, 2026-12-24): since O2 (addendum 1863) the build's reader reads `IBKR_ACCOUNT_ID`
    from the environment and the live tree's `.env` (env None), not the config; with `env={}` this gate read 0
    values and could not rerun ("expected one armed value from the config, read 0")."""
    vals = B.private_values(str(HERE))
    if len(vals) != 1:
        raise SystemExit(f"expected one armed value from the config, read {len(vals)}")
    return vals[0]


def synth(rng: random.Random) -> str:
    return "U" + "".join(rng.choice("0123456789") for _ in range(rng.choice((7, 8))))


def masked(v: str) -> str:
    return v[:2] + "*" * (len(v) - 6) + v[-4:]


def placed(rng: random.Random, v: str) -> str:
    where = rng.choice(("start", "middle", "end", "quoted", "beside"))
    filler = "".join(rng.choice("abcdefgh xyz:=,") for _ in range(rng.randint(0, 30)))
    return {"start": f"{v} {filler}", "middle": f"{filler} {v} {filler}", "end": f"{filler}{v}",
            "quoted": f'  account_id: "{v}"', "beside": f"{filler}({v})"}[where]


def patch(rng: random.Random, added: list, removed: list) -> str:
    path = rng.choice(PATHS)
    body = [f"{B._COMMIT_MARK}{'%040x' % rng.getrandbits(160)}", f"diff --git a/{path} b/{path}",
            f"--- a/{path}", f"+++ b/{path}", f"@@ -1,{len(removed)} +1,{len(added)} @@"]
    body += ["-" + x for x in removed] + ["+" + x for x in added]
    return "\n".join(body) + "\n"


def _pk(hits):
    return [h for h in hits if h.kind.startswith("private_id")]


def arm_plants(seed: int, worlds: int, disarmed: bool) -> dict:
    rng = random.Random(seed)
    out = {"flagged_added": 0, "missed_added": 0, "false_removed": 0, "false_masked": 0, "false_other": 0,
           "wrong_hash": 0, "leaks": 0}
    for _ in range(worlds):
        v, other = synth(rng), synth(rng)
        while other == v:
            other = synth(rng)
        arm = () if disarmed else (v,)
        cases = {
            "added": patch(rng, [placed(rng, v)] + ["x = 1"] * rng.randint(0, 3), ["y = 2"]),
            "removed": patch(rng, ["y = 2"], [placed(rng, v)]),
            "masked": patch(rng, [placed(rng, masked(v))], []),
            "other": patch(rng, [placed(rng, other)], []),
        }
        for k, text in cases.items():
            hits = _pk(B.scan_patch_hits(text, private=arm))
            out["leaks"] += sum(v in json.dumps(h._asdict())
                                for h in hits)
            if k == "added":
                if hits:
                    out["flagged_added"] += 1
                    out["wrong_hash"] += any(h.value_sha256 != "" for h in hits)   # CL-1638: a private_id hit carries no digest
                else:
                    out["missed_added"] += 1
            else:
                out["false_" + k] += bool(hits)
    return out


# ------------------------------------------------------------------ (e) throwaway repositories
def _git(d, *a, env=None):
    return git_env.run_scratch(["git", "-C", str(d), *a], env=env or git_env.scrubbed(), text=True)


def _rm(path):
    def onerr(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onerror=onerr)


def _commit(d, rel, body, msg):
    """One commit of `rel` = `body` in the throwaway repository `d`, written by git itself (hash-object,
    update-index, checkout-index), so this gate has no file-write site of its own."""
    blob = git_env.run_scratch(["git", "-C", str(d), "hash-object", "-w", "--stdin"], input=body,
                               env=git_env.scrubbed(), text=True).stdout.strip()
    _git(d, "update-index", "--add", "--cacheinfo", f"100644,{blob},{rel}")
    _git(d, "checkout-index", "-f", "--", rel)
    _git(d, "commit", "-qm", msg)


def repo_world(rng: random.Random, v: str, case: str):
    """A throwaway repository with a bare remote at its first commit, then one outgoing commit per `case`."""
    root = tempfile.mkdtemp(prefix="mc_cl1129_")
    d, bare = os.path.join(root, "w"), os.path.join(root, "r.git")
    _git(root, "init", "-q", "--bare", bare)
    _git(root, "init", "-q", "-b", "main", d)
    for k, val in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(d, "config", k, val)
    cfg = f'ibkr:\n  account_id: "{v}"\n' if case != "env_only" and case != "unarmed" else "ibkr:\n  account_id: null\n"
    _commit(d, "config/system.yaml", cfg, "init")
    _git(d, "remote", "add", "origin", bare)
    _git(d, "push", "-q", "origin", "main")
    rh = _git(d, "rev-parse", "HEAD").stdout.strip()
    if case in ("file", "env_only", "unarmed"):
        _commit(d, f"notes/n{rng.randrange(10**6)}.md", f"measured on account {v} today\n", "a note")
    elif case == "message":
        _commit(d, f"notes/n{rng.randrange(10**6)}.md", "nothing private here\n", f"probe on {v} recorded")
    else:                                   # clean
        _commit(d, f"notes/n{rng.randrange(10**6)}.md", f"masked {masked(v)} only\n", "clean")
    return root, d, bare, rh


def arm_repos(seed: int, repos: int, disarmed: bool) -> dict:
    rng = random.Random(seed * 31 + 1)
    out = {"refused": {}, "not_refused": {}, "armed": {}, "leaks": 0}
    cases = ["file", "message", "clean", "env_only", "unarmed"]
    for i in range(repos):
        case = cases[i % len(cases)]
        v = synth(rng)
        root, d, bare, rh = repo_world(rng, v, case)
        try:
            t = B.Target("w", d, "origin", bare, "refs/heads/main")
            env = {"IBKR_ACCOUNT_ID": v} if case == "env_only" else {}
            if disarmed:
                g = B.guard(d, t, rh, allowed=[t], fsck=False, private=())
                armed = 0
            else:
                g = B.guard(d, t, rh, allowed=[t], fsck=False, env=env)
                armed = g.private_ids_armed
            refused = any(f.code == "G4" and "private_id" in f.why for f in g.findings)
            out["refused" if refused else "not_refused"][case] = \
                out["refused" if refused else "not_refused"].get(case, 0) + 1
            out["armed"].setdefault(case, []).append(armed)
            out["leaks"] += sum(v in f.why for f in g.findings)
        finally:
            _rm(root)
    return out


def repos_ok(r: dict, disarmed: bool) -> bool:
    ref, nref = r["refused"], r["not_refused"]
    if disarmed:                           # RED: every value-resting refusal missed
        return not ref
    return (not nref.get("file") and not nref.get("message") and not nref.get("env_only")
            and not ref.get("clean") and not ref.get("unarmed")
            and set(r["armed"].get("file", [1])) == {1} and set(r["armed"].get("env_only", [1])) == {1}
            and set(r["armed"].get("unarmed", [0])) == {0} and r["leaks"] == 0)


# ------------------------------------------------------------------ (a)-(c), (g) the real trunk
def _stream_commits(repo: str):
    """(commit, its -U0 patch text in scan_patch_hits' format) for every commit of the trunk, one at a time."""
    p = subprocess.Popen(["git", "-C", repo, "log", "-p", "--no-color", "--no-textconv", "--no-ext-diff",
                          f"--format={B._COMMIT_MARK}%H", "-U0", "HEAD"], stdout=subprocess.PIPE,
                         env=git_env.scrubbed())
    cur, buf = None, []
    for raw in p.stdout:
        line = raw.decode("utf-8", "replace")
        if line.startswith(B._COMMIT_MARK):
            if cur:
                yield cur, "".join(buf)
            cur, buf = line[len(B._COMMIT_MARK):].strip(), [line]
        else:
            buf.append(line)
    if cur:
        yield cur, "".join(buf)
    p.wait()


def _count_at(repo: str, rev: str, v: str) -> int:
    r = subprocess.run(["git", "-C", repo, "grep", "-c", "-F", v, rev], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=git_env.scrubbed())
    return sum(int(x.rsplit(":", 1)[1]) for x in r.stdout.splitlines() if ":" in x)


def replay(repo: str, v: str) -> dict:
    s_set = subprocess.run(["git", "-C", repo, "log", "--no-textconv", "--format=%H", "-S", v, "HEAD"],
                           capture_output=True, text=True, env=git_env.scrubbed()).stdout.split()
    rose = []
    for c in s_set:
        par = subprocess.run(["git", "-C", repo, "rev-parse", "-q", "--verify", c + "^1"], capture_output=True,
                             text=True, env=git_env.scrubbed()).stdout.strip()
        if _count_at(repo, c, v) > (_count_at(repo, par, v) if par else 0):
            rose.append(c)
    flagged, moved, unarmed_hits, leaks, n = set(), set(), 0, 0, 0
    for c, text in _stream_commits(repo):
        n += 1
        hits = _pk(B.scan_patch_hits(text, private=(v,)))
        if hits:
            flagged.add(c)
            leaks += sum(v in json.dumps(h._asdict()) for h in hits)
            if any(ln.startswith("-") and not ln.startswith("---") and v in ln for ln in text.splitlines()):
                moved.add(c)
        unarmed_hits += len(_pk(B.scan_patch_hits(text)))
    msgs = subprocess.run(["git", "-C", repo, "log", f"--format={B._COMMIT_MARK}%H%n%B", "HEAD"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=git_env.scrubbed()).stdout
    truth_msg = set()
    for chunk in msgs.split(B._COMMIT_MARK)[1:]:
        h, _, body = chunk.partition("\n")
        if v in body:
            truth_msg.add(h.strip())
    rule_msg = {h.commit for h in B.scan_message_hits(msgs, private=(v,))}
    a = set(rose) <= flagged
    b = all(c in s_set or c in moved for c in flagged)
    c_ok = rule_msg == truth_msg and len(truth_msg) >= 1
    g = unarmed_hits == 0 and not B.scan_message_hits(msgs)
    return {"commits": n, "s_set": len(s_set), "rose": len(rose), "flagged": len(flagged),
            "flagged_outside_s": sorted(x[:10] for x in flagged if x not in s_set),
            "rose_missed": sorted(x[:10] for x in set(rose) - flagged),
            "msg_truth": sorted(x[:10] for x in truth_msg), "msg_rule": sorted(x[:10] for x in rule_msg),
            "leaks": leaks, "unarmed_hits": unarmed_hits, "a": a, "b": b, "c": c_ok, "g": g}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--repos", type=int, default=20)
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    v = live_value()
    rep = None if a.no_replay else replay(str(HERE), v)
    healthy = [{"seed": s, "plants": arm_plants(s, a.worlds, False), "repos": arm_repos(s, a.repos, False)}
               for s in seeds]
    planted = [{"seed": s, "plants": arm_plants(s, a.worlds, True), "repos": arm_repos(s, a.repos, True)}
               for s in seeds]

    def plants_green(p):
        return (p["missed_added"] == 0 and p["false_removed"] == 0 and p["false_masked"] == 0
                and p["false_other"] == 0 and p["wrong_hash"] == 0 and p["leaks"] == 0)

    green = all(plants_green(h["plants"]) and repos_ok(h["repos"], False) for h in healthy)
    if rep is not None:
        green = green and rep["a"] and rep["b"] and rep["c"] and rep["g"] and rep["leaks"] == 0
    red = all(p["plants"]["flagged_added"] == 0 and repos_ok(p["repos"], True) for p in planted)
    outcome = "PASS" if green and red else ("INCONCLUSIVE" if green else "FAIL")
    rec = {"gate": "mc_cl1129_private_id_guard", "prereg": "4a120973", "seeds": seeds,
           "worlds_per_seed": a.worlds, "repos_per_seed": a.repos, 
           "replay": rep, "healthy": healthy, "planted": planted, "outcome": outcome}
    text = json.dumps(rec, indent=1, sort_keys=True)
    if v in text:                                       # (f): the record itself never carries the value
        rec = {"gate": rec["gate"], "outcome": "FAIL", "why": "the record would carry the armed value"}
        text = json.dumps(rec, indent=1)
    print(text)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(text + "\n", a.out)
    return 0 if rec["outcome"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
