"""Context ledger: a portable, chronological, token-budgeted career context for any AI; timeline; MCP."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

from typer.testing import CliRunner

from cvprism.cli import app
from cvprism.compile.context import build_context, compact_line, estimate_tokens
from tests.compile_fixtures import CARDS, PROFILE, make_fixture_vault
from tests.conftest import FIXTURES, ROOT

runner = CliRunner()
DAM = next(c for c in CARDS if c.get("ctx") == "client-x-dam")
MCP_CARD = next(c for c in CARDS if "mcp-server-development" in c["s"])


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


def test_compact_line_is_short_and_complete():
    import yaml

    from cvprism.compile.evidence import LinkIndex

    line = compact_line(MCP_CARD, yaml.safe_load(PROFILE), LinkIndex())
    assert line.startswith("2025-09 | L3 | ")
    assert "mcp-server-development" in line and MCP_CARD["id"] in line
    assert "public github.com/ashaverma/flood-copilot/commit/9fceb02" in line
    assert estimate_tokens(line) < 0.75 * estimate_tokens(json.dumps(MCP_CARD))
    dam = compact_line(DAM, yaml.safe_load(PROFILE), LinkIndex())
    assert "private repo" in dam and "client-x-dam" not in dam


def test_context_is_chronological_and_self_explaining(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    md = build_context(cfg, max_tokens=100_000).text
    assert md.startswith("# Career context: Asha Verma")
    assert "Use only these facts" in md and "L4 led" in md
    timeline = md.split("## Timeline", 1)[1]
    dates = re.findall(r"^(\d{4}-\d{2}) \|", timeline, re.M)
    assert dates == sorted(dates) and len(dates) == len(CARDS)
    growth = md.split("## Skill growth", 1)[1].split("##", 1)[0]
    assert "HEC-RAS" in growth and "→" in growth
    assert "client-x-dam" not in md
    assert "Senior Data Scientist, Acme Water" in md


def test_context_respects_token_budget(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    res = build_context(cfg, max_tokens=500)
    assert estimate_tokens(res.text) <= 500
    assert res.omitted > 0 and "not shown" in res.text


def test_context_for_jd_puts_relevant_lines_first_within_budget(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    jd = (FIXTURES / "jd" / "ml_engineer.txt").read_text(encoding="utf-8")
    res = build_context(cfg, max_tokens=700, jd_text=jd)
    tl = res.text.split("## Timeline", 1)[1]
    assert "mcp-server-development" in tl or "retrieval-augmented-generation" in tl
    assert "docker" not in tl.split("\n")[1:3]                      # low-relevance, low-depth card dropped first


def test_context_json_format(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    data = json.loads(build_context(cfg, fmt="json").text)
    assert data["person"] == "Asha Verma" and len(data["cards"]) == len(CARDS)
    assert {"id", "when", "depth", "skills", "text", "proof"} <= set(data["cards"][0])
    assert data["skills"]["hec-ras"]["hist"]


def test_context_cli_writes_file(home, tmp_path):
    make_fixture_vault(tmp_path)
    out = tmp_path / "ctx.md"
    o = cli("context", "--max-tokens", "1500", "--out", str(out))
    assert out.exists() and "tokens" in o


def test_timeline_cli(home, tmp_path):
    make_fixture_vault(tmp_path)
    out = cli("timeline")
    assert "2025" in out and "2019" in out
    out = cli("timeline", "--skill", "HEC-RAS")
    assert "HEC-RAS" in out and "L3" in out and "L4" in out


# ---- MCP server ------------------------------------------------------------------------------------------

def _mcp(env, *requests):
    p = subprocess.run([sys.executable, "-m", "cvprism", "mcp"], input="".join(json.dumps(r) + "\n" for r in requests),
                       capture_output=True, text=True, env=env, timeout=120, cwd=str(ROOT))
    return [json.loads(line) for line in p.stdout.splitlines() if line.strip()]


def test_mcp_server_speaks_json_rpc_over_stdio(home, tmp_path):
    make_fixture_vault(tmp_path)
    env = dict(os.environ)
    replies = _mcp(env,
                   {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t"}}},
                   {"jsonrpc": "2.0", "method": "notifications/initialized"},
                   {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                   {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "get_context", "arguments": {"max_tokens": 800}}},
                   {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "search_evidence", "arguments": {"query": "HEC-RAS", "limit": 3}}},
                   {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "skill_history", "arguments": {"skill": "hec-ras"}}},
                   {"jsonrpc": "2.0", "id": 6, "method": "nope"})
    by_id = {r.get("id"): r for r in replies}
    assert by_id[1]["result"]["serverInfo"]["name"] == "cvprism"
    names = {t["name"] for t in by_id[2]["result"]["tools"]}
    assert {"get_context", "search_evidence", "skill_history", "timeline", "build_cv"} <= names
    assert "Career context" in by_id[3]["result"]["content"][0]["text"]
    assert "HEC-RAS" in by_id[4]["result"]["content"][0]["text"] or "hec-ras" in by_id[4]["result"]["content"][0]["text"]
    assert "L4" in by_id[5]["result"]["content"][0]["text"]
    assert by_id[6]["error"]["code"] == -32601
    assert None not in by_id                                      # notifications get no reply
