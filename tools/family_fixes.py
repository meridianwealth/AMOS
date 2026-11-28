"""THE FAMILY FIX REGISTER, built from git: when each family's grid was LAST fixed.

F199 / CL-59, R1 (RULED by Hussain, "yes", ledger note 7b8a7f23, carried in addendum 1316):
a point-in-time replay counts as ADMISSIBLE only the window bars after the family's LAST fix
(grid commit, convention version, map version), on one clock.

The standing loops run from a release export, which has NO `.git` (CL-244). So the
git-derived half of a family's fix cannot be read at run time. This tool derives it ONCE,
from git, into `config/family_fixes.json`, a committed register that
`adaptive_apex/research/family_fixes.py` reads with no git. `check` re-derives it and fails
when the register is stale, and `tests/test_f199_family_fixes.py` runs `check`. A grid
edit therefore cannot land without its fix being recorded.

    py -3.14 tools/family_fixes.py build     # write config/family_fixes.json
    py -3.14 tools/family_fixes.py check     # exit 1 when the register is stale

WHAT COUNTS AS A FIX (the ruled list, read from the code, nothing added):
  * a family whose grid lives in `scripts/run_specifications.py` GRIDS: every commit that
    changed its `GRIDS["<family>"]` value (compared as an AST, so formatting is not a fix);
  * a family admitted from `adaptive_apex/research/rule_library.py`: every commit that
    changed its `CANDIDATES["<family>"]` grid or candidate, or its `ADMITTED_SCOPE` entry
    (admission and its scope are when the family as judged was fixed);
  * the map version: every commit that changed `shape_family_map.MAP_VERSION`.
  The convention versions carry their own `effective` date in `config/family_conventions.yaml`
  and are read there at run time, never copied here.

THE TIME is the commit's COMMITTER time in UTC. That is when the fix entered the shared
history, never earlier. A decision a session took before committing makes the recorded fix
too LATE, never too early (R1's stated limit (i), note Part 4 step 3).
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402

REGISTER = REPO / "config" / "family_fixes.json"
SPECS = "scripts/run_specifications.py"
LIBRARY = "adaptive_apex/research/rule_library.py"
MAP = "adaptive_apex/research/shape_family_map.py"


def _git(args: List[str], repo: Path) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=git_env.scrubbed(), encoding="utf-8").stdout


def _commits(path: str, repo: Path) -> List[Tuple[str, str]]:
    """(sha, committer time UTC ISO) of every commit touching `path`, oldest first."""
    out = _git(["log", "--reverse", "--format=%H %cI", "--", path], repo)
    rows = []
    for line in out.splitlines():
        sha, when = line.split(" ", 1)
        t = dt.datetime.fromisoformat(when).astimezone(dt.timezone.utc)
        rows.append((sha, t.strftime("%Y-%m-%dT%H:%M:%SZ")))
    return rows


def _show(sha: str, path: str, repo: Path) -> Optional[str]:
    try:
        return _git(["show", f"{sha}:{path}"], repo)
    except subprocess.CalledProcessError:
        return None


def _assign(tree: ast.AST, name: str):
    for node in tree.body:
        tgt = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            tgt = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            tgt = node.target
        if isinstance(tgt, ast.Name) and tgt.id == name:
            return node.value
    return None


def _dict_entries(node) -> Dict[str, str]:
    if not isinstance(node, ast.Dict):
        return {}
    out = {}
    for k, v in zip(node.keys, node.values):
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            out[k.value] = ast.dump(v, annotate_fields=False)
    return out


def specs_values(src: str) -> Dict[str, str]:
    """family -> the AST of its GRIDS value in run_specifications."""
    try:
        return _dict_entries(_assign(ast.parse(src), "GRIDS"))
    except SyntaxError:
        return {}


def library_values(src: str) -> Dict[str, str]:
    """ADMITTED family -> the AST of (grid, candidate, admitted scope) in rule_library."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    cands, scope = _assign(tree, "CANDIDATES"), _dict_entries(_assign(tree, "ADMITTED_SCOPE"))
    out = {}
    if isinstance(cands, ast.Dict):
        for k, v in zip(cands.keys, cands.values):
            if not (isinstance(k, ast.Constant) and k.value in scope):
                continue
            if isinstance(v, ast.Call) and len(v.args) >= 3:
                gc = ast.dump(ast.Tuple(elts=list(v.args[1:3]), ctx=ast.Load()), annotate_fields=False)
                out[k.value] = gc + "|" + scope[k.value]
    return out


def map_value(src: str) -> Dict[str, str]:
    try:
        v = _assign(ast.parse(src), "MAP_VERSION")
    except SyntaxError:
        return {}
    return {"MAP_VERSION": v.value} if isinstance(v, ast.Constant) else {}


def _walk(path: str, extract, repo: Path) -> Dict[str, dict]:
    """key -> {fixed_on, commit, first_on, first_commit, changes}: every commit where the
    key's extracted value differs from the previous commit's."""
    seen: Dict[str, dict] = {}
    prev: Dict[str, str] = {}
    for sha, when in _commits(path, repo):
        src = _show(sha, path, repo)
        vals = extract(src) if src is not None else {}
        for key, v in vals.items():
            if prev.get(key) != v:
                e = seen.setdefault(key, {"first_on": when, "first_commit": sha, "changes": 0})
                e.update(fixed_on=when, commit=sha)
                e["changes"] += 1
        prev = vals
    return seen


def derive(repo: Path = REPO) -> dict:
    specs = _walk(SPECS, specs_values, repo)
    lib = _walk(LIBRARY, library_values, repo)
    mp = _walk(MAP, map_value, repo)
    current_lib = library_values((repo / LIBRARY).read_text(encoding="utf-8"))
    current_specs = specs_values((repo / SPECS).read_text(encoding="utf-8"))
    fams = {}
    for f in sorted(set(current_specs) | set(current_lib)):
        src = lib if f in current_lib else specs
        if f in src:
            e = dict(src[f])
            e["owner"] = LIBRARY if f in current_lib else SPECS
            fams[f] = e
    m = mp.get("MAP_VERSION")
    cur_map = map_value((repo / MAP).read_text(encoding="utf-8")).get("MAP_VERSION")
    return {
        "what": ("F199 / CL-59 R1: each family's LAST grid fix from git (committer time, UTC). "
                 "Built by tools/family_fixes.py; read by adaptive_apex/research/family_fixes.py. "
                 "Convention versions are read from config/family_conventions.yaml, not here."),
        "families": fams,
        "map_version": ({"value": cur_map, "fixed_on": m["fixed_on"], "commit": m["commit"]}
                        if m else None),
    }


def render(doc: dict) -> str:
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


def check(repo: Path = REPO) -> List[str]:
    """What differs between the register and git, by family; empty when current. Only the
    fix date and commit are compared, so the register's own commit never makes it stale."""
    want = derive(repo)
    try:
        have = json.loads((repo / "config" / "family_fixes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"register unreadable: {exc}"]
    out = []
    hf, wf = have.get("families", {}), want["families"]
    for f in sorted(set(hf) | set(wf)):
        a, b = hf.get(f), wf.get(f)
        if not a or not b or (a.get("fixed_on"), a.get("commit")) != (b.get("fixed_on"), b.get("commit")):
            out.append(f"{f}: register {a and a.get('fixed_on')} / git {b and b.get('fixed_on')}")
    hm, wm = have.get("map_version") or {}, want.get("map_version") or {}
    if (hm.get("value"), hm.get("fixed_on")) != (wm.get("value"), wm.get("fixed_on")):
        out.append(f"map_version: register {hm} / git {wm}")
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    verb = (argv or sys.argv[1:] or ["check"])[0]
    if verb == "build":
        REGISTER.write_text(render(derive()), encoding="utf-8", newline="\n")
        print(f"WROTE {REGISTER}")
        return 0
    if verb == "check":
        bad = check()
        for b in bad:
            print("STALE", b)
        print("CURRENT" if not bad else f"{len(bad)} stale")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
