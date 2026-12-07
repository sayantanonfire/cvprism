"""The career memory, the heart of cvprism: how big and fresh it is, whether every computer keeps it in sync,
and the context any AI (Claude, ChatGPT, Gemini, a local model) can read to write a CV or answer questions.

CVs are one thing made from the memory. The memory itself is the product, so the app shows its health first.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .. import paths

SIZES = {"short": 1500, "standard": 4000, "full": 12000}
SIZE_TEXT = {"short": "Short (about 1,500 tokens): fits any chat",
             "standard": "Standard (about 4,000 tokens): best for writing a CV",
             "full": "Full (about 12,000 tokens): everything, for long chats"}
STALE_DAYS = 3


def _state() -> Path:
    return paths.home() / "state" / "last_sync.json"


def record_sync(ok: bool = True) -> None:
    """Called by the sync engine after every run, so the app can say when the memory last synced."""
    f = _state()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "ok": ok}), encoding="utf-8")


def last_sync() -> datetime | None:
    try:
        at = json.loads(_state().read_text(encoding="utf-8"))["at"]
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except (OSError, ValueError, KeyError):
        return None


def helper_running() -> bool:
    """True when the background helper (`cvprism agent`) holds its lock."""
    from ..lock import AlreadyRunning, single_instance

    try:
        with single_instance(paths.home() / "agent.lock"):
            return False
    except AlreadyRunning:
        return True
    except OSError:
        return False


def _spawn() -> None:
    from ..install import service

    argv = service.default_argv()
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags, start_new_session=os.name != "nt", close_fds=True)


def enable_autostart() -> list[str]:
    """Start the background helper now and at every login. It captures work and syncs every few minutes."""
    from ..install import service

    log = service.execute(service.plan(service.current_os(), service.default_argv()))
    if not helper_running():
        _spawn()
    return log


def _days(t: datetime | None) -> int | None:
    return None if t is None else max(0, (datetime.now(timezone.utc) - t).days)


def health(cfg: dict) -> dict:
    """Plain facts about the memory, plus warnings that each come with something to do."""
    from ..compile.context import _load

    cards, _profile, _usage, _idx = _load(cfg)
    now = datetime.now(timezone.utc)
    times = []
    for c in cards:
        try:
            t = datetime.fromisoformat(c["t"].replace("Z", "+00:00"))
            times.append(t if t.tzinfo else t.replace(tzinfo=timezone.utc))
        except (KeyError, ValueError):
            continue
    skills = {s for c in cards for s in c.get("s") or []}
    recent = sum(1 for t in times if now - t <= timedelta(days=30))
    last_added = max(times) if times else None
    ls = last_sync()
    running = helper_running()
    connected = bool([a for a in cfg.get("adapters") or [] if a.get("type") != "local"])
    warnings = []
    if not running:
        warnings.append("Automatic updates are off: new work is only recorded when you add it, and computers only "
                        "sync when you press Sync now.")
    if connected and (ls is None or _days(ls) >= STALE_DAYS):
        warnings.append("Not synced yet." if ls is None else f"Last synced {_days(ls)} days ago.")
    if cards and last_added and _days(last_added) >= 30:
        warnings.append(f"Nothing new for {_days(last_added)} days. Add what you've done lately, so your memory "
                        "stays complete.")
    return {"achievements": len(cards), "skills": len(skills), "added_30d": recent,
            "last_added": last_added, "last_added_days": _days(last_added), "last_sync": ls,
            "last_sync_days": _days(ls), "helper_running": running, "connected": connected, "warnings": warnings}


def context(cfg: dict, size: str = "standard", jd_text: str | None = None):
    from ..compile.context import build_context

    return build_context(cfg, max_tokens=SIZES.get(size, SIZES["standard"]), jd_text=jd_text or None)


def ago(days: int | None, never: str = "never") -> str:
    if days is None:
        return never
    return "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago"
