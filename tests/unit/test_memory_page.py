"""The career memory comes first: its health, regular sync, and use with any AI."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from cvprism import paths
from cvprism.app import memory
from cvprism.app.server import AppServer
from cvprism.sync.engine import sync
from tests.compile_fixtures import make_fixture_vault
from tests.unit.test_app import Client


def test_sync_records_when_it_last_ran(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    assert memory.last_sync() is None
    sync(cfg)
    got = memory.last_sync()
    assert got is not None and (datetime.now(timezone.utc) - got) < timedelta(minutes=1)


def test_health_counts_growth_and_flags_stale_sync(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    cfg["adapters"] = [*cfg.get("adapters", []), {"type": "gdrive", "enabled": True, "name": "gdrive",
                                                   "path": str(tmp_path)}]
    old = (datetime.now(timezone.utc) - timedelta(days=9)).isoformat()
    (paths.home() / "state").mkdir(parents=True, exist_ok=True)
    (paths.home() / "state" / "last_sync.json").write_text(json.dumps({"at": old}), encoding="utf-8")
    h = memory.health(cfg)
    assert h["achievements"] > 0 and h["skills"] > 0
    assert h["last_sync_days"] == 9
    assert any("9 days" in w for w in h["warnings"])
    assert h["helper_running"] is False
    assert any("automatic" in w.lower() for w in h["warnings"])


def test_context_for_any_ai_fits_the_chosen_size(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    short = memory.context(cfg, "short")
    full = memory.context(cfg, "full")
    assert short.tokens <= 1600 and len(full.text) >= len(short.text)
    assert "Asha Verma" in full.text


def test_memory_page_explains_and_offers_copy_and_download(home, tmp_path):
    make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    try:
        c = Client(s).login()
        code, body, _ = c.get("/memory")
        assert code == 200 and "career memory" in body.lower()
        assert "any AI" in body and "data-copy" in body and "/memory/download" in body
        assert "Turn on automatic updates" in body
        code, text, h = c.get("/memory/download?size=standard")
        assert code == 200 and "Asha Verma" in text and "attachment" in h["Content-Disposition"]
        home_body = c.get("/")[1]
        assert "Your career memory" in home_body
        nav = home_body.split("<nav", 1)[1]
        assert nav.index("Career memory") < nav.index("Add achievement")
    finally:
        s.stop()


def test_autostart_button_registers_the_background_helper(home, tmp_path, monkeypatch):
    from cvprism.install import service

    make_fixture_vault(tmp_path)
    ran = []
    monkeypatch.setattr(service, "execute", lambda actions: ran.append(actions) or ["registered"])
    monkeypatch.setattr(memory, "_spawn", lambda: ran.append("spawned"))
    s = AppServer()
    s.start()
    try:
        code, body, _ = Client(s).login().post("/memory", {"action": "autostart"})
        assert code == 200 and ran and "automatic" in body.lower()
    finally:
        s.stop()


def test_faq_starts_with_the_career_memory():
    from cvprism.app import guide

    assert "career memory" in guide.FAQ[0][0].lower()
    assert any("ai" in q.lower() and "use" in q.lower() for q, _ in guide.FAQ[:3])
