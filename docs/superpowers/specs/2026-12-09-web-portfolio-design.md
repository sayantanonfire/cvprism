# Web portfolio export: design

- **Date:** 2026-12-09
- **Status:** Approved by the owner (2026-12-09)
- **Roadmap item:** "a web portfolio export" (ROADMAP, Post-v1)

## Goal

One public web page that shows *all* of a person's work, grouped by project, with the same proof behind every line
as the CV and the verify page. Built from the evidence cards with no AI cost, so it is deterministic and always
consistent with the CV.

## Decisions taken with the owner

1. **Always a folder, optionally published.** `cvprism portfolio` writes a self-contained folder that works
   offline and on any static host. With publishing on, the same folder is pushed to the **root** of the user's
   existing GitHub Pages site (the one set up for the verify page, `verify.repo`). The verify page stays at `/cv`.
2. **One portfolio of everything, grouped by project**, with filter chips by area. Not one page per role, not a
   flat timeline.
3. **Privacy defaults:** the page shows only what a CV would show.
   - Confidential projects appear under their `display` name.
   - Private work keeps its skills and achievements and shows *(private repository)* instead of a link; local work
     shows no label.
   - Profile links (LinkedIn, Scholar, GitHub, ORCID) are shown. **Email is off** unless turned on. **Phone and
     street address are never published.** Location is shown as the city only.
   - No raw cards and no `manifest.json` are published; only the lines chosen for the page.

## Approach

Python generates one static `index.html` with inline CSS and a few lines of plain JavaScript (filter chips). No
new dependency, no Node, no template engine. Styling matches the verify page; the shared CSS moves into one module
used by both.

Rejected: Jinja templates with user themes (theming nobody asked for yet), JSON Resume + npm themes (needs Node and
drops proof levels and links).

## Command and outputs

`cvprism portfolio [--out DIR] [--publish] [--email]`

Default output folder: `vault/build/portfolio/`, replaced on every run:

| File | Contents |
|---|---|
| `index.html` | the page |
| `downloads/<role>.pdf` | the newest built CV PDF of each role that has one, for download |
| `site.js` | the filter chips (a file, so the app's preview can run it under its security policy) |
| `activity.svg` | the commit calendar, if one exists |

Profile additions (optional, schema updated): `portfolio: {intro: <text>, email: <bool>}`. `--email` overrides
`portfolio.email` for one run.

`--publish` pushes the folder to the root of `verify.repo`. It never writes inside the verify page's sub-folder
(`verify.path`, default `cv`) and never deletes files it did not write: it removes only files listed in its own
previous `.cvprism-portfolio` list, then writes the new files and the new list. If publishing is not set up, it
says so in plain words and still builds the folder. If the push fails the folder is kept and the reason is shown
(the same `publish_errors="log"` behaviour as CV builds).

Added while planning: publishing refuses to replace an `index.html` at the site root that cvprism didn't make;
`--out` refuses a non-empty folder that cvprism didn't make; one-off job-advert builds (`jd`, `jd-*`) are not offered
for download (`downloads/`, not `cv/`, because `cv/` is the verify page's default folder).

## Page content (top to bottom)

1. **Header:** name, current position title, city, profile links, email when allowed.
2. **Intro:** `portfolio.intro` if set, else the deterministic summary line (`deterministic_bullets` summary).
3. **Filter chips:** "All" plus one chip per area found in the cards' `dom` values that appears on at least one
   project card, with display names (e.g. "Applied AI", "Hydrodynamics", "Geospatial"). Clicking a chip hides the
   project cards outside that area. Without JavaScript every card shows and the chips are hidden.
4. **Experience cards:** one per position (org, title, dates) with its strongest achievements, newest first.
5. **Project cards:** one per project, newest work first: display name, date span, skill tags, up to 5 strongest
   achievements in the cards' own words. Each achievement shows its proof: links from `bullet_proof`,
   *(private repository)*, or nothing for local work. Cards with `d < 2` are left out, as in JSON Resume export.
6. **Skills:** the top 24 by depth then use, each with level and "used N months" from the registry.
7. **Publications:** from the BibTeX file, DOIs as links.
8. **Activity:** the commit calendar, when present.
9. **Footer:** "Download CV" links (one per role PDF), "Verify my CV" (only when the verify page is set up),
   build date, and one line: every line on this page is backed by recorded evidence, with a link to cvprism.

Empty memory: the page still builds and says, in plain words, how to start the career memory.

## Code layout

- `cvprism/compile/site_style.py`: shared CSS and the spectrum bar (moved out of `verify.py`).
- `cvprism/compile/portfolio.py`:
  - `collect(cfg, email: bool | None = None) -> dict`: pure data for the page (person, intro, areas, experience,
    projects, skills, publications, links to CVs). All privacy rules are applied here.
  - `render(data) -> str`: the HTML; every value escaped.
  - `write(cfg, out, email=None) -> Path`: folder with `index.html`, `cv/`, `activity.svg`.
  - `publish(out, verify_cfg, work_dir) -> str`: push to the Pages repo root; returns the site URL
    (`https://<user>.github.io/`).
- `cvprism/compile/verify.py`: the clone/pull/commit/push steps become a shared helper used by both publishers.
- `cvprism/cli.py`: `portfolio` command.
- `cvprism/app/`: a **Portfolio** page declared in `features.py` (plan `free`) with *Build*, *Open folder*,
  *Publish*, a link to the live page, and "?" help for each field in `guide.py`.

## Errors

| Situation | Behaviour |
|---|---|
| No cards | Page builds with a "start your career memory" message |
| No built CV | No download links; footer says how to build one |
| `--publish` without verify setup | Folder built; plain message: set up the verify page first (More → Verify page & QR code) |
| Push fails | Folder kept; reason shown in plain words |

## Testing

- `collect` on the demo vault: grouping, ordering, chips, `d < 2` left out, display names for confidential
  projects, *(private repository)* for private work.
- Privacy test: no phone, no street address, no email unless allowed, no private repository URL anywhere in the
  HTML.
- `render`: escaping, chips markup, page readable without JavaScript.
- `publish` into a local bare git repo: files land at the root, an existing `/cv` verify page survives, a second
  run removes only the portfolio's own stale files.
- One CLI test, one app-page test.
- Manual: open the page in Chrome from the folder and in the running app.

## Out of scope

Themes, custom domains, per-role portfolios, analytics, a contact form.
