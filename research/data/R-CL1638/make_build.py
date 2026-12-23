"""F280 / CL-1638: build the backup.py and gate-script edits as bytes from HEAD (not applied until the
05:30Z push is confirmed and Hussain gives the word). Writes <name>.new beside this file; diff with git diff --no-index."""
import pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).parent
def head(rel): return subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
def sub(t, old, new, n=1):
    c = t.count(old)
    if c != n: sys.exit(f"expected {n} of {old[:60]!r}, found {c}")
    return t.replace(old, new)
b = head("adaptive_apex/governance/backup.py")
b = sub(b, '''    `.env` path). The value is carried only as its sha256: it is never printed or recorded."""''',
'''    `.env` path). The value is carried only as its sha256: it is never printed or recorded.
    F280 / CL-1638: a `private_id` / `private_id_message` hit carries NO digest (`value_sha256` is ""): the value
    is a letter and eight digits, whose sha256 (or any 48-bit prefix) is reversed by search in about a minute on
    one core (research/R-CL1638-private-id-digest.md section 2). The location is exact without it: a commit's
    line is immutable, so (commit, path, line, kind) already names one text."""''')
b = sub(b, '''#: tests/test_cl727_g4_acknowledged.py. Add an entry only with its own dated ruling.''',
'''#: tests/test_cl727_g4_acknowledged.py. Add an entry only with its own dated ruling.
#: F280 / CL-1638: a private-value entry carries "" in `value_sha256` (see `Hit`); `validate_acknowledged` refuses one
#: that carries a digest. The three R-CL1629-1 entries below acknowledge what they did; only that field changed.''')
# the three R-CL1629-1 entries' digest field, found by position, never spelled here (CL-1638)
b, n = re.subn(r'(Acknowledged\("[0-9a-f]{40}", "[^"]+", \d+, "private_id",\n\s+)"[0-9a-f]{64}"', r'\1""', b)
if n != 3: sys.exit(f"expected 3 private_id entries, found {n}")
b = sub(b, '''        if not _HEX64.fullmatch(a.value_sha256 or ""):
            raise BackupMisuse(f"acknowledged entry for {a.path}: value_sha256 must be a sha256 hex digest")''',
'''        if a.kind in PRIVATE_KINDS:
            # F280 / CL-1638: a private value's digest is the value (10^8 candidates); none is carried or accepted.
            if a.value_sha256 != "":
                raise BackupMisuse(f"acknowledged entry for {a.path}: a {a.kind} entry carries no digest "
                                   f"(value_sha256 must be \\"\\"; a sha256 of the account id is reversible, CL-1638)")
        elif not _HEX64.fullmatch(a.value_sha256 or ""):
            raise BackupMisuse(f"acknowledged entry for {a.path}: value_sha256 must be a sha256 hex digest")''')
b = sub(b, '''    F280 / CL-1129: an added line carrying one of `private` is a `private_id` hit, its value as sha256."""''',
'''    F280 / CL-1129: an added line carrying one of `private` is a `private_id` hit; CL-1638: with no digest."""''')
b = sub(b, '''                hits.append(Hit(commit, path, ln, PRIVATE_ID_KIND, hashlib.sha256(v.encode("utf-8")).hexdigest()))''',
'''                hits.append(Hit(commit, path, ln, PRIVATE_ID_KIND, ""))''')
b = sub(b, '''                hits.append(Hit(commit.strip(), None, None, PRIVATE_ID_MESSAGE_KIND,
                                hashlib.sha256(v.encode("utf-8")).hexdigest()))''',
'''                hits.append(Hit(commit.strip(), None, None, PRIVATE_ID_MESSAGE_KIND, ""))''')
b = sub(b, '''PRIVATE_ID_MESSAGE_KIND = "private_id_message"
''', '''PRIVATE_ID_MESSAGE_KIND = "private_id_message"
PRIVATE_KINDS = (PRIVATE_ID_KIND, PRIVATE_ID_MESSAGE_KIND)
''')
b = sub(b, '''    the live value is HELD: `repo`'s working `config/system.yaml` at `ibkr.account_id`, and the
    `IBKR_ACCOUNT_ID` variable of `env` (default the process environment). Held in memory only; every caller
    prints, records and compares their sha256 or their count, never the value.''',
'''    the live value is HELD: `repo`'s working `config/system.yaml` at `ibkr.account_id`, and the
    `IBKR_ACCOUNT_ID` variable of `env` (default the process environment). Held in memory only; every caller
    prints, records and compares their count, never the value, and never their sha256 (CL-1638: a sha256 of
    the id is the id, reversed by search).''')
(OUT / "backup.py.new").write_bytes(b.encode("utf-8"))
print("built backup.py.new")

# ---- the two gate scripts (CL-1638: no digest prefix of the live value in a record; hits carry "")
m = head("scripts/mc_cl1129_private_id_guard.py")
m = sub(m, 'out["wrong_hash"] += any(h.value_sha256 != _sha(v) for h in hits)',
           'out["wrong_hash"] += any(h.value_sha256 != "" for h in hits)   # CL-1638: a private_id hit carries no digest')
m = sub(m, '"value_sha256_prefix": _sha(v)[:12],\n', '\n')
(OUT / "mc_cl1129_private_id_guard.py.new").write_bytes(m.encode("utf-8"))
r = head("scripts/mc_r_cl1629_1_ack.py")
r = sub(r, '''        if not re.fullmatch(r"[0-9a-f]{64}", a.value_sha256 or ""):
            raise B.BackupMisuse("value_sha256 must be a sha256")''',
'''        if a.value_sha256 != "" if a.kind == "private_id" else not re.fullmatch(r"[0-9a-f]{64}", a.value_sha256 or ""):
            raise B.BackupMisuse("value_sha256 must be a sha256 (\\"\\" for a private_id entry, CL-1638)")''')
r = sub(r, '    sha = {hashlib.sha256(v.encode("utf-8")).hexdigest() for v in private}\n',
           '    sha = {""} if private else set()   # CL-1638: a private_id hit and its entry carry no digest\n')
r = sub(r, '    value_sha = next(iter(sha)) if len(sha) == 1 else None\n    entries = [_entry(c, p, ln, value_sha or WRONG_SHA)',
           '    value_sha = next(iter(sha)) if len(sha) == 1 else None\n    entries = [_entry(c, p, ln, WRONG_SHA if value_sha is None else value_sha)')
r = sub(r, ',\n                         "sha256_prefix": h.value_sha256[:16]}', '}')
(OUT / "mc_r_cl1629_1_ack.py.new").write_bytes(r.encode("utf-8"))
print("built the two gate scripts")

# ---- tests/test_cl1129_private_id_guard.py: the two tests that pinned the digest (edited by function identity)
t = head("tests/test_cl1129_private_id_guard.py")
t = sub(t, '''    """RED before the build: G4 had no rule that knew the account id, so this added line passed."""
    hits = B.scan_patch_hits(_patch(added=[f'  account_id: "{SYN}"']), private=(SYN,))
    assert [(h.kind, h.path, h.line, h.value_sha256) for h in hits] == \\
        [("private_id", "notes/n.md", 1, _sha(SYN))]''',
'''    """RED before the build: G4 had no rule that knew the account id, so this added line passed.
    F280 / CL-1638: the hit carries no digest ("") where it carried sha256(value), which is reversible."""
    hits = B.scan_patch_hits(_patch(added=[f'  account_id: "{SYN}"']), private=(SYN,))
    assert [(h.kind, h.path, h.line, h.value_sha256) for h in hits] == \\
        [("private_id", "notes/n.md", 1, "")]''')
t = sub(t, '''    assert [(h.commit, h.kind, h.value_sha256) for h in hits] == [("b" * 40, "private_id_message", _sha(SYN))]''',
'''    # F280 / CL-1638: no digest of the value ("" where sha256(value) stood; reversible at 10^8 candidates)
    assert [(h.commit, h.kind, h.value_sha256) for h in hits] == [("b" * 40, "private_id_message", "")]''')
(OUT / "test_cl1129_private_id_guard.py.new").write_bytes(t.encode("utf-8"))
print("built the test_cl1129 edits")
