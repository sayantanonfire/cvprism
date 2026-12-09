"""Web portfolio (ADR-024): one public page of all your work, with the proof behind every line."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cvprism import yamlio
from tests.compile_fixtures import make_fixture_vault

runner = CliRunner()


def test_verify_page_and_portfolio_share_one_style():
    from cvprism.compile import site_style, verify

    assert ".spectrum{" in site_style.BASE_CSS and "body{" in site_style.BASE_CSS
    assert verify.PAGE_CSS.startswith(site_style.BASE_CSS)



def _git(*a, cwd=None):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True)


def make_site_repo(tmp_path: Path) -> Path:
    """A bare 'GitHub Pages' repo that already holds a README and a verify page in cv/."""
    bare = tmp_path / "site.git"
    _git("init", "-q", "--bare", "--initial-branch=main", str(bare))
    seed = tmp_path / "seed"
    _git("clone", "-q", str(bare), str(seed))
    (seed / "README.md").write_text("my site\n", encoding="utf-8")
    (seed / "cv").mkdir()
    (seed / "cv" / "index.html").write_text("<p>verify page</p>\n", encoding="utf-8")
    _git("add", "README.md", "cv/index.html", cwd=seed)
    _git("commit", "-q", "-m", "seed", cwd=seed)
    _git("push", "-q", "origin", "HEAD:main", cwd=seed)
    return bare


def test_open_and_push_site_round_trip(home, tmp_path):
    from cvprism.compile.verify import open_site, push_site

    bare = make_site_repo(tmp_path)
    work = tmp_path / "work"
    git, branch = open_site(str(bare), work)
    assert branch == "main" and (work / "cv" / "index.html").is_file()
    (work / "hello.txt").write_text("hi\n", encoding="utf-8")
    push_site(git, branch, "add hello")
    check = tmp_path / "check"
    _git("clone", "-q", str(bare), str(check))
    assert (check / "hello.txt").read_text(encoding="utf-8") == "hi\n"
    push_site(git, branch, "nothing to do")  # no changes: no error, no empty commit


def _profile_edit(cfg, **kw):
    f = Path(cfg["vault_path"]) / "profile.yaml"
    prof = yamlio.load(f)
    for k, v in kw.items():
        prof[k] = v
    yamlio.dump(prof, f)
    return prof


def test_collect_groups_work_by_project_newest_first(home, tmp_path):
    from cvprism.compile.portfolio import collect

    cfg = make_fixture_vault(tmp_path)
    d = collect(cfg)
    assert d["name"] == "Asha Verma" and d["title"] == "Senior Data Scientist" and d["city"] == "Kolkata"
    names = [p["name"] for p in d["projects"]]
    assert names[:3] == ["LLM copilot for flood forecasting", "Dam-break study for a utility client",
                         "SAR flood mapping of the Ganges delta"]
    flood = d["projects"][0]
    assert flood["where"] == "Acme Water" and flood["start"] == "2025-09" and flood["end"] == "2025-11"
    assert flood["items"][0]["text"].startswith("Cut scenario setup time")  # deepest first
    assert set(flood["areas"]) == {"applied-ai", "hydrodynamics"}
    assert "HEC-RAS" in flood["skills"]
    assert [e["org"] for e in d["experience"]] == ["Acme Water", "IIT Example"]
    assert d["experience"][0]["projects"] == ["LLM copilot for flood forecasting",
                                              "Dam-break study for a utility client"]
    assert "applied-ai" in d["experience"][0]["areas"]  # from its projects, so the chips find it
    assert any("ADCP" in i["text"] for i in d["experience"][1]["items"])


def test_collect_leaves_out_small_work_and_builds_chips(home, tmp_path):
    from cvprism.compile.portfolio import collect

    d = collect(make_fixture_vault(tmp_path))
    every = [i["text"] for g in d["projects"] + d["experience"] for i in g["items"]]
    assert not any("Containerised" in t for t in every)  # d=1
    keys = [a["key"] for a in d["areas"]]
    assert {"applied-ai", "hydrodynamics", "geospatial"} <= set(keys)
    assert next(a for a in d["areas"] if a["key"] == "applied-ai")["name"] == "Applied AI"


def test_collect_proof_for_public_private_and_local_work(home, tmp_path):
    from cvprism.compile.portfolio import collect

    d = collect(make_fixture_vault(tmp_path))
    by = {p["name"]: p for p in d["projects"]}
    pub = by["LLM copilot for flood forecasting"]["items"]
    assert any(u.startswith("https://github.com/ashaverma/flood-copilot") for i in pub for u in i["links"])
    priv = by["Dam-break study for a utility client"]["items"][0]
    assert priv["links"] == [] and priv["label"] == "private repository"
    local = by["SAR flood mapping of the Ganges delta"]["items"][0]
    assert local["links"] == [] and local["label"] is None


def test_collect_privacy_email_phone_address(home, tmp_path):
    from cvprism.compile.portfolio import collect

    cfg = make_fixture_vault(tmp_path)
    prof = yamlio.load(Path(cfg["vault_path"]) / "profile.yaml")
    person = dict(prof["person"], phone="+91 98300 00000", location="12 Park Street, Kolkata, India")
    _profile_edit(cfg, person=person)
    d = collect(cfg)
    assert d["email"] is None and d["city"] == "Kolkata"
    assert "phone" not in d and "98300" not in repr(d) and "Park Street" not in repr(d)
    assert collect(cfg, email=True)["email"] == "asha@example.org"
    _profile_edit(cfg, portfolio={"email": True, "intro": "I build flood models that people trust."})
    d = collect(cfg)
    assert d["email"] == "asha@example.org" and d["intro"] == "I build flood models that people trust."
    assert collect(cfg, email=False)["email"] is None


def test_collect_never_shows_a_private_repository_url(home, tmp_path):
    from cvprism.compile.portfolio import collect

    cfg = make_fixture_vault(tmp_path)
    prof = yamlio.load(Path(cfg["vault_path"]) / "profile.yaml")
    for p in prof["projects"]:
        if p["ctx"] == "client-x-dam":
            p["url"] = "https://github.com/ashaverma/secret-dam-study"
    _profile_edit(cfg, projects=prof["projects"])
    d = collect(cfg)
    assert "secret-dam-study" not in repr(d) and "client-x-dam" not in repr(d)


def test_collect_default_intro_and_empty_memory(home, tmp_path):
    from cvprism.compile.portfolio import collect

    cfg = make_fixture_vault(tmp_path)
    d = collect(cfg)
    assert d["intro"].startswith("Senior Data Scientist with hands-on, evidence-backed work in HEC-RAS")
    names = [x["name"] for x in d["skills"]]
    assert names[0] == "HEC-RAS" and "Docker" not in names  # current first; beginner-level left out
    (Path(cfg["vault_path"]) / "cards.jsonl").write_text("", encoding="utf-8")
    empty = collect(cfg)
    assert empty["has_cards"] is False and empty["projects"] == [] and empty["skills"] == []


def test_render_escapes_and_shows_proof(home, tmp_path):
    from cvprism.compile.portfolio import collect, render

    d = collect(make_fixture_vault(tmp_path))
    d["intro"] = "<script>alert(1)</script>"
    page = render(d)
    assert "<script>alert(1)" not in page and "&lt;script&gt;" in page
    assert page.startswith("<!doctype html>") and '<script src="site.js" defer></script>' in page
    assert "LLM copilot for flood forecasting" in page and "(private repository)" in page
    assert 'href="https://github.com/ashaverma/flood-copilot' in page
    assert 'data-area="applied-ai"' in page and 'data-areas="applied-ai hydrodynamics"' in page
    assert "asha@example.org" not in page and "mailto:" not in page
    assert "Coupled 1D-2D" in page and "https://doi.org/10.1016/j.jhydrol.2023.000001" in page
    assert "IGARSS 2022, 2022" not in page and "IGARSS 2022" in page
    assert '<section class="group">' in page and "Projects: LLM copilot for flood forecasting" in page


def test_render_without_cvs_verify_or_cards(home, tmp_path):
    from cvprism.compile.portfolio import collect, render

    cfg = make_fixture_vault(tmp_path)
    page = render(collect(cfg))
    assert "Verify my CV" not in page and "Download" not in page
    (Path(cfg["vault_path"]) / "cards.jsonl").write_text("", encoding="utf-8")
    empty = render(collect(cfg))
    assert "empty for now" in empty and "Asha Verma" in empty


def test_render_with_cvs_verify_and_activity(home, tmp_path):
    from cvprism.compile.portfolio import collect, render

    d = collect(make_fixture_vault(tmp_path), email=True)
    d.update(cvs=[{"label": "Applied AI Scientist", "file": "downloads/applied-ai.pdf"}],
             activity="activity.svg", verify_url="https://asha.github.io/cv")
    page = render(d)
    assert 'href="downloads/applied-ai.pdf"' in page and "Applied AI Scientist" in page
    assert 'href="https://asha.github.io/cv"' in page and 'src="activity.svg"' in page
    assert 'href="mailto:asha@example.org"' in page


def test_site_js_filters_by_area():
    from cvprism.compile.portfolio import SITE_JS

    assert "dataset.areas" in SITE_JS and "aria-pressed" in SITE_JS and "hidden" in SITE_JS
    assert ".group" in SITE_JS  # a section with no matching card hides its heading too


def _fake_build(vault: Path, role: str, stamp: str, pdf: bytes = b"%PDF-1.7 fake", activity: str | None = None):
    d = vault / "build" / role / stamp
    d.mkdir(parents=True)
    (d / "cv.pdf").write_bytes(pdf)
    if activity:
        (d / "commit-activity.svg").write_text(activity, encoding="utf-8")


def test_write_folder_with_latest_cv_per_role_and_activity(home, tmp_path):
    from cvprism.compile.portfolio import LIST_FILE, write

    cfg = make_fixture_vault(tmp_path)
    v = Path(cfg["vault_path"])
    _fake_build(v, "applied-ai", "20261201-100000", b"%PDF old", "<svg>old</svg>")
    _fake_build(v, "applied-ai", "20261205-100000", b"%PDF new")
    _fake_build(v, "hydrodynamics", "20261203-100000", b"%PDF hydro", "<svg>newest</svg>")
    _fake_build(v, "jd-acme-water-data-scientist", "20261206-100000", b"%PDF for one job")
    out = write(cfg)
    assert out == v / "build" / "portfolio"
    assert (out / "downloads" / "applied-ai.pdf").read_bytes() == b"%PDF new"
    assert (out / "downloads" / "hydrodynamics.pdf").read_bytes() == b"%PDF hydro"
    assert not (out / "downloads" / "jd-acme-water-data-scientist.pdf").exists()
    assert (out / "activity.svg").read_text(encoding="utf-8") == "<svg>newest</svg>"
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "Applied AI Scientist" in page and 'href="downloads/hydrodynamics.pdf"' in page
    assert (out / "site.js").is_file()
    listed = (out / LIST_FILE).read_text(encoding="utf-8").split()
    assert "index.html" in listed and "downloads/applied-ai.pdf" in listed
    again = write(cfg)  # rebuilding its own folder is fine
    assert again == out


def test_write_refuses_a_folder_it_did_not_make(home, tmp_path):
    from cvprism.compile.portfolio import PortfolioError, write

    cfg = make_fixture_vault(tmp_path)
    mine = tmp_path / "my-documents"
    mine.mkdir()
    (mine / "thesis.docx").write_text("precious", encoding="utf-8")
    with pytest.raises(PortfolioError, match="not empty"):
        write(cfg, mine)
    assert (mine / "thesis.docx").read_text(encoding="utf-8") == "precious"
    fresh = write(cfg, tmp_path / "new-folder")
    assert (fresh / "index.html").is_file()


def test_publish_to_site_root_keeps_verify_page_and_cleans_own_files(home, tmp_path):
    from cvprism.compile.portfolio import publish, write

    cfg = make_fixture_vault(tmp_path)
    v = Path(cfg["vault_path"])
    bare = make_site_repo(tmp_path)
    vcfg = {"repo": str(bare), "path": "cv", "url": "https://asha.github.io/cv", "github_user": "Asha"}
    _fake_build(v, "applied-ai", "20261201-100000")
    out = write(cfg)
    url = publish(out, vcfg, tmp_path / "work")
    assert url == "https://asha.github.io/"
    check = tmp_path / "check1"
    _git("clone", "-q", str(bare), str(check))
    assert (check / "index.html").is_file() and (check / "downloads" / "applied-ai.pdf").is_file()
    assert (check / "cv" / "index.html").read_text(encoding="utf-8") == "<p>verify page</p>\n"
    assert (check / "README.md").is_file()

    shutil.rmtree(v / "build" / "applied-ai")  # the CV is gone: its download must go too, nothing else
    publish(write(cfg), vcfg, tmp_path / "work")
    check2 = tmp_path / "check2"
    _git("clone", "-q", str(bare), str(check2))
    assert not (check2 / "downloads" / "applied-ai.pdf").exists()
    assert (check2 / "cv" / "index.html").is_file() and (check2 / "README.md").is_file()


def test_publish_refuses_to_replace_a_home_page_it_did_not_make(home, tmp_path):
    from cvprism.compile.portfolio import publish, write

    cfg = make_fixture_vault(tmp_path)
    bare = make_site_repo(tmp_path)
    seed = tmp_path / "seed"
    (seed / "index.html").write_text("<p>my own home page</p>\n", encoding="utf-8")
    _git("add", "index.html", cwd=seed)
    _git("commit", "-q", "-m", "home", cwd=seed)
    _git("push", "-q", "origin", "HEAD:main", cwd=seed)
    vcfg = {"repo": str(bare), "path": "cv", "url": "https://asha.github.io/cv"}
    with pytest.raises(RuntimeError, match="own home page"):
        publish(write(cfg), vcfg, tmp_path / "work")


def test_site_url_from_settings():
    from cvprism.compile.portfolio import site_url

    assert site_url({"github_user": "Asha-V", "url": "https://x"}) == "https://asha-v.github.io/"
    assert site_url({"url": "https://asha.github.io/cv"}) == "https://asha.github.io/"
    assert site_url({}) == ""


def test_cli_portfolio_builds_and_publishes(home, tmp_path, monkeypatch):
    from cvprism.cli import app
    from cvprism.compile import portfolio as P

    cfg = make_fixture_vault(tmp_path)
    res = runner.invoke(app, ["portfolio"])
    assert res.exit_code == 0, res.output
    assert (Path(cfg["vault_path"]) / "build" / "portfolio" / "index.html").is_file()

    res = runner.invoke(app, ["portfolio", "--publish"])
    assert res.exit_code == 1 and "Verify page" in res.output  # not set up yet; folder still built

    _profile_edit(cfg, verify={"repo": "https://github.com/asha/asha.github.io.git", "path": "cv",
                               "url": "https://asha.github.io/cv", "github_user": "asha"})
    seen = {}
    monkeypatch.setattr(P, "publish", lambda out, vcfg, work: seen.update(out=out) or "https://asha.github.io/")
    res = runner.invoke(app, ["portfolio", "--publish", "--email"])
    assert res.exit_code == 0, res.output
    assert "https://asha.github.io/" in res.output
    assert "asha@example.org" in (seen["out"] / "index.html").read_text(encoding="utf-8")


def test_cli_portfolio_refuses_non_empty_folder(home, tmp_path):
    from cvprism.cli import app

    make_fixture_vault(tmp_path)
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "x.txt").write_text("x", encoding="utf-8")
    res = runner.invoke(app, ["portfolio", "--out", str(tmp_path / "busy")])
    assert res.exit_code == 1 and "not empty" in res.output


@pytest.fixture
def hub(home, tmp_path):
    from cvprism.app.server import AppServer

    cfg = make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    yield s, cfg
    s.stop()


def test_app_portfolio_page_build_and_preview(hub):
    from tests.unit.test_app import Client

    s, cfg = hub
    c = Client(s).login()
    code, body, _ = c.get("/portfolio")
    assert code == 200 and "What is this page for?" in body and "Build my portfolio" in body
    assert "/verify" in body  # explains that publishing needs the verify page first
    code, body, _ = c.post("/portfolio", {"email": ""})
    assert code == 200 and "/portfolio/view/index.html" in body
    code, page, h = c.get("/portfolio/view/index.html")
    assert code == 200 and "LLM copilot for flood forecasting" in page and "asha@example.org" not in page
    assert h["Content-Type"].startswith("text/html")
    code, js, h = c.get("/portfolio/view/site.js")
    assert code == 200 and "javascript" in h["Content-Type"]
    assert c.get("/portfolio/view/..%2F..%2Fprofile.yaml")[0] in (400, 404)


def test_app_portfolio_publish_errors_in_plain_words(hub, monkeypatch):
    from cvprism.compile import portfolio as P
    from tests.unit.test_app import Client

    s, cfg = hub
    _profile_edit(cfg, verify={"repo": "https://github.com/asha/asha.github.io.git", "path": "cv",
                               "url": "https://asha.github.io/cv", "github_user": "asha"})

    def fail(*a, **k):
        raise RuntimeError("could not clone x: fatal: Authentication failed")

    monkeypatch.setattr(P, "publish", fail)
    c = Client(s).login()
    assert "https://asha.github.io/" in c.get("/portfolio")[1]
    code, body, _ = c.post("/portfolio", {"publish": "on"})
    assert code == 200 and "put online" in body and "sign in" in body  # apostrophes are HTML-escaped
    monkeypatch.setattr(P, "publish", lambda *a, **k: "https://asha.github.io/")
    code, body, _ = c.post("/portfolio", {"publish": "on"})
    assert code == 200 and "online at" in body


def test_portfolio_is_a_declared_feature_with_help():
    from cvprism.app import features, guide

    assert features.BY_KEY["portfolio"].path == "/portfolio" and features.BY_KEY["portfolio"].hub_only
    assert "What is this page for?" in guide.about("portfolio")
    assert guide.TIPS["portfolio_email"] and guide.TIPS["portfolio_publish"]
