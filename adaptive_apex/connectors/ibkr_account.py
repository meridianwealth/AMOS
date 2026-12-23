"""Where the live IBKR account id is HELD, and the one reader of it — F280 / CL-1129.

R-CL1129-1 option O2, RULED by Hussain on 2026-12-22 (ledger addendum 1863, verbatim "yes"): *"ibkr.account_id
moved from the tracked config to the environment variable IBKR_ACCOUNT_ID, with scripts/ibkr_probe_prepare.py
writing the untracked home."* Four-step note `research/R-CL1129-account-id-public-tree.md`; build note
`research/R-CL1129-O2-account-home.md`.

THE GAP (R3). The id sat as a literal in `config/system.yaml`, a tracked file of a repository mirrored in public,
and four readers took it from there by key (`live_factory`, `tools/ibkr_backfill.py`, the G4 guard in
`governance/backup.py`, and the probe that wrote it). There was no home for it outside git, so every copy of the
tree inherited it and every push renewed it.

THE HOME. `IBKR_ACCOUNT_ID`, read by `adaptive_apex.secret_env.get`: the process environment first, then the
LIVE tree's `.env` (gitignored; a release has none and reads the live tree's, CL-244). The tracked config keeps
`ibkr.account_id: null` and names the variable at `ibkr.account_id_env_var`, the pattern `kraken:` already uses.

PRECEDENCE, each clause for a reason:
  1. the home (environment, then `.env`) WINS: it is the only place a real value may be held;
  2. a value a CALLER put in the section it passes (a test, a harness, a probe that read the live session) is
     used only when the home has none, so an explicit in-memory config still works;
  3. otherwise None, and the order path's own refusal stands (`live_ibkr_adapter`: "IBKR account_id is
     required for order submission"). Never a default, never a guess.
The value is never printed, logged or put in an exception here; `masked` is the one display form.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

#: The variable named by R-CL1129-1 O2 (ledger addendum 1863).
ACCOUNT_ENV = "IBKR_ACCOUNT_ID"
#: The tracked config's key naming the variable, as `kraken.api_key_env_var` does.
ENV_VAR_KEY = "account_id_env_var"


def env_name(section: Optional[dict] = None) -> str:
    """The variable that holds the id: the section's `account_id_env_var`, else `IBKR_ACCOUNT_ID`."""
    name = (section or {}).get(ENV_VAR_KEY) if isinstance(section, dict) else None
    return str(name).strip() if name else ACCOUNT_ENV


def account_id(section: Optional[dict] = None, *, path: Optional[Path] = None) -> Optional[str]:
    """The live account id, or None. `section` is the `ibkr` block of a config (or a caller's own dict);
    `path` overrides where `.env` is read (default: the live tree's). See the module docstring for the order."""
    from adaptive_apex import secret_env
    held = secret_env.get(env_name(section), path=path)
    if held and held.strip():
        return held.strip()
    given = (section or {}).get("account_id") if isinstance(section, dict) else None
    if given is not None and str(given).strip():
        return str(given).strip()
    return None


def masked(value: Optional[str]) -> str:
    """The one display form: the first two and last two characters."""
    v = str(value or "")
    return f"{v[:2]}…{v[-2:]}" if len(v) >= 6 else "(none)"
