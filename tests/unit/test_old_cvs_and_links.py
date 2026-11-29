"""Old CVs (folder, no repeated AI work, real dates), profile links in every format, Scholar BibTeX, skill order."""
from __future__ import annotations

import json

from typer.testing import CliRunner

from cvprism import config, paths
from cvprism.capture.importers import cv_sections, import_cv
from cvprism.cli import app
from cvprism.sync.outbox import Outbox
from tests.compile_fixtures import make_fixture_vault

runner = CliRunner()

CV_2019 = """Asha Verma
Research Fellow, IIT Example    Jul 2019 - Feb 2024
- Calibrated a SWAT model for the Damodar basin
- Led a 10-day ADCP field survey of estuarine currents
Intern, Water Lab   2017 – 2018
- Digitised river cross-sections for flood maps
"""
CV_2021 = CV_2019 + """- Trained a U-Net on Sentinel-1 SAR imagery to map floods
"""


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


def test_sections_carry_work_dates():
    secs = cv_sections(CV_2019)
    whens = [w for w, _ in secs]
    assert "2019-07" in whens and "2017" in whens
    fellow = dict(secs)["2019-07"]
    assert any("SWAT" in ln for ln in fellow)


def test_folder_import_skips_repeats_and_sends_only_new_lines(home, device, tmp_path, fake_claude):
    calls = tmp_path / "claude_calls.jsonl"
    fake_claude(json.dumps({"type": "result", "structured_output": {"cards": [
        {"k": "work", "s": ["swat"], "d": 3, "txt": "Calibrated a SWAT model for a river basin", "r": None,
         "ctx": None, "meth": [], "tl": [], "dom": ["hydrology"], "conf": 0.9}]}}))
    old = tmp_path / "old-cvs"
    old.mkdir()
    (old / "cv-2019.md").write_text(CV_2019, encoding="utf-8")
    (old / "cv-2021.md").write_text(CV_2021, encoding="utf-8")
    rep = import_cv(old, config.load_device(), use_llm=True)
    n_first = len(calls.read_text(encoding="utf-8").splitlines())
    sent = calls.read_text(encoding="utf-8")
    assert sent.count("Calibrated a SWAT model for the Damodar basin") == 1      # repeated line sent once
    assert "U-Net" in sent and rep.skipped_lines >= 3
    rep2 = import_cv(old, config.load_device(), use_llm=True)                   # nothing new: no AI calls at all
    assert rep2.skipped_files == 2 and len(calls.read_text(encoding="utf-8").splitlines()) == n_first


def test_folder_import_without_ai(home, device, tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    (old / "a.md").write_text(CV_2019, encoding="utf-8")
    out = cli("import-cv", str(old), "--no-llm")
    assert "new card" in out
    cards = list(Outbox(paths.outbox_dir(), device["device_id"]).iter_cards())
    assert cards and all(c.get("w") in ("2019-07", "2017") for c in cards)      # real work dates, not import date
    again = cli("import-cv", str(old), "--no-llm")
    assert "1 file(s) already imported" in again


def test_profile_links_reach_pdf_header(home, tmp_path):
    from cvprism import yamlio
    from cvprism.compile.render import to_rendercv

    make_fixture_vault(tmp_path)
    cli("profile", "link", "linkedin", "https://www.linkedin.com/in/asha-verma")
    cli("profile", "link", "scholar", "https://scholar.google.com/citations?user=AbC123xyz&hl=en")
    cli("profile", "link", "website", "https://asha.example.org")
    links = yamlio.load(tmp_path / "vault" / "profile.yaml")["person"]["links"]
    assert {l["label"] for l in links} >= {"LinkedIn", "Google Scholar", "Website"}
    cv = {"person": {"name": "A", "links": links}, "sections": []}
    rc = to_rendercv(cv, "classic")
    rc = rc.get("cv", rc)
    nets = {n["network"]: n["username"] for n in rc["social_networks"]}
    assert nets["LinkedIn"] == "asha-verma" and nets["Google Scholar"] == "AbC123xyz"
    assert "asha.example.org" in str(rc["website"])
    assert "LinkedIn" in cli("profile", "links")


def test_import_bibtex_from_scholar(home, tmp_path):
    make_fixture_vault(tmp_path)
    bib = tmp_path / "citations.bib"
    bib.write_text("@article{new1, title={A new flood paper}, journal={J. Hydrol.}, year={2025}}\n"
                   "@article{dup, title={Coupled {1D-2D} hydrodynamic modelling of urban floods}, year={2023}}\n",
                   encoding="utf-8")
    out = cli("import-bibtex", str(bib))
    assert "1 new publication" in out
    assert "A new flood paper" in (tmp_path / "vault" / "pubs.bib").read_text(encoding="utf-8")


def test_recent_and_in_demand_skills_come_first():
    from cvprism.compile.draft import skills_section

    cards = [{"s": ["fortran"], "d": 4}, {"s": ["fortran"], "d": 4}, {"s": ["python"], "d": 2}]
    reg = {"skills": {"fortran": {"name": "Fortran", "cat": "language", "last": "2015-01-01T00:00:00Z"},
                      "python": {"name": "Python", "cat": "language", "last": "2026-10-01T00:00:00Z"}}}
    items = skills_section(cards, reg, {"vocabulary": ["Python"]})[0]["items"]
    assert items.index("Python") < items.index("Fortran")
