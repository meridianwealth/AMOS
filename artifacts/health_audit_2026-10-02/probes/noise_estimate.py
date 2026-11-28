"""Day-one size of the WIRED-UNEXERCISED list, estimated statically.

For each standing loop's TRUE import closure (the estate's walker plus the
`scripts.*` imports it does not follow), count first-party functions, and
split them by whether ANY file in the same closure references the function's
name (ast Name load / Attribute attr / keyword-free getattr strings are not
followed). A function nobody in the process's closure names cannot be entered
in that process except through dynamic dispatch - it is import baggage, and a
module-level 'static chain exists' rule would publish it as
WIRED-UNEXERCISED forever. Read-only."""
import ast, json, pathlib, sys, collections
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod").resolve()
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
from adaptive_apex.governance.import_closure import closure

ENTRIES = {
    "creation": ["scripts/loop_background.py", "scripts/run_specifications.py"],
    "tester": ["scripts/loop_tester.py", "scripts/run_specifications.py", "scripts/receipt_events.py"],
    "fabric": ["scripts/loop_fabric.py"],
}


def parse(p):
    try:
        return ast.parse(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def defs(tree):
    out = []

    def walk(node, stack, in_class):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                deco = [getattr(d, "id", getattr(d, "attr", "")) for d in ch.decorator_list]
                out.append((".".join(stack + [ch.name]), ch.name, ch.lineno, in_class, deco,
                            bool(stack) and not in_class))
                walk(ch, stack + [ch.name], False)
            elif isinstance(ch, ast.ClassDef):
                walk(ch, stack + [ch.name], True)
            else:
                walk(ch, stack, in_class)
    walk(tree, [], False)
    return out


def refs(tree):
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            names.add(n.id)
        elif isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.ImportFrom):
            pass
    return names


grand = {}
for loop, entries in ENTRIES.items():
    files, _ = closure([REPO / e for e in entries], REPO)
    trees = {f: parse(f) for f in files}
    allrefs = set()
    for f, t in trees.items():
        if t is not None:
            allrefs |= refs(t)
    total = noref = dunder = nested = 0
    exc_only = 0
    by_file = collections.Counter()
    for f, t in trees.items():
        if t is None:
            continue
        for qual, name, line, in_class, deco, is_nested in defs(t):
            total += 1
            grand[(f, qual)] = grand.get((f, qual), False)
            if name.startswith("__") and name.endswith("__"):
                dunder += 1
                grand[(f, qual)] = True
                continue
            if name in allrefs:
                grand[(f, qual)] = True
            else:
                noref += 1
                by_file[f.relative_to(REPO).as_posix()] += 1
    print(f"{loop}: closure files {len(files)}, functions {total}, dunder {dunder}, "
          f"NEVER NAMED by any file in this loop's closure: {noref} ({100*noref/total:.0f}%)")
    for fn, n in by_file.most_common(8):
        print(f"      {n:4d}  {fn}")
tot = len(grand)
never = sum(1 for v in grand.values() if not v)
print(f"\nUNION of the three loops: {tot} distinct functions; named by no file of ANY loop closure that contains them: {never} ({100*never/tot:.0f}%)")

# how many of the union are inside 'except' handlers or guarded-optional blocks is not measurable statically;
# count functions whose ONLY references are inside an `except` body or under `if __name__ == '__main__'` as a hint
main_only = 0
for loop, entries in ENTRIES.items():
    pass
# modules of the first-party package outside every loop closure (the NOT-REACHED / TEST-ONLY population)
allpy = [p.resolve() for p in (REPO / "adaptive_apex").rglob("*.py") if "__pycache__" not in p.parts]
three = set()
for loop, entries in ENTRIES.items():
    files, _ = closure([REPO / e for e in entries], REPO)
    three |= files
outside = [p for p in allpy if p not in three]
nf = 0
for p in outside:
    t = parse(p)
    if t is not None:
        nf += len(defs(t))
print(f"adaptive_apex modules outside all three loop closures: {len(outside)} of {len(allpy)} files, {nf} functions")

# of those, how many are imported by NO non-test first-party file at all (the regime_exit/spec_ensemble class)?
tests = [p for p in (REPO / "tests").rglob("*.py")]
prod = [p for p in list((REPO / "adaptive_apex").rglob("*.py")) + list((REPO / "scripts").rglob("*.py")) + list((REPO / "tools").rglob("*.py")) if "__pycache__" not in p.parts]
from adaptive_apex.governance.import_closure import imports_of, module_path
imported_by_prod = collections.defaultdict(set)
for p in prod:
    for m in imports_of(p, REPO):
        base = m
        while base:
            mp = module_path(base, REPO)
            if mp is not None:
                if mp.resolve() != p.resolve():
                    imported_by_prod[mp.resolve()].add(p.resolve())
                break
            base = base.rsplit(".", 1)[0] if "." in base else ""
imported_by_tests = set()
for p in tests:
    for m in imports_of(p, REPO):
        base = m
        while base:
            mp = module_path(base, REPO)
            if mp is not None:
                imported_by_tests.add(mp.resolve())
                break
            base = base.rsplit(".", 1)[0] if "." in base else ""
no_prod = [p for p in allpy if p.name != "__init__.py" and not imported_by_prod.get(p)]
test_only = [p for p in no_prod if p in imported_by_tests]
print(f"adaptive_apex modules imported by NO production file (adaptive_apex/scripts/tools): {len(no_prod)}; of which imported by a test (TEST-ONLY at module level): {len(test_only)}")
for p in sorted(test_only)[:60]:
    print("     ", p.relative_to(REPO).as_posix())
# transitive: modules whose only production importers are themselves test-only (regime_exit behind regime_forecast)
to = set(test_only)
changed = True
while changed:
    changed = False
    for p in allpy:
        if p in to or p.name == "__init__.py":
            continue
        imps = imported_by_prod.get(p, set())
        if imps and all(i in to for i in imps) and p in imported_by_tests:
            to.add(p); changed = True
print(f"TEST-ONLY at module level, transitive: {len(to)} modules")
for name in ("regime_exit.py", "regime_forecast.py", "spec_ensemble.py", "regime_weight_test.py"):
    print("   ", name, "in transitive TEST-ONLY set:", any(p.name == name for p in to))
