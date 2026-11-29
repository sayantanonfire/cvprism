"""Headless Claude Code backend (ADR-007).

All LLM calls go through `run_json`. The command can be overridden with
CVPRISM_CLAUDE_CMD (used by tests and by users with a non-standard install).
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from typing import Any


class LLMUnavailable(RuntimeError):
    """claude CLI missing, not logged in, timed out, or returned unusable output."""


def claude_command() -> list[str] | None:
    env = os.environ.get("CVPRISM_CLAUDE_CMD")
    if env:
        parts = shlex.split(env, posix=(os.name != "nt"))
        parts = [p.strip('"') for p in parts]
        exe = shutil.which(parts[0]) or (parts[0] if os.path.isfile(parts[0]) else None)
        return [exe, *parts[1:]] if exe else None
    exe = shutil.which("claude")
    return [exe] if exe else None


def claude_version() -> str | None:
    cmd = claude_command()
    if not cmd:
        return None
    try:
        out = subprocess.run([*cmd, "--version"], capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


_JSON_OBJ = re.compile(r"\{.*\}", re.S)


def _extract(stdout: str) -> dict:
    try:
        env = json.loads(stdout)
    except json.JSONDecodeError as e:
        raise LLMUnavailable(f"claude returned non-JSON output: {stdout[:200]!r}") from e
    if env.get("is_error"):
        raise LLMUnavailable(f"claude reported an error: {str(env.get('result'))[:200]}")
    if isinstance(env.get("structured_output"), dict):
        return env["structured_output"]
    result = env.get("result")
    if isinstance(result, dict):
        return result
    if isinstance(result, str):
        m = _JSON_OBJ.search(result)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise LLMUnavailable("claude output did not contain a JSON object")


PRESETS = {
    "claude": {"backend": "claude"},
    "gemini": {"backend": "openai", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "api_key_env": "GEMINI_API_KEY"},
    "openai": {"backend": "openai", "base_url": "https://api.openai.com/v1", "api_key_env": "OPENAI_API_KEY"},
    "ollama": {"backend": "openai", "base_url": "http://localhost:11434/v1", "api_key_env": None},
    "lmstudio": {"backend": "openai", "base_url": "http://localhost:1234/v1", "api_key_env": None},
    "openrouter": {"backend": "openai", "base_url": "https://openrouter.ai/api/v1", "api_key_env": "OPENROUTER_API_KEY"},
    "command": {"backend": "command"},
}
CLAUDE_MODEL_ALIASES = {"haiku", "sonnet", "opus"}


def _settings() -> dict:
    try:
        from . import config

        return dict(config.load_device().get("extraction") or {})
    except Exception:  # noqa: BLE001 - not set up yet: defaults
        return {}


def backend_name() -> str:
    return os.environ.get("CVPRISM_LLM_BACKEND") or _settings().get("backend") or "claude"


def _schema_instruction(schema: dict) -> str:
    return ("Reply with ONLY a JSON object (no prose) that matches this JSON Schema:\n"
            + json.dumps(schema, separators=(",", ":")))


def _json_from_text(text: str, who: str) -> dict:
    m = _JSON_OBJ.search(text or "")
    if m:
        try:
            v = json.loads(m.group(0))
            if isinstance(v, dict):
                return v
        except json.JSONDecodeError:
            pass
    # the largest balanced object may be preceded by noise: try each line that looks like JSON
    for line in reversed((text or "").splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    raise LLMUnavailable(f"{who} output did not contain a JSON object")


def _run_openai(prompt: str, schema: dict, model: str | None, timeout: int, s: dict) -> dict:
    import urllib.error
    import urllib.request

    base = (os.environ.get("CVPRISM_LLM_BASE_URL") or s.get("base_url") or PRESETS["ollama"]["base_url"]).rstrip("/")
    model = model if model and model not in CLAUDE_MODEL_ALIASES else s.get("model")
    if not model or model in CLAUDE_MODEL_ALIASES:
        raise LLMUnavailable("set a model for this AI: cvprism ai use <provider> --model <name>")
    headers = {"Content-Type": "application/json"}
    key_env = s.get("api_key_env")
    if key_env:
        key = os.environ.get(key_env)
        if not key:
            raise LLMUnavailable(f"environment variable {key_env} is not set (your API key is read from it, "
                                 f"never stored)")
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": model, "temperature": 0, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": _schema_instruction(schema)},
                         {"role": "user", "content": prompt}]}
    req = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise LLMUnavailable(f"{base} answered {e.code}: {e.read().decode('utf-8', 'replace')[:200]}") from e
    except (OSError, ValueError) as e:
        raise LLMUnavailable(f"{base} unreachable: {e}") from e
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise LLMUnavailable("unexpected response shape from the AI endpoint") from e
    return _json_from_text(content, model)


def _run_command(prompt: str, schema: dict, timeout: int, s: dict) -> dict:
    import shlex

    raw = os.environ.get("CVPRISM_LLM_COMMAND") or s.get("command")
    if not raw:
        raise LLMUnavailable("no command configured: cvprism ai use command --command \"gemini\"")
    parts = shlex.split(raw, posix=(os.name != "nt")) if isinstance(raw, str) else list(raw)
    parts = [p.strip('"') for p in parts]
    exe = shutil.which(parts[0]) or (parts[0] if os.path.isfile(parts[0]) else None)
    if not exe:
        raise LLMUnavailable(f"{parts[0]} not found")
    env = {**os.environ, "CVPRISM_EXTRACTING": "1"}
    try:
        proc = subprocess.run([exe, *parts[1:]], input=prompt + "\n\n" + _schema_instruction(schema),
                              capture_output=True, text=True, encoding="utf-8", timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise LLMUnavailable(str(e)) from e
    if proc.returncode != 0:
        raise LLMUnavailable(f"{parts[0]} exited {proc.returncode}: {(proc.stderr or proc.stdout)[:200]}")
    return _json_from_text(proc.stdout, parts[0])


def run_json(prompt: str, schema: dict, *, model: str | None = None, timeout: int = 120) -> dict[str, Any]:
    """Ask the configured AI for a JSON object. Backends: claude (CLI), openai (any OpenAI-compatible API:
    OpenAI, Gemini, Ollama, LM Studio, OpenRouter), command (any CLI reading stdin)."""
    name = backend_name()
    if name == "openai":
        return _run_openai(prompt, schema, model, timeout, _settings())
    if name == "command":
        return _run_command(prompt, schema, timeout, _settings())
    return _run_claude(prompt, schema, model=model, timeout=timeout)


def _run_claude(prompt: str, schema: dict, *, model: str | None = None, timeout: int = 120) -> dict[str, Any]:
    cmd = claude_command()
    if not cmd:
        raise LLMUnavailable("claude CLI not found on PATH")
    args = [
        *cmd, "-p",
        "--output-format", "json",
        "--tools", "",
        "--no-session-persistence",
        "--json-schema", json.dumps(schema, separators=(",", ":")),
    ]
    if model:
        args += ["--model", model]
    env = {**os.environ, "CVPRISM_EXTRACTING": "1"}  # recursion guard (ARCHITECTURE F9)
    try:
        proc = subprocess.run(
            args, input=prompt, capture_output=True, text=True, encoding="utf-8",
            timeout=timeout, env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise LLMUnavailable(str(e)) from e
    if proc.returncode != 0:
        raise LLMUnavailable(f"claude exited {proc.returncode}: {(proc.stderr or proc.stdout)[:200]}")
    return _extract(proc.stdout)
