"""Read-only: for every module under adaptive_apex/health, who imports it
outside tests/, and is it in the import closure of a live entry point?"""
import ast
import os
import sys

ROOT = os.getcwd()
PKG = "adaptive_apex"
ENTRY = [
    "scripts/run_health_checker.py",
    "scripts/run_full_assurance.py",
    "scripts/run_health_watcher.py",
]


def py_files(top):
    for d, dirs, files in os.walk(os.path.join(ROOT, top)):
        dirs[:] = [x for x in dirs if x not in ("__pycache__", "legend", ".git")]
        for f in files:
            if f.endswith(".py"):
                yield os.path.relpath(os.path.join(d, f), ROOT).replace("\\", "/")


def mod_name(path):
    p = path[:-3]
    if p.endswith("/__init__"):
        p = p[: -len("/__init__")]
    return p.replace("/", ".")


def imports_of(path):
    """Return set of (module, name-or-None) imported anywhere in the file,
    including inside functions (lazy imports are the norm here)."""
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
    except Exception as exc:  # noqa: BLE001
        return set(), str(exc)
    me = mod_name(path)
    pkg_parts = me.split(".")
    if not path.endswith("__init__.py"):
        pkg_parts = pkg_parts[:-1]
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out.add((a.name, None))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg_parts[: len(pkg_parts) - (node.level - 1)]
                m = ".".join(base + ([node.module] if node.module else []))
            else:
                m = node.module or ""
            for a in node.names:
                out.add((m, a.name))
    return out, None


files = list(py_files("adaptive_apex")) + list(py_files("scripts")) + list(py_files("tools"))
known = {mod_name(f): f for f in files}
graph = {}
names = {}
for f in files:
    imps, err = imports_of(f)
    targets = set()
    for m, n in imps:
        if n and f"{m}.{n}" in known:
            targets.add(f"{m}.{n}")
        if m in known:
            targets.add(m)
            names.setdefault((f, m), set()).add(n)
        # scripts import siblings by bare name (run_kill_drill etc.)
        if f.startswith("scripts/") and f"scripts.{m}" in known:
            targets.add(f"scripts.{m}")
    graph[mod_name(f)] = targets

health = sorted(m for m in known if m.startswith("adaptive_apex.health.") and not m.endswith("__init__"))


def closure(start):
    seen, stack = set(), [start]
    while stack:
        m = stack.pop()
        if m in seen:
            continue
        seen.add(m)
        stack.extend(graph.get(m, ()))
    return seen


entry_closures = {e: closure(mod_name(e)) for e in ENTRY}
all_live = set().union(*entry_closures.values())

importers = {m: sorted(k for k, v in graph.items() if m in v) for m in health}

print("MODULE | in nightly | in one-touch | in watcher | non-test importers outside health pkg | importers inside health pkg")
for m in health:
    imp = importers[m]
    outside = [i for i in imp if not i.startswith("adaptive_apex.health")]
    inside = [i.replace("adaptive_apex.health.", "") for i in imp if i.startswith("adaptive_apex.health")]
    flags = ["Y" if m in entry_closures[e] else "-" for e in ENTRY]
    print(f"{m.replace('adaptive_apex.health.', ''):28s} {flags[0]} {flags[1]} {flags[2]} | {', '.join(outside) or 'NONE'} | {', '.join(inside) or 'NONE'}")

print()
print("NOT IMPORTED BY ANY NON-TEST FILE AT ALL:")
for m in health:
    if not importers[m]:
        print("  ", m)
print()
print("IMPORTED, BUT NOT IN ANY OF THE THREE ENTRY CLOSURES:")
for m in health:
    if importers[m] and m not in all_live:
        print("  ", m, "<-", importers[m])
