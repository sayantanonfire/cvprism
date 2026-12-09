# Verifiable CVs

AI made every CV look polished, so polish says little. cvprism shows where each line comes from instead: lines with public proof carry a blue link to the work itself, every line is labelled by how strong its proof is, and private work keeps its skills without exposing anything.

!!! note "What this proves, honestly"
    Public links can be checked by anyone. "Captured" lines were recorded by cvprism on your own computer when the work happened: harder to fake than a typed CV, but the files are yours and could be edited. A signed verify page proves the CV file is unchanged, not that every claim is true. cvprism is an honest, dated record with proof where proof exists, not a certificate.

## What the reader sees

- **In the body:** bullets with public proof end with a short blue link, for example `github.com/you/flood-copilot/commit/9fceb02` or `doi.org/10.1016/…`. The visible text is the real URL (no icons), so it survives ATS parsing.
- **Private work:** ends with *(private repository)*. The skill and the achievement are fully listed; only the code is not public.
- **Local work:** no label at all.
- **Last page, "Evidence":** every line with its proof level, link (or "private repository" / "local work" / "no link yet") and the date it was captured.

| Proof level | Meaning |
| --- | --- |
| Public proof | Anyone can click and see the work |
| Third-party confirmed | Published with a DOI |
| Captured | Recorded automatically on your computer at the time (Claude Code session, commit, project folder) |
| Self-reported | You entered it (manual log or import) |

## Mark your projects once

```bash
cvprism project set flood-copilot --public --url https://github.com/you/flood-copilot
cvprism project set client-dam --private --display "Dam-break study for a utility"
cvprism project set thesis-code --local
cvprism project list
```

Visibility lives on the project, so making a repo public later adds links to every past line from it at the next build. Nothing needs re-capturing.

On each computer, tell cvprism which folder belongs to which project, so captured commits and sessions are tagged automatically:

```bash
cvprism project map flood-copilot D:\work\flood-copilot
```

Only the project alias travels between computers. Repository URLs exist only on your hub, and only for projects you mark public.

## Add proof that isn't in git

```bash
cvprism log "Presented flood copilot at EGU 2026" --skill science-communication --depth 5 --work \
  --link https://www.youtube.com/watch?v=...
cvprism link c_9a59b3fedb34160f https://pypi.org/project/hydrotools/
```

Links must be public `https://` addresses. Publications from BibTeX/ORCID link through their DOI automatically.

## Build with proof

```bash
cvprism build --role applied-ai --check-links
```

`--check-links` opens every link first and drops any that don't load, so you never send a dead link.

## Publish a verify page (optional)

**In the app:** open **More → Verify page & QR code**. Create a public repository named `YOUR-NAME.github.io`
(the page links straight to GitHub with the name filled in), type your GitHub user name and press *Save and check*.
From then on every PDF carries the QR code, and **Build a CV** has a *Publish a verify page* box. If publishing
fails (no sign-in, no internet), you still get your CV and the app says what to fix.

**By hand:** add a target to `profile.yaml`: a public GitHub Pages repository you own.

```yaml
verify:
  repo: git@github.com:you/you.github.io.git
  path: cv
  url: https://you.github.io/cv
```

Then build with `--publish`. cvprism writes a small page (evidence table, QR code, file fingerprint) and pushes it to that repository. Once `verify.url` is set, your CV gets a "Verify this CV" link and a small **scan-to-verify QR code** in the PDF header; the Word file includes the QR code on its Evidence page.

Anyone can confirm a CV file is exactly the one you built:

```bash
cvprism verify cv.pdf --manifest https://you.github.io/cv/manifest.json
```

!!! note "What the fingerprint proves"
    The fingerprint proves the file was not changed after cvprism built it. It does not prove the claims: the public links do that. The verify page says this in plain words.

## Sign your CV (optional)

Prove a CV came from you, using the SSH key you already use for GitHub:

```yaml
verify:
  repo: git@github.com:you/you.github.io.git
  url: https://you.github.io/cv
  signing_key: ~/.ssh/id_ed25519
```

```bash
cvprism build --role academic --sign --publish
```

Anyone can then check both the file and its author:

```bash
cvprism verify cv.pdf --manifest https://you.github.io/cv/manifest.json --github you
```

The signature only needs OpenSSH, so it can be checked without cvprism (see the [open specification](../spec/evidence-linked-cv-v1.md)).

## Why this design

See [ADR-015](../adr/ADR-015-verifiable-cv.md), [ADR-017](../adr/ADR-017-signed-builds-open-spec.md) and the [design spec](../superpowers/specs/2026-11-28-verifiable-cv-design.md).
