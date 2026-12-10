# Updates from inside the app, and a plain Windows installer

Date: 2026-12-10 · Status: approved by the owner ("go ahead with the update button design, build it correctly")

## Problem

- People installed cvprism once and have no idea how to get a newer version without reinstalling.
- `start.bat` reinstalls cvprism from its own folder on every launch, so after any update it quietly puts the
  old version back.
- `start.bat` is written for developers; the install folder can't be chosen and there are no shortcuts.

## Updates (`cvprism/update.py`)

- **Check:** one HTTPS request to `https://pypi.org/pypi/cvprism/json`, asking only for cvprism's public version
  list. No career data, no identifiers beyond a generic `cvprism/<version>` user agent. At most once a day,
  in the background when the app opens; the result is cached in `state/update.json`.
  `updates.check: false` in the device config (or the tick box on the page) turns it off.
- **Notice:** when a newer final version is cached, every app page shows a bar:
  "cvprism X is available (you have Y). Update now". Pre-releases are ignored.
- **Page: More → Updates** shows the version, when it last checked, how cvprism was installed,
  **Check now**, **Update now** and the daily-check tick box. Link to the release notes.
- **Install, by kind of installation**
  - *pip / start.bat / setup.bat* (an environment with pip): `python -m pip install --upgrade cvprism==X`.
  - *Windows zip* (embedded Python in `python\`, libraries in `lib\`, no pip): download the wheel from PyPI,
    check its SHA-256 against PyPI's, check its required libraries are already present (if not, say "download
    the new zip"), then swap `lib\cvprism` and its `dist-info` in place, keeping the old copy until the swap succeeds.
  - *developer copy* (editable install): no button; it says to update with `git pull`.
- **Restart:** after a successful install the app opens the new version in a new window and browser tab, then
  stops. The background helper notices that the code on disk changed and restarts itself.
- **CLI:** `cvprism update` (check and install) and `cvprism update --check`.
- Your career data and settings are never touched: they live outside the installation.

## Windows installer

- **`setup.bat`** (repository root, so it is in the source zip and git clones): plain-words steps.
  Finds Python (or says how to get it), asks where to install (Enter = `%LOCALAPPDATA%\Programs\cvprism`,
  or C = choose a folder in a folder window), installs there, adds **cvprism** shortcuts to the Desktop and
  Start menu, remembers the folder for `start.bat`, then opens setup / the app.
  Switches for scripted use: `/folder <path>`, `/noshortcuts`, `/noopen`.
- **The Windows zip** gets the same `setup.bat`: it copies the ready-made folder to the chosen place and adds
  the shortcuts. `Open cvprism.bat` still runs straight from the unzipped folder.
- **`start.bat`** installs from its folder only when cvprism is missing or its folder holds a newer version,
  and uses the folder `setup.bat` remembered.
- **"HOW TO INSTALL (Windows).txt"** at the top of the source zip, an updated "READ ME FIRST.txt" in the
  Windows zip, and a matching section in README.md.

## Testing

- Unit: version comparison, daily caching and the off switch (network stubbed), kind detection, the zip
  update on a fake bundle folder with a locally built wheel (hash checked, missing-library refusal, old copy kept
  on failure), app page/notice/POST, CLI.
- Real: install 1.10.1 with `setup.bat` into a scratch folder, update it in place to the new version from a
  local wheel, and check that `start.bat` no longer downgrades.
