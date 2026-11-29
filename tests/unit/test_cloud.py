"""Readable outputs anyone can use: 'My CVs' with plain names, and a CV Prism folder in Google Drive (ADR-021)."""
from __future__ import annotations

import json

from typer.testing import CliRunner

from cvprism import cloud, config
from cvprism.cli import app
from cvprism.compile.build import build_cv
from tests.compile_fixtures import make_fixture_vault

runner = CliRunner()


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


def test_friendly_names():
    assert cloud.folder_name({"id": "academic", "title": "Researcher"}) == "Academic CV"
    assert cloud.folder_name({"id": "applied-ai", "title": "Applied AI Scientist"}) == "Industry CV - Applied AI Scientist"
    assert cloud.folder_name({"id": "complete", "title": "Complete CV"}) == "Complete CV (everything)"
    assert cloud.folder_name({"id": "jd-senior-ml", "title": "Senior ML Engineer / Platform"}) == \
        "Job application - Senior ML Engineer - Platform"


def test_build_refreshes_my_cvs_with_plain_names(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    build_cv(cfg, "applied-ai", use_llm=False, formats=["md", "docx"])
    build_cv(cfg, "applied-ai", use_llm=False, formats=["md"])          # rebuild replaces, never piles up
    d = tmp_path / "vault" / "My CVs" / "Industry CV - Applied AI Scientist"
    names = sorted(p.name for p in d.iterdir())
    assert "Asha Verma - Applied AI Scientist CV.md" in names
    assert "Asha Verma - Applied AI Scientist CV.docx" not in names     # stale file from the first build removed
    assert "Proof for every line.md" in names and "About this folder.txt" in names
    assert "My CVs/" in (tmp_path / "vault" / ".gitignore").read_text(encoding="utf-8")


def test_complete_role_exists(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    r = build_cv(cfg, "complete", use_llm=False, formats=["md"])
    assert (r.out_dir / "cv.md").exists()
    assert (tmp_path / "vault" / "My CVs" / "Complete CV (everything)").is_dir()


def test_cloud_folder_has_context_cvs_and_start_here(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    build_cv(cfg, "academic", use_llm=False, formats=["md"])
    drive = tmp_path / "My Drive"
    drive.mkdir()
    out = cli("cloud", "set", str(drive), "--formats", "md")
    target = drive / "CV Prism"
    assert str(target) in out
    out = cli("cloud", "update")
    assert (target / "Start here.txt").exists()
    ctx = target / "Career context for AI"
    assert "# Career context: Asha Verma" in (ctx / "career-context.md").read_text(encoding="utf-8")
    assert (ctx / "career-context-short.md").stat().st_size <= (ctx / "career-context.md").stat().st_size
    assert json.loads((ctx / "career-context.json").read_text(encoding="utf-8"))["person"] == "Asha Verma"
    assert (ctx / "How to use with any AI.txt").exists()
    assert (target / "CVs" / "Academic CV" / "Asha Verma - Academic CV.md").exists()
    assert "KB" in out
    again = cli("cloud", "update")
    assert "0 file(s) changed" in again                              # nothing re-uploaded when nothing changed


def test_cloud_auto_updates_after_build(home, tmp_path):
    make_fixture_vault(tmp_path)
    drive = tmp_path / "Drive"
    drive.mkdir()
    cli("cloud", "set", str(drive))
    cli("build", "--role", "industry-ds", "--no-llm", "--format", "md")
    assert (drive / "CV Prism" / "CVs" / "Industry CV - Data Scientist").is_dir()


def test_cloud_set_without_folder_explains_when_no_drive_found(home, tmp_path, monkeypatch):
    make_fixture_vault(tmp_path)
    monkeypatch.setattr(cloud, "detect", lambda: [])
    res = runner.invoke(app, ["cloud", "set"])
    assert res.exit_code != 0 and "Google Drive" in res.output


def test_cloud_only_on_hub(home, device):
    cfg = config.load_device()
    cfg["role"] = "spoke"
    config.save_device(cfg)
    res = runner.invoke(app, ["cloud", "update"])
    assert res.exit_code != 0 and "hub" in res.output
