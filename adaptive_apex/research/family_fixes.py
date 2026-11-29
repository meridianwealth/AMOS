"""WHEN WAS THIS FAMILY LAST FIXED? Read at run time, with no git.

F199 / CL-59, R1 (RULED by Hussain, "yes", ledger note 7b8a7f23, carried in addendum 1316):
*"ADMISSIBLE means only bars after the family's last fix, one clock"*. The last fix is the
latest of:
  * the family's last GRID fix, derived from git by `tools/family_fixes.py` into the committed
    register `config/family_fixes.json`. The loops run from a release export with no `.git`
    (CL-244), and `tests/test_f199_family_fixes.py` holds the register current;
  * the `effective` date of the convention version in force for the family
    (`config/family_conventions.yaml`, read by `family_convention.read_versions`);
  * the map version's fix (`shape_family_map.MAP_VERSION`, same register).

ONE CLOCK, AND ITS GRAIN. A window bar is UNSEEN only when its MARKET DATE is AFTER the fix's UTC
date. A bar dated the fix day is SEEN. That is conservative by up to one day, and it is stated,
never tuned. Intraday bars are compared on their date part.

WHAT IT CANNOT SEE (R1's limit (i), note Part 4 step 3): a design decision a session took before
any commit. The recorded fix is then too LATE, so bars are counted SEEN that were seen: this
errs toward fewer admissible bars, never more.

~~"never more"~~ held only while the register was CURRENT. *(Corrected 2026-11-29, F199 / CL-969,
session A1.)* The register always trails the grid commit it records (a fix's time is that commit's
own committer time, so the commit cannot carry it), and only a test held it current: 016c6e5f
admitted two families and the register was stale for 5 h 53 min (measured,
`research/measure_cl969_register_staleness.py`). A NEW family read FIX_UNKNOWN, which is closed;
but a family whose grid CHANGED kept its older date, and the bars between the two fixes were
counted UNSEEN although the family was designed with them visible: OPEN.

THE STALE CHECK (CL-969). The register carries each family's `value_digest`, the digest of the
grid value its fix date belongs to, extracted from the source by the same AST rules the deriving
tool uses (they live here, so both read one definition). `load` re-extracts every value from the
shipped source files, which a release export carries, and needs no git. A family whose value no
longer matches, or whose entry carries no digest, is moved into the register's `stale` block with
its reason, and `last_fix` reads None (FIX_UNKNOWN). A map version that no longer matches makes
every `uses_map` family read None. Failing closed costs labels reading FIX_UNKNOWN until the
register is re-derived (`py -3.14 tools/family_fixes.py build`); failing open cost an
ADMISSIBLE label on bars that were seen.
"""
from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

REGISTER_REL = "config/family_fixes.json"
SPECS = "scripts/run_specifications.py"
LIBRARY = "adaptive_apex/research/rule_library.py"
MAP = "adaptive_apex/research/shape_family_map.py"


# ---- the extraction rules: one definition, read by the deriving tool and by `load` ----------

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


def value_digest(value: str) -> str:
    """The digest a register entry carries for the extracted value its fix date belongs to."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def current_values(repo) -> Tuple[Dict[str, str], Optional[str]]:
    """family -> its extracted value in the source files under `repo` NOW (a library admission
    owns the family where both carry it, as `tools/family_fixes.py derive` reads it), and the
    current map version. A source that cannot be read gives no values, so its families fail closed."""
    def read(rel):
        try:
            return (Path(repo) / rel).read_text(encoding="utf-8")
        except OSError:
            return ""
    vals = dict(specs_values(read(SPECS)))
    vals.update(library_values(read(LIBRARY)))
    return vals, map_value(read(MAP)).get("MAP_VERSION")


def verify(register: Mapping, repo) -> dict:
    """The register with every family whose recorded value no longer matches the source under
    `repo` moved into `stale` (family -> reason). Never raises; never edits the file."""
    reg = dict(register)
    fams = dict(reg.get("families") or {})
    if not fams and not reg.get("map_version"):
        return reg
    vals, cur_map = current_values(repo)
    stale = dict(reg.get("stale") or {})
    for f, e in list(fams.items()):
        want = (e or {}).get("value_digest")
        if not want:
            stale[f] = "the register entry carries no value digest, so its date cannot be verified"
        elif f not in vals:
            stale[f] = "the family's value is no longer in the source files"
        elif value_digest(vals[f]) != want:
            stale[f] = ("the family's grid value changed after the register was derived: its "
                        "recorded fix date is older than the value in force")
        else:
            continue
        fams.pop(f)
    mv = reg.get("map_version") or {}
    if mv and mv.get("value") != cur_map:
        stale["map_version"] = (f"the register's map version {mv.get('value')!r} is not the "
                                f"source's {cur_map!r}")
        reg["map_version"] = None
    reg["families"] = fams
    if stale:
        reg["stale"] = stale
    return reg


@dataclass(frozen=True)
class LastFix:
    family: str
    fixed_on: str              # UTC date, YYYY-MM-DD
    basis: str                 # which part fixed it last: grid | convention | map_version
    parts: Tuple[Tuple[str, Optional[str]], ...]


def load(repo) -> dict:
    """The register as committed, VERIFIED against the source files under `repo` (`verify`,
    CL-969): a family whose value moved since the register was derived is in `stale`, not in
    `families`. A missing or unreadable register reads as EMPTY, and every family then has no
    fix on record. A replay states that; it never invents a date."""
    p = Path(repo) / REGISTER_REL
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return verify(raw, repo) if isinstance(raw, dict) else {}


def last_fix(family: str, *, register: Mapping, conventions: Optional[Mapping] = None,
             uses_map: bool = False) -> Optional[LastFix]:
    """The family's last fix, or None when the register does not carry the family (the replay
    then says FIX_UNKNOWN; it never treats the family as unfixed).

    `uses_map`: count the map version's fix too. True for a spawned strategy, whose family
    reached it through the shape map. False for a family cell judged directly."""
    fam = (register.get("families") or {}).get(family)
    if not fam or not fam.get("fixed_on"):
        return None
    if uses_map and "map_version" in (register.get("stale") or {}):
        return None             # CL-969: the map moved since the register; its fix is unknown
    parts = [("grid", str(fam["fixed_on"])[:10])]
    entries = (conventions or {}).get(family) or []
    if entries:
        parts.append(("convention", str(entries[-1].get("effective"))[:10]))
    if uses_map:
        mv = register.get("map_version") or {}
        parts.append(("map_version", (str(mv["fixed_on"])[:10] if mv.get("fixed_on") else None)))
    dated = [(d, k) for k, d in parts if d]
    d, k = max(dated)
    return LastFix(family, d, k, tuple(parts))


def split_seen(dates: Sequence[str], fixed_on: str) -> Tuple[int, int, Optional[str]]:
    """(seen, unseen, first unseen date) of window bar dates against the fix date."""
    seen = sum(1 for d in dates if str(d)[:10] <= fixed_on)
    first = next((d for d in dates if str(d)[:10] > fixed_on), None)
    return seen, len(dates) - seen, first
