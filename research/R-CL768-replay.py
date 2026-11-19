"""R-CL768 replay: how often this estate's shell calls lead a simple command with a WRAPPER, and what
`shell_law.judge` makes of each such call (research/R-CL768-wrapped-forms.md, section 4).

Input: every Claude Code transcript under the given folders (one JSON object per line; a shell call is an
assistant `tool_use` block named Bash or PowerShell with `input.command`). Output (JSON on stdout): the call
count, the segment count, per wrapper the segments it leads, and, for every call one of whose segments is led
by a wrapper, the rules `judge` matched. Run it once on the code before the fix and once after, and diff the
two outputs: a call whose matches differ is a judgement the fix moved.

    py -3.14 research/R-CL768-replay.py OUT.json LIVE FOLDER [FOLDER ...]

The live root is passed as `live` to `judge`, so a git form reads as the live tree's wherever the transcript's
own cwd is unknown (the same reading R-CL763-replay.py used). Read-only: it opens transcripts and writes OUT.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.governance import shell_law as SL            # noqa: E402

#: The candidate wrappers counted, chosen a priori as the POSIX, GNU coreutils, util-linux, sudo and Windows
#: programs whose job is to run ANOTHER command named among their arguments. Counted whether or not the code
#: unwraps them, so the table shows what the estate actually types.
CANDIDATES = {"timeout", "env", "sudo", "nice", "time", "nohup", "exec", "command", "stdbuf", "ionice", "xargs",
              "watch", "strace", "setsid", "flock", "chrt", "taskset", "unbuffer", "runas", "start",
              "start-process", "saps", "call", "builtin", "doas", "chroot", "nsenter", "script", "winpty"}


def _calls(folder: Path):
    for f in sorted(folder.glob("*.jsonl")):
        try:
            fh = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"tool_use"' not in line or '"command"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                msg = ev.get("message") or {}
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Bash", "PowerShell"):
                        cmd = (b.get("input") or {}).get("command")
                        if isinstance(cmd, str):
                            yield f.name, ev.get("timestamp"), ev.get("cwd"), cmd


def _lead(toks):
    """The first token that is not an environment assignment, lower-cased, or None."""
    for t in toks:
        if not SL._ENV_ASSIGN.match(t):
            return SL._base(t)
    return None


def main(out_path, live, *folders):
    seen = set()
    n_calls = n_segs = 0
    led = collections.Counter()
    wrapped = []
    for folder in folders:
        for fname, at, cwd, cmd in _calls(Path(folder)):
            key = hashlib.sha256((fname + (at or "") + cmd).encode("utf-8", "replace")).hexdigest()
            if key in seen:                      # a transcript can repeat a block (resume, compaction copy)
                continue
            seen.add(key)
            n_calls += 1
            leads = []
            for _sep, seg in SL._segments(SL._without_bodies(cmd)):
                n_segs += 1
                lead = _lead(SL._tokens(seg) or seg.split())
                if lead in CANDIDATES:
                    led[lead] += 1
                    leads.append(lead)
            if leads:
                j = SL.judge(cmd, cwd or live, live=live)
                wrapped.append({"key": key[:16], "file": fname[:8], "at": at, "leads": leads,
                                "rules": sorted(m.rule for m in j.matches), "cmd": cmd[:240]})
    out = {"calls": n_calls, "segments": n_segs, "led_by": dict(led.most_common()),
           "wrapped_calls": len(wrapped), "wrapped": wrapped}
    Path(out_path).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "wrapped"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *sys.argv[3:])
