"""M6: browser-based first-run wizard (localhost only, one-time token)."""
from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request

import pytest

from cvprism import config
from cvprism.setup.web import WizardServer
from tests.conftest import ROOT


@pytest.fixture
def server(home):
    s = WizardServer()
    s.start()
    yield s
    s.stop()


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def post(s, fields, token=None):
    data = urllib.parse.urlencode({"token": token or s.token, **fields}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{s.port}/setup", data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def test_form_requires_token(server):
    assert get(f"http://127.0.0.1:{server.port}/")[0] == 403
    code, body = get(server.url)
    assert code == 200 and "<form" in body and "name='vault'" in body and server.token in body


def test_rejects_foreign_host_header(server):
    code, _ = get(server.url, headers={"Host": "evil.example.com"})
    assert code == 403


def test_successful_setup(server, tmp_path):
    code, body = post(server, {"name": "lab-ws", "role": "hub", "vault": str(tmp_path / "v"), "adapters": "",
                               "watch": str(tmp_path / "proj"), "claude": "on"})
    assert code == 200 and "lab-ws" in body
    cfg = config.load_device()
    assert cfg["name"] == "lab-ws" and cfg["capture"]["watcher"]["paths"] == [str(tmp_path / "proj")]
    assert server.done.is_set()


def test_validation_error_is_shown(server):
    code, body = post(server, {"name": "x", "role": "hub", "vault": str(ROOT / "vault")})
    assert code == 400 and "inside the cvprism code" in body
    assert not server.done.is_set()


def test_wrong_token_on_post(server, tmp_path):
    code, _ = post(server, {"name": "x", "role": "hub", "vault": str(tmp_path / "v")}, token="nope")
    assert code == 403


def test_output_is_escaped(server):
    code, body = post(server, {"name": "<script>alert(1)</script>", "role": "spoke", "adapters": "gdrive:/nowhere"})
    assert code == 400 and "<script>alert(1)</script>" not in body


def test_form_speaks_plainly_with_popups_and_browse(server):
    code, body = get(server.url)
    assert "My main computer" in body and "An extra computer" in body
    assert "popovertarget=" in body and "Browse…" in body
    for jargon in ("Hub<", "Spoke<", "Vault folder", "Sync transports", "git:&lt;"):
        assert jargon not in body, jargon


def test_extra_computer_with_plain_meeting_folder_choice(server, tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    code, body = post(server, {"name": "lab", "role": "spoke", "conn_kind": "gdrive", "conn_folder": str(shared)})
    assert code == 400 and "put anything in that meeting folder" in body


def test_hub_with_meeting_folder(server, tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    code, body = post(server, {"name": "home", "role": "hub", "vault": str(tmp_path / "v"), "conn_kind": "gdrive",
                               "conn_folder": str(shared)})
    assert code == 200 and "main computer" in body
    assert any(a["type"] == "gdrive" for a in config.load_device()["adapters"])


def test_folder_browser_and_prefill(server, tmp_path):
    (tmp_path / "Career").mkdir()
    q = urllib.parse.urlencode({"field": "vault", "back": f"/?t={server.token}", "path": str(tmp_path)})
    code, body = get(f"http://127.0.0.1:{server.port}/folders?{q}")
    assert code == 200 and "Career" in body
    bad = urllib.parse.urlencode({"field": "vault", "back": "/?t=wrong", "path": str(tmp_path)})
    assert get(f"http://127.0.0.1:{server.port}/folders?{bad}")[0] == 403
    code, body = get(server.url + "&" + urllib.parse.urlencode({"vault": str(tmp_path / "Career")}))
    assert str(tmp_path / "Career") in body


def test_pick_requires_token(server, monkeypatch):
    from cvprism.app import folders

    monkeypatch.setattr(folders, "pick_native", lambda *a, **k: "/chosen")
    data = urllib.parse.urlencode({"csrf": server.token}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{server.port}/pick", data=data)) as r:
        assert r.read() == b'{"path": "/chosen"}'
    bad = urllib.parse.urlencode({"csrf": "x"}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{server.port}/pick", data=bad))
        raise AssertionError("expected 403")
    except urllib.error.HTTPError as e:
        assert e.code == 403
