# ADR-021: A readable cloud folder, plain-named outputs and a combined commit calendar

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

The owner travels and works across office and personal computers and accounts. The vault and inbox already sync through Google Drive, but they're machine files, not something a person opens on a phone to apply for a job. Build folders were named `build/applied-ai/20261129-134656`, which means nothing to a non-developer. Many people also commit under several GitHub accounts, and no single profile shows how steadily they work.

## Decision

1. **My CVs:** every hub build also refreshes `vault/My CVs/<plain name>/`. Folder names are "Academic CV", "Industry CV - <title>", "Job application - <title>" and "Complete CV (everything)". Files are named "<Name> - <title> CV.pdf". Proof, ATS and gap reports also get plain names. Timestamped builds remain the history.
2. **Cloud folder:** `cvprism cloud set [folder]` finds Google Drive for desktop (or takes any synced folder: OneDrive, Dropbox). The hub writes a `CV Prism` folder with:
   - `Start here.txt`
   - `Career context for AI` (about 4,000- and 1,500-token context files, JSON, skill growth, ready-made AI requests)
   - `CVs` (a copy of My CVs, filtered by format)
   - `Proof`
   - optionally `Backup`

   Files are rewritten only when their bytes change. Files cvprism removed are tracked in `.cvprism-files.json`, and nothing else is touched. Updates run automatically after hub builds and after syncs that bring new cards. No Google API and no account access: it's a plain folder that the Drive client syncs.
3. **Commit calendar:**
   - GitHub accounts (any number) come from the public contribution calendar.
   - Local commits come from each device's repos (device projects plus `activity.repos`), filtered by the user's e-mails. They're rolled up monthly as hash prefixes in `activity.jsonl`, which syncs like `usage.jsonl`.
   - The hub unions the hashes, so a commit seen on two computers counts once. Repos with a github.com remote are left to GitHub's count when a GitHub account is configured.
   - The calendar (SVG, with stats: total, active days, longest streak, busiest day and weekday) goes into each build, the cloud folder and the verify page.
4. **Complete role:** a starter role with everything at depth 2 or more, as a master CV.

## Consequences

- Undercounting is possible (GitHub counts default-branch commits only), but overcounting is avoided by design.
- GitHub's HTML calendar isn't a formal API. Parsing failures keep the last good data and are reported, never fatal.
- Commit hash prefixes are the only new data that leaves a computer. They reveal no code or message.
