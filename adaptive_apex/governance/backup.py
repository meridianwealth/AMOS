r"""THE NIGHTLY BACKUP — F104 / CL-368 (ruled as build order 1 of the live/working
split, ledger addendum 859, backup FIRST). Research note
`research/R-CL368-nightly-backup.md`; proposal and break-test
`research/SPLIT-backup-and-account.md` §1 (session prod-18).

THE GAP, NAMED (R3). Nothing copies the estate off its one disk. The repository's
trunk and the vault reach GitLab only when a person remembers to push (four pushes
in thirty days; the vault none in fifty-two), the evidence branch and every live
store under `data/` exist on C: only, and nothing records whether a copy exists,
so a dead disk would be discovered by the loss. What the system does today in the
gap's absence: nothing — no task, no record, no alarm.

WHAT THIS MODULE DOES. Five acts, each a pure function of its inputs (the clock
is read once, by `scripts/run_backup.py`):
  `guard`         the pre-push checks. G1 the destination is declared (ref,
                  remote name AND remote URL; never a delete, never a force);
                  G2 fast-forward only; G3 `git fsck --connectivity-only`;
                  G4 no secret pattern ADDED in the outgoing range, run whatever
                  G2 says; G5 poisoning: (a) the range deletes more than
                  `DELETE_FRACTION` of the remote head's files, (b) ONE commit in
                  the range deletes more than that of its parent's, (c) a commit
                  in the range carries an author or committer identity the
                  remote's own history has never carried, (d) the repository's
                  config carries `core.worktree`.
  `push`          one `git push` of one declared ref, never `--force`, then the
                  remote head re-read by `ls-remote` and compared.
  `copy_estate`   a dated copy on a second volume: a self-contained bundle of
                  every ref of each repository (the evidence branch included),
                  the live stores under `data/` but the refetchable vendor
                  cache (CL-1429: its vintage record IS copied), each
                  repository's uncommitted working files, and a manifest of
                  sha256 digests — written under a `.partial` name, re-hashed
                  from the destination, and only then renamed into place.
  `restore_drill` the copy restored into a scratch directory: each bundle
                  cloned and every recorded head and tree compared, every store
                  re-hashed against the manifest.
  `store_restore_drill` (CL-974, quarterly as ruled) every copied live store
                  restored into a scratch tree and diffed against the LIVE
                  tree: row count, last-row hash and byte prefix for `.jsonl`,
                  sha256 or a write after the copy began for the rest.
  `remote_drill`  (CL-749) the off-site remote restored: the declared ref
                  cloned BACK from the declared URL, the acknowledged head
                  found and reachable in it, every object re-hashed by fsck.
  `prune`         grandfather-father-son retention; never the newest verified
                  copy, never a directory this module did not write.
  `reading`       the record's verdict for the watcher: OK, NEVER_RUN, STALE,
                  REFUSED, FAILED, REMOTE_MISMATCH, REMOTE_DRILL_FAILED,
                  DRILL_FAILED, DRILL_OVERDUE, REMOTE_DRILL_OVERDUE,
                  STORE_DRILL_FAILED, STORE_DRILL_OVERDUE.

WHAT IT DOES THAT THE ROW'S CHECK DOES NOT REQUIRE (R3). (1) G5(b) and G5(c):
the 2026-10-22 poisoning (fb81af0, author `t <t@t>`) was REPAIRED inside the same
range (dd25f05), so a net-tree rule passes it — and the manual push of that day
published it, permanently, behind GitLab's own non-fast-forward rule. Measured on
this repository's 1,316 commits: G5(b) fires on fb81af0 and on one founding
restructure (2026-07-23); G5(c) on the two commits made under the poisoned
identity and on none of the 1,315 others. (2) The D: copy carries FULL history
bundles, so it restores without GitLab; prod-18's proposal copied the stores and
relied on the remote for history. (3) Uncommitted working files are copied, the
loss prod-18 measured as 60 + 87 files a git-only restore cannot recover.
(4) Every copy is restored, not only written, every night it runs (GitLab's
2017 postmortem: backups that had silently failed for want of anyone testing a
restore).

WHAT IT DOES NOT DO, stated. It pushes nothing and copies nothing by itself:
`scripts/run_backup.py` is the act, and the scheduled task that runs it is
registered by Hussain (859: "the build delivers the script and the task, and he
authorises and registers them"). The evidence branch is NEVER pushed — it holds
strings shaped like IBKR account numbers (prod-18 §1.2) — it goes to the copy
only. The stores never leave the machine: a D: copy shares the machine, so it
does not survive theft, fire or a controller failure. `.env` and `secrets/` are
never copied anywhere. The secret rule is narrow by design (measured: one hit in
68 nightly ranges, the real leak of 2026-07-28); recall against a novel secret
format is not measured.
"""
from __future__ import annotations

import hashlib
import json
import os
import collections
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from adaptive_apex.governance import git_env
from adaptive_apex.governance.scratch import remove_tree


def _not_cleared(path: str) -> Optional[str]:
    """F104 / CL-1038: remove `path` the estate's one way (`scratch.remove_tree`: clear the read-only bit
    git puts on its object files and retry, the recipe in Python's `shutil` documentation). None when it is
    gone; otherwise the problem line a caller puts in its VERDICT. `shutil.rmtree` raised PermissionError on
    Windows at every clear of an earlier clone (research/R-CL1038-readonly-clear.md), and with
    `ignore_errors=True` left the folder while its caller reported it cleared."""
    left = remove_tree(path)
    if not left:
        return None
    return f"{path} could not be cleared ({len(left)} path(s) left, first {left[0]})"

# ------------------------------------------------------------------ provenance
#: G5(a)/(b). CHOSEN A PRIORI by prod-18 (§1.4) and then MEASURED here: across
#: 68 nightly ranges of this repository the largest net deletion was 2.8% bar one
#: founding restructure (64 of 193 files, 2026-07-23); across 1,316 commits the
#: largest single-commit deletion was 33.2% (that restructure), then fb81af0 at
#: 26.0%, then its repair at 12.3%, then 2.8%. The vault's largest night is 1.7%.
#: 20% therefore refuses the poisoning and one legitimate night in the life of
#: the repository; a refused night waits for a person, it is never forced.
DELETE_FRACTION = 0.20
#: Retention. RULED: "keeping 7" (option A, ledger addendum 863). The weekly and
#: monthly tiers are 0 here; grandfather-father-son (7, 4, 6) is PROPOSED as
#: R-CL368-1 with the retention Monte Carlo in `scripts/mc_cl368_nightly_backup.py`
#: (the estate's own detection lags 0, 3, 5, 10 and 42 days, n = 5), and is
#: one argument away (`scripts/run_backup.py --keep-weekly 4 --keep-monthly 6`).
KEEP_DAILY, KEEP_WEEKLY, KEEP_MONTHLY = 7, 0, 0
#: Free space kept back on the destination beyond the estimated copy, a priori.
RESERVE_BYTES = 5 * 1024 ** 3
#: A working-copy file above this size is named and not copied, a priori: the
#: largest modified tracked file measured 2026-10-23 is far below it.
WORKING_FILE_CAP = 200 * 1024 ** 2

STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARTIAL = ".partial"
MANIFEST = "MANIFEST.json"
#: F104 / CL-1073: the record's path, the three verdict constants and `reading` live in the writer-free
#: `backup_verdict`, so a standing loop (the alerts rules) can read the verdict without importing this
#: module's copy, push and prune writers. Re-exported here: every caller of `backup.X` is unchanged.
from adaptive_apex.governance.backup_verdict import (  # noqa: E402,F401
    DRILL_EVERY_DAYS, RECORD_REL, STALE_HOURS, STORE_DRILL_EVERY_DAYS, reading)

#: never copied, never pushed: a `.env` file in any directory (an `.example`,
#: `.sample` or `.template` is a template, not a secret) and a `secrets/` dir.
ENV_NAME = re.compile(r"(^|[\\/])\.env($|\.(?!example$|sample$|template$)[^\\/]*$)")
SECRET_DIR = re.compile(r"(^|[\\/])secrets([\\/]|$)")
#: data/ subtrees whose REFETCHABLE files are not copied: the vendor series cache
#: (the series CSVs and Binance OHLCV logs, about 6.8 GB measured 2026-12-21).
#: F104 / CL-1429: NOT the whole subtree any more; `cache_kept` names what inside
#: it is copied, because the vendor serves only today's bytes.
SKIP_DATA_DIRS = ("data/cache",)


def cache_kept(rel: str) -> bool:
    """F104 / CL-1429: whether a file under `SKIP_DATA_DIRS` is copied anyway,
    because it cannot be fetched again. Two rules, either suffices:

    (1) it lies under a folder called `vintages` at any depth: the append-only
        vintage ledgers (one row per vendor publication seen: digest, previous
        digest, restatement, kept path) and their `kept/` copies of superseded
        vendor bytes. `kept/*.csv` is U-UNCLASSIFIED in the class table, so a
        class rule alone would lose exactly the bytes nothing can re-fetch;
        and a vendor adapter that opens its own `vintages/` tomorrow (as
        `binance_ohlcv/vintages/` did) is copied with no edit here.
    (2) the live-store class table (`live_stores.classify`) gives it any class
        but U: a classed file under the cache is a store somebody recorded
        (E-class fetch logs, a W-class hand file), not vendor cache.

    Everything else under the cache (the series CSVs, the Binance OHLCV logs,
    their provenance sidecars) is refetchable and stays out, as before.
    Measured on the live tree 2026-12-21: about 590 MB kept of about 7.4 GB
    (research/R-CL1429-backup-cache-evidence.md)."""
    r = rel.replace("\\", "/")
    parts = r.split("/")
    if "vintages" in parts[:-1]:
        return True
    from adaptive_apex.governance import live_stores as _LS
    return _LS.classify(r) != _LS.U


def _in_skip_dir(r: str) -> bool:
    return any(r == d or r.startswith(d + "/") for d in SKIP_DATA_DIRS)

#: G4. Ported from prod-18's `bt/secret_scan.py`; values are never printed.
SECRET_RULES = {
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "telegram_token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "assignment": re.compile(r"\b[A-Z][A-Z0-9_]*(?:API_KEY|_KEY|TOKEN|SECRET|PASSWORD|PASSPHRASE)"
                             r"\s*[=:]\s*['\"]?([A-Za-z0-9+/=_\-]{20,})"),
}
PLACEHOLDER = re.compile(r"(?i)(x{6,}|your|example|dummy|placeholder|changeme|test|fake|redacted|<|\$\{)")


@dataclass(frozen=True)
class Target:
    """One repository the nightly pushes: a declared ref to a declared URL."""
    name: str
    path: str
    remote: str
    url: str
    ref: str


@dataclass
class Finding:
    code: str
    why: str


@dataclass
class GuardResult:
    target: str
    local_head: Optional[str]
    remote_head: Optional[str]
    findings: List[Finding] = field(default_factory=list)
    outgoing: int = 0

    @property
    def ok(self) -> bool:
        return not self.findings

    #: CL-727: the G4 hits skipped by `ACKNOWLEDGED`, as {commit, path, line, kind}; never a value or hash.
    acknowledged: List[dict] = field(default_factory=list)
    #: F280 / CL-1129: how many private values armed G4's `private_id` rule for this guard (0 = the rule guarded
    #: nothing this night, which the record shows rather than hides). A count only, never a value.
    private_ids_armed: int = 0

    @property
    def secret(self) -> bool:
        return any(f.code == "G4" for f in self.findings)


# ------------------------------------------------------------------ git
def _env(ssh_command: Optional[str] = None) -> Dict[str, str]:
    """git_env's scrub (CL-358), no prompt, and the ssh command named here
    rather than inherited: the scrub removes any GIT_SSH_COMMAND."""
    return git_env.scrubbed(GIT_TERMINAL_PROMPT="0",
                            GIT_SSH_COMMAND=ssh_command or "ssh -o BatchMode=yes")


def _git(repo: str, *args: str, ssh: Optional[str] = None, timeout: float = 600.0
         ) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=_env(ssh), timeout=timeout)


def ssh_command(key_path: Optional[str]) -> str:
    """BatchMode always: a scheduled run must fail, never wait on a prompt. A
    named key (the recommended deploy key) is used alone."""
    if not key_path:
        return "ssh -o BatchMode=yes"
    return f'ssh -i "{key_path}" -o IdentitiesOnly=yes -o BatchMode=yes'


def remote_head(repo: str, remote: str, ref: str, *, ssh: Optional[str] = None
                ) -> Tuple[Optional[str], Optional[str]]:
    """(sha or None, error or None) from `git ls-remote` — the remote itself,
    never the `origin/*` cache, which goes stale (the "597 ahead" that was 20)."""
    r = _git(repo, "ls-remote", remote, ref, ssh=ssh, timeout=120)
    if r.returncode != 0:
        return None, (r.stderr.strip() or f"ls-remote exit {r.returncode}")[-300:]
    for line in r.stdout.splitlines():
        sha, _, name = line.partition("\t")
        if name.strip() == ref:
            return sha.strip(), None
    return None, None


def push_argv(target: Target) -> List[str]:
    """The ONLY push this module makes: one ref onto itself, no `+`, no delete."""
    return ["push", "--porcelain", target.remote, f"{target.ref}:{target.ref}"]


# ------------------------------------------------------------------ G1..G5
def _refspec_findings(target: Target, repo: str, allowed: Sequence[Target]) -> List[Finding]:
    out = []
    declared = {(t.name, t.remote, t.url, t.ref) for t in allowed}
    if (target.name, target.remote, target.url, target.ref) not in declared:
        out.append(Finding("G1", f"{target.name}: {target.ref} to {target.url} is not a declared destination"))
    if not target.ref.startswith("refs/heads/") or target.ref.startswith("+") or ":" in target.ref:
        out.append(Finding("G1", f"{target.ref!r} is not a plain branch ref"))
    argv = push_argv(target)
    if any(a in ("--force", "-f", "--delete", "-d", "--mirror", "--all", "--tags", "--prune")
           or a.startswith("--force") or a.startswith("+") for a in argv):
        out.append(Finding("G1", f"push argv {argv} is not a plain fast-forward"))
    url = _git(repo, "remote", "get-url", "--push", target.remote).stdout.strip()
    if url != target.url:
        out.append(Finding("G1", f"remote {target.remote!r} pushes to {url!r}, not the declared {target.url!r}"))
    return out


def scan_added_lines(text: str, private: Sequence[str] = ()) -> List[Tuple[str, Optional[str]]]:
    """(kind, path) for each ADDED line of a patch that matches a secret rule,
    and each `.env` path a patch adds. Never the value. F280 / CL-1129: an added line carrying
    one of `private` (see `private_values`) is a `private_id` hit."""
    hits, path = [], None
    for line in text.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if path and ENV_NAME.search(path):
                hits.append(("env_file", path))
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        for kind, rx in SECRET_RULES.items():
            m = rx.search(line)
            if not m:
                continue
            val = m.group(1) if m.groups() else m.group(0)
            if kind == "assignment" and PLACEHOLDER.search(val):
                continue
            hits.append((kind, path))
        hits.extend((PRIVATE_ID_KIND, path) for v in private if v and v in line)
    return hits


# ------------------------------------------------------------------ G4 acknowledged findings (CL-727)
class BackupMisuse(Exception):
    """A declaration that would let G4 skip a finding without its ruling."""


class Hit(NamedTuple):
    """One G4 match, located exactly. `line` is the line in the commit's new file (None for an added
    `.env` path). The value is carried only as its sha256: it is never printed or recorded.
    F280 / CL-1638: a `private_id` / `private_id_message` hit carries NO digest (`value_sha256` is ""): the value
    is a letter and eight digits, whose sha256 (or any 48-bit prefix) is reversed by search in about a minute on
    one core (research/R-CL1638-private-id-digest.md section 2). The location is exact without it: a commit's
    line is immutable, so (commit, path, line, kind) already names one text."""
    commit: str
    path: Optional[str]
    line: Optional[int]
    kind: str
    value_sha256: str


class Acknowledged(NamedTuple):
    """A REVIEWED G4 finding that no longer refuses, ruled CL-727 (Hussain, "1", ledger note e0247061).
    It matches only the exact (commit, path, line, kind, value sha256): the same text in another commit,
    on another line or under another rule is a new finding and still refuses."""
    commit: str
    path: Optional[str]
    line: Optional[int]
    kind: str
    value_sha256: str
    ruled: str
    ruling: str
    reason: str


#: THE LIST. Each entry is the one hit its commit adds, pinned against history by
#: tests/test_cl727_g4_acknowledged.py. Add an entry only with its own dated ruling.
#: F280 / CL-1638: a private-value entry carries "" in `value_sha256` (see `Hit`); `validate_acknowledged` refuses one
#: that carries a digest. The three R-CL1629-1 entries below acknowledge what they did; only that field changed.
ACKNOWLEDGED: Tuple[Acknowledged, ...] = (
    Acknowledged("76dbb59a39d4be4378a3e9aa3d9e72ddec3e9a29", "tests/test_backup.py", 127, "assignment",
                 "5f442e8db78e3e0b40cb154ab562dbe92115021596507dbbc8d17fec388921e4",
                 "2026-11-16", "CL-727, Hussain '1', ledger note e0247061",
                 "G4's own test plant: a fake value inside a synthetic patch string in "
                 "test_a_placeholder_value_is_not_a_secret_and_a_long_literal_is; respelled forward"),
    Acknowledged("84fdda0e9e1d6421e56052977b294a02761862e1", "adaptive_apex/governance/role_adapters.py", 34, "assignment",
                 "8a95994d858c0bc8d474119cd909f229761cee996bbb22467aadd53561bc39d2", "2026-11-16", "CL-727, Hussain '1', ledger note e0247061",
                 "STAMP_KEY, the generated-file marker label the renderer writes and checks; "
                 "not a credential; respelled forward with the same runtime value"),
    Acknowledged("e16543a64f7118c3cb8b1239b4f7d93fc0705b1e", "05-build/open-items.md", 702, "private_id",
                 "",
                 "2026-12-23", "R-CL1629-1, Hussain 'yes for tonights back up', ledger addendum 1980",
                 "vault CL-102 row rewritten in place by a residual batch; the value already stood at the remote head in that row; masked forward in vault b1cab4b5"),
    Acknowledged("04a8a99a8d0592f026da4541f0a209ff235bd1a3", "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 132, "private_id",
                 "",
                 "2026-12-23", "R-CL1629-1, Hussain 'yes for tonights back up', ledger addendum 1980",
                 "CL-1626 kept blob of the vault register, row X03; the value already stood at the remote head; the vault cell masked forward in b1cab4b5"),
    Acknowledged("04a8a99a8d0592f026da4541f0a209ff235bd1a3", "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 702, "private_id",
                 "",
                 "2026-12-23", "R-CL1629-1, Hussain 'yes for tonights back up', ledger addendum 1980",
                 "CL-1626 kept blob of the vault register, row CL-102; the value already stood at the remote head; the vault cell masked forward in b1cab4b5"),
)

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_COMMIT_MARK = "\x01commit "


def validate_acknowledged(entries: Sequence[Acknowledged]) -> None:
    """Refuse an entry that is not exact or carries no dated ruling and reason."""
    for a in entries:
        if not _HEX40.fullmatch(a.commit or ""):
            raise BackupMisuse(f"acknowledged entry for {a.path}: the commit must be a full 40-hex id")
        if a.kind in PRIVATE_KINDS:
            # F280 / CL-1638: a private value's digest is the value (10^8 candidates); none is carried or accepted.
            if a.value_sha256 != "":
                raise BackupMisuse(f"acknowledged entry for {a.path}: a {a.kind} entry carries no digest "
                                   f"(value_sha256 must be \"\"; a sha256 of the account id is reversible, CL-1638)")
        elif not _HEX64.fullmatch(a.value_sha256 or ""):
            raise BackupMisuse(f"acknowledged entry for {a.path}: value_sha256 must be a sha256 hex digest")
        # F280 / CL-1629 (R-CL1629-1, RULED by Hussain 2026-12-23, ledger addendum 1980, "yes for tonights back up";
        # amends O3 of addendum 1863): a `private_id` hit may be acknowledged, EXACTLY, like any other kind.
        # `private_id_message` stays unacknowledgeable (a commit message has no line to pin).
        if a.kind not in SECRET_RULES and a.kind not in ("env_file", PRIVATE_ID_KIND):
            raise BackupMisuse(f"acknowledged entry for {a.path}: unknown kind {a.kind!r}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.ruled or ""):
            raise BackupMisuse(f"acknowledged entry for {a.path}: `ruled` must be a date")
        if not (a.ruling or "").strip() or not (a.reason or "").strip():
            raise BackupMisuse(f"acknowledged entry for {a.path}: the ruling and the reason are required")


def acknowledged_by(hit: Hit, entries: Sequence[Acknowledged]) -> Optional[Acknowledged]:
    for a in entries:
        if (a.commit, a.path, a.line, a.kind, a.value_sha256) == tuple(hit):
            return a
    return None


def scan_patch_hits(text: str, private: Sequence[str] = ()) -> List[Hit]:
    """Every G4 hit in `git log -p -U0 --format=<_COMMIT_MARK>%H` output, located by commit, path and
    new-file line. The same rules and placeholder test as `scan_added_lines`; never the value.
    F280 / CL-1129: an added line carrying one of `private` is a `private_id` hit; CL-1638: with no digest."""
    hits: List[Hit] = []
    commit, path, ln = "", None, 0
    for line in text.splitlines():
        if line.startswith(_COMMIT_MARK):
            commit, path, ln = line[len(_COMMIT_MARK):].strip(), None, 0
            continue
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if path and ENV_NAME.search(path):
                hits.append(Hit(commit, path, None, "env_file", hashlib.sha256(path.encode()).hexdigest()))
            continue
        m = _HUNK.match(line)
        if m:
            ln = int(m.group(1))
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        for kind, rx in SECRET_RULES.items():
            mm = rx.search(line)
            if not mm:
                continue
            val = mm.group(1) if mm.groups() else mm.group(0)
            if kind == "assignment" and PLACEHOLDER.search(val):
                continue
            hits.append(Hit(commit, path, ln, kind, hashlib.sha256(val.encode("utf-8")).hexdigest()))
        for v in private:
            if v and v in line:
                hits.append(Hit(commit, path, ln, PRIVATE_ID_KIND, ""))
        ln += 1
    return hits


# ------------------------------------------------------------------ G4 private values (F280 / CL-1129)
#: The kinds of a private-value hit: on an added patch line, and in a commit message. Not in `SECRET_RULES`:
#: those are SHAPE rules, which CL-727 ruled must not widen; these match one exact value each.
PRIVATE_ID_KIND = "private_id"
PRIVATE_ID_MESSAGE_KIND = "private_id_message"
PRIVATE_KINDS = (PRIVATE_ID_KIND, PRIVATE_ID_MESSAGE_KIND)
#: Where the live IBKR account id is held: the code repository's config key (where `live_factory` read it
#: until R-CL1129-1's O2) and, since O2 (addendum 1863), this variable, in the environment or the live tree's
#: `.env`. All are read, so the rule stays armed across that move.
PRIVATE_ID_CONFIG = ("config/system.yaml", ("ibkr", "account_id"))
PRIVATE_ID_ENV = "IBKR_ACCOUNT_ID"
#: The shortest value that arms the rule. CHOSEN A PRIORI: a substring rule on a value shorter than this would
#: match ordinary text; an IBKR account id is a letter and seven or eight digits (eight or nine characters).
PRIVATE_ID_MIN_LEN = 6


def private_values(repo: str, *, env: Optional[Dict[str, str]] = None,
                   env_file: Optional[str] = None) -> Tuple[str, ...]:
    """F280 / CL-1129 (R-CL1129-1, O3, PROVISIONAL): the private values G4 refuses to publish, read from where
    the live value is HELD: `repo`'s working `config/system.yaml` at `ibkr.account_id`, and the
    `IBKR_ACCOUNT_ID` variable of `env` (default the process environment). Held in memory only; every caller
    prints, records and compares their count, never the value, and never their sha256 (CL-1638: a sha256 of
    the id is the id, reversed by search). A value shorter than
    `PRIVATE_ID_MIN_LEN`, a null, or an unreadable config arms nothing; the count is on `GuardResult` so an
    unarmed night is visible. Never a shape: CL-727 ruled G4 must not widen to shape or entropy tests, and a
    shape would refuse the synthetic fixtures the suite carries (research/R-CL1129-account-id-public-tree.md 1.1).

    F280 / CL-1129 O2 (RULED, addendum 1863): the id now lives in `IBKR_ACCOUNT_ID`, which a scheduled run does
    not carry in its environment, so with `env` None the variable is read as every reader reads it
    (`secret_env`: the process environment, then `repo`'s LIVE tree's `.env`); without that the nightly would
    arm nothing the night O2 landed. An explicit `env` is that mapping alone, plus `env_file` only if named.
    The config key is still read, so a value put back into the tracked config arms the rule too."""
    vals: List[str] = []
    rel, keys = PRIVATE_ID_CONFIG
    try:
        import yaml
        with open(os.path.join(repo, rel), encoding="utf-8") as fh:
            node = yaml.safe_load(fh)
        for k in keys:
            node = node.get(k) if isinstance(node, dict) else None
        if node is not None:
            vals.append(str(node).strip())
    except Exception:                                   # noqa: BLE001 - an unreadable config arms nothing
        pass
    e = (os.environ if env is None else env).get(PRIVATE_ID_ENV)
    if e:
        vals.append(str(e).strip())
    if env is None or env_file is not None:
        try:
            from adaptive_apex import secret_env
            ef = env_file if env_file is not None else secret_env.env_file_path(repo)
            f = secret_env.from_env_file(ef).get(PRIVATE_ID_ENV)
            if f:
                vals.append(str(f).strip())
        except Exception:                               # noqa: BLE001 - an unreadable .env arms nothing
            pass
    out: List[str] = []
    for v in vals:
        if len(v) >= PRIVATE_ID_MIN_LEN and v not in out:
            out.append(v)
    return tuple(out)


def private_landing_reasons(heads: Dict[str, Optional[str]], texts: Dict[str, Optional[str]],
                            message: str = "", private: Sequence[str] = ()) -> List[str]:
    """F280 / CL-1629 (R-CL1629-1, RULED by Hussain 2026-12-23, ledger addendum 1980): the COMMIT-TIME twin of
    G4's `private_id` rule. G4 reads a range at the night's push, after the commit is history, where a later
    mask cannot pass it and only a ruled `Acknowledged` entry can (two such re-additions on 2026-12-23, a vault
    row rewritten in place and a kept blob of that row). This refuses at landing instead: a path whose new text
    carries MORE lines holding a private value than its HEAD text did (a row rewritten in place counts, since
    the rewritten line is a new line), and a commit message carrying one. A line HEAD already carried, kept
    as it was, is never refused, so a record that already holds the value can still be appended to.
    `private` is `private_values` of the CODE repository (the vault has no config or `.env` of its own).
    Reasons name the path and the new line numbers only, never the value or its hash (S11; a hash of a short
    id is reversible by search)."""
    out: List[str] = []
    if not private:
        return out
    for path, new in sorted(texts.items()):
        if new is None:
            continue
        old = heads.get(path) or ""
        have = collections.Counter(l for l in old.splitlines() if any(v in l for v in private))
        added = []
        for i, l in enumerate(new.splitlines(), 1):
            if any(v in l for v in private):
                if have[l] > 0:
                    have[l] -= 1
                else:
                    added.append(i)
        if added:
            out.append(f"{path}: adds the live IBKR account id on line(s) {added[:10]} (value withheld): mask it "
                       f"(the first letter, four stars, the last four digits) before landing; G4 would refuse "
                       f"tonight's push and only a ruled acknowledgement passes it after the fact (CL-1629)")
    if message and any(v in message for v in private):
        out.append("the commit message carries the live IBKR account id (value withheld): mask it (CL-1629)")
    return out


def scan_message_hits(text: str, private: Sequence[str] = ()) -> List[Hit]:
    """F280 / CL-1129: a `private_id_message` hit for each commit whose message, in
    `git log --format=<_COMMIT_MARK>%H%n%B` output, carries one of `private`. A message is published with its
    commit, and a patch-only rule passed one real occurrence (241a36e0). Never the value."""
    hits: List[Hit] = []
    if not private:
        return hits
    for chunk in text.split(_COMMIT_MARK)[1:]:
        commit, _, body = chunk.partition("\n")
        for v in private:
            if v and v in body:
                hits.append(Hit(commit.strip(), None, None, PRIVATE_ID_MESSAGE_KIND, ""))
    return hits


# ------------------------------------------------------------------ G4 registered estate ids (CL-1073)
#: The one table of registered ids G4 may skip: the cluster table, as committed.
CLUSTER_TABLE_REL = "tools/fold_clusters.py"


def registered_ids(repo: str, rev: str) -> FrozenSet[str]:
    """The sha256 hex of every registered cluster key in `rev`'s `tools/fold_clusters.py` that fullmatches
    `cluster_numbers.CLUSTER_KEY` (F104 / CL-1073, R-CL1073-2, PROVISIONAL). Read from the HEAD BEING PUSHED,
    so a skipped value is one that same push publishes, in the clear, as a public identifier: a secret equal to
    it would already be in tracked code. Fails CLOSED: a table that cannot be read, or parsed, is the empty set,
    and nothing is skipped. Never a shape or entropy test: CL-727 ruled that widening out (option 3).
    A `rev` that already names a path (`REV:PATH`) is read as given."""
    from adaptive_apex.governance.cluster_numbers import CLUSTER_KEY, cluster_keys
    spec = rev if ":" in rev else f"{rev}:{CLUSTER_TABLE_REL}"
    try:
        r = _git(repo, "show", spec)
        if r.returncode != 0:
            return frozenset()
        keys = cluster_keys(r.stdout)
    except Exception:                                   # noqa: BLE001 - fail closed
        return frozenset()
    return frozenset(hashlib.sha256(k.encode("utf-8")).hexdigest() for k in keys if CLUSTER_KEY.fullmatch(k))


def registered_by(hit: Hit, ids: FrozenSet[str]) -> bool:
    """True only for an `assignment` hit whose value hash is a registered id (CL-1073). Every other kind
    (a private key, a token shape, an `.env` path) is never skipped by registration."""
    return hit.kind == "assignment" and hit.value_sha256 in ids


def scan_range(repo: str, rng: Sequence[str], private: Sequence[str] = ()) -> List[Hit]:
    """The G4 hits of the outgoing range `rng` (rev-list arguments), one per matching added line; with
    `private` (F280 / CL-1129), also one per commit message in the range carrying a private value."""
    patch = _git(repo, "log", "-p", "--no-color", "--no-textconv", "--no-ext-diff",
                 "--format=" + _COMMIT_MARK + "%H", "-U0", *rng, timeout=1800).stdout
    hits = scan_patch_hits(patch, private)
    if private:
        msgs = _git(repo, "log", "--format=" + _COMMIT_MARK + "%H%n%B", *rng, timeout=1800).stdout
        hits.extend(scan_message_hits(msgs, private))
    return hits


def _identities(repo: str, rev_args: Sequence[str]) -> List[Tuple[str, str]]:
    r = _git(repo, "log", "--format=%H%x09%ae%x09%ce", *rev_args, "--")
    out = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            out.append((parts[0], parts[1].lower()))
            out.append((parts[0], parts[2].lower()))
    return out


def _file_count(repo: str, rev: str) -> int:
    return len([x for x in _git(repo, "ls-tree", "-r", "--name-only", rev).stdout.split("\n") if x])


def _deleted(repo: str, a: str, b: str) -> int:
    return len([x for x in _git(repo, "diff", "--no-renames", "--diff-filter=D", "--name-only",
                                a, b).stdout.split("\n") if x])


def _range_findings(repo: str, rng: Sequence[str], lh: str, rh: Optional[str], delete_fraction: float,
                    extra_identities: Iterable[str],
                    acknowledged: Sequence[Acknowledged] = (),
                    acked_out: Optional[List[dict]] = None,
                    registered: FrozenSet[str] = frozenset(),
                    private: Sequence[str] = ()) -> List[Finding]:
    """G4 and G5(a)-(c) over the outgoing range `rng` (rev-list arguments).
    `rh` is the remote head when this repository knows it, else None.
    CL-727: a G4 hit whose exact (commit, path, line, kind, value sha256) is in `acknowledged` is skipped
    and appended to `acked_out` as {commit, path, line, kind}; every other hit refuses, and the finding
    names its commits.
    CL-1073 (R-CL1073-2, PROVISIONAL): an `assignment` hit whose value hash is in `registered` (see
    `registered_ids`) is skipped too, and appended as {commit, path, line, kind, by: "registered_id"}.
    F280 / CL-1129: `private` arms the `private_id` rule (patch lines and commit messages); its hits are never
    acknowledged or registered away (`registered_by` skips `assignment` hits only)."""
    f: List[Finding] = []
    # G4
    validate_acknowledged(acknowledged)
    new_hits = []
    for h in scan_range(repo, rng, private):
        if acknowledged_by(h, acknowledged) is not None:
            if acked_out is not None:
                acked_out.append({"commit": h.commit, "path": h.path, "line": h.line, "kind": h.kind})
        elif registered_by(h, registered):
            if acked_out is not None:
                acked_out.append({"commit": h.commit, "path": h.path, "line": h.line, "kind": h.kind,
                                  "by": "registered_id"})
        else:
            new_hits.append(h)
    if new_hits:
        kinds = sorted({h.kind for h in new_hits})
        paths = sorted({h.path for h in new_hits if h.path})[:5]
        commits = sorted({h.commit[:10] for h in new_hits})[:5]
        f.append(Finding("G4", f"secret pattern added in the outgoing range: {kinds} in {paths} "
                               f"at commits {commits}"))
    # G5(a) net, (b) per commit
    if rh:
        total = _file_count(repo, rh)
        dele = _deleted(repo, rh, lh)
        if total and dele / total > delete_fraction:
            f.append(Finding("G5", f"the range deletes {dele} of {total} tracked files"))
    for line in _git(repo, "rev-list", "--no-merges", "--parents", *rng).stdout.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        c, p = parts[0], parts[1]
        dele = _deleted(repo, p, c)
        if dele:
            total = _file_count(repo, p)
            if total and dele / total > delete_fraction:
                f.append(Finding("G5", f"commit {c[:10]} deletes {dele} of its parent's {total} files"))
    # G5(c) identities the remote's history has never carried
    if rh:
        known = {e for _, e in _identities(repo, [rh])} | {e.lower() for e in extra_identities}
        strangers = sorted({(c[:10], e) for c, e in _identities(repo, rng) if e not in known})
        if strangers:
            f.append(Finding("G5", f"identities never seen on the remote: {sorted({e for _, e in strangers})} "
                                   f"in {len({c for c, _ in strangers})} commit(s)"))
    return f


def guard_range(repo: str, old: str, new: str, *, delete_fraction: float = DELETE_FRACTION,
                extra_identities: Iterable[str] = (),
                acknowledged: Sequence[Acknowledged] = ACKNOWLEDGED,
                private: Sequence[str] = ()) -> List[Finding]:
    """The content rules alone (G4, G5(a)-(c)) for the range `old..new`, as if
    `old` were the remote head: what the replay over real history asks.
    F280 / CL-1129: `private` is OPT-IN here (default none), so the replays other rows' gates run measure what
    they measured; `guard` arms it by default."""
    return _range_findings(repo, [new, "--not", old], new, old, delete_fraction, extra_identities,
                           acknowledged, registered=registered_ids(repo, new), private=private)


def guard(repo: str, target: Target, rh: Optional[str], *, allowed: Sequence[Target],
          extra_identities: Iterable[str] = (), delete_fraction: float = DELETE_FRACTION,
          fsck: bool = True, acknowledged: Sequence[Acknowledged] = ACKNOWLEDGED,
          registry: Optional[Tuple[str, str]] = None, private: Optional[Sequence[str]] = None,
          env: Optional[Dict[str, str]] = None) -> GuardResult:
    """Every finding that refuses a push of `target` from `repo` when the remote
    head is `rh` (read by `remote_head`). Empty findings = the push may run.
    `registry` is the (repository, rev) whose committed cluster table supplies G4's registered ids; None reads
    `repo`'s own head being pushed (CL-1073). F104 / CL-1105 (Hussain, 2026-12-08, option (a)): the vault has no
    table, so the nightly names the CODE repo and the head it pushes for the repo; an unreadable one skips nothing.
    F280 / CL-1129: `private` None (the default) arms the `private_id` rule from `private_values` of the code
    repository (`registry`'s, else `repo`) and `env`; the count lands on `private_ids_armed`."""
    if private is None:
        private = private_values((registry or (repo,))[0], env=env)
    private = tuple(private)
    lh_r = _git(repo, "rev-parse", "--verify", "-q", target.ref + "^{commit}")
    lh = lh_r.stdout.strip() or None
    res = GuardResult(target.name, lh, rh)
    res.private_ids_armed = len(private)
    f = res.findings
    f.extend(_refspec_findings(target, repo, allowed))
    if lh is None:
        f.append(Finding("G1", f"{target.ref} does not exist locally"))
        return res
    rh_known = bool(rh) and _git(repo, "cat-file", "-e", f"{rh}^{{commit}}").returncode == 0
    # G2
    if not rh:
        f.append(Finding("G2", f"the remote holds no {target.ref}: a new remote ref is never created by the nightly"))
    elif not rh_known:
        f.append(Finding("G2", "the remote head is unknown here: the remote has commits this repository lacks"))
    elif _git(repo, "merge-base", "--is-ancestor", rh, lh).returncode != 0:
        f.append(Finding("G2", "not a fast-forward: the remote has commits the local lacks, or history was rewritten"))
    # G3
    if fsck:
        r = _git(repo, "fsck", "--connectivity-only", "--no-dangling", "--no-progress", timeout=3600)
        if r.returncode != 0:
            f.append(Finding("G3", "fsck --connectivity-only failed: " + (r.stderr.strip()[-200:] or "no detail")))
    # the outgoing range — computed whatever G2 said (prod-18's gap (b))
    if rh_known:
        rng = [lh, "--not", rh]
    else:
        rng = [lh, "--not", f"--remotes={target.remote}"]
    res.outgoing = len([x for x in _git(repo, "rev-list", *rng).stdout.split() if x])
    if lh == rh:
        return res
    f.extend(_range_findings(repo, rng, lh, rh if rh_known else None, delete_fraction, extra_identities,
                             acknowledged, res.acknowledged,
                             registered=registered_ids(*(registry or (repo, lh))), private=private))
    # G5(d)
    cfg = _git(repo, "config", "--local", "--list").stdout
    if re.search(r"(?m)^core\.worktree=", cfg):
        f.append(Finding("G5", "the repository's config carries core.worktree (CL-358's poisoning)"))
    return res


@dataclass
class PushResult:
    target: str
    pushed: bool
    exit_code: Optional[int]
    local_head: Optional[str]
    remote_head_after: Optional[str]
    error: Optional[str] = None

    @property
    def matches(self) -> bool:
        return bool(self.pushed and self.local_head and self.remote_head_after == self.local_head)


def push(repo: str, target: Target, g: GuardResult, *, ssh: Optional[str] = None) -> PushResult:
    """Push only what `g` passed; re-read the remote and compare."""
    if not g.ok:
        return PushResult(target.name, False, None, g.local_head, g.remote_head, "guard refused")
    if g.local_head == g.remote_head:
        return PushResult(target.name, True, 0, g.local_head, g.remote_head)
    r = _git(repo, *push_argv(target), ssh=ssh, timeout=1800)
    after, err = remote_head(repo, target.remote, target.ref, ssh=ssh)
    return PushResult(target.name, r.returncode == 0, r.returncode, g.local_head, after,
                      None if r.returncode == 0 else (r.stderr.strip()[-300:] or err))


# ------------------------------------------------------------------ the copy
def _sha256_file(path: str) -> Tuple[str, int]:
    from adaptive_apex.runtime.durable_replace import open_shared
    h, n = hashlib.sha256(), 0
    with open_shared(path, binary=True) as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def _read_store(path: str) -> Tuple[Optional[bytes], str]:
    """A consistent cut: a `.jsonl` up to its last newline; anything else whole.
    Shared-delete reads, so a writer's rename is never refused (F52)."""
    from adaptive_apex.runtime.durable_replace import open_shared
    try:
        with open_shared(path, binary=True) as fh:
            data = fh.read()
    except FileNotFoundError:
        return None, "vanished"
    except OSError as exc:
        return None, f"unreadable: {exc}"
    if path.endswith(".jsonl"):
        cut = data.rfind(b"\n")
        kept = data[:cut + 1] if cut >= 0 else b""
        if len(kept) != len(data):
            return kept, f"{len(data) - len(kept)} trailing byte(s) of a row in progress left out"
    return data, ""


def excluded(rel: str) -> Optional[str]:
    """Why a path is never copied, or None."""
    r = rel.replace("\\", "/")
    if ENV_NAME.search(r):
        return "a .env file"
    if SECRET_DIR.search(r):
        return "a secrets directory"
    if r.endswith((".lock", ".rwlock")):
        return "a lock file"
    if _in_skip_dir(r):
        name = r.rsplit("/", 1)[-1]
        if name.endswith(".tmp") or ".tmp." in name:
            return "a temporary file in the vendor cache"
        if not cache_kept(r):
            return "the vendor cache (refetchable)"
    return None


def _store_files(live: str) -> List[str]:
    out = []
    base = os.path.join(live, "data")
    for root, dirs, files in os.walk(base):
        rel_root = os.path.relpath(root, live).replace("\\", "/")
        # CL-1429: a folder under the cache is walked, never pruned whole: what
        # it holds is decided per file by `cache_kept`
        dirs[:] = [d for d in dirs
                   if _in_skip_dir(f"{rel_root}/{d}") or not excluded(f"{rel_root}/{d}")]
        for fn in files:
            rel = f"{rel_root}/{fn}"
            if not excluded(rel):
                out.append(rel)
    return sorted(out)


def _working_files(repo: str) -> Tuple[List[str], List[str]]:
    """(modified or untracked, not ignored; deleted) — what a git-only restore loses."""
    r = _git(repo, "ls-files", "-z", "-m", "-o", "--exclude-standard")
    present, deleted = [], []
    d = _git(repo, "ls-files", "-z", "-d").stdout
    deleted = sorted({x for x in d.split("\0") if x})
    for x in sorted({x for x in r.stdout.split("\0") if x}):
        if x not in deleted:
            present.append(x)
    return present, deleted


def _put(dest: str, data: bytes) -> str:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    return hashlib.sha256(data).hexdigest()


def estimate_bytes(live: str, repos: Sequence[str]) -> int:
    n = 0
    for rel in _store_files(live):
        try:
            n += os.path.getsize(os.path.join(live, rel))
        except OSError:
            pass
    for repo in repos:
        common = git_env.git_common_dir(repo)
        if common:
            for root, _, files in os.walk(os.path.join(common, "objects")):
                for fn in files:
                    try:
                        n += os.path.getsize(os.path.join(root, fn))
                    except OSError:
                        pass
    return n


@dataclass
class CopyResult:
    stamp: str
    path: Optional[str]
    ok: bool
    files: int = 0
    bytes: int = 0
    manifest_sha256: Optional[str] = None
    torn: List[str] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)
    error: Optional[str] = None


def _tree_files(repo: str) -> List[str]:
    """Every file under `repo` but its `.git`, relative, sorted."""
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d != ".git"]
        for fn in files:
            out.append(os.path.relpath(os.path.join(root, fn), repo).replace("\\", "/"))
    return sorted(out)


def copy_estate(live: str, repos: Dict[str, str], dest_root: str, stamp: str, *,
                reserve: int = RESERVE_BYTES, tree_copy: Sequence[str] = ("vault",)) -> CopyResult:
    """Write the dated copy `<dest_root>/<stamp>`. Refuses a stamp already
    present; builds under `<stamp>.partial`, verifies every byte from the
    destination, then renames. A failure leaves only a `.partial`, which is
    never a copy (`copies` ignores it, `prune` clears it)."""
    final = os.path.join(dest_root, stamp)
    part = final + PARTIAL
    if not STAMP.match(stamp):
        return CopyResult(stamp, None, False, error=f"stamp {stamp!r} is not a date")
    if os.path.exists(final):
        return CopyResult(stamp, final, False, error="a copy for this date already exists; never overwritten")
    os.makedirs(dest_root, exist_ok=True)
    need = estimate_bytes(live, list(repos.values()))
    free = shutil.disk_usage(dest_root).free
    if free < need + reserve:
        return CopyResult(stamp, None, False, error=f"destination has {free} bytes free, needs {need} + {reserve} reserve")
    if os.path.exists(part):
        stuck = _not_cleared(part)                  # CL-1038: a killed copy's partial holds bundles and stores
        if stuck:
            return CopyResult(stamp, None, False, error=f"the partial copy {stuck}")
    man: Dict[str, object] = {"stamp": stamp, "files": {}, "repos": {}, "torn": [], "skipped": [],
                              "deleted_in_working_copy": {}}
    files: Dict[str, dict] = man["files"]          # type: ignore[assignment]
    try:
        # 1. bundles: every ref, self-contained (git-bundle: "full backup")
        for name, repo in repos.items():
            rel = f"repos/{name}.bundle"
            dst = os.path.join(part, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            r = _git(repo, "bundle", "create", dst, "--all", timeout=3600)
            if r.returncode != 0:
                raise RuntimeError(f"bundle {name}: {r.stderr.strip()[-200:]}")
            heads = {}
            for line in _git(repo, "bundle", "list-heads", dst).stdout.splitlines():
                sha, _, ref = line.partition(" ")
                heads[ref.strip()] = sha.strip()
            head_tree = _git(repo, "rev-parse", "HEAD^{tree}").stdout.strip()
            head_ref = _git(repo, "symbolic-ref", "-q", "HEAD").stdout.strip()
            man["repos"][name] = {"bundle": rel, "heads": heads, "head_ref": head_ref,  # type: ignore[index]
                                  "head_tree": head_tree}
            sha, n = _sha256_file(dst)
            files[rel] = {"sha256": sha, "bytes": n}
        # 2. live stores (not the cache)
        for rel in _store_files(live):
            data, note = _read_store(os.path.join(live, rel))
            if data is None:
                man["skipped"].append(f"{rel}: {note}")            # type: ignore[union-attr]
                continue
            if note:
                man["torn"].append(f"{rel}: {note}")               # type: ignore[union-attr]
            files["stores/" + rel] = {"sha256": _put(os.path.join(part, "stores", rel), data),
                                      "bytes": len(data)}
        # 3. working files: the whole tree of each `tree_copy` repository
        #    (the vault, ruled: "the vault working tree"), else the uncommitted
        #    and untracked files only (the repository: its tree is the bundle)
        for name, repo in repos.items():
            present, deleted = _working_files(repo)
            if name in tree_copy:
                present = _tree_files(repo)
            man["deleted_in_working_copy"][name] = deleted         # type: ignore[index]
            for rel in present:
                why = excluded(rel)
                src = os.path.join(repo, rel)
                if why or (rel.startswith("data/") and name == "repo"):
                    continue                                     # stores are step 2's
                try:
                    size = os.path.getsize(src)
                except OSError:
                    continue
                if size > WORKING_FILE_CAP:
                    man["skipped"].append(f"working/{name}/{rel}: {size} bytes, over the cap")  # type: ignore[union-attr]
                    continue
                data, note = _read_store(src)
                if data is None:
                    man["skipped"].append(f"working/{name}/{rel}: {note}")  # type: ignore[union-attr]
                    continue
                key = f"working/{name}/{rel}"
                files[key] = {"sha256": _put(os.path.join(part, key), data), "bytes": len(data)}
        # 4. verify from the destination, then the manifest, then the rename
        bad = [k for k, v in files.items() if _sha256_file(os.path.join(part, k))[0] != v["sha256"]]
        if bad:
            raise RuntimeError(f"{len(bad)} file(s) differ on read-back, e.g. {bad[:3]}")
        body = json.dumps(man, sort_keys=True, indent=1).encode("utf-8")
        _put(os.path.join(part, MANIFEST), body)
        os.replace(part, final)
    except Exception as exc:                       # the .partial stays, named, never a copy
        return CopyResult(stamp, part, False, error=f"{type(exc).__name__}: {exc}"[:400])
    return CopyResult(stamp, final, True, files=len(files), bytes=sum(v["bytes"] for v in files.values()),
                      manifest_sha256=hashlib.sha256(body).hexdigest(),
                      torn=list(man["torn"]), skipped=list(man["skipped"]))  # type: ignore[arg-type]


def copies(dest_root: str) -> List[str]:
    """Completed copies, oldest first: a date-named directory holding a manifest."""
    if not os.path.isdir(dest_root):
        return []
    return sorted(d for d in os.listdir(dest_root)
                  if STAMP.match(d) and os.path.isfile(os.path.join(dest_root, d, MANIFEST)))


# ------------------------------------------------------------------ the drill
@dataclass
class DrillResult:
    stamp: str
    ok: bool
    seconds: float
    checked: int = 0
    problems: List[str] = field(default_factory=list)


def restore_drill(copy_dir: str, scratch: str) -> DrillResult:
    """Restore the copy into `scratch` and compare it with its own manifest:
    every bundle cloned, every recorded head and HEAD tree equal; every file
    re-hashed. The manifest itself is the claim being tested."""
    t0 = time.perf_counter()
    stamp = os.path.basename(os.path.normpath(copy_dir))
    probs: List[str] = []
    try:
        man = json.loads(Path(copy_dir, MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return DrillResult(stamp, False, time.perf_counter() - t0, 0, [f"manifest unreadable: {exc}"])
    checked = 0
    for k, v in man.get("files", {}).items():
        p = os.path.join(copy_dir, k)
        if not os.path.isfile(p):
            probs.append(f"missing {k}")
            continue
        if _sha256_file(p)[0] != v["sha256"]:
            probs.append(f"digest differs {k}")
        checked += 1
    os.makedirs(scratch, exist_ok=True)
    for name, info in man.get("repos", {}).items():
        dst = os.path.join(scratch, name)
        if os.path.exists(dst):
            stuck = _not_cleared(dst)               # CL-1038: an earlier drill's clone is read-only objects
            if stuck:
                probs.append(f"{name}: the scratch clone {stuck}")
                continue
        env = git_env.scratch_env(dst)
        r = subprocess.run(["git", "clone", "-q", "--no-checkout", os.path.join(copy_dir, info["bundle"]), dst],
                           capture_output=True, text=True, env=env)
        if r.returncode != 0:
            probs.append(f"{name}: clone from bundle failed: {r.stderr.strip()[-200:]}")
            continue
        for ref, sha in info.get("heads", {}).items():
            if not ref.startswith("refs/heads/"):
                continue
            local = "refs/remotes/origin/" + ref[len("refs/heads/"):]
            got = subprocess.run(["git", "-C", dst, "rev-parse", "--verify", "-q", local], capture_output=True,
                                 text=True, env=env).stdout.strip()
            if got != sha:
                probs.append(f"{name}: {ref} restored as {got[:10] or 'absent'}, manifest {sha[:10]}")
        hr = info.get("head_ref", "")
        if hr.startswith("refs/heads/"):
            local = "refs/remotes/origin/" + hr[len("refs/heads/"):]
            tree = subprocess.run(["git", "-C", dst, "rev-parse", "-q", f"{local}^{{tree}}"], capture_output=True,
                                  text=True, env=env).stdout.strip()
            if tree != info.get("head_tree"):
                probs.append(f"{name}: HEAD tree restored as {tree[:10] or 'absent'}, manifest {str(info.get('head_tree'))[:10]}")
    return DrillResult(stamp, not probs, round(time.perf_counter() - t0, 2), checked, probs)


@dataclass
class StoreDrillResult:
    stamp: str
    ok: bool
    seconds: float
    stores: int = 0            # store entries the copy's manifest holds
    restored: int = 0          # written to the scratch tree and re-hashed equal
    held: int = 0              # `.jsonl`: the restored rows are a byte prefix of live
    grown_rows: int = 0        # rows live appended after the copy, summed
    unchanged: int = 0         # whole-file: same sha256 as live
    changed_since: int = 0     # whole-file: differs, live written after the copy began
    born_since: int = 0        # live store the copy lacks, written after the copy began
    gone_since: int = 0        # copied store no longer in the live tree
    problems: List[str] = field(default_factory=list)


def _last_row_sha(data: bytes) -> Optional[str]:
    rows = data.splitlines(keepends=True)
    return hashlib.sha256(rows[-1]).hexdigest()[:16] if rows else None


def store_restore_drill(copy_dir: str, live: str, scratch: str, *,
                        copy_started_epoch: float) -> StoreDrillResult:
    """F104 / CL-974, RULED (ledger note 905f4bc5, run-5 decision 6): restore
    the copy's every live store to `scratch` at its own `data/` path, then diff
    each against the LIVE tree. `restore_drill` tests the copy against its own
    manifest; this tests it against the thing it is a copy of.

    Per store. RESTORE: written to `<scratch>/<data path>` and re-hashed from
    there against the manifest. `.jsonl` (append-only): the restored row count
    and last-row hash are compared with the live store's row at the same
    position, and the restored bytes must be a byte PREFIX of live (rows
    appended since the copy are the one allowed difference; a live store with
    fewer rows than its copy is a problem, whenever written). Any other file:
    an equal sha256, or a live file written AFTER `copy_started_epoch` (the
    caller's clock, S8). A live store the copy lacks is a problem unless born
    after the copy began; a copied store gone from live is counted, not judged
    (`live_stores.lost_stores` owns live loss).

    WHAT IT DOES NOT DO: read the stores through their loaders, or restore
    the refetchable vendor cache, which the copy excludes (SKIP_DATA_DIRS;
    since CL-1429 the cache's vintage record is copied and drilled)."""
    t0 = time.perf_counter()
    stamp = os.path.basename(os.path.normpath(copy_dir))
    res = StoreDrillResult(stamp, False, 0.0)
    probs = res.problems
    try:
        man = json.loads(Path(copy_dir, MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        probs.append(f"manifest unreadable: {exc}")
        res.seconds = round(time.perf_counter() - t0, 2)
        return res
    copied = {k[len("stores/"):]: v for k, v in man.get("files", {}).items() if k.startswith("stores/")}
    res.stores = len(copied)
    live_set = set(_store_files(live))

    def written_after(rel: str) -> bool:
        try:
            return os.path.getmtime(os.path.join(live, rel)) > copy_started_epoch
        except OSError:
            return False

    for rel, entry in sorted(copied.items()):
        src = os.path.join(copy_dir, "stores", rel)
        dst = os.path.join(scratch, rel)
        if not os.path.isfile(src):
            probs.append(f"{rel}: missing from the copy")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        with open(dst, "rb") as fh:
            got = fh.read()
        if hashlib.sha256(got).hexdigest() != entry.get("sha256"):
            probs.append(f"{rel}: restored bytes differ from the manifest")
            continue
        res.restored += 1
        if rel not in live_set:
            res.gone_since += 1
            continue
        lv, note = _read_store(os.path.join(live, rel))
        if lv is None:
            res.gone_since += 1
            continue
        if rel.endswith(".jsonl"):
            nr, nl = got.count(b"\n"), lv.count(b"\n")
            if nl < nr:
                probs.append(f"{rel}: live holds {nl} row(s), its copy {nr}")
            elif lv[:len(got)] != got:
                live_at = _last_row_sha(lv[:len(got)]) if got else None
                probs.append(f"{rel}: restored rows are not a prefix of live "
                             f"({nr} rows, last-row {_last_row_sha(got)}, live row {nr} {live_at})")
            else:
                res.held += 1
                res.grown_rows += nl - nr
        elif hashlib.sha256(lv).hexdigest() == entry.get("sha256"):
            res.unchanged += 1
        elif written_after(rel):
            res.changed_since += 1
        else:
            probs.append(f"{rel}: differs from live, and live was last written before the copy began")
    for rel in sorted(live_set - set(copied)):
        if written_after(rel):
            res.born_since += 1
        else:
            probs.append(f"{rel}: a live store not in the copy, written before the copy began")
    res.ok = not probs
    res.seconds = round(time.perf_counter() - t0, 2)
    return res


@dataclass
class RemoteDrillResult:
    target: str
    ok: bool
    seconds: float
    head: Optional[str] = None
    problems: List[str] = field(default_factory=list)


def remote_drill(target: Target, expected: str, scratch: str, *, ssh: Optional[str] = None,
                 timeout: float = 1800.0) -> RemoteDrillResult:
    """F104 / CL-749: RESTORE the off-site copy, not only push to it. Clone the
    declared ref back from the declared URL (the URL is the claim, not the
    local remote's config) into `scratch` as a bare repository; the head the
    record says the remote acknowledged (`expected`) must be in the clone and
    reachable from the cloned head (a remote that moved ON passes, one rewound
    or rewritten past it fails); `git fsck` re-hashes every object. `ls-remote`
    proves only that the remote's ref NAMES the sha; this proves the remote can
    give the history back, with the credentials the nightly runs under.
    Measured 2026-11-17 on the real remotes: trunk 15 s clone + 20 s fsck,
    167 MB; vault 4 s, 11 MB (research/R-CL749-remote-restore-drill.md)."""
    t0 = time.perf_counter()
    probs: List[str] = []
    if not target.ref.startswith("refs/heads/"):
        return RemoteDrillResult(target.name, False, 0.0, None, [f"{target.ref} is not a branch ref"])
    branch = target.ref[len("refs/heads/"):]
    dst = os.path.join(scratch, target.name + ".git")
    if os.path.exists(dst):
        stuck = _not_cleared(dst)                   # CL-1038: never clone into an earlier clone's leftovers
        if stuck:
            return RemoteDrillResult(target.name, False, round(time.perf_counter() - t0, 2), None,
                                     [f"the scratch clone {stuck}"])
    os.makedirs(scratch, exist_ok=True)
    env = git_env.scratch_env(dst, GIT_TERMINAL_PROMPT="0",
                              GIT_SSH_COMMAND=ssh or "ssh -o BatchMode=yes")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=env, timeout=timeout)

    try:
        r = run("clone", "-q", "--bare", "--single-branch", "--branch", branch, target.url, dst)
        if r.returncode != 0:
            probs.append(f"clone from {target.url} failed: {r.stderr.strip()[-200:]}")
            return RemoteDrillResult(target.name, False, round(time.perf_counter() - t0, 2), None, probs)
        head = run("-C", dst, "rev-parse", "--verify", "-q", target.ref).stdout.strip() or None
        if head is None:
            probs.append(f"{target.ref} absent from the restored clone")
        elif run("-C", dst, "cat-file", "-e", f"{expected}^{{commit}}").returncode != 0:
            probs.append(f"the acknowledged head {expected[:10]} is not in the restored clone (head {head[:10]})")
        elif run("-C", dst, "merge-base", "--is-ancestor", expected, head).returncode != 0:
            probs.append(f"the acknowledged head {expected[:10]} is not reachable from the restored head {head[:10]}")
        f = run("-C", dst, "fsck", "--no-dangling", "--no-progress")
        if f.returncode != 0:
            probs.append(f"fsck of the restored clone failed: {(f.stderr or f.stdout).strip()[-200:]}")
    except subprocess.TimeoutExpired as exc:
        probs.append(f"timed out after {exc.timeout:.0f} s")
        head = None
    return RemoteDrillResult(target.name, not probs, round(time.perf_counter() - t0, 2), head, probs)


def remote_expectations(this_run: Sequence[dict], rows: Sequence[dict]) -> Dict[str, str]:
    """The head each remote should hold: what THIS run's push saw it acknowledge,
    else the newest head an earlier run saw acknowledged. A target never
    acknowledged is owed nothing (nothing was claimed of it)."""
    out: Dict[str, str] = {}
    for r in rows:
        if r.get("kind") != "run":
            continue
        for p in r.get("pushes", []):
            if p.get("pushed") and p.get("matches", True) and p.get("remote_head_after"):
                out[p["target"]] = p["remote_head_after"]
    for p in this_run:
        if p.get("pushed") and p.get("matches", True) and p.get("remote_head_after"):
            out[p["target"]] = p["remote_head_after"]
    return out


def drill_due(rows: Sequence[dict], today: str, every_days: int = DRILL_EVERY_DAYS,
              key: str = "drill_ok") -> bool:
    """A drill is due when no drill is on record, or the newest is `every_days`
    old. `key` names which drill: the copy's (`drill_ok`) or, since CL-749, the
    remote's (`remote_drill_ok`), on the same ruled monthly cadence (863)."""
    drilled = [r.get("stamp") for r in rows if r.get("kind") == "run" and r.get(key) is not None]
    if not drilled:
        return True
    return (date.fromisoformat(today) - date.fromisoformat(max(drilled))).days >= every_days


# ------------------------------------------------------------------ retention
def keep_set(stamps: Sequence[str], *, daily: int = KEEP_DAILY, weekly: int = KEEP_WEEKLY,
             monthly: int = KEEP_MONTHLY) -> List[str]:
    """Grandfather-father-son over completed copies: the newest `daily`, the
    newest copy of each of the newest `weekly` ISO weeks, the newest of each
    of the newest `monthly` months. Always keeps the newest copy."""
    ds = sorted(stamps)
    keep = set(ds[-daily:]) if daily else set()
    by_week: Dict[Tuple[int, int], str] = {}
    by_month: Dict[str, str] = {}
    for s in ds:
        y, w, _ = date.fromisoformat(s).isocalendar()
        by_week[(y, w)] = s
        by_month[s[:7]] = s
    keep |= set(sorted(by_week.values())[-weekly:]) if weekly else set()
    keep |= set(sorted(by_month.values())[-monthly:]) if monthly else set()
    if ds:
        keep.add(ds[-1])
    return sorted(keep)


def prune(dest_root: str, *, verified: Iterable[str] = (), dry_run: bool = False, **policy) -> Dict[str, list]:
    """Delete completed copies outside `keep_set`, and stale `.partial`
    directories. Never the newest VERIFIED copy, never a name this module did
    not write."""
    done = copies(dest_root)
    keep = set(keep_set(done, **policy))
    ver = sorted(set(verified) & set(done))
    if ver:
        keep.add(ver[-1])
    gone = [s for s in done if s not in keep]
    partials = sorted(d for d in (os.listdir(dest_root) if os.path.isdir(dest_root) else [])
                      if d.endswith(PARTIAL) and STAMP.match(d[: -len(PARTIAL)]))
    not_cleared: List[str] = []
    if not dry_run:
        # CL-1038: each removal clears read-only files, and only what is GONE is reported removed
        stuck = {s: _not_cleared(os.path.join(dest_root, s)) for s in gone + partials}
        not_cleared = [v for v in stuck.values() if v]
        gone = [s for s in gone if not stuck[s]]
        partials = [p for p in partials if not stuck[p]]
    return {"deleted": gone, "partials_cleared": partials, "kept": sorted(keep), "not_cleared": not_cleared}


# ------------------------------------------------------------------ the record
def record_path(live: str) -> str:
    return os.path.join(live, RECORD_REL)


def append_record(row: dict, path: str) -> None:
    from adaptive_apex.governance import locked_append
    os.makedirs(os.path.dirname(path), exist_ok=True)
    locked_append.append_line(path, json.dumps(row, sort_keys=True))


def read_records(path: str) -> List[dict]:
    from adaptive_apex.runtime.durable_replace import open_shared
    try:
        with open_shared(path) as fh:
            lines = fh.read().splitlines()
    except FileNotFoundError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out
