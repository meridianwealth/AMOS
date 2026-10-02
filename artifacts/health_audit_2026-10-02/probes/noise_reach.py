"""Name-based reachability from each loop's entry: an OVER-approximation of
what can be entered (any function whose bare name is referenced from reached
code counts as reached, across the whole closure, collisions included). Its
complement is therefore a LOWER bound on the functions a reach recorder in
that process will never see. Read-only."""
import ast, pathlib, sys, collections
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod").resolve()
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
from adaptive_apex.governance.import_closure import closure

ENTRIES = {
    "creation": ("scripts/loop_background.py", ["scripts/loop_background.py", "scripts/run_specifications.py"]),
    "tester": ("scripts/loop_tester.py", ["scripts/loop_tester.py", "scripts/run_specifications.py", "scripts/receipt_events.py"]),
    "fabric": ("scripts/loop_fabric.py", ["scripts/loop_fabric.py"]),
}


def names_in(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
    return out


class Fn:
    __slots__ = ("file", "qual", "name", "refs", "line")


def collect(tree, f):
    fns, modlevel = [], set()

    def walk(node, stack, top):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn = Fn()
                fn.file, fn.qual, fn.name, fn.line = f, ".".join(stack + [ch.name]), ch.name, ch.lineno
                # refs of the body EXCLUDING nested defs (they are their own nodes)
                refs = set()
                for sub in ch.body:
                    refs |= names_shallow(sub)
                for d in ch.decorator_list:
                    modlevel.update(names_in(d))
                for dflt in list(ch.args.defaults) + [d for d in ch.args.kw_defaults if d is not None]:
                    modlevel.update(names_in(dflt))
                fn.refs = refs
                fns.append(fn)
                walk(ch, stack + [ch.name], False)
            elif isinstance(ch, ast.ClassDef):
                # class body executes at import
                for sub in ch.body:
                    if not isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        modlevel.update(names_in(sub))
                walk(ch, stack + [ch.name], False)
            else:
                if top:
                    modlevel.update(names_shallow(ch))
                walk(ch, stack, top)
    walk(tree, [], True)
    return fns, modlevel


def names_shallow(node):
    """names referenced in node, not descending into nested function defs"""
    out = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n is not node:
            continue
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        stack.extend(ast.iter_child_nodes(n))
    return out


union_unreached, union_all = set(), set()
for loop, (entry, entries) in ENTRIES.items():
    files, _ = closure([REPO / e for e in entries], REPO)
    fns, reached_names = [], set()
    for f in files:
        try:
            t = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        fl, ml = collect(t, f)
        fns += fl
        # module-level code of every imported module runs at import;
        # for NON-entry scripts under scripts/ the `if __name__` block does not run, but keep it (over-approx)
        reached_names |= ml
    by_name = collections.defaultdict(list)
    for fn in fns:
        by_name[fn.name].append(fn)
    seen = set()
    frontier = set(reached_names)
    while frontier:
        nm = frontier.pop()
        for fn in by_name.get(nm, ()):
            if id(fn) in seen:
                continue
            seen.add(id(fn))
            new = fn.refs - reached_names
            reached_names |= fn.refs
            frontier |= new
    dunder = [fn for fn in fns if fn.name.startswith("__") and fn.name.endswith("__")]
    for fn in dunder:
        if id(fn) not in seen:
            seen.add(id(fn))
            new = fn.refs - reached_names
            reached_names |= fn.refs
            frontier = set(new)
            while frontier:
                nm = frontier.pop()
                for g in by_name.get(nm, ()):
                    if id(g) in seen:
                        continue
                    seen.add(id(g))
                    nn = g.refs - reached_names
                    reached_names |= g.refs
                    frontier |= nn
    unreached = [fn for fn in fns if id(fn) not in seen]
    print(f"{loop}: {len(fns)} functions in closure; reachable by NAME from import-time code + everything it names: {len(fns) - len(unreached)}; "
          f"NOT reachable even by name: {len(unreached)} ({100 * len(unreached) / len(fns):.0f}%)")
    c = collections.Counter(fn.file.relative_to(REPO).as_posix() for fn in unreached)
    for k, v in c.most_common(10):
        print(f"      {v:4d}  {k}")
    for fn in fns:
        union_all.add((fn.file, fn.qual))
    for fn in unreached:
        union_unreached.add((loop, fn.file, fn.qual))
    # the claimed-dark symbols
    for want in ("signal_permutation", "ensemble", "run_nested_test", "r_aux_trend", "r_volume_spike",
                 "r_lead_lag", "r_aux_extreme", "walk_forward_score", "probability_of_backtest_overfitting",
                 "re_rule", "opening_split", "family_bar_prior", "estimate", "respawn", "load_aux"):
        hits = [fn for fn in fns if fn.name == want]
        if hits:
            print(f"        {want}: defined in closure {len(hits)}x; name-reachable: {[id(h) in seen for h in hits]}")
print("\ndistinct functions across the three closures:", len(union_all))
per_fn = collections.defaultdict(set)
for loop, f, q in union_unreached:
    per_fn[(f, q)].add(loop)
print("functions not name-reachable in at least one loop that imports them:", len(per_fn))
