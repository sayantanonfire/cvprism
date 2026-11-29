"""Data that outlives the tool (ADR-020): full JSON bundle and JSON Resume export."""
import json

from typer.testing import CliRunner

from cvprism.cli import app
from tests.compile_fixtures import CARDS, make_fixture_vault

runner = CliRunner()


def test_json_bundle_has_everything(home, tmp_path):
    make_fixture_vault(tmp_path)
    out = tmp_path / "backup.json"
    res = runner.invoke(app, ["export", "--format", "json", "--out", str(out)])
    assert res.exit_code == 0, res.output
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["format"] == "cvprism-bundle" and data["v"] == 1
    assert len(data["cards"]) == len(CARDS)
    assert data["profile"]["person"]["name"] == "Asha Verma"
    assert "hec-ras" in data["registry"]["skills"]


def test_json_resume_export(home, tmp_path):
    make_fixture_vault(tmp_path)
    out = tmp_path / "resume.json"
    res = runner.invoke(app, ["export", "--format", "jsonresume", "--out", str(out)])
    assert res.exit_code == 0, res.output
    r = json.loads(out.read_text(encoding="utf-8"))
    assert r["basics"]["name"] == "Asha Verma" and r["basics"]["email"] == "asha@example.org"
    acme = next(w for w in r["work"] if w["name"] == "Acme Water")
    assert acme["position"] == "Senior Data Scientist" and acme["startDate"] == "2024-03" and acme["highlights"]
    assert any(s["name"] == "HEC-RAS" and s["level"] == "Expert" for s in r["skills"])
    assert r["publications"][0]["name"].startswith("Coupled 1D-2D")
    assert "client-x-dam" not in out.read_text(encoding="utf-8")
    assert r["meta"]["cvprism"]["evidence"]
