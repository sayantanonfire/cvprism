"""Verify page and fingerprint (ADR-015). Self-hosted on a GitHub Pages repo the user owns.

The fingerprint proves a CV file was not changed after cvprism built it. It does not prove the claims:
the public links do that. The page says so plainly.
"""
from __future__ import annotations

import hashlib
import html
import json
import shutil
import subprocess
from pathlib import Path

from .evidence import LEVEL_LABEL, no_link_text, short_url

PAGE_CSS = """.act{overflow-x:auto}.act svg{max-width:100%;height:auto}
body{margin:0;background:#EEF1F5;color:#1A2230;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.spectrum{height:6px;background:linear-gradient(90deg,#3346C8 0 20%,#2A9D8F 20% 40%,#E9C46A 40% 60%,#F4A261 60% 80%,#E5533D 80%)}
main{max-width:860px;margin:0 auto;padding:36px 22px 60px}
h1{font-size:28px;margin:0 0 4px}
.lede{color:#5A6577;margin:0 0 24px}
.fp{background:#fff;border:1px solid #CDD3DC;border-radius:8px;padding:14px 16px;margin:0 0 26px;display:flex;gap:18px;align-items:center}
.fp img{width:110px;height:110px}
code{font-size:12.5px;word-break:break-all}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #CDD3DC;border-radius:8px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid #E3E7ED;vertical-align:top}
th{font-weight:600;background:#F6F8FB}
a{color:#0052CC}
.lvl{white-space:nowrap}
.muted{color:#5A6577}
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_manifest(cv: dict, bullets: list[dict], out_dir: Path, built: str, role: str) -> dict:
    main = next((n for n in ("cv.pdf", "cv.docx", "cv.md") if (out_dir / n).exists()), "cv.md")
    return {
        "v": 1,
        "name": cv["person"]["name"],
        "headline": cv.get("headline"),
        "role": role,
        "built": built,
        "file": main,
        "sha256": sha256_file(out_dir / main),
        "files": {n: sha256_file(out_dir / n) for n in ("cv.pdf", "cv.docx", "cv.md") if (out_dir / n).exists()},
        "bullets": bullets,
    }


def verify_pdf(path: Path, manifest: dict) -> bool:
    digest = sha256_file(path)
    return digest == manifest.get("sha256") or digest in (manifest.get("files") or {}).values()


def qr_svg(url: str) -> str:
    import io

    import segno

    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", scale=4, border=2, dark="#1A2230")
    return buf.getvalue().decode("utf-8")


def qr_png(url: str, path: Path) -> Path:
    import segno

    segno.make(url, error="m").save(str(path), kind="png", scale=6, border=2, dark="#1A2230")
    return path


def page_html(manifest: dict, page_url: str | None, activity_svg: str | None = None,
              activity_note: str | None = None) -> str:
    e = html.escape
    act = ""
    if activity_svg:
        act = (f'<h2>Commit activity</h2><div class="act">{activity_svg}</div>'
               f'<p class="muted">{e(activity_note or "")}. GitHub counts come from the public profiles the candidate chose '
               f'to include and can be compared there; other commits were recorded by cvprism on the candidate\'s own '
               f'computers, each counted once. This shows steady work; it is not a certificate.</p>')
    rows = []
    for b in manifest["bullets"]:
        if b.get("links"):
            proof = " ".join(f'<a href="{e(u)}" rel="noopener">{e(short_url(u))}</a>' for u in b["links"])
        elif b.get("label"):
            proof = f'<span class="muted">{e(b["label"])}</span>'
        else:
            proof = f'<span class="muted">{e(no_link_text(b.get("level")))}</span>'
        rows.append(f"<tr><td>{e(b['text'])}</td><td class='lvl'>{e(LEVEL_LABEL.get(b['level'], b['level']))}</td>"
                    f"<td>{proof}</td><td class='muted'>{e(b.get('date') or '')}</td></tr>")
    qr = '<img src="qr.svg" alt="QR code linking to this page">' if page_url else ""
    files = "".join(f"<div><code>{e(n)}</code> <code>{e(h)}</code></div>" for n, h in manifest.get("files", {}).items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Verify: {e(manifest['name'])}'s CV</title><style>{PAGE_CSS}</style></head>
<body><div class="spectrum" aria-hidden="true"></div><main>
<h1>{e(manifest['name'])}</h1>
<p class="lede">{e(manifest.get('headline') or '')}. CV built by cvprism on {e(manifest['built'][:10])}. Every line below
shows the proof behind it.</p>
<div class="fp">{qr}<div><b>Fingerprint (SHA-256)</b>
<p class="muted">This proves this file was not changed after cvprism built it. It does not prove the claims themselves:
the public links do. Check with <code>cvprism verify cv.pdf --manifest {e((page_url or '').rstrip('/') + '/manifest.json')}</code>
or any SHA-256 tool.</p>{files}</div></div>
<table><thead><tr><th>CV line</th><th>Proof level</th><th>Proof</th><th>Captured</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
{act}
<p class="muted">Private and local work is listed without links: the skill is real, the code is not public.
Generated by <a href="https://github.com/sayantanonfire/cvprism">cvprism</a>.</p>
</main></body></html>
"""


def write_site(manifest: dict, dest: Path, page_url: str | None, src_dir: Path | None = None) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    act_svg = act_note = None
    if src_dir is not None and (Path(src_dir) / "commit-activity.svg").is_file():
        act_svg = (Path(src_dir) / "commit-activity.svg").read_text(encoding="utf-8")
        note = Path(src_dir) / "commit-activity.txt"
        act_note = note.read_text(encoding="utf-8").strip() if note.is_file() else None
    (dest / "index.html").write_text(page_html(manifest, page_url, act_svg, act_note), encoding="utf-8")
    if src_dir is not None and (Path(src_dir) / "manifest.json").exists():
        # copy the exact bytes so a signature over the build's manifest stays valid
        shutil.copyfile(Path(src_dir) / "manifest.json", dest / "manifest.json")
        sig = Path(src_dir) / "manifest.json.sig"
        if sig.exists():
            shutil.copyfile(sig, dest / "manifest.json.sig")
        else:
            (dest / "manifest.json.sig").unlink(missing_ok=True)
    else:
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
    if page_url:
        (dest / "qr.svg").write_text(qr_svg(page_url), encoding="utf-8")
    return dest


_ID = ["-c", "user.name=cvprism", "-c", "user.email=cvprism@localhost", "-c", "commit.gpgsign=false"]


def publish(manifest: dict, verify_cfg: dict, work_dir: Path, src_dir: Path | None = None) -> str:
    """Write the site into a clone of the user's Pages repo and push. Returns the page URL."""
    repo, sub = verify_cfg["repo"], (verify_cfg.get("path") or "cv").strip("/")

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
    write_site(manifest, work_dir / sub, verify_cfg.get("url"), src_dir)
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode != 0:
        git("commit", "-q", "-m", f"cvprism: verify page for {manifest['role']} ({manifest['built'][:10]})")
        git("push", "-q", "origin", f"HEAD:{branch}")
    return verify_cfg.get("url") or ""
