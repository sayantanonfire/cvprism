"""Any AI, not only Claude (ADR-020): OpenAI-compatible API (OpenAI, Gemini, Ollama, LM Studio) and any CLI."""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from typer.testing import CliRunner

from cvprism import config, llm
from cvprism.cli import app

runner = CliRunner()
SCHEMA = {"type": "object", "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}


@pytest.fixture
def fake_openai(monkeypatch):
    seen = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):  # noqa: N802
            seen["path"] = self.path
            seen["auth"] = self.headers.get("Authorization")
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            out = json.dumps({"choices": [{"message": {"role": "assistant",
                                                       "content": 'Sure:\n```json\n{"ok": true}\n```'}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1", seen
    srv.shutdown()


def test_openai_compatible_backend(home, device, fake_openai, monkeypatch):
    base, seen = fake_openai
    monkeypatch.setenv("TEST_KEY", "sk-test-123")
    cfg = config.load_device()
    cfg["extraction"].update({"backend": "openai", "base_url": base, "model": "gemini-x", "api_key_env": "TEST_KEY"})
    config.save_device(cfg)
    assert llm.run_json("say ok", SCHEMA) == {"ok": True}
    assert seen["path"] == "/v1/chat/completions"
    assert seen["auth"] == "Bearer sk-test-123"
    assert seen["body"]["model"] == "gemini-x"
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert "JSON Schema" in seen["body"]["messages"][0]["content"]


def test_api_key_never_stored_in_config(home, device):
    res = runner.invoke(app, ["ai", "use", "gemini", "--model", "gemini-x"])
    assert res.exit_code == 0, res.output
    text = (home / "device.yaml").read_text(encoding="utf-8")
    assert "GEMINI_API_KEY" in text and "sk-" not in text
    ex = config.load_device()["extraction"]
    assert ex["backend"] == "openai" and "generativelanguage.googleapis.com" in ex["base_url"]


def test_ollama_preset_needs_no_key(home, device):
    res = runner.invoke(app, ["ai", "use", "ollama", "--model", "llama3.1"])
    assert res.exit_code == 0, res.output
    ex = config.load_device()["extraction"]
    assert ex["base_url"] == "http://localhost:11434/v1" and not ex.get("api_key_env")


def test_command_backend_reads_stdin_and_parses_json(home, device, tmp_path):
    script = tmp_path / "anyai.py"
    script.write_text("import sys\nd=sys.stdin.read()\nprint('noise before', 'JSON Schema' in d)\nprint('{\"ok\": true}')\n",
                      encoding="utf-8")
    res = runner.invoke(app, ["ai", "use", "command", "--command", f"{sys.executable} {script}"])
    assert res.exit_code == 0, res.output
    assert llm.run_json("hello", SCHEMA) == {"ok": True}


def test_env_override_beats_config(home, device, monkeypatch, fake_claude):
    fake_claude(json.dumps({"type": "result", "structured_output": {"ok": True}}))
    cfg = config.load_device()
    cfg["extraction"]["backend"] = "openai"
    config.save_device(cfg)
    monkeypatch.setenv("CVPRISM_LLM_BACKEND", "claude")
    assert llm.run_json("x", SCHEMA) == {"ok": True}


def test_unreachable_backend_is_unavailable_not_a_crash(home, device):
    cfg = config.load_device()
    cfg["extraction"].update({"backend": "openai", "base_url": "http://127.0.0.1:9/v1", "model": "m"})
    config.save_device(cfg)
    with pytest.raises(llm.LLMUnavailable):
        llm.run_json("x", SCHEMA, timeout=3)


def test_ai_status_shows_backend(home, device):
    runner.invoke(app, ["ai", "use", "ollama", "--model", "llama3.1"])
    res = runner.invoke(app, ["ai", "status"])
    assert "openai-compatible" in res.output and "llama3.1" in res.output
