"""Google Drive by signing in (ADR-026), against a fake Google kept in memory."""
from __future__ import annotations

import base64
import hashlib
import json
import urllib.parse

import pytest

from cvprism import config, google_drive, paths
from cvprism.google_drive import GoogleError, SignedOut
from tests.compile_fixtures import make_fixture_vault

CID = "123-abc.apps.googleusercontent.com"


class FakeGoogle:
    def __init__(self):
        self.files: dict[str, dict] = {}      # id -> {name, parents, data, folder}
        self.calls: list[tuple[str, str]] = []
        self.challenge = ""
        self.revoked: list[str] = []
        self.refresh_ok = True
        self.granted = "openid https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/drive.file"
        self.drive_allowed = True
        self.n = 0

    def _id(self):
        self.n += 1
        return f"f{self.n}"

    def __call__(self, method, url, *, headers=None, data=None, timeout=60):
        u = urllib.parse.urlparse(url)
        base = f"{u.scheme}://{u.netloc}{u.path}"
        self.calls.append((method, base))
        if base == google_drive.TOKEN_URL:
            f = {k: v[0] for k, v in urllib.parse.parse_qs(data.decode()).items()}
            if f["grant_type"] == "authorization_code":
                ch = base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).rstrip(b"=").decode()
                if f["code"] != "good" or ch != self.challenge or f["client_id"] != CID:
                    return 400, b'{"error":"invalid_grant"}'
                return 200, json.dumps({"access_token": "at1", "refresh_token": "rt1", "expires_in": 3600,
                                        "scope": self.granted}).encode()
            if not self.refresh_ok:
                return 400, b'{"error":"invalid_grant"}'
            return 200, json.dumps({"access_token": "at2", "expires_in": 3600}).encode()
        if base == google_drive.USERINFO_URL:
            return 200, b'{"email":"asha@example.com"}'
        if base == google_drive.REVOKE_URL:
            self.revoked.append(urllib.parse.parse_qs(data.decode())["token"][0])
            return 200, b"{}"
        assert headers["Authorization"].startswith("Bearer ")
        if not self.drive_allowed:
            return 403, b'{"error":{"code":403,"message":"Request had insufficient authentication scopes.","errors":[{"reason":"insufficientPermissions"}]}}'
        if base == google_drive.FILES_URL and method == "POST":
            meta = json.loads(data)
            fid = self._id()
            self.files[fid] = {"name": meta["name"], "parents": meta.get("parents", []), "data": b"", "folder": True}
            return 200, json.dumps({"id": fid}).encode()
        if base.startswith(google_drive.FILES_URL + "/"):
            fid = base.rsplit("/", 1)[1]
            if method == "GET":
                return (200, json.dumps({"id": fid, "trashed": False}).encode()) if fid in self.files else (404, b"{}")
            if method == "DELETE":
                return (204, b"") if self.files.pop(fid, None) else (404, b"{}")
        if base.startswith(google_drive.UPLOAD_URL):
            boundary = headers["Content-Type"].split("boundary=")[1]
            parts = data.split(f"--{boundary}".encode())
            meta = json.loads(parts[1].split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0])
            content = parts[2].split(b"\r\n\r\n", 1)[1][:-2]
            if method == "POST":
                fid = self._id()
                self.files[fid] = {"name": meta["name"], "parents": meta["parents"], "data": content, "folder": False}
                return 200, json.dumps({"id": fid}).encode()
            fid = base.rsplit("/", 1)[1]
            if fid not in self.files:
                return 404, b"{}"
            self.files[fid]["data"] = content
            return 200, json.dumps({"id": fid}).encode()
        raise AssertionError(f"unexpected call {method} {url}")

    def path_of(self, fid):
        f = self.files[fid]
        return f["name"] if not f["parents"] else self.path_of(f["parents"][0]) + "/" + f["name"]

    def tree(self):
        return {self.path_of(i): f["data"] for i, f in self.files.items() if not f["folder"]}


@pytest.fixture
def google(home, monkeypatch):
    g = FakeGoogle()
    monkeypatch.setattr(google_drive, "_http", g)
    monkeypatch.setattr(google_drive, "CLIENT_ID", CID)
    monkeypatch.setattr(google_drive, "CLIENT_SECRET", "not-secret")
    google_drive._token_cache.update({"token": "", "until": 0.0})
    return g


def _sign_in(g, redirect="http://127.0.0.1:5555/google/callback"):
    url = google_drive.sign_in_url(redirect)
    q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}
    g.challenge = q["code_challenge"]
    return q, google_drive.finish_sign_in(q["state"], "good")


def test_sign_in_uses_pkce_loopback_and_the_smallest_drive_permission(google):
    q, email = _sign_in(google)
    assert q["code_challenge_method"] == "S256" and q["redirect_uri"].startswith("http://127.0.0.1:")
    assert "https://www.googleapis.com/auth/drive.file" in q["scope"].split()
    assert not any(s.endswith("/auth/drive") or "drive.readonly" in s for s in q["scope"].split())
    assert email == "asha@example.com" and google_drive.signed_in() == "asha@example.com"
    with pytest.raises(GoogleError, match="expired"):         # a state works once
        google_drive.finish_sign_in(q["state"], "good")


def test_cancelled_or_forged_sign_in_is_refused(google):
    url = google_drive.sign_in_url("http://127.0.0.1:1/google/callback")
    state = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["state"][0]
    with pytest.raises(GoogleError, match="cancelled"):
        google_drive.finish_sign_in(state, error="access_denied")
    with pytest.raises(GoogleError, match="expired"):
        google_drive.finish_sign_in("made-up-state", "good")
    assert google_drive.signed_in() is None


def test_not_set_up_says_so(home, monkeypatch):
    monkeypatch.setattr(google_drive, "CLIENT_ID", "")
    monkeypatch.delenv("CVPRISM_GOOGLE_CLIENT_ID", raising=False)
    assert not google_drive.ready()
    with pytest.raises(GoogleError, match="isn't set up"):
        google_drive.sign_in_url("http://127.0.0.1:1/google/callback")
    with pytest.raises(GoogleError, match="client ID"):
        google_drive.set_client("not-an-id", "x")
    google_drive.set_client(CID, "s")
    assert google_drive.ready() and google_drive.client() == (CID, "s")


def test_upload_creates_the_folder_then_sends_only_changes(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)
    out = google_drive.upload(cfg)
    tree = google.tree()
    assert "CV Prism/Start here.txt" in tree and "CV Prism/Career context for AI/career-context.md" in tree
    assert "uploaded" in out[0]
    google.calls.clear()
    out = google_drive.upload(cfg)                             # nothing changed: nothing sent
    assert not [c for c in google.calls if "upload" in c[1]] and "0 file(s) uploaded" in out[0]
    st_file = paths.home() / "state" / "google-drive.json"
    st = json.loads(st_file.read_text(encoding="utf-8"))
    st["files"]["CV Prism-gone.txt"] = {"id": "f9999", "sha": "x"}    # a file cvprism no longer makes
    st["files"]["Start here.txt"]["sha"] = "changed"                    # and one that changed
    st_file.write_text(json.dumps(st), encoding="utf-8")
    google.calls.clear()
    out = google_drive.upload(cfg)
    assert [c[0] for c in google.calls if "upload" in c[1]] == ["PATCH"] and "1 removed" in out[0]


def test_folder_deleted_in_drive_is_made_again(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)
    google_drive.upload(cfg)
    google.files.clear()                                       # the person deleted CV Prism in Drive
    google_drive.upload(cfg)
    assert "CV Prism/Start here.txt" in google.tree()


def test_removed_access_signs_out_with_a_plain_message(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)
    google_drive._token_cache.update({"token": "", "until": 0.0})
    google.refresh_ok = False
    with pytest.raises(SignedOut, match="Sign in again"):
        google_drive.upload(cfg)
    assert google_drive.signed_in() is None
    assert google_drive.auto_upload(cfg) == []                 # signed out: builds don't try


def test_auto_upload_never_breaks_a_build(google, tmp_path, monkeypatch):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)

    def boom(*a, **k):
        raise GoogleError("Couldn't reach Google")
    monkeypatch.setattr(google_drive, "_http", boom)
    google_drive._token_cache.update({"token": "", "until": 0.0})
    assert "Google Drive not updated" in google_drive.auto_upload(cfg)[0]
    cfg["google"] = {"auto": False}
    assert google_drive.auto_upload(cfg) == []


def test_sign_out_revokes_and_forgets_but_keeps_drive_files(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)
    google_drive.upload(cfg)
    n = len(google.files)
    google_drive.sign_out()
    assert google.revoked == ["rt1"] and google_drive.signed_in() is None
    assert len(google.files) == n
    assert "rt1" not in (paths.home() / "secrets" / "google.json").read_text(encoding="utf-8")


def test_the_token_never_goes_into_the_device_config_or_the_vault(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    _sign_in(google)
    google_drive.upload(cfg)
    assert "rt1" not in paths.device_file().read_text(encoding="utf-8")
    for f in tmp_path.rglob("*"):
        if f.is_file() and paths.home() not in f.parents:
            assert b"rt1" not in f.read_bytes(), f


# ---- in the app --------------------------------------------------------------------------------------------------

def test_app_sign_in_round_trip_and_buttons(google, tmp_path):
    from cvprism.app.server import AppServer
    from tests.unit.test_app import Client

    cfg = make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    try:
        c = Client(s).login()
        body = c.get("/drive")[1]
        assert "Sign in with Google" in body and "href='/google/signin'" in body
        code, _, h = c.req("/google/signin")
        assert code == 303 and h["Location"].startswith(google_drive.AUTH_URL)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(h["Location"]).query).items()}
        assert q["redirect_uri"] == f"http://127.0.0.1:{s.port}/google/callback"
        google.challenge = q["code_challenge"]
        stranger = Client(s)                                   # Google's redirect brings no cookie
        code, body, _ = stranger.get(f"/google/callback?state={q['state']}&code=good")
        assert code == 200 and "Signed in" in body and "url=/drive?google=ok" in body
        assert stranger.get("/drive")[0] == 403                # the callback doesn't open the app to strangers
        body = c.get("/drive?google=ok")[1]
        assert "Signed in as asha@example.com" in body and "Upload now" in body
        code, body, _ = c.post("/drive", {"action": "google_upload"})
        assert code == 200 and "Google Drive:" in body
        c.post("/drive", {"action": "google_auto"})            # box unticked
        assert config.load_device()["google"]["auto"] is False
        code, body, _ = c.post("/drive", {"action": "google_signout"})
        assert "Signed out" in body and "Sign in with Google" in body
        code, body, _ = Client(s).get("/google/callback?state=nope&code=good")
        assert code == 400 and "expired" in body
    finally:
        s.stop()
    assert cfg


def test_cli_status_and_signout(google, tmp_path):
    from typer.testing import CliRunner

    from cvprism.cli import app

    make_fixture_vault(tmp_path)
    assert "Not signed in" in CliRunner().invoke(app, ["google", "status"]).output
    _sign_in(google)
    assert "asha@example.com" in CliRunner().invoke(app, ["google", "status"]).output
    out = CliRunner().invoke(app, ["google", "upload"]).output
    assert "Google Drive:" in out
    assert "Signed out" in CliRunner().invoke(app, ["google", "signout"]).output


def test_terminal_sign_in_receives_googles_answer(google, tmp_path):
    import threading
    import urllib.request

    def browser(url):
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}
        google.challenge = q["code_challenge"]
        target = f"{q['redirect_uri']}?state={q['state']}&code=good"
        threading.Thread(target=lambda: urllib.request.urlopen(target, timeout=10).read(), daemon=True).start()
    assert google_drive.sign_in_here(opener=browser, timeout=10) == "asha@example.com"


def test_drive_box_left_unticked_is_explained(google, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    google.granted = "openid https://www.googleapis.com/auth/userinfo.email"
    with pytest.raises(GoogleError, match="tick that box"):
        _sign_in(google)
    assert google_drive.signed_in() is None
    google.granted = "openid https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/drive.file"
    _sign_in(google)
    google.drive_allowed = False                               # access to Drive taken away later
    with pytest.raises(SignedOut, match="tick that box"):
        google_drive.upload(cfg)
    assert google_drive.signed_in() is None


def test_no_google_secret_is_committed_in_the_code(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    assert "GOCSPX-" not in (root / "cvprism" / "google_drive.py").read_text(encoding="utf-8")
    assert "cvprism/_google_client.py" in (root / ".gitignore").read_text(encoding="utf-8")
    # the release step: a real ID makes an importable file; nonsense stops the build; no secret only warns
    script = str(root / "tools" / "write_google_client.py")
    out = tmp_path / "_google_client.py"
    base = {**__import__("os").environ, "CVPRISM_GOOGLE_CLIENT_OUT": str(out)}
    pasted = {"GOOGLE_CLIENT_ID": f" '{CID}'\n", "GOOGLE_CLIENT_SECRET": "GOCSPX-abc\r\n"}  # quotes, line ends
    ok = subprocess.run([sys.executable, script], env={**base, **pasted}, capture_output=True, text=True)
    assert ok.returncode == 0, ok.stderr
    ns: dict = {}
    exec(out.read_text(encoding="utf-8"), ns)
    assert ns["CLIENT_ID"] == CID and ns["CLIENT_SECRET"] == "GOCSPX-abc"
    bad = subprocess.run([sys.executable, script], env={**base, "GOOGLE_CLIENT_ID": "GOCSPX-wrong-box"},
                         capture_output=True, text=True)
    assert bad.returncode == 1 and "doesn't look like a Google client ID" in bad.stderr
    none = subprocess.run([sys.executable, script], env={**base, "GOOGLE_CLIENT_ID": ""}, capture_output=True,
                          text=True)
    assert none.returncode == 0 and "warning" in none.stdout
