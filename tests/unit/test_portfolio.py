"""Web portfolio (ADR-024): one public page of all your work, with the proof behind every line."""
from __future__ import annotations


def test_verify_page_and_portfolio_share_one_style():
    from cvprism.compile import site_style, verify

    assert ".spectrum{" in site_style.BASE_CSS and "body{" in site_style.BASE_CSS
    assert verify.PAGE_CSS.startswith(site_style.BASE_CSS)


import subprocess
from pathlib import Path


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
