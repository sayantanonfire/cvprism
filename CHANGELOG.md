# Changelog

## 1.12.0 (2026-12-10)

### Google Drive by signing in ([ADR-026](docs/adr/ADR-026-google-drive-sign-in.md))
- **Sign in with Google** on **More → Google Drive**: your CVs and career context for AI go to a **CV Prism** folder in your Google Drive, from any computer, with no Google Drive app installed.
- cvprism asks only to manage the files it creates: it can't see or change anything else in your Drive and never sees your password. Your sign-in stays on your computer.
- Only changed files are uploaded, after every build and sync (or press **Upload now**). **Sign out** removes cvprism's access; the folder stays in your Drive.
- `cvprism google signin` · `upload` · `status` · `signout` in a terminal.
- A [privacy policy](docs/privacy.md) and a [setup guide](docs/guide/google-sign-in-setup.md) for the Google sign-in ID.

### A calmer, clearer app
- **Sidebar with icons**, grouped as *Your memory*, *Make* and *Share & settings*, with Help at the bottom; on small windows it folds into a **☰ Menu** button (works without scripts).
- Larger, darker text, a wider page, and cards that line up; clearer fields, buttons and focus outlines for keyboard users.
- **Getting started** shows a progress bar and highlights the one next step.
- Empty pages (no achievements yet) show a picture, one sentence and one clear button.
- Career memory says each thing once instead of repeating the same warning.

## 1.11.0 (2026-12-10)

### Updates from inside the app ([ADR-025](docs/adr/ADR-025-updates-and-windows-setup.md))
- **cvprism tells you when a new version is out**, with a bar at the top of the app. It checks about once a day and asks PyPI only for the version number: nothing about you is sent. Turn it off on the new **More → Updates** page.
- **Update now** installs the new version and reopens cvprism by itself. No need to uninstall: your career memory, CVs and settings are kept. Works for pip installs, `setup.bat`/`start.bat` installs and the Windows zip. If an update fails, cvprism keeps the version you had.
- **`cvprism update`** does the same from a terminal (`--check` to only look).
- The background helper restarts itself on the new version.

### Easier install on Windows
- **`setup.bat`**: double-click it in the Windows zip or the source folder. It asks **where to install** (press Y for the suggested folder, C to choose another), adds a **cvprism** icon to your Desktop and Start menu, and opens cvprism.
- **HOW TO INSTALL (Windows).txt** at the top of the download, a new READ ME FIRST in the Windows zip, and a Windows section in the README.
- `start.bat` no longer reinstalls cvprism from its folder on every start, which would have undone an update, and it opens the copy `setup.bat` installed.

### Fixed
- The message shown for a pasted Google Drive link (1.10.1) made Python print a warning. A new test checks every file for this.

## 1.10.1 (2026-12-10)

### Fix a wrong shared folder
- **Remove a shared meeting folder** on **More → My computers**: picked the wrong Google Drive folder? Add the right one, then press **Remove** on the wrong one. Nothing inside the folder is deleted.
- **A folder that can't be reached no longer stops sync.** If Google Drive isn't running, the drive letter is gone or the folder was moved, the other folders, including your main computer's own, still sync, and the app says which folder was unavailable.
- cvprism no longer creates a whole folder tree in the wrong place: it makes only its own folder, inside one that already exists.
- **Sync now** is always on the main computer, even with only its own folder.
- **Stop using this folder** on the Google Drive page turns off the copy to a wrong cloud folder.
- **Pasting a drive.google.com link** now explains what to do instead: cvprism uses the folder that Google Drive for desktop keeps on your computer, so pick that folder (for a folder shared with you, first choose "Add shortcut to Drive").

## 1.10.0 (2026-12-09)

### A web portfolio of all your work ([ADR-024](docs/adr/ADR-024-web-portfolio.md))
- **`cvprism portfolio`** and a new **More → Web portfolio** page in the app make one web page of all your work, grouped by project, with the proof behind every line, filter chips by area, your skills, publications, commit calendar and your latest CVs to download. No AI, so it always matches your CV.
- **One tick puts it online** at `https://YOUR-NAME.github.io/`, the same free site as your verify page, which stays at `/cv`. cvprism only ever replaces files it put there itself.
- **Private stays private:** confidential projects under their public name, no links to private code, no phone number or street address, and your email only if you ask for it.

## 1.9.0 (2026-12-09)

### Cover letters you can trust ([ADR-023](docs/adr/ADR-023-cover-letters.md))
- **Cover letters from your achievements** ([ADR-023](docs/adr/ADR-023-cover-letters.md)). `cvprism letter --role <id>` or `--jd <posting>`, with `--company` and `--to`, and a new **Cover letter** page in the app. Every sentence about your work cites the achievements behind it and passes the same honesty checks as CV lines; a sentence that names a skill you have no evidence for is dropped, and the job's gaps go to `gaps.md` instead. Word, text and Markdown files, plus `evidence.md` and `rejected.md`. Works without an AI too (`--no-llm`), from your achievements' own words, and points to your verify page when you have one.

### Scan-to-verify QR code, set up in the app
- **Scan-to-verify QR code, set up in the app.** A new page, **More → Verify page & QR code**, sets up your verify page in three plain steps: have a GitHub account, create your free `YOUR-NAME.github.io` site (one link opens GitHub with the name filled in), type your user name. It checks the site exists, shows the QR code to test with your phone, and can turn it off again. No YAML, no command line.
- **Build a CV** gets a *Publish a verify page* box once it's set up. A failed upload no longer costs you the CV: it's built anyway, and the app says in plain words what to fix (sign in, create the site, check the internet).

## 1.8.0 (2026-12-08)

### An app that explains itself ([ADR-022](docs/adr/ADR-022-friendly-app.md))
- **Your career memory comes first.** A new **Career memory** page, second in the menu, shows how big and how fresh your memory is (achievements, skills, growth in the last 30 days, last added) and whether it is kept in sync (last sync, automatic updates on or off). Each warning comes with a fix: "Turn on automatic updates" starts the background helper now and at every login. **Use it with any AI** shows your up-to-date career context in three sizes, with **Copy for any AI** and **Download as a file**, ready for Claude, ChatGPT, Gemini or a local model. Home opens with the memory's health, and the Getting-started checklist starts with "Start your career memory" and "Turn on automatic updates". Help opens with the idea in one minute, and the FAQ starts with "What is my career memory?".
- Every sync now records when it ran, so the app can say "last synced 2 days ago" and warn when a connected computer has gone quiet.
- **Plain words:** "main computer" and "extra computer" instead of hub and spoke, "achievements" instead of evidence cards, and no file formats or internal names on screen. Colours tell them apart everywhere: main computer indigo, extra computers teal, shared meeting folder amber.
- **A "?" on every step and field** opens a short explanation in everyday words. Every page starts with "What is this page for?".
- **Getting started checklist** on Home ticks itself as you go: bring in your experience, add your links, say which projects are public, build your first CV, optionally keep a copy in Google Drive.
- **Help page** with a picture of how your computers work together, and an FAQ on the ideas behind cvprism: proof for every line, no invented numbers, private work keeps its skills, what the AI sees, where your data lives.
- **Browse… for every folder:** the system "Choose folder" window opens and fills the box. When it can't open (some Linux setups), an in-page folder browser is used instead.
- **New pages:** My computers (how this computer is connected, which computers the main one has heard from, Sync now, add a shared meeting folder in plain choices) and Folders to watch (add or remove project folders after setup).
- **Import a whole folder of old CVs** from the app.
- **Setup in plain words:** choose "My main computer" or "An extra computer", Browse for folders, pick a shared meeting folder from a list. The last page no longer sends you to a terminal.
- **Clearer guidance:** a new user's Home shows only the checklist. Build a CV explains that it needs achievements first. Error messages say what to do next.
- For maintainers: every page is declared once in `cvprism/app/features.py`, with one `allowed()` check, so paid extras can be added later without touching pages.

## 1.7.0 (2026-11-29)

### Your old CVs and links, without paying twice
- `cvprism import-cv <folder>` imports every old CV in a folder, oldest first. Files already imported are skipped and lines already seen in an earlier CV are removed **before** anything reaches the AI, so re-running costs no tokens. Lines under a dated job header (e.g. "Jul 2019 - Feb 2024") get that start date as the work date, so old work lands in the right place on the timeline.
- `cvprism profile link linkedin|scholar|github|orcid|website <url>`, and a links form in the app. LinkedIn, Google Scholar, GitHub and ORCID now appear in the PDF header (previously only the first link did).
- `cvprism import-bibtex <file>` adds publications from a Google Scholar (or any) BibTeX export, skipping ones you already have.
- Skills list: skills used in the last 12 months, and skills asked for by job postings you saved, come first.

## 1.6.0 (2026-11-29)

### Your CVs everywhere, named in plain words ([ADR-021](docs/adr/ADR-021-cloud-folder-and-activity.md))
- **CV Prism folder in Google Drive:** `cvprism cloud set` finds Google Drive for desktop (OneDrive, Dropbox or any synced folder also work). The hub keeps a small folder up to date with your CVs, career context for any AI (with ready-made requests), skill growth and proof. Only changed files are uploaded.
- **My CVs:** every build refreshes `My CVs/Academic CV/Asha Verma - Academic CV.pdf`, `Industry CV - …`, `Job application - …` and `Complete CV (everything)`. Reports get plain names: "Proof for every line", "ATS check", "Skills the job asks for".
- **Commit calendar across accounts:** `cvprism activity setup --github personal --github office --email …` combines several GitHub accounts and commits recorded on all your computers (office GitLab included) into one calendar. It shows total, active days, longest streak and busiest day, and appears in every build, the Drive folder and the verify page. Each commit counts once.
- **New starter role `complete`:** everything you have evidence for, as a master CV.
- **Illustrated step-by-step guide** for non-developers. The README and docs now start from `pip install cvprism`.
- Fix: two builds in the same second no longer share a folder.
- **Honest wording:** cvprism is described as a continuous career memory. The README, docs, verify page and Evidence page now say plainly what a recruiter can rely on (public links can be checked by anyone; captured lines are recorded on the candidate's own computer; a signature proves the file is unchanged, not the claims). The "Captured" proof level is now labelled "Captured on own computer".

## 1.5.0 (2026-11-29)

### Your evidence ledger, with any AI ([ADR-020](docs/adr/ADR-020-context-ledger.md))
- `cvprism context`: compact, chronological career context fitted to a token budget, focused by role or job posting, as Markdown or JSON. Paste it into any AI.
- `cvprism mcp`: an MCP server so Claude Code, Codex CLI, Gemini CLI and other assistants can search evidence, read the timeline and build CVs.
- `cvprism ai use`: Claude CLI, any OpenAI-compatible API (OpenAI, Gemini, Ollama, LM Studio, OpenRouter) or any command-line AI. Keys are read from environment variables only.
- **Growth over time:** cards record when the work happened (`--when`), the registry keeps depth milestones per skill, and `cvprism timeline` shows them.
- **Nothing lost across computers:** monthly usage of each skill now syncs to the hub (`usage.json`).
- **About 26% fewer tokens per card** when drafting, with proof and project included.
- `cvprism export`: full JSON backup and JSON Resume.
- Fixes: work done in a job stays under that job even if an AI files it under projects; CLI output no longer fails on non-UTF-8 Windows pipes.

## 1.4.0 (2026-11-28)

- **Windows without installing Python:** every release now includes `cvprism-windows.zip`, with the official embeddable Python and everything cvprism needs. Unzip it and double-click **Open cvprism**. CI builds and runs it like a user would before it's published ([ADR-019](docs/adr/ADR-019-windows-bundle.md)).
- **Scan-to-verify QR code in the PDF:** when a verify page is configured, a small QR code in the CV header links to it, next to a "Verify this CV" link.

## 1.3.0 (2026-11-28)

### The cvprism app: no terminal needed ([ADR-018](docs/adr/ADR-018-local-app.md))
- `cvprism app` opens a local app in your browser: add evidence in plain language, upload a LinkedIn export or old CV, set project visibility, see your evidence and its proof level, and build CVs for a role or a pasted job posting, with downloads and the ATS, gap and quality reports on one page.
- Double-clicking `start.bat` / running `start.sh` with no arguments now sets up in the browser and opens the app.
- Runs on 127.0.0.1 only, behind a one-time key, CSRF tokens, a Host check and a strict content-security policy; no JavaScript.

## 1.2.0 (2026-11-28)

### Recruiter-ready output ([ADR-016](docs/adr/ADR-016-recruiter-ready.md))
- **No repetition:** repeated opening verbs are varied with vetted synonyms, and near-duplicate lines are merged (the stronger proof wins).
- **No filler:** weak openers, buzzwords and over-long lines are reported in `quality.md`. The Claude drafting prompt now asks for challenge → action → result lines with specific verbs.
- **ATS read-back:** every build re-reads its own PDF/Word file like an ATS (contacts first, standard headings, every line readable, links visible as text, size) and writes `ats.md`. Job-posting builds add a keyword-match score with opportunities vs. gaps.

### Signed builds and an open standard ([ADR-017](docs/adr/ADR-017-signed-builds-open-spec.md))
- `cvprism build --sign` signs the manifest with your existing SSH key; `cvprism verify --github <user>` checks it against GitHub's published keys.
- The evidence-linked CV format is published as an open specification with a JSON Schema: `docs/spec/evidence-linked-cv-v1.md`.

## 1.1.0 (2026-11-28)

### Verifiable CVs
- Lines with public proof end with a short **blue link** to the work itself (commit, PR, project, DOI, PyPI, video). The visible text is the URL, so the CV stays ATS-safe.
- **Private work keeps its skills:** lines from private repositories show *(private repository)*; local work shows no label. Nothing is hidden or downgraded.
- Every line gets a computed **proof level** (public proof, third-party confirmed, captured, self-reported), listed on a final **Evidence** page in PDF, Word and Markdown.
- `cvprism project set/map/list`: mark projects public, private or local once; tag folders on each computer.
- `cvprism log --link` and `cvprism link <card> <url>` for proof outside git.
- `cvprism build --check-links` drops dead links; `--publish` pushes a verify page (evidence table, QR code, file fingerprint) to your own GitHub Pages; `cvprism verify` checks a CV file against it.
- Design: [ADR-015](docs/adr/ADR-015-verifiable-cv.md).

## 1.0.0 (2026-11-27)

First public release.

### Capture
- `cvprism log` with Claude-normalised, market-facing wording, or `--raw` offline. Metrics you did not state are never kept.
- Automatic capture from Claude Code sessions (SessionEnd hook), git commits (chaining global hook dispatcher) and opted-in project folders (dependency and tool names only).
- Code-only reducers and a redactor (secret scanners, deny-terms, path/URL/email scrubbing, plugins) before anything reaches an LLM.
- Novelty filter: a new card only for a new skill, a higher depth, a new measurable result, or non-code work.
- `cvprism import-linkedin`, `import-cv`, `import-orcid` to bootstrap from what you already have.

### Sync
- Hub-and-spoke, append-only per-device inboxes, content-hash card IDs: conflict-free over every transport.
- Adapters: private git repo, synced folders (Google Drive, OneDrive, Dropbox), USB drop-box, Syncthing, local folder. Several at once; offline outbox.
- Hub merge with quarantine, `suppress`, `purge`, epochs and `hub promote`; registry flows back to spokes.

### Compile
- `cvprism build --role <role>` and `--jd <file|url>` to PDF (RenderCV/Typst, fitted to the page limit), DOCX and Markdown.
- A deterministic honesty gate: every bullet cites cards, and every number must trace to evidence. `evidence.md`, `rejected.md`, `gaps.md`.
- Five starter roles with `extends` inheritance; market-phrase intel from postings you save.

### Usability
- `start.sh` / `start.bat` from a clone or USB stick; terminal or browser (`cvprism init --web`) setup.
- `cvprism install` / `uninstall` (fully reversible), background agent at login on Windows, macOS and Linux.
- `cvprism demo` builds sample CVs offline in seconds.
