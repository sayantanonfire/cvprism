# Friendly app: plain words, folder browsing, built-in guide (design)

Date: 2026-12-08 · Status: approved by the owner · Branch: `friendly-app`

## Problem

Real users find cvprism hard to understand:

1. Jargon on the first screens: hub, spoke, vault, evidence cards, sync transports, `git:<url>`, ctx.
2. Every folder is a text box where you type a path. There is no Browse button, a folder of old CVs can't be
   imported from the app, and watched project folders can't be changed after setup.
3. No guide inside the app. After setup, the wizard sends people to a terminal.

## Decisions (owner)

- Folder picking: **both** the system "Choose folder" window and an in-page folder browser as a fallback.
- Guide: **a Getting-started checklist + a "What is this page for?" box on each page + a Help page**.
- A **"?" pop-up on every step and every field** that explains it in everyday words.
- An **FAQ** on the Help page that explains the philosophy of cvprism.
- Implementation option A: a small same-origin script (`/static/app.js`) makes Browse fill the box without a
  reload. Without scripts, Browse still works through the in-page browser.

## Design

### 1. Plain words

| Before | After |
|---|---|
| Hub / Spoke | "My main computer" / "An extra computer" |
| Vault folder | "Where to keep your career data" |
| Evidence cards | "Achievements" |
| Sync transports | Hidden under "Using more than one computer?" with plain choices |
| Project short name (ctx) | Made from the project name automatically when left empty |

Internal names (`hub`, `spoke`, `vault_path`) do not change: files and the CLI stay compatible.
The setup wizard's last page has an **Open cvprism** button instead of terminal commands.

### 2. Folder picking (`cvprism/app/folders.py`)

- `pick_native(title, start)`: runs a Tk `askdirectory` dialog in a **separate Python process** (Tk is unsafe off
  the main thread), with a timeout. Returns the chosen path, `""` when cancelled, or raises `PickerUnavailable`
  (no Tk, no display, timeout).
- `shortcuts()`: Home, Desktop, Documents, Downloads, detected Google Drive folders, and drive letters on Windows
  (or `/` elsewhere). Only folders that exist.
- `listing(path)`: the sub-folders of a folder (names only, hidden ones skipped, capped at 400), plus its parent.
  Files are never listed.
- `/static/app.js`: a "Browse…" button next to each folder box calls `POST /pick` (CSRF-protected). On a path it
  fills the box; on `fallback` it opens the in-page browser.
- In-page browser `GET /folders?field=…&back=…&path=…`: click through folders; "Use this folder" returns to the
  page it came from with the box filled in. `back` must be one of the app's own pages (no open redirect).
- Browse is added to: the Google Drive folder, **Import a whole folder of old CVs** (new), the **Folders to watch**
  page (new, add/remove), and the setup wizard (data folder, watched folders).
- Watched-folder changes are picked up the next time the background helper starts. The page says so.

### 3. Built-in guide (`cvprism/app/guide.py`)

- `TIPS`: one or two everyday sentences per step and field. `tip(key)` renders a small "?" button that opens a
  native HTML `popover` (no script needed).
- `about(key)`: the "What is this page for?" box at the top of each page.
- `checklist(state)`: Home shows *Getting started*, worked out from real data:
  1. Bring in your experience (an old CV, LinkedIn, or one achievement) — done when there is any achievement.
  2. Add your profile links — done when the profile has links.
  3. Say which projects are public — done when no project is left on the default.
  4. Build your first CV — done when a build exists.
  5. Optional: keep a copy in Google Drive — done when a cloud folder is set.
  Each open step has a "Do this now →" button. When all required steps are done, the list folds away.
- `FAQ`: the Help page (`/help`, linked in the top bar). It covers the philosophy (why every line needs proof, why
  numbers are never invented, why private work still counts, what the AI may and may not do, where data lives),
  plus practical questions (two computers, where CVs are saved, what the proof badges mean).
- Error messages say what to do next.

### 4. Navigation

Home · Add · Import · Projects · My achievements · Build a CV · More (Google Drive, Activity, Folders to watch)
· Help. "More" is a `<details>` menu, so it works without scripts.

## Security

Unchanged guarantees: 127.0.0.1 only, one-time key → HttpOnly cookie, CSRF on every POST, Host check, everything
escaped. The CSP gains `script-src 'self'` only (no inline script). `/pick` and `/folders` need the cookie; `/pick`
needs the CSRF token. The folder browser lists folder names only, never file names or contents.

## Testing

Unit tests for `folders.listing`/`shortcuts`, `pick_native` fallback (Tk missing → `PickerUnavailable`),
`guide.checklist` states, the app's new routes (`/help`, `/folders`, `/pick`, `/watch`, folder import, the "?"
pop-ups on every page, `back` validation, CSRF on `/pick`), and the wizard's plain words and Browse. Then a
manual check in Chrome on localhost.
