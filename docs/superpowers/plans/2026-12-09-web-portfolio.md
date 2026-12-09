# Web Portfolio Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `cvprism portfolio` (and a *Web portfolio* app page) writes one static web page of all the person's work, grouped by project, with the proof behind every line, and can publish it to the root of the GitHub Pages site the verify page already uses.

**Architecture:** `compile/portfolio.py` has four small parts: `collect` (pure data, all privacy rules), `render` (HTML), `write` (the folder) and `publish` (push to the Pages repo through helpers extracted from `compile/verify.py`). Shared page CSS moves into `compile/site_style.py`. The filter chips use one tiny `site.js` file (not inline) so the app's strict Content-Security-Policy can show the page too.

**Tech Stack:** Python 3.10+, Typer CLI, the app's stdlib HTTP server, git (subprocess), pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-web-portfolio-design.md`

**Conventions (read once):**
- Run tests with `.venv/Scripts/python -m pytest` (Windows) from the repo root.
- Never `git add -A` / `git add .`: stage the exact paths listed in each task.
- Commit messages end with a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Test fixture: `tests/compile_fixtures.py::make_fixture_vault(tmp_path)` builds a hub vault for "Asha Verma" with projects `flood-copilot` (public, has url), `client-x-dam` (confidential, private), `delta-sar` (local), positions `acme` (current) and `iit`, and `CARDS` (one card has `d=1`, the docker one). The `home` fixture isolates `CVPRISM_HOME` and git config.
- Spec adjustments decided while planning (Task 9 writes them into the spec): CV downloads go in `downloads/` (not `cv/`, which is the verify page's default folder); chips script is a file `site.js`; publishing refuses to replace an `index.html` cvprism didn't make; `--out` refuses a non-empty folder cvprism didn't make.

---

## File map

| File | Responsibility |
|---|---|
| Create `cvprism/compile/site_style.py` | `BASE_CSS`: body, spectrum bar, links, muted text, shared by verify page and portfolio |
| Modify `cvprism/compile/verify.py` | use `BASE_CSS`; split `publish` into `open_site` + `push_site` helpers |
| Create `cvprism/compile/portfolio.py` | `collect`, `render`, `write`, `publish`, `site_url`, `verify_cfg`, `email_default`, `default_out`, `PortfolioError` |
| Modify `cvprism/schemas/profile.schema.json` | optional `portfolio: {intro, email}` |
| Modify `cvprism/cli.py` | `portfolio` command |
| Modify `cvprism/app/features.py` | `portfolio` feature |
| Modify `cvprism/app/guide.py` | `ABOUT["portfolio"]`, `TIPS["portfolio_email"]`, `TIPS["portfolio_publish"]` |
| Modify `cvprism/app/pages.py` | `portfolio_page` |
| Modify `cvprism/app/server.py` | GET `/portfolio`, GET `/portfolio/view/<file>`, POST `/portfolio` |
| Create `tests/unit/test_portfolio.py` | all portfolio tests |
| Docs | `docs/adr/ADR-024-web-portfolio.md`, `docs/adr/README.md`, `docs/guide/building-cvs.md`, `docs/guide/cli.md`, `docs/ROADMAP.md`, `CHANGELOG.md`, spec |

---

### Task 1: Shared page style

**Files:**
- Create: `cvprism/compile/site_style.py`
- Modify: `cvprism/compile/verify.py` (the `PAGE_CSS` block at the top)
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing test**

Create `tests/unit/test_portfolio.py`:

```python
"""Web portfolio (ADR-024): one public page of all your work, with the proof behind every line."""
from __future__ import annotations


def test_verify_page_and_portfolio_share_one_style():
    from cvprism.compile import site_style, verify

    assert ".spectrum{" in site_style.BASE_CSS and "body{" in site_style.BASE_CSS
    assert verify.PAGE_CSS.startswith(site_style.BASE_CSS)
```

- [ ] **Step 2: Run it to see it fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'cvprism.compile.site_style'`

- [ ] **Step 3: Create `cvprism/compile/site_style.py`**

```python
"""Look shared by the pages cvprism publishes (verify page, web portfolio): same colours, same spectrum bar."""
from __future__ import annotations

BASE_CSS = """body{margin:0;background:#EEF1F5;color:#1A2230;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.spectrum{height:6px;background:linear-gradient(90deg,#3346C8 0 20%,#2A9D8F 20% 40%,#E9C46A 40% 60%,#F4A261 60% 80%,#E5533D 80%)}
main{max-width:860px;margin:0 auto;padding:36px 22px 60px}
h1{font-size:28px;margin:0 0 4px}
.lede{color:#5A6577;margin:0 0 24px}
a{color:#0052CC}
.muted{color:#5A6577}
"""
```

- [ ] **Step 4: Make `verify.py` use it**

In `cvprism/compile/verify.py` add `from .site_style import BASE_CSS` below the `from .evidence import ...` line, and replace the whole `PAGE_CSS = """...` block with:

```python
PAGE_CSS = BASE_CSS + """.act{overflow-x:auto}.act svg{max-width:100%;height:auto}
.fp{background:#fff;border:1px solid #CDD3DC;border-radius:8px;padding:14px 16px;margin:0 0 26px;display:flex;gap:18px;align-items:center}
.fp img{width:110px;height:110px}
code{font-size:12.5px;word-break:break-all}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #CDD3DC;border-radius:8px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid #E3E7ED;vertical-align:top}
th{font-weight:600;background:#F6F8FB}
.lvl{white-space:nowrap}
"""
```

- [ ] **Step 5: Run the new test and the verify tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py tests/unit/test_verifiable.py tests/unit/test_verify_setup.py -q`
Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add cvprism/compile/site_style.py cvprism/compile/verify.py tests/unit/test_portfolio.py
git commit -m "refactor: one shared style for the pages cvprism publishes"
```

---

### Task 2: Reusable site-repo helpers in verify.py

**Files:**
- Modify: `cvprism/compile/verify.py` (`publish` and the code above it)
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing test** (append to `tests/unit/test_portfolio.py`)

```python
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
```

- [ ] **Step 2: Run it to see it fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py::test_open_and_push_site_round_trip -q`
Expected: FAIL, `ImportError: cannot import name 'open_site'`

- [ ] **Step 3: Refactor `publish` in `cvprism/compile/verify.py`**

Replace everything from `def publish(` to the end of the file with:

```python
def open_site(repo: str, work_dir: Path):
    """Clone (or update) the user's Pages repo in work_dir. Returns (git, branch); git runs in work_dir."""

    def git(*a, check=True):
        r = subprocess.run(["git", *_ID, "-C", str(work_dir), *a], capture_output=True, text=True, timeout=120)
        if check and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(a[:2])}: {(r.stderr or r.stdout).strip()[:300]}")
        return r

    if not (work_dir / ".git").is_dir():
        shutil.rmtree(work_dir, ignore_errors=True)
        r = subprocess.run(["git", "clone", "-q", repo, str(work_dir)], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            raise RuntimeError(f"could not clone {repo}: {r.stderr.strip()[:300]}")
    else:
        git("pull", "-q", "--rebase", check=False)
    branch = git("symbolic-ref", "--short", "HEAD", check=False).stdout.strip() or "main"
    return git, branch


def push_site(git, branch: str, message: str) -> None:
    """Commit everything in the site clone and push it; does nothing when nothing changed."""
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode != 0:
        git("commit", "-q", "-m", message)
        git("push", "-q", "origin", f"HEAD:{branch}")


def publish(manifest: dict, verify_cfg: dict, work_dir: Path, src_dir: Path | None = None) -> str:
    """Write the site into a clone of the user's Pages repo and push. Returns the page URL."""
    sub = (verify_cfg.get("path") or "cv").strip("/")
    git, branch = open_site(verify_cfg["repo"], work_dir)
    write_site(manifest, work_dir / sub, verify_cfg.get("url"), src_dir)
    push_site(git, branch, f"cvprism: verify page for {manifest['role']} ({manifest['built'][:10]})")
    return verify_cfg.get("url") or ""
```

- [ ] **Step 4: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py tests/unit/test_verifiable.py tests/unit/test_verify_setup.py -q`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add cvprism/compile/verify.py tests/unit/test_portfolio.py
git commit -m "refactor: site clone and push helpers shared by every published page"
```

---

### Task 3: `collect`: the page's data and its privacy rules

**Files:**
- Create: `cvprism/compile/portfolio.py`
- Modify: `cvprism/schemas/profile.schema.json` (add `portfolio`)
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
from cvprism import yamlio
from tests.compile_fixtures import make_fixture_vault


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
    assert d["intro"].startswith("Senior Data Scientist with hands-on, evidence-backed work in")
    (Path(cfg["vault_path"]) / "cards.jsonl").write_text("", encoding="utf-8")
    empty = collect(cfg)
    assert empty["has_cards"] is False and empty["projects"] == [] and empty["skills"] == []
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k collect`
Expected: FAIL, `ModuleNotFoundError: No module named 'cvprism.compile.portfolio'`

- [ ] **Step 3: Create `cvprism/compile/portfolio.py` with `collect`**

```python
"""Web portfolio (ADR-024): one public page of all your work, grouped by project, with the proof behind each line.

Built from the evidence cards with no AI, so it always agrees with the CV. It shows only what a CV would show:
confidential projects under their display name, private work with its skills but without its links, email only
when asked for, and never a phone number or a street address.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .. import yamlio
from ..hub.registry import build_registry, display_name, seed, work_time
from .context import _load
from .draft import assign_position, card_bullet_text, project_label
from .evidence import bullet_proof, is_https
from .export import LEVELS

AREA_NAMES = {"applied-ai": "Applied AI", "ml": "Machine learning", "llm": "LLMs", "data-science": "Data science",
              "devops": "DevOps", "hydrodynamics": "Hydrodynamics", "geospatial": "Geospatial",
              "academic": "Research", "teaching": "Teaching"}
MAX_ITEMS = 5
MAX_SKILLS = 24
LIST_FILE = ".cvprism-portfolio"
DOWNLOADS = "downloads"


class PortfolioError(Exception):
    """A problem the person can fix, in plain words."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def area_name(key: str) -> str:
    return AREA_NAMES.get(key) or display_name(key)


def _city(location: str | None) -> str:
    """'12 Park Street, Kolkata, India' -> 'Kolkata'; 'Kolkata, India' -> 'Kolkata'; 'Pune' -> 'Pune'."""
    parts = [p.strip() for p in str(location or "").split(",") if p.strip()]
    if not parts:
        return ""
    return parts[-2] if len(parts) >= 2 else parts[0]


def _strength(c: dict) -> tuple:
    return int(c["d"]), 1 if c.get("r") else 0, work_time(c)


def _skill_name(slug: str, sd: dict) -> str:
    return (sd.get(slug) or {}).get("name") or display_name(slug)


def _group(cards: list[dict], by_id: dict, profile: dict, index, sd: dict) -> dict:
    ranked = sorted(cards, key=_strength, reverse=True)
    items = []
    for c in ranked[:MAX_ITEMS]:
        p = bullet_proof([c["id"]], by_id, profile, index)
        items.append({"text": card_bullet_text(c), "links": p.links, "label": p.label, "date": work_time(c)[:7]})
    skills: list[str] = []
    for c in ranked:
        for s in c["s"]:
            n = _skill_name(s, sd)
            if n not in skills:
                skills.append(n)
    times = sorted(work_time(c) for c in cards)
    return {"items": items, "skills": skills[:8], "areas": sorted({d for c in cards for d in c.get("dom") or []}),
            "start": times[0][:7] if times else "", "end": times[-1][:7] if times else "",
            "latest": times[-1] if times else ""}


def email_default(cfg: dict) -> bool:
    prof = _profile_file(cfg)
    return bool((prof.get("portfolio") or {}).get("email"))


def _profile_file(cfg: dict) -> dict:
    f = Path(cfg.get("vault_path") or "") / "profile.yaml"
    return ((yamlio.load(f) if cfg.get("vault_path") and f.is_file() else None) or {})


def collect(cfg: dict, email: bool | None = None) -> dict:
    """Everything the page shows, with the privacy rules applied. No HTML here."""
    cards, profile, usage, index = _load(cfg)
    sd = seed()
    person = profile.get("person") or {}
    positions = profile.get("positions") or []
    pf = profile.get("portfolio") or {}
    by_id = {c["id"]: c for c in cards}
    strong = [c for c in cards if int(c["d"]) >= 2 or c.get("k") == "work"]

    per_project: dict[str, list] = {}
    per_pos: dict[str, list] = {}
    other: list[dict] = []
    for c in strong:
        if c.get("ctx"):
            per_project.setdefault(c["ctx"], []).append(c)
            continue
        pos = assign_position(c, profile)
        if pos:
            per_pos.setdefault(pos, []).append(c)
        else:
            other.append(c)

    orgs = {p["id"]: p.get("org", "") for p in positions}
    proj_pos = {p["ctx"]: p.get("position") for p in profile.get("projects") or []}
    projects = []
    for ctx, cs in per_project.items():
        g = _group(cs, by_id, profile, index, sd)
        projects.append(dict(g, name=project_label(ctx, profile), where=orgs.get(proj_pos.get(ctx) or "", "")))
    projects.sort(key=lambda g: g["latest"], reverse=True)
    if other:
        projects.append(dict(_group(other, by_id, profile, index, sd), name="Other work", where=""))

    experience = []
    for p in sorted(positions, key=lambda p: str(p.get("start") or ""), reverse=True):
        g = _group(per_pos.get(p["id"], []), by_id, profile, index, sd)
        experience.append(dict(g, title=p.get("title", ""), org=p.get("org", ""),
                               start=str(p.get("start") or "")[:7],
                               end=str(p["end"])[:7] if p.get("end") else None,
                               areas=g["areas"] or sorted(p.get("dom") or [])))

    current = [p for p in positions if not p.get("end")] or positions
    title = max(current, key=lambda p: str(p.get("start") or "")).get("title", "") if current else ""

    intro = str(pf.get("intro") or "").strip()
    if not intro and strong:
        names: list[str] = []
        for c in sorted(strong, key=_strength, reverse=True)[:4]:
            for s in c["s"]:
                n = _skill_name(s, sd)
                if n not in names:
                    names.append(n)
        intro = f"{title or 'Work'} with hands-on, evidence-backed work in " + ", ".join(names[:5]) + "."

    show_email = bool(pf.get("email")) if email is None else bool(email)

    count: dict[str, int] = {}
    for g in projects + experience:
        if g["items"]:
            for a in g["areas"]:
                count[a] = count.get(a, 0) + 1
    areas = [{"key": k, "name": area_name(k)} for k in sorted(count, key=lambda k: (-count[k], area_name(k)))]

    skills = []
    if cards:
        reg = build_registry(cards, vault_id=cfg.get("vault_id", ""), epoch=1, rev=0, generated=_now(),
                             usage=usage)["skills"]
        for _s, e in sorted(reg.items(), key=lambda kv: (-kv[1]["max_d"], -kv[1].get("uses", 0), kv[1]["name"])):
            skills.append({"name": e["name"], "level": LEVELS.get(e["max_d"], ""), "months": e.get("months", 0)})
        skills = skills[:MAX_SKILLS]

    pubs = []
    bib = (profile.get("publications") or {}).get("bibtex")
    if bib and cfg.get("vault_path") and (Path(cfg["vault_path"]) / bib).is_file():
        from .bibtex import parse_bibtex

        for e in parse_bibtex((Path(cfg["vault_path"]) / bib).read_text(encoding="utf-8")):
            pubs.append({"title": e["title"], "venue": e["venue"], "year": e["year"],
                         "url": f"https://doi.org/{e['doi']}" if e.get("doi") else None})

    return {"name": person.get("name", ""), "title": title, "city": _city(person.get("location")),
            "links": [{"label": l.get("label", ""), "url": l["url"]} for l in person.get("links") or []
                      if is_https(l.get("url"))],
            "email": (person.get("email") or None) if show_email else None,
            "intro": intro, "areas": areas, "experience": experience, "projects": projects,
            "skills": skills, "publications": pubs, "has_cards": bool(cards),
            "verify_url": (profile.get("verify") or {}).get("url"), "built": _now()}
```

- [ ] **Step 4: Allow `portfolio` in the profile schema**

In `cvprism/schemas/profile.schema.json`, inside `"properties"`, add this entry after `"verify": {...}` (mind the comma after the verify block's closing brace):

```json
    "portfolio": {
      "type": "object",
      "description": "Web portfolio settings (cvprism portfolio)",
      "properties": {
        "intro": {"type": "string", "description": "Your own short introduction at the top of the page"},
        "email": {"type": "boolean", "description": "Show your email address on the public page"}
      },
      "additionalProperties": false
    }
```

Check the file still parses: `.venv/Scripts/python -c "import json;json.load(open('cvprism/schemas/profile.schema.json'))"` (no output = fine).

- [ ] **Step 5: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: all PASS. If `test_collect_groups_work_by_project_newest_first` fails on `experience[1]["items"]` (the ADCP card), print `assign_position` for that card: the fixture card is dated 2020-01 inside the IIT position (2019-07 to 2024-02), so it should land there.

- [ ] **Step 6: Commit**

```bash
git add cvprism/compile/portfolio.py cvprism/schemas/profile.schema.json tests/unit/test_portfolio.py
git commit -m "feat(portfolio): collect all work grouped by project, with CV privacy rules"
```

---

### Task 4: `render`: the HTML page and `site.js`

**Files:**
- Modify: `cvprism/compile/portfolio.py`
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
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
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k "render or site_js"`
Expected: FAIL, `ImportError: cannot import name 'render'`

- [ ] **Step 3: Add `render` and `SITE_JS` to `cvprism/compile/portfolio.py`**

Add `import html` to the imports at the top, add `from .evidence import bullet_proof, is_https, short_url` (replacing the existing evidence import) and `from .site_style import BASE_CSS`. Then append:

```python
PORTFOLIO_CSS = BASE_CSS + """header{margin:0 0 18px}
.where{color:#5A6577;margin:0}
.links a{margin-right:14px}
h2{font-size:19px;margin:30px 0 10px}
.chips{display:none;flex-wrap:wrap;gap:8px;margin:0 0 8px}
.js .chips{display:flex}
.chips button{font:inherit;border:1px solid #CDD3DC;background:#fff;border-radius:999px;padding:4px 12px;cursor:pointer}
.chips button[aria-pressed=true]{background:#3346C8;border-color:#3346C8;color:#fff}
.card{background:#fff;border:1px solid #CDD3DC;border-radius:8px;padding:14px 16px;margin:0 0 12px}
.card h3{font-size:16px;margin:0}
.card ul{margin:8px 0 0;padding-left:20px}
.card li{margin:4px 0}
.tags{margin:6px 0 0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:6px}
.tags li{font-size:12.5px;background:#EEF1F5;border-radius:4px;padding:1px 7px;margin:0}
.proof{font-size:13px;margin-left:6px}
.skills{columns:2;padding-left:20px}
.act img{max-width:100%;height:auto}
footer{margin-top:34px;border-top:1px solid #CDD3DC;padding-top:14px}
@media (max-width:600px){.skills{columns:1}}
"""

SITE_JS = """document.documentElement.classList.add('js');
document.querySelectorAll('.chips button').forEach(function (b) {
  b.addEventListener('click', function () {
    var a = b.dataset.area;
    document.querySelectorAll('.chips button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
    document.querySelectorAll('.card[data-areas]').forEach(function (c) {
      c.hidden = a !== 'all' && c.dataset.areas.split(' ').indexOf(a) < 0;
    });
  });
});
"""


def _span(start: str | None, end: str | None, open_ended: bool = False) -> str:
    if not start:
        return ""
    if open_ended:
        return f"{start} – now"
    return start if not end or end == start else f"{start} – {end}"


def _proof(it: dict) -> str:
    e = html.escape
    if it["links"]:
        return "".join(f' <a class="proof" href="{e(u)}" rel="noopener">{e(short_url(u, 48))}</a>' for u in it["links"])
    if it["label"]:
        return f' <span class="proof muted">({e(it["label"])})</span>'
    return ""


def _card(title: str, sub: str, dates: str, areas: list[str], skills: list[str], items: list[dict]) -> str:
    e = html.escape
    lis = "".join(f"<li>{e(it['text'])}{_proof(it)}</li>" for it in items)
    tags = "".join(f"<li>{e(s)}</li>" for s in skills)
    return (f'<article class="card" data-areas="{e(" ".join(areas))}"><h3>{e(title)}</h3>'
            f'<p class="where">{e(" · ".join(x for x in (sub, dates) if x))}</p>'
            + (f'<ul class="tags">{tags}</ul>' if tags else "") + (f"<ul>{lis}</ul>" if lis else "") + "</article>")


def render(data: dict) -> str:
    e = html.escape
    who = " · ".join(x for x in (data.get("title"), data.get("city")) if x)
    links = "".join(f'<a href="{e(l["url"])}" rel="noopener">{e(l["label"] or l["url"])}</a>' for l in data["links"])
    if data.get("email"):
        links += f'<a href="mailto:{e(data["email"])}">{e(data["email"])}</a>'
    parts = [f'<header><h1>{e(data["name"] or "Portfolio")}</h1><p class="lede">{e(who)}</p>'
             f'<p class="links">{links}</p></header>']
    if not data["has_cards"]:
        parts.append('<p class="card">This portfolio is empty for now. Add your first achievement in cvprism (the '
                     "app's <b>Add achievement</b> page, or <code>cvprism log</code>), then build the portfolio "
                     "again.</p>")
    else:
        if data.get("intro"):
            parts.append(f'<p class="lede">{e(data["intro"])}</p>')
        if data["areas"]:
            chips = '<button type="button" data-area="all" aria-pressed="true">All</button>' + "".join(
                f'<button type="button" data-area="{e(a["key"])}" aria-pressed="false">{e(a["name"])}</button>'
                for a in data["areas"])
            parts.append(f'<nav class="chips" aria-label="Show work by area">{chips}</nav>')
        if data["experience"]:
            parts.append("<h2>Experience</h2>" + "".join(
                _card(x["title"], x["org"], _span(x["start"], x["end"], open_ended=not x["end"]), x["areas"],
                      [], x["items"]) for x in data["experience"]))
        if data["projects"]:
            parts.append("<h2>Projects</h2>" + "".join(
                _card(p["name"], p["where"], _span(p["start"], p["end"]), p["areas"], p["skills"], p["items"])
                for p in data["projects"]))
        if data["skills"]:
            months = lambda n: f", used {n} month{'s' if n != 1 else ''}" if n else ""  # noqa: E731
            parts.append('<h2>Skills</h2><ul class="skills">' + "".join(
                f"<li>{e(s['name'])} <span class='muted'>({e(s['level'])}{e(months(s['months']))})</span></li>"
                for s in data["skills"]) + "</ul>")
        if data["publications"]:
            rows = []
            for p in data["publications"]:
                t = f'<a href="{e(p["url"])}" rel="noopener">{e(p["title"])}</a>' if p.get("url") else e(p["title"])
                rows.append(f"<li>{t} <span class='muted'>{e(', '.join(x for x in (p['venue'], str(p['year'] or '')) if x))}</span></li>")
            parts.append("<h2>Publications</h2><ul>" + "".join(rows) + "</ul>")
        if data.get("activity"):
            parts.append(f'<h2>Commit activity</h2><div class="act"><img src="{e(data["activity"])}" '
                         'alt="Calendar of commits over the last year"></div>')
    foot = []
    for cv in data.get("cvs") or []:
        foot.append(f'<a href="{e(cv["file"])}">Download CV: {e(cv["label"])} (PDF)</a>')
    if data.get("verify_url"):
        foot.append(f'<a href="{e(data["verify_url"])}" rel="noopener">Verify my CV</a>')
    footer = (f'<footer><p class="links">{"".join(foot)}</p><p class="muted">Every line on this page comes from '
              "evidence recorded while the work happened. Links go to public proof; private work is listed without "
              f'its code. Built {e(data["built"][:10])} with <a href="https://github.com/sayantanonfire/cvprism">'
              "cvprism</a>.</p></footer>")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(data["name"] or "Portfolio")}</title><meta name="description" content="{e(data.get("intro") or who)}">
<style>{PORTFOLIO_CSS}</style></head>
<body><div class="spectrum" aria-hidden="true"></div><main>
{"".join(parts)}
{footer}
</main><script src="site.js" defer></script></body></html>
"""
```

- [ ] **Step 4: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add cvprism/compile/portfolio.py tests/unit/test_portfolio.py
git commit -m "feat(portfolio): one static page with filter chips and proof links"
```

---

### Task 5: `write`: the folder

**Files:**
- Modify: `cvprism/compile/portfolio.py`
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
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
    import pytest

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
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k write`
Expected: FAIL, `ImportError: cannot import name 'write'`

- [ ] **Step 3: Add `write` to `cvprism/compile/portfolio.py`**

Add `import shutil` to the imports, then append:

```python
SKIP_BUILD_DIRS = {"portfolio", "_postings"}


def default_out(cfg: dict) -> Path:
    return Path(cfg["vault_path"]) / "build" / "portfolio"


def _role_label(role_id: str, vault: Path) -> str:
    from .roles import RoleError, load_role

    try:
        return load_role(role_id, vault).get("title") or display_name(role_id)
    except (RoleError, OSError, ValueError):
        return display_name(role_id)


def _latest_cvs(build: Path) -> list[tuple[str, Path]]:
    """(role id, newest cv.pdf) for every role, leaving out one-off job-advert builds (jd-*)."""
    found = []
    if not build.is_dir():
        return found
    for role_dir in sorted(p for p in build.iterdir() if p.is_dir()):
        if role_dir.name in SKIP_BUILD_DIRS or role_dir.name == "jd" or role_dir.name.startswith(("_", "jd-")):
            continue
        stamps = sorted((d for d in role_dir.iterdir() if d.is_dir() and (d / "cv.pdf").is_file()),
                        key=lambda d: d.name)
        if stamps:
            found.append((role_dir.name, stamps[-1] / "cv.pdf"))
    return found


def _latest_activity(build: Path) -> Path | None:
    if not build.is_dir():
        return None
    svgs = [p for p in build.glob("*/*/commit-activity.svg") if p.parent.parent.name not in SKIP_BUILD_DIRS]
    return max(svgs, key=lambda p: p.parent.name) if svgs else None


def write(cfg: dict, out: Path | None = None, email: bool | None = None) -> Path:
    """Build the portfolio folder (index.html, site.js, downloads/, activity.svg). Replaces its own last build."""
    out = Path(out) if out else default_out(cfg)
    if out.exists():
        if not out.is_dir():
            raise PortfolioError(f"{out} is a file. Choose a folder for the portfolio.")
        if any(out.iterdir()) and not (out / LIST_FILE).is_file():
            raise PortfolioError(f"{out} is not empty and wasn't made by cvprism. Choose an empty or new folder, "
                                 "so nothing of yours is overwritten.")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    vault = Path(cfg["vault_path"])
    build = vault / "build"
    data = collect(cfg, email=email)
    data["cvs"] = []
    for role_id, pdf in _latest_cvs(build):
        (out / DOWNLOADS).mkdir(exist_ok=True)
        shutil.copyfile(pdf, out / DOWNLOADS / f"{role_id}.pdf")
        data["cvs"].append({"label": _role_label(role_id, vault), "file": f"{DOWNLOADS}/{role_id}.pdf"})
    act = _latest_activity(build)
    if act:
        shutil.copyfile(act, out / "activity.svg")
        data["activity"] = "activity.svg"
    (out / "index.html").write_text(render(data), encoding="utf-8")
    (out / "site.js").write_text(SITE_JS, encoding="utf-8")
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    (out / LIST_FILE).write_text("\n".join(files) + "\n", encoding="utf-8")
    return out
```

Note: `jd` is build_for_jd's fallback id, `jd-*` its usual one. The test's `hydrodynamics` and `applied-ai` are starter roles, so `_role_label` finds their titles.

- [ ] **Step 4: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add cvprism/compile/portfolio.py tests/unit/test_portfolio.py
git commit -m "feat(portfolio): write a self-contained folder with the latest CV of each role"
```

---

### Task 6: `publish`: to the root of the Pages site, safely

**Files:**
- Modify: `cvprism/compile/portfolio.py`
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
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

    import shutil as sh
    sh.rmtree(v / "build" / "applied-ai")  # the CV is gone: its download must go too, nothing else
    publish(write(cfg), vcfg, tmp_path / "work")
    check2 = tmp_path / "check2"
    _git("clone", "-q", str(bare), str(check2))
    assert not (check2 / "downloads" / "applied-ai.pdf").exists()
    assert (check2 / "cv" / "index.html").is_file() and (check2 / "README.md").is_file()


def test_publish_refuses_to_replace_a_home_page_it_did_not_make(home, tmp_path):
    import pytest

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
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k "publish or site_url"`
Expected: FAIL, `ImportError: cannot import name 'publish'`

- [ ] **Step 3: Add `publish`, `site_url` and `verify_cfg` to `cvprism/compile/portfolio.py`**

Add `import re` to the imports, then append:

```python
def site_url(vcfg: dict) -> str:
    u = (vcfg or {}).get("github_user")
    if u:
        return f"https://{u.lower()}.github.io/"
    m = re.match(r"^(https://[^/]+)/", str((vcfg or {}).get("url") or "") + "/")
    return m.group(1) + "/" if m else ""


def verify_cfg(cfg: dict) -> dict | None:
    """The verify page's GitHub Pages settings, which the portfolio shares; None when not set up."""
    v = _profile_file(cfg).get("verify") or None
    return v if v and v.get("repo") else None


def _safe_rel(rel: str) -> bool:
    p = Path(rel)
    return bool(rel) and not p.is_absolute() and ".." not in p.parts and "\\" not in rel


def publish(out: Path, vcfg: dict, work_dir: Path) -> str:
    """Put the portfolio folder at the root of the Pages site. Never touches the verify page's folder, and
    deletes only files the previous portfolio put there. Returns the site's address."""
    from .verify import open_site, push_site

    out = Path(out)
    sub = (vcfg.get("path") or "cv").strip("/")
    new = [r for r in (out / LIST_FILE).read_text(encoding="utf-8").split() if _safe_rel(r)]
    if any(r.split("/")[0] == sub for r in new):
        raise RuntimeError(f"the portfolio would overwrite your verify page's folder '{sub}'")
    git, branch = open_site(vcfg["repo"], work_dir)
    work_dir = Path(work_dir)
    listing = work_dir / LIST_FILE
    old = [r for r in (listing.read_text(encoding="utf-8").split() if listing.is_file() else []) if _safe_rel(r)]
    if (work_dir / "index.html").is_file() and "index.html" not in old:
        raise RuntimeError("your site already has its own home page (index.html) that cvprism didn't make. "
                           "Rename or delete it on GitHub, then publish again")
    for rel in old:
        if rel not in new and rel.split("/")[0] != sub:
            (work_dir / rel).unlink(missing_ok=True)
    for rel in new:
        (work_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out / rel, work_dir / rel)
    shutil.copyfile(out / LIST_FILE, listing)
    push_site(git, branch, f"cvprism: portfolio ({_now()[:10]})")
    return site_url(vcfg)
```

Note: `LIST_FILE` itself is not in its own list (the list is written after `files` is computed in `write`), so it is copied separately above.

- [ ] **Step 4: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add cvprism/compile/portfolio.py tests/unit/test_portfolio.py
git commit -m "feat(portfolio): publish to the root of the verify page's GitHub Pages site"
```

---

### Task 7: `cvprism portfolio` command

**Files:**
- Modify: `cvprism/cli.py` (add after the `export` command, around line 1009)
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
from typer.testing import CliRunner

runner = CliRunner()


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
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k cli`
Expected: FAIL, exit code 2 ("No such command 'portfolio'")

- [ ] **Step 3: Add the command to `cvprism/cli.py`** (directly after `export_cmd`)

```python
@app.command("portfolio")
def portfolio_cmd(
    out: Optional[Path] = typer.Option(None, "--out", help="Folder to write (default: vault/build/portfolio)."),
    publish: bool = typer.Option(False, "--publish",
                                 help="Also put it online at the root of your verify page's GitHub Pages site."),
    email: Optional[bool] = typer.Option(None, "--email/--no-email",
                                         help="Show your email address (default: profile portfolio.email, else no)."),
) -> None:
    """Build a web portfolio of all your work, grouped by project, with the proof behind every line."""
    from .compile import portfolio as P

    cfg = _cfg()
    if cfg.get("role") != "hub" or not cfg.get("vault_path"):
        _fail("Build the portfolio on your main computer: it has all your achievements.")
    try:
        folder = P.write(cfg, out, email=email)
    except P.PortfolioError as e:
        _fail(str(e))
    typer.echo(f"wrote {folder / 'index.html'}")
    if not publish:
        return
    vcfg = P.verify_cfg(cfg)
    if not vcfg:
        _fail("The portfolio folder is ready, but it wasn't put online: set up your verify page first "
              "(cvprism app > More > Verify page & QR code). The portfolio uses the same free site.")
    try:
        url = P.publish(folder, vcfg, paths.home() / "state" / "verify-site")
    except RuntimeError as e:
        _fail(f"The portfolio is in {folder}, but it wasn't put online: {e}")
    typer.echo(f"published: {url} (a new page can take a minute or two to appear)")
```

- [ ] **Step 4: Run the tests**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add cvprism/cli.py tests/unit/test_portfolio.py
git commit -m "feat(cli): cvprism portfolio [--out] [--publish] [--email]"
```

---

### Task 8: *Web portfolio* page in the app

**Files:**
- Modify: `cvprism/app/features.py`, `cvprism/app/guide.py`, `cvprism/app/pages.py`, `cvprism/app/server.py`
- Test: `tests/unit/test_portfolio.py`

- [ ] **Step 1: Write the failing tests** (append)

```python
import pytest

from cvprism.app.server import AppServer
from tests.unit.test_app import Client


@pytest.fixture
def hub(home, tmp_path):
    cfg = make_fixture_vault(tmp_path)
    s = AppServer()
    s.start()
    yield s, cfg
    s.stop()


def test_app_portfolio_page_build_and_preview(hub):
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
```

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py -q -k "app or feature"`
Expected: FAIL (`KeyError: 'portfolio'`, 404s)

- [ ] **Step 3: Declare the feature** in `cvprism/app/features.py`, after the `verify` line:

```python
    Feature("portfolio", "Web portfolio", "/portfolio", group="more", hub_only=True),
```

- [ ] **Step 4: Add the help text** in `cvprism/app/guide.py`

In `TIPS` (after the `"github_user"` entry) add:

```python
    "portfolio_email": "Show your email address on the public page so people can contact you. It's off unless you "
                       "tick this. Your phone number and street address are never put on the page.",
    "portfolio_publish": "Puts the page online at the main address of the free GitHub site you set up for the "
                         "verify page. Your verify page stays where it is. Untick to only make the folder.",
```

In `ABOUT` (after the `"verify"` entry) add:

```python
    "portfolio": "One web page that shows all your work, grouped by project, with the proof behind each line, "
                 "the same as on your CV. Private work keeps its skills but not its code. Make it here, look at "
                 "it, and put it online with one tick.",
```

- [ ] **Step 5: Add `portfolio_page`** to the end of `cvprism/app/pages.py`

```python
def portfolio_page(is_hub: bool, built: bool, folder: str, site: str, can_publish: bool, email_on: bool,
                   msg: str = "", error: bool = False) -> str:
    intro = "<h1>Web portfolio</h1>" + about("portfolio")
    if not is_hub:
        return intro + ("<p class='panel'>Your portfolio is made on your <b style='color:var(--main)'>main "
                        "computer</b>, which has all your achievements. Make it there.</p>")
    view = (f"<div class='panel'><b>Your portfolio is built.</b> <a href='/portfolio/view/index.html' "
            f"target='_blank' rel='noopener'>Open it</a><br><span class='muted'>Folder: {h(folder)}</span></div>"
            if built else "")
    if can_publish:
        pub = (f"<label class='check'><input type='checkbox' name='publish'> Put it online at "
               f"{h(site)}{tip('portfolio_publish')}</label>")
    else:
        pub = ("<p class='muted'>To put it online, first set up your <a href='/verify'>Verify page &amp; QR "
               "code</a>: the portfolio uses the same free site.</p>")
    return f"""{intro}{message(msg, error)}{view}
<form class="card" method="post" action="/portfolio"><input type="hidden" name="csrf" value="{{csrf}}">
<label class='check'><input type='checkbox' name='email'{' checked' if email_on else ''}> Show my email address{tip('portfolio_email')}</label>
{pub}
<button type="submit">{'Build again' if built else 'Build my portfolio'}</button></form>"""
```

- [ ] **Step 6: Wire the routes** in `cvprism/app/server.py`

(a) In `do_GET`, right after the two lines handling `/download/`:

```python
                if path.startswith("/portfolio/view/"):
                    return self._portfolio_file(cfg, path[len("/portfolio/view/"):])
```

(b) In `do_GET`, next to `if path == "/verify": return self._verify(cfg)`:

```python
                if path == "/portfolio":
                    return self._portfolio(cfg)
```

(c) In `do_POST`, next to `if path == "/verify": return self._post_verify(cfg, one)`:

```python
                if path == "/portfolio":
                    return self._post_portfolio(cfg, one)
```

(d) Add these methods right after `_post_verify`:

```python
            def _portfolio(self, cfg, msg: str = "", error: bool = False, code: int = 200):
                from ..compile import portfolio as P

                v = _vault(cfg)
                if v is None:
                    return self._page(200, "Web portfolio", "/portfolio",
                                      pages.portfolio_page(False, False, "", "", False, False))
                folder = P.default_out(cfg)
                vc = P.verify_cfg(cfg)
                return self._page(code, "Web portfolio", "/portfolio",
                                  pages.portfolio_page(True, (folder / "index.html").is_file(), str(folder),
                                                       P.site_url(vc) if vc else "", vc is not None,
                                                       P.email_default(cfg), msg, error))

            def _post_portfolio(self, cfg, one):
                from ..compile import portfolio as P
                from .verifypage import plain_error

                if _vault(cfg) is None:
                    return self._portfolio(cfg)
                try:
                    folder = P.write(cfg, email=bool(one("email")))
                except P.PortfolioError as e:
                    return self._portfolio(cfg, str(e), True, 400)
                if not one("publish"):
                    return self._portfolio(cfg, "Your portfolio is built. Open it to have a look.")
                vc = P.verify_cfg(cfg)
                if not vc:
                    return self._portfolio(cfg, "Your portfolio is built, but it wasn't put online: set up the "
                                                "Verify page & QR code first.", True)
                try:
                    url = P.publish(folder, vc, paths.home() / "state" / "verify-site")
                except RuntimeError as e:
                    why = str(e) if str(e).startswith("your site") else plain_error(str(e))
                    return self._portfolio(cfg, f"Your portfolio is built, but it wasn't put online: {why}.", True)
                return self._portfolio(cfg, f"Your portfolio is built and online at {url} (a new page can take a "
                                            "minute or two to appear).")

            def _portfolio_file(self, cfg: dict, rel: str):
                from ..compile import portfolio as P

                v = _vault(cfg)
                rel = urllib.parse.unquote(rel)
                if v is None or not rel or "\\" in rel or rel.startswith("/") or ".." in Path(rel).parts:
                    return self._send(400, b"bad path", "text/plain")
                root = P.default_out(cfg).resolve()
                target = (root / rel).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    return self._send(404, b"not found", "text/plain")
                ctypes = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                          ".svg": "image/svg+xml", ".pdf": "application/pdf"}
                self._send(200, target.read_bytes(), ctypes.get(target.suffix, "application/octet-stream"))
```

- [ ] **Step 7: Run the tests, then the app and guide suites**

Run: `.venv/Scripts/python -m pytest tests/unit/test_portfolio.py tests/unit/test_app.py tests/unit/test_guide.py tests/unit/test_verify_setup.py -q`
Expected: all PASS. If an app test counts menu entries, update its expected list to include "Web portfolio".

- [ ] **Step 8: Commit**

```bash
git add cvprism/app/features.py cvprism/app/guide.py cvprism/app/pages.py cvprism/app/server.py tests/unit/test_portfolio.py
git commit -m "feat(app): Web portfolio page: build, preview and publish with one tick"
```

---

### Task 9: Docs

**Files:**
- Create: `docs/adr/ADR-024-web-portfolio.md`
- Modify: `docs/adr/README.md`, `docs/guide/building-cvs.md`, `docs/guide/cli.md`, `docs/ROADMAP.md`, `CHANGELOG.md`, `docs/superpowers/specs/2026-12-09-web-portfolio-design.md`

- [ ] **Step 1: Write `docs/adr/ADR-024-web-portfolio.md`**

```markdown
# ADR-024: A web portfolio from the same evidence

- **Status:** Accepted
- **Date:** 2026-12-09
- **Spec:** [2026-12-09 Web portfolio design](../superpowers/specs/2026-12-09-web-portfolio-design.md)

## Context

A CV is cut down for one job. Multidisciplinary people need one place that shows all their work, and recruiters
increasingly look for a page they can browse. The roadmap listed "a web portfolio export" after cover letters.

## Decision

1. **`cvprism portfolio [--out] [--publish] [--email]`** and a *Web portfolio* app page write one static folder:
   `index.html`, `site.js` (filter chips), `downloads/<role>.pdf` (newest CV of each role, no one-off job-advert
   builds) and `activity.svg`. No AI: the page uses the cards' own words, so it always agrees with the CV.
2. **Grouped by project**, newest first, with experience cards per position and chips per area (card `dom`).
3. **Same privacy as a CV:** display names for confidential projects, *(private repository)* instead of links,
   city only, no phone or street address ever, email only when asked (`portfolio.email` or `--email`).
4. **Publishing reuses the verify page's GitHub Pages site** and puts the portfolio at its root. It never writes in
   the verify page's folder, deletes only files listed in its own `.cvprism-portfolio`, and refuses to replace an
   `index.html` it didn't make.

## Consequences

- One setup gives both a verify page and a portfolio at `https://<user>.github.io/`.
- The page is only as rich as the evidence; there is no AI polish to hide gaps.
- Themes, custom domains and per-role portfolios are left for later.
```

- [ ] **Step 2: Index it** in `docs/adr/README.md`, after the ADR-023 row:

```markdown
| [024](ADR-024-web-portfolio.md) | A web portfolio from the same evidence | Accepted |
```

- [ ] **Step 3: Guide section**, appended to `docs/guide/building-cvs.md`:

```markdown
## A web portfolio of all your work

`cvprism portfolio` (or **More → Web portfolio** in the app) makes one web page with all your work, grouped by
project. Every line shows its proof, like your CV: a link for public work, *(private repository)* for private
work. Visitors can filter by area (for example *Applied AI* or *Hydrodynamics*) and download your latest CVs.

- The folder is `vault/build/portfolio/`. Open `index.html` to look at it, or host the folder anywhere.
- `--publish` puts it at `https://YOUR-NAME.github.io/`, the same free site as your verify page (set that up
  first). Your verify page stays at `/cv`.
- Your email is shown only with `--email` (or `portfolio: {email: true}` in your profile). Your phone number and
  street address are never shown.
- Add your own introduction with `portfolio: {intro: "…"}` in your profile.
```

- [ ] **Step 4: Regenerate the CLI reference**

Run: `.venv/Scripts/python -m typer cvprism.cli utils docs --name cvprism --output docs/guide/cli.md`
Then `git diff --stat docs/guide/cli.md` should show only the new `cvprism portfolio` section added. If other sections changed, keep only the portfolio section (the file was generated the same way before).

- [ ] **Step 5: Roadmap and changelog**

In `docs/ROADMAP.md`, replace the Post-v1 line with:

```markdown
`cvprism hub serve` (native LAN mode), a team/lab mode (shared registry taxonomies), non-English cards.
Done after v1: cover letters from the same evidence (v1.9, ADR-023), a web portfolio (ADR-024).
```

In `CHANGELOG.md`, insert above `## 1.9.0 (2026-12-09)`:

```markdown
## Unreleased

### A web portfolio of all your work ([ADR-024](docs/adr/ADR-024-web-portfolio.md))
- **`cvprism portfolio`** and a new **More → Web portfolio** page in the app make one web page of all your work, grouped by project, with the proof behind every line, filter chips by area, your skills, publications, commit calendar and your latest CVs to download. No AI, so it always matches your CV.
- **One tick puts it online** at `https://YOUR-NAME.github.io/`, the same free site as your verify page, which stays at `/cv`. cvprism only ever replaces files it put there itself.
- **Private stays private:** confidential projects under their public name, no links to private code, no phone number or street address, and your email only if you ask for it.
```

- [ ] **Step 6: Note the planning decisions in the spec**

In `docs/superpowers/specs/2026-12-09-web-portfolio-design.md`:
- in the outputs table replace `` `cv/<role>.pdf` `` with `` `downloads/<role>.pdf` `` and add a row `` | `site.js` | the filter chips (a file, so the app's preview can run it) | ``;
- under *Command and outputs* add: "Publishing refuses to replace an `index.html` at the site root that cvprism didn't make. `--out` refuses a non-empty folder that cvprism didn't make. One-off job-advert builds (`jd-*`) are not offered for download."

- [ ] **Step 7: Commit**

```bash
git add docs/adr/ADR-024-web-portfolio.md docs/adr/README.md docs/guide/building-cvs.md docs/guide/cli.md docs/ROADMAP.md CHANGELOG.md docs/superpowers/specs/2026-12-09-web-portfolio-design.md
git commit -m "docs: web portfolio (ADR-024), guide, CLI reference, changelog"
```

---

### Task 10: Whole suite and a real look

- [ ] **Step 1: Full test suite**

Run: `.venv/Scripts/python -m pytest -q`
Expected: all PASS (about 411 + 25 new).

- [ ] **Step 2: Look at it in Chrome**

Run `cvprism demo` into a scratch home if no demo exists (see `docs/guide/getting-started.md`), then `cvprism app`, open the one-time link in Chrome, go to **More → Web portfolio**, press **Build my portfolio**, **Open it**. Check: chips filter the cards; private work shows *(private repository)*; no email; the layout holds at a phone width (resize the window to ~400 px). Fix anything awkward, rerun the suite, and commit with the exact paths changed.

- [ ] **Step 3: Push and open a PR**

```bash
git push -u origin web-portfolio
```

Open the PR on GitHub (Chrome) with base `main`, title "A web portfolio of all your work, with the proof behind every line", and a body listing what changed, the tests, and the manual check, ending with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`. Wait for CI to pass (macOS jobs that weren't picked up by a runner: re-run them).
