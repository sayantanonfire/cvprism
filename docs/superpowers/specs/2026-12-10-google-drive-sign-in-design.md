# Google Drive by signing in (no Google Drive app needed)

Date: 2026-12-10 · Status: approved by the owner ("go ahead with the google drive sign in system build because
every computer does not have google drive installed")

## Problem

The "CV Prism" Drive folder (ADR-021) needs Google Drive for desktop, which many computers don't have. People
paste drive.google.com links, which can't work as a folder.

## Design

- **Sign in with Google** on **More → Google Drive** (and `cvprism google signin`). Google's own page opens;
  cvprism never sees the password. OAuth 2.0 for desktop apps: authorization code + PKCE, loopback redirect to
  the app's own `http://127.0.0.1:<port>/google/callback`, `state` checked once (the session cookie is
  SameSite=Strict, so the callback is authenticated by `state`, then a same-site refresh returns to the page).
- **Smallest permission:** `drive.file` (only files cvprism creates) plus `openid email` (to show
  "Signed in as …"). cvprism can't see or change anything else in the Drive.
- **Upload:** the same files as the local cloud folder (`cloud.collect()`), into a **CV Prism** folder in
  My Drive with the same sub-folders. Only changed files are uploaded (SHA-256 per file kept in
  `state/google-drive.json` with Drive file ids); files cvprism no longer makes are deleted; a folder or
  file the person deleted in Drive is recreated. Plain HTTPS with the standard library; no new dependencies.
- **When:** **Upload now**; automatically after each build and sync when "keep it up to date" is on
  (default on); never breaks a build.
- **Sign out:** revokes the token at Google and deletes the saved sign-in. Drive files stay.
- **Secrets:** the refresh token is kept in `secrets/google.json` in the cvprism data folder (owner-only
  permissions on Mac/Linux), never in the vault, the device config, logs or the Drive.
- **Google sign-in ID:** a Desktop-app OAuth client created once by the cvprism maintainer and shipped in
  `cvprism/google_drive.py` (installed-app secrets are not confidential, as Google documents). Until then, and
  for anyone who prefers their own, the page accepts a client ID and secret (stored like the token).
  `docs/guide/google-sign-in-setup.md` lists the exact steps.
- **Hub only**, like the local cloud folder: the main computer has the full evidence.

## Errors in plain words

Not set up (no client ID) → how to add one. Sign-in cancelled or `state` mismatch → try again. Token revoked or
expired (`invalid_grant`) → "Sign in again". No internet → "Couldn't reach Google; will try after the next build".

## Testing

A fake Google (token endpoint + Drive files API) in memory: sign-in URL has PKCE + loopback; callback exchanges
the code and stores the token; first upload creates folders and files; a second upload sends nothing; a changed
file is updated in place; a removed file is deleted; a file deleted in Drive is recreated; invalid_grant signs
out with a message; sign-out revokes and deletes; secrets never appear in device.yaml; app pages and CLI.
