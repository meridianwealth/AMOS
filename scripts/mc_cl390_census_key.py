r"""MC gate for CL-390: the record-writer census's two readers name the same file for every key.

Pre-registered in `artifacts/mc_cl390_census_key/preregistration.md` (sha1 beside it), written and
hashed before `adaptive_apex/governance/gate_report.py` changed.

    py -3.14 scripts/mc_cl390_census_key.py --seed 20261026
    py -3.14 scripts/mc_cl390_census_key.py --seed 7 --plant w0
    py -3.14 scripts/mc_cl390_census_key.py --live

Three designs run on the same seeded worlds: W0 is HEAD's `gate_report` as it was before the build
(`git show` of the pre-registration's commit, executed as its own module), DA is W0 with only the
stale reader repaired for a bare non-`mc_` key (the narrowest fix), D1 is the shipped module. Each
world is a set of planted sources in a temporary directory (created with exclusive mode, deleted
after) and a declaration table under the spellings a session might write. A key AGREES when the
stale reader refuses it exactly when it suppresses nothing — when removing it leaves every source's
covered sites unchanged — which is the rule `stale_site_declarations` claims for itself. Nothing
live is written; `--live` runs the four census readers on the real tree under W0 and D1 and records
whether they differ. The record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl390_census_key"
PRE_FOLD = "b1557241"
N_WORLDS = 2000

R24 = {
    "red": [
        "--plant w0: HEAD's readers - I1 (a root writer's key reads 'the gate is gone') and I5 RED",
        "--plant da: the stale reader alone repaired - I1 RED on a root mc_ file and an out-of-census key",
    ],
    "green": [
        "I1 every key's stale verdict is exactly 'suppresses nothing', every world",
        "I2 every flagged source has a key spelling both readers accept",
        "I3 the pinned legacy readings hold (bare mc_ is scripts/ only; repo-relative; missing gate)",
        "I5 the CL-390 world (root conftest.py declared bare) is quiet and not stale",
        "I6 its twin (scripts/mc_x.py declared bare) is quiet and not stale",
        "I7 the same seed run twice gives identical results",
    ],
    "same_path": "plant and twin run the same world builder through the same census functions; "
                 "only the module the readers come from differs",
    "seeds": {"fixed": [20261026, 7], "fresh": "1026, run once and recorded"},
}

FOLDERS = ("", "", "scripts", "scripts", "tools", "adaptive_apex/x", "tests")


def _module(source: str, name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = str(REPO / "adaptive_apex" / "governance" / "gate_report.py")
    exec(compile(source, mod.__file__, "exec"), mod.__dict__)
    return mod


def w0_module() -> types.ModuleType:
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/governance/gate_report.py"],
                         cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return _module(src, "gate_report_w0")


def da_module() -> types.ModuleType:
    """W0 with ONLY the stale reader's key rule repaired: a bare non-mc_ key reads at the root."""
    mod = w0_module()
    import pathlib

    def stale(repo=mod.REPO):
        out = []
        for gate, sites in sorted(mod.NON_RECORD_SITES.items()):
            if "/" in gate or not gate.startswith("mc_"):
                p = pathlib.Path(repo, gate)
            else:
                p = pathlib.Path(repo, "scripts", gate)
            if not p.exists():
                out.append(f"{gate}: the gate is gone")
                continue
            src = p.read_text(encoding="utf-8", errors="replace")
            have = {t for _, t in mod.write_sites(src)} | {t for _, t in mod.record_sites(src)}
            out.extend(f"{gate}: {t}" for t in sorted(sites) if t not in have)
        return out
    mod.stale_site_declarations = stale
    return mod


def _source(uid: str) -> str:
    return "from pathlib import Path\n" + 'Path("artifacts/' + uid + '.json").' + "write_text('{}')\n"


def _site(uid: str) -> str:
    return 'Path("artifacts/' + uid + '.json").' + "write_text('{}')"


def world(rng: random.Random, i: int) -> tuple:
    """(sources {rel: text}, table {key: {site: why}}). Each declared file's site is unique."""
    files = {}
    for j in range(rng.randint(3, 7)):
        folder = rng.choice(FOLDERS)
        name = ("mc_" if rng.random() < 0.5 else "w_") + f"f{j}.py"
        if rng.random() < 0.15 and files:          # a name collision across folders
            name = rng.choice(sorted(files)).rsplit("/", 1)[-1]
        rel = f"{folder}/{name}" if folder else name
        files[rel] = f"u{i}_{j}"
    table = {}
    for rel, uid in sorted(files.items()):
        if rng.random() < 0.25:
            continue                               # left undeclared
        name = rel.rsplit("/", 1)[-1]
        spell = rng.choice(("rel", "bare", "dot", "wrong"))
        key = {"rel": rel, "bare": name, "dot": "./" + name,
               "wrong": f"gone_{uid}.py"}[spell]
        table.setdefault(key, {})[_site(uid)] = "planted"
    return {rel: _source(uid) for rel, uid in files.items()}, table


def _covered(mod, sources: dict) -> dict:
    out = {}
    for rel, s in mod._sources(None, sources):
        d = mod._declared(rel)
        out[rel] = frozenset(t for _, t in mod.record_sites(s) if t in d)
    return out


def _materialise(sources: dict) -> str:
    d = tempfile.mkdtemp(prefix="cl390_")
    for rel, text in sources.items():
        p = os.path.join(d, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "x", encoding="utf-8") as fh:
            fh.write(text)
    return d


def judge(mod, sources: dict, table: dict) -> dict:
    """I1 and I2 on one world under one module's readers."""
    root = _materialise(sources)
    saved = mod.NON_RECORD_SITES
    try:
        mod.NON_RECORD_SITES = dict(table)
        full = _covered(mod, sources)
        stale = mod.stale_site_declarations(root)
        # Amendment 1: the unit is the (key, site) pair, as the stale reader refuses per site.
        disagree = []
        pairs = 0
        for key in sorted(table):
            whole = [x for x in stale if x.startswith(f"{key}: ")
                     and x[len(key) + 2:] not in table[key]]   # the key itself refused
            for site in sorted(table[key]):
                pairs += 1
                rest = dict(table)
                rest[key] = {t: w for t, w in table[key].items() if t != site}
                mod.NON_RECORD_SITES = rest
                suppresses = _covered(mod, sources) != full
                mod.NON_RECORD_SITES = dict(table)
                refused = bool(whole) or f"{key}: {site}" in stale
                if refused == suppresses:          # agreement: refused <=> suppresses nothing
                    disagree.append(f"{key} :: {site}")
        flagged = set(mod.record_writers(sources=sources))
        inexpressible = []
        for rel in sorted(flagged):
            uid_site = [t for _, t in mod.record_sites(sources[rel])]
            name = rel.rsplit("/", 1)[-1]
            ok = False
            for key in (rel, name, "./" + name):
                mod.NON_RECORD_SITES = {key: {t: "x" for t in uid_site}}
                quiet = rel not in mod.record_writers(sources={rel: sources[rel]})
                fresh = mod.stale_site_declarations(root)
                if quiet and not fresh:
                    ok = True
                    break
            if not ok:
                inexpressible.append(rel)
        return {"keys": pairs, "disagree": disagree,
                "flagged": len(flagged), "inexpressible": inexpressible}
    finally:
        mod.NON_RECORD_SITES = saved
        shutil.rmtree(root, ignore_errors=True)


def legacy(mod) -> dict:
    """I3, I5, I6 on fixed worlds."""
    gate = _source("leg")
    site = _site("leg")
    res = {}
    saved = mod.NON_RECORD_SITES
    try:
        def quiet(rel, key):
            mod.NON_RECORD_SITES = {key: {site: "x"}}
            return rel not in mod.record_writers(sources={rel: gate})

        def stale(files, key):
            root = _materialise({f: gate for f in files})
            try:
                mod.NON_RECORD_SITES = {key: {site: "x"}}
                return mod.stale_site_declarations(root)
            finally:
                shutil.rmtree(root, ignore_errors=True)
        res["bare_mc_covers_scripts"] = quiet("scripts/mc_a.py", "mc_a.py")
        res["bare_mc_not_tools"] = not quiet("tools/mc_a.py", "mc_a.py")
        res["repo_relative"] = quiet("tools/w_a.py", "tools/w_a.py")
        res["missing_gate_is_gone"] = stale([], "mc_zz.py") == ["mc_zz.py: the gate is gone"]
        res["I5_plant_quiet"] = quiet("conftest.py", "conftest.py")
        res["I5_plant_not_stale"] = stale(["conftest.py"], "conftest.py") == []
        res["I6_twin_quiet"] = quiet("scripts/mc_x.py", "mc_x.py")
        res["I6_twin_not_stale"] = stale(["scripts/mc_x.py"], "mc_x.py") == []
    finally:
        mod.NON_RECORD_SITES = saved
    return res


def checks(mod, seed: int) -> dict:
    rng = random.Random(seed)
    keys = disagree = flagged = inexpressible = 0
    examples = []
    for i in range(N_WORLDS):
        sources, table = world(rng, i)
        r = judge(mod, sources, table)
        keys += r["keys"]
        disagree += len(r["disagree"])
        flagged += r["flagged"]
        inexpressible += len(r["inexpressible"])
        if (r["disagree"] or r["inexpressible"]) and len(examples) < 5:
            examples.append({"world": i, "table": sorted(table), **r})
    return {"worlds": N_WORLDS, "keys": keys, "disagree": disagree, "flagged": flagged,
            "inexpressible": inexpressible, "examples": examples, "legacy": legacy(mod)}


def verdicts(res: dict) -> dict:
    lg = res["legacy"]
    return {
        "I1": "GREEN" if res["disagree"] == 0 and res["keys"] > 0 else "RED",
        "I2": "GREEN" if res["inexpressible"] == 0 and res["flagged"] > 0 else "RED",
        "I3": "GREEN" if all(lg[k] for k in ("bare_mc_covers_scripts", "bare_mc_not_tools",
                                             "repo_relative", "missing_gate_is_gone")) else "RED",
        "I5": "GREEN" if lg["I5_plant_quiet"] and lg["I5_plant_not_stale"] else "RED",
        "I6": "GREEN" if lg["I6_twin_quiet"] and lg["I6_twin_not_stale"] else "RED",
    }


def live() -> dict:
    """I4: the four census readers on the real tree, under W0 and D1."""
    w0 = w0_module()
    out = {}
    for name, mod in (("W0", w0), ("D1", gate_report)):
        out[name] = {"record_writers": mod.record_writers(REPO),
                     "in_place_writers": mod.in_place_writers(REPO),
                     "redirect_records": mod.redirect_records(REPO),
                     "stale": mod.stale_site_declarations(REPO)}
    out["identical"] = {k: out["W0"][k] == out["D1"][k] for k in out["D1"]}
    out["counts"] = {k: len(v) for k, v in out["D1"].items()}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261026)
    ap.add_argument("--plant", default="", choices=("", "w0", "da"))
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sha = (OUT / "prereg_sha1.txt").read_text(encoding="utf-8").strip()
    if a.live:
        res = live()
        body = {"live": res, "read_only": True, "prereg_sha1": sha,
                "I4": "GREEN" if all(res["identical"].values()) else "RED"}
        name = "live.json"
    else:
        mod = {"": gate_report, "w0": None, "da": None}[a.plant]
        mod = mod or (w0_module() if a.plant == "w0" else da_module())
        res = checks(mod, a.seed)
        g = verdicts(res)
        if not a.plant:
            g["I7"] = "GREEN" if checks(gate_report, a.seed) == res else "RED"
        overall = "GREEN" if all(v == "GREEN" for v in g.values()) else "RED"
        body = {"seed": a.seed, "plant": a.plant or None, "design": a.plant.upper() or "D1",
                "checks_run": res["keys"] + res["flagged"] + len(res["legacy"]),
                "prereg_sha1": sha, "verdicts": g, "detail": res, "overall": overall}
        name = f"plant_{a.plant}_seed{a.seed}.json" if a.plant else f"gate_seed{a.seed}.json"
    text = json.dumps(body, indent=1, sort_keys=True, default=str)
    held = gate_report.write_record(text, Path(a.out) if a.out else OUT / name)
    summary = {k: body[k] for k in ("verdicts", "overall", "checks_run") if k in body}
    print(json.dumps(summary or {"I4": body["I4"], "counts": body["live"]["counts"],
                                 "identical": body["live"]["identical"]}))
    print(f"record: {held}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
