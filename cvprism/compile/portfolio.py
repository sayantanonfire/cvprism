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
            "links": [{"label": link.get("label", ""), "url": link["url"]} for link in person.get("links") or []
                      if is_https(link.get("url"))],
            "email": (person.get("email") or None) if show_email else None,
            "intro": intro, "areas": areas, "experience": experience, "projects": projects,
            "skills": skills, "publications": pubs, "has_cards": bool(cards),
            "verify_url": (profile.get("verify") or {}).get("url"), "built": _now()}
