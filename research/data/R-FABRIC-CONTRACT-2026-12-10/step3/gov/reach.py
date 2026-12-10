import sys, pathlib
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A6")
from adaptive_apex.governance.store_write_census import loop_reach, write_sites, loop_scripts
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\wt-A6")
print("LOOPS fabric:", {k:v for k,v in loop_scripts(REPO).items() if 'fabric' in k or 'prospect' in v})
files, launched = loop_reach("scripts/loop_fabric.py", REPO)
print("n files", len(files)); print("launched", launched)
print("\n".join(sorted(files)))  # the run of record redirected this to reach_files.txt
for f in sorted(files):
    for s in write_sites((REPO/f).read_text(encoding="utf-8", errors="replace"), f):
        print("SITE", s.file, s.line, s.fn, s.kind, s.shape, "|", s.text)
