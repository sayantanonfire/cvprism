# Google Drive folder and commit calendar

## The CV Prism folder

![The CV Prism folder in Google Drive](../assets/drive-folder.svg)

Your vault already syncs evidence between computers, but it's made for cvprism, not for people. The **CV Prism** folder is made for people: open it on any computer or phone and use what's inside straight away.

There are two ways to keep it in Google Drive. Pick one.

### 1. Sign in with Google (no app to install)

On your main computer, open **More → Google Drive** and press **Sign in with Google**. Google's own page opens; approve, and cvprism uploads the CV Prism folder to your Drive. From then on it uploads the changed files after every build and sync.

```bash
cvprism google signin                   # the same from a terminal
cvprism google upload                   # upload now (normally automatic)
cvprism google status                   # who is signed in, last upload, link to the folder
cvprism google signout                  # remove cvprism's access; the folder stays in your Drive
```

**What cvprism may do in your Drive:** only manage the files it creates (Google's `drive.file` permission). It can't see, read or change anything else in your Drive, and it never sees your password. Your sign-in is kept on this computer only, in the cvprism data folder, never in your vault or your Drive. [Privacy policy](../privacy.md).

**If Google signs cvprism out** (you removed its access, or a sign-in expired), the Google Drive page says so: press Sign in with Google again. Builds never fail because of Drive.

### 2. A Drive folder on this computer

If Google Drive for desktop (or OneDrive, Dropbox) is installed, cvprism can write the folder into it instead, and the Drive app uploads it.

```bash
cvprism cloud set                       # finds Google Drive for desktop
cvprism cloud set "G:\My Drive"         # or any folder: OneDrive, Dropbox, a network drive
cvprism cloud set --formats pdf         # smallest: PDFs only
cvprism cloud set --backup              # also keep a full JSON backup there
cvprism cloud update                    # refresh now (normally automatic)
cvprism cloud status                    # where it is, how big it is
```

| Folder | What's in it |
| --- | --- |
| `Start here.txt` | What everything is, in plain words |
| `Career context for AI/` | `career-context.md` (about 4,000 tokens), `career-context-short.md` (about 1,500), `career-context.json`, `skill growth.txt`, `How to use with any AI.txt` |
| `CVs/<kind>/` | `<Your name> - <title> CV.pdf` / `.docx` / `.md`, `Proof for every line.md`, `ATS check.md`, and `Skills the job asks for.md` for job applications |
| `Proof/` | Your commit calendar, if you've set it up |
| `Backup/` | A full export, only with `--backup` |

**When it updates:** your hub refreshes it after every build, and after every sync that brings new evidence. Turn that off with `cvprism cloud set --manual`.

**How much space:** most people need well under 1 MB. Only files whose content changed are rewritten, so Drive uploads very little.

**What the folder option never does:** it doesn't sign in to Google, needs no API key and touches no other file in your Drive. It writes into one folder, which the Google Drive app syncs like any other. If you delete it, nothing is lost: everything stays in your vault.

!!! tip "No Google Drive for desktop?"
    Use **Sign in with Google** above: nothing to install. Or install Drive for desktop from [google.com/drive/download](https://www.google.com/drive/download/); it shows your Drive as a normal folder, usually `G:\My Drive` on Windows or `~/Library/CloudStorage/GoogleDrive-…/My Drive` on a Mac.

!!! note "A drive.google.com link won't work as a folder"
    A link like `https://drive.google.com/drive/folders/…` is a web page, not a folder on your computer. Use Sign in with Google instead.

## Commit calendar across all your accounts

![A commit calendar combining two GitHub accounts and local commits](../assets/commit-activity.png)

Many people commit under an office account and a personal one, and some office work never reaches GitHub at all. cvprism combines them into one honest calendar.

```bash
# on the hub: which GitHub accounts count
cvprism activity setup --github my-personal-name --github my-office-name
# on every computer: which e-mails you commit with (your global git e-mail is always included)
cvprism activity setup --email me@office.com --email me@home.org
cvprism activity update            # now; afterwards it updates with every sync
cvprism activity show --svg calendar.svg
```

**How it counts, without double counting:**

- **GitHub accounts** use each account's public contribution calendar, so anyone can compare the numbers on github.com. You choose which accounts to include, and commit dates are set by whoever commits, so the calendar shows steady work rather than certifying it.
- **Your computers** count commits by your e-mails in the repos cvprism knows (mapped projects, plus any `--repo` you add). Only short commit ids and dates are sent to the hub, never code or messages.
- A commit seen on two computers counts once.
- When you've added a GitHub account, repos hosted on github.com are left to GitHub's count, so the same commit isn't counted twice.

The calendar shows total commits in the last 12 months, active days, longest and current streak, busiest day and most active weekday. It's added to every CV build folder, the Drive folder's `Proof/` and your [verify page](verifiable-cvs.md).

!!! note "Private repositories on GitHub"
    GitHub includes private work in the public calendar only if you turn on **Settings › Public profile › Include private contributions on my profile**. Counts are shown, never repository names.
