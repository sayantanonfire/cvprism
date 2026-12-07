"""Browser-based first-run setup. Serves one form on 127.0.0.1, guarded by a one-time token and a Host-header
check (DNS-rebinding defence). Calls the same `configure()` as the terminal setup.

Plain words: "main computer" (hub, indigo) and "extra computer" (spoke, teal), linked by a "shared meeting folder"
(amber). Every folder box has Browse…, and every question has a "?" pop-up.
"""
from __future__ import annotations

import html
import json
import secrets
import socket
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..app import folders, guide
from ..app.guide import tip
from ..app.pages import CSS as APP_CSS
from ..app.pages import folder_field
from ..app.server import APP_JS
from . import wizard

CSP = ("default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; "
       "form-action 'self'")
CSS = APP_CSS + """
main{max-width:720px}
fieldset{border:0;border-top:1px solid var(--line);margin:0;padding:22px 0 8px}
legend{font-size:17px;font-weight:650;padding:0 0 6px}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:4px}
.tile{display:block;border:2px solid var(--line);border-radius:10px;padding:12px 14px;background:#fff;cursor:pointer;margin:0;font-weight:400}
.tile input{margin-right:8px}
.tile b{font-weight:650}
.tile span{display:block;color:var(--muted);font-size:13.5px;margin-top:4px}
.tile.main:has(input:checked){border-color:var(--main);box-shadow:inset 0 0 0 1px var(--main)}
.tile.extra:has(input:checked){border-color:var(--extra);box-shadow:inset 0 0 0 1px var(--extra)}
.tile.main b{color:var(--main)}.tile.extra b{color:var(--extra)}
form:has(input[value=spoke]:checked) .only-main{display:none}
form:has(input[value=hub]:checked) .only-extra{display:none}
.error{border-left:4px solid var(--err);background:#FBEAE9;padding:10px 14px;margin:0 0 24px;border-radius:0 6px 6px 0}
.done{background:#fff;border:1px solid var(--line);border-radius:12px;padding:20px 24px}
@media (max-width:560px){.tiles{grid-template-columns:1fr}}
"""
FIELDS = ("vault", "conn_folder", "watch")
KINDS = [("", "Choose one (skip if this is your only computer)"), ("gdrive", "Google Drive (or OneDrive, Dropbox) folder"),
         ("git", "Private GitHub repository"), ("usb", "USB stick"), ("syncthing", "Syncthing folder")]


def _page(body: str, title: str = "Set up cvprism", token: str = "") -> bytes:
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<meta name='csrf' content='{html.escape(token)}'><title>{html.escape(title)}</title>"
            f"<style>{CSS}</style><script src='/static/app.js' defer></script></head><body>"
            f"<div class='spectrum' aria-hidden='true'></div><main>{body}</main></body></html>").encode("utf-8")


def adapters_from(f: dict) -> list[str]:
    """The shared meeting folder chosen in plain words, as setup's transport list."""
    if (f.get("adapters") or "").strip():  # older form / scripted use
        return [x.strip() for x in f["adapters"].split(",") if x.strip()]
    kind = f.get("conn_kind") or ""
    if kind in ("gdrive", "syncthing") and (f.get("conn_folder") or "").strip():
        return [f"{kind}:{f['conn_folder'].strip()}"]
    if kind == "git" and (f.get("conn_repo") or "").strip():
        return [f"git:{f['conn_repo'].strip()}"]
    if kind == "usb":
        return ["usb"]
    return []


def form_html(token: str, values: dict | None = None, error: str | None = None) -> bytes:
    raw = values or {}
    v = {k: html.escape(str(x)) for k, x in raw.items()}
    role = raw.get("role", "hub")
    err = f"<p class='error' role='alert'>{html.escape(error)}</p>" if error else ""
    checked = "" if values is not None and "role" in raw and not raw.get("claude") else "checked"
    back = f"/?t={token}"
    name = v.get("name") or html.escape(socket.gethostname().lower()[:30])
    kind = raw.get("conn_kind", "")
    kinds = "".join(f"<option value='{k}'{' selected' if k == kind else ''}>{html.escape(t)}</option>" for k, t in KINDS)
    return _page(f"""
<h1>Set up cvprism on this computer</h1>
<p class="lede">cvprism builds your <b>career memory</b>: a private record of your real work that keeps growing
and stays in sync on all your computers. Claude or any other AI can read it to write CVs where every line can be
checked. Setup takes about a minute, and you can change any answer later.</p>
{err}
<form method="post" action="/setup">
<input type="hidden" name="token" value="{html.escape(token)}">
<fieldset><legend>Is this your main computer?{tip('role')}</legend>
<div class="tiles" role="radiogroup">
<label class="tile main"><input type="radio" name="role" value="hub" {'checked' if role == 'hub' else ''}><b>My main computer</b>
<span>Keeps your full career history and makes your CVs. Choose this on your first computer.</span></label>
<label class="tile extra"><input type="radio" name="role" value="spoke" {'checked' if role == 'spoke' else ''}><b>An extra computer</b>
<span>Another computer you work on. It passes what you do to your main computer.</span></label>
</div>
<label for="name">A nickname for this computer{tip('device_name')}</label>
<input type="text" id="name" name="name" required value="{name}">
</fieldset>
<fieldset class="only-main"><legend>Where to keep your career memory</legend>
{folder_field('vault', 'Memory folder', raw.get('vault') or str(wizard.default_vault_path()), back, tip_key='data_folder',
              hint='Private to you. The default is fine for most people.', title='Choose where to keep your career data')}
</fieldset>
<fieldset><legend><span class="only-main">Using more than one computer? (optional)</span><span class="only-extra">How does this computer reach your main computer?</span>{tip('meeting_folder')}</legend>
<p class="muted">Your computers share one <b style="color:var(--shared)">meeting folder</b> you already have. Pick the same one on every computer. <a href="/how?t={html.escape(token)}" target="_blank">See how it works</a></p>
<label for="conn_kind">Kind of shared meeting folder</label><select id="conn_kind" name="conn_kind" class="conn-kind">{kinds}</select>
<div class="conn-folder">{folder_field('conn_folder', 'The shared folder', raw.get('conn_folder', ''), back,
              hint='Pick the same folder on every computer.', title='Choose the shared meeting folder')}</div>
<div class="conn-repo"><label for="conn_repo">Repository address</label>
<input type="text" id="conn_repo" name="conn_repo" placeholder="https://github.com/you/cvprism-sync" value="{v.get('conn_repo', '')}"></div>
</fieldset>
<fieldset><legend>What should cvprism notice? (optional)</legend>
{folder_field('watch', 'Project folders', raw.get('watch', ''), back, tip_key='watch', append=True,
              hint='Separate several with commas. Only tool and library names are noticed, never file contents.',
              title='Choose a project folder')}
<label class="check"><input type="checkbox" name="claude" {checked}> Learn skills from my Claude Code sessions (never code, prompts or data){tip('claude')}</label>
</fieldset>
<button type="submit">Finish setup</button>
</form>""", token=token)


def how_html() -> bytes:
    return _page(f"<h1>How your computers work together</h1>{guide.network_html()}", "How it works")


def done_html(cfg: dict) -> bytes:
    name = html.escape(cfg["name"])
    hub = cfg["role"] == "hub"
    what = ("your <b style='color:var(--main)'>main computer</b>" if hub else
            "an <b style='color:var(--extra)'>extra computer</b>")
    return _page(f"""<div class="done">
<h1>{name} is ready</h1>
<p class="lede">This is {what}. Your career memory starts here. The cvprism app opens in a new tab in a moment,
with a short checklist: first fill your memory, then turn on automatic updates so it keeps growing and stays in
sync. You can close this tab.</p>
<p class="muted">If the app doesn't open, double-click <b>start.bat</b> (Windows) or <b>start.sh</b> (Mac/Linux)
again, or run <code>cvprism app</code>.</p></div>""", title="cvprism is ready")


def _friendly(err: str) -> str:
    if "No vault found" in err:
        return ("Your main computer hasn't put anything in that meeting folder yet. On the main computer, open "
                "cvprism → More → My computers, add this same folder and press Sync now. Then finish setup here.")
    if "needs at least one" in err:
        return "An extra computer needs a shared meeting folder: choose one in step 2 so it can reach your main computer."
    return err


class WizardServer:
    def __init__(self, port: int = 0, force: bool = False):
        self.token = secrets.token_urlsafe(18)
        self.done = threading.Event()
        self.result: dict | None = None
        self.force = force
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # keep the terminal quiet
                pass

            def _host_ok(self) -> bool:
                host = (self.headers.get("Host") or "").split(":")[0]
                return host in ("127.0.0.1", "localhost")

            def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8") -> None:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", CSP)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # noqa: N802
                u = urllib.parse.urlparse(self.path)
                q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                if not self._host_ok():
                    return self._send(403, _page("<h1>Open the link printed in your terminal</h1>"))
                if u.path == "/static/app.js":
                    return self._send(200, APP_JS.read_bytes(), "text/javascript; charset=utf-8")
                back = f"/?t={outer.token}"
                if u.path == "/folders":
                    if not secrets.compare_digest(q.get("back", ""), back) or q.get("field") not in FIELDS:
                        return self._send(403, _page("<h1>Open the link printed in your terminal</h1>"))
                    body = folders.browser_html(q.get("path") or str(Path.home()), field=q["field"], back=back,
                                                href=lambda qs: "/folders?" + qs)
                    return self._send(200, _page(body, "Choose a folder", outer.token))
                if not secrets.compare_digest(q.get("t", ""), outer.token):
                    return self._send(403, _page("<h1>Open the link printed in your terminal</h1>"))
                if u.path == "/how":
                    return self._send(200, how_html())
                prefill = {k: q[k] for k in FIELDS if q.get(k)}
                self._send(200, form_html(outer.token, prefill or None))

            def do_POST(self):  # noqa: N802
                n = min(int(self.headers.get("Content-Length") or 0), 64_000)
                f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8")).items()}
                path = urllib.parse.urlparse(self.path).path
                if path == "/pick":
                    if not self._host_ok() or not secrets.compare_digest(f.get("csrf", ""), outer.token):
                        return self._send(403, b"{}", "application/json")
                    try:
                        out = {"path": folders.pick_native(f.get("title") or "Choose a folder", f.get("start", ""))}
                    except folders.PickerUnavailable:
                        out = {"fallback": True}
                    return self._send(200, json.dumps(out).encode(), "application/json; charset=utf-8")
                if not self._host_ok() or f.get("token") != outer.token or path != "/setup":
                    return self._send(403, _page("<h1>This form has expired</h1>"))
                split = lambda s: [x.strip() for x in (s or "").split(",") if x.strip()]  # noqa: E731
                role = f.get("role", "hub")
                try:
                    cfg = wizard.configure(
                        name=(f.get("name") or "").strip() or "device", role=role,
                        vault_path=Path(f["vault"]) if role == "hub" and f.get("vault") else None,
                        adapters=adapters_from(f), watch_paths=split(f.get("watch")),
                        claude_session=bool(f.get("claude")), force=outer.force)
                except wizard.SetupError as e:
                    return self._send(400, form_html(outer.token, f, _friendly(str(e))))
                outer.result = cfg
                self._send(200, done_html(cfg))
                outer.done.set()

        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/?t={self.token}"
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def run(force: bool = False, open_browser: bool = True) -> dict | None:
    import webbrowser

    s = WizardServer(force=force)
    s.start()
    print(f"Open this link to set up cvprism: {s.url}")
    if open_browser:
        webbrowser.open(s.url)
    try:
        s.done.wait()
        import time

        time.sleep(0.5)  # let the browser receive the confirmation page
    except KeyboardInterrupt:
        pass
    finally:
        s.stop()
    return s.result
