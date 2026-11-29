"""Commit activity calendar across several GitHub accounts and local repos (office + personal), deduplicated."""
from __future__ import annotations

import json
import subprocess
from datetime import date

from typer.testing import CliRunner

from cvprism import activity, config
from cvprism.cli import app
from tests.compile_fixtures import make_fixture_vault

runner = CliRunner()


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


GH_HTML = """
<table><tbody><tr>
<td tabindex="0" data-ix="1" data-date="2026-03-01" id="contribution-day-component-0-1" data-level="0" class="ContributionCalendar-day"></td>
<td tabindex="0" data-ix="2" data-date="2026-03-02" id="contribution-day-component-1-1" data-level="2" class="ContributionCalendar-day"></td>
<td tabindex="0" data-ix="3" data-date="2026-03-03" id="contribution-day-component-2-1" data-level="1" class="ContributionCalendar-day"></td>
</tr></tbody></table>
<tool-tip id="t1" for="contribution-day-component-0-1" class="sr-only">No contributions on March 1st.</tool-tip>
<tool-tip id="t2" for="contribution-day-component-1-1" class="sr-only">7 contributions on March 2nd.</tool-tip>
<tool-tip id="t3" for="contribution-day-component-2-1" class="sr-only">1 contribution on March 3rd.</tool-tip>
"""


def test_parse_github_calendar():
    assert activity.parse_github_html(GH_HTML) == {"2026-03-02": 7, "2026-03-03": 1}


def _repo(path, email, dates, remote=None):
    path.mkdir(parents=True)
    g = ["git", "-C", str(path), "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    if remote:
        subprocess.run(g + ["remote", "add", "origin", remote], check=True)
    for i, d in enumerate(dates):
        (path / f"f{i}.txt").write_text(str(i))
        subprocess.run(g + ["add", "."], check=True)
        env = {"GIT_AUTHOR_DATE": f"{d}T12:00:00", "GIT_COMMITTER_DATE": f"{d}T12:00:00",
               "GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": "A",
               "GIT_COMMITTER_EMAIL": email}
        import os

        subprocess.run(g + ["commit", "-q", "-m", f"c{i}"], check=True, env={**os.environ, **env})


def test_scan_local_counts_only_my_commits_and_skips_github_repos(home, device, tmp_path):
    _repo(tmp_path / "office", "me@office.example", ["2026-03-02", "2026-03-02", "2026-03-05"])
    _repo(tmp_path / "other", "someone@else.example", ["2026-03-02"])
    _repo(tmp_path / "gh", "me@office.example", ["2026-03-04"], remote="https://github.com/me/x.git")
    cfg = config.load_device()
    cfg["activity"] = {"enabled": True, "emails": ["me@office.example"],
                       "repos": [str(tmp_path / p) for p in ("office", "other", "gh")], "github": ["me"]}
    months = activity.scan_local(cfg)
    days = months["2026-03"]
    assert {d: len(h) for d, h in days.items()} == {"02": 2, "05": 1}   # github-hosted repo counted by GitHub instead


def test_same_commit_on_two_computers_counts_once(tmp_path):
    vault = tmp_path / "v"
    for dev in ("d-aaaa", "d-bbbb"):
        p = vault / "inbox" / dev
        p.mkdir(parents=True)
        (p / "activity.jsonl").write_text(json.dumps(
            {"v": 1, "k": "activity", "dev": dev, "m": "2026-03", "days": {"02": ["abc1234567", "def1234567"]},
             "t": "2026-03-09T00:00:00Z"}) + "\n", encoding="utf-8")
    assert activity.aggregate_local(vault) is True
    data = activity.read(vault)
    assert data["local"] == {"2026-03-02": 2}


def test_combined_stats_and_svg(tmp_path):
    data = {"local": {"2026-03-02": 2, "2026-03-03": 1},
            "github": {"me-personal": {"2026-03-03": 4, "2026-03-04": 1}, "me-office": {"2026-03-04": 6}}}
    days = activity.combined(data)
    assert days == {"2026-03-02": 2, "2026-03-03": 5, "2026-03-04": 7}
    s = activity.stats(days, end=date(2026, 3, 10))
    assert s["total"] == 14 and s["active_days"] == 3 and s["longest_streak"] == 3
    assert s["busiest_day"] == ("2026-03-04", 7)
    svg = activity.svg(days, end=date(2026, 3, 10), sources=["github.com/me-personal", "github.com/me-office"])
    assert svg.startswith("<svg") and "14 commits" in svg and "github.com/me-office" in svg
    assert svg.count("<rect") >= 365


def test_activity_cli_setup_and_show(home, tmp_path, monkeypatch):
    cfg = make_fixture_vault(tmp_path)
    monkeypatch.setattr(activity, "fetch_github", lambda user, years=1: {"2026-03-02": 3} if user == "a" else
                        {"2026-03-02": 1, "2026-03-03": 2})
    cli("activity", "setup", "--github", "a", "--github", "b", "--email", "me@x.example")
    out = cli("activity", "update")
    assert "github.com/a" in out and "github.com/b" in out
    out = cli("activity", "show", "--svg", str(tmp_path / "a.svg"))
    assert "6 commits" in out and (tmp_path / "a.svg").exists()
    saved = config.load_device()["activity"]
    assert saved["github"] == ["a", "b"] and saved["emails"] == ["me@x.example"]


def test_activity_appears_on_verify_page(tmp_path):
    from cvprism.compile.verify import page_html

    m = {"name": "A", "headline": "Engineer", "built": "2026-11-29T00:00:00Z", "bullets": [], "files": {}}
    html = page_html(m, None, activity_svg="<svg id='act'></svg>", activity_note="14 commits")
    assert "<svg id='act'>" in html and "14 commits" in html


def test_laptop_commits_reach_hub_calendar_through_sync(tmp_path, home):
    from tests.conftest_sync import as_device

    drive = tmp_path / "drive"
    with as_device(tmp_path / "hub"):
        cli("init", "--name", "hub", "--role", "hub", "--vault", str(tmp_path / "vault"), "--adapter",
            f"gdrive:{drive}", "--yes")
        cli("sync")
    _repo(tmp_path / "office-repo", "me@office.example", ["2026-02-10", "2026-02-11"])
    with as_device(tmp_path / "lap"):
        cli("init", "--name", "lap", "--role", "spoke", "--adapter", f"gdrive:{drive}", "--yes")
        cli("activity", "setup", "--email", "me@office.example", "--repo", str(tmp_path / "office-repo"))
        cli("sync")
    with as_device(tmp_path / "hub"):
        cli("sync")
    assert activity.read(tmp_path / "vault")["local"] == {"2026-02-10": 1, "2026-02-11": 1}
