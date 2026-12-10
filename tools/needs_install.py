"""Used by setup.bat and start.bat: should cvprism be installed from this folder?

Exit 0 = yes (cvprism is missing, or this folder holds a newer version than the installed one).
Exit 1 = no (the installed version is the same or newer, e.g. after an update from inside the app).
Run it with the target environment's python and the source folder:  python -I needs_install.py <folder>
"""
import re
import sys
from importlib import metadata
from pathlib import Path


def parse(v):
    try:
        return tuple(int(x) for x in v.strip().split("."))
    except ValueError:
        return None


def main(folder):
    text = (Path(folder) / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    here = parse(m.group(1)) if m else None
    try:
        have = parse(metadata.version("cvprism"))
    except metadata.PackageNotFoundError:
        return 0
    if here is None or have is None:
        return 0
    return 0 if here > have else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
