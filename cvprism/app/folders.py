"""Folder picking for the local app and the setup wizard.

`pick_native` opens the system "Choose folder" window in a separate Python process (Tk must own the main thread,
and the web server runs on worker threads). When Tk or a display is missing, callers fall back to the in-page
browser built from `listing` and `browser_html`, which shows folder names only, never files.
"""
from __future__ import annotations

import html
import os
import string
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode

MAX_ENTRIES = 400
_HIDDEN, _SYSTEM = 0x2, 0x4
TIMEOUT_S = 600

_TK = r"""
import sys
try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:
    sys.exit(3)
try:
    root = tk.Tk()
except Exception:
    sys.exit(4)
root.withdraw()
root.attributes("-topmost", True)
root.update()
p = filedialog.askdirectory(parent=root, title=sys.argv[1], initialdir=sys.argv[2] or None, mustexist=True)
root.destroy()
print(p or "")
"""


class PickerUnavailable(RuntimeError):
    """The system folder window can't be shown here; use the in-page browser."""


def pick_native(title: str = "Choose a folder", start: str = "") -> str:
    """The chosen folder, or "" when the person cancels. Raises PickerUnavailable when no window can open."""
    start = start if start and Path(start).is_dir() else str(Path.home())
    try:
        r = subprocess.run([sys.executable, "-c", _TK, title, start], capture_output=True, text=True,
                           timeout=TIMEOUT_S, encoding="utf-8", errors="replace")
    except (subprocess.TimeoutExpired, OSError) as e:
        raise PickerUnavailable(str(e)) from e
    if r.returncode != 0:
        raise PickerUnavailable((r.stderr or "").strip()[:200] or f"exit {r.returncode}")
    chosen = (r.stdout or "").strip()
    return str(Path(chosen)) if chosen else ""


def shortcuts() -> list[tuple[str, str]]:
    """Places people usually look first: home folders, Google Drive, then drives."""
    home = Path.home()
    out: list[tuple[str, str]] = [("Home", str(home))]
    for name in ("Desktop", "Documents", "Downloads"):
        if (home / name).is_dir():
            out.append((name, str(home / name)))
    try:
        from .. import cloud

        for p in cloud.detect():
            google = "google" in str(p).lower() or p.name == "My Drive"
            out.append(("Google Drive" if google else p.name, str(p)))
    except Exception:  # noqa: BLE001 - detection is a convenience
        pass
    if os.name == "nt":
        for letter in string.ascii_uppercase:
            d = f"{letter}:\\"
            if os.path.isdir(d):
                out.append((f"Drive {letter}:", d))
    else:
        out.append(("Computer", "/"))
    seen, uniq = set(), []
    for label, p in out:
        if p not in seen and Path(p).is_dir():
            seen.add(p)
            uniq.append((label, p))
    return uniq


def listing(path: str) -> tuple[str, str | None, list[tuple[str, str]]]:
    """(this folder, its parent or None, [(sub-folder name, path)]). Hidden folders are skipped."""
    here = Path(path).expanduser().resolve()
    if not here.is_dir():
        raise FileNotFoundError(path)
    subs: list[tuple[str, str]] = []
    try:
        entries = sorted(os.scandir(here), key=lambda e: e.name.lower())
    except PermissionError:
        entries = []
    for e in entries:
        if e.name.startswith((".", "$")):
            continue
        try:
            attrs = getattr(e.stat(follow_symlinks=False), "st_file_attributes", 0)
            if attrs & (_HIDDEN | _SYSTEM):  # Windows system shortcuts such as "Application Data"
                continue
            if e.is_dir():
                subs.append((e.name, str(here / e.name)))
        except OSError:
            continue
        if len(subs) >= MAX_ENTRIES:
            break
    parent = str(here.parent) if here.parent != here else None
    return str(here), parent, subs


def browser_html(path: str, *, field: str, back: str, href, note: str = "") -> str:
    """The in-page folder browser. `href(query)` makes a link to this browser for another folder."""
    h = lambda v: html.escape(str(v), quote=True)  # noqa: E731
    go = lambda p: h(href(urlencode({"field": field, "back": back, "path": p})))  # noqa: E731
    try:
        here, parent, subs = listing(path)
        err = ""
    except (FileNotFoundError, OSError):
        here, parent, subs = "", None, []
        err = "<p class='msg err' role='alert'>That folder can't be opened. Pick one of the places on the left.</p>"
    side = "".join(f"<li><a href='{go(p)}'>{h(l)}</a></li>" for l, p in shortcuts())
    up = f"<li><a href='{go(parent)}'>⬑ Up one level</a></li>" if parent else ""
    rows = "".join(f"<li><a href='{go(p)}'>📁 {h(n)}</a></li>" for n, p in subs) or (
        "<li class='muted'>No folders inside.</li>" if here else "")
    sep = "&" if "?" in back else "?"
    use = (f"<a class='use' href='{h(back)}{sep}{h(urlencode({field: here}))}'>Use this folder</a>" if here else "")
    return (f"<h1>Choose a folder</h1><p class='lede'>Click a folder to open it, then press <b>Use this folder</b>. "
            f"Only folder names are shown here, never your files.{(' ' + h(note)) if note else ''}</p>{err}"
            f"<div class='browser'><ul class='places' aria-label='Places'>{side}</ul>"
            f"<div><p class='here'><b>Now in:</b> {h(here) or '—'}</p>{use} "
            f"<a href='{h(back)}'>Cancel</a>"
            f"<ul class='dirs' aria-label='Folders'>{up}{rows}</ul></div></div>")
