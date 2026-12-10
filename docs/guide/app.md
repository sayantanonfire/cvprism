# The cvprism app (no terminal needed)

**Windows, nothing installed?** Download `cvprism-windows.zip` from the [latest release](https://github.com/sayantanonfire/cvprism/releases/latest), unzip it, and double-click **setup.bat**: it asks where to install and adds a **cvprism** icon to your Desktop and Start menu. Python is included. New versions install from **More → Updates**.

Otherwise you don't need a terminal either. Double-click **`start.bat`** (Windows) or run **`start.sh`** (macOS/Linux). The first time, a setup page opens in your browser. After that, every double-click opens the cvprism app.

You can also open it any time with:

```bash
cvprism app
```

The app runs only on your own computer. It's protected by a one-time key, and nothing is sent anywhere unless you choose a shared meeting folder.

## Your career memory is the heart of it

cvprism keeps a **continuous career memory**: a private record of your real work that grows every day and stays in sync on all your computers. CVs are one thing made from it. On the **Career memory** page you can see it grow, turn on automatic updates, and copy your up-to-date career context into Claude, ChatGPT, Gemini or any other AI.

## Help is on every page

- **Getting started:** Home shows a short checklist that ticks itself as you go. While it's open, Home shows only the next step.
- **"?" buttons:** every step and field has a small **?**. Click it for an explanation in everyday words.
- **"What is this page for?"** opens each page.
- **Help** (top right) explains how your computers work together, with a picture, and answers common questions about the ideas behind cvprism.
- **Browse…** next to every folder box opens your computer's normal "Choose folder" window. If it can't open (some Linux setups), a simple folder browser appears in the page. It shows folder names only, never your files.

## What you can do

| Page | What it's for |
| --- | --- |
| **Home** | Your career memory's health, the Getting-started checklist, then shortcuts |
| **Career memory** | How big and fresh your memory is, whether automatic updates are on and when it last synced, and **Use it with any AI**: copy or download your career context for Claude, ChatGPT, Gemini or any other AI |
| **Add achievement** | One achievement at a time: what you did, skills, how deep ("I used it" → "I published or taught it"), a result if you measured one, a proof link, the project. Tick "This isn't software" for papers, talks, field work, awards and teaching |
| **Import** | Upload an old CV (.docx, .pdf, .md, .txt) or your LinkedIn download (.zip), import a **whole folder** of old CVs, and add your profile links |
| **More → Projects** | Choose how each project appears: *Public* (blue proof links), *Private* (skills listed, no links) or *Local only* |
| **Achievements** | Your most recent achievements and how strong their proof is |
| **Build a CV** | Pick a kind of job, or paste a job advert. Download PDF, Word and Markdown, and open the reports that show what was checked |
| **Cover letter** | Pick a kind of job or paste the job advert, add the company. Every sentence is checked like a CV line; skills you can't prove yet are left out. Download Word, text or Markdown |
| **More → My computers** | Which computer this is, how it's connected, Sync now, and how to connect another computer |
| **More → Verify page & QR code** | Put a scan-to-verify QR code on every PDF, set up in three plain steps on your own free GitHub Pages site. Then tick *Publish a verify page* on Build a CV |
| **More → Google Drive** | Keep your newest CVs in a cloud folder |
| **More → Commit activity** | One calendar for all your GitHub accounts and computers |
| **More → Folders to watch** | Add or remove the project folders cvprism notices |

## Honesty is built in

The app uses the same engine as the command line:

- A number appears on your CV only if you typed it.
- Every line points to its proof.
- Private work keeps its skills.
- The AI may tidy wording, but it can't add claims.

## Your computers, colour-coded

| Colour | Meaning |
| --- | --- |
| Indigo | Your **main computer**: keeps your full career history and makes your CVs |
| Teal | An **extra computer**: notes what you do there and passes it on |
| Amber | The **shared meeting folder** that connects them: a Google Drive folder, a private GitHub repository, a USB stick or Syncthing |

The computers never connect to each other directly, and there is no cvprism server. Each extra computer drops its notes into its own corner of the shared folder. The main computer collects them, removes duplicates and merges them. To connect a new computer, open **More → My computers** on the main computer, add a shared meeting folder, then pick **An extra computer** and the same folder when you set up the new one.
