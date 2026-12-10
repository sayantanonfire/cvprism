"""Updates from inside cvprism: check PyPI at most once a day, install the new version where cvprism lives.

The check asks PyPI only for cvprism's public version list; nothing about you is sent. Your career data and
settings live outside the installation, so an update never touches them.

Three kinds of installation:
- "pip": an environment with pip (pip install, start.bat, setup.bat). Updated with pip.
- "bundle": the Windows zip (embedded Python in python\\, libraries in lib\\, no pip). The new wheel is
  downloaded, its SHA-256 checked against PyPI's, and lib\\cvprism is swapped in place.
- "dev": an editable developer copy. Updated with git pull, never from here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__, paths

PYPI = "https://pypi.org/pypi/cvprism/json"
RELEASES = "https://github.com/sayantanonfire/cvprism/releases/latest"
DAY = timedelta(hours=20)  # "about once a day", so a daily app start always gets a fresh check


class UpdateError(RuntimeError):
    pass


@dataclass
class Release:
    version: str
    wheel_url: str = ""
    sha256: str = ""


# ---- versions --------------------------------------------------------------------------------------------------

def parse(v: str) -> tuple[int, ...] | None:
    """'1.10.1' -> (1, 10, 1). Pre-releases and anything unusual -> None (never offered)."""
    if not re.fullmatch(r"\d+(\.\d+)*", (v or "").strip()):
        return None
    return tuple(int(x) for x in v.strip().split("."))


def newer(latest: str | None, current: str = __version__) -> bool:
    a, b = parse(latest or ""), parse(current)
    return a is not None and b is not None and a > b


# ---- checking --------------------------------------------------------------------------------------------------

def fetch(timeout: float = 8.0) -> Release:
    """Ask PyPI for the newest final release of cvprism and its wheel."""
    req = urllib.request.Request(PYPI, headers={"User-Agent": f"cvprism/{__version__}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError) as e:
        raise UpdateError(f"Couldn't reach PyPI to check for updates ({e}). Check your internet connection.") from e
    finals = [v for v, files in (data.get("releases") or {}).items()
              if parse(v) and files and not all(f.get("yanked") for f in files)]
    if not finals:
        raise UpdateError("PyPI didn't list any cvprism versions.")
    best = max(finals, key=parse)
    rel = Release(best)
    for f in data["releases"][best]:
        if f.get("packagetype") == "bdist_wheel" and f.get("filename", "").endswith("py3-none-any.whl"):
            rel.wheel_url, rel.sha256 = f.get("url", ""), (f.get("digests") or {}).get("sha256", "")
    return rel


def _state() -> Path:
    return paths.home() / "state" / "update.json"


def cached() -> dict:
    try:
        return json.loads(_state().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def enabled(cfg: dict | None) -> bool:
    return ((cfg or {}).get("updates") or {}).get("check", True) is not False


def check(cfg: dict | None, force: bool = False, fetcher=None) -> dict:
    """The newest version, from the cache when it is under a day old. Never raises for a background check."""
    fetcher = fetcher or fetch
    c = cached()
    if not force:
        if not enabled(cfg):
            return c
        try:
            at = datetime.fromisoformat(c["checked"])
            if datetime.now(timezone.utc) - at < DAY:
                return c
        except (KeyError, ValueError, TypeError):
            pass
    try:
        rel = fetcher()
        c = {"checked": datetime.now(timezone.utc).isoformat(timespec="seconds"), "latest": rel.version,
             "wheel_url": rel.wheel_url, "sha256": rel.sha256}
        c.pop("error", None)
    except UpdateError as e:
        if force:
            raise
        c = {**c, "error": str(e)}
    _state().parent.mkdir(parents=True, exist_ok=True)
    _state().write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")
    return c


def available(cfg: dict | None = None) -> str | None:
    """The cached newer version, if any (no network: safe on every page)."""
    if not enabled(cfg):
        return None
    latest = cached().get("latest")
    return latest if newer(latest) else None


# ---- what kind of installation is this -------------------------------------------------------------------------

def package_dir() -> Path:
    return Path(__file__).resolve().parent


def bundle_root(pkg: Path | None = None) -> Path | None:
    """The unzipped Windows folder (it holds python\\python.exe and lib\\cvprism), if cvprism runs from one."""
    pkg = pkg or package_dir()
    lib = pkg.parent
    if lib.name.lower() == "lib" and (lib.parent / "python" / "python.exe").is_file():
        return lib.parent
    return None


def _editable() -> bool:
    try:
        from importlib.metadata import distribution

        raw = distribution("cvprism").read_text("direct_url.json")
    except Exception:  # noqa: BLE001 - not installed as a distribution at all: a source checkout
        return True
    if not raw:
        return False
    try:
        return bool(json.loads(raw).get("dir_info", {}).get("editable"))
    except ValueError:
        return False


def kind() -> str:
    if bundle_root():
        return "bundle"
    if _editable():
        return "dev"
    return "pip"


KIND_TEXT = {"pip": "installed with pip (or setup.bat / start.bat)", "bundle": "the Windows download (zip)",
             "dev": "a developer copy (installed from source code)"}


def on_disk_version(pkg: Path | None = None) -> str | None:
    """The version of the code now on disk, which differs from __version__ after an update."""
    try:
        text = ((pkg or package_dir()) / "__init__.py").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else None


# ---- installing ------------------------------------------------------------------------------------------------

def install(cfg: dict | None = None, *, how: str | None = None, runner=None, downloader=None,
            background: bool | None = None, relaunch: bool = False, spawner=None) -> tuple[str, str]:
    """Install the newest version. Returns (what happened in plain words, mode).

    mode "done": installed now (the caller restarts cvprism). "background": a helper installs it once cvprism
    has closed and then reopens it, because Windows can't replace cvprism.exe while it runs. "none": nothing to do.
    """
    how = how or kind()
    if how == "dev":
        raise UpdateError("This is a developer copy of cvprism. Update it with `git pull` in its folder, "
                          "then reinstall it there.")
    info = check(cfg, force=True)
    latest = info.get("latest")
    if not newer(latest):
        return f"You already have the newest version ({__version__}).", "none"
    if how == "bundle":
        install_wheel_into_bundle(info, downloader=downloader)
        return f"Updated cvprism from {__version__} to {latest}.", "done"
    if background is None:
        background = use_helper()
    if background:
        (spawner or start_helper)(latest, relaunch=relaunch)
        return (f"Updating cvprism from {__version__} to {latest}. cvprism closes now and the update finishes in "
                f"about a minute.", "background")
    r = (runner or subprocess.run)([sys.executable, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check",
                                    f"cvprism=={latest}"], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        raise UpdateError("pip couldn't install the update: " + " ".join(tail))
    return f"Updated cvprism from {__version__} to {latest}.", "done"


def use_helper() -> bool:
    """Windows keeps a running cvprism.exe locked, so pip there runs in a helper after cvprism closes."""
    return os.name == "nt"


# Runs on its own (python -I helper.py), never importing cvprism, so pip can replace every cvprism file.
HELPER = r'''
import json, os, subprocess, sys, time
from pathlib import Path

py, latest, current, state, relaunch = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), sys.argv[5] == "1"
scripts = Path(py).parent
state.mkdir(parents=True, exist_ok=True)


def say(msg):
    with open(state / "update.log", "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    try:
        print(msg, flush=True)
    except OSError:
        pass


def free(p):
    """Windows keeps a running cvprism.exe locked: it can be renamed only once it has closed."""
    probe = p.with_name(p.name + ".probe")
    try:
        os.replace(p, probe)
        os.replace(probe, p)
        return True
    except OSError:
        return False


def pip(*args):
    return subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", *args],
                          capture_output=True, text=True)


say(f"Updating cvprism {current} -> {latest}: waiting for cvprism to close...")
deadline = time.time() + 180
while time.time() < deadline and not all(free(p) for p in scripts.glob("cvprism*.exe")):
    time.sleep(1)
time.sleep(1)
r = pip("--upgrade", f"cvprism=={latest}")
ok = r.returncode == 0
err = "" if ok else (r.stderr or r.stdout or "").strip()[-600:]
if ok:
    say(f"cvprism updated to {latest}.")
else:
    say("The update didn't work: " + err)
    back = pip(f"cvprism=={current}")  # whatever pip left behind, make the old version whole again
    say(f"Kept cvprism {current}." if back.returncode == 0 else "Couldn't restore the old version: "
        + (back.stderr or "")[-300:])
f = state / "update.json"
try:
    data = json.loads(f.read_text(encoding="utf-8"))
except (OSError, ValueError):
    data = {}
data["last_result"] = {"ok": ok, "version": latest if ok else current, "error": err,
                       "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
f.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
if relaunch:
    flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
    subprocess.Popen([py, "-m", "cvprism", "app"], creationflags=flags, start_new_session=os.name != "nt",
                     close_fds=True)
'''


def start_helper(latest: str, *, relaunch: bool = False, detach: bool = True) -> None:
    """Start the update helper. With relaunch it reopens the app when done (the app closes meanwhile)."""
    state = paths.home() / "state"
    state.mkdir(parents=True, exist_ok=True)
    script = state / "update_helper.py"
    script.write_text(HELPER, encoding="utf-8")
    argv = [sys.executable, "-I", str(script), sys.executable, latest, __version__, str(state), "1" if relaunch else "0"]
    flags = 0
    if os.name == "nt" and detach:
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, creationflags=flags,
                     start_new_session=detach and os.name != "nt", close_fds=True)


def last_result() -> dict:
    return cached().get("last_result") or {}


def _download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"cvprism/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except OSError as e:
        raise UpdateError(f"Couldn't download the update ({e}).") from e


def _requirements(meta: str) -> list[str]:
    """Libraries the new version always needs (not the optional extras)."""
    out = []
    for line in meta.splitlines():
        if line.startswith("Requires-Dist:") and "extra ==" not in line:
            m = re.match(r"Requires-Dist:\s*([A-Za-z0-9_.\-]+)", line)
            if m:
                out.append(m.group(1))
    return out


def _have(name: str, lib: Path) -> bool:
    norm = re.sub(r"[-_.]+", "_", name).lower()
    for d in lib.glob("*.dist-info"):
        if re.sub(r"[-_.]+", "_", d.name[: -len(".dist-info")].rsplit("-", 1)[0]).lower() == norm:
            return True
    return False


def install_wheel_into_bundle(info: dict, *, root: Path | None = None, downloader=None) -> None:
    root = root or bundle_root()
    if root is None:
        raise UpdateError("This isn't the Windows download, so it can't be updated this way.")
    url, want = info.get("wheel_url"), (info.get("sha256") or "").lower()
    if not url or not want:
        raise UpdateError("PyPI didn't list a download for this version. Download the new zip instead: " + RELEASES)
    data = (downloader or _download)(url)
    if hashlib.sha256(data).hexdigest() != want:
        raise UpdateError("The download didn't match PyPI's fingerprint, so it wasn't installed. Try again later.")
    lib = root / "lib"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        whl = Path(tmp) / "new.whl"
        whl.write_bytes(data)
        stage = Path(tmp) / "stage"
        with zipfile.ZipFile(whl) as z:
            for n in z.namelist():  # no absolute paths or ".." in a wheel we install
                if n.startswith(("/", "\\")) or ".." in Path(n).parts:
                    raise UpdateError("The download looked wrong, so it wasn't installed.")
            z.extractall(stage)
        new_info = next(stage.glob("cvprism-*.dist-info"), None)
        if new_info is None or not (stage / "cvprism").is_dir():
            raise UpdateError("The download looked wrong, so it wasn't installed.")
        missing = [r for r in _requirements((new_info / "METADATA").read_text(encoding="utf-8")) if not _have(r, lib)]
        if missing:
            raise UpdateError(f"This version needs libraries the Windows download doesn't have yet "
                              f"({', '.join(missing)}). Download the new zip instead: {RELEASES}")
        old = Path(tmp) / "old"
        old.mkdir()
        moved: list[tuple[Path, Path]] = []
        try:
            for p in [lib / "cvprism", *lib.glob("cvprism-*.dist-info")]:
                if p.exists():
                    dest = old / p.name
                    os.replace(p, dest)
                    moved.append((dest, p))
            os.replace(stage / "cvprism", lib / "cvprism")
            os.replace(new_info, lib / new_info.name)
        except OSError as e:
            for dest, orig in reversed(moved):  # put the old version back
                if not orig.exists():
                    os.replace(dest, orig)
            raise UpdateError(f"Couldn't replace the old version ({e}). Nothing was changed.") from e
        shutil.rmtree(old, ignore_errors=True)


# ---- restarting ------------------------------------------------------------------------------------------------

def relaunch_app(port: int = 0) -> None:
    """Start the new version of the app in its own window; the caller then stops the old one."""
    argv = [sys.executable, "-m", "cvprism", "app"] + (["--port", str(port)] if port else [])
    flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0  # type: ignore[attr-defined]
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, creationflags=flags, start_new_session=os.name != "nt",
                     close_fds=True)
