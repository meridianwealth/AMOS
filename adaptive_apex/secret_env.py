r"""Read a credential from the environment, then from `.env`. Never log it.

`G11 CP-ENV-DOTENV` (register row; ledger addendum 360, which found the defect
and named it precisely).

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing.** Nothing shared reads `.env`. `scripts/venue_fee_measure.py`
reads `os.environ` only, so in any process that does not already carry the
credentials — which is every scheduled run — **the Kraken fee arm silently falls
through to the public-quote arm.** Addendum 360: *"One gap between where the
credential lives and where the reader looks, and it hid the single most
decision-relevant number in the cost programme."*

**What the system does today in its absence, MEASURED 2026-09-26 rather than
recalled:** `data/health/venue_fee_measurements.jsonl` holds **17 rows, every one
`source: "public Ticker"`, and ZERO with a `fee_bps`.** The fee arm has never
produced a row. The nightly `COST DRIFT` line has correspondingly read SKIPPED,
and `KRAKEN_API_KEY` (56 characters) and `KRAKEN_API_SECRET` (88 characters) have
been sitting in `.env` the whole time — verified here by length and presence
only, which is how a credential is ever checked in this estate.

WHY THIS IS A SHARED MODULE AND NOT A LINE IN THAT SCRIPT
===========================================================
**Because a reader already exists, and `capability_inventory.py --check dotenv`
does not find it.** `data_vendors/market_data.py::_api_key` reads
`EODHD_API_KEY` from the environment and falls back to parsing `.env`. The
inventory returns no match because no module is NAMED for it; a grep for `.env`
finds it in one line. That is exactly the case CLAUDE.md's rule covers — *"That
is NOT proof it does not exist"* — and writing a second parser inside the fee
script would have been the duplication the rule exists to stop.

**AND THE EXISTING ONE HAS A DEFECT THIS MUST NOT COPY.** It matches with
`line.strip().startswith("EODHD_API_KEY")`, so a file containing
`EODHD_API_KEY_BACKUP=...` above the real key returns the BACKUP value. A prefix
match is not a key match. `scripts/mc_secret_env.py` plants exactly that and it
must go RED.

  **`market_data._api_key` IS DELIBERATELY NOT MIGRATED HERE.** It sits on the
  path that feeds every cached series and every backtest, so re-pointing it is a
  change with a blast radius far beyond this row. Recorded as a finding for its
  own row rather than taken in passing, which is R3's *"build the gap, not the
  check"* read the other way: this row's gap is the FEE arm.

THE CONTRACT, AND EVERY CLAUSE IS THERE FOR A REASON
======================================================
  1. **The process environment WINS.** A value already exported is used and the
     file is not consulted for that key. This is the standard dotenv contract and
     it is load-bearing here: CI and the daemon manager set credentials
     explicitly, and a file silently overriding them would make a scheduled run
     disagree with a manual one.
  2. **An EXACT key match.** See the prefix defect above.
  3. **NO VALUE IS EVER IN AN EXCEPTION, A LOG LINE, OR A REPR.** `absent()`
     names the KEYS that are missing; `present()` reports name and LENGTH only.
     A credential in a traceback is a credential in a log file, and CLAUDE.md's
     standing rule is *"Never log credentials."*
  4. **An absent file is an absence, not a crash.** `market_data._api_key`
     raises `FileNotFoundError` from `read_text` when there is no `.env`, which
     reads as a bug rather than as "no credential configured".
  5. **Determinism: no wall clock, no randomness, and nothing cached.** A cached
     credential would outlive a rotation, and this estate threads time as a
     parameter rather than reading it.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Iterable, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]

#: The file, relative to the repo root. Gitignored, and it stays that way.
ENV_FILE = ".env"


def env_file_path(root=None) -> Path:
    """Where `.env` lives: the LIVE tree's root. CL-244's release model
    (addendum 717/783): this module may run from a frozen release beside the
    repo, which carries no `.env` — a secret is never exported — so the file
    is the live tree's, named by the release's stamp. In the working tree
    this is `REPO_ROOT / ENV_FILE`, exactly as before. `root` lets a caller
    that owns its own root (`market_data.REPO`) ask for that root's live tree."""
    base = Path(root) if root is not None else REPO_ROOT
    try:
        from adaptive_apex.governance import live_root as _LR
        return _LR.live_root(base) / ENV_FILE
    except Exception:
        return base / ENV_FILE


class SecretAbsent(Exception):
    """A required credential is in neither the environment nor `.env`.

    **The message names the KEY and never the value**, and never the contents of
    the file it looked in.
    """


def _parse(text: str) -> Dict[str, str]:
    """`.env` text to a mapping. Later lines win, as a shell would resolve them.

    Handles what the files in this estate actually contain: comments, blank
    lines, an optional `export ` prefix, surrounding single or double quotes, and
    `=` inside a value (split on the FIRST `=` only, because a base64 secret can
    contain one — `KRAKEN_API_SECRET` is 88 characters of it).
    """
    out: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        out[key] = value
    return out


def from_env_file(path: Optional[Path] = None) -> Dict[str, str]:
    """Everything `.env` declares, or an empty mapping if there is no file."""
    p = Path(path) if path is not None else env_file_path()
    if not p.is_file():
        return {}
    return _parse(p.read_text(encoding="utf-8", errors="replace"))


def get(key: str, *, path: Optional[Path] = None) -> Optional[str]:
    """The value for `key`: the process environment first, then `.env`.

    The environment WINS deliberately — see the module docstring, clause 1.
    Returns `None` rather than raising, so a caller can decide whether the
    credential is required. An empty value counts as absent: a key exported as
    the empty string is not a credential.
    """
    from_process = os.environ.get(key)
    if from_process:
        return from_process
    value = from_env_file(path).get(key)
    return value or None


def require(key: str, *, path: Optional[Path] = None) -> str:
    """`get`, or raise naming the KEY. **The value is never in the message.**"""
    value = get(key, path=path)
    if not value:
        raise SecretAbsent(
            f"{key} is set in neither the process environment nor {ENV_FILE}. "
            "Export it, or add it to that file; nothing here prints or logs a "
            "credential value.")
    return value


def absent(keys: Iterable[str], *, path: Optional[Path] = None) -> list:
    """Which of `keys` cannot be resolved. Names only, so it is safe to log."""
    return [k for k in keys if not get(k, path=path)]


def present(keys: Iterable[str], *, path: Optional[Path] = None) -> Dict[str, int]:
    """Resolvable keys mapped to the LENGTH of their value, never the value.

    The one reporting shape this estate allows for a credential: enough to
    confirm `KRAKEN_API_SECRET` is the 88 characters addendum 360 recorded, and
    not enough to be a leak.
    """
    out: Dict[str, int] = {}
    for k in keys:
        v = get(k, path=path)
        if v:
            out[k] = len(v)
    return out


def load_into_environ(keys: Iterable[str], *,
                      path: Optional[Path] = None) -> Dict[str, int]:
    """Put any `.env`-only value for `keys` into `os.environ`. Lengths returned.

    For a caller that hands credentials to a library reading the environment
    itself. **An already-set variable is never overwritten** (clause 1), and the
    return value is name-to-length, so a script can report what it loaded
    without printing it.
    """
    loaded: Dict[str, int] = {}
    file_values = from_env_file(path)
    for k in keys:
        if os.environ.get(k):
            continue
        v = file_values.get(k)
        if v:
            os.environ[k] = v
            loaded[k] = len(v)
    return loaded


def set_value(key: str, value: str, *, path: Optional[Path] = None) -> int:
    """Set `key` in `.env` (default: the live tree's, `env_file_path()`), the length written returned.

    F280 / CL-1129 (R-CL1129-1 option O2, RULED by Hussain 2026-12-22, ledger addendum 1863): the IBKR account
    id moves out of the tracked config into this untracked file, and `scripts/ibkr_probe_prepare.py` writes it
    here. The one WRITER of the file, so it keeps the reader's contract: an EXACT key match (a line whose key is
    `key`, never one that only starts with it), every other line byte-identical and in order, a missing file
    created, and the write kill-safe through `durable_replace`. Every earlier line for the key is replaced and
    only the first kept, so `_parse`'s "later lines win" cannot resurrect an old value. Under a test (`PYTEST_CURRENT_TEST`)
    the live file is REFUSED: a test names its own `path`. **Never prints, logs or
    raises with the value**; a key or value that would not round-trip through `_parse` is refused by name.
    """
    if not key or "=" in key or any(c.isspace() for c in key) or key.startswith("#"):
        raise ValueError("set_value: not a .env key name")
    v = str(value)
    if not v or "\n" in v or "\r" in v or v != v.strip():
        raise ValueError(f"set_value: the value for {key} would not round-trip through .env (value withheld)")
    if path is None and os.environ.get("PYTEST_CURRENT_TEST"):
        # F280 / CL-1129: a test never writes the LIVE tree's `.env` (measured 2026-12-23: a test that called the
        # probe without a path appended a synthetic id there). `suite_store_guard` guards `data/` and `artifacts/`
        # only, so the one writer of the file refuses for itself; a test passes its own `path`.
        raise PermissionError(f"set_value: a test may not write the live {ENV_FILE}; pass path=")
    p = Path(path) if path is not None else env_file_path()
    text = p.read_bytes().decode("utf-8") if p.is_file() else ""   # bytes: keep the file's own line ending
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    out, done = [], False
    for raw in lines:
        s = raw.strip()
        if s.startswith("export "):
            s = s[len("export "):].lstrip()
        if not raw.strip().startswith("#") and "=" in s and s.split("=", 1)[0].strip() == key:
            if not done:
                out.append(f"{key}={v}")
                done = True
            continue
        out.append(raw)
    if not done:
        out.append(f"{key}={v}")
    from adaptive_apex.runtime import durable_replace
    p.parent.mkdir(parents=True, exist_ok=True)
    durable_replace.write_bytes(p, (nl.join(out) + nl).encode("utf-8"))
    if from_env_file(p).get(key) != v:
        raise RuntimeError(f"set_value: {key} did not read back as written (value withheld)")
    return len(v)
