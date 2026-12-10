# Step by step: from install to your first CVs

This guide is for everyone, including people who have never used a terminal. Each step says what to do, what you'll see, and what you get. It takes about 15 minutes the first time.

![Five steps: install, set up, bring your history, keep working, get your CVs](../assets/steps.svg)

## Step 1: Install

Choose **one** way:

| If you… | Do this |
| --- | --- |
| use **Windows** and don't want to install anything else | Download **`cvprism-windows.zip`** from the [latest release](https://github.com/sayantanonfire/cvprism/releases/latest), unzip it, and double-click **setup.bat**. It asks where to install and adds a cvprism icon to your Desktop. |
| already have **Python 3.10+** (3.12+ for PDF output) | Open a terminal and run `pip install cvprism` |
| want the source code | `git clone https://github.com/sayantanonfire/cvprism.git`, then double-click `start.bat` (Windows) or run `./start.sh` |

!!! tip "No Python yet?"
    Get it from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add python.exe to PATH"** on the first screen of the installer.

**You'll know it worked when** `cvprism --version` prints a version number, or the cvprism page opens in your browser.

## Step 2: Set up this computer

Run `cvprism init --web` (the Windows download and `start.bat` do this for you). A page opens in your browser and asks four things:

1. **Your name**, as it should appear on your CV.
2. **A name for this computer**, e.g. `home-pc` or `office-laptop`.
3. **Is this your main computer?** Choose **yes** on the computer where you'll build CVs. That computer is the *hub* and keeps your full evidence. Every other computer is a *spoke* that sends its evidence to the hub.
4. **How your computers share evidence**: a Google Drive folder is the easiest. A private GitHub repo, OneDrive, Dropbox, a USB stick or Syncthing also work.

Only using one computer? Make it the hub and choose any folder. You can add computers later.

## Step 3: Bring in your history

So your first CV isn't empty, start from what already exists. Use any of these, in the app (`cvprism app`) or in the terminal:

| Source | Command | What it adds |
| --- | --- | --- |
| LinkedIn | `cvprism import-linkedin Basic_LinkedInDataExport.zip` | Jobs, education, skills, with the dates you worked there |
| Your old CVs (Word, PDF, text) | `cvprism import-cv old_cv.docx`, or a whole folder: `cvprism import-cv "C:\Old CVs"` | Achievements, dated by the job they appear under. Lines repeated across CV versions are read once, and files already imported are skipped, so re-running costs nothing |
| ORCID | `cvprism import-orcid 0000-0002-1825-0097` | Your publications |
| Google Scholar | Export BibTeX (My profile › select all › Export › BibTeX), then `cvprism import-bibtex citations.bib` | Your publications |
| Your links | `cvprism profile link linkedin https://www.linkedin.com/in/you` (also `scholar`, `github`, `orcid`, `website`), or the app's Import page | Shown at the top of every CV |
| Something you remember | `cvprism log "Led a 10-day field survey" --when 2021-06` | One achievement, dated when it happened |

Each piece of evidence becomes a small **evidence card**: one sentence, the skills it shows, and how deep you went (L1 used → L5 published or taught).

## Step 4: Keep working (cvprism notes new skills by itself)

Run `cvprism install` once on each computer. From then on, cvprism quietly notices:

- skills you use in **Claude Code** sessions,
- your **git commits**,
- new libraries and tools in your **project folders**.

It writes a card only when something is *new*: a new skill, a deeper level, a measured result. Using Python for the hundredth time just adds to a counter. Your code, files and client names are never stored. Undo any time with `cvprism uninstall`.

**On your other computers:** install cvprism, run `cvprism init`, answer **no** to "main computer", and choose the same Google Drive folder (or repo). Their evidence reaches the hub automatically.

## Step 5: Build your CVs

In the app, choose a CV type and press **Build**. In the terminal:

```bash
cvprism build --role complete        # everything you have evidence for: a master copy
cvprism build --role academic        # publications and research first
cvprism build --role applied-ai      # an industry role (see `cvprism roles` for all)
cvprism build --jd posting.txt       # tailored to one job posting (a file or a web address)
```

Open the **My CVs** folder in your vault. Every kind of CV has its own clearly named folder, and the files carry your name:

```text
My CVs/
├── Academic CV/
│   ├── Asha Verma - Academic CV.pdf
│   ├── Asha Verma - Academic CV.docx
│   ├── Proof for every line.md
│   └── ATS check.md
├── Complete CV (everything)/
├── Industry CV - Applied AI Scientist/
└── Job application - Senior Applied AI Engineer/
    └── Skills the job asks for.md     ← what you can and can't yet prove
```

![A CV built by cvprism: lines end with blue links to the proof](../assets/sample-cv.png)

Rebuilding replaces the copy in **My CVs**. Older versions stay in the vault's `build` folder.

## Step 6: Keep everything in Google Drive

Travelling, or on a borrowed computer? Put a copy of your CVs and career context in Google Drive:

```bash
cvprism cloud set                    # finds Google Drive for desktop automatically
cvprism cloud set "G:\My Drive"      # or name the folder yourself (OneDrive and Dropbox work too)
```

![The CV Prism folder in Google Drive, with CVs, career context for AI and proof](../assets/drive-folder.svg)

From then on, the hub updates the **CV Prism** folder after every build and sync. It stays small (under 1 MB for most people), and only changed files are uploaded. Choose less with `--formats pdf` or add a full backup with `--backup`. Open it from any phone or computer, upload a CV to LinkedIn or a job portal, or copy your career context into an AI.

## Step 7: Use your career with any AI

Open **CV Prism › Career context for AI › career-context.md**, copy it, and paste it into ChatGPT, Gemini, Claude, Copilot or any other AI chat. Then ask, for example:

> Write a cover letter for this job, using only the facts above: *[paste the job posting]*

**How to use with any AI.txt**, in the same folder, has more ready-made requests: CV, cover letter, LinkedIn "About", interview preparation, skill gaps. The context is dated and ordered oldest first, so the AI sees how you grew. Every line has a card id, so you can check anything the AI writes.

AI assistants that support MCP (Claude Code, Codex CLI, Gemini CLI) can read your evidence directly. See [Your ledger with any AI](any-ai.md).

## Step 8: Show your commit activity (optional)

If you write code in more than one GitHub account (office and personal, say), combine them into one calendar:

```bash
cvprism activity setup --github my-personal-name --github my-office-name --email me@office.com
cvprism activity update
```

![A commit calendar combining personal and office GitHub accounts with commits recorded on your computers](../assets/commit-activity.png)

It shows your total commits over the last 12 months, active days, longest streak and busiest day. GitHub's numbers come from each public profile, so a recruiter can compare them there. You choose which accounts to include, so it's a picture of steady work, not a certificate. Commits that never reach GitHub (an office GitLab, say) are counted on your computers, and each commit counts once even if it's on two machines. The calendar is saved in each CV folder, in the Drive folder's **Proof** folder, and on your verify page.

!!! note "Private work on GitHub"
    GitHub shows private contributions on your profile only if you turn on **Settings › Public profile › Include private contributions on my profile**.

## Step 9: Make your CV checkable (optional)

- Mark public projects once: `cvprism project set flood-copilot --public --url https://github.com/you/flood-copilot`. Every line from that project then links to its exact commit. Private projects keep their skills and say *(private repository)*.
- Publish a verify page with a QR code: `cvprism build --role academic --publish`.

![The Evidence page grades every line: public proof, captured or self-reported](../assets/sample-evidence.png)

See [Verifiable CVs](verifiable-cvs.md).

## If something doesn't work

Run `cvprism doctor`. It checks each part and says what to fix in plain words. Still stuck? [Open an issue](https://github.com/sayantanonfire/cvprism/issues) and paste what `cvprism doctor` printed (it never prints your evidence).
