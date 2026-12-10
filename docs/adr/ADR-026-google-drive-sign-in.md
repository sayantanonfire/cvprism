# ADR-026: Google Drive by signing in

- **Status:** Accepted
- **Date:** 2026-12-10
- **Spec:** [2026-12-10 Google Drive sign-in design](../superpowers/specs/2026-12-10-google-drive-sign-in-design.md)

## Context

The CV Prism folder (ADR-021) relies on Google Drive for desktop, which many computers don't have. People
pasted drive.google.com links, which can't be a folder.

## Decision

- **Sign in with Google** in the app (`/google/signin`) and the CLI (`cvprism google signin`): OAuth 2.0 for
  desktop apps, authorization code + PKCE (S256), loopback redirect to `127.0.0.1`. The app's callback is
  authenticated by a single-use `state` (the session cookie is SameSite=Strict and isn't sent on Google's
  cross-site redirect), then a same-site refresh returns to the page.
- **Scopes:** `drive.file` (only files cvprism creates), `openid`, `email`. Nothing wider.
- **Upload** the same files as the local folder (`cloud.collect()`), into **CV Prism** in My Drive, using the
  Drive v3 REST API with the standard library. Changed files only (SHA-256 per file and Drive ids in
  `state/google-drive.json`); files cvprism no longer makes are deleted; deleted folders/files are recreated.
  Automatic after builds and syncs on the main computer (`google.auto`, default on); never breaks a build.
- **Secrets** (refresh token, optional own client) in `secrets/google.json` in the data folder, owner-only on
  Mac/Linux; never in the vault, the device config, the Drive or logs. Sign-out revokes the token.
- **Client:** one maintainer-owned Desktop-app client shipped in `cvprism/google_drive.py`; anyone can use
  their own. Setup in `docs/guide/google-sign-in-setup.md`; a privacy policy at `docs/privacy.md`.

## Alternatives considered

- *Google's Python client libraries:* heavy dependencies for four REST calls.
- *The full `drive` scope (to use any folder the person picks):* a restricted scope needing Google's security
  assessment, and far more access than needed.
- *Making every user create their own Google Cloud client:* too hard for the people this is for; kept only as
  the Advanced option.

## Consequences

- No Google Drive app needed; the CV Prism folder works from any computer.
- Until the maintainer's client is in **production**, sign-ins are limited to listed test users and expire
  after 7 days.
- One more place holds a credential (the refresh token); it is revocable from the app and from Google.
