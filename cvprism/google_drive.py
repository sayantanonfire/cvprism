"""Google Drive by signing in: the CV Prism folder without Google Drive for desktop (ADR-026).

Sign-in is Google's OAuth 2.0 for desktop apps (authorization code + PKCE, loopback redirect). cvprism asks for
`drive.file`, so it can only see and change the files it creates itself, and `openid email` to show who is signed
in. The refresh token is kept in the cvprism data folder (secrets/google.json), never in the vault or the Drive.
Everything uses the standard library: no Google libraries to install.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import __version__, paths

# The cvprism sign-in ID (a Google Cloud "Desktop app" OAuth client). For installed apps Google documents that
# the secret is not confidential, but it is kept out of the repository: the release workflow writes
# cvprism/_google_client.py from the GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET repository secrets
# (docs/guide/google-sign-in-setup.md). Anyone can also use their own on the Google Drive page or with
# CVPRISM_GOOGLE_CLIENT_ID/_SECRET.
CLIENT_ID = ""
CLIENT_SECRET = ""
try:
    from ._google_client import CLIENT_ID, CLIENT_SECRET  # type: ignore[import-not-found,no-redef]  # noqa: F401
except ImportError:
    pass

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
FILES_URL = "https://www.googleapis.com/drive/v3/files"
UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
SCOPES = "openid email https://www.googleapis.com/auth/drive.file"
FOLDER_MIME = "application/vnd.google-apps.folder"
ROOT_NAME = "CV Prism"


class GoogleError(RuntimeError):
    pass


class SignedOut(GoogleError):
    pass


DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"
NO_DRIVE = ("Google didn't give cvprism access to Drive: on Google's page the box \"See, edit, create and delete "
            "only the specific Google Drive files you use with this app\" was left unticked. Press Sign in with "
            "Google again and tick that box.")


# ---- plumbing ---------------------------------------------------------------------------------------------------

def _http(method: str, url: str, *, headers: dict | None = None, data: bytes | None = None,
          timeout: float = 60) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": f"cvprism/{__version__}", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except OSError as e:
        raise GoogleError(f"Couldn't reach Google ({e}). Check your internet connection.") from e


def _json(body: bytes) -> dict:
    try:
        return json.loads(body.decode("utf-8") or "{}")
    except ValueError:
        return {}


def _secrets_file() -> Path:
    return paths.home() / "secrets" / "google.json"


def _read_secrets() -> dict:
    try:
        return json.loads(_secrets_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_secrets(data: dict) -> None:
    f = _secrets_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, f)


def _state_file() -> Path:
    return paths.home() / "state" / "google-drive.json"


def _read_state() -> dict:
    try:
        return json.loads(_state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_state(st: dict) -> None:
    _state_file().parent.mkdir(parents=True, exist_ok=True)
    _state_file().write_text(json.dumps(st, indent=1) + "\n", encoding="utf-8")


# ---- the sign-in ID -------------------------------------------------------------------------------------------------

def client() -> tuple[str, str]:
    """(client id, secret): your own (saved on the page or in the environment), else cvprism's."""
    own = _read_secrets().get("client") or {}
    cid = own.get("id") or os.environ.get("CVPRISM_GOOGLE_CLIENT_ID") or CLIENT_ID
    sec = own.get("secret") or os.environ.get("CVPRISM_GOOGLE_CLIENT_SECRET") or CLIENT_SECRET
    return cid, sec


def ready() -> bool:
    return bool(client()[0])


def set_client(cid: str, secret: str) -> None:
    cid, secret = cid.strip(), secret.strip()
    if not cid.endswith(".apps.googleusercontent.com"):
        raise GoogleError("That doesn't look like a Google client ID. It ends with .apps.googleusercontent.com.")
    data = _read_secrets()
    data["client"] = {"id": cid, "secret": secret}
    data.pop("refresh_token", None)  # a token belongs to the ID that made it
    _write_secrets(data)


# ---- signing in ---------------------------------------------------------------------------------------------------

_pending: dict[str, tuple[str, str, float]] = {}  # state -> (code verifier, redirect uri, created)


def sign_in_url(redirect_uri: str) -> str:
    cid, _ = client()
    if not cid:
        raise GoogleError("Google sign-in isn't set up in this copy of cvprism yet.")
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    now = time.time()
    for k in [k for k, v in _pending.items() if now - v[2] > 900]:
        _pending.pop(k, None)
    _pending[state] = (verifier, redirect_uri, now)
    return AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect_uri, "response_type": "code", "scope": SCOPES,
        "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
        "access_type": "offline", "prompt": "consent"})


def finish_sign_in(state: str, code: str = "", error: str = "") -> str:
    """Handle Google's redirect back. Returns the signed-in email."""
    got = _pending.pop(state or "", None)
    if got is None:
        raise GoogleError("This sign-in link has expired. Press Sign in with Google again.")
    if error or not code:
        raise GoogleError("Sign-in was cancelled. Press Sign in with Google to try again."
                          if error in ("", "access_denied") else f"Google said: {error}")
    verifier, redirect_uri, _ = got
    cid, sec = client()
    form = {"client_id": cid, "code": code, "code_verifier": verifier, "grant_type": "authorization_code",
            "redirect_uri": redirect_uri}
    if sec:
        form["client_secret"] = sec
    status, body = _http("POST", TOKEN_URL, headers={"Content-Type": "application/x-www-form-urlencoded"},
                         data=urllib.parse.urlencode(form).encode())
    tok = _json(body)
    if status != 200 or not tok.get("refresh_token"):
        raise GoogleError(f"Google didn't accept the sign-in ({tok.get('error_description') or tok.get('error') or status}). "
                          "Try again.")
    if DRIVE_SCOPE not in str(tok.get("scope", DRIVE_SCOPE)).split():
        raise GoogleError(NO_DRIVE)
    email = _email(tok.get("access_token", ""))
    data = _read_secrets()
    data.update({"refresh_token": tok["refresh_token"], "email": email, "client_id": cid})
    _write_secrets(data)
    _token_cache.update({"token": tok.get("access_token", ""), "until": time.time() + int(tok.get("expires_in", 0)) - 60})
    return email


def _email(access: str) -> str:
    try:
        status, body = _http("GET", USERINFO_URL, headers={"Authorization": f"Bearer {access}"}, timeout=20)
    except GoogleError:
        return ""
    return _json(body).get("email", "") if status == 200 else ""


def signed_in() -> str | None:
    """The signed-in email ('' if Google didn't say), or None."""
    data = _read_secrets()
    if not data.get("refresh_token"):
        return None
    return data.get("email") or ""


_token_cache: dict = {"token": "", "until": 0.0}


def access_token() -> str:
    if _token_cache["token"] and time.time() < _token_cache["until"]:
        return _token_cache["token"]
    data = _read_secrets()
    if not data.get("refresh_token"):
        raise SignedOut("Not signed in to Google.")
    cid, sec = client()
    form = {"client_id": cid, "refresh_token": data["refresh_token"], "grant_type": "refresh_token"}
    if sec:
        form["client_secret"] = sec
    status, body = _http("POST", TOKEN_URL, headers={"Content-Type": "application/x-www-form-urlencoded"},
                         data=urllib.parse.urlencode(form).encode())
    tok = _json(body)
    if status != 200:
        if tok.get("error") in ("invalid_grant", "unauthorized_client", "invalid_client"):
            data.pop("refresh_token", None)
            _write_secrets(data)
            raise SignedOut("Google signed cvprism out (access was removed or expired). Sign in again.")
        raise GoogleError(f"Google didn't answer as expected ({status}). cvprism tries again after the next build.")
    _token_cache.update({"token": tok["access_token"], "until": time.time() + int(tok.get("expires_in", 3600)) - 60})
    return tok["access_token"]


def sign_out() -> None:
    """Remove cvprism's access at Google and forget the sign-in here. Files in Drive stay."""
    data = _read_secrets()
    tok = data.pop("refresh_token", None)
    data.pop("email", None)
    _write_secrets(data)
    _token_cache.update({"token": "", "until": 0.0})
    _write_state({})
    if tok:
        try:
            _http("POST", REVOKE_URL, headers={"Content-Type": "application/x-www-form-urlencoded"},
                  data=urllib.parse.urlencode({"token": tok}).encode(), timeout=20)
        except GoogleError:
            pass  # offline: forgotten here anyway; Google also drops unused tokens


# ---- Drive ----------------------------------------------------------------------------------------------------------

def _api(method: str, url: str, *, data: bytes | None = None, ctype: str | None = None) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {access_token()}"}
    if ctype:
        headers["Content-Type"] = ctype
    status, body = _http(method, url, headers=headers, data=data)
    if status == 401:  # token expired early: once more with a fresh one
        _token_cache.update({"token": "", "until": 0.0})
        headers["Authorization"] = f"Bearer {access_token()}"
        status, body = _http(method, url, headers=headers, data=data)
    out = _json(body)
    if status == 403 and "insufficientPermissions" in json.dumps(out):
        data_ = _read_secrets()
        data_.pop("refresh_token", None)
        _write_secrets(data_)
        _token_cache.update({"token": "", "until": 0.0})
        raise SignedOut(NO_DRIVE)
    return status, out


def _why(out: dict) -> str:
    err = out.get("error")
    return (err.get("message") if isinstance(err, dict) else str(err or "")) or "no reason given"


def _alive(file_id: str) -> bool:
    status, meta = _api("GET", f"{FILES_URL}/{file_id}?fields=id,trashed")
    return status == 200 and not meta.get("trashed")


def _mkdir(name: str, parent: str | None) -> str:
    meta = {"name": name, "mimeType": FOLDER_MIME, **({"parents": [parent]} if parent else {})}
    status, out = _api("POST", f"{FILES_URL}?fields=id", data=json.dumps(meta).encode(), ctype="application/json")
    if status not in (200, 201) or not out.get("id"):
        raise GoogleError(f"Couldn't make the folder {name!r} in your Drive ({status}: {_why(out)}).")
    return out["id"]


def _mime(rel: str) -> str:
    ext = rel.rsplit(".", 1)[-1].lower() if "." in rel else ""
    return {"pdf": "application/pdf", "md": "text/markdown", "txt": "text/plain", "json": "application/json",
            "svg": "image/svg+xml",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}.get(ext,
                                                                                                 "application/octet-stream")


def _upload(rel: str, data: bytes, parent: str, file_id: str | None) -> str:
    boundary = "cvprism" + secrets.token_hex(12)
    meta = {"name": rel.rsplit("/", 1)[-1]}
    if not file_id:
        meta["parents"] = [parent]
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n"
            f"--{boundary}\r\nContent-Type: {_mime(rel)}\r\n\r\n").encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode()
    ctype = f"multipart/related; boundary={boundary}"
    if file_id:
        status, out = _api("PATCH", f"{UPLOAD_URL}/{file_id}?uploadType=multipart&fields=id", data=body, ctype=ctype)
        if status == 404:
            file_id = None  # deleted in Drive: make it again
            return _upload(rel, data, parent, None)
    else:
        status, out = _api("POST", f"{UPLOAD_URL}?uploadType=multipart&fields=id", data=body, ctype=ctype)
    if status not in (200, 201) or not out.get("id"):
        raise GoogleError(f"Couldn't upload {rel} ({status}: {_why(out)}).")
    return out["id"]


def upload(cfg: dict) -> list[str]:
    """Bring the CV Prism folder in Google Drive up to date. Only changed files are sent."""
    from . import cloud

    if signed_in() is None:
        raise SignedOut("Not signed in to Google. Press Sign in with Google first.")
    files = cloud.collect(cfg)
    st = _read_state()
    if st.get("account") != (signed_in() or "") or st.get("client") != client()[0]:
        st = {}  # another account or sign-in ID: start a fresh folder
    st.update({"account": signed_in() or "", "client": client()[0]})
    folders: dict = st.setdefault("folders", {})
    known: dict = st.setdefault("files", {})
    if not folders.get("") or not _alive(folders[""]):
        folders.clear()
        known.clear()  # the folder was deleted in Drive: everything goes up again
        folders[""] = _mkdir(ROOT_NAME, None)

    def folder(path: str) -> str:
        if path in folders:
            return folders[path]
        parent, _, name = path.rpartition("/")
        folders[path] = _mkdir(name, folder(parent))
        return folders[path]

    sent = size = 0
    try:
        for rel, data in files.items():
            size += len(data)
            sha = hashlib.sha256(data).hexdigest()
            have = known.get(rel) or {}
            if have.get("sha") == sha:
                continue
            fid = _upload(rel, data, folder(rel.rpartition("/")[0]), have.get("id"))
            known[rel] = {"id": fid, "sha": sha}
            sent += 1
        removed = 0
        for rel in sorted(set(known) - set(files)):
            status, _ = _api("DELETE", f"{FILES_URL}/{known[rel]['id']}")
            if status in (200, 204, 404):
                known.pop(rel)
                removed += 1
    finally:
        st["uploaded"] = time.strftime("%Y-%m-%d %H:%M")
        _write_state(st)
    return [f"Google Drive: {sent} file(s) uploaded, {removed} removed, {len(files)} in total, "
            f"{size / 1024:.0f} KB, in the CV Prism folder of {signed_in() or 'your Drive'}"]


def last_upload() -> str:
    return _read_state().get("uploaded", "")


def folder_link() -> str | None:
    fid = (_read_state().get("folders") or {}).get("")
    return f"https://drive.google.com/drive/folders/{fid}" if fid else None


def auto_upload(cfg: dict) -> list[str]:
    """After a build or sync on the main computer, when signed in and "keep it up to date" is on. Never raises."""
    if cfg.get("role") != "hub" or signed_in() is None or (cfg.get("google") or {}).get("auto") is False:
        return []
    try:
        return upload(cfg)
    except Exception as e:  # noqa: BLE001 - Google being away must never break a build
        return [f"Google Drive not updated: {e}"]


def sign_in_here(open_browser: bool = True, timeout: float = 300, opener=None) -> str:
    """Sign in from a terminal: a one-time page on 127.0.0.1 receives Google's answer. Returns the email."""
    import threading
    import webbrowser
    from http.server import BaseHTTPRequestHandler, HTTPServer

    result: dict = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):  # noqa: N802
            u = urllib.parse.urlparse(self.path)
            if u.path != "/google/callback":
                self.send_response(404)
                self.end_headers()
                return
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            try:
                result["email"] = finish_sign_in(q.get("state", ""), q.get("code", ""), q.get("error", ""))
                text = "Signed in. You can close this tab and go back to cvprism."
            except GoogleError as e:
                result["error"] = str(e)
                text = str(e)
            body = f"<!doctype html><meta charset=utf-8><title>cvprism</title><p>{_esc(text)}</p>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    url = sign_in_url(f"http://127.0.0.1:{srv.server_address[1]}/google/callback")
    t = threading.Thread(target=srv.handle_request, daemon=True)
    srv.timeout = timeout
    t.start()
    print("Sign in to Google in your browser. If it didn't open, open this link:\n" + url, flush=True)
    if open_browser:
        (opener or webbrowser.open)(url)
    t.join(timeout + 5)
    srv.server_close()
    if "error" in result:
        raise GoogleError(result["error"])
    if "email" not in result:
        raise GoogleError("No answer from Google in time. Try again.")
    return result["email"]


def _esc(s: str) -> str:
    import html

    return html.escape(s)
