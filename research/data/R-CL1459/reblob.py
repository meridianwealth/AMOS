"""Rebuild the HEAD-plus-mine blob for a declaration batch whose working-copy write already happened
(F345 / CL-1459, session A13): reads vault HEAD's register, applies tools/residual_backlog's own declare_text
with the batch, writes the blob and prints the HEAD it was built on. Usage: reblob.py BATCH.tsv BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
sys.path.insert(0, "tools")
import residual_backlog as RB
from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"
head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True, env=GE.scrubbed()).stdout.strip()
ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True, env=GE.scrubbed()).stdout.decode("utf-8")
decls = RB.read_batch(sys.argv[1])
out = RB.declare_text(ht, decls, on="2026-12-23", by="A13")
write_bytes(Path(sys.argv[2]), out.encode("utf-8"))
print(head)
