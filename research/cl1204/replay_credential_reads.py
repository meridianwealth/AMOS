"""CL-1204 step 1: how often do estate sessions read a credential, and by which form?

Replays every tool call in the estate's Claude Code transcripts (~/.claude/projects/C--dev-AdaptiveApex*,
and the OneDrive-era folder) and classes each call that names a credential store or a credential variable.

S11 ("Never log credentials"): this script never opens a credential file and never prints a command
whole. A sample line keeps at most 160 characters, and any run of 20 or more letters, digits, '+', '/',
'_' or '-' inside it is masked, so a key typed into a command does not reach the output.

Run:  py -3.14 research/cl1204/replay_credential_reads.py   (prints only; the first, crude pass)
Output: a JSON summary (counts by tool, form, store, project, month) and up to 40 masked samples per form.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.expanduser("~"), ".claude", "projects")
FOLDERS = sorted(glob.glob(os.path.join(ROOT, "C--dev-AdaptiveApex*"))
                 + glob.glob(os.path.join(ROOT, "c--Users-info-OneDrive-Desktop-AdaptiveApex*")))

#: credential stores, by the path's last part
STORE = re.compile(r"(?i)(?:^|[\\/\s'\"=:(])(\.env(?:\.[A-Za-z0-9_-]+)?|\.credentials\.json|credentials\.json"
                   r"|secrets?\.(?:json|ya?ml|toml|txt)|id_rsa|id_ed25519|[\w-]+\.pem|[\w-]+\.pfx)(?=$|[\\/\s'\";)|,])")
#: the estate's credential variable names (read from .env's NAMES by the R06 audit, 2026-12-09; values never)
VARS = ("IBKR_USER", "IBKR_PASS", "KRAKEN_API_KEY", "KRAKEN_API_SECRET", "COINBASE_KEY", "COINBASE_SECRET",
        "EODHD_API_KEY", "TELEGRAM_BOT_TOKEN", "ANTHROPIC_API_KEY")
VAR = re.compile(r"\b(" + "|".join(VARS) + r")\b")
#: whole-environment dumps
DUMP = re.compile(r"(?i)(?:^|[;&|\n(]\s*)(printenv|env|set|export\s+-p|declare\s+-x)\s*(?:$|[;&|\n)])"
                  r"|(?i:\b(?:get-childitem|gci|dir|ls)\s+env:)|\[(?:System\.)?Environment\]::GetEnvironmentVariables")
SAFE_STORE = re.compile(r"(?i)\.env\.(example|sample|template|dist)$")
#: how a shell call treats a named store
REVEAL = re.compile(r"(?i)\b(cat|type|gc|get-content|head|tail|less|more|sed|awk|grep|rg|select-string|sls|"
                    r"findstr|strings|xxd|od|base64|certutil|copy|cp|curl|iwr|invoke-webrequest|python|py|"
                    r"open\(|read_text|load_dotenv|dotenv_values)\b")
EXIST = re.compile(r"(?i)\b(test-path|ls|dir|get-item|gi|stat|wc|git\s+(?:status|check-ignore|ls-files|log))\b")
MASK = re.compile(r"[A-Za-z0-9+/_-]{20,}|-?\d{8,}")


def masked(text: str) -> str:
    one = " ".join(str(text).split())[:160]
    return MASK.sub(lambda m: m.group(0)[:4] + "***", one)


def classify(tool: str, inp: dict):
    """(form, store_or_var) or None. Forms: read_tool (Read/Grep/Glob on a store), shell_reveal (a shell
    command naming a store with a reader), shell_exist (names a store, existence or listing only),
    shell_other (names a store, neither), var_read (names a credential variable), env_dump."""
    if tool in ("Read", "NotebookRead"):
        p = str(inp.get("file_path") or "")
        m = STORE.search(" " + p.replace("\\", "/") + " ")
        if m and not SAFE_STORE.search(m.group(1)):
            return "read_tool", m.group(1)
        return None
    if tool in ("Grep", "Glob"):
        p = " ".join(str(inp.get(k) or "") for k in ("path", "glob", "pattern"))
        m = STORE.search(" " + p.replace("\\", "/") + " ")
        if m and not SAFE_STORE.search(m.group(1)):
            return "read_tool", m.group(1)
        return None
    if tool not in ("Bash", "PowerShell"):
        return None
    cmd = str(inp.get("command") or "")
    m = STORE.search(" " + cmd + " ")
    if m and not SAFE_STORE.search(m.group(1)):
        if REVEAL.search(cmd):
            return "shell_reveal", m.group(1)
        if EXIST.search(cmd):
            return "shell_exist", m.group(1)
        return "shell_other", m.group(1)
    v = VAR.search(cmd)
    if v:
        return "var_read", v.group(1)
    if DUMP.search(cmd):
        return "env_dump", "environment"
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    a = ap.parse_args(argv)
    calls = collections.Counter()
    hits = collections.Counter()
    by_store = collections.Counter()
    by_proj = collections.Counter()
    by_month = collections.Counter()
    samples = collections.defaultdict(list)
    files = 0
    for folder in FOLDERS:
        for path in glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True):
            files += 1
            try:
                fh = open(path, encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for line in fh:
                    if '"tool_use"' not in line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    msg = row.get("message") or {}
                    content = msg.get("content") if isinstance(msg, dict) else None
                    if not isinstance(content, list):
                        continue
                    for b in content:
                        if not isinstance(b, dict) or b.get("type") != "tool_use":
                            continue
                        tool, inp = b.get("name"), b.get("input") or {}
                        calls[tool] += 1
                        c = classify(tool, inp if isinstance(inp, dict) else {})
                        if not c:
                            continue
                        form, what = c
                        hits[(tool, form)] += 1
                        by_store[(form, what)] += 1
                        by_proj[os.path.basename(folder)] += 1
                        by_month[str(row.get("timestamp") or "")[:7]] += 1
                        if len(samples[form]) < 40:
                            text = inp.get("command") or inp.get("file_path") or inp.get("path") or ""
                            samples[form].append({"at": str(row.get("timestamp") or "")[:19],
                                                  "project": os.path.basename(folder)[16:], "tool": tool,
                                                  "store": what, "masked": masked(text)})
    out = {"files": files, "folders": len(FOLDERS),
           "calls_by_tool": dict(calls.most_common()),
           "hits_by_tool_form": {f"{t}|{f}": n for (t, f), n in hits.most_common()},
           "hits_by_form_store": {f"{f}|{s}": n for (f, s), n in by_store.most_common()},
           "hits_by_project": dict(by_proj.most_common()),
           "hits_by_month": dict(sorted(by_month.items())),
           "samples": samples}
    print(json.dumps({k: v for k, v in out.items() if k != "samples"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
