"""Vendor adapters GENERATED from the agent role registry (F149 / CL-616) — never hand-edited.

One source (`adaptive_apex/governance/agent_roles.py`), four renderings:

  claude        a subagent file per role, in the frontmatter the Claude Code docs specify (name,
                description, tools, disallowedTools, model, permissionMode) — for `.claude/agents/`, which
                this module NEVER writes: a file there is picked up by every running session "within a few
                seconds" (sub-agents docs), so placing it is Hussain's act (addendum 980 precedent)
  claude-json   one JSON object for `claude --agents <file>`, which defines the roles for THAT run only
                (CLI reference): the route that needs no shared-settings write
  codex         a Markdown SECTION for Codex's AGENTS.md, to be imported or pasted by its owner; the
                hand-written AGENTS.md is never overwritten
  local         a runner config per role for a local or hybrid model: the system prompt, the tool list,
                and the model as `null` until one is qualified

Every rendering carries a STAMP: the generator's name and the sha256 of the registry content it was
rendered from. `check` re-renders and names a file that differs (a hand edit) or is stale (the registry
moved). `write` refuses a target that exists without the stamp (it would overwrite a hand-written file)
and refuses any path under a `.claude` directory.

The `model` a Claude rendering carries is the role's QUALIFIED exact id when one exists, else the
literal `inherit` with an UNQUALIFIED comment: the registry never names a model it has not measured.
"""
from __future__ import annotations

import hashlib
import json
import os
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.governance import agent_roles as AR

GENERATOR = "tools/agent_roles.py render"
STAMP_KEY = "GENERATED-FRO" "M-AGENT-ROLES"  # split (CL-727): no source line carries the whole label
VENDORS: Tuple[str, ...] = ("claude", "claude-json", "codex", "local")

#: Claude Code tool names per abstract tool. `shell` is two tools on Windows (the ask tier's plants of
#: 2026-10-03 showed PowerShell is a tool of its own), so a role without `shell` denies both.
CLAUDE_TOOL: Dict[str, Tuple[str, ...]] = {
    "read": ("Read",), "search": ("Grep",), "list": ("Glob",),
    "write": ("Write",), "edit": ("Edit",), "shell": ("Bash", "PowerShell"),
    "notebook": ("NotebookEdit",), "web": ("WebFetch", "WebSearch"), "spawn_agent": ("Agent",),
}


def registry_digest(roles: Optional[Dict[str, AR.AgentRole]] = None) -> str:
    from dataclasses import asdict
    roles = AR.ROLES if roles is None else roles
    blob = json.dumps({k: asdict(v) for k, v in sorted(roles.items())}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def claude_tools(role: AR.AgentRole) -> Tuple[List[str], List[str]]:
    allowed = [t for a in role.tools for t in CLAUDE_TOOL[a]]
    denied = [t for a in AR.ALL_TOOLS if a not in role.tools for t in CLAUDE_TOOL[a]]
    return allowed, denied


def qualified_model(role: AR.AgentRole,
                    quals: Sequence[AR.Qualification] = AR.QUALIFICATIONS) -> Optional[str]:
    """The exact id the newest PASSING replay of this role was recorded on, or None."""
    ok = [q for q in quals if q.agent_role == role.agent_role and q.replay_id == role.replay
          and AR.is_exact_model_id(q.model_id)]
    ok.sort(key=lambda q: (q.on, q.evidence))
    for q in reversed(ok):
        try:
            return AR.assign(role.agent_role, q.model_id, quals).model_id
        except AR.RoleRefused:
            continue
    return None


def _shell_line(role: AR.AgentRole) -> str:
    """A read-only role's narrowed shell reads "read-only"; a WRITING role's is narrowed to its own routes
    (CL-616 role 7, a7cd2855), and calling it read-only would put a falsehood in its rendered file."""
    kind = "narrowed to its own routes" if role.writes else "read-only"
    return f"shell {kind}: {'; '.join(role.shell_commands)} (ruling {role.shell_ruling.split(':', 1)[0]})"


def _stamp(digest: str) -> str:
    return f"{STAMP_KEY} {digest} by {GENERATOR} — do not hand-edit; change the registry and re-render"


def render_claude(role: AR.AgentRole, digest: str,
                  quals: Sequence[AR.Qualification] = AR.QUALIFICATIONS) -> str:
    allowed, denied = claude_tools(role)
    model = qualified_model(role, quals)
    lines = ["---", f"name: {role.agent_role.replace('_', '-')}",
             f"description: {json.dumps(role.purpose)}",
             f"tools: {', '.join(allowed)}",
             f"disallowedTools: {', '.join(denied)}",
             f"model: {model or 'inherit'}",
             "permissionMode: dontAsk",
             "---",
             f"<!-- {_stamp(digest)} -->",
             f"<!-- tier {role.tier}; status {role.status}; ruling {role.ruling}; "
             f"model {'QUALIFIED ' + model if model else 'UNQUALIFIED: no exact model has passed ' + role.replay} -->"]
    if role.shell_commands:
        # The tool names cannot narrow a shell; the narrowing is printed beside them (CL-616 role 3, e7e94174).
        lines.append(f"<!-- {_shell_line(role)} -->")
    lines += ["", role.brief, ""]
    return "\n".join(lines)


def render_claude_json(roles: Dict[str, AR.AgentRole], digest: str,
                       quals: Sequence[AR.Qualification] = AR.QUALIFICATIONS) -> str:
    out = {"_stamp": _stamp(digest)}
    for k, r in sorted(roles.items()):
        allowed, denied = claude_tools(r)
        model = qualified_model(r, quals)
        d = {"description": r.purpose, "prompt": r.brief, "tools": allowed,
             "disallowedTools": denied, "permissionMode": "dontAsk"}
        if model:
            d["model"] = model
        out[k.replace("_", "-")] = d
    return json.dumps(out, indent=1, sort_keys=True) + "\n"


def render_codex(roles: Dict[str, AR.AgentRole], digest: str) -> str:
    lines = [f"<!-- {_stamp(digest)} -->", "", "## Agent roles (generated)", "",
             "Each role below is defined in `adaptive_apex/governance/agent_roles.py`. Enforcement is the "
             "estate's Python routes, which bind every agent regardless of vendor or model (ARCH-06 "
             "section 28.F). A role's authority and tier read PROVISIONAL until Hussain rules them.", ""]
    for k, r in sorted(roles.items()):
        lines += [f"### {k}", "",
                  f"- Purpose: {r.purpose}",
                  f"- Tier: {r.tier}; status: {r.status}",
                  f"- May write: {', '.join(r.writes) or 'nothing (read-only)'}",
                  f"- Routes: {', '.join(r.routes) or 'none'}",
                  f"- Tools: {', '.join(r.tools)}; never: {', '.join(t for t in AR.ALL_TOOLS if t not in r.tools)}",
                  f"- HALT classes it never acts in: {', '.join(r.halt)}"]
        if r.shell_commands:
            lines += [f"- {_shell_line(r)}"]
        lines += [
                  f"- Runner: {r.runner}; qualifying replay: {r.replay}",
                  "", "Instruction:", "", "> " + r.brief.replace("\n", "\n> "), ""]
    return "\n".join(lines)


def render_local(role: AR.AgentRole, digest: str,
                 quals: Sequence[AR.Qualification] = AR.QUALIFICATIONS) -> str:
    cfg = {"_stamp": _stamp(digest), "agent_role": role.agent_role, "tier": role.tier,
           "status": role.status, "system_prompt": role.brief, "tools": list(role.tools),
           "forbidden_tools": [t for t in AR.ALL_TOOLS if t not in role.tools],
           "runner": role.runner, "qualifying_replay": role.replay,
           "shell_commands": list(role.shell_commands),
           "model": qualified_model(role, quals)}
    return json.dumps(cfg, indent=1, sort_keys=True) + "\n"


def render_all(vendor: str, roles: Optional[Dict[str, AR.AgentRole]] = None,
               quals: Sequence[AR.Qualification] = AR.QUALIFICATIONS,
               only: Sequence[str] = ()) -> Dict[str, str]:
    """{relative file name: content} for one vendor. `only` renders just those roles (CL-616 role 4: the
    research leg is called by name from ONE definition file); the stamp's digest is still the WHOLE
    registry's, so `check` reads a file stale whenever any role moves."""
    roles = AR.ROLES if roles is None else roles
    for r in roles.values():
        bad = AR.validate(r)
        if bad:
            raise AR.RoleRefused(f"{r.agent_role}: " + "; ".join(bad))
    d = registry_digest(roles)
    if only:
        unknown = [k for k in only if k not in roles]
        if unknown:
            raise AR.RoleRefused(f"no defined agent role {unknown}")
        if vendor in ("claude-json", "codex"):
            raise AR.RoleRefused(f"--role renders one file per role; vendor {vendor} renders one file for all")
        roles = {k: roles[k] for k in only}
    if vendor == "claude":
        return {f"{k.replace('_', '-')}.md": render_claude(r, d, quals) for k, r in sorted(roles.items())}
    if vendor == "claude-json":
        return {"agent_roles.claude.json": render_claude_json(roles, d, quals)}
    if vendor == "codex":
        return {"AGENTS.roles.md": render_codex(roles, d)}
    if vendor == "local":
        return {f"{k}.local.json": render_local(r, d, quals) for k, r in sorted(roles.items())}
    raise ValueError(f"vendor must be one of {VENDORS}")


def _under_claude_dir(path: str) -> bool:
    parts = os.path.normpath(os.path.abspath(path)).replace("\\", "/").lower().split("/")
    return ".claude" in parts


def check(out_dir: str, vendor: str, **kw) -> List[str]:
    """Every way the files in `out_dir` differ from a fresh rendering (empty when they match)."""
    want = render_all(vendor, **kw)
    bad: List[str] = []
    for name, text in sorted(want.items()):
        p = os.path.join(out_dir, name)
        if not os.path.exists(p):
            bad.append(f"MISSING {name}")
            continue
        with open(p, encoding="utf-8", newline="") as fh:
            have = fh.read().replace("\r\n", "\n")
        if have != text:
            stale = STAMP_KEY in have and _stamp(registry_digest(kw.get("roles"))) not in have
            bad.append(f"{'STALE' if stale else 'DIFFERS'} {name}"
                       + (" (rendered from an older registry)" if stale else " (hand-edited)"))
    return bad


def write(out_dir: str, vendor: str, **kw) -> List[str]:
    """Write one vendor's rendering into `out_dir`; returns the paths written."""
    if _under_claude_dir(out_dir):
        raise AR.RoleRefused("refused: a path under .claude/ is live for every running session at once; "
                             "placing a role there is Hussain's act at the terminal (addendum 980)")
    files = render_all(vendor, **kw)
    for name in files:
        p = os.path.join(out_dir, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="replace") as fh:
                if STAMP_KEY not in fh.read():
                    raise AR.RoleRefused(f"refused: {p} exists and was not generated (no {STAMP_KEY} stamp)")
    os.makedirs(out_dir, exist_ok=True)
    from adaptive_apex.runtime.durable_replace import write_text
    written = []
    for name, text in sorted(files.items()):
        p = os.path.join(out_dir, name)
        write_text(p, text, newline="\n")
        written.append(p)
    return written
