# ADR-022: A self-explaining app: plain words, folder browsing and one feature list

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

Real users found cvprism hard to understand. The setup page asked about "hub", "spoke", "vault" and "sync transports
(`git:<url>`)". Every folder was a box for typing a path. The app had no guide, and after setup it sent people to a
terminal. Nobody could see how several computers work together. The owner also wants the design to leave room for
paid extras later, without making the open-source core more complex.

## Decision

1. **Plain words everywhere the user looks.** "Main computer" (indigo), "extra computer" (teal) and "shared meeting
   folder" (amber), with the same colours in the top-bar badge, the setup choices, the network picture and the My
   computers page. "Achievements" replaces "evidence cards". Internal names (`hub`, `spoke`, `vault_path`, adapters)
   stay, so files and the CLI are unchanged.
2. **A guide built into every page** (`cvprism/app/guide.py`):
   - a "?" pop-up on every step and field, using the browser's native `popover`, so it needs no script;
   - a "What is this page for?" box at the top of each page;
   - a Getting-started checklist on Home, worked out from real data. While it is open, Home shows only the
     checklist, one clear path;
   - a Help page with the network picture and an FAQ that explains the ideas behind cvprism.
3. **Browse for every folder** (`cvprism/app/folders.py`). `/static/app.js`, the only script, asks the server to
   open the system "Choose folder" window. The window runs Tk in a separate Python process with a timeout. If Tk or
   a display is missing, an in-page folder browser is used instead. It shows folder names only, never files, and
   returns only to the app's own pages. Browse is used by setup (data folder, meeting folder, project folders), the
   new Import-a-folder form, Folders to watch, My computers and Google Drive.
4. **My computers page:** this computer's role, its shared meeting folders, which extra computers the main computer
   has heard from, Sync now, and adding a meeting folder in plain choices (Google Drive folder, private GitHub
   repository, USB stick, Syncthing folder).
5. **The career memory comes first.** The product is the continuous career memory. CVs, cover letters and
   AI answers are made from it. The Career memory page (second in the menu) shows its size, growth and freshness,
   whether automatic updates run and when it last synced. Every warning comes with a fix. It also offers the
   career context for any AI (copy or download, three sizes). Home leads with the memory's health, and the
   checklist starts with filling the memory and turning on automatic updates. `sync()` records each run in
   `state/last_sync.json`. The background helper counts as running when it holds `agent.lock`.
6. **One feature list** (`cvprism/app/features.py`). Every page is declared once with its menu title, route, menu
   group and `plan`. The menu reads it, and `allowed(feature, cfg)` is the single access check. Today every feature
   is in the `free` plan. A future paid extra gets another plan name, and `active_plans()` is the only place a licence
   check would go.

## Alternatives considered

- **No script at all**, so Browse posts the form and reloads with the path filled in. Rejected: each pick reloads
  the page and feels clunky. The only script added is same-origin, and the CSP still forbids inline scripts.
- **The browser's own file input** for folders. Rejected: browsers don't reveal real folder paths, and cvprism needs
  the path.
- **A guided step-by-step tour.** Rejected: slower for returning users. The checklist plus "?" pop-ups gives the
  same help without trapping anyone in a tour.
- **Licensing code now.** Rejected (YAGNI): one `plan` field and one `allowed()` check are enough to add paid extras
  later without touching pages.

## Consequences

- CSP adds `script-src 'self'; connect-src 'self'`. `/pick` needs the session cookie and the CSRF token.
  `/folders` needs the cookie and validates the return page against a fixed list.
- On Linux without Tk, Browse falls back to the in-page browser.
- Changes to watched folders are picked up when the background helper next starts. The page says so.
- Adding a page means adding one `Feature` line plus its handler.
