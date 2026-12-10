# Google sign-in setup (maintainers)

**Sign in with Google** needs one Google Cloud *OAuth client* for cvprism. The maintainer creates it once and
its ID ships inside cvprism, so users only press a button. Anyone may also use their own (the **Advanced** box
on the Google Drive page, or the `CVPRISM_GOOGLE_CLIENT_ID` and `CVPRISM_GOOGLE_CLIENT_SECRET` environment
variables). It's free and takes about 10 minutes.

## 1. Create the project and client

1. Open [console.cloud.google.com](https://console.cloud.google.com/) with the Google account that should own
   cvprism's sign-in, and create a project, for example **cvprism**.
2. **APIs & Services → Library:** search for **Google Drive API** and press **Enable**.
3. **Google Auth Platform → Branding** (older consoles: *OAuth consent screen*):
    - App name **cvprism**, your support email, and the logo if you like.
    - Home page `https://sayantanonfire.github.io/cvprism/`, privacy policy
      `https://sayantanonfire.github.io/cvprism/privacy/`.
    - Authorised domain `sayantanonfire.github.io` (Google may ask you to prove it in
      [Search Console](https://search.google.com/search-console); the HTML-file method works for a GitHub Pages site).
4. **Audience:** user type **External**. While in **Testing**, add the Google accounts that may sign in
   (up to 100).
5. **Data Access → Add or remove scopes:** add only `.../auth/drive.file`, plus `openid` and `email`.
   Don't add any wider Drive scope: cvprism never needs one.
6. **Clients → Create client:** application type **Desktop app**, name **cvprism desktop**. Copy the
   **client ID** and **client secret**.

For a desktop app Google documents that the "secret" is not confidential: it's shipped inside the app, like
every other desktop tool that signs in to Google.

## 2. Try it

Open cvprism → **More → Google Drive → Advanced: use my own Google sign-in ID**, paste the ID and secret, and
press **Sign in with Google**. In Testing, Google shows an "unverified app" notice to the test users you added;
continue, approve, and the CV Prism folder appears in your Drive.

## 3. Ship it

On GitHub: the repository → **Settings → Secrets and variables → Actions → New repository secret**. Add
`GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. The release workflow writes them into the package
(`cvprism/_google_client.py`, never committed: GitHub's push protection blocks Google secrets in the code). For
a local checkout, create that file yourself:

```python
CLIENT_ID = "…apps.googleusercontent.com"
CLIENT_SECRET = "GOCSPX-…"
```

## 4. Open it to everyone

In **Testing**, only listed test users can sign in and Google ends their sign-in after **7 days** (cvprism then
asks them to sign in again). For everyone, set the publishing status to **In production** on the **Audience**
page. `drive.file` is a *non-sensitive* scope, so Google asks only for basic app verification (your app name,
logo, home page, privacy policy and domain), not the security assessment that wider Drive scopes need.
Check Google's current rules on its [Drive scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
page when you do this.

## What cvprism does with it

See the [privacy policy](../privacy.md) and [ADR-026](../adr/ADR-026-google-drive-sign-in.md).
