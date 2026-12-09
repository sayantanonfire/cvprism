"""Web portfolio (ADR-024): one public page of all your work, grouped by project, with the proof behind each line.

Built from the evidence cards with no AI, so it always agrees with the CV. It shows only what a CV would show:
confidential projects under their display name, private work with its skills but without its links, email only
when asked for, and never a phone number or a street address.
"""
from __future__ import annotations

import html
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .. import yamlio
from ..hub.registry import build_registry, display_name, seed, work_time
from .context import _load
from .draft import assign_position, card_bullet_text, project_label
from .evidence import bullet_proof, is_https, short_url
from .export import LEVELS
from .site_style import BASE_CSS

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


def _profile_file(cfg: dict) -> dict:
    if not cfg.get("vault_path"):
        return {}
    f = Path(cfg["vault_path"]) / "profile.yaml"
    return (yamlio.load(f) if f.is_file() else None) or {}


def email_default(cfg: dict) -> bool:
    return bool((_profile_file(cfg).get("portfolio") or {}).get("email"))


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
        projects.append(dict(g, name=project_label(ctx, profile), where=orgs.get(proj_pos.get(ctx) or "", ""),
                             position=proj_pos.get(ctx)))
    projects.sort(key=lambda g: g["latest"], reverse=True)
    if other:
        projects.append(dict(_group(other, by_id, profile, index, sd), name="Other work", where="", position=None))

    experience = []
    for p in sorted(positions, key=lambda p: str(p.get("start") or ""), reverse=True):
        g = _group(per_pos.get(p["id"], []), by_id, profile, index, sd)
        mine = [x for x in projects if x["position"] == p["id"]]
        areas = sorted(set(g["areas"]).union(*(x["areas"] for x in mine))) or sorted(p.get("dom") or [])
        experience.append(dict(g, title=p.get("title", ""), org=p.get("org", ""),
                               start=str(p.get("start") or "")[:7],
                               end=str(p["end"])[:7] if p.get("end") else None,
                               areas=areas, projects=[x["name"] for x in mine]))

    current = [p for p in positions if not p.get("end")] or positions
    title = max(current, key=lambda p: str(p.get("start") or "")).get("title", "") if current else ""

    intro = str(pf.get("intro") or "").strip()
    if not intro and strong:
        names: list[str] = []  # current work first (projects are newest first), then the rest
        for g in sorted(projects + experience, key=lambda g: g["latest"], reverse=True):
            for n in g["skills"]:
                if n not in names:
                    names.append(n)
        intro = f"{title or 'Work'} with hands-on, evidence-backed work in " + ", ".join(names[:5]) + "."

    show_email = bool(pf.get("email")) if email is None else bool(email)

    count: dict[str, int] = {}
    for g in projects + experience:
        if g["items"] or g.get("projects"):
            for a in g["areas"]:
                count[a] = count.get(a, 0) + 1
    areas = [{"key": k, "name": area_name(k)} for k in sorted(count, key=lambda k: (-count[k], area_name(k)))]

    skills = []
    if cards:
        reg = build_registry(cards, vault_id=cfg.get("vault_id", ""), epoch=1, rev=0, generated=_now(),
                             usage=usage)["skills"]
        # current skills first (year last used), then depth and use; beginner-level skills are left out, like
        # the small work they came from
        ranked = sorted((e for e in reg.values() if e["max_d"] >= 2),
                        key=lambda e: (-int(str(e["last"])[:4] or 0), -e["max_d"], -e.get("uses", 0), e["name"]))
        for e in ranked:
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
            "links": [{"label": link.get("label", ""), "url": link["url"]} for link in person.get("links") or []
                      if is_https(link.get("url"))],
            "email": (person.get("email") or None) if show_email else None,
            "intro": intro, "areas": areas, "experience": experience, "projects": projects,
            "skills": skills, "publications": pubs, "has_cards": bool(cards),
            "verify_url": (profile.get("verify") or {}).get("url"), "built": _now()}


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
.card .tags li{font-size:12.5px;background:#EEF1F5;border-radius:4px;padding:1px 7px;margin:0}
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
    document.querySelectorAll('.group').forEach(function (g) {
      g.hidden = !g.querySelector('.card:not([hidden])');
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


def _card(title: str, sub: str, dates: str, areas: list[str], skills: list[str], items: list[dict],
          projects: list[str] | None = None) -> str:
    e = html.escape
    lis = "".join(f"<li>{e(it['text'])}{_proof(it)}</li>" for it in items)
    tags = "".join(f"<li>{e(s)}</li>" for s in skills)
    proj = f'<p class="muted">Projects: {e(", ".join(projects))}</p>' if projects else ""
    return (f'<article class="card" data-areas="{e(" ".join(areas))}"><h3>{e(title)}</h3>'
            f'<p class="where">{e(" · ".join(x for x in (sub, dates) if x))}</p>'
            + (f'<ul class="tags">{tags}</ul>' if tags else "") + proj + (f"<ul>{lis}</ul>" if lis else "")
            + "</article>")


def _months(n: int) -> str:
    return f", used {n} month{'s' if n != 1 else ''}" if n else ""


def render(data: dict) -> str:
    e = html.escape
    who = " · ".join(x for x in (data.get("title"), data.get("city")) if x)
    links = "".join(f'<a href="{e(x["url"])}" rel="noopener">{e(x["label"] or x["url"])}</a>' for x in data["links"])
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
            parts.append('<section class="group"><h2>Experience</h2>' + "".join(
                _card(x["title"], x["org"], _span(x["start"], x["end"], open_ended=not x["end"]), x["areas"],
                      [], x["items"], x.get("projects")) for x in data["experience"]) + "</section>")
        if data["projects"]:
            parts.append('<section class="group"><h2>Projects</h2>' + "".join(
                _card(p["name"], p["where"], _span(p["start"], p["end"]), p["areas"], p["skills"], p["items"])
                for p in data["projects"]) + "</section>")
        if data["skills"]:
            parts.append('<h2>Skills</h2><ul class="skills">' + "".join(
                f"<li>{e(s['name'])} <span class='muted'>({e(s['level'])}{e(_months(s['months']))})</span></li>"
                for s in data["skills"]) + "</ul>")
        if data["publications"]:
            rows = []
            for p in data["publications"]:
                t = f'<a href="{e(p["url"])}" rel="noopener">{e(p["title"])}</a>' if p.get("url") else e(p["title"])
                venue, year = p.get("venue") or "", str(p.get("year") or "")
                meta = venue if year and year in venue else ", ".join(x for x in (venue, year) if x)
                rows.append(f"<li>{t} <span class='muted'>{e(meta)}</span></li>")
            parts.append("<h2>Publications</h2><ul>" + "".join(rows) + "</ul>")
        if data.get("activity"):
            parts.append(f'<h2>Commit activity</h2><div class="act"><img src="{e(data["activity"])}" '
                         'alt="Calendar of commits over the last year"></div>')
    foot = [f'<a href="{e(cv["file"])}">Download CV: {e(cv["label"])} (PDF)</a>' for cv in data.get("cvs") or []]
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
    """(role id, newest cv.pdf) for every role, leaving out one-off job-advert builds (jd, jd-*)."""
    found: list[tuple[str, Path]] = []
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

    out, work_dir = Path(out), Path(work_dir)
    sub = (vcfg.get("path") or "cv").strip("/")
    new = [r for r in (out / LIST_FILE).read_text(encoding="utf-8").split() if _safe_rel(r)]
    if any(r.split("/")[0] == sub for r in new):
        raise RuntimeError(f"the portfolio would overwrite your verify page's folder '{sub}'")
    git, branch = open_site(vcfg["repo"], work_dir)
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
