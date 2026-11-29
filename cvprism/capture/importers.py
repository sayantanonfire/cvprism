"""Bootstrap a vault from what people already have: a LinkedIn data export or an existing CV (M6).

Imported claims are self-reported, so every card is flagged `needs_review`. LinkedIn's skill list
becomes depth-1 cards (known to the novelty filter, excluded from CVs by default min_depth 2).
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .. import llm, yamlio
from ..novelty.ids import slugify
from .manual import load_knowledge, load_redactor
from .pipeline import build_and_emit, utcnow
from .prompts import EXTRACT_PROMPT, EXTRACT_SCHEMA

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                      "nov", "dec"], 1)}


@dataclass
class ImportReport:
    cards: int = 0
    known: int = 0
    positions: int = 0
    education: int = 0
    certifications: int = 0
    skipped_files: int = 0
    skipped_lines: int = 0
    notes: list[str] = field(default_factory=list)


def li_date(s: str | None) -> str | None:
    """'Mar 2024' -> '2024-03'; '2019' -> '2019'; '' -> None."""
    s = (s or "").strip()
    if not s:
        return None
    m = re.match(r"([A-Za-z]{3})[a-z]*\.?\s+(\d{4})", s)
    if m and m.group(1).lower() in MONTHS:
        return f"{m.group(2)}-{MONTHS[m.group(1).lower()]:02d}"
    m = re.search(r"\d{4}", s)
    return m.group(0) if m else None


def _read_csvs(src: Path) -> dict[str, list[dict]]:
    files: dict[str, str] = {}
    if src.is_file() and src.suffix.lower() == ".zip":
        with zipfile.ZipFile(src) as zf:
            for n in zf.namelist():
                if n.lower().endswith(".csv"):
                    files[Path(n).name] = zf.read(n).decode("utf-8-sig", errors="replace")
    elif src.is_dir():
        for p in src.glob("*.csv"):
            files[p.name] = p.read_text(encoding="utf-8-sig", errors="replace")
    else:
        raise FileNotFoundError(f"{src} is not a LinkedIn export folder or .zip")
    out = {}
    for name, text in files.items():
        lines = text.splitlines()
        # some exports start with a "Notes:" preamble before the header row
        start = next((i for i, ln in enumerate(lines) if "," in ln and not ln.lower().startswith("notes")), 0)
        out[name] = list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))
    return out


def _skills_in(text: str) -> list[str]:
    from ..compile.jd import extract_jd_deterministic

    return extract_jd_deterministic(text)["skills"][:5]


def _llm_cards(text: str, source: str, cfg: dict, known) -> list[dict]:
    ext = cfg.get("extraction") or {}
    digest = json.dumps({"source": source, "text": text[:12000]}, ensure_ascii=False)
    prompt = EXTRACT_PROMPT.format(known=", ".join(sorted(known.skills)[:300]) or "(none yet)", digest=digest)
    res = llm.run_json(prompt, EXTRACT_SCHEMA, model=ext.get("model"), timeout=int(ext.get("timeout_s", 120)))
    return [c for c in res.get("cards", []) if isinstance(c, dict)]


def _emit(fields: dict, cfg: dict, known, redactor, rep: ImportReport, source_text: str, when: str | None,
          ref: str) -> None:
    oc = build_and_emit(fields, cfg=cfg, known=known, src="import", source_text=source_text, redactor=redactor,
                        flags=["needs_review"], ref=ref, when=when)
    if oc.card:
        rep.cards += 1
    elif not oc.dropped:
        rep.known += 1


def _text_cards(text: str, source: str, t: str | None, cfg: dict, known, redactor, rep: ImportReport,
                use_llm: bool, fallback_txt: str | None = None) -> None:
    if use_llm:
        try:
            for cand in _llm_cards(text, source, cfg, known):
                _emit(cand, cfg, known, redactor, rep, text, t, ref=source)
            return
        except llm.LLMUnavailable as e:
            rep.notes.append(f"Claude unavailable ({e}); used keyword matching")
    skills = _skills_in(text)
    if skills:
        txt = " ".join((fallback_txt or text).split())
        _emit({"txt": txt, "s": skills, "d": 2, "conf": 0.6}, cfg, known, redactor, rep, text, t, ref=source)


def _merge_list(existing: list, new: list, key) -> tuple[list, int]:
    have = {key(e) for e in existing}
    added = [n for n in new if key(n) not in have]
    return existing + added, len(added)


def import_linkedin(src: Path, cfg: dict, *, use_llm: bool = True) -> ImportReport:
    rep = ImportReport()
    data = _read_csvs(Path(src))
    known = load_knowledge(cfg["device_id"])
    redactor = load_redactor(cfg)

    if cfg.get("role") == "hub" and cfg.get("vault_path"):
        pf = Path(cfg["vault_path"]) / "profile.yaml"
        prof = (yamlio.load(pf) if pf.is_file() else None) or {"v": 1, "person": {"name": "Your Name"}}
        person = prof.setdefault("person", {})
        for row in data.get("Profile.csv", [])[:1]:
            full = " ".join(x for x in [row.get("First Name", "").strip(), row.get("Last Name", "").strip()] if x)
            if full and person.get("name") in (None, "", "Your Name"):
                person["name"] = full
            if row.get("Geo Location") and not person.get("location"):
                person["location"] = row["Geo Location"].strip()
            urls = re.findall(r"https?://[^\s,\]]+", row.get("Websites", "") or "")
            links = person.setdefault("links", [])
            for u in urls:
                if all(l.get("url") != u for l in links):
                    label = "GitHub" if "github.com" in u else "Website"
                    links.append({"label": label, "url": u})
            if not links:
                person.pop("links")
        new_pos = []
        for row in data.get("Positions.csv", []):
            start = li_date(row.get("Started On"))
            if not (row.get("Company Name") and row.get("Title") and start):
                continue
            p = {"id": slugify(f"{row['Company Name']}-{start}")[:40], "title": row["Title"].strip(),
                 "org": row["Company Name"].strip(), "start": start, "end": li_date(row.get("Finished On"))}
            if row.get("Location"):
                p["location"] = row["Location"].strip()
            new_pos.append(p)
        prof["positions"], rep.positions = _merge_list(prof.get("positions") or [], new_pos,
                                                       lambda p: (p["org"].lower(), p["title"].lower(), str(p["start"])))
        new_edu = []
        for row in data.get("Education.csv", []):
            if row.get("School Name"):
                e = {"degree": (row.get("Degree Name") or "Studies").strip(), "institution": row["School Name"].strip(),
                     "end": li_date(row.get("End Date")) or li_date(row.get("Start Date")) or ""}
                if li_date(row.get("Start Date")):
                    e["start"] = li_date(row.get("Start Date"))
                new_edu.append(e)
        prof["education"], rep.education = _merge_list(prof.get("education") or [], new_edu,
                                                       lambda e: (e["institution"].lower(), e["degree"].lower()))
        new_cert = [{"name": r["Name"].strip(), "issuer": (r.get("Authority") or "").strip() or "-",
                     "date": li_date(r.get("Started On")) or ""}
                    for r in data.get("Certifications.csv", []) if r.get("Name")]
        prof["certifications"], rep.certifications = _merge_list(prof.get("certifications") or [], new_cert,
                                                                 lambda c: c["name"].lower())
        yamlio.dump(prof, pf)
    else:
        rep.notes.append("profile facts are only written on the hub; cards were still captured here")

    for row in data.get("Skills.csv", []):
        name = (row.get("Name") or "").strip()
        if name:
            _emit({"txt": f"Lists {name} as a skill on LinkedIn (self-reported)", "s": [name], "d": 1, "conf": 0.6},
                  cfg, known, redactor, rep, "", None, ref="linkedin:skills")
    for row in data.get("Positions.csv", []):
        desc = (row.get("Description") or "").strip()
        start = li_date(row.get("Started On"))
        if desc:
            _text_cards(desc, "linkedin:position", start, cfg, known, redactor, rep, use_llm)
    return rep


def cv_text(path: Path) -> tuple[str, list[str]]:
    """(full text, bullet-like lines)."""
    suf = path.suffix.lower()
    if suf == ".docx":
        import docx

        doc = docx.Document(str(path))
        paras = [p for p in doc.paragraphs if p.text.strip()]
        bullets = [p.text.strip() for p in paras if "list" in (p.style.name or "").lower()]
        return "\n".join(p.text for p in paras), bullets
    if suf == ".pdf":
        try:
            import pypdf
        except ImportError as e:
            raise ValueError("Reading PDFs needs `pip install pypdf` (or save your CV as .docx/.md)") from e
        text = "\n".join(page.extract_text() or "" for page in pypdf.PdfReader(str(path)).pages)
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
    bullets = [re.sub(r"^\s*[-*•●▪]\s+", "", ln).strip() for ln in text.splitlines()
               if re.match(r"^\s*[-*•●▪]\s+\S", ln)]
    return text, bullets


_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_ONE = rf"(?:{_MON}\s+(\d{{4}})|(\d{{1,2}})/(\d{{4}})|(\d{{4}}))"
_RANGE = re.compile(rf"{_ONE}\s*(?:-|–|—|to)\s*(?:{_ONE}|present|current|now|today)", re.I)
_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                       "dec"), 1)}
_BULLET = re.compile(r"^\s*[-*•●▪]\s+")
CV_SUFFIXES = (".docx", ".md", ".txt", ".pdf")


def _range_start(line: str) -> str | None:
    m = _RANGE.search(line)
    if not m or len(line) > 140:
        return None
    mon, y1, mm, y2, y3 = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
    if y1:
        return f"{y1}-{_MONTHS[mon.lower()[:3]]:02d}"
    if y2 and 1 <= int(mm) <= 12:
        return f"{y2}-{int(mm):02d}"
    return y3


def cv_sections(text: str) -> list[tuple[str | None, list[str]]]:
    """Split a CV into (start date of the job/study it belongs to, lines). Lines before any dated header: None."""
    out: list[tuple[str | None, list[str]]] = [(None, [])]
    for ln in text.splitlines():
        if not ln.strip():
            continue
        start = _range_start(ln)
        if start:
            out.append((start, []))
        else:
            out[-1][1].append(ln.strip())
    return [(w, ls) for w, ls in out if ls]


def _norm_line(s: str) -> str:
    import hashlib

    return hashlib.sha1(re.sub(r"[^a-z0-9]+", " ", _BULLET.sub("", s).lower()).strip().encode()).hexdigest()[:12]


def _import_state() -> tuple[Path, dict]:
    from .. import paths

    f = paths.home() / "state" / "imported_cvs.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    return f, {"files": set(data.get("files", [])), "lines": set(data.get("lines", []))}


def import_cv(path: Path, cfg: dict, *, use_llm: bool = True) -> ImportReport:
    """Import one old CV or a whole folder of them (oldest file first).

    To save tokens, a file imported before is skipped entirely, and lines already seen in any earlier CV are
    removed before anything is sent to the AI. Lines under a dated job header get that date as the work date.
    """
    import hashlib

    path = Path(path)
    if path.is_dir():
        files = sorted((f for f in path.rglob("*") if f.suffix.lower() in CV_SUFFIXES and f.is_file()),
                       key=lambda f: (f.stat().st_mtime, f.name))
    elif path.is_file():
        files = [path]
    else:
        raise FileNotFoundError(path)
    rep = ImportReport()
    state_file, state = _import_state()
    known = load_knowledge(cfg["device_id"])
    redactor = load_redactor(cfg)
    ai_ok = use_llm
    for f in files:
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        if digest in state["files"]:
            rep.skipped_files += 1
            continue
        try:
            text, _ = cv_text(f)
        except ValueError as e:
            rep.notes.append(f"{f.name}: {e}")
            continue
        for when, lines in cv_sections(text):
            new = []
            for ln in lines:
                h = _norm_line(ln)
                if h in state["lines"] or len(ln) < 8:
                    rep.skipped_lines += h in state["lines"]
                    continue
                state["lines"].add(h)
                new.append(ln)
            if not new:
                continue
            if ai_ok:
                try:
                    block = "\n".join(new)
                    for ch in [block[i:i + 6000] for i in range(0, len(block), 6000)]:
                        for cand in _llm_cards(ch, "existing CV", cfg, known):
                            _emit(cand, cfg, known, redactor, rep, ch, when, ref="cv-import")
                    continue
                except llm.LLMUnavailable as e:
                    ai_ok = False
                    rep.notes.append(f"AI unavailable ({e}); used keyword matching on bullet points")
            for b in new:
                if _BULLET.match(b) or f.suffix.lower() == ".docx":
                    b = _BULLET.sub("", b)
                    _text_cards(b, "cv-import", when, cfg, known, redactor, rep, use_llm=False, fallback_txt=b[:220])
        state["files"].add(digest)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps({"files": sorted(state["files"]), "lines": sorted(state["lines"])}),
                          encoding="utf-8")
    return rep


__all__ = ["import_linkedin", "import_cv", "li_date", "utcnow"]
