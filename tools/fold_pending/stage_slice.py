import re, subprocess, sys, os, tempfile
from pathlib import Path
num, files = sys.argv[1], sys.argv[2:]
mark = f"## Addendum {num} —"
head = subprocess.run(["git", "show", "HEAD:MILESTONE_LEDGER.md"], capture_output=True).stdout.decode("utf-8")
assert head.count(mark) == 0, "that number is already in HEAD: renumber yours"
wt = Path("MILESTONE_LEDGER.md").read_text(encoding="utf-8"); i = wt.index("\n" + mark); rest = wt[i + 1:]
nxt = re.search(r"^## Addendum \d+ —", rest[len(mark):], re.M); mine = rest if not nxt else rest[: len(mark) + nxt.start()]
assert mine.count("## Addendum") == 1
staged = (head if head.endswith("\n") else head + "\n") + mine.rstrip("\n") + "\n"
tmp = Path(tempfile.gettempdir()) / "ledger_staged.md"; tmp.write_text(staged, encoding="utf-8", newline="\n")
sha = subprocess.run(["git", "hash-object", "-w", str(tmp)], capture_output=True, text=True).stdout.strip()
subprocess.run(["git", "update-index", "--cacheinfo", f"100644,{sha},MILESTONE_LEDGER.md"], check=True)
subprocess.run(["git", "add", *files], check=True)
print(subprocess.run(["git", "diff", "--cached", "--numstat", "MILESTONE_LEDGER.md"], capture_output=True, text=True).stdout)
