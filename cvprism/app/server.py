"""`cvprism app`: a local browser app for people who don't use a terminal (ADR-018).

Security: binds 127.0.0.1 only; a one-time key in the URL becomes an HttpOnly, SameSite=Strict cookie;
every POST carries a CSRF token; the Host header must be localhost (DNS-rebinding defence); strict CSP (the only
script is our own /static/app.js); all output escaped; downloads limited to the vault's build folder; the folder
browser lists folder names only and returns only to the app's own pages.
"""
from __future__ import annotations

import email.parser
import email.policy
import json
import secrets
import tempfile
import threading
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import config, paths, yamlio
from . import features, folders, guide, memory, pages

MAX_BODY = 25 * 1024 * 1024
COOKIE = "cvprism_app"
CSP = ("default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; "
       "form-action 'self'")
APP_JS = Path(__file__).with_name("static") / "app.js"
# Pages a folder can be picked for, and the field each one fills (the in-page browser returns only here).
FOLDER_PAGES = {"/drive": "folder", "/import": "folder", "/watch": "folder", "/computers": "folder"}


def _cfg() -> dict:
    return config.load_device()


def _vault(cfg: dict) -> Path | None:
    return Path(cfg["vault_path"]) if cfg.get("role") == "hub" and cfg.get("vault_path") else None


def _profile(cfg: dict) -> dict:
    v = _vault(cfg)
    if v and (v / "profile.yaml").is_file():
        return yamlio.load(v / "profile.yaml") or {}
    return {}


def _cards(cfg: dict) -> list[dict]:
    from ..hub.merge import read_cards
    from ..sync.outbox import Outbox

    v = _vault(cfg)
    own = list(Outbox(paths.outbox_dir(), cfg["device_id"]).iter_cards())
    if v is None:
        return own
    ids = {c["id"] for c in read_cards(v)}
    return read_cards(v) + [c for c in own if c["id"] not in ids]


def _with_levels(cards: list[dict], cfg: dict) -> list[dict]:
    from ..compile.evidence import LinkIndex, card_proof

    prof = _profile(cfg)
    v = _vault(cfg)
    idx = LinkIndex.load(v) if v else LinkIndex()
    return [dict(c, level=card_proof(c, prof, idx).level) for c in cards]


def _skill_names(cfg: dict) -> dict:
    v = _vault(cfg)
    f = v / "registry.json" if v else None
    try:
        reg = json.loads(f.read_text(encoding="utf-8")) if f and f.is_file() else {}
    except (OSError, ValueError):
        reg = {}
    return {k: s.get("name") or k for k, s in (reg.get("skills") or {}).items()}


def _readable(cards: list[dict], cfg: dict) -> list[dict]:
    """Skill ids such as 'hec-ras' shown as people write them."""
    from ..hub.registry import display_name

    names = _skill_names(cfg)
    return [dict(c, s=[names.get(s) or display_name(s) for s in c.get("s") or []]) for c in cards]


def _import_msg(rep) -> str:
    skipped = getattr(rep, "skipped_files", 0)
    return (f"Imported {rep.cards} new achievement(s). {rep.known} were already known"
            f"{f', {skipped} file(s) had been read before' if skipped else ''}, and {rep.skipped_lines} repeated "
            f"line(s) were skipped. Your profile gained {rep.positions} job(s), {rep.education} education entr(ies) "
            f"and {rep.certifications} certificate(s). Imported lines are marked 'to review' until you check them "
            f"on Achievements.")


def _last_build(cfg: dict) -> str | None:
    v = _vault(cfg)
    if not v or not (v / "build").is_dir():
        return None
    dirs = sorted((d for d in (v / "build").glob("*/*") if d.is_dir() and (d / "build.json").exists()),
                  key=lambda d: d.stat().st_mtime)
    if not dirs:
        return None
    return datetime.fromtimestamp(dirs[-1].stat().st_mtime).strftime("%d %b %Y")


def _links(cfg: dict) -> dict:
    return {l.get("label"): l.get("url") for l in (_profile(cfg).get("person") or {}).get("links") or []}


def _verify_url(cfg: dict) -> str | None:
    from . import verifypage

    v = _vault(cfg)
    cur = verifypage.current(v) if v else None
    return (cur or {}).get("url") or None


def _qr(url: str) -> str:
    from ..compile.verify import qr_svg

    svg = qr_svg(url)
    return svg[svg.find("<svg"):]


def _roles(cfg: dict) -> list[tuple[str, str]]:
    from ..compile.roles import load_role, starter_roles

    v = _vault(cfg)
    ids = list(starter_roles())
    if v and (v / "roles").is_dir():
        ids += [p.stem for p in (v / "roles").glob("*.yaml") if p.stem not in ids]
    out = []
    for rid in ids:
        try:
            out.append((rid, load_role(rid, v)["title"]))
        except Exception:  # noqa: BLE001 - a broken role file shouldn't take the page down
            continue
    return out


def _set_project(cfg: dict, ctx: str, visibility: str, url: str, display: str) -> str:
    from ..compile.evidence import is_https, normalise_repo_url
    from ..novelty.ids import slugify
    from ..schemas import errors

    v = _vault(cfg)
    if v is None:
        raise ValueError("Project settings live on your main computer.")
    slug = slugify(ctx or display)
    if not slug:
        raise ValueError("Give the project a name.")
    if visibility not in ("public", "private", "local"):
        raise ValueError("Choose how the project appears: public, private or local only.")
    url = normalise_repo_url(url) if url else ""
    if url and not is_https(url):
        raise ValueError("The link must start with https://")
    if visibility == "public" and not url:
        raise ValueError("A public project needs a link to its page or code, so employers can check it. "
                         "No link? Choose 'Private: skills only'.")
    pf = v / "profile.yaml"
    prof = yamlio.load(pf) or {"v": 1, "person": {"name": "Your Name"}}
    projs = prof.setdefault("projects", [])
    p = next((x for x in projs if x.get("ctx") == slug), None)
    if p is None:
        p = {"ctx": slug, "display": display or slug.replace("-", " ").capitalize()}
        projs.append(p)
    if display:
        p["display"] = display
    p["visibility"] = visibility
    if url:
        p["url"] = url
    errs = errors("profile", prof)
    if errs:
        raise ValueError("; ".join(errs[:2]))
    yamlio.dump(prof, pf)
    return f"Saved: {p.get('display') or slug} is now {visibility}."


def _watch_paths(cfg: dict) -> list[str]:
    return list(((cfg.get("capture") or {}).get("watcher") or {}).get("paths") or [])


def _set_watch(cfg: dict, action: str, folder: str) -> str:
    w = cfg.setdefault("capture", {}).setdefault("watcher", {})
    cur = list(w.get("paths") or [])
    if action == "remove":
        cur = [p for p in cur if p != folder]
        msg = f"Stopped watching {folder}."
    else:
        if not folder:
            raise ValueError("Choose a folder first: click Browse…")
        f = Path(folder).expanduser()
        if not f.is_dir():
            raise ValueError(f"{f} doesn't exist. Click Browse… to pick a folder.")
        if str(f) in cur:
            return f"Already watching {f}."
        cur.append(str(f))
        msg = f"Now watching {f}."
    w["paths"] = cur
    w["enabled"] = bool(cur)
    w.setdefault("ignore", ["**/node_modules/**", "**/.venv/**", "**/.git/**", "**/data/**"])
    config.save_device(cfg)
    return msg


def _connections(cfg: dict) -> list[dict]:
    """The shared meeting folders this computer uses (not the main computer's own data folder)."""
    from ..sync.engine import adapters_for

    vault = str(Path(cfg["vault_path"]).resolve()) if cfg.get("vault_path") else None
    out = []
    for a, spec in zip(adapters_for(cfg, include_disabled=True), cfg.get("adapters") or []):
        if spec.get("type") == "local" and vault and spec.get("path") and str(Path(spec["path"]).resolve()) == vault:
            continue
        detail = spec.get("path") or spec.get("remote") or ("when the USB stick is plugged in" if spec["type"] == "usb" else "")
        try:
            ok = bool(spec.get("enabled")) and a.available()
        except Exception:  # noqa: BLE001 - a broken transport is shown as not reachable
            ok = False
        main = ""
        try:
            root = a.root() if ok else None
            hubf = Path(root) / "hub.json" if root else None
            if hubf and hubf.is_file():
                hid = json.loads(hubf.read_text(encoding="utf-8")).get("hub_device_id") or ""
                main = hid.rsplit("-", 1)[0] if "-" in hid else hid
        except Exception:  # noqa: BLE001 - the name is a nicety
            main = ""
        out.append({"kind": spec["type"], "detail": detail, "ok": ok, "adapter": a, "main": main,
                    "name": spec.get("name") or spec["type"]})
    return out


def _devices(cfg: dict, conns: list[dict]) -> list[dict]:
    """Extra computers whose notes the main computer can see in a shared meeting folder."""
    seen: dict[str, float] = {}
    for c in conns:
        try:
            root = c["adapter"].root()
        except Exception:  # noqa: BLE001
            root = None
        if not root or not (Path(root) / "inbox").is_dir():
            continue
        for d in (Path(root) / "inbox").iterdir():
            if d.is_dir() and d.name != cfg["device_id"]:
                files = [f.stat().st_mtime for f in d.glob("*") if f.is_file()]
                seen[d.name] = max([seen.get(d.name, 0.0), *files]) if files else seen.get(d.name, 0.0)
    out = []
    for dev, t in sorted(seen.items(), key=lambda kv: -kv[1]):
        name = dev.rsplit("-", 1)[0] if "-" in dev else dev
        out.append({"name": name, "last": datetime.fromtimestamp(t).strftime("%d %b %Y %H:%M") if t else "never"})
    return out


def _add_connection(cfg: dict, kind: str, folder: str, repo: str) -> dict:
    from ..setup.wizard import _name_adapters
    from ..sync.adapters import check_not_web_link, parse_spec

    if kind in ("gdrive", "syncthing"):
        check_not_web_link(folder)
        if not folder or not Path(folder).expanduser().is_dir():
            raise ValueError("Choose the shared folder first: click Browse… and pick a folder both computers can reach.")
        spec = parse_spec(f"{kind}:{folder}")
    elif kind == "git":
        if not repo.strip():
            raise ValueError("Type the address of a private GitHub repository, e.g. https://github.com/you/cvprism-sync")
        spec = parse_spec(f"git:{repo.strip()}")
    elif kind == "usb":
        spec = parse_spec("usb")
    else:
        raise ValueError("Choose what kind of shared meeting folder to add.")
    key = lambda s: (s.get("type"), s.get("path") or s.get("remote") or "")  # noqa: E731
    if any(key(s) == key(spec) for s in cfg.get("adapters") or []):
        raise ValueError("This computer already uses that shared meeting folder.")
    cfg["adapters"] = _name_adapters([*(cfg.get("adapters") or []), spec])
    config.save_device(cfg)
    return cfg


def _remove_connection(cfg: dict, name: str) -> tuple[dict, str]:
    """Stop using one shared meeting folder (nothing in the folder is deleted)."""
    specs = cfg.get("adapters") or []
    spec = next((s for s in specs if (s.get("name") or s["type"]) == name), None)
    if spec is None:
        raise ValueError("That shared meeting folder isn't set up on this computer.")
    vault = cfg.get("vault_path")
    if spec.get("type") == "local" and vault and spec.get("path") and             Path(spec["path"]).resolve() == Path(vault).resolve():
        raise ValueError("That is where your main computer keeps your career memory, so it can't be removed.")
    rest = [s for s in specs if s is not spec]
    if cfg.get("role") != "hub" and not rest:
        raise ValueError("This is the only way this computer reaches your main computer. Add the right shared "
                         "meeting folder first, then remove this one.")
    cfg["adapters"] = rest
    config.save_device(cfg)
    where = spec.get("path") or spec.get("remote") or "the USB stick"
    return cfg, f"Removed {where}. Nothing inside that folder was deleted."


def _checklist(cfg: dict, cards: list[dict]) -> list:
    prof = _profile(cfg)
    projs = prof.get("projects") or []
    state = {
        "is_hub": _vault(cfg) is not None,
        "achievements": len(cards),
        "links": len((prof.get("person") or {}).get("links") or []),
        "projects": len(projs),
        "projects_unset": sum(1 for p in projs if not p.get("visibility")),
        "built": _last_build(cfg) is not None,
        "drive": bool((cfg.get("cloud") or {}).get("folder")),
        "helper": memory.helper_running(),
    }
    if not state["is_hub"]:
        state["connected"] = any(c["ok"] for c in _connections(cfg))
    return guide.checklist(state)


class AppServer:
    def __init__(self, port: int = 0):
        self.token = secrets.token_urlsafe(24)
        self.updating = threading.Lock()
        self.on_updated = None  # set by run(): open the new version, then stop this one
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            # ---- plumbing ----------------------------------------------------------------------------
            def _host_ok(self) -> bool:
                return (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")

            def _authed(self) -> bool:
                raw = self.headers.get("Cookie") or ""
                parts = dict(p.strip().split("=", 1) for p in raw.split(";") if "=" in p)
                return secrets.compare_digest(parts.get(COOKIE, ""), outer.token)

            def _send(self, code: int, body: bytes, ctype="text/html; charset=utf-8", extra=None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", CSP)
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _page(self, code: int, title: str, active: str, body: str):
                body = body.replace("{csrf}", outer.token)
                try:
                    cfg = _cfg()
                except config.NotInitialised:
                    cfg = None
                self._send(code, pages.layout(title, active, body, (cfg or {}).get("role"), cfg, outer.token))

            def _json(self, obj: dict, code: int = 200):
                self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

            def _deny(self):
                self._send(403, pages.layout("Locked", "", "<h1>Please open cvprism again</h1>"
                                             "<p class='lede'>For your safety this page only opens from the link cvprism "
                                             "gives you. Double-click <b>start.bat</b> (or run <code>cvprism app</code>) "
                                             "to open it again.</p>"))

            def _form(self) -> tuple[dict, dict]:
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY:
                    raise ValueError("That file is too large (25 MB maximum).")
                raw = self.rfile.read(n)
                ctype = self.headers.get("Content-Type") or ""
                if ctype.startswith("multipart/form-data"):
                    msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
                        f"Content-Type: {ctype}\r\n\r\n".encode() + raw)
                    fields, files = {}, {}
                    for part in msg.iter_parts():
                        name = part.get_param("name", header="content-disposition")
                        if part.get_filename():
                            files[name] = (part.get_filename(), part.get_payload(decode=True) or b"")
                        else:
                            fields.setdefault(name, []).append((part.get_payload(decode=True) or b"").decode("utf-8", "replace"))
                    return fields, files
                return urllib.parse.parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True), {}

            # ---- GET ---------------------------------------------------------------------------------
            def do_GET(self):  # noqa: N802
                if not self._host_ok():
                    return self._deny()
                parsed = urllib.parse.urlparse(self.path)
                path = parsed.path
                q = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
                if path.startswith("/k/"):
                    if secrets.compare_digest(path[3:], outer.token):
                        return self._send(303, b"", extra={
                            "Location": "/", "Set-Cookie": f"{COOKIE}={outer.token}; HttpOnly; SameSite=Strict; Path=/"})
                    return self._deny()
                if path == "/google/callback":
                    return self._google_callback(q)
                if not self._authed():
                    return self._deny()
                if path == "/static/app.js":
                    return self._send(200, APP_JS.read_bytes(), "text/javascript; charset=utf-8")
                if path == "/help":
                    return self._page(200, "Help", "/help", pages.help_page())
                try:
                    cfg = _cfg()
                except config.NotInitialised:
                    return self._page(200, "Set up", "/", "<h1>Set up cvprism first</h1>"
                                      "<p class='lede'>Double-click <b>start.bat</b> (Windows) or <b>start.sh</b> "
                                      "(Mac/Linux): it walks you through a one-minute setup, then opens this app.</p>")
                if path.startswith("/download/"):
                    return self._download(cfg, path[len("/download/"):])
                if path.startswith("/portfolio/view/"):
                    return self._portfolio_file(cfg, path[len("/portfolio/view/"):])
                prof = _profile(cfg)
                if path == "/":
                    cards = _with_levels(_cards(cfg), cfg)
                    counts: dict = {}
                    for c in cards:
                        counts[c["level"]] = counts.get(c["level"], 0) + 1
                    return self._page(200, "Home", "/", pages.home((prof.get("person") or {}).get("name", ""),
                                                                   cfg["role"], counts, len(prof.get("projects") or []),
                                                                   _last_build(cfg), _checklist(cfg, cards),
                                                                   memory.health(cfg)))
                if path == "/memory":
                    return self._memory(cfg, size=q.get("size", "standard"))
                if path == "/memory/download":
                    size = q.get("size", "standard")
                    res = memory.context(cfg, size)
                    name = f"career-context-{datetime.now():%Y-%m-%d}.md"
                    return self._send(200, res.text.encode("utf-8"), "text/markdown; charset=utf-8",
                                      {"Content-Disposition": f'attachment; filename="{name}"'})
                if path == "/add":
                    return self._page(200, "Add achievement", "/add", pages.add_form(prof.get("projects") or []))
                if path == "/import":
                    return self._page(200, "Import", "/import",
                                      pages.import_form(links=_links(cfg), folder=q.get("folder", "")))
                if path == "/folders":
                    back = q.get("back", "")
                    if back not in FOLDER_PAGES or q.get("field") != FOLDER_PAGES[back]:
                        return self._send(400, b"bad request", "text/plain")
                    return self._page(200, "Choose a folder", back,
                                      pages.folders_page(q.get("path") or str(Path.home()), q["field"], back))
                if path == "/watch":
                    return self._page(200, "Folders to watch", "/watch",
                                      pages.watch_page(_watch_paths(cfg), prefill=q.get("folder", "")))
                if path == "/computers":
                    return self._computers(cfg, prefill=q.get("folder", ""))
                if path == "/projects":
                    return self._page(200, "Projects", "/projects",
                                      pages.projects_page(prof.get("projects") or [], _vault(cfg) is not None))
                if path == "/cards":
                    rows = _readable(sorted(_with_levels(_cards(cfg), cfg), key=lambda c: c["t"], reverse=True)[:50], cfg)
                    return self._page(200, "My achievements", "/cards", pages.cards_page(rows))
                if path == "/build":
                    return self._page(200, "Build a CV", "/build",
                                      pages.build_form(_roles(cfg) if _vault(cfg) else [], _vault(cfg) is not None,
                                                       achievements=len(_cards(cfg)), verify_url=_verify_url(cfg)))
                if path == "/letter":
                    return self._page(200, "Cover letter", "/letter",
                                      pages.letter_form(_roles(cfg) if _vault(cfg) else [], _vault(cfg) is not None,
                                                        achievements=len(_cards(cfg))))
                if path == "/verify":
                    return self._verify(cfg)
                if path == "/portfolio":
                    return self._portfolio(cfg)
                if path == "/updates":
                    return self._updates(cfg)
                if path == "/google/signin":
                    from .. import google_drive

                    try:
                        url = google_drive.sign_in_url(f"http://127.0.0.1:{outer.port}/google/callback")
                    except google_drive.GoogleError as e:
                        return self._drive(cfg, str(e), True, 400)
                    return self._send(303, b"", extra={"Location": url})
                if path == "/drive":
                    if q.get("google") == "ok":
                        return self._drive(cfg, "Signed in with Google. Your CV Prism folder is being uploaded; "
                                                "press Upload now any time.")
                    return self._drive(cfg, prefill=q.get("folder", ""))
                if path == "/activity":
                    return self._activity(cfg)
                return self._page(404, "Not found", "", "<h1>Page not found</h1>")

            def _download(self, cfg: dict, rel: str):
                v = _vault(cfg)
                rel = urllib.parse.unquote(rel)
                if v is None or not rel or "\\" in rel or rel.startswith("/") or ".." in Path(rel).parts:
                    return self._send(400, b"bad path", "text/plain")
                root = (v / "build").resolve()
                target = (root / rel).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    return self._send(404, b"not found", "text/plain")
                ctypes = {".pdf": "application/pdf", ".md": "text/markdown; charset=utf-8",
                          ".txt": "text/plain; charset=utf-8",
                          ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
                self._send(200, target.read_bytes(), ctypes.get(target.suffix, "application/octet-stream"),
                           {"Content-Disposition": f'attachment; filename="{target.name}"'})

            # ---- POST --------------------------------------------------------------------------------
            def do_POST(self):  # noqa: N802
                if not self._host_ok() or not self._authed():
                    return self._deny()
                try:
                    fields, files = self._form()
                except ValueError as e:
                    return self._page(413, "Too large", "", pages.message(str(e), True))
                one = lambda k: (fields.get(k) or [""])[0].strip()  # noqa: E731
                if not secrets.compare_digest(one("csrf"), outer.token):
                    return self._deny()
                cfg = _cfg()
                path = urllib.parse.urlparse(self.path).path
                if path == "/add":
                    return self._post_add(cfg, fields, one)
                if path == "/projects":
                    try:
                        msg = _set_project(cfg, one("ctx"), one("visibility") or "private", one("url"), one("display"))
                        err = False
                    except ValueError as e:
                        msg, err = str(e), True
                    prof = _profile(cfg)
                    return self._page(400 if err else 200, "Projects", "/projects",
                                      pages.projects_page(prof.get("projects") or [], True, msg, err))
                if path == "/import":
                    return self._post_import(cfg, files, one)
                if path == "/build":
                    return self._post_build(cfg, fields, one)
                if path == "/letter":
                    return self._post_letter(cfg, fields, one)
                if path == "/drive":
                    return self._post_drive(cfg, fields, one)
                if path == "/links":
                    return self._post_links(cfg, one)
                if path == "/activity":
                    return self._post_activity(cfg, one)
                if path == "/pick":
                    return self._post_pick(one)
                if path == "/import-folder":
                    return self._post_import_folder(cfg, one)
                if path == "/watch":
                    try:
                        msg, err = _set_watch(cfg, one("action"), one("folder")), False
                    except ValueError as e:
                        msg, err = str(e), True
                    return self._page(400 if err else 200, "Folders to watch", "/watch",
                                      pages.watch_page(_watch_paths(_cfg()), msg, err,
                                                       one("folder") if err else ""))
                if path == "/computers":
                    return self._post_computers(cfg, one)
                if path == "/verify":
                    return self._post_verify(cfg, one)
                if path == "/portfolio":
                    return self._post_portfolio(cfg, one)
                if path == "/updates":
                    return self._post_updates(cfg, one)
                if path == "/memory":
                    if one("action") != "autostart":
                        return self._memory(cfg, "Unknown action.", True)
                    try:
                        memory.enable_autostart()
                    except Exception as e:  # noqa: BLE001 - show the problem, keep the app running
                        return self._memory(cfg, f"Couldn't turn on automatic updates: {e}. You can also run "
                                                 f"'cvprism install' in a terminal.", True)
                    return self._memory(cfg, "Automatic updates are on. cvprism now keeps your memory growing and "
                                             "in sync, and starts by itself when you log in.")
                return self._page(404, "Not found", "", "<h1>Page not found</h1>")

            def _post_add(self, cfg, fields, one):
                from ..capture.manual import LogError, log_entry

                prof = _profile(cfg)
                values = {k: one(k) for k in ("what", "skill", "depth", "result_metric", "result_value",
                                              "result_unit", "link", "project", "work", "use_ai")}
                skills = [s.strip() for s in values["skill"].split(",") if s.strip()]
                use_ai = bool(values["use_ai"])
                result = None
                if values["result_value"]:
                    result = f"{values['result_metric'] or 'result'}:{values['result_value']}:{values['result_unit']}"
                try:
                    if not use_ai and not skills:
                        raise LogError("Name at least one skill you used, or tick 'Let the AI tidy the wording' "
                                       "so it can suggest them.")
                    res = log_entry(values["what"], cfg=cfg, skills=skills, depth=int(values["depth"] or 2),
                                    result=result, work=bool(values["work"]), ctx=values["project"] or None,
                                    raw=not use_ai, links=[values["link"]] if values["link"] else None)
                except (LogError, ValueError) as e:
                    return self._page(400, "Add achievement", "/add",
                                      pages.add_form(prof.get("projects") or [], values, str(e), True))
                msg = "Saved. " + " ".join(m for m in res.messages if not m.startswith("cvprism:"))
                return self._page(200, "Add evidence", "/add", pages.add_form(prof.get("projects") or [], None, msg))

            def _post_import(self, cfg, files, one):
                from ..capture.importers import import_cv, import_linkedin

                kind = one("kind")
                name, data = files.get("file", ("", b""))
                if not data:
                    return self._page(400, "Import", "/import", pages.import_form("Choose a file to upload first.", True, _links(cfg)))
                suffix = Path(name).suffix.lower()
                allowed = {".zip"} if kind == "linkedin" else {".docx", ".md", ".txt", ".pdf"}
                if suffix not in allowed:
                    return self._page(400, "Import", "/import",
                                      pages.import_form(f"Expected a {' or '.join(sorted(allowed))} file.", True, _links(cfg)))
                with tempfile.TemporaryDirectory() as td:
                    f = Path(td) / f"upload{suffix}"
                    f.write_bytes(data)
                    try:
                        fn = import_linkedin if kind == "linkedin" else import_cv
                        rep = fn(f, cfg, use_llm=bool(one("use_ai")))
                    except Exception as e:  # noqa: BLE001
                        return self._page(400, "Import", "/import", pages.import_form(f"Couldn't import: {e}", True, _links(cfg)))
                return self._page(200, "Import", "/import", pages.import_form(_import_msg(rep), links=_links(cfg)))

            def _post_import_folder(self, cfg, one):
                from ..capture.importers import import_cv

                folder = one("folder")
                f = Path(folder).expanduser() if folder else None
                if f is None or not f.is_dir():
                    return self._page(400, "Import", "/import", pages.import_form(
                        "Choose the folder with your old CVs first: click Browse…", True, _links(cfg), folder))
                try:
                    rep = import_cv(f, cfg, use_llm=bool(one("use_ai")))
                except Exception as e:  # noqa: BLE001
                    return self._page(400, "Import", "/import",
                                      pages.import_form(f"Couldn't import that folder: {e}", True, _links(cfg), folder))
                return self._page(200, "Import", "/import", pages.import_form(_import_msg(rep), links=_links(cfg)))

            def _post_pick(self, one):
                try:
                    chosen = folders.pick_native(one("title") or "Choose a folder", one("start"))
                except folders.PickerUnavailable:
                    return self._json({"fallback": True})
                return self._json({"path": chosen})

            def _memory(self, cfg, msg="", error=False, size="standard"):
                size = size if size in memory.SIZES else "standard"
                hl = memory.health(cfg)
                res = memory.context(cfg, size) if hl["achievements"] else None
                return self._page(200, "Career memory", "/memory", pages.memory_page(
                    hl, res.text if res else "", res.tokens if res else 0, size, _vault(cfg) is not None, msg, error))

            def _computers(self, cfg, msg="", error=False, prefill="", log=None, code=200):
                conns = _connections(cfg)
                devs = _devices(cfg, conns) if cfg.get("role") == "hub" else []
                return self._page(code, "My computers", "/computers", pages.computers_page(
                    role=cfg["role"], name=cfg.get("name", ""), connections=conns, devices=devs, msg=msg,
                    error=error, prefill=prefill, log=log))

            def _post_computers(self, cfg, one):
                from ..sync.engine import sync

                action = one("action")
                try:
                    if action == "add":
                        cfg = _add_connection(cfg, one("kind"), one("folder"), one("repo"))
                    elif action == "remove":
                        cfg, msg = _remove_connection(cfg, one("name"))
                        return self._computers(cfg, msg)
                    elif action != "sync":
                        raise ValueError("Unknown action.")
                except ValueError as e:
                    return self._computers(cfg, str(e), True, one("folder"), code=400)
                try:
                    lines = sync(cfg).lines
                except Exception as e:  # noqa: BLE001 - show the problem, keep the app running
                    return self._computers(cfg, f"Couldn't sync right now: {e}", True, code=200)
                head = "Shared meeting folder added and synced." if action == "add" else "Synced."
                return self._computers(_cfg(), head, False, log=lines)

            def _post_links(self, cfg, one):
                from ..compile.evidence import is_https

                v = _vault(cfg)
                if v is None:
                    return self._page(400, "Import", "/import", pages.import_form("Links are kept on your main computer.", True))
                labels = {"linkedin": "LinkedIn", "scholar": "Google Scholar", "github": "GitHub", "orcid": "ORCID",
                          "website": "Website"}
                bad = [labels[k] for k in labels if one(k) and not is_https(one(k))]
                if bad:
                    return self._page(400, "Import", "/import",
                                      pages.import_form(f"Links must start with https:// ({', '.join(bad)})", True, _links(cfg)))
                pf = v / "profile.yaml"
                prof = (yamlio.load(pf) if pf.is_file() else None) or {"v": 1, "person": {"name": "Your Name"}}
                keep = [l for l in (prof.setdefault("person", {}).get("links") or []) if l.get("label") not in labels.values()]
                prof["person"]["links"] = keep + [{"label": t, "url": one(k)} for k, t in labels.items() if one(k)]
                yamlio.dump(prof, pf)
                return self._page(200, "Import", "/import", pages.import_form("Links saved.", links=_links(cfg)))

            def _updates(self, cfg, msg="", error=False, code=200, restarting=False):
                from .. import update

                return self._page(code, "Updates", "/updates", pages.updates_page(
                    update.__version__, update.cached(), update.kind(), update.enabled(cfg), msg, error, restarting))

            def _post_updates(self, cfg, one):
                from .. import update

                action = one("action")
                if action == "settings":
                    cfg["updates"] = {**(cfg.get("updates") or {}), "check": bool(one("auto"))}
                    config.save_device(cfg)
                    return self._updates(cfg, "Saved.")
                if action == "check":
                    try:
                        update.check(cfg, force=True)
                    except update.UpdateError as e:
                        return self._updates(cfg, str(e), True)
                    return self._updates(cfg, "Checked just now.")
                if action != "install":
                    return self._updates(cfg, "Unknown action.", True, 400)
                if not outer.updating.acquire(blocking=False):
                    return self._updates(cfg, "An update is already running. Wait a minute, then reload.", True)
                try:
                    msg, mode = update.install(cfg, relaunch=True)
                except update.UpdateError as e:
                    return self._updates(cfg, str(e), True)
                finally:
                    outer.updating.release()
                if mode in ("done", "background"):
                    self._updates(cfg, msg, restarting=True)
                    if outer.on_updated:  # "done": open the new version now; "background": the helper reopens it
                        threading.Thread(target=outer.on_updated, args=(mode == "done",), daemon=True).start()
                    return None
                return self._updates(cfg, msg)

            def _google_callback(self, q):
                from .. import google_drive

                try:
                    email = google_drive.finish_sign_in(q.get("state", ""), q.get("code", ""), q.get("error", ""))
                    note, ok = f"Signed in as {email or 'your Google account'}. Uploading your CV Prism folder…", True
                    try:
                        cfg = _cfg()
                        if cfg.get("role") == "hub":
                            threading.Thread(target=google_drive.auto_upload, args=(cfg,), daemon=True).start()
                    except config.NotInitialised:
                        pass
                except google_drive.GoogleError as e:
                    note, ok = str(e), False
                # A same-site refresh, so the browser sends the app's cookie again on the way back.
                body = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                        f"<meta http-equiv='refresh' content='1;url=/drive?google={'ok' if ok else 'err'}'>"
                        f"<title>cvprism</title><style>{pages.CSS}</style></head><body><main>"
                        f"<h1>{'Signed in' if ok else 'Not signed in'}</h1>{pages.message(note, not ok)}"
                        f"<p><a href='/drive'>Back to cvprism</a></p></main></body></html>").encode("utf-8")
                return self._send(200 if ok else 400, body)

            def _google(self, cfg) -> dict:
                from .. import google_drive

                return {"ready": google_drive.ready(), "email": google_drive.signed_in(),
                        "auto": (cfg.get("google") or {}).get("auto") is not False,
                        "last": google_drive.last_upload(), "link": google_drive.folder_link()}

            def _drive(self, cfg, msg="", error=False, code=200, prefill=""):
                from .. import cloud

                c = cfg.get("cloud") or {}
                t = cloud.target(cfg)
                status = ""
                if t and t.is_dir():
                    fs = [f for f in t.rglob("*") if f.is_file() and not f.name.startswith(".")]
                    status = f"{len(fs)} file(s), {sum(f.stat().st_size for f in fs) / 1024:.0f} KB"
                return self._page(code, "Google Drive", "/drive",
                                  pages.drive_page(str(t) if t else None, [str(f) for f in cloud.detect()],
                                                   c.get("formats") or ["pdf", "docx", "md"], _vault(cfg) is not None,
                                                   status, msg, error, prefill, google=self._google(cfg)))

            def _post_drive(self, cfg, fields, one):
                from .. import cloud, google_drive

                action = one("action")
                if action.startswith("google_"):
                    try:
                        if action == "google_upload":
                            msg = " · ".join(google_drive.upload(cfg))
                        elif action == "google_signout":
                            google_drive.sign_out()
                            msg = "Signed out. The CV Prism folder stays in your Drive."
                        elif action == "google_auto":
                            cfg["google"] = {**(cfg.get("google") or {}), "auto": bool(one("auto"))}
                            config.save_device(cfg)
                            msg = "Saved."
                        elif action == "google_client":
                            google_drive.set_client(one("client_id"), one("client_secret"))
                            msg = "Saved. Now press Sign in with Google."
                        else:
                            raise google_drive.GoogleError("Unknown action.")
                    except (google_drive.GoogleError, RuntimeError) as e:
                        return self._drive(cfg, str(e), True, 400)
                    return self._drive(_cfg(), msg)
                try:
                    if one("action") == "off":
                        c = {k: v for k, v in (cfg.get("cloud") or {}).items() if k != "folder"}
                        cfg["cloud"] = {**c, "auto": False}
                        config.save_device(cfg)
                        return self._drive(cfg, "cvprism no longer copies anything to that folder. "
                                                "Nothing inside it was deleted.")
                    if one("action") == "set":
                        from ..sync.adapters import check_not_web_link

                        try:
                            check_not_web_link(one("folder"))
                        except ValueError as e:
                            raise RuntimeError(str(e)) from e
                        folder = Path(one("folder")).expanduser()
                        if not one("folder") or not folder.is_dir():
                            raise RuntimeError(f"{folder or 'That folder'} doesn't exist. Click Browse… and pick your "
                                               f"Google Drive folder (often called My Drive).")
                        fm = [f for f in fields.get("formats", []) if f in ("pdf", "docx", "md")] or ["pdf", "docx"]
                        dest = folder if folder.name == cloud.DEFAULT_NAME else folder / cloud.DEFAULT_NAME
                        cfg["cloud"] = {**(cfg.get("cloud") or {}), "folder": str(dest), "auto": True, "formats": fm}
                        config.save_device(cfg)
                    msg = " · ".join(cloud.update(cfg))
                    return self._drive(cfg, msg)
                except (RuntimeError, OSError) as e:
                    return self._drive(cfg, str(e), True, 400)

            def _activity(self, cfg, msg="", error=False):
                from .. import activity as A

                v = _vault(cfg)
                svg, summary, sources = None, "", []
                if v is not None:
                    data = A.read(v)
                    days = A.combined(data)
                    if days:
                        svg, summary, sources = A.svg(days, sources=A.sources(data)), A.summary(A.stats(days)), \
                            A.sources(data)
                act = cfg.get("activity") or {}
                return self._page(200, "Commit activity", "/activity",
                                  pages.activity_page(svg, summary, sources, act.get("github") or [],
                                                      act.get("emails") or [], v is not None, msg, error))

            def _post_activity(self, cfg, one):
                import shutil

                from .. import activity as A
                from ..sync.outbox import Outbox
                from ..vault import utcnow

                def split(s: str) -> list[str]:
                    return [x.strip().lstrip("@") for x in s.replace(";", ",").split(",") if x.strip()]

                act = dict(cfg.get("activity") or {})
                act.update({"enabled": True, "github": split(one("github")), "emails": split(one("emails"))})
                cfg["activity"] = act
                config.save_device(cfg)
                log: list[str] = []
                try:
                    ob = Outbox(paths.outbox_dir(), cfg["device_id"])
                    ob.write_activity(A.scan_local(cfg), utcnow())
                    v = _vault(cfg)
                    if v is not None:
                        if (ob.dir / ob.ACTIVITY).is_file():
                            inbox = v / "inbox" / cfg["device_id"]
                            inbox.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(ob.dir / ob.ACTIVITY, inbox / ob.ACTIVITY)
                        A.aggregate_local(v)
                        log = A.update_github(v, act["github"], force=True)
                except Exception as e:  # noqa: BLE001 - show the problem, keep the app running
                    return self._activity(cfg, f"Saved, but updating failed: {e}", True)
                return self._activity(cfg, " · ".join(["Saved.", *log]))

            def _verify(self, cfg, msg: str = "", error: bool = False, code: int = 200):
                from . import verifypage

                v = _vault(cfg)
                if v is None:
                    return self._page(200, "Verify page & QR code", "/verify",
                                      "<h1>Verify page & QR code</h1><p>Set this up on your main computer.</p>")
                cur = verifypage.current(v)
                qr = _qr(cur["url"]) if cur and cur.get("url") else ""
                return self._page(code, "Verify page & QR code", "/verify",
                                  pages.verify_page(cur, qr, verifypage.github_from_profile(v), msg, error))

            def _post_verify(self, cfg, one):
                from . import verifypage

                v = _vault(cfg)
                if v is None:
                    return self._verify(cfg)
                action = one("action")
                if action == "off":
                    verifypage.turn_off(v)
                    return self._verify(cfg, "The QR code is off. New CVs won't have it; your existing page stays online.")
                if action == "check":
                    cur = verifypage.current(v)
                    if not cur:
                        return self._verify(cfg, "Set it up first.", True, 400)
                    ok, msg = verifypage.check(cur["repo"])
                    return self._verify(cfg, msg, not ok)
                if action != "save":
                    return self._verify(cfg, "Unknown action.", True, 400)
                try:
                    target = verifypage.target_for(one("username"), one("folder"))
                except ValueError as e:
                    return self._verify(cfg, str(e), True, 400)
                verifypage.save(v, target)
                ok, msg = verifypage.check(target["repo"])
                return self._verify(cfg, ("Saved. " if ok else "Saved, but there's one more step. ") + msg, not ok)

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
                    return self._portfolio(cfg)  # the page itself says it is built, with the link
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

            def _post_letter(self, cfg, fields, one):
                from ..compile.build import BuildError
                from ..compile.letter import build_letter
                from ..compile.roles import RoleError

                v = _vault(cfg)
                if v is None:
                    return self._page(200, "Cover letter", "/letter", pages.letter_form([], False))
                role, jd = one("role"), (fields.get("jd") or [""])[0]
                try:
                    jd_file = None
                    if jd.strip():
                        jd_dir = v / "build" / "_postings"
                        jd_dir.mkdir(parents=True, exist_ok=True)
                        jd_file = jd_dir / f"{datetime.now():%Y%m%d-%H%M%S-%f}.txt"
                        jd_file.write_text(jd, encoding="utf-8")
                    elif not role:
                        raise BuildError("Choose a kind of job, or paste the job advert.")
                    res = build_letter(cfg, role or None, jd=str(jd_file) if jd_file else None,
                                       company=one("company") or None, recipient=one("to") or None,
                                       use_llm=bool(one("use_ai")))
                except (BuildError, RoleError) as e:
                    return self._page(400, "Cover letter", "/letter",
                                      pages.letter_form(_roles(cfg), True, str(e), True))
                rel = res.out_dir.resolve().relative_to((v / "build").resolve()).as_posix()
                files = [f for f in ("letter.docx", "letter.txt", "letter.md") if (res.out_dir / f).exists()]
                reports = {}
                for title, f in (("Gap report", "gaps.md"), ("Removed claims", "rejected.md"),
                                 ("Evidence", "evidence.md")):
                    p = res.out_dir / f
                    if p.exists():
                        reports[title] = p.read_text(encoding="utf-8")
                text = (res.out_dir / "letter.txt").read_text(encoding="utf-8")
                return self._page(200, "Your cover letter", "/letter",
                                  pages.letter_result(rel, files, text, res.log, reports))

            def _post_build(self, cfg, fields, one):
                from ..compile.build import BuildError, build_cv
                from ..compile.jd import build_for_jd
                from ..compile.roles import RoleError

                v = _vault(cfg)
                if v is None:
                    return self._page(200, "Build a CV", "/build", pages.build_form([], False))
                formats = [f for f in fields.get("formats", []) if f in ("pdf", "docx", "md")] or ["pdf", "docx", "md"]
                role, jd = one("role"), (fields.get("jd") or [""])[0]
                publish = bool(one("publish")) and _verify_url(cfg) is not None
                try:
                    if jd.strip():
                        jd_dir = v / "build" / "_postings"
                        jd_dir.mkdir(parents=True, exist_ok=True)
                        jd_file = jd_dir / f"{datetime.now():%Y%m%d-%H%M%S}.txt"
                        jd_file.write_text(jd, encoding="utf-8")
                        res = build_for_jd(cfg, str(jd_file), use_llm=bool(one("use_ai")), formats=formats,
                                           base_role=role or None, publish=publish, publish_errors="log")
                    elif role:
                        res = build_cv(cfg, role, use_llm=bool(one("use_ai")), formats=formats, publish=publish,
                                       publish_errors="log")
                    else:
                        raise BuildError("Choose a kind of job, or paste a job advert.")
                except (BuildError, RoleError) as e:
                    return self._page(400, "Build a CV", "/build", pages.build_form(_roles(cfg), True, str(e), True,
                                                                                    verify_url=_verify_url(cfg)))
                rel = res.out_dir.resolve().relative_to((v / "build").resolve()).as_posix()
                files = [f for f in ("cv.pdf", "cv.docx", "cv.md") if (res.out_dir / f).exists()]
                reports = {}
                for title, f in (("ATS read-back", "ats.md"), ("Gap report", "gaps.md"), ("Writing quality", "quality.md"),
                                 ("Removed claims", "rejected.md")):
                    p = res.out_dir / f
                    if p.exists():
                        reports[title] = p.read_text(encoding="utf-8")
                return self._page(200, "Your CV", "/build", pages.build_result(rel, files, res.log, reports))

        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/k/{self.token}"
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def run(open_browser: bool = True, port: int = 0) -> None:
    import webbrowser

    from .. import update

    done = threading.Event()

    def restart(relaunch: bool = True) -> None:
        import time

        time.sleep(1.5)  # let the browser receive the "restarting" page
        if relaunch:
            try:
                update.relaunch_app()
                print("cvprism was updated. The new version opens in a new window; this one closes now.")
            except OSError as e:
                print(f"cvprism was updated. Please open it again ({e}).")
        else:
            print("cvprism is being updated. It reopens by itself in about a minute; this window closes now.")
        done.set()

    s = AppServer(port=port)
    s.on_updated = restart
    s.start()
    print(f"cvprism app is running. Open: {s.url}")
    print("Keep this window open while you use it; press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(s.url)
    try:
        cfg = _cfg()
    except config.NotInitialised:
        cfg = None
    threading.Thread(target=update.check, args=(cfg,), daemon=True).start()  # at most once a day
    try:
        done.wait()
    except KeyboardInterrupt:
        pass
    finally:
        s.stop()
