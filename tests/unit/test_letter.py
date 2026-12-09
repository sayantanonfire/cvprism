"""Cover letters from the same evidence as the CV (ADR-023): every evidence sentence cites cards and passes the
honesty gate; skills the job asks for but the evidence doesn't show are never claimed."""
from __future__ import annotations

import json
import re
from pathlib import Path

from typer.testing import CliRunner

from cvprism.cli import app
from cvprism.compile.letter import check_free_text, claims_missing_skill
from tests.compile_fixtures import CARDS, make_fixture_vault
from tests.conftest import FIXTURES

runner = CliRunner()
JD = FIXTURES / "jd" / "ml_engineer.txt"


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


def out_dir(output: str) -> Path:
    return Path(re.search(r"output: (.+)", output).group(1).strip())


def test_letter_without_ai_is_built_from_evidence(home, tmp_path):
    make_fixture_vault(tmp_path)
    d = out_dir(cli("letter", "--role", "applied-ai", "--company", "Riverline", "--no-llm"))
    md = (d / "letter.md").read_text(encoding="utf-8")
    assert md.startswith("Dear Hiring Manager,")
    assert "Riverline" in md
    assert "Asha Verma" in md.rsplit("\n\n", 1)[-1]            # signed with the profile name
    assert "Model Context Protocol" in md                       # a real achievement
    assert (d / "letter.txt").is_file()
    ev = (d / "evidence.md").read_text(encoding="utf-8")
    assert any(c["id"] in ev for c in CARDS)                    # each sentence traced to its cards
    assert d.parent.name == "letters"


def test_letter_mentions_verify_page_when_set(home, tmp_path):
    make_fixture_vault(tmp_path)
    prof = tmp_path / "vault" / "profile.yaml"
    prof.write_text(prof.read_text(encoding="utf-8") + "verify: {repo: \"git@github.com:asha/asha.github.io.git\", url: \"https://asha.github.io/cv\"}\n",
                    encoding="utf-8")
    d = out_dir(cli("letter", "--role", "applied-ai", "--no-llm"))
    assert "https://asha.github.io/cv" in (d / "letter.md").read_text(encoding="utf-8")


def test_letter_for_a_job_advert_never_claims_missing_skills(home, tmp_path):
    make_fixture_vault(tmp_path)
    d = out_dir(cli("letter", "--jd", str(JD), "--no-llm"))
    md = (d / "letter.md").read_text(encoding="utf-8")
    assert "Senior Applied AI Engineer" in md
    for missing in ("Kubernetes", "AWS"):                       # asked for, no evidence
        assert missing not in md
    assert (d / "gaps.md").is_file()


def test_ai_letter_passes_the_gate_and_drops_invented_numbers(home, tmp_path, fake_claude):
    make_fixture_vault(tmp_path)
    mcp = next(c for c in CARDS if "Model Context Protocol" in c["txt"])
    hec = next(c for c in CARDS if c.get("r") and c["r"]["m"] == "scenario setup time")
    fake_claude(json.dumps({"type": "result", "structured_output": {
        "opening": "I am applying for the Applied AI Engineer role, where flood science meets LLM tooling.",
        "paragraphs": [{"sentences": [
            {"text": "I built an MCP server that lets an LLM assistant run 2D flood models.", "cites": [mcp["id"]]},
            {"text": "Automation cut scenario setup from 120 to 15 minutes.", "cites": [hec["id"]]},
            {"text": "It served 5000 engineers.", "cites": [mcp["id"]]},          # invented number
            {"text": "I also deployed it on Kubernetes.", "cites": [mcp["id"]]},  # no evidence of Kubernetes
        ]}],
        "closing": "I would welcome a conversation about the role.",
    }}))
    d = out_dir(cli("letter", "--role", "applied-ai"))
    md = (d / "letter.md").read_text(encoding="utf-8")
    assert "MCP server" in md and "120 to 15 minutes" in md
    assert "5000" not in md
    assert "Kubernetes" not in md
    rej = (d / "rejected.md").read_text(encoding="utf-8")
    assert "5000" in rej and "Kubernetes" in rej
    meta = json.loads((d / "build.json").read_text(encoding="utf-8"))
    assert meta["llm"] is True and meta["rejected"] >= 1


def test_ai_opening_with_an_invented_number_falls_back_to_plain_opening(home, tmp_path, fake_claude):
    make_fixture_vault(tmp_path)
    mcp = next(c for c in CARDS if "Model Context Protocol" in c["txt"])
    fake_claude(json.dumps({"type": "result", "structured_output": {
        "opening": "With 12 years of experience, I am applying.",
        "paragraphs": [{"sentences": [{"text": "I built an MCP server for flood models.", "cites": [mcp["id"]]}]}],
        "closing": "Thank you for your time.",
    }}))
    d = out_dir(cli("letter", "--role", "applied-ai"))
    md = (d / "letter.md").read_text(encoding="utf-8")
    assert "12 years" not in md
    assert "I am writing to apply" in md


def test_letter_needs_a_role_or_advert(home, tmp_path):
    make_fixture_vault(tmp_path)
    res = runner.invoke(app, ["letter"])
    assert res.exit_code != 0
    assert "--role" in res.output


def test_free_text_gate():
    facts = [{"text": "Mentored 4 junior engineers"}]
    assert check_free_text("I mentored 4 junior engineers.", facts)[0]
    ok, why = check_free_text("I have 12 years of experience.", facts)
    assert not ok and "12" in why[0]
    assert check_free_text("Applying to 3M as an engineer.", facts, allow=["3M"])[0]


def test_missing_skill_claim_detected():
    assert claims_missing_skill("I deployed it on Kubernetes clusters.", {"kubernetes": "Kubernetes"}) == "Kubernetes"
    assert claims_missing_skill("I used Python.", {"kubernetes": "Kubernetes"}) is None
    assert claims_missing_skill("Built on AWS Lambda.", {"aws": "AWS"}) == "AWS"
    assert claims_missing_skill("Drew a sawtooth.", {"aws": "AWS"}) is None


def test_letter_is_copied_to_my_cvs_with_a_plain_name(home, tmp_path):
    make_fixture_vault(tmp_path)
    out = cli("letter", "--role", "applied-ai", "--company", "Riverline", "--no-llm")
    d = tmp_path / "vault" / "My CVs" / "Cover letters"
    assert (d / "Asha Verma - Cover letter - Riverline.txt").is_file()
    assert (d / "Asha Verma - Cover letter - Riverline.docx").is_file()
    assert "latest copy:" in out
    cli("letter", "--role", "applied-ai", "--no-llm")                       # no company: named after the job
    assert any("Applied AI Scientist" in p.name for p in d.iterdir())


def test_unproven_skill_check_ignores_everyday_words():
    from cvprism.compile.letter import unproven_skills

    reg = {"skills": {"python": {}}}
    assert unproven_skills("I had to react quickly when the river rose.", reg) == []
    assert unproven_skills("I worked with Shell and a team led by Julia.", reg) == []
    assert unproven_skills("I used Python.", reg) == []
    assert unproven_skills("I deployed it with Kubernetes and React.", reg) == ["Kubernetes"]
