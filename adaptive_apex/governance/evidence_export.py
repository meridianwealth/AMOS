"""The evidence branch, exported per data area for Hussain to upload (F58 /
CL-1072; Hussain, 2026-12-04, "okay do it", relayed by amos-assistant).

WHAT IT WRITES. When the tip of `evidence/live-stores` has moved since the
newest export, it writes one dated folder under the export root (by default
`<parent of the live tree>/exports`, never inside the repository or the vault)
holding:

  live-stores_<area>.zip   one per data area (the folder under data/), made by
                           `git archive` from the tip's TREE, so every file is
                           the snapshot's bytes with the commit's own time
  MANIFEST.json            the tip's manifest, byte for byte
  SOURCE.txt               the branch, the tip and its line, the export date
  CHANGED.txt              what to upload: the areas changed since the previous
                           export first, then EVERY area with the date of the
                           export in which it last changed
  EXPORT.json              this tool's record and marker: per area its digest,
                           zip, store count and last-changed export

This is the layout of the hand archive `exports/evidence-live-stores_2026-12-04/`
plus CHANGED.txt and EXPORT.json.

THE TWO CHOICES, R-CL1072-1 PROVISIONAL (`research/R-CL1072-evidence-export.md`,
gate `scripts/mc_cl1072_export_policy.py`, PASS at ffadb58f):
  * TRIGGER: the nightly runs `export` and it writes only when the tip moved;
    `tools/evidence_export.py` runs the same function on demand.
  * RETENTION: the newest RETAIN exports this tool marked are kept. Older
    marked ones are removed. A folder without EXPORT.json (a person's, like
    the hand archive) is never touched, and the newest is never removed.

WHY CHANGED.txt READS BY DATE. Replayed on the real branch history, the reading
"changed since the previous export" misses areas whenever an upload is skipped:
I1 failed in 11 of 15 seed x cadence cells. The by-date reading held in all 15.
So upload every area whose last-changed date is on or after the date of your
last upload.

WHAT IT DOES THAT THE ASK DID NOT REQUIRE.
  (1) Each zip is checked against the manifest's stores before the folder is
      published. An area whose stores are not in the snapshot tree is named
      NOT EXPORTED (the CL-1074 aux hole), never silently left out.
  (2) The folder is built under a `.partial-` name and renamed whole, so a
      reader never sees half an export.
  (3) The export's date is the caller's (S8). A person's folder of the same
      name is never overwritten: the export takes the next free suffix.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from adaptive_apex.governance import evidence_snapshot as ES
from adaptive_apex.governance import live_stores as LS

#: R-CL1072-1 PROVISIONAL, chosen a priori: about a week of exports at one per
#: snapshot day (32 of 54 days measured), matching the ruled weekly snapshot
#: cadence; ~78 MB each.
RETAIN = 7
MARK = "EXPORT.json"
FOLDER = "evidence-live-stores_"
PARTIAL = ".partial-"


class ExportError(RuntimeError):
    pass


@dataclass
class Export:
    folder: Optional[str]                    # None: the tip has not moved
    tip: Optional[str]
    changed: List[str] = field(default_factory=list)
    not_exported: Dict[str, str] = field(default_factory=dict)
    pruned: List[str] = field(default_factory=list)
    previous: Optional[str] = None


def default_root(repo: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(repo)), "exports")


def area_of(rel: str) -> str:
    return rel.split("/")[1]


def _git(repo: str, *args: str) -> bytes:
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    if p.returncode != 0:
        raise ExportError(f"git {' '.join(args[:2])}: {p.stderr.decode('utf-8', 'replace').strip()}")
    return p.stdout


def _write(path: str, data: bytes) -> None:
    from adaptive_apex.runtime.durable_replace import write_bytes
    write_bytes(path, data)


def marked(root: str) -> List[dict]:
    """This tool's exports under `root`, oldest first (by their own seq)."""
    out = []
    if not os.path.isdir(root):
        return out
    for name in os.listdir(root):
        p = os.path.join(root, name, MARK)
        if name.startswith(PARTIAL) or not os.path.isfile(p):
            continue
        try:
            rec = json.loads(open(p, encoding="utf-8").read())
        except (OSError, ValueError):
            continue
        if rec.get("tool") == __name__:
            out.append({**rec, "_folder": os.path.join(root, name)})
    return sorted(out, key=lambda r: r.get("seq", 0))


def _digests(stores: Dict[str, dict]) -> Dict[str, dict]:
    by: Dict[str, List[str]] = {}
    for rel, e in sorted(stores.items()):
        by.setdefault(area_of(rel), []).append(f"{rel}:{e['sha256']}")
    return {a: {"digest": hashlib.sha256("\n".join(v).encode()).hexdigest(), "stores": len(v)}
            for a, v in by.items()}


def _free_name(root: str, made_on: str) -> str:
    base = FOLDER + made_on
    name, n = base, 1
    while os.path.exists(os.path.join(root, name)):
        n += 1
        name = f"{base}_{n}"
    return name


def export(repo: str, made_on: str, *, root: Optional[str] = None, retain: int = RETAIN,
           force: bool = False) -> Export:
    """Export the evidence branch's tip if it moved since the newest export.
    `made_on` is the caller's date (S8). Refuses outside the live tree."""
    import datetime as _dt
    _dt.date.fromisoformat(made_on)
    if retain < 1:
        raise ExportError("retain must keep at least the newest export")
    if not LS.is_live_tree(repo):
        raise ExportError(f"{repo} is not the live tree: its evidence branch is not the record")
    root = root or default_root(repo)
    repo_abs = os.path.abspath(repo)
    if os.path.abspath(root).startswith(repo_abs + os.sep) or os.path.abspath(root) == repo_abs:
        raise ExportError(f"the export root {root} is inside the repository; exports never are")
    tip = ES.newest(repo)
    if not tip:
        return Export(None, None)
    have = marked(root)
    prev = have[-1] if have else None
    if prev and prev.get("tip") == tip and not force:
        return Export(None, tip, previous=prev["_folder"])
    meta = ES.manifest_meta(repo, tip)
    stores = meta.get("stores", {})
    in_tree = set(_git(repo, "ls-tree", "-r", "--name-only", tip).decode().splitlines())
    dig = _digests(stores)
    os.makedirs(root, exist_ok=True)
    name = _free_name(root, made_on)
    work = os.path.join(root, PARTIAL + name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    res = Export(os.path.join(root, name), tip, previous=prev["_folder"] if prev else None)
    areas: Dict[str, dict] = {}
    try:
        for a in sorted(dig):
            rels = sorted(r for r in stores if area_of(r) == a)
            paths = [(stores[r].get("tree") or ES.PREFIX + r) for r in rels]
            held = [p for p in paths if p in in_tree]
            missing = [r for r, p in zip(rels, paths) if p not in in_tree]
            zname = f"live-stores_{a}.zip"
            if held:
                _git(repo, "archive", "--format=zip", "-o", os.path.join(work, zname), tip, "--", *held)
                with zipfile.ZipFile(os.path.join(work, zname)) as z:
                    files = {i.filename for i in z.infolist() if not i.filename.endswith("/")}
                if files != set(held):
                    raise ExportError(f"{zname} holds {len(files)} file(s), the tree {len(held)}")
            if missing:
                res.not_exported[a] = (f"{len(missing)} store(s) the manifest lists are not in the "
                                       f"snapshot tree: {', '.join(missing)}")
            old = (prev or {}).get("areas", {}).get(a)
            moved = not old or old.get("digest") != dig[a]["digest"]
            if moved:
                res.changed.append(a)
            areas[a] = {**dig[a], "zip": zname if held else None, "exported": len(held),
                        "last_changed": made_on if moved else old["last_changed"],
                        "last_changed_export": name if moved else old["last_changed_export"]}
        gone = sorted(set((prev or {}).get("areas", {})) - set(areas))
        line = _git(repo, "log", "-1", "--format=%ci %s", tip).decode().strip()
        _write(os.path.join(work, "MANIFEST.json"), _git(repo, "show", f"{tip}:{ES.MANIFEST}"))
        _write(os.path.join(work, "SOURCE.txt"),
               (f"branch {ES.BRANCH} tip {tip}\n{line}\nexported {made_on} by {__name__} "
                f"(F58 / CL-1072) as {name}\n").encode())
        _write(os.path.join(work, "CHANGED.txt"), _changed_text(name, made_on, prev, areas, res, gone).encode())
        rec = {"format": 1, "tool": __name__, "name": name, "made_on": made_on, "tip": tip,
               "seq": (prev or {}).get("seq", 0) + 1, "previous": prev["name"] if prev else None,
               "areas": areas, "not_exported": res.not_exported, "gone": gone,
               "ruling": "R-CL1072-1 PROVISIONAL (research/R-CL1072-evidence-export.md)"}
        _write(os.path.join(work, MARK), (json.dumps(rec, indent=1, sort_keys=True) + "\n").encode())
        os.replace(work, res.folder)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    keep = marked(root)
    for old in keep[:-retain]:
        if old["_folder"] != res.folder:
            shutil.rmtree(old["_folder"])
            res.pruned.append(old["_folder"])
    return res


def _changed_text(name, made_on, prev, areas, res, gone) -> str:
    lines = [f"EXPORT {name} ({made_on}), tip {res.tip}",
             "",
             "WHAT TO UPLOAD: every area whose LAST CHANGED date below is ON OR AFTER the date of your",
             "last upload. That holds even if you skipped exports in between. A list of only what changed",
             "since the previous export would miss areas whenever an upload is skipped",
             "(R-CL1072-1, gate scripts/mc_cl1072_export_policy.py).",
             ""]
    if prev:
        lines.append(f"CHANGED SINCE THE PREVIOUS EXPORT ({prev['name']}, {prev['made_on']}): "
                     + (", ".join(res.changed) or "none"))
    else:
        lines.append("FIRST EXPORT: upload every area")
    lines += ["", f"{'area':16s} {'last changed':12s} {'stores':>6s}  zip"]
    for a, e in sorted(areas.items(), key=lambda kv: (kv[1]["last_changed"], kv[0]), reverse=True):
        z = e["zip"] or "NOT EXPORTED"
        lines.append(f"{a:16s} {e['last_changed']:12s} {e['stores']:6d}  {z}")
    for a, why in sorted(res.not_exported.items()):
        lines.append(f"NOT EXPORTED in {a}: {why}")
    for a in gone:
        lines.append(f"GONE: area {a} was in the previous export and is in no store of this tip")
    return "\n".join(lines) + "\n"
