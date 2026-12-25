"""CONTENT rules — what may never leave the estate, enforced before a send (CL-89 component 6).

Three refusals, each structural (a check on the BODY, not a promise by the author):
  1. a credential — any value held under a secret key (every key in `.env`, read
     through `secret_env`, plus the Telegram token and chat id) appearing in the
     body refuses the send; the check compares values in memory and never
     prints them (CLAUDE.md: never log credentials)
  2. the word "compliant" in any form — AMOS is Sharia-SCREENED; asserting
     compliance outside engineering is what G1-CERT gates
     (`adaptive_apex/compliance/g1_cert.py`); an alert is outside engineering
  3. a figure the metric gate withholds — enforced by CONSTRUCTION rather than by
     inspection: no renderer here reads `data/tester/strategy_metrics.json` or
     any strategy metric at all; the digest carries counts of records and the
     nightly report's own words. `render` additionally refuses a body carrying
     the gate's own em-dash mark beside a digit pattern that looks like a Sharpe
     (a belt for the braces), see `WITHHELD_SHAPE`.
     *Dated amendment, 2026-11-16 (F168 / CL-685, R-CL685-1 RULED by Hussain,
     ledger note under addendum 1250, e44a4864; this is the R-CL514-1 (ii)
     amendment that ruling reserved):* the weekly trading headline
     (`adaptive_apex/reporting/trading_headline.py`), and ONLY it, reads strategy
     metrics: forward equity paths through `evidence_sizing`, to COUNT legs whose
     early lower-95 bound and whose G6-2 bound are above zero. It prints those
     COUNTS and never a strategy's figure, so the canary of
     `scripts/mc_f129_activity_feed.py` and `WITHHELD_SHAPE` still hold. Every
     other renderer stays under rule 3 as written.

Every body is dated by the DATA's day (the day the record it describes carries),
never by the clock (CL-72) — the caller passes `data_day`; HTML-escaped for
Telegram's HTML parse mode; cut at MAX_LEN (Telegram: 4,096 characters) with a
visible truncation marker so a cut is never silent.
"""
from __future__ import annotations

import html
import os
import re
from typing import Dict, Iterable, List, Optional, Sequence

MAX_LEN = 4096
TRUNCATION_MARK = "\n[cut: message exceeded 4,096 characters]"
#: "compliant" in any casing, hyphenated or not ("Sharia-compliant", "non-compliant").
#: NOT "compliance": that word names a package path (`compliance/`) a body may cite.
FORBIDDEN_WORDS = (re.compile(r"compliant", re.I),)
WITHHELD_SHAPE = re.compile(r"(sharpe|net)\s*[:=]?\s*[-+]?\d+\.\d+", re.I)
TELEGRAM_KEYS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
MIN_SECRET_LEN = 6      # a one-digit "secret" would refuse every body


def secret_values(root: str = ".", *, environ: Optional[Dict[str, str]] = None) -> List[str]:
    """Every secret VALUE the body must not contain. Returned to the caller
    in memory for comparison only — never written, never logged."""
    vals: List[str] = []
    try:
        from adaptive_apex import secret_env
        from adaptive_apex.governance import live_root as _LR
        env_path = str(_LR.env_file(root))        # CL-244: the LIVE tree's, never a release's
        if os.path.exists(env_path):
            for k, v in secret_env.from_env_file(env_path).items():
                if v and len(v) >= MIN_SECRET_LEN:
                    vals.append(v)
    except Exception:
        pass
    env = os.environ if environ is None else environ
    for k in TELEGRAM_KEYS:
        v = env.get(k)
        if v and len(v) >= MIN_SECRET_LEN:
            vals.append(v)
    return vals


def violations(text: str, secrets: Iterable[str]) -> List[str]:
    """Why a body may not be sent; empty means it may."""
    out: List[str] = []
    for s in secrets:
        if s and len(s) >= MIN_SECRET_LEN and s in text:
            out.append("body contains a credential value")        # never which
            break
    for rx in FORBIDDEN_WORDS:
        if rx.search(text):
            out.append(f"body contains {rx.pattern!r} (G1-CERT: screened, not compliant)")
    if WITHHELD_SHAPE.search(text):
        out.append("body carries a strategy figure shape (metric gate: no published metric here)")
    return out


def _cut(text: str) -> str:
    if len(text) <= MAX_LEN:
        return text
    return text[: MAX_LEN - len(TRUNCATION_MARK)] + TRUNCATION_MARK


def render_alert(*, tier: str, title: str, lines: Sequence[str], source: str, key: str,
                 data_day: str, count: int = 1, escalated: bool = False) -> str:
    head = f"<b>{html.escape(tier)} {'ESCALATED ' if escalated else ''}{html.escape(title)}</b>"
    if count > 1:
        head += f" <i>(repeat {count})</i>"
    body = "\n".join(html.escape(str(l)) for l in lines if str(l).strip())
    tail = f"<i>source: {html.escape(source)} · day {html.escape(data_day)} · key {html.escape(key)}</i>"
    return _cut(f"{head}\n{body}\n{tail}")


def render_plain(candidate, *, data_day: str, count: int = 1, escalated: bool = False) -> str:
    """The phone copy (F129 / CL-539): what happened, what it means, what is his, in
    words from `wording.plain`. The key and the source stay on the outbox row."""
    from .wording import plain
    mark = {"P0": "URGENT", "P1": "ATTENTION"}.get(str(candidate.tier), str(candidate.tier))
    head = f"<b>{mark}{' — still not fixed' if escalated else ''}</b>"
    if count > 1:
        head += f" <i>(repeat {count})</i>"
    body = "\n".join(html.escape(str(l)) for l in plain(candidate) if str(l).strip())
    return _cut(f"{head}\n{body}\n<i>as of {html.escape(data_day)}</i>")


def render_resolved(*, key: str, tier: str, data_day: str) -> str:
    return _cut(f"<i>{html.escape(tier)} resolved: {html.escape(key)} is no longer on the record (day {html.escape(data_day)})</i>")


def render_digest(lines: Sequence[str], *, data_day: str) -> str:
    head = f"<b>AMOS digest — {html.escape(data_day)}</b>"
    body = "\n".join("• " + html.escape(str(l)) for l in lines)
    return _cut(f"{head}\n{body}")


def render_standing(lines: Sequence[str], *, data_day: str) -> str:
    """F285 / CL-1224 (R-CL1224-1, PROVISIONAL): the daily standing-incidents message, its own
    message as the activity section is, because the digest is already at Telegram's limit."""
    head = f"<b>AMOS standing incidents — {html.escape(data_day)}</b>"
    body = "\n".join("• " + html.escape(str(l)) for l in lines)
    return _cut(f"{head}\n{body}")


def render_activity(lines: Sequence[str], *, data_day: Optional[str]) -> str:
    """The activity section (F129, R-CL514-1), under the newest day any of its
    records carries; each line carries its own record's day (`activity.section`)."""
    head = f"<b>AMOS activity — newest record {html.escape(data_day or 'none')}</b>"
    body = "\n".join("• " + html.escape(str(l)) for l in lines)
    return _cut(f"{head}\n{body}")


def split_message(text: str, limit: int = MAX_LEN) -> List[str]:
    """A long reply as several messages, each within Telegram's limit, split
    at a line break where one exists; nothing is dropped (the ASK tier's
    answers; alerts are cut, never split)."""
    parts: List[str] = []
    rest = text
    while len(rest) > limit:
        cut = rest.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        parts.append(rest[:cut])
        rest = rest[cut:].lstrip("\n")
    parts.append(rest)
    return parts


def scrub(text: str, secrets: Iterable[str]) -> str:
    """For log lines and error strings: replace any secret value by a mark."""
    for s in secrets:
        if s:
            text = text.replace(s, "<secret>")
    return text
