"""Guided set-up of the verify page and its scan-to-verify QR code, for people who never edit YAML.

The verify page lives on the person's own free GitHub Pages site (`<user>.github.io`). cvprism already knows how to
publish it (compile/verify.py). This module turns a GitHub user name into that target, checks that the site's
repository exists, and saves or removes it in profile.yaml.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .. import paths, yamlio

_USER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")


def target_for(username: str, folder: str) -> dict:
    u = (username or "").strip().lstrip("@")
    if not _USER.match(u) or u.endswith("-") or "--" in u:
        raise ValueError("That doesn't look like a GitHub user name. It's the name in your GitHub address, "
                         "e.g. 'asha-verma' in github.com/asha-verma.")
    sub = re.sub(r"[^a-z0-9]+", "-", (folder or "").lower()).strip("-") or "cv"
    return {"repo": f"https://github.com/{u}/{u}.github.io.git", "path": sub,
            "url": f"https://{u.lower()}.github.io/{sub}", "github_user": u}


def check(repo: str) -> tuple[bool, str]:
    """Does the site's repository exist? Reading a public repository needs no login."""
    try:
        r = subprocess.run(["git", "ls-remote", "--heads", repo], capture_output=True, text=True, timeout=30,
                           env={**__import__("os").environ, "GIT_TERMINAL_PROMPT": "0"})
    except FileNotFoundError:
        return False, "Git isn't installed on this computer. Install it from git-scm.com, then press 'Check the site'."
    except subprocess.TimeoutExpired:
        return False, "GitHub didn't answer in time. Check your internet connection, then press 'Check the site'."
    if r.returncode == 0:
        return True, ("Found your site's repository. Build a CV with 'Publish a verify page' ticked: the first time, "
                      "GitHub may ask you to sign in, and the page can take a minute or two to appear.")
    return False, ("cvprism couldn't find that repository yet. Create it with step 2 above (it must be public and "
                   "named exactly as shown), then press 'Check the site'.")


def plain_error(text: str) -> str:
    """Turn a git failure from publishing into one sentence a non-developer can act on."""
    t = (text or "").lower()
    if "not found" in t or "does not exist" in t:
        return "your site's repository doesn't exist yet. Create it (step 2 on the Verify page & QR code page)"
    if any(k in t for k in ("authentication", "permission denied", "403", "could not read username", "terminal prompts")):
        return "GitHub needs you to sign in. Build again and sign in when your computer asks"
    if any(k in t for k in ("could not resolve", "timed out", "unable to access", "network")):
        return "GitHub couldn't be reached. Check your internet connection"
    if "git" in t and ("not recognized" in t or "no such file" in t):
        return "Git isn't installed on this computer. Install it from git-scm.com"
    return "something went wrong while uploading to GitHub (" + text.strip()[:160] + ")"


def current(vault: Path) -> dict | None:
    f = vault / "profile.yaml"
    prof = (yamlio.load(f) if f.is_file() else None) or {}
    return prof.get("verify") or None


def save(vault: Path, target: dict) -> None:
    f = vault / "profile.yaml"
    prof = (yamlio.load(f) if f.is_file() else None) or {"v": 1, "person": {"name": "Your Name"}}
    old = prof.get("verify") or {}
    if old.get("repo") and old.get("repo") != target["repo"]:
        shutil.rmtree(paths.home() / "state" / "verify-site", ignore_errors=True)  # a clone of the old site
    keep = {k: v for k, v in old.items() if k in ("signing_key",)}
    prof["verify"] = {**keep, **target}
    yamlio.dump(prof, f)


def turn_off(vault: Path) -> None:
    f = vault / "profile.yaml"
    prof = (yamlio.load(f) if f.is_file() else None) or {}
    if prof.pop("verify", None) is not None:
        yamlio.dump(prof, f)


def github_from_profile(vault: Path) -> str:
    f = vault / "profile.yaml"
    prof = (yamlio.load(f) if f.is_file() else None) or {}
    for link in (prof.get("person") or {}).get("links") or []:
        m = re.match(r"https://github\.com/([A-Za-z0-9-]+)/?$", str(link.get("url") or ""))
        if m:
            return m.group(1)
    return ""
