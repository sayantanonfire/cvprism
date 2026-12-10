"""`cvprism app`: local browser app for non-developers (ADR-018)."""
from __future__ import annotations

import http.cookiejar
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path

import pytest

from cvprism import config, paths, yamlio
from cvprism.app.server import AppServer
from cvprism.sync.outbox import Outbox
from tests.compile_fixtures import make_fixture_vault
from tests.conftest import FIXTURES


class Client:
    def __init__(self, server):
        self.s = server
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar),
                                              _NoRedirect())

    def url(self, path):
        return f"http://127.0.0.1:{self.s.port}{path}"

    def req(self, path, data=None, headers=None, method=None):
        r = urllib.request.Request(self.url(path), data=data, headers=headers or {}, method=method)
        try:
            with self.op.open(r, timeout=60) as resp:
                return resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), dict(e.headers)

    def login(self):
        code, _, h = self.req(f"/k/{self.s.token}")
        assert code == 303, code
        return self

    def get(self, path):
        code, body, h = self.req(path)
        return code, body.decode("utf-8", "replace"), h

    def post(self, path, fields):
        data = urllib.parse.urlencode({"csrf": self.s.token, **fields}).encode()
        code, body, h = self.req(path, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
        return code, body.decode("utf-8", "replace"), h

    def upload(self, path, field, filename, content, extra=None):
        boundary = uuid.uuid4().hex
        parts = []
        for k, v in {"csrf": self.s.token, **(extra or {})}.items():
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
                     f"Content-Type: application/octet-stream\r\n\r\n".encode() + content + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        code, body, h = self.req(path, data=b"".join(parts),
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return code, body.decode("utf-8", "replace"), h


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


@pytest.fixture
def hub(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    yield s, cfg, tmp_path
    s.stop()


# ---- access control -----------------------------------------------------------------------------------

def test_requires_key_then_sets_cookie(hub):
    s, _, _ = hub
    c = Client(s)
    assert c.get("/")[0] == 403
    assert c.req("/k/wrong")[0] == 403
    c.login()
    code, body, _ = c.get("/")
    assert code == 200 and "Asha Verma" in body


def test_foreign_host_rejected(hub):
    s, _, _ = hub
    c = Client(s).login()
    code, _, _ = c.req("/", headers={"Host": "evil.example"})
    assert code == 403


def test_post_without_csrf_rejected(hub):
    s, _, _ = hub
    c = Client(s).login()
    data = urllib.parse.urlencode({"what": "Built a thing well", "skill": "python"}).encode()
    code, _, _ = c.req("/add", data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert code == 403


# ---- pages -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("path, text", [("/", "Add achievement"), ("/add", "What did you do?"),
                                        ("/import", "LinkedIn"), ("/projects", "flood-copilot"),
                                        ("/build", "Applied AI Scientist"), ("/cards", "Proof")])
def test_pages_render(hub, path, text):
    s, _, _ = hub
    code, body, h = Client(s).login().get(path)
    assert code == 200 and text in body
    assert "default-src 'none'" in h.get("Content-Security-Policy", "")


# ---- actions ---------------------------------------------------------------------------------------------

def test_add_evidence_creates_card(hub):
    s, cfg, _ = hub
    code, body, _ = Client(s).login().post("/add", {
        "what": "Led a 10-day sediment sampling campaign on the Hooghly", "skill": "sediment sampling",
        "depth": "4", "work": "on", "link": "https://doi.org/10.5281/zenodo.123", "result": "", "use_ai": ""})
    assert code == 200 and "Saved" in body
    card = next(c for c in Outbox(paths.outbox_dir(), cfg["device_id"]).iter_cards() if "sediment" in c["txt"].lower())
    assert card["k"] == "work" and card["lnk"] == ["https://doi.org/10.5281/zenodo.123"]


def test_add_evidence_shows_errors_escaped(hub):
    s, _, _ = hub
    code, body, _ = Client(s).login().post("/add", {"what": "<b>x</b>", "skill": "", "depth": "2"})
    assert code == 400 and "<b>x</b>" not in body and "&lt;b&gt;x&lt;/b&gt;" in body


def test_project_visibility_form(hub):
    s, _, tmp = hub
    code, body, _ = Client(s).login().post("/projects", {"ctx": "client-x-dam", "visibility": "public",
                                                         "url": "https://github.com/acme/dam"})
    assert code == 200
    prof = yamlio.load(tmp / "vault" / "profile.yaml")
    p = next(p for p in prof["projects"] if p["ctx"] == "client-x-dam")
    assert p["visibility"] == "public" and p["url"] == "https://github.com/acme/dam"


def test_build_for_role_and_download(hub):
    s, _, _ = hub
    c = Client(s).login()
    code, body, _ = c.post("/build", {"role": "applied-ai", "jd": "", "use_ai": "", "formats": "md"})
    assert code == 200 and "Your CV is ready" in body and "ATS read-back" in body
    href = re.search(r'href="(/download/[^"]+/cv\.md)"', body).group(1)
    code, data, h = c.req(href)
    assert code == 200 and b"Asha Verma" in data and "attachment" in h.get("Content-Disposition", "")


def test_build_for_pasted_job_posting(hub):
    s, _, _ = hub
    jd = (FIXTURES / "jd" / "ml_engineer.txt").read_text(encoding="utf-8")
    code, body, _ = Client(s).login().post("/build", {"role": "", "jd": jd, "use_ai": "", "formats": "md"})
    assert code == 200 and "Keyword match" in body and "No evidence" in body


def test_download_cannot_escape_build_folder(hub):
    s, _, _ = hub
    c = Client(s).login()
    for bad in ["/download/..%2F..%2Fprofile.yaml", "/download/x/../../profile.yaml", "/download/%2e%2e/vault.json"]:
        assert c.req(bad)[0] in (400, 403, 404)


def test_import_linkedin_upload(hub, tmp_path):
    s, cfg, _ = hub
    z = tmp_path / "li.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for f in (FIXTURES / "linkedin").iterdir():
            zf.write(f, f.name)
    code, body, _ = Client(s).login().upload("/import", "file", "Basic_LinkedInDataExport.zip", z.read_bytes(),
                                             {"kind": "linkedin", "use_ai": ""})
    assert code == 200 and "new achievement" in body
    assert any(c["src"] == "import" for c in Outbox(paths.outbox_dir(), cfg["device_id"]).iter_cards())


def test_import_cv_upload(hub):
    s, cfg, _ = hub
    code, body, _ = Client(s).login().upload("/import", "file", "old_cv.md",
                                             (FIXTURES / "old_cv.md").read_bytes(), {"kind": "cv", "use_ai": ""})
    assert code == 200 and "new achievement" in body


def test_spoke_sees_add_but_not_build(home, device, tmp_path):
    cfg = config.load_device()
    cfg["role"] = "spoke"
    cfg.pop("vault_path", None)
    config.save_device(cfg)
    s = AppServer()
    s.start()
    try:
        c = Client(s).login()
        assert c.get("/add")[0] == 200
        code, body, _ = c.get("/build")
        assert code == 200 and "made on your" in body
    finally:
        s.stop()


# ---- Google Drive folder and activity (ADR-021) ------------------------------------------------------------

def test_drive_page_sets_and_updates_folder(hub, monkeypatch):
    s, cfg, tmp = hub
    from cvprism import cloud, config

    drive = tmp / "My Drive"
    drive.mkdir()
    monkeypatch.setattr(cloud, "detect", lambda: [drive])
    c = Client(s).login()
    code, body, _ = c.get("/drive")
    assert code == 200 and "Google Drive" in body and h_escape(str(drive)) in body
    code, body, _ = c.post("/drive", {"action": "set", "folder": str(drive), "formats": "md"})
    assert code == 200 and "CV Prism" in body
    assert config.load_device()["cloud"]["folder"] == str(drive / "CV Prism")
    assert (drive / "CV Prism" / "Start here.txt").exists()
    code, body, _ = c.post("/drive", {"action": "update"})
    assert code == 200 and "file(s) changed" in body


def test_drive_page_rejects_missing_folder(hub, tmp_path):
    s, _, _ = hub
    code, body, _ = Client(s).login().post("/drive", {"action": "set", "folder": str(tmp_path / "nope")})
    assert code == 400 and "doesn" in body


def test_activity_page_shows_calendar_and_saves_accounts(hub):
    s, cfg, tmp = hub
    import json as _json

    from cvprism import config

    (tmp / "vault" / "activity.json").write_text(_json.dumps({"local": {"2026-11-02": 3}, "github": {}}),
                                                 encoding="utf-8")
    c = Client(s).login()
    code, body, _ = c.get("/activity")
    assert code == 200 and "<svg" in body and "3 commits" in body
    code, body, _ = c.post("/activity", {"github": "me-personal, me-office", "emails": "me@x.example"})
    assert code == 200
    act = config.load_device()["activity"]
    assert act["github"] == ["me-personal", "me-office"] and act["emails"] == ["me@x.example"]


def test_build_result_says_where_the_named_copy_is(hub):
    s, _, _ = hub
    code, body, _ = Client(s).login().post("/build", {"role": "academic", "formats": "md"})
    assert code == 200 and "My CVs" in body and "Academic CV" in body


def h_escape(v):
    import html as _h

    return _h.escape(v, quote=True)


def test_links_form_saves_profile_links(hub):
    s, _, tmp = hub
    from cvprism import yamlio

    c = Client(s).login()
    code, body, _ = c.post("/links", {"linkedin": "https://www.linkedin.com/in/asha", "scholar": "",
                                      "github": "", "orcid": "", "website": ""})
    assert code == 200 and "Links saved" in body and "linkedin.com/in/asha" in body
    links = yamlio.load(tmp / "vault" / "profile.yaml")["person"]["links"]
    assert {"label": "LinkedIn", "url": "https://www.linkedin.com/in/asha"} in links
    code, body, _ = c.post("/links", {"linkedin": "javascript:alert(1)"})
    assert code == 400


# ---- friendly app: guide, folders, computers (2026-12-08) ------------------------------------------------------

def test_every_page_has_help_popups_and_an_about_box(hub):
    s, _, _ = hub
    c = Client(s).login()
    for path in ("/add", "/import", "/projects", "/build", "/drive", "/activity", "/watch", "/computers"):
        code, body, _ = c.get(path)
        assert code == 200, path
        assert "What is this page for?" in body, path
        assert "popovertarget=" in body, path
        assert "/help" in body, path


def test_home_shows_getting_started_and_role_badge(hub):
    s, _, _ = hub
    code, body, _ = Client(s).login().get("/")
    assert "Getting started" in body or "all set" in body
    assert "badge main" in body and "Main computer" in body


def test_help_page_has_faq_and_network_picture(hub):
    s, _, _ = hub
    code, body, _ = Client(s).login().get("/help")
    assert code == 200 and "How your computers work together" in body and "<svg" in body
    assert "Will cvprism invent" in body


def test_script_is_served_and_allowed_by_csp(hub):
    s, _, _ = hub
    c = Client(s).login()
    code, body, h = c.get("/static/app.js")
    assert code == 200 and "data-browse" in body
    assert "script-src 'self'" in c.get("/")[2]["Content-Security-Policy"]
    assert "unsafe-inline" not in c.get("/")[2]["Content-Security-Policy"].split("script-src")[1].split(";")[0]


def test_pick_needs_csrf_and_falls_back(hub, monkeypatch):
    from cvprism.app import folders

    s, _, _ = hub
    c = Client(s).login()
    data = urllib.parse.urlencode({"title": "x"}).encode()
    assert c.req("/pick", data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})[0] == 403

    def unavailable(*a, **k):
        raise folders.PickerUnavailable("no tk")

    monkeypatch.setattr(folders, "pick_native", unavailable)
    code, body, h = c.post("/pick", {"title": "Choose"})
    assert code == 200 and json.loads(body) == {"fallback": True}
    monkeypatch.setattr(folders, "pick_native", lambda *a, **k: "C:/Users/me/My Drive")
    assert json.loads(c.post("/pick", {"title": "Choose"})[1]) == {"path": "C:/Users/me/My Drive"}


def test_folder_browser_lists_folders_and_only_returns_to_app_pages(hub, tmp_path):
    s, _, _ = hub
    (tmp_path / "Old CVs").mkdir()
    (tmp_path / "notes.txt").write_text("private")
    c = Client(s).login()
    q = urllib.parse.urlencode({"field": "folder", "back": "/import", "path": str(tmp_path)})
    code, body, _ = c.get("/folders?" + q)
    assert code == 200 and "Old CVs" in body and "notes.txt" not in body and "/import?folder=" in body
    bad = urllib.parse.urlencode({"field": "folder", "back": "https://evil.example", "path": str(tmp_path)})
    assert c.get("/folders?" + bad)[0] == 400


def test_import_whole_folder_of_cvs(hub, tmp_path):
    s, _, _ = hub
    d = tmp_path / "old-cvs"
    d.mkdir()
    (d / "cv2019.md").write_text("# Experience\n- Built a flood early-warning dashboard in Python and PostGIS\n",
                                 encoding="utf-8")
    c = Client(s).login()
    code, body, _ = c.post("/import-folder", {"folder": str(d)})
    assert code == 200 and "new achievement" in body
    code, body, _ = c.post("/import-folder", {"folder": str(tmp_path / "missing")})
    assert code == 400 and "Browse" in body


def test_watch_folders_add_and_remove(hub, tmp_path):
    s, _, _ = hub
    proj = tmp_path / "projects"
    proj.mkdir()
    c = Client(s).login()
    code, body, _ = c.post("/watch", {"action": "add", "folder": str(proj)})
    assert code == 200 and "Now watching" in body
    assert str(proj) in config.load_device()["capture"]["watcher"]["paths"]
    assert config.load_device()["capture"]["watcher"]["enabled"]
    code, body, _ = c.post("/watch", {"action": "remove", "folder": str(proj)})
    assert str(proj) not in config.load_device()["capture"]["watcher"]["paths"]
    assert c.post("/watch", {"action": "add", "folder": str(tmp_path / "nope")})[0] == 400


def test_computers_page_adds_meeting_folder_and_syncs(hub, tmp_path):
    s, _, _ = hub
    shared = tmp_path / "shared"
    shared.mkdir()
    c = Client(s).login()
    code, body, _ = c.get("/computers")
    assert code == 200 and "Main computer" in body and "No shared meeting folder yet" in body
    code, body, _ = c.post("/computers", {"action": "add", "kind": "gdrive", "folder": str(shared)})
    assert code == 200 and "added and synced" in body, body[-800:]
    assert (shared / "vault.json").is_file()
    assert any(a["type"] == "gdrive" for a in config.load_device()["adapters"])
    code, body, _ = c.post("/computers", {"action": "add", "kind": "gdrive", "folder": str(shared)})
    assert code == 400 and "already" in body
    assert c.post("/computers", {"action": "add", "kind": "gdrive", "folder": ""})[0] == 400


def test_project_can_be_added_by_name_only(hub):
    s, cfg, _ = hub
    code, body, _ = Client(s).login().post("/projects", {"display": "River Sediment Study", "visibility": "private"})
    assert code == 200 and "River Sediment Study" in body


def test_new_user_home_is_one_clear_path(home, tmp_path):
    from cvprism.setup.wizard import configure

    configure(name="fresh", role="hub", vault_path=tmp_path / "v")
    s = AppServer()
    s.start()
    try:
        c = Client(s).login()
        body = c.get("/")[1]
        assert "Getting started: 0 of" in body and "Do this now" in body
        assert "0 achievements" not in body and "What would you like to do?" not in body
        build = c.get("/build")[1]
        assert "aren't any yet" in __import__('html').unescape(build) and "<textarea" not in build
        comp = c.get("/computers")[1]
        assert "No shared meeting folder yet" in comp and "Sync now</button>" in comp  # own folder still syncs
    finally:
        s.stop()


def test_achievements_show_readable_skill_names(hub):
    s, _, _ = hub
    body = Client(s).login().get("/cards")[1]
    assert "MCP server development" in body or "MCP" in body
    assert "mcp-server-development" not in body


def test_cover_letter_page_writes_a_letter_and_offers_downloads(hub):
    s, _, _ = hub
    c = Client(s).login()
    code, body, _ = c.get("/letter")
    assert code == 200 and "What is this page for?" in body and "popovertarget=" in body
    code, body, _ = c.post("/letter", {"role": "applied-ai", "jd": "", "company": "Riverline", "to": "",
                                       "use_ai": ""})
    assert code == 200 and "Your cover letter is ready" in body
    assert "Riverline" in body and "Dear Hiring Manager" in body
    assert "Cover letters" in body                                    # where the named copy is
    href = re.search(r'href="(/download/[^"]+/letter\.txt)"', body).group(1)
    code, data, _ = c.req(href)
    assert code == 200 and b"Asha Verma" in data


def test_cover_letter_for_pasted_advert_shows_gaps(hub):
    s, _, _ = hub
    jd = (FIXTURES / "jd" / "ml_engineer.txt").read_text(encoding="utf-8")
    code, body, _ = Client(s).login().post("/letter", {"role": "", "jd": jd, "company": "", "use_ai": ""})
    assert code == 200 and "No evidence" in body and "Kubernetes" not in body.split("<pre", 1)[0]


def test_cover_letter_needs_role_or_advert(hub):
    s, _, _ = hub
    code, body, _ = Client(s).login().post("/letter", {"role": "", "jd": "", "use_ai": ""})
    assert code == 400 and "Choose a kind of job" in body
