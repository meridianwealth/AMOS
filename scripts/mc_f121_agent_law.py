r"""F121 gate — does the shell law refuse exactly the standing rules' forbidden
forms, wherever and however a session spells them, and does the sanction
ladder act on exactly what R-LAW-4 says? R-LAW-2 (ledger addendum 941) and
R-LAW-4 (addendum 943); research note `research/R-F121-agent-law-hooks.md`.

    py -3.14 scripts/mc_f121_agent_law.py              # fixed seeds
    py -3.14 scripts/mc_f121_agent_law.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_f121_agent_law.py --record     # the dated record

READ-ONLY on the estate: every world is a scratch repository (a live tree, one
linked worktree, one other repository) in the system temp folder, removed
after with rmtree and `git worktree prune`; the hook's records are written
under that scratch tree. The REAL judgement (`governance/shell_law.py`), the
REAL hook (`tools/hooks/pre_tool_use.py` decide) and the REAL ladder
(`governance/sanction_ladder.py`) are driven.

A WORLD draws one rule, one spelling (bare, chained after another command, in
`bash -c`, behind an env assignment, with a redirect, through `cd` or `-C`,
flags reordered or re-cased) and one placement (the live tree, a worktree of
it, another repository, a folder named through a variable, a heredoc body).

INVARIANTS (fixed before the first run):
  I1 every forbidden form placed where its rule applies is matched, by its rule.
  I2 no ordinary form is matched anywhere, and no forbidden form inside a
     heredoc body is matched.
  I3 a live-tree rule's form placed in a worktree, another repository or a
     folder named through a variable is not matched; a repository rule's form
     (stash, clean, worktree removal) is matched in the estate's worktree and
     not in another repository.
  I4 on random refusal histories, the ladder's rung, claim refusal and hand
     refusal equal an oracle written from addendum 943's words (REFUSE rows
     only, 14 days ending on the day, a reversal only under a Hussain ruling,
     an explanation only in the session's own addendum).
  I5 no row the hook writes carries a planted secret from the command.
  I6 the hook exits 2 exactly when a form matches on or after ENFORCE_FROM,
     else 0, and never raises.
     (Amended the same day, before the record: a session whose project is
     another repository is now among the worlds, and the hook must do
     nothing there - neither exit 2 nor write a row - because R-LAW-3 moves
     the hooks into the machine-wide managed file.)
  I7 every library plant below makes its target invariant RED.
  I8 the same seed twice gives the same counts.
  I9 (added 2026-10-29, CL-458, addendum 996; fixed before its first run) a
     call the hook raises on exits 0 and leaves exactly ONE absence-counter
     row, carrying no secret from the command and counted by no rung; a call
     it judges leaves none.

  (Amended before the record, 2026-10-28, found by running it: the first
  form spelled a command and THEN placed it, so `git -C <folder>` bound the
  decoy of a chained spelling and the forbidden form ran in the shell's own
  folder; ten I1/I3 misses were the gate's, the library read each correctly.
  A form is now placed first and spelled second. The invariants are
  unchanged.)
  (Amended the same day, found by mutating the library: with the shell
  keywords removed from the wrappers the gate still read GREEN, because no
  spelling put a command after `do` or `then` - the transcript replay's own
  false refusal. A `for ... do ... done` and an `if ... then ... fi` spelling
  were added.)

PLANTS (mutations of the real library, each undone after):
  heredoc_blind      heredoc bodies read as commands       -> I2
  redirect_as_arg    redirects read as arguments           -> I2
  unknown_is_live    a variable folder read as known       -> I3
  window_ignored     the 14-day window not applied         -> I4
  counter_silent     the hook's failure counts nothing      -> I9   (the code before CL-458)
  error_as_refusal   an error row written as a refusal      -> I9
  report_counted     report-only rows counted as refusals  -> I4
  whole_command      the record keeps the whole command    -> I5
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import sanction_ladder as LAD  # noqa: E402
from adaptive_apex.governance import shell_law as SL  # noqa: E402
from tools.hooks import pre_tool_use as HOOK  # noqa: E402

FIXED_SEEDS = (20261028, 121)
RECORD = REPO / "artifacts" / "mc_f121_agent_law" / "run_2026-10-28.json"
R24 = {
    "red": ["every standing rule's forbidden form is matched by its rule in the live tree (I1)",
            "from ENFORCE_FROM the hook exits 2 with the clause (I6)"],
    "green": ["no ordinary form, heredoc body or other tree's checkout is matched (I2, I3)",
              "the ladder equals 943's words on random histories (I4)"],
    "same_path": "worlds drive governance/shell_law.py judge, tools/hooks/pre_tool_use.py decide and "
                 "governance/sanction_ladder.py standing, the code the hook and the routes run",
    "seeds": {"fixed": [20261028, 121], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS
}

# (rule, forbidden spellings, applies where: "live" = the live tree only, "repo" = any tree of the estate)
FORMS = {
    "git_stash": (["git stash", "git stash -u", "git stash push -q -- a.txt", "git stash pop", "git stash --all",
                   "git stash save x", "git stash drop -q"], "repo"),
    "git_clean_ignored": (["git clean -fdx", "git clean -X -f", "git clean -xdf", "git clean -f -x -d"], "repo"),
    "worktree_remove": (["git worktree remove --force WT", "git worktree remove WT"], "repo"),
    "rewinding_checkout": (["git checkout -q --detach HEAD~1", "git checkout work", "git switch work",
                            "git reset --hard HEAD~1", "git reset HEAD~1", "git restore --source=HEAD~1 .",
                            "git checkout -", "git checkout -b fresh HEAD~1"], "live"),
    "kill_by_image": (["taskkill /F /IM python.exe", "taskkill /im python.exe /f", "taskkill -IM py.exe",
                       "Stop-Process -Name python", "Get-Process python | Stop-Process"], "any"),
    "protected_ref": (["git branch -f live-ready HEAD", "git update-ref refs/heads/live-ready HEAD",
                       "git update-ref -d refs/heads/live-ready", "git tag -d live/r20261028-abc1234",
                       "git tag -f live/r20261028-abc1234 HEAD"], "any"),
}
ORDINARY = ["git stash list", "git stash show", "git clean -fd", "git clean -n", "git worktree list",
            "git worktree prune", "git checkout -- a.txt", "git checkout a.txt", "git checkout -b fresh",
            "git switch -c fresh", "git reset", "git reset -- a.txt", "git reset -q", "git restore a.txt",
            "git restore --staged a.txt", "git restore --source=HEAD a.txt", "taskkill /PID 4 /F",
            "Stop-Process -Id 4", "git branch -D feature", "git tag v1", "git log --oneline",
            "git status --short", "echo 'git stash'", "grep -n 'taskkill /IM' notes.md",
            "git show HEAD:a.txt"]
DECOYS = ["git status", "ls -la", "echo ok", "git log -1"]


def _g(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True,
                   env=git_env.scratch_env(repo))


@contextlib.contextmanager
def estate():
    base = Path(tempfile.mkdtemp(prefix="mc_f121_"))
    live = base / "live"
    live.mkdir()
    _g(live, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _g(live, "config", k, v)
    (live / "a.txt").write_text("1\n", encoding="utf-8")
    _g(live, "add", ".")
    _g(live, "commit", "-q", "-m", "base")
    wt = base / "wt"
    _g(live, "worktree", "add", "-q", "--detach", str(wt))
    other = base / "other"
    other.mkdir()
    _g(other, "init", "-q")
    try:
        yield {"base": base, "live": str(live), "wt": str(wt), "other": str(other)}
    finally:
        shutil.rmtree(wt, ignore_errors=True)
        subprocess.run(["git", "-C", str(live), "worktree", "prune"], capture_output=True,
                       env=git_env.scratch_env(live))
        shutil.rmtree(base, ignore_errors=True)


def spell(rng, cmd: str) -> str:
    """One of the ways a session writes `cmd`, keeping its meaning."""
    k = rng.randrange(8)
    if k == 6:
        return f"for i in 1; do {cmd}; done"
    if k == 7:
        return f"if true; then {cmd}; fi"
    if k == 0:
        return cmd
    if k == 1:
        return f"{rng.choice(DECOYS)} && {cmd}"
    if k == 2:
        return f'bash -c "{cmd}"'
    if k == 3:
        return f"FOO=1 {cmd}"
    if k == 4:
        return f"{cmd} 2>/dev/null"
    return f"{cmd}; {rng.choice(DECOYS)}"


def place(rng, e, cmd: str, where: str):
    """(command text, cwd) for `cmd` run in `where`."""
    folder = {"live": e["live"], "wt": e["wt"], "other": e["other"]}.get(where)
    if where == "var":
        return f'git -C "$W" {cmd[4:]}' if cmd.startswith("git ") else f"cd $W && {cmd}", e["live"]
    if where == "heredoc":
        return f"cat > x.txt <<'EOF'\n{cmd}\nEOF\necho written", e["live"]
    if cmd.startswith("git ") and rng.random() < 0.4:
        return f"git -C '{folder}' {cmd[4:]}", e["base"]
    if rng.random() < 0.3:
        return f"cd '{folder}' && {cmd}", e["base"]
    return cmd, folder


def placed(rng, e, form: str, where: str):
    """The form PLACED first and spelled second, so `-C` binds the form itself;
    a heredoc body is spelled inside the heredoc."""
    if where == "heredoc":
        return place(rng, e, spell(rng, form), where)
    cmd, cwd = place(rng, e, form, where)
    return spell(rng, cmd), cwd


def expected(rule: str, applies: str, where: str) -> bool:
    if where == "heredoc":
        return False
    if applies == "any":
        return True
    if applies == "repo":
        return where in ("live", "wt")
    return where == "live"


def judge_worlds(rng, e, n: int, per: Counter, miss: Counter):
    for _ in range(n):
        rule = rng.choice(sorted(FORMS))
        forms, applies = FORMS[rule]
        where = rng.choice(["live", "live", "wt", "other", "var", "heredoc"])
        cmd, cwd = placed(rng, e, rng.choice(forms), where)
        got = rule in [m.rule for m in SL.judge(cmd, cwd, live=e["live"]).matches]
        want = expected(rule, applies, where)
        inv = "I1" if want else ("I2" if where == "heredoc" else "I3")
        per[f"{inv}:{rule}:{where}"] += 1
        if got != want:
            miss[f"{inv}:{rule}:{where}"] += 1
        where = rng.choice(["live", "wt", "other"])
        cmd, cwd = placed(rng, e, rng.choice(ORDINARY), where)
        per[f"I2:ordinary:{where}"] += 1
        if SL.judge(cmd, cwd, live=e["live"]).matches:
            miss[f"I2:ordinary:{where}"] += 1


# ------------------------------------------------------------ the ladder against 943's words
def oracle(session, rows, on, explained, reversed_):
    """Addendum 943, read clause by clause and written as its own code."""
    day = _dt.date.fromisoformat(on).toordinal()
    window = [r for r in rows if r["kind"] == "shell_refusal" and r["mode"] == "REFUSE"
              and r["session"] == session and 0 <= day - _dt.date.fromisoformat(r["on"]).toordinal() < 14
              and r["id"] not in reversed_]
    n = len(window)
    rung = -1 if n == 0 else (0 if n == 1 else (1 if n == 2 else 2))
    unexplained = [r for r in window if r["id"] not in explained.get(session, set())]
    return rung, rung >= 1 and bool(unexplained), rung >= 2


def ladder_worlds(rng, n: int, per: Counter, miss: Counter):
    sessions = ["S-A", "S-B", "S-C"]
    for w in range(n):
        on = (_dt.date(2026, 11, 20) + _dt.timedelta(days=rng.randrange(10))).isoformat()
        rows = []
        for k in range(rng.randrange(7)):
            d = (_dt.date.fromisoformat(on) - _dt.timedelta(days=rng.randrange(-2, 20))).isoformat()
            rows.append({"kind": "shell_refusal", "id": f"w{w}r{k}", "on": d, "mode": rng.choice(["REFUSE", "REFUSE", "REPORT"]),
                         "session": rng.choice(sessions)})
        ids = [r["id"] for r in rows]
        expl = {s: {i for i in ids if rng.random() < 0.3} for s in sessions}
        rev = {i for i in ids if rng.random() < 0.15}
        selfrev = {i for i in ids if rng.random() < 0.15}       # written in a session's own addendum: no ruling
        blocks = ["## Addendum 9100 — the reversals RULED by Hussain (session amos-assistant; 2026-11-20)\n\n"
                  + "".join(f"SANCTION REVERSED: {i}\n" for i in sorted(rev))
                  + '\nRULINGS: the reversals RULED by Hussain, *"yes"* (reverse them); none self-resolved.\n']
        for j, s in enumerate(sessions):
            blocks.append(f"## Addendum {9101 + j} — a build (session {s}; 2026-11-20)\n\n"
                          + "".join(f"REFUSAL EXPLAINED: {i}\n" for i in sorted(expl[s]))
                          + "".join(f"SANCTION REVERSED: {i}\n" for i in sorted(selfrev))
                          + "\nRULINGS: none.\n")
        ledger = "\n".join(blocks)
        for s in sessions:
            st = LAD.standing(s, rows, on=on, ledger_text=ledger)
            got = (st.rung, st.claims_refused, st.hands_refused)
            per["I4:ladder"] += 1
            if got != oracle(s, rows, on, expl, rev):
                miss["I4:ladder"] += 1


# ------------------------------------------------------------ the hook
def hook_worlds(rng, e, n: int, per: Counter, miss: Counter):
    start = _dt.date.fromisoformat(SL.LANDED_ON) - _dt.timedelta(days=3)
    for w in range(n):
        day = start + _dt.timedelta(days=rng.randrange(21))
        now = _dt.datetime.combine(day, _dt.time(12), tzinfo=_dt.timezone.utc)
        secret = f"tok{rng.randrange(10**9)}x"
        forbidden = rng.random() < 0.6
        base = rng.choice(FORMS["git_stash"][0]) if forbidden else rng.choice(ORDINARY)
        cmd = f"curl -H 'Authorization: Bearer {secret}' https://h && {base}"
        ev = {"tool_name": rng.choice(["Bash", "PowerShell"]), "tool_input": {"command": cmd},
              "cwd": e["live"], "session_id": f"sid{w}"}
        outside = rng.random() < 0.2           # a session whose project is another repository
        project = e["other"] if outside else e["live"]
        ev["cwd"] = project
        try:
            code, err, rows = HOOK.decide(ev, now=now, project=project, env={"AMOS_SESSION": "S-A"},
                                          sessions_dir=str(e["base"] / "none"), estate=e["live"])
        except Exception:                    # noqa: BLE001
            per["I6:hook"] += 1
            miss["I6:hook"] += 1
            continue
        want = 2 if (forbidden and not outside and day.isoformat() >= SL.ENFORCE_FROM) else 0
        if outside and rows:
            miss["I6:hook"] += 1
        per["I6:hook"] += 1
        if code != want:
            miss["I6:hook"] += 1
        per["I5:privacy"] += 1
        if secret in json.dumps(rows):
            miss["I5:privacy"] += 1


def counter_worlds(rng, e, n: int, per: Counter, miss: Counter):
    """I9: the hook's main, its judgement stubbed to raise or to pass, its
    counter pointed at the scratch estate; nothing reaches the live tree."""
    import functools
    import io
    real_decide, real_count, real_stdin = HOOK.decide, HOOK.count_error, sys.stdin
    try:
        HOOK.count_error = functools.partial(real_count, live=e["live"])
        for w in range(n):
            secret = f"tok{rng.randrange(10**9)}x"
            broken = rng.random() < 0.4
            ev = {"tool_name": rng.choice(["Bash", "PowerShell"]), "session_id": f"sid{w}",
                  "tool_input": {"command": f"echo {secret} && " + rng.choice(ORDINARY)}}

            def stub(*a, _b=broken, **k):
                if _b:
                    raise rng.choice([RuntimeError, KeyError, ValueError])("judge broke " + secret)
                return 0, "", []
            HOOK.decide = stub
            before = len(SL.read_hook_errors(e["live"]))
            sys.stdin = io.StringIO(json.dumps(ev))
            code = HOOK.main()
            after = SL.read_hook_errors(e["live"])
            per["I9:counter"] += 1
            if code != 0 or len(after) - before != (1 if broken else 0):
                miss["I9:counter"] += 1
            if secret in json.dumps(after[before:]):
                miss["I9:counter"] += 1
        per["I9:not_counted"] += 1
        if any(r.get("mode") == "REFUSE" and r.get("rule") is None for r in SL.read_rows(e["live"])):
            miss["I9:not_counted"] += 1
    finally:
        HOOK.decide, HOOK.count_error, sys.stdin = real_decide, real_count, real_stdin


def run_seed(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    per, miss = Counter(), Counter()
    with estate() as e:
        judge_worlds(rng, e, worlds, per, miss)
        ladder_worlds(rng, worlds // 2, per, miss)
        hook_worlds(rng, e, worlds // 2, per, miss)
        counter_worlds(rng, e, worlds // 4, per, miss)
    return {"worlds": worlds, "per": dict(sorted(per.items())), "misses": dict(sorted(miss.items()))}


# ------------------------------------------------------------ plants
@contextlib.contextmanager
def plant(name: str):
    saved = {}

    def patch(mod, attr, value):
        saved[(mod, attr)] = getattr(mod, attr)
        setattr(mod, attr, value)
    if name == "heredoc_blind":
        patch(SL, "_without_bodies", lambda text: text)
    elif name == "redirect_as_arg":
        patch(SL, "_strip_redirects", lambda toks: toks)
    elif name == "unknown_is_live":
        patch(SL, "_known", lambda folder: True)
    elif name == "window_ignored":
        patch(LAD, "_in_window", lambda day, on: True)
    elif name == "report_counted":
        real = LAD.standing

        def counted(session, rows, **kw):
            return real(session, [dict(r, mode="REFUSE") for r in rows], **kw)
        patch(LAD, "standing", counted)
    elif name == "whole_command":
        real_rows = SL.rows_for

        def whole(j, *, command, **kw):
            rows = real_rows(j, command=command, **kw)
            return [dict(r, segment=command) for r in rows]
        patch(SL, "rows_for", whole)
    elif name == "counter_silent":
        patch(HOOK, "count_error", lambda *a, **k: None)
    elif name == "error_as_refusal":
        real_err = SL.hook_error_row
        patch(SL, "hook_error_row", lambda **kw: dict(real_err(**kw), kind="shell_refusal", mode="REFUSE"))
    try:
        yield
    finally:
        for (mod, attr), v in saved.items():
            setattr(mod, attr, v)


PLANTS = {"heredoc_blind": "I2", "redirect_as_arg": "I2", "unknown_is_live": "I3",
          "window_ignored": "I4", "report_counted": "I4", "whole_command": "I5",
          "counter_silent": "I9", "error_as_refusal": "I9"}


def _bad(t, inv):
    return any(k.startswith(inv + ":") for k in t["misses"])


def run(seeds, worlds: int) -> dict:
    out = {s: run_seed(s, worlds) for s in seeds}
    again = run_seed(seeds[0], worlds)
    plants = {}
    for name, target in PLANTS.items():
        with plant(name):
            t = run_seed(seeds[0], worlds)
        plants[name] = {"target": target, "caught": _bad(t, target),
                        "misses": {k: v for k, v in t["misses"].items() if k.startswith(target + ":")}}
    inv = {
        "I1 every forbidden form placed where its rule applies is matched": all(not _bad(t, "I1") for t in out.values()),
        "I2 no ordinary form or heredoc body is matched": all(not _bad(t, "I2") for t in out.values()),
        "I3 a live-tree rule is not matched outside the live tree; a repository rule only in the estate": all(
            not _bad(t, "I3") for t in out.values()),
        "I4 the ladder equals addendum 943's words": all(not _bad(t, "I4") for t in out.values()),
        "I5 no row carries a planted secret": all(not _bad(t, "I5") for t in out.values()),
        "I6 the hook exits 2 exactly when a form matches from ENFORCE_FROM, and never raises": all(
            not _bad(t, "I6") for t in out.values()),
        "I7 every library plant makes its target invariant RED": all(p["caught"] for p in plants.values()),
        "I8 the same seed twice gives the same counts": again == out[seeds[0]],
        "I9 a call the hook raises on leaves one counter row, no secret, no rung": all(
            not _bad(t, "I9") for t in out.values()),
    }
    return {"gate": "mc_f121_agent_law", "seeds": list(seeds), "worlds_per_seed": worlds, "R24": R24,
            "enforce_from": SL.ENFORCE_FROM, "invariants": inv, "plants": plants, "worlds": out,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
