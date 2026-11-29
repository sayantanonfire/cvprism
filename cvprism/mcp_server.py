"""`cvprism mcp`: a Model Context Protocol server over stdio (JSON-RPC 2.0, one message per line).

Lets any MCP-capable assistant (Claude Code, Codex CLI, Gemini CLI, ...) read your evidence ledger and build
CVs. Stdlib only; never writes anything but protocol messages to stdout.
"""
from __future__ import annotations

import json
import sys
import traceback

from . import __version__, config

TOOLS = [
    {"name": "get_context",
     "description": "Compact, chronological career context (evidence lines + skill growth), fitted to a token budget. "
                    "Optionally focused on a role id or a pasted job description. Use only these facts; cite card ids.",
     "inputSchema": {"type": "object", "properties": {
         "max_tokens": {"type": "integer", "minimum": 200, "default": 4000},
         "role": {"type": "string"}, "job_description": {"type": "string"},
         "since": {"type": "string", "description": "YYYY or YYYY-MM"}}}},
    {"name": "search_evidence",
     "description": "Find evidence cards whose text or skills match the query words.",
     "inputSchema": {"type": "object", "required": ["query"], "properties": {
         "query": {"type": "string"}, "limit": {"type": "integer", "default": 10}}}},
    {"name": "skill_history",
     "description": "How one skill grew over time: depth milestones with dates and every supporting card.",
     "inputSchema": {"type": "object", "required": ["skill"], "properties": {"skill": {"type": "string"}}}},
    {"name": "timeline",
     "description": "Year-by-year summary of all evidence, oldest first.",
     "inputSchema": {"type": "object", "properties": {"since": {"type": "string"}}}},
    {"name": "build_cv",
     "description": "Build a CV on the hub for a role or a pasted job description. Returns output folder, ATS "
                    "summary and gap report. Uses card text unless use_ai is true.",
     "inputSchema": {"type": "object", "properties": {
         "role": {"type": "string"}, "job_description": {"type": "string"},
         "formats": {"type": "array", "items": {"enum": ["pdf", "docx", "md"]}},
         "use_ai": {"type": "boolean", "default": False}}}},
]


def _text(s: str, error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": s}], "isError": error}


def _call(name: str, args: dict) -> dict:
    from .compile.context import build_context, skill_history_text, timeline_text

    cfg = config.load_device()
    if name == "get_context":
        r = build_context(cfg, max_tokens=int(args.get("max_tokens") or 4000), role=args.get("role"),
                          jd_text=args.get("job_description"), since=args.get("since"))
        return _text(r.text)
    if name == "search_evidence":
        from .compile.context import _load, compact_line
        from .hub.registry import work_time

        cards, profile, _u, index = _load(cfg)
        words = [w.lower() for w in str(args.get("query", "")).split() if w.strip()]
        hits = [c for c in cards if all(w in (c["txt"] + " " + " ".join(c["s"])).lower().replace("-", " ")
                                        or w in " ".join(c["s"]) for w in words)]
        hits = sorted(hits, key=lambda c: work_time(c), reverse=True)[: int(args.get("limit") or 10)]
        return _text("\n".join(compact_line(c, profile, index) for c in hits) or "No matching evidence.")
    if name == "skill_history":
        return _text(skill_history_text(cfg, str(args["skill"])))
    if name == "timeline":
        return _text(timeline_text(cfg, args.get("since")))
    if name == "build_cv":
        from pathlib import Path

        from .compile.build import build_cv
        from .compile.jd import build_for_jd

        fmts = args.get("formats") or ["pdf", "docx", "md"]
        if args.get("job_description"):
            v = Path(cfg["vault_path"])
            (v / "build" / "_postings").mkdir(parents=True, exist_ok=True)
            jd = v / "build" / "_postings" / "from-mcp.txt"
            jd.write_text(args["job_description"], encoding="utf-8")
            res = build_for_jd(cfg, str(jd), use_llm=bool(args.get("use_ai")), formats=fmts, base_role=args.get("role"))
        elif args.get("role"):
            res = build_cv(cfg, args["role"], use_llm=bool(args.get("use_ai")), formats=fmts)
        else:
            return _text("Give a role or a job_description.", True)
        extra = ""
        for f in ("ats.md", "gaps.md"):
            if (res.out_dir / f).exists():
                extra += "\n\n" + (res.out_dir / f).read_text(encoding="utf-8")
        return _text("\n".join(res.log) + f"\noutput: {res.out_dir}" + extra)
    raise KeyError(name)


def handle(msg: dict) -> dict | None:
    mid = msg.get("id")
    method = msg.get("method")
    if mid is None:  # notification
        return None
    try:
        if method == "initialize":
            pv = (msg.get("params") or {}).get("protocolVersion") or "2025-06-18"
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": pv, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "cvprism", "version": __version__},
                "instructions": "Career evidence ledger. Call get_context first; cite card ids; never invent facts."}}
        if method == "ping":
            return {"jsonrpc": "2.0", "id": mid, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
        if method == "tools/call":
            p = msg.get("params") or {}
            try:
                return {"jsonrpc": "2.0", "id": mid, "result": _call(p.get("name", ""), p.get("arguments") or {})}
            except KeyError:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {p.get('name')}"}}
            except Exception as e:  # noqa: BLE001 - report tool failures to the client, keep serving
                return {"jsonrpc": "2.0", "id": mid, "result": _text(f"{type(e).__name__}: {e}", True)}
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    except Exception as e:  # noqa: BLE001
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}


def serve(stdin=None, stdout=None) -> None:
    if stdin is None:
        stdin = sys.stdin
        if hasattr(stdin, "reconfigure"):
            stdin.reconfigure(encoding="utf-8")  # MCP messages are UTF-8 (Windows pipes default to cp1252)
    if stdout is None:
        stdout = sys.stdout
        if hasattr(stdout, "reconfigure"):
            stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            stdout.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                     "error": {"code": -32700, "message": "parse error"}}) + "\n")
            stdout.flush()
            continue
        reply = handle(msg)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


if __name__ == "__main__":  # pragma: no cover
    try:
        serve()
    except KeyboardInterrupt:
        pass
    except Exception:  # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
