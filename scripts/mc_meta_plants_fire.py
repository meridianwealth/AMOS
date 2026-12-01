"""A GATE OVER THE GATES: does every plant actually turn its gate RED?

WHY THIS EXISTS, and it is one session's measured experience rather than a
principle. On 2026-10-01/02 five plants were found to be NO-OPS purely by
accident, and in FOUR of the five the blind spot was the gate's WORLD and
not its check:

  * `mc_productive_increment --plant-claim-band` — the world floored noise
    at 1, so a CONSTANT series never arose and the degenerate-band path the
    plant corrupted was never reached (ledger addendum 482);
  * `mc_productive_increment --plant-level` — two invariants shared a
    pre-seeded baseline, so the level chart read in-control and MASKED the
    defect the other invariant existed to pin (482);
  * `mc_metric_reliability_basis --plant-floor-the-mad` — the oracle asked
    the very function the plant corrupts whether the series was stale, so
    the plant answered the question meant to catch it (484);
  * `mc_lesson_resolution --plant-duplicate-rows` — every lesson in the
    world had a UNIQUE id, so a re-filed lesson could not occur at all,
    though the real ledger carries 427 rows across 15 ids (493);
  * and one plant that simply did not create the hole, because the module
    had defence in depth.

**A plant that does not turn its gate RED proves nothing, and a gate whose
world cannot produce the shape its invariant is about is green for no
reason.** Those were found by chance. This finds them on purpose.

WHAT IT DOES
=============
For every `scripts/mc_*.py`: run it CLEAN (expect GREEN) and run it once
per declared plant (expect RED). Report, per gate:

  OK          clean GREEN and every plant RED
  NO-OP       a plant that left the gate GREEN — the finding
  NO PLANTS   a gate that has never been shown able to fail at all
  CLEAN-RED   the gate is RED before any plant (a live finding, or broken)
  ERROR       it could not run here (network, credentials, a bad flag)

It asserts NOTHING about the gates' own subjects. It measures whether their
plants fire, which is the only evidence that any of them can.

Usage:
  python scripts/mc_meta_plants_fire.py [--worlds 40] [--timeout 150]
         [--only mc_cost] [--list] [--skip-slow]
"""
from __future__ import annotations

import argparse
import glob
import io
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

#: EVERY `--plant...` token anywhere in the file — docstring, usage line or
#: argparse call. Deliberately NOT a parse of the argparse construction:
#: gates declare plants at least three ways (a literal `add_argument`, an
#: f-string, and `"--plant-" + f` over a tuple), and a parser that knew two
#: of them would report the third as NO PLANTS — which is precisely the
#: false-negative this tool exists to find, reappearing inside the tool.
#:
#: A scraped token that is not a real flag comes back as ERROR from the gate
#: itself ("unrecognized arguments"), which is visible and reported, so the
#: cost of over-scraping is noise and the cost of under-scraping would be a
#: silent miss.
_TOKEN = re.compile(r"--plant[\w-]*")
#: `PLANTS = ("a", "b")` and friends, because a plant BUILT from a tuple
#: leaves only the stem `--plant-` in the source text. The scrape above found
#: `mc_activity_stamps`'s six only because that gate also DOCUMENTS them in
#: prose — a gate that built them the same way and said nothing would read as
#: having none. Found by this tool's own pins, not by inspection.
_TUPLE = re.compile(r"^(?:PLANTS|_PLANTS|PLANT_NAMES)\s*=\s*[\(\[]([^\)\]]*)[\)\]]",
                    re.M)


def plants_of(path: str) -> list:
    src = io.open(path, encoding="utf-8").read()
    out = {t.rstrip("-") for t in _TOKEN.findall(src)}
    for m in _TUPLE.finditer(src):
        for tok in m.group(1).split(","):
            tok = tok.strip().strip("\"'")
            if tok and not tok.startswith("#"):
                # both spellings: gates build either `f.replace("_", "-")`
                # or the bare name, and which one is cheap guesswork — a
                # wrong guess returns BAD-ARG, which is reported as noise
                out.add("--plant-" + tok.replace("_", "-"))
                out.add("--plant-" + tok)
    out.discard("--plant-")
    out.discard("")
    # a BARE `--plant` counts only where it is the only token: a handful of
    # gates really do take `--plant`, but in the rest it is the stem of a
    # longer flag caught by the scrape.
    if len(out) > 1:
        out.discard("--plant")
    return sorted(out)


def run(path: str, extra: list, *, worlds: int, timeout: int):
    """(verdict, detail). verdict in GREEN/RED/BAD-ARG/ERROR/TIMEOUT.

    THE EXIT CODE IS THE SIGNAL, and that is measured rather than assumed.
    The first spelling of this function searched the whole output for the
    word RED before checking GREEN, on a comment that claimed "a gate's own
    verdict word wins over its exit code, because several print RED and
    still exit 0" — **which I asserted and never checked.** It misclassified
    eight gates as RED, among them `mc_health_visibility`, whose own output
    says `MC HEALTH-VISIBILITY GREEN`: gates routinely print the word RED in
    prose, in a column, or while reporting their own plant results.

    Measured 2026-10-02 across five gates: a clean run exits 0 and prints
    GREEN, a planted run exits 1 and prints RED, and a bad argument exits 2.
    So: 0 GREEN, 1 RED, 2 BAD-ARG (usually a scraped token that is not a
    real flag), anything else ERROR.
    """
    cmd = [PY, path] + extra
    src = io.open(path, encoding="utf-8").read()
    # `--worlds` is passed ONLY where it is declared as an INTEGER COUNT.
    # `mc_uu_finder` declares `--worlds` as a comma-separated list of world
    # NAMES (`--worlds NULL,GARCH`), so `--worlds 40` asked it for a world
    # called "40" and it raised `ValueError: tuple.index(x)`. This tool then
    # reported that crash as the gate being RED — a finding invented whole
    # by the instrument. Same flag, different meaning, and the type is what
    # distinguishes them.
    m = re.search(r"""add_argument\(\s*['"]--worlds['"][^)]*""", src)
    if m and worlds and "type=int" in m.group(0):
        cmd += ["--worlds", str(worlds)]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    # F22 / CL-1010: a sweep runs every gate clean and once per plant, and 124 gates write
    # their record in place; armed here, the gate and its children never replace an existing
    # record of the gate's own tree (`adaptive_apex/governance/record_shield.py`). Loaded by
    # file path: this script imports nothing from the tree.
    import importlib.util
    import shutil
    import tempfile
    tree = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    shield = os.path.join(REPO, "adaptive_apex", "governance", "record_shield.py")
    spec = importlib.util.spec_from_file_location("_amos_record_shield_runner", shield)
    rs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rs)
    scratch = tempfile.mkdtemp(prefix="amos-meta-shield-")
    try:
        env = rs.child_env(env, scratch, tree)
        try:
            p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                               timeout=timeout, env=env, errors="replace")
        except subprocess.TimeoutExpired:
            return "TIMEOUT", f"exceeded {timeout}s"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    blob = (p.stdout or "") + (p.stderr or "")
    lines = [l.strip() for l in blob.splitlines() if l.strip()]
    # the gate's OWN verdict line, for the detail only — never for the verdict
    said = ""
    for l in reversed(lines):
        if re.match(r"^(MC\b.*)?(PLANTED\s+)?(GREEN|RED)\b", l) or                 re.search(r"\b(GREEN|RED)\b\s*$", l):
            said = l[:120]
            break
    detail = said or (lines[-1][:120] if lines else "(no output)")
    if "Traceback (most recent call last)" in blob:
        # a crash is a broken gate, never a RED verdict. `mc_uu_finder`
        # was reported as a finding on exactly this confusion.
        return "ERROR", f"crashed: {lines[-1][:110] if lines else ''}"
    if p.returncode == 0:
        return "GREEN", detail
    if p.returncode == 1:
        return "RED", detail
    if p.returncode == 2:
        return "BAD-ARG", detail
    return "ERROR", f"exit {p.returncode}: {detail}"


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=40,
                    help="passed to gates that accept it; keeps the sweep fast")
    ap.add_argument("--timeout", type=int, default=150)
    ap.add_argument("--only", default="",
                    help="substring filter on the gate filename")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    gates = sorted(glob.glob(os.path.join(REPO, "scripts", "mc_*.py")))
    gates = [g for g in gates if "meta_plants_fire" not in g]
    if a.only:
        gates = [g for g in gates if a.only in os.path.basename(g)]

    if a.list:
        for g in gates:
            print(f"{os.path.basename(g):44s} {plants_of(g)}")
        return 0

    noop, noplants, cleanred, errors, ok = [], [], [], [], []
    bogus = []
    print(f"SWEEPING {len(gates)} gates at --worlds {a.worlds}, "
          f"timeout {a.timeout}s\n")
    for g in gates:
        name = os.path.basename(g)
        ps = plants_of(g)
        v, d = run(g, [], worlds=a.worlds, timeout=a.timeout)
        if v == "GREEN":
            head = "clean GREEN"
        elif v == "RED":
            cleanred.append((name, d))
            print(f"  {name:44s} CLEAN-RED   {d[:70]}")
            continue
        else:
            errors.append((name, v, d))
            print(f"  {name:44s} {v:9s}   {d[:70]}")
            continue
        if not ps:
            noplants.append(name)
            print(f"  {name:44s} NO PLANTS   {head}")
            continue
        fired, dead = [], []
        for pl in ps:
            pv, pd = run(g, [pl], worlds=a.worlds, timeout=a.timeout)
            if pv == "RED":
                fired.append(pl)
            elif pv == "BAD-ARG":
                # the scraped token is not a real flag — my discovery's
                # noise, NOT a no-op plant. Counted apart so it can never
                # be read as a finding.
                bogus.append((name, pl))
            else:
                dead.append((pl, pv, pd))
        if dead:
            noop.append((name, dead))
            print(f"  {name:44s} NO-OP       "
                  f"{len(dead)}/{len(ps)} plant(s) left it {dead[0][1]}")
            for pl, pv, pd in dead:
                print(f"      {pl}  ->  {pv}")
        else:
            ok.append(name)
            print(f"  {name:44s} OK          {len(fired)} plant(s) all RED")

    print()
    print("=" * 72)
    print(f"OK           {len(ok):3d}  clean GREEN and every plant RED")
    print(f"NO-OP        {len(noop):3d}  A PLANT THAT PROVES NOTHING")
    print(f"NO PLANTS    {len(noplants):3d}  never shown able to fail at all")
    print(f"CLEAN-RED    {len(cleanred):3d}  red before any plant")
    print(f"ERROR        {len(errors):3d}  could not run here")
    print(f"(scraped tokens that are not real flags: {len(bogus)} — this "
          f"tool's own noise, not findings)")
    if noop:
        print("\nNO-OP PLANTS — each one is a check with no evidence behind it:")
        for name, dead in noop:
            for pl, pv, _ in dead:
                print(f"  {name} {pl} -> {pv}")
    if noplants:
        print("\nGATES WITH NO PLANT (listed, not graded — some are "
              "measurement harnesses rather than gates):")
        for n in noplants:
            print(f"  {n}")
    return 1 if noop else 0


if __name__ == "__main__":
    sys.exit(main())
