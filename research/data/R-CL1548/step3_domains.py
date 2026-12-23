"""R-CL1548 step 3: where defects land. Counts the bracketed domain tag of every CL row in the vault
register (05-build/open-items.md, read at the vault's HEAD, read-only). Grounds a domain list in the
estate's own defects rather than a fixed five."""
import re, subprocess, json, collections, hashlib, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.governance.git_env import scrubbed
txt = subprocess.run(["git", "-C", str(vault_root()), "show", "HEAD:05-build/open-items.md"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace", env=scrubbed()).stdout
ROW = re.compile(r"^\| \*\*(CL-\d+)\*\* \| \*\*\[([^\]]+)\]\*\*")
tags = collections.Counter()
n = 0
for line in txt.splitlines():
    m = ROW.match(line)
    if m:
        n += 1
        for t in re.split(r"\s*/\s*", m.group(2)):
            tags[t.strip().upper()] += 1
print(json.dumps({"register_sha256_prefix": hashlib.sha256(txt.encode()).hexdigest()[:12], "rows": n,
                  "tags": tags.most_common(25)}, indent=1))
