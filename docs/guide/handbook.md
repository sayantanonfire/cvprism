# Handbook: install and use cvprism, in full detail

This handbook covers everything, from installing to building CVs and using your career memory with any AI. Follow the parts in order the first time; later, jump to the part you need. For a shorter, picture-led version, see [Step by step](step-by-step.md).

**Words used here**

| Word | Meaning |
| --- | --- |
| **Career memory** | Your dated, deduplicated record of what you did, learned and achieved. It's plain files you own. |
| **Evidence card** | One entry in that memory: one sentence, the skills it shows, how deep you went (L1–L5), when it happened, and a proof link if the work is public. |
| **Vault** | The private folder holding your career memory, on your main computer. |
| **Main computer (hub)** | The one computer that keeps the full memory and builds CVs. |
| **Other computers (spokes)** | Computers that send their new evidence to the main computer. |
| **Sync folder** | A folder all your computers can reach (e.g. in Google Drive) used to pass evidence along. |

!!! tip "Commands in this handbook"
    Commands are written for **Windows PowerShell**. On macOS or Linux, use the Terminal app. The commands are the same, but write paths like `~/cvprism-vault` instead of `"$HOME\cvprism-vault"`, and use `python3` where it says `python`.

---

## Part 1: Install (5 minutes, once per computer)

**1.1 Open a terminal.** On Windows, press the **Windows key**, type `PowerShell` and press Enter. On a Mac, open **Terminal**.

**1.2 Check Python.** cvprism needs Python 3.10 or newer, and 3.12 or newer for PDF CVs.

```powershell
python --version
```

If it isn't found or is too old, install it from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add python.exe to PATH"** on the first screen of the installer.

**1.3 Install cvprism.**

```powershell
python -m pip install cvprism
```

Wait for "Successfully installed cvprism-…".

**1.4 Check it works.**

```powershell
cvprism --version
```

!!! warning "\"cvprism is not recognised\""
    Python's Scripts folder isn't on your PATH. Either use `python -m cvprism` in place of `cvprism` everywhere (for example `python -m cvprism --version`), or reinstall Python with "Add python.exe to PATH" ticked.

**1.5 (Recommended) Try the demo first.** This builds a made-up person's career memory, four CVs and a sample Google Drive folder, offline, in about ten seconds. It changes nothing else on your computer.

```powershell
cvprism demo --out "$HOME\cvprism-demo"
```

Open the `cvprism-demo` folder in your home folder and look at:

- `CV Prism\Start here.txt`
- `CV Prism\Career context for AI\career-context.md`: exactly what an AI receives
- `CV Prism\CVs\…\*.pdf`: the CVs built from that context

Delete the folder when you're done.

!!! note "No terminal at all?"
    On Windows, download **`cvprism-windows.zip`** from the [latest release](https://github.com/sayantanonfire/cvprism/releases/latest), unzip it, and double-click **setup.bat** (it asks where to install and adds Desktop and Start menu icons). Python is included, new versions install from **More → Updates**, and almost everything in this handbook is available as buttons in the browser app.

---

## Part 2: Set up your main computer (10 minutes)

Choose **one main computer**: the one where your full career memory lives and your CVs are built. A computer you keep for years (often a home PC) is a good choice.

**2.1 Decide two folders.**

- **Vault** (private career memory), for example `"$HOME\cvprism-vault"`. Keep it outside any code folder; cvprism refuses to create it inside one.
- **Sync folder**, only if you use more than one computer. With Google Drive for desktop, for example `G:\My Drive\cvprism-sync` (Windows) or `~/Library/CloudStorage/GoogleDrive-…/My Drive/cvprism-sync` (Mac). cvprism creates it. This is a machine-readable channel; the human-readable "CV Prism" folder comes in Part 8.

**2.2 Run setup in your browser.**

```powershell
cvprism init --web
```

The page asks:

1. **Your name**, as it should appear on CVs.
2. **A name for this computer**, e.g. `home-pc`.
3. **Is this your main computer?** Choose **Yes**.
4. **Where to keep the vault**, e.g. your home folder's `cvprism-vault`.
5. **How your computers share evidence**: Google Drive (easiest), a private GitHub repository, OneDrive or Dropbox, a USB stick, or Syncthing.

Prefer one command? For example:

```powershell
cvprism init --name home-pc --role hub --vault "$HOME\cvprism-vault" --adapter "gdrive:G:\My Drive\cvprism-sync" --yes
```

Other sharing options for `--adapter`: `git:<private repo URL>`, `syncthing:<folder>`, `usb`, `local:<folder>`.

**2.3 Check everything.**

```powershell
cvprism doctor
```

Each line says OK, or explains in plain words what to fix.

**2.4 Open the browser app.** Most of what follows can also be done with buttons here.

```powershell
cvprism app
```

---

## Part 3: Bring in your existing history (15–30 minutes, once)

Do as many of these as apply. Each one adds **dated** evidence to your memory.

### 3.1 LinkedIn: jobs, education and skills, with dates

1. On LinkedIn, open **Settings → Data privacy → Get a copy of your data**, choose the basic export, and wait for the e-mail (usually under 30 minutes).
2. Download the zip, then run:

```powershell
cvprism import-linkedin "$HOME\Downloads\Basic_LinkedInDataExport.zip"
```

In the app: **Import → LinkedIn download**.

### 3.2 All your old CVs at once

Collect every old CV you can find (`.docx`, `.pdf`, `.md`, `.txt`) into one folder, for example `Old CVs` in your home folder. Then run:

```powershell
cvprism import-cv "$HOME\Old CVs"
```

- Files are read **oldest first**.
- **Lines repeated across CV versions are read only once**, and files imported before are skipped, so running it again costs nothing.
- Work listed under a heading like "Jul 2019 – Feb 2024" gets **2019-07** as its date, so it lands in the right place on your timeline.
- Add `--no-llm` to use simple keyword matching instead of an AI.

In the app: **Import → One file**, or **Import → A whole folder of old CVs** (click Browse… to pick it; repeats are still skipped).

### 3.3 Publications

From ORCID:

```powershell
cvprism import-orcid 0000-0002-XXXX-XXXX
```

From Google Scholar: open your Scholar profile, tick the select-all box above your papers, choose **Export → BibTeX** and save the file. Then:

```powershell
cvprism import-bibtex "$HOME\Downloads\citations.bib"
```

Papers you already have are skipped.

### 3.4 Your profile links (shown at the top of every CV)

```powershell
cvprism profile link linkedin https://www.linkedin.com/in/YOUR-NAME
cvprism profile link scholar  "https://scholar.google.com/citations?user=YOUR-ID"
cvprism profile link github   https://github.com/YOUR-USERNAME
cvprism profile link orcid    https://orcid.org/0000-0002-XXXX-XXXX
cvprism profile link website  https://your-site.example
cvprism profile links         # check them
```

Remove a link with `cvprism profile link linkedin ""`. In the app, use the **Your profile links** form on the **Import** page.

### 3.5 Anything else you remember

Add one line per achievement, with when it happened (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`):

```powershell
cvprism log "Led a 10-day ADCP field survey of estuarine currents" --when 2020-01
cvprism log "Presented flood modelling results at EGU 2023" --when 2023-04
cvprism log "Supervised two MSc theses on remote sensing" --when 2024
```

In the app: **Add achievement**.

### 3.6 Review what came in

```powershell
cvprism show                 # your evidence cards
cvprism timeline             # year by year
cvprism timeline --skill python
```

Imported lines are marked **self-reported**. That's honest: they came from documents you wrote.

---

## Part 4: Turn on automatic capture (2 minutes)

From now on, new skills are recorded as you work.

**4.1 Preview the changes.** Nothing is touched by this command.

```powershell
cvprism install --dry-run
```

**4.2 Install.**

```powershell
cvprism install
```

| Added | What it does | Leave it out with |
| --- | --- | --- |
| Claude Code hook | When a coding session ends, records new skills from a stripped-down summary (never your code) | `--no-claude` |
| `/cv-log`, `/cv-build` in Claude Code | Note an achievement or build a CV from inside Claude Code | `--no-skills` |
| Git hook | Notes each commit you make | `--no-git` |
| Background agent | Processes captures and syncs every 15 minutes | `--no-service` |

Undo everything at any time:

```powershell
cvprism uninstall
```

**4.3 (Optional) Watch project folders,** so new libraries in your projects are noticed:

```powershell
cvprism init --force --web      # redo setup and add your project folders
```

**4.4 How it avoids noise and cost.**

- A card is written only for a **new skill**, a **deeper level** of a skill, or a **new result**. Using a skill again just adds to a counter.
- Each session or commit is processed once. The same achievement from two computers is stored once.

---

## Part 5: Add your other computers (10 minutes each)

On each other computer (office laptop, lab PC):

1. Install cvprism (Part 1).
2. Make sure it can reach the **same sync folder**. For Google Drive, sign in to Google Drive for desktop with the same account so the same `cvprism-sync` folder appears.
3. Run setup and answer **No** to "main computer":

```powershell
cvprism init --web
```

4. Turn on capture (Part 4).

New evidence now reaches your main computer automatically.

!!! warning "Office computers"
    Check your employer's rules first. Automatic capture sends a short, stripped-down session summary to the AI you choose. To keep everything on the office machine, use a local model (`cvprism ai use ollama --model llama3.1`) or install without the Claude Code hook (`cvprism install --no-claude`). Use public-safe project names, never client names.

---

## Part 6: Everyday use

Mostly: **do nothing**. Work as usual; cvprism records new skills and syncs in the background.

| When | Do this |
| --- | --- |
| You did something outside code (a talk, an award, field work, teaching) | `cvprism log "…" --when YYYY-MM`, `/cv-log` in Claude Code, or **Add achievement** in the app |
| You want to sync now | `cvprism sync` |
| You want to check it's working | `cvprism status`, `cvprism doctor` |
| You want to see your growth | `cvprism timeline`, `cvprism timeline --skill <name>` |
| You want to hide a card | `cvprism suppress <card-id>` |

---

## Part 7: Build CVs (on your main computer)

```powershell
cvprism roles                                   # list the CV types
cvprism build --role complete                   # everything: your master copy
cvprism build --role academic                   # publications and research first
cvprism build --role industry-ds                # industry data science
cvprism build --role applied-ai                 # applied AI / ML engineering
cvprism build --jd "$HOME\Downloads\job.txt"    # tailored to one job posting (a file or a web address)
```

Useful options:

| Option | Effect |
| --- | --- |
| `--format pdf,docx,md` | Choose the files to produce |
| `--no-llm` | Build without any AI (lines taken from your cards as written) |
| `--check-links` | Check that proof links still work |
| `--publish` / `--sign` | Publish a verify page / sign it with your SSH key (see [Verifiable CVs](verifiable-cvs.md)) |

In the app: **Build a CV**. Choose a type or paste a job posting, then click **Build my CV**.

**Where to find your CVs:** the `My CVs` folder inside your vault, with one plainly named folder per CV type:

```text
My CVs/
├── Academic CV/
│   ├── Your Name - Academic CV.pdf      ← send this
│   ├── Your Name - Academic CV.docx     ← or this, if they want Word
│   ├── Proof for every line.md          ← the evidence behind each line
│   └── ATS check.md                     ← how application systems read it
├── Complete CV (everything)/
├── Industry CV - Data Scientist/
├── Job application - <job title>/
│   └── Skills the job asks for.md       ← what you can and can't yet prove
└── Cover letters/
    └── Your Name - Cover letter - <company>.docx
```

Rebuilding replaces the copy in `My CVs`; older versions stay in the vault's `build` folder.

**Link public projects once.** Every CV line from a public project then links to its exact commit:

```powershell
cvprism project list
cvprism project set my-project --public --url https://github.com/YOU/my-project
cvprism project set client-work --private      # skills listed, marked "(private repository)"
```

**Make your own CV type.** Copy a starter role from `cvprism roles` into your vault's `roles` folder and edit it. It's one small text file. See [Building CVs](building-cvs.md).

**Write a cover letter from the same achievements.** Every sentence is checked like a CV line, and skills the job
asks for that you can't prove yet are left out (they're listed in `gaps.md`):

```powershell
cvprism letter --jd "$HOME\Downloads\job.txt" --company "Riverline" --to "Dr Priya Rao"
cvprism letter --role academic --company "University of Example"
```

The newest letter for each company is copied to `My CVs\Cover letters` (and to Google Drive, if set up); every version stays in the vault's `build\<role>\letters` folder. In the app: **Cover letter**.

---

## Part 8: Keep everything in Google Drive (2 minutes)

```powershell
cvprism cloud set                       # finds Google Drive for desktop automatically
cvprism cloud set "G:\My Drive"         # or name the folder (OneDrive and Dropbox work too)
cvprism cloud set --formats pdf         # smallest: PDFs only
cvprism cloud set --backup              # also keep a full backup there
cvprism cloud status
```

It creates a **CV Prism** folder and updates it after every build and sync:

```text
CV Prism/
├── Start here.txt
├── Career context for AI/   ← career-context.md, a short version, JSON, skill growth, ready-made AI requests
├── CVs/                     ← every CV, plainly named
└── Proof/                   ← your commit calendar
```

It's usually under 1 MB, and only changed files upload. No Google sign-in or API key is involved. In the app: **Google Drive**. See [Google Drive & commit calendar](drive-and-activity.md).

---

## Part 9: Use your career memory with any AI

**Option A: paste it (works with every AI).**

1. Open **CV Prism → Career context for AI → career-context.md**, or create one:

    ```powershell
    cvprism context --max-tokens 4000 --out my-career.md
    cvprism context --jd job.txt --max-tokens 3000 --out for-this-job.md   # focused on one job
    ```

2. Copy everything into ChatGPT, Gemini, Claude, Copilot or any chat.
3. Ask, for example:
    - *Write a cover letter for this job, using only the facts above: [paste posting]* (or let cvprism write a checked one: `cvprism letter --jd job.txt`)
    - *Write my LinkedIn "About" section from the facts above.*
    - *Prepare me for an interview for this job; list the evidence I should mention.*

More ready-made requests are in `How to use with any AI.txt`.

**Option B: connect it (MCP).** The AI then reads your memory directly:

```powershell
claude mcp add cvprism -- cvprism mcp
```

For Codex CLI or Gemini CLI, see [Your memory with any AI](any-ai.md).

**Choose the AI cvprism itself uses** for capture and wording:

```powershell
cvprism ai use claude                              # default: your Claude Code login
cvprism ai use gemini --model <model-name>         # key read from the GEMINI_API_KEY environment variable
cvprism ai use openai --model <model-name>         # key read from the OPENAI_API_KEY environment variable
cvprism ai use ollama --model llama3.1             # free and local: nothing leaves your computer
cvprism ai status
```

API keys are read from environment variables and are never written to disk by cvprism.

---

## Part 10: Commit calendar across your accounts (optional)

On your main computer, list your GitHub accounts:

```powershell
cvprism activity setup --github YOUR-PERSONAL-USERNAME --github YOUR-OFFICE-USERNAME
```

On every computer, list the e-mails you commit with (your global git e-mail is always included), then update:

```powershell
cvprism activity setup --email you@office.com --email you@personal.com
cvprism activity update
cvprism activity show --svg calendar.svg
```

The calendar shows commits over the last 12 months, active days, longest streak and busiest day. Each commit counts once, even if it's on two computers. It goes into every CV folder, the Drive folder and your verify page. In the app: **Activity**.

For private GitHub work to count, turn on **GitHub → Settings → Public profile → Include private contributions on my profile**. The calendar shows steady work; it isn't a certificate.

---

## Part 11: Maintenance

| Task | Command |
| --- | --- |
| Update to the newest version (do this on every computer) | `python -m pip install -U cvprism` |
| Back up everything | `cvprism export --format json --out cvprism-backup.json` |
| Export as JSON Resume (open standard) | `cvprism export --format jsonresume --out resume.json` |
| Remove a wrong card everywhere | `cvprism purge <card-id>` |
| The main computer died | On another computer: `cvprism hub promote`, then `cvprism hub rebuild` (see [Several computers](multi-device.md)) |
| Remove hooks and the background agent | `cvprism uninstall` |
| Remove cvprism completely | `cvprism uninstall`, then `python -m pip uninstall cvprism`. Your vault stays until you delete it. |

---

## Part 12: If something goes wrong

1. Run **`cvprism doctor`**. It names the problem and the fix.
2. **"cvprism is not recognised"**: use `python -m cvprism …`, or add Python to PATH (Part 1).
3. **No CVs on a laptop**: expected. CVs are built on the main computer; laptops send evidence there.
4. **Evidence from another computer is missing**: run `cvprism sync` on that computer, then on the main computer. Check both use the same sync folder (`cvprism status`).
5. **No PDF**: PDFs need Python 3.12 or newer. Word and Markdown work on 3.10+.
6. **The AI step failed**: run `cvprism ai status`. Builds still work with `--no-llm`.
7. **Still stuck?** [Open an issue](https://github.com/sayantanonfire/cvprism/issues) and paste what `cvprism doctor` printed. It never prints your evidence.

---

## Command cheat sheet

| Goal | Command |
| --- | --- |
| Install / update | `python -m pip install -U cvprism` |
| Set up | `cvprism init --web` |
| Browser app | `cvprism app` |
| Import LinkedIn / old CVs / ORCID / Scholar | `import-linkedin` · `import-cv` · `import-orcid` · `import-bibtex` |
| Add links | `cvprism profile link <name> <url>` |
| Log an achievement | `cvprism log "…" --when YYYY-MM` |
| Automatic capture on / off | `cvprism install` / `cvprism uninstall` |
| Sync | `cvprism sync` |
| See growth | `cvprism timeline` |
| Build a CV | `cvprism build --role <type>` or `--jd <posting>` |
| Google Drive folder | `cvprism cloud set` |
| Context for any AI | `cvprism context --out my-career.md` |
| Connect an AI (MCP) | `cvprism mcp` |
| Commit calendar | `cvprism activity setup` / `update` / `show` |
| Health check | `cvprism doctor` |

Every command and option: [CLI reference](cli.md).
