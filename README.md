<p align="center">
  <img src="docs/assets/hero-memory.svg" alt="Work from an office laptop, a lab workstation and a home PC flows into one dated career memory, which any AI can read and which builds academic, industry or job-specific CVs" width="100%">
</p>

<h1 align="center">cvprism</h1>

<p align="center">
  <b>Your continuous career memory, readable by any AI.</b><br>
  cvprism quietly records what you learn and build every day, on every computer you use,<br>
  and keeps it as one dated, deduplicated record of your work. Any AI can read it, and any CV can be built from it.
</p>

<p align="center">
  <a href="https://pypi.org/project/cvprism/"><img alt="PyPI" src="https://img.shields.io/pypi/v/cvprism?color=0052CC&label=pip%20install%20cvprism"></a>
  <a href="https://github.com/sayantanonfire/cvprism/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/sayantanonfire/cvprism/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://sayantanonfire.github.io/cvprism/"><img alt="Documentation" src="https://img.shields.io/badge/docs-online-3346C8"></a>
  <img alt="Windows, macOS, Linux" src="https://img.shields.io/badge/os-Windows%20%7C%20macOS%20%7C%20Linux-5A6577">
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-1A2230"></a>
</p>

<p align="center">
  <a href="#-whats-new">What's new</a> ·
  <a href="#-the-idea-in-one-minute">The idea</a> ·
  <a href="#-how-your-career-memory-is-built">How it's built</a> ·
  <a href="#-any-ai-can-read-it">Any AI</a> ·
  <a href="#-try-it">Try it</a> ·
  <a href="https://sayantanonfire.github.io/cvprism/guide/step-by-step/">Step-by-step guide</a>
</p>

---

## 🆕 What's new

| Version | What you get |
| --- | --- |
| **1.12** | **Sign in with Google**: your CVs and career context go to a **CV Prism** folder in your Google Drive from any computer, with no Drive app installed. cvprism can only touch the files it creates. Plus a **calmer, clearer app**: sidebar with icons, larger text, a progress bar for getting started, and friendly empty pages. |
| **1.11** | **Updates from inside the app** (More → Updates → Update now), and a plain **`setup.bat`** installer for Windows that lets you choose the install folder. |
| **1.10** | A **web portfolio** of all your work, grouped by project, with the proof behind every line, published to your own GitHub Pages site. |
| **1.9** | **Cover letters** from the same evidence as your CV, and the **verify page and QR code** set up step by step in the app. |

Full history in the [Changelog](CHANGELOG.md).

## 💡 The idea in one minute

You learn something new almost every day: a tool, a method, a result. None of it is written down, so when you need a CV, you rebuild your career from memory, and most of it is lost.

AI can now reformat a CV in seconds, so **the layout is the easy part. What matters is the context underneath**: what you actually did, when, how deeply, and where the proof is. cvprism builds and maintains that context for you, continuously, across all your computers.

| Without cvprism | With cvprism |
| --- | --- |
| Your work history lives in your head and is mostly forgotten | Every new skill or result is recorded the day it happens |
| Each computer, account and old CV holds a fragment | One memory, merged from every computer, old CV, LinkedIn and ORCID |
| Each AI chat starts from zero ("tell me about your experience") | Any AI gets your full, current, dated context in one paste or one connection |
| A new CV means hours of rewriting | An academic, industry or job-specific CV in seconds, from the same facts |

## 🧬 How your career memory is built

<p align="center">
  <img src="docs/assets/context-pipeline.svg" alt="Five steps: capture from your work on every computer; distil to one sentence with skills and depth, never code or files; skip anything already known so no tokens are spent twice; date it with when it happened; add it to a chronological index any AI can read" width="100%">
</p>

<details>
<summary><b>▶ What exactly is captured, and what is never captured?</b></summary>

| Recorded | Never recorded |
| --- | --- |
| Skill and tool names (`PyTorch`, `HEC-RAS`) | Your code, files, notebooks or data |
| What you did, in one sentence | Client, employer or colleague names (you choose public-safe project names) |
| How deep you went: L1 used · L2 applied · L3 built · L4 led · L5 published or taught | Passwords, keys and tokens (a secret scanner drops any card containing one) |
| Numbers **you** stated | Full chat transcripts (only a stripped-down summary is ever read) |
| When it happened, when it was recorded, and a proof link if the work is public | |

Sources: AI coding sessions (Claude Code), git commits, watched project folders, old CVs (a whole folder at once), LinkedIn exports, ORCID, Google Scholar BibTeX, and one-line notes (`cvprism log "Presented at EGU 2026" --when 2026-04`).
</details>

<details>
<summary><b>▶ Why it stays small and cheap: nothing is read or stored twice</b></summary>

- A session or commit is processed once. Running it again costs nothing.
- A new card is written only for a **new skill, a deeper level, or a new result**. Using Python for the hundredth time just adds to a counter.
- Importing ten versions of your old CV? Files already imported are skipped, and lines seen in an earlier version are removed **before** anything reaches the AI.
- Each piece of evidence is about 350 bytes. Six years of work is about half a megabyte, and a full career context fits in a few thousand tokens.
</details>

## 💻 One memory from all your computers

```mermaid
flowchart LR
    accTitle: One career memory from several computers
    accDescr: Office, lab and home computers each add evidence; it syncs to one main computer that keeps the career memory and copies it to Google Drive and to any AI.
    office["💻 Office laptop"] -->|new evidence| sync(("Google Drive · GitHub<br/>USB · Syncthing"))
    lab["🔬 Lab workstation"] -->|new evidence| sync
    home["🏠 Home PC"] -->|new evidence| sync
    sync --> hub["🧠 Main computer<br/>career memory"]
    hub --> drive["☁️ CV Prism folder<br/>in Google Drive"]
    hub --> ai["🤖 Any AI"]
    hub --> cv["📄 Any CV"]
```

Each computer only ever adds to its own files, so there are no sync conflicts, and the same achievement arriving from two computers is stored once. Offline? Evidence waits and syncs later. [More about several computers](https://sayantanonfire.github.io/cvprism/guide/multi-device/)

## 📈 Watch your skills grow

Because every entry is dated, your memory shows how you developed, not just what you know today:

_Example: one person's career memory from 2019 to 2025, with depth levels rising over time._

```mermaid
timeline
    2019 : Python tooling for data pipelines (L2)
    2021 : SAR archives in Earth Engine (L2)
    2022 : U-Net flood mapping (L3)
    2024 : HEC-RAS dam-break study (L3, private)
    2025 : MCP server for an AI copilot (L3) : HEC-RAS automation, 120 → 15 min (L4)
```

```text
$ cvprism timeline --skill hec-ras
HEC-RAS: L3 (2024-06) → L4 (2025-11)
2 card(s), evidence in 2 month(s), 2 recorded uses
```

## 🤖 Any AI can read it

Your memory is plain files you own, so it works with any assistant, today and in future:

| How | Command | Works with |
| --- | --- | --- |
| Paste it | `cvprism context --max-tokens 4000 --out my-career.md` | ChatGPT, Gemini, Claude, Copilot, any chat |
| Focus it on one job | `cvprism context --jd posting.txt --max-tokens 3000` | any chat |
| Connect it (MCP) | `claude mcp add cvprism -- cvprism mcp` | Claude Code, Codex CLI, Gemini CLI |
| Use it from Google Drive | `cvprism google signin` (or `cvprism cloud set`) | any device, any AI |

<details>
<summary><b>▶ See what an AI receives</b></summary>

```text
# Career context: Asha Verma
How to use: every line below is evidence recorded by cvprism. Use only these facts and cite card ids...

## Skill growth
- HEC-RAS: L3 2024-06 → L4 2025-11 · 2 card(s) · evidence in 2 month(s)
- MCP server development: L3 2025-09 · 1 card(s)

## Timeline (oldest first)
2019-08 | L2 | python | Wrote Python tooling for hydrological data pipelines | captured | c_90dfacaf…
2024-06 | L3 | hec-ras | [Dam-break study] Ran a dam-break inundation analysis | private repo | c_dca1a0f1…
2025-11 | L4 | hec-ras,flood-modelling | Cut scenario setup time (120 → 15 min) | public github.com/… | c_9a59b3fe…
```

It always fits the token budget you choose. When there's more than fits, the lines most relevant to the role or job are kept and the rest are summarised under Skill growth.
</details>

## 📄 Then any CV is one step away

With the context in place, the CV itself is the easy part, and it's never written from scratch again:

```bash
cvprism build --role complete     # everything, as a master copy
cvprism build --role academic     # publications and research first
cvprism build --role industry-ds  # or applied-ai, hydrodynamics, geospatial, your own
cvprism build --jd posting.txt    # tailored to one job, with a report of skills you can't yet prove
cvprism letter --jd posting.txt --company "Riverline"   # a cover letter from the same evidence
```

You get PDF, Word and Markdown in plainly named folders (`My CVs/Academic CV/Asha Verma - Academic CV.pdf`), checked for applicant tracking systems. Every line cites its evidence; a number the evidence doesn't contain is removed. Change the layout yourself or with any AI: the facts stay the same.

**Cover letters get the same checks.** `cvprism letter` (or **Cover letter** in the app) writes a letter from the same achievements. Each sentence about your work cites the achievements behind it, a number they don't contain is removed, and a skill the job asks for that you can't prove yet is left out of the letter and listed separately. That way the letter never claims more than your CV can back up.

<details>
<summary><b>▶ See a CV and its Evidence page</b></summary>

<p align="center">
  <img src="docs/assets/sample-cv.png" alt="A CV generated by cvprism for a synthetic person: bullets end with links to the exact commits, and closed-source work is marked (private repository)" width="80%">
</p>
<p align="center">
  <img src="docs/assets/sample-evidence.png" alt="The Evidence page: each CV line with its proof level and its link, private-repository label or capture date" width="80%">
</p>
</details>

## 🔎 What a recruiter can rely on, and what not

cvprism is open source, so here is exactly what it does and doesn't prove:

| On the CV | How much it tells a recruiter |
| --- | --- |
| A link to a public commit, repository, paper (DOI) or release | **Checkable by anyone.** Click it and see the work. |
| Commit calendar across your accounts | GitHub's numbers can be compared with each public profile. The candidate chooses which accounts to include. |
| "Captured on own computer" lines | Recorded automatically by cvprism when the work happened. Harder to fake than a typed CV, but the files are the candidate's own and could be edited. |
| "Self-reported" lines | Typed in or imported by the candidate, like any CV. |
| Signed verify page | Shows the CV file hasn't changed since it was built. It doesn't prove the claims themselves; the links do. |

In short: an honest, dated record with proof where proof exists, not a certificate. [How verification works](https://sayantanonfire.github.io/cvprism/guide/verifiable-cvs/)

<details>
<summary><b>▶ One commit calendar for all your accounts</b></summary>

<p align="center">
  <img src="docs/assets/commit-activity.png" alt="A commit calendar combining a personal and an office GitHub account with commits recorded on the candidate's computers" width="100%">
</p>

`cvprism activity setup --github my-personal-name --github my-office-name --email me@office.com` combines office and personal GitHub accounts with commits that never reach GitHub. Each commit counts once. It shows steady work; it isn't a certificate.
</details>

<details>
<summary><b>▶ Your CVs and context in Google Drive, wherever you are</b></summary>

<p align="center">
  <img src="docs/assets/drive-folder.svg" alt="A Google Drive folder called CV Prism with a Start here file, career context for AI, one folder per kind of CV, and proof" width="100%">
</p>

cvprism keeps a small **CV Prism** folder up to date: your career context for any AI, every CV in a plainly named folder, and your proof. Usually under 1 MB, and only changed files are uploaded. Two ways:

| Way | How | Good to know |
| --- | --- | --- |
| **Sign in with Google** (recommended) | **More → Google Drive → Sign in with Google**, or `cvprism google signin` | Nothing to install. cvprism may only manage the files it creates (Google's `drive.file` permission): it can't see anything else in your Drive and never sees your password. **Sign out** removes its access. |
| A Drive folder on this computer | `cvprism cloud set` | Uses Google Drive for desktop, OneDrive or Dropbox if installed. No sign-in at all. |

[More](https://sayantanonfire.github.io/cvprism/guide/drive-and-activity/) · [Privacy policy](https://sayantanonfire.github.io/cvprism/privacy/)
</details>

## 🌐 Share your work: verify page, QR code and portfolio

| What | How | What people see |
| --- | --- | --- |
| **Verify page + QR code** | **More → Verify page & QR code** (about five minutes, free), then build with `--publish` | A QR code on your PDF. Scanning it opens a page on your own GitHub Pages site that shows the CV hasn't been changed since you built it. |
| **Web portfolio** | **More → Web portfolio**, or `cvprism portfolio --publish` | One page of all your work, grouped by project, with chips by area and the proof link behind every line. Private work keeps its skills without exposing the project. |

Both live on your own `<you>.github.io` site; nothing goes through a cvprism server.

## 🖥️ The app: no terminal needed

`cvprism app` (or the **cvprism** icon after installing) opens everything in your browser, on your own computer:

- **Your memory**: Home with a getting-started checklist and progress bar, Career memory, Add achievement, Import (old CVs, LinkedIn) and Achievements.
- **Make**: Build a CV (for a kind of job, or tailored to a job advert) and Cover letter.
- **Share & settings**: My computers, Projects, Google Drive, Verify page & QR code, Web portfolio, Commit activity, Folders to watch and Updates.

Every page starts with a plain "What is this page for?" note, most fields have a **?** with a short explanation, and empty pages show one clear next step.

## 🚀 Try it

```bash
pip install cvprism
cvprism demo --out cvprism-demo      # a made-up person's memory, CVs and Drive folder, offline, in ~10 seconds
cvprism init --web                   # then set up your own, in the browser
```

You need [Python 3.10+](https://www.python.org/downloads/) (3.12+ for PDF output). **No terminal?** See Windows below. Importing old CVs, adding links and building CVs all work in the browser app.

### 🪟 Install on Windows (no terminal)

| You downloaded… | Do this |
| --- | --- |
| **`cvprism-windows.zip`** from the [latest release](https://github.com/sayantanonfire/cvprism/releases/latest) (Python included, easiest) | Right-click it → **Extract All…**, open the folder, double-click **`setup.bat`** |
| **This repository** (Code → Download ZIP, or `git clone`), with Python 3.10+ | Double-click **`setup.bat`** in the folder |

`setup.bat` asks **where to install** (press **Y** for the suggested folder or **C** to choose another one), adds a **cvprism** icon to your Desktop and Start menu, and opens cvprism. Step-by-step instructions are in **[HOW TO INSTALL (Windows).txt](HOW%20TO%20INSTALL%20(Windows).txt)** at the top of the download. `start.bat` still works for developers and USB sticks: it installs quietly into your user folder.

**New versions:** cvprism tells you when one is out. Open **More → Updates → Update now**: it installs the new version and reopens by itself. No need to uninstall; your career memory, CVs and settings are kept. From a terminal: `cvprism update`.

<p align="center">
  <img src="docs/assets/steps.svg" alt="Five steps: install, set up, bring your history from LinkedIn or old CVs, keep working while cvprism notes new skills, get your CVs and context" width="100%">
</p>

New to all this? The [illustrated step-by-step guide](https://sayantanonfire.github.io/cvprism/guide/step-by-step/) takes about 15 minutes. For every detail (installing, old CVs, several computers, Google Drive, any AI, troubleshooting), read the **[Handbook](https://sayantanonfire.github.io/cvprism/guide/handbook/)**.

<details>
<summary><b>▶ Everyday commands</b></summary>

| I want to… | Command |
| --- | --- |
| Do everything in the browser | `cvprism app` |
| Start from my LinkedIn profile | `cvprism import-linkedin Basic_LinkedInDataExport.zip` |
| Start from my old CVs | `cvprism import-cv "old CVs"` (a file or a whole folder; repeats are skipped) |
| Add publications | `cvprism import-orcid 0000-0002-1825-0097` or `cvprism import-bibtex citations.bib` (Google Scholar export) |
| Add my LinkedIn / Scholar links | `cvprism profile link linkedin https://…` |
| Record something by hand | `cvprism log "Led a 10-day field survey" --when 2021-06` |
| Capture automatically from now on | `cvprism install` (undo with `cvprism uninstall`) |
| Sync my computers | `cvprism sync` (the background agent also does this every 15 minutes) |
| See how my skills grew | `cvprism timeline` |
| Give my context to any AI | `cvprism context --max-tokens 4000 --out my-career.md` |
| Choose the AI cvprism uses | `cvprism ai use claude` · `gemini` · `openai` · `ollama` (local) |
| Keep everything in Google Drive | `cvprism google signin` (no Drive app needed) or `cvprism cloud set` |
| Build a CV | `cvprism build --role academic` or `--jd posting.txt` |
| Write a cover letter | `cvprism letter --jd posting.txt --company "Riverline"` |
| Put a scan-to-verify QR code on my CV | set up once in **More → Verify page & QR code**, then `cvprism build --role academic --publish` |
| Publish my web portfolio | `cvprism portfolio --publish` |
| Back up or move my data | `cvprism export --format json` (or `jsonresume`) |
| Get the newest version | `cvprism update` (or More → Updates in the app) |
| Check that everything works | `cvprism doctor` |
</details>

## ❓ FAQ

<details>
<summary><b>Do I need Claude Code, or to be a developer?</b></summary>

No. AI coding sessions are one source. Old CVs, LinkedIn, ORCID, Google Scholar, git, watched folders and one-line notes all work without it, and the browser app needs no terminal. For the AI steps you can choose Claude, Gemini, OpenAI or a free local model, or use none at all (`--no-llm`).
</details>

<details>
<summary><b>Does it make things up?</b></summary>

It's built not to. Every CV line must cite at least one evidence card, and every number must trace to that evidence or to a fact you wrote. This is checked by code, not by asking an AI nicely; anything that fails is removed and listed in <code>rejected.md</code>.
</details>

<details>
<summary><b>Where is my data, and who can see it?</b></summary>

In plain text files on your own computers (and your Google Drive, if you choose). No server, no account, no database. The code is public; your memory is a separate private folder. If you sign in with Google, cvprism can only manage the files it creates in your Drive, and your sign-in stays on your computer. See <a href="docs/SECURITY_PRIVACY.md">Security & privacy</a> and the <a href="https://sayantanonfire.github.io/cvprism/privacy/">privacy policy</a>.
</details>

<details>
<summary><b>What does it cost?</b></summary>

Nothing: it's free and open source (Apache-2.0). AI steps use your own AI login or a free local model, and the memory is built so nothing is sent to the AI twice.
</details>

---

## 📚 Documentation

| | |
| --- | --- |
| [Step by step](https://sayantanonfire.github.io/cvprism/guide/step-by-step/) | Illustrated, for everyone: install to first CV in 15 minutes |
| [Handbook](https://sayantanonfire.github.io/cvprism/guide/handbook/) | Everything in full detail, from install to troubleshooting, with a command cheat sheet |
| [Your memory with any AI](https://sayantanonfire.github.io/cvprism/guide/any-ai/) | Context files, MCP, choosing your AI |
| [Several computers](https://sayantanonfire.github.io/cvprism/guide/multi-device/) · [Google Drive & calendar](https://sayantanonfire.github.io/cvprism/guide/drive-and-activity/) | One memory everywhere |
| [Building CVs](https://sayantanonfire.github.io/cvprism/guide/building-cvs/) · [Verifiable CVs](https://sayantanonfire.github.io/cvprism/guide/verifiable-cvs/) | Roles, job postings, proof |
| [The app](https://sayantanonfire.github.io/cvprism/guide/app/) | Every page of the browser app, no terminal needed |
| [Privacy policy](https://sayantanonfire.github.io/cvprism/privacy/) · [Security & privacy](docs/SECURITY_PRIVACY.md) | What stays on your computers, what leaves and when, and Google Drive access |
| [Architecture](docs/ARCHITECTURE.md) · [File formats](docs/SCHEMA.md) · [Decision records](docs/adr/) | For people building on cvprism |
| [Changelog](CHANGELOG.md) · [Roadmap](docs/ROADMAP.md) | What's done and what's next |

## 🤝 Contributing

New role profiles, skill names, sync adapters and translations are welcome, and most need no Python. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately as described in [SECURITY.md](SECURITY.md).

Built with [RenderCV](https://github.com/rendercv/rendercv), [Typst](https://typst.app), [Typer](https://typer.tiangolo.com), [watchdog](https://github.com/gorakhargosh/watchdog) and [python-docx](https://github.com/python-openxml/python-docx). Licensed under [Apache-2.0](LICENSE); your career data is yours.
