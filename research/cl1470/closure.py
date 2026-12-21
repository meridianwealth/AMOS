"""CL-1470: the repository files the cl409 gate imports (its module closure), one per line."""
import importlib.util
import os
import sys

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, root)
spec = importlib.util.spec_from_file_location("g", os.path.join(root, "scripts", "mc_cl409_g4_intraday.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
for k, v in sorted(sys.modules.items()):
    f = getattr(v, "__file__", None)
    if f and os.path.abspath(f).startswith(root):
        print(os.path.relpath(f, root).replace(os.sep, "/"))
