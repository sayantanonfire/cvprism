"""Guided verify page + scan-to-verify QR code in the app (no command line, no hand-edited YAML)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from cvprism import yamlio
from cvprism.app import verifypage
from cvprism.app.server import AppServer
from tests.compile_fixtures import make_fixture_vault
from tests.unit.test_app import Client


def test_target_from_github_username():
    t = verifypage.target_for("Asha-Verma", "cv")
    assert t == {"repo": "https://github.com/Asha-Verma/Asha-Verma.github.io.git", "path": "cv",
                 "url": "https://asha-verma.github.io/cv", "github_user": "Asha-Verma"}


@pytest.mark.parametrize("bad", ["", "has space", "-start", "a" * 40, "x/y"])
def test_bad_usernames_are_refused(bad):
    with pytest.raises(ValueError):
        verifypage.target_for(bad, "cv")


def test_folder_name_is_made_safe():
    assert verifypage.target_for("asha", "My CV!")["path"] == "my-cv"
    assert verifypage.target_for("asha", "")["path"] == "cv"


def test_check_reports_missing_and_present_repository(monkeypatch):
    calls = []

    def fake(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0 if "ok" in cmd[-1] else 128, stdout="", stderr="not found")

    monkeypatch.setattr(verifypage.subprocess, "run", fake)
    ok, msg = verifypage.check("https://github.com/ok/ok.github.io.git")
    assert ok and "found" in msg.lower()
    ok, msg = verifypage.check("https://github.com/nope/nope.github.io.git")
    assert not ok and "create" in msg.lower()
    assert calls[0][:2] == ["git", "ls-remote"]


def test_check_without_git(monkeypatch):
    def boom(cmd, **kw):
        raise FileNotFoundError("git")

    monkeypatch.setattr(verifypage.subprocess, "run", boom)
    ok, msg = verifypage.check("https://github.com/a/a.github.io.git")
    assert not ok and "git" in msg.lower()


def test_save_and_turn_off(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    v = Path(cfg["vault_path"])
    verifypage.save(v, verifypage.target_for("asha", "cv"))
    prof = yamlio.load(v / "profile.yaml")
    assert prof["verify"]["url"] == "https://asha.github.io/cv"
    verifypage.turn_off(v)
    assert "verify" not in yamlio.load(v / "profile.yaml")


@pytest.fixture
def hub(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    yield s, cfg
    s.stop()


def test_verify_page_guides_setup_in_plain_steps(hub):
    s, _ = hub
    code, body, _ = Client(s).login().get("/verify")
    assert code == 200 and "What is this page for?" in body
    assert "github.com/new" in body and "GitHub user name" in body
    assert "popovertarget=" in body


def test_save_then_qr_preview_and_build_checkbox(hub, monkeypatch):
    s, cfg = hub
    monkeypatch.setattr(verifypage, "check", lambda repo: (True, "Found your site."))
    c = Client(s).login()
    code, body, _ = c.post("/verify", {"action": "save", "username": "asha", "folder": "cv"})
    assert code == 200 and "https://asha.github.io/cv" in body and "<svg" in body
    build = c.get("/build")[1]
    assert "name='publish'" in build and "QR" in build
    code, body, _ = c.post("/verify", {"action": "off"})
    assert code == 200 and "name='publish'" not in c.get("/build")[1]


def test_save_refuses_bad_username(hub):
    s, _ = hub
    code, body, _ = Client(s).login().post("/verify", {"action": "save", "username": "bad name", "folder": "cv"})
    assert code == 400 and "user name" in body


def test_failed_publish_keeps_the_cv_and_says_so(hub, monkeypatch):
    from cvprism.compile import verify as V

    s, cfg = hub
    monkeypatch.setattr(verifypage, "check", lambda repo: (True, "ok"))
    c = Client(s).login()
    c.post("/verify", {"action": "save", "username": "asha", "folder": "cv"})

    def fail(*a, **k):
        raise RuntimeError("could not clone: authentication failed")

    monkeypatch.setattr(V, "publish", fail)
    code, body, _ = c.post("/build", {"role": "applied-ai", "formats": "md", "publish": "on"})
    assert code == 200 and "Your CV is ready" in body
    assert "verify page wasn" in body.lower() or "not published" in body.lower()


@pytest.mark.parametrize("raw,want", [
    ("could not clone x: remote: Repository not found.", "doesn't exist yet"),
    ("fatal: Authentication failed for 'https://github.com/a/a.github.io.git/'", "sign in"),
    ("fatal: unable to access: Could not resolve host: github.com", "internet"),
    ("weird", "something went wrong"),
])
def test_publish_errors_in_plain_words(raw, want):
    assert want in verifypage.plain_error(raw)
