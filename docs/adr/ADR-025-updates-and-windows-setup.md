# ADR-025: Updates from inside the app, and a plain Windows installer

- **Status:** Accepted
- **Date:** 2026-12-10
- **Spec:** [2026-12-10 Updates and Windows setup](../superpowers/specs/2026-12-10-app-updates-and-windows-setup-design.md)

## Context

People who installed cvprism once had no way to get a newer version except reinstalling. `start.bat`
reinstalled cvprism from its own folder on every launch, which would undo any update. It was also written for
developers: no choice of install folder and no shortcuts.

## Decision

- **Check:** about once a day the app asks PyPI for cvprism's public version list (one HTTPS request, generic
  `cvprism/<version>` user agent, nothing about the person). A newer final release shows a bar on every page.
  The check can be turned off (`updates.check: false`, or the tick box on **More → Updates**).
- **Install, per kind of installation:**
  - *pip environments* (pip, `setup.bat`, `start.bat`): on Windows a small helper script, run with plain
    `python -I` and importing nothing from cvprism, waits until cvprism has closed (Windows keeps a running
    `cvprism.exe` locked), runs `pip install --upgrade cvprism==X`, and reopens the app. If pip fails it
    reinstalls the old version, so cvprism always keeps working, and records what happened for the Updates page.
    Elsewhere pip runs directly.
  - *Windows zip* (embedded Python, no pip): the wheel is downloaded, its SHA-256 checked against PyPI's, its
    required libraries checked against `lib\`, and `lib\cvprism` swapped in place. If new libraries are
    needed, it says to download the new zip.
  - *Developer copies* (editable installs): no button; `git pull`.
- **The background helper** restarts itself when the cvprism code on disk changes.
- **`setup.bat`** in the repository and in the Windows zip asks where to install (default
  `%LOCALAPPDATA%\Programs\cvprism`, or a folder chosen in a folder window), adds Desktop and Start menu
  shortcuts, and remembers the folder (`install-folder.txt` in the data folder) for `start.bat`.
- **`start.bat`** installs only when cvprism is missing or its folder is newer (`tools/needs_install.py`).

## Alternatives considered

- *Renaming the running `cvprism.exe` aside before pip:* tried and measured. The launcher keeps its own file
  open, so the rename fails, and pip then failed halfway and left no cvprism at all. Rejected for the helper.
- *Updating through the GitHub release zip for every install:* a 30 MB download for a 1 MB change, and it
  doesn't work for pip installs. The wheel is enough unless the libraries change.
- *An MSI/EXE installer:* needs code signing to avoid SmartScreen warnings; batch files are readable and
  need nothing.

## Consequences

- Updating is one click and keeps all data; people never need to uninstall.
- Each app start may make one request to pypi.org per day. It is documented and can be turned off.
- Copies of the old `start.bat` already on people's computers still reinstall from their folder; the new
  `start.bat` and `setup.bat` fix this from the next download on.
