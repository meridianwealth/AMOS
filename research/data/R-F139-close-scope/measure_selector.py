import sys, collections
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from adaptive_apex.governance import test_select as TS
from adaptive_apex.governance.test_index_cache import Cache
idx = TS.Index(root, scanned=TS.scan(root, cache=Cache(root, use_default=False)))
print("version", TS.VERSION, "tests", len(idx.tests), "harness", len(idx.harness))
print("boot", sorted(getattr(idx, "boot", set())))
for f in ["adaptive_apex/token_owner.py", "adaptive_apex/__init__.py", "tools/hooks/prompt_pointers.py", "tools/hooks/session_start.py"]:
    s = TS.select([f], index=idx)
    print(f, len(s["tests"]), "whole", s["whole_suite"], "unreached", s["unreached"],
          "has691", "tests/test_cl691_session_routing.py" in s["tests"])
# deep stems: below-root .py files whose stem a bare import could name
deep = collections.defaultdict(list)
for r in ("tools", "scripts", "tests"):
    for p in (root / r).glob("*/**/*.py"):
        if p.name != "__init__.py" and not p.name.startswith("test_"):
            deep[p.stem].append(p.relative_to(root).as_posix())
top = TS._names(root, "tools") | TS._names(root, "scripts")
print("deep files", sum(len(v) for v in deep.values()), "stems", len(deep), "dup stems", {k: v for k, v in deep.items() if len(v) > 1}, "clash with top", sorted(set(deep) & top))
import sys as _s
std = set(_s.stdlib_module_names)
print("clash with stdlib", sorted(set(deep) & std))
