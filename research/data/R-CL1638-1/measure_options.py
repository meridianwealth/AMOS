"""R-CL1638-1 step 1: each digest form for a private_id finding, broken alone on our stores (session A2, F280).

Read-only. Never prints, records or hashes-to-output the live value: only counts and timings.
    py -3.14 research/data/R-CL1638-1/measure_options.py LIVE_REPO VAULT OUT_JSON
"""
import hashlib, hmac, json, os, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from adaptive_apex.governance import backup  # noqa: E402

live, vault, out = sys.argv[1], sys.argv[2], sys.argv[3]
rec = {"measured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cores": os.cpu_count()}

# D: plain sha256 over the id's shape (a letter and eight digits), synthetic candidates only.
N = 10 ** 6
t = time.perf_counter()
for i in range(N):
    hashlib.sha256(b"U%08d" % i).digest()
d = time.perf_counter() - t
rec["D_sha256_per_1e6_s"] = round(d, 3)
rec["D_full_space_1core_s"] = round(d * 100, 1)
rec["D_full_space_allcores_s"] = round(d * 100 / os.cpu_count(), 2)

# A: HMAC-SHA256 with a KNOWN key costs the same search (the key, once read, is the only barrier).
key = os.urandom(32)
t = time.perf_counter()
for i in range(N):
    hmac.new(key, b"U%08d" % i, hashlib.sha256).digest()
a = time.perf_counter() - t
rec["A_hmac_per_1e6_s_key_known"] = round(a, 3)
rec["A_full_space_1core_s_key_known"] = round(a * 100, 1)

# B: a slow unkeyed KDF. stdlib scrypt at OWASP-like N=2^14, r=8, p=1 (argon2 import checked below).
M = 200
t = time.perf_counter()
for i in range(M):
    hashlib.scrypt(b"U%08d" % i, salt=b"amos", n=2 ** 14, r=8, p=1, dklen=32)
b = (time.perf_counter() - t) / M
rec["B_scrypt_s_per_hash"] = round(b, 5)
rec["B_full_space_1core_h"] = round(b * 1e8 / 3600, 1)
rec["B_full_space_allcores_h"] = round(b * 1e8 / 3600 / os.cpu_count(), 2)
try:
    import argon2  # noqa: F401
    rec["B_argon2_importable"] = True
except Exception:
    rec["B_argon2_importable"] = False

# C: the location alone. How many DISTINCT private values are armed in the live tree (count only)?
vals = backup.private_values(live)
rec["C_armed_distinct_values_live"] = len(vals)
# On each private_id ACK entry's own immutable line: how many armed values occur there (count only)?
per = []
for e in backup.ACKNOWLEDGED:
    if e.kind not in backup.PRIVATE_KINDS:
        continue
    repo = vault if e.path.startswith("05-build/") else live
    txt = subprocess.run(["git", "-C", repo, "show", f"{e.commit}:{e.path}"], capture_output=True).stdout
    lines = txt.decode("utf-8", "replace").split("\n")
    line = lines[e.line - 1] if e.line and e.line <= len(lines) else ""
    nb = [lines[i] for i in (e.line - 2, e.line) if 0 <= i < len(lines)]
    per.append({"commit": e.commit[:12], "path": e.path, "line": e.line,
                "armed_values_on_line": sum(1 for v in vals if v in line),
                "armed_values_on_neighbours": sum(1 for v in vals for n in nb if v in n)})
rec["C_ack_lines"] = per

# A's carrying cost: where a key would have to be read. Worktrees without a .env cannot compute it.
wts = subprocess.run(["git", "-C", live, "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
paths = [l[9:] for l in wts.splitlines() if l.startswith("worktree ")]
rec["A_worktrees_total"] = len(paths)
rec["A_worktrees_without_env_file"] = sum(1 for p in paths if not os.path.exists(os.path.join(p, ".env")))
rec["A_private_ack_entries_to_rekey_on_rotation"] = sum(1 for e in backup.ACKNOWLEDGED if e.kind in backup.PRIVATE_KINDS)

s = json.dumps(rec, indent=1)
assert not any(v in s for v in vals), "a value reached the record"
from adaptive_apex.runtime.durable_replace import write_text  # noqa: E402
write_text(out, s + "\n")  # the bytes are built first; never open-then-build
print(s)
