"""Exports so your data outlives any tool (ADR-020): a full JSON bundle and JSON Resume (jsonresume.org)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__
from ..hub.registry import build_registry, work_time
from .context import _load

LEVELS = {1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert", 5: "Master"}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def bundle(cfg: dict) -> dict:
    cards, profile, usage, index = _load(cfg)
    reg = build_registry(cards, vault_id=cfg["vault_id"], epoch=1, rev=0, generated=_now(), usage=usage)
    return {"format": "cvprism-bundle", "v": 1, "exported": _now(), "cvprism": __version__,
            "profile": profile, "cards": sorted(cards, key=lambda c: (work_time(c), c["id"])),
            "registry": reg, "usage": usage, "links": index.links}


def json_resume(cfg: dict) -> dict:
    from .bibtex import parse_bibtex
    from .draft import deterministic_bullets
    from .roles import load_role

    cards, profile, usage, _index = _load(cfg)
    reg = build_registry(cards, vault_id=cfg["vault_id"], epoch=1, rev=0, generated=_now(), usage=usage)["skills"]
    person = profile.get("person") or {}
    role = load_role("applied-ai", None)
    role = dict(role, include={"min_depth": 2})
    strong = [c for c in cards if int(c["d"]) >= 2 or c.get("k") == "work"]
    bullets = deterministic_bullets(sorted(strong, key=lambda c: work_time(c), reverse=True), profile, role)
    loc = person.get("location") or ""
    basics = {"name": person.get("name", ""), "label": (profile.get("positions") or [{}])[0].get("title", ""),
              "email": person.get("email", ""), "phone": person.get("phone", ""),
              "location": {"address": loc, "city": loc.split(",")[0].strip()} if loc else {},
              "profiles": [{"network": l.get("label", ""), "url": l.get("url", "")} for l in person.get("links") or []]}
    work = []
    for p in sorted(profile.get("positions") or [], key=lambda p: str(p.get("start")), reverse=True):
        item = {"name": p.get("org", ""), "position": p.get("title", ""), "startDate": str(p.get("start") or ""),
                "highlights": [b["text"] + (f" ({b['project']})" if b.get("project") else "")
                               for b in bullets["positions"].get(p["id"], [])][:8]}
        if p.get("end"):
            item["endDate"] = str(p["end"])
        if p.get("location"):
            item["location"] = p["location"]
        work.append(item)
    education = [{"institution": e.get("institution", ""), "area": e.get("field", ""), "studyType": e.get("degree", ""),
                  "endDate": str(e.get("end", ""))} for e in profile.get("education") or []]
    skills = [{"name": e["name"], "level": LEVELS.get(e["max_d"], ""),
               "keywords": [f"L{d} since {m}" for m, d in e.get("hist") or []]}
              for s, e in sorted(reg.items(), key=lambda kv: (-kv[1]["max_d"], -kv[1].get("uses", 0)))]
    pubs = []
    bib = ((profile.get("publications") or {}).get("bibtex"))
    if bib and cfg.get("vault_path") and (Path(cfg["vault_path"]) / bib).is_file():
        for e in parse_bibtex((Path(cfg["vault_path"]) / bib).read_text(encoding="utf-8")):
            pubs.append({"name": e["title"], "publisher": e["venue"], "releaseDate": e["year"],
                         **({"url": f"https://doi.org/{e['doi']}"} if e.get("doi") else {})})
    certificates = [{"name": c.get("name", ""), "issuer": c.get("issuer", ""), "date": str(c.get("date", ""))}
                    for c in profile.get("certifications") or []]
    return {"$schema": "https://raw.githubusercontent.com/jsonresume/resume-schema/v1.0.0/schema.json",
            "basics": basics, "work": work, "education": education, "skills": skills, "publications": pubs,
            "certificates": certificates,
            "meta": {"version": "v1.0.0", "lastModified": _now(),
                     "cvprism": {"version": __version__,
                                 "evidence": "Every highlight is backed by a cvprism evidence card; see the cvprism "
                                             "bundle export for proof links and dates."}}}


def write(cfg: dict, fmt: str, out: Path) -> Path:
    data = bundle(cfg) if fmt == "json" else json_resume(cfg)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
