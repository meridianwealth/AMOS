"""F192 / CL-736 gate: the control-byte guard and the escape allowance, replayed and planted.

    py -3.14 scripts/mc_f192_control_bytes.py [--seed N] [--worlds N] [--no-replay]

Two legs, both on this estate's own record (research/R-F192-ledger-nul-byte.md):

  REPLAY. Every first-parent commit's diff of a text path (`safe_commit.TEXT_SUFFIXES`),
  read with `git log -p --text`, and the net raw control bytes each commit
  added per path. That is what `safe_commit.control_byte_change` would have
  refused had it stood since the start: the false-refusal count of the guard
  is every refusal here that was not a defect.

  WORLDS. Real lines of HEAD's `MILESTONE_LEDGER.md` (lines with no control
  byte), sampled per seed. Each world plants one control byte at a random
  place and checks the four invariants:
    I1  the guard refuses the planted byte (RED plant caught)
    I2  the guard is quiet on the healthy twin, the same line appended clean
    I3  the classifier keeps the line rewritten to its escape (GREEN)
    I4  the classifier still loses the escape with any one other character
        changed (the allowance excuses nothing else)

Exit 0 when every invariant holds in every world, 1 otherwise.
"""
from __future__ import annotations

import argparse
import collections
import os
import random
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance.safe_commit import (TEXT_SUFFIXES, _CONTROL,  # noqa: E402
                                                  control_byte_change)
from adaptive_apex.health.checkers.architecture import (  # noqa: E402
    CONTROL_BYTE, classify_text_change, escape_controls)

R24 = {
    "red": [
        "planted world: one control byte (0x00-0x08, 0x0b, 0x0c, 0x0e-0x1f or "
        "0x7f, drawn per world) inserted at a random offset of a real ledger "
        "line. I1 RED - the guard must refuse it; a miss is a guard that reads "
        "the byte as text.",
        "planted near-miss: the line rewritten to its escape AND one other "
        "character changed. I4 RED - the classifier must read the HEAD line as "
        "lost; a GREEN is an allowance that excuses more than the byte.",
    ],
    "green": [
        "the healthy twin: the same real line appended with no control byte. "
        "I2 GREEN - the guard must stay quiet.",
        "the ruled rewrite: the planted line rewritten to its escape and "
        "nothing else. I3 GREEN - the classifier must keep it.",
    ],
    "same_path": (
        "every world runs the same sampled HEAD line through the same two "
        "functions the commit route and the nightly monitor call "
        "(safe_commit.control_byte_change, architecture.classify_text_change); "
        "the plant and its twin differ only in the byte."),
    "seeds": {"fixed": [20261119, 20261120],
              "fresh": "--seed, any value; a repeat reproduces exactly"},
}

_DIFF_FILE = re.compile(rb"^\+\+\+ b/(.*)$")


def _git(*args, text=False):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          env=git_env.scrubbed(), check=True,
                          text=text, encoding="utf-8" if text else None).stdout


def replay():
    """{(commit, path): {byte: net added}} over first-parent history."""
    globs = [f"*{s}" for s in TEXT_SUFFIXES]
    proc = subprocess.Popen(
        ["git", "log", "--first-parent", "-p", "--text", "--unified=0", "--no-color",
         "--no-renames", "--format=@@COMMIT %H", "HEAD", "--", *globs],
        cwd=REPO, stdout=subprocess.PIPE, env=git_env.scrubbed())
    out = collections.defaultdict(collections.Counter)
    commit = path = None
    n_commits = 0
    for raw in proc.stdout:
        if raw.startswith(b"@@COMMIT "):
            commit = raw[9:].strip().decode()
            n_commits += 1
            continue
        m = _DIFF_FILE.match(raw.rstrip(b"\r\n"))
        if m:
            path = m.group(1).decode("utf-8", "replace")
            continue
        if raw.startswith((b"+++", b"---")) or not raw[:1] in (b"+", b"-"):
            continue
        sign = 1 if raw[:1] == b"+" else -1
        for b in raw[1:].rstrip(b"\n"):
            if b in _CONTROL:
                out[(commit, path)][b] += sign
    proc.wait()
    refusals = {k: {b: v for b, v in c.items() if v > 0}
                for k, c in out.items() if any(v > 0 for v in c.values())}
    return n_commits, refusals


def worlds(seed: int, n: int, lines):
    rng = random.Random(seed)
    ctl = sorted(_CONTROL)
    fails = collections.Counter()
    for _ in range(n):
        ln = rng.choice(lines)
        b = rng.choice(ctl)
        at = rng.randrange(len(ln) + 1)
        planted = ln[:at] + chr(b) + ln[at:]
        head = "# head\n" + ln + "\n"
        # I1: the commit adds the planted line
        r = control_byte_change("x.md", head.encode(), (head + planted + "\n").encode())
        if not (r and r.added == {b: 1}):
            fails["I1"] += 1
        # I2: the healthy twin
        if control_byte_change("x.md", head.encode(), (head + ln + "\n").encode()) is not None:
            fails["I2"] += 1
        old = "# head\n" + planted + "\n"
        esc = escape_controls(planted)
        if classify_text_change(old, "# head\n" + esc + "\n")[0] != "GREEN":
            fails["I3"] += 1
        # I4: the escape and one other character changed (outside the escape)
        cut = [i for i in range(len(esc)) if not (at <= i < at + 4)]
        if cut:
            i = rng.choice(cut)
            near = esc[:i] + ("#" if esc[i] != "#" else "@") + esc[i + 1:]
            if classify_text_change(old, "# head\n" + near + "\n")[0] != "RED":
                fails["I4"] += 1
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--no-replay", action="store_true")
    a = ap.parse_args(argv)
    ok = True
    if not a.no_replay:
        n, ref = replay()
        print(f"REPLAY: {n} first-parent commits touching a text path; "
              f"{len(ref)} (commit, path) pair(s) the guard would have refused")
        by_ext = collections.Counter(os.path.splitext(p)[1] for (_c, p) in ref)
        print(f"  by suffix: {dict(sorted(by_ext.items()))}")
        for (c, p), bs in sorted(ref.items(), key=lambda kv: kv[0][1]):
            kinds = ", ".join(f"0x{b:02x} x{k}" for b, k in sorted(bs.items()))
            print(f"  {c[:9]}  {p}  {kinds}")
    text = _git("show", "HEAD:MILESTONE_LEDGER.md", text=True)
    lines = [ln.rstrip("\r") for ln in text.split("\n")
             if ln.strip() and not CONTROL_BYTE.search(ln)]
    for seed in (a.seed or R24["seeds"]["fixed"]):
        f = worlds(seed, a.worlds, lines)
        verdict = "GREEN" if not f else "RED"
        ok &= not f
        print(f"WORLDS seed {seed}: {a.worlds} worlds over {len(lines):,} real ledger "
              f"lines; I1-I4 failures {dict(f) or 'none'}  -> {verdict}")
    print("MC GREEN" if ok else "MC RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
