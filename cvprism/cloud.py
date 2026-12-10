"""Readable outputs for everyone (ADR-021).

- `My CVs/` in the vault: the latest CV of every kind, in folders and files named in plain words.
- A `CV Prism` folder in Google Drive (or OneDrive, Dropbox, any synced folder): career context for any AI,
  the CVs, proof and an optional backup. Small (well under 1 MB), only changed files are rewritten, so it
  costs little space and upload. Open it from any computer or phone while travelling.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

MY_CVS = "My CVs"
DEFAULT_NAME = "CV Prism"
_BAD = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')

# build-folder file -> plain name (CV files get the person's name)
EXTRAS = {"evidence.md": "Proof for every line.md", "ats.md": "ATS check.md",
          "gaps.md": "Skills the job asks for.md", "quality.md": "Writing check.md",
          "commit-activity.svg": "Commit activity.svg"}


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", _BAD.sub(" - ", s)).strip(" -.") or "CV"


def folder_name(role: dict) -> str:
    rid, title = role.get("id", ""), clean(str(role.get("title") or role.get("id") or "CV"))
    if role.get("kind") == "academic" or rid == "academic":
        return "Academic CV"
    if rid == "complete":
        return "Complete CV (everything)"
    if rid.startswith("jd-"):
        return re.sub(r"( - )+", " - ", f"Job application - {title}")
    return f"Industry CV - {title}"


def refresh_my_cvs(vault: Path, out: Path, role: dict, person: str) -> Path:
    """Replace My CVs/<plain name>/ with this build's files under readable names."""
    dest = Path(vault) / MY_CVS / folder_name(role)
    if dest.is_dir():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    label = "Academic" if folder_name(role) == "Academic CV" else clean(str(role.get("title") or "CV"))
    base = clean(f"{person} - {label} CV") if person else clean(f"{label} CV")
    for ext in ("pdf", "docx", "md"):
        if (out / f"cv.{ext}").is_file():
            shutil.copyfile(out / f"cv.{ext}", dest / f"{base}.{ext}")
    for src, name in EXTRAS.items():
        if (out / src).is_file():
            shutil.copyfile(out / src, dest / name)
    (dest / "About this folder.txt").write_text(
        f"{folder_name(role)}\n\nBuilt by cvprism on {datetime.now():%d %B %Y at %H:%M}.\n"
        f"Send the PDF or Word file to employers. 'Proof for every line' shows the evidence behind each CV line.\n"
        f"Older versions are kept in the vault's build folder: {out}\n", encoding="utf-8")
    return dest


LETTERS = "Cover letters"


def save_letter(vault: Path, out: Path, person: str, label: str) -> Path:
    """Copy a cover letter to My CVs/Cover letters/<person> - Cover letter - <company or job>.* (latest wins)."""
    dest = Path(vault) / MY_CVS / LETTERS
    dest.mkdir(parents=True, exist_ok=True)
    base = clean(" - ".join(x for x in (person, "Cover letter", label) if x))
    for ext in ("docx", "txt"):
        if (out / f"letter.{ext}").is_file():
            shutil.copyfile(out / f"letter.{ext}", dest / f"{base}.{ext}")
    return dest


# ---- the cloud folder -----------------------------------------------------------------------------------

def detect() -> list[Path]:
    """Google Drive for desktop folders on this computer, best first (then OneDrive / Dropbox)."""
    home = Path.home()
    cands: list[Path] = []
    if os.name == "nt":
        for letter in "GHIJKLMNOPQRSTUVWXYZDEF":
            cands.append(Path(f"{letter}:/My Drive"))
    cands += sorted((home / "Library" / "CloudStorage").glob("GoogleDrive-*/My Drive"))
    cands += [home / "Google Drive" / "My Drive", home / "Google Drive", home / "My Drive", home / "GoogleDrive"]
    for env in ("OneDrive", "OneDriveConsumer"):
        if os.environ.get(env):
            cands.append(Path(os.environ[env]))
    cands += [home / "OneDrive", home / "Dropbox"]
    out, seen = [], set()
    for c in cands:
        try:
            if c.is_dir() and str(c) not in seen:
                seen.add(str(c))
                out.append(c)
        except OSError:
            continue
    return out


def target(cfg: dict) -> Path | None:
    f = (cfg.get("cloud") or {}).get("folder")
    return Path(f) if f else None


START_HERE = """CV Prism: your career, ready to use anywhere
==============================================

This folder is kept up to date by cvprism on {computer}. Last update: {when}.

CVs
    One folder per kind of CV (academic, industry roles, job applications). Each has the
    CV as PDF and Word, plus "Proof for every line", which shows the evidence behind each line.
    Upload the PDF or Word file to LinkedIn, job portals or e-mail.

Career context for AI
    Your whole work history as short, dated evidence, written for AI assistants.
    Open "How to use with any AI.txt" for ready-made requests you can copy.
    - career-context.md        about {big:,} tokens: paste into ChatGPT, Gemini, Claude, Copilot...
    - career-context-short.md  about {small:,} tokens: for small or free AI plans
    - career-context.json      the same as structured data, for tools
    - skill growth.txt         how your skills grew, year by year

Proof
    Commit activity across your accounts and computers, when you have turned that on.

Everything here is a copy: your full evidence stays in your cvprism vault. Deleting this folder loses nothing.
"""

HOW_TO_AI = """Use your career context with any AI
====================================

1. Open career-context.md (or career-context-short.md for a small AI plan) and copy everything.
2. Paste it into the AI chat, then add one of these requests:

   - Write a one-page CV for this job, using only the facts above and keeping the card ids
     so I can check every line: [paste the job posting]
   - Write a cover letter for this job. Use only the facts above: [paste the job posting]
   - Write my LinkedIn "About" section (under 1,500 characters) from the facts above.
   - Which skills in this job posting do I have evidence for, and which are missing? [posting]
   - Prepare me for an interview for this job: list likely questions and the evidence I should
     mention for each one. [posting]
   - Summarise how my skills grew over the years, in five sentences.

3. Check the result. Every fact should come from the context. If the AI adds something
   you didn't do, delete it: honest CVs are the point of cvprism.

Tip: AI assistants that support MCP (Claude Code, Codex CLI, Gemini CLI) can read your evidence
directly with `cvprism mcp`. See https://sayantanonfire.github.io/cvprism/guide/any-ai/
"""


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class _Writer:
    def __init__(self, root: Path):
        self.root, self.changed, self.bytes, self.keep = root, 0, 0, set()

    def put(self, rel: str, data: bytes | str) -> None:
        b = data.encode("utf-8") if isinstance(data, str) else data
        p = self.root / rel
        self.keep.add(rel.replace("\\", "/"))
        self.bytes += len(b)
        if p.is_file() and _sha(p.read_bytes()) == _sha(b):
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".cvprism-tmp")
        tmp.write_bytes(b)
        os.replace(tmp, p)
        self.changed += 1


def collect(cfg: dict) -> dict[str, bytes]:
    """Every file of the CV Prism folder, by path inside it. Shared by the local folder and Google Drive."""
    from .compile.context import build_context, timeline_text

    if cfg.get("role") != "hub":
        raise RuntimeError("The CV Prism folder is written by your main computer (it has the full evidence). "
                           "Do this there.")
    c = cfg.get("cloud") or {}
    vault = Path(cfg["vault_path"])
    big = int(c.get("context_tokens") or 4000)
    small = min(1500, big)
    formats = set(c.get("formats") or ["pdf", "docx", "md"])
    out: dict[str, bytes] = {}

    def put(rel: str, data: bytes | str) -> None:
        out[rel] = data.encode("utf-8") if isinstance(data, str) else data

    put("Start here.txt", START_HERE.format(computer=cfg.get("name", "your hub"),
                                            when=f"{datetime.now():%d %B %Y}", big=big, small=small))
    put("Career context for AI/career-context.md", build_context(cfg, max_tokens=big).text)
    put("Career context for AI/career-context-short.md", build_context(cfg, max_tokens=small).text)
    put("Career context for AI/career-context.json", build_context(cfg, max_tokens=big * 2, fmt="json").text)
    put("Career context for AI/skill growth.txt", timeline_text(cfg))
    put("Career context for AI/How to use with any AI.txt", HOW_TO_AI)
    my = vault / MY_CVS
    if my.is_dir():
        for f in sorted(my.rglob("*")):
            if not f.is_file():
                continue
            ext = f.suffix.lower().lstrip(".")
            if ext in ("pdf", "docx", "md") and f.name not in EXTRAS.values() and ext not in formats:
                continue
            if f.name in ("Commit activity.svg", "Writing check.md"):
                continue  # one calendar copy lives in Proof/; writing notes are for you, kept in the vault
            put(f"CVs/{f.relative_to(my).as_posix()}", f.read_bytes())
    from . import activity

    act = activity.for_vault(vault)
    if act:
        put("Proof/Commit activity.svg", act[0])
        put("Proof/Commit activity.txt", act[1] + "\n")
    if c.get("backup"):
        from .compile.export import bundle

        put("Backup/cvprism-backup.json", json.dumps(bundle(cfg), indent=1, ensure_ascii=False) + "\n")
    return out


def update(cfg: dict) -> list[str]:
    if cfg.get("role") != "hub":
        raise RuntimeError("The CV Prism cloud folder is written by your hub (it has the full evidence). Run this there.")
    root = target(cfg)
    if root is None:
        raise RuntimeError("No cloud folder set. Run `cvprism cloud set` first.")
    files = collect(cfg)
    root.mkdir(parents=True, exist_ok=True)
    w = _Writer(root)
    for rel, data in files.items():
        w.put(rel, data)
    # remove files cvprism wrote earlier that no longer exist (e.g. a deleted CV kind); never touch others
    index = root / ".cvprism-files.json"
    old = set(json.loads(index.read_text(encoding="utf-8"))) if index.is_file() else set()
    removed = 0
    for rel in sorted(old - w.keep):
        p = root / rel
        if p.is_file():
            p.unlink()
            removed += 1
            try:
                p.parent.rmdir()
            except OSError:
                pass
    index.write_text(json.dumps(sorted(w.keep), indent=0), encoding="utf-8")
    return [f"cloud folder: {root}",
            f"{w.changed} file(s) changed, {removed} removed, {len(w.keep)} in total, {w.bytes / 1024:.0f} KB"]


def auto_update(cfg: dict) -> list[str]:
    """Called after a hub build or sync: the local cloud folder (`cloud.auto`) and Google Drive (signed in,
    `google.auto`). Never raises."""
    if cfg.get("role") != "hub":
        return []
    out: list[str] = []
    if (cfg.get("cloud") or {}).get("auto") and target(cfg):
        try:
            out += update(cfg)
        except Exception as e:  # noqa: BLE001 - a missing drive must never break a build
            out.append(f"cloud folder not updated: {e}")
    from . import google_drive

    out += google_drive.auto_upload(cfg)
    return out
