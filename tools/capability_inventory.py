"""What already exists — GENERATED from the code, never written by hand.

**READ THIS BEFORE YOU BUILD ANYTHING.** One command answers whether the
thing you are about to write already exists:

    python tools/capability_inventory.py --check regime

WHY THIS EXISTS — THREE WASTED BUILDS IN ONE DAY
=================================================
On 2026-08-25 the same session built three things that were already in the
repo, and found out only by accident:

  * a **regime estimator**, when `runtime/regime_assess.py` (SVC-024) had
    shipped 2026-08-13 with the full contract and invariants, AND a fitted
    3-state HMM already sat in `runtime/regime_parameters.py`;
  * a **prose classifier for asset class**, when a structured `asset_class`
    column sat on every row of the library;
  * an escalation of **25 instrument decisions**, when checklist item A1
    already assigned that field to the strategy.

None was a process failure. All three were *not knowing what was there*. A
hand-written inventory would have gone stale and lied; this one is regenerated
on every invocation, so it can only ever describe the code as it is.

WHAT IT DELIBERATELY DOES NOT DO
=================================
**It does not judge quality.** A module appearing here means it exists, not
that it works or that it is finished. `PlaceholderEstimator` appears, and its
own docstring says it is *"not fitted, not calibrated, not an HMM"* — the
inventory surfaces that line rather than hiding it, because "exists but is a
placeholder" is exactly the state a builder needs to know about.

**It does not replace reading the module.** It tells you where to look. A
`--check` hit is the start of a read, not a substitute for one.

DETERMINISM
===========
No clock, no randomness, no network. Output depends only on the files on disk.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

#: Directories under `adaptive_apex/` that are NOT capabilities, each with
#: its reason. Everything else is scanned, RECURSIVELY, by walking the
#: tree - the list of packages is DERIVED, never hand-maintained (item 6,
#: addendum 305). Before: a hand list of 12 that omitted health/, testing/,
#: prospecting/, reporting/, evidence/, indicators/, series/, stats/ and
#: strategy/, and a non-recursive glob that would have missed
#: health/checkers/ even had health/ been listed - so `--check cusum`
#: returned "no module matches" while the CUSUM sat in promotion_judge.py
#: and monitors.py, which is this tool's own failure mode inside itself.
PACKAGES_EXCLUDED = {
    "scenarios": "the harness judges the system; it is not a capability OF it",
    "secrets": "never scanned, never printed",
    "data": "series and caches, not code (data_on_disk() reports them)",
    "artifacts": "evidence, not code",
    ".ipynb_checkpoints": "editor artefact",
    "__pycache__": "bytecode",
}


def packages() -> tuple:
    """Every directory under adaptive_apex/ holding a .py, minus the
    stated exclusions, as POSIX paths relative to adaptive_apex/."""
    root = REPO / "adaptive_apex"
    out = set()
    for path in root.rglob("*.py"):
        rel = path.relative_to(root)
        if any(part in PACKAGES_EXCLUDED for part in rel.parts[:-1]):
            continue
        if len(rel.parts) == 1:
            continue                       # top-level modules: see scan()
        out.add(rel.parent.as_posix())
    return tuple(sorted(out))


#: Kept as a name for readers of older notes; the VALUE is derived.
PACKAGES = packages()

#: **`scripts/` IS SCANNED TOO, AND WAS NOT UNTIL 2026-08-26.**
#:
#: The inventory covered `adaptive_apex/` only, so every RUNNER and every
#: PIPELINE was invisible to it: `run_specifications.py` (the library
#: backtester), `regime_loop.py` and `cross_asset_loop.py` (the live
#: detectors), `build_breadth_series.py`, the vendor fetchers, the audit
#: scripts. A session asking "do we have a regime loop?" got no hits and would
#: have built a second one — the exact failure this tool exists to prevent,
#: reappearing in the tool itself.
#:
#: Scripts are where the WIRING lives. A library module says a capability
#: exists; a script says how it is actually invoked, with which inputs, and
#: what it writes. Both matter to somebody deciding whether to build.
SCRIPT_DIRS = ("scripts", "tools")

#: A ruled figure is one whose value was decided by a ruling rather than by
#: whoever last edited the file. Finding one means: do not re-derive it.
RULING_ID = re.compile(r"\b(R-[A-Z]{1,6}-\d+|SVC-\d+|§\d+(?:\.\d+)?)\b")


def _first_sentence(doc: str) -> str:
    if not doc:
        return ""
    text = " ".join(doc.strip().splitlines()[0:1]).strip()
    return text[:150]


def _module_facts(path: pathlib.Path) -> dict:
    """Docstring summary, public classes/functions, rulings cited."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return {"summary": "(unparseable)", "classes": [], "functions": [],
                "rulings": [], "constants": []}
    doc = ast.get_docstring(tree) or ""
    classes, funcs, consts = [], [], []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            classes.append(node.name)
        elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            funcs.append(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                # A SHOUTING name at module level is a declared constant, and
                # a declared constant is usually a decision someone made.
                if isinstance(t, ast.Name) and t.id.isupper() and len(t.id) > 3:
                    consts.append(t.id)
    body = path.read_text(encoding="utf-8", errors="replace")
    return {
        "summary": _first_sentence(doc),
        "doc": doc,
        "classes": classes, "functions": funcs, "constants": consts,
        "rulings": sorted(set(RULING_ID.findall(body))),
        # **A PLACEHOLDER THAT SAYS SO IS THE MOST IMPORTANT THING HERE.**
        "self_declared_placeholder": bool(re.search(
            r"placeholder|not fitted|not calibrated|stub|not implemented|"
            r"interim, UNMEASURED", body, re.I)),
    }


def scan() -> dict:
    out = {}
    root = REPO / "adaptive_apex"
    for pkg in packages():
        directory = root / pkg
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.py")):
            if path.name == "__init__.py":
                continue
            out[f"{pkg}/{path.name}"] = _module_facts(path)
    # top-level runners inside the package (run_paper_bot.py etc.)
    for path in sorted(root.glob("*.py")):
        if path.name != "__init__.py":
            out[path.name] = _module_facts(path)
    for d in SCRIPT_DIRS:
        directory = REPO / d
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.py")):
            if path.name == "__init__.py":
                continue
            out[f"{d}/{path.name}"] = _module_facts(path)
    return out


def parameter_sets() -> list:
    """Fitted parameter sets registered in code — what is ALREADY FITTED.

    The regime HMM is the worked example: a 3-state Gaussian fit existed on
    BTC daily from 2026-08-14, and a later session built a second estimator
    without knowing.
    """
    found = []
    for path in sorted((REPO / "adaptive_apex").rglob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'family\s*=\s*["\']([^"\']+)["\']', text):
            for i in re.finditer(r'instance_id\s*=\s*["\']([^"\']+)["\']',
                                 text):
                pass
            found.append({"family": m.group(1),
                          "file": str(path.relative_to(REPO))})
    seen, out = set(), []
    for f in found:
        key = (f["family"], f["file"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def data_on_disk() -> list:
    """Series and caches already fetched. Fetching twice is cheap; NOT
    knowing a series exists is what makes someone build a second fetcher."""
    out = []
    for pattern in ("data/backtests/*/*.csv", "artifacts/*.csv",
                    "artifacts/*.json", "data/specifications/*.json"):
        for path in sorted(REPO.glob(pattern)):
            try:
                size = path.stat().st_size
            except OSError:
                continue
            out.append({"path": str(path.relative_to(REPO)),
                        "kb": round(size / 1024, 1)})
    return out


def guards() -> list:
    """Tests whose docstring says what defect they prevent. **Read the guard
    before changing what it guards** — several encode a ruling."""
    out = []
    for path in sorted((REPO / "tests").glob("test_*.py")):
        try:
            doc = ast.get_docstring(ast.parse(
                path.read_text(encoding="utf-8", errors="replace"))) or ""
        except SyntaxError:
            doc = ""
        if doc:
            out.append({"test": path.name, "guards": _first_sentence(doc)})
    return out


def check(term: str, modules: dict) -> list:
    """**THE FUNCTION THIS FILE EXISTS FOR.** Does something already do X?"""
    hits, pattern = [], re.compile(term, re.I)
    for name, facts in modules.items():
        where = []
        if pattern.search(name):
            where.append("filename")
        if pattern.search(facts.get("doc", "")):
            where.append("docstring")
        for kind in ("classes", "functions", "constants"):
            if any(pattern.search(x) for x in facts[kind]):
                where.append(kind)
        if where:
            hits.append({"module": name, "matched": where,
                         "summary": facts["summary"],
                         "placeholder": facts["self_declared_placeholder"],
                         "rulings": facts["rulings"][:6]})
    return hits


def main() -> int:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(
        description="What already exists. Run --check BEFORE building.")
    ap.add_argument("--check", metavar="TERM",
                    help="does something already do this? e.g. --check regime")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--guards", action="store_true")
    ap.add_argument("--data", action="store_true")
    args = ap.parse_args()

    modules = scan()

    if args.check:
        hits = check(args.check, modules)
        if not hits:
            print(f"No module matches {args.check!r}.")
            print("That is NOT proof it does not exist — try a synonym, and "
                  "read `adaptive_apex/` before concluding.")
            return 0
        print(f"{len(hits)} module(s) already touch {args.check!r}. "
              "**READ THESE BEFORE BUILDING.**\n")
        for h in hits:
            flag = "  [SELF-DECLARED PLACEHOLDER]" if h["placeholder"] else ""
            print(f"  {h['module']}{flag}")
            print(f"      {h['summary']}")
            print(f"      matched on: {', '.join(h['matched'])}")
            if h["rulings"]:
                print(f"      cites: {', '.join(h['rulings'])}  "
                      "<- ruled figures; do not re-derive")
            print()
        print("A placeholder flag means the CONTRACT exists and the "
              "implementation is honest about being unfinished — the seam is "
              "usually what you want, not a rewrite.")
        return 0

    if args.json:
        print(json.dumps({"modules": modules, "parameter_sets":
                          parameter_sets(), "data": data_on_disk(),
                          "guards": guards()}, indent=1))
        return 0

    if args.guards:
        for g in guards():
            print(f"  {g['test']:<52} {g['guards'][:80]}")
        return 0

    if args.data:
        for d in data_on_disk():
            print(f"  {d['kb']:>9.1f} KB  {d['path']}")
        return 0

    placeholders = [n for n, f in modules.items()
                    if f["self_declared_placeholder"]]
    ruled = sorted({r for f in modules.values() for r in f["rulings"]})
    print("CAPABILITY INVENTORY — generated, never written\n")
    print(f"  modules                {len(modules)}")
    print(f"  self-declared          {len(placeholders)}  "
          "<- contract exists, implementation unfinished")
    print(f"    placeholders")
    print(f"  distinct rulings cited {len(ruled)}")
    print(f"  data files on disk     {len(data_on_disk())}")
    print(f"  tests that state what  {len(guards())}")
    print(f"    they guard")
    print("\n  RULED FIGURES CITED IN CODE — do not re-derive any of these:")
    print("   ", ", ".join(ruled[:40]))
    print("\n  SELF-DECLARED PLACEHOLDERS — the seam exists, the "
          "implementation does not:")
    for n in placeholders[:14]:
        print(f"    {n}")
    print("\n  Ask before you build:  "
          "python tools/capability_inventory.py --check <term>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
