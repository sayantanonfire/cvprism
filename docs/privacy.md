# Privacy policy

cvprism is open-source software that runs on your own computers. There is no cvprism server and no account
with us: we never receive your career data.

## What stays on your computers

Your career memory (the vault), CVs, settings and sign-ins are files on the computers where you install
cvprism. You choose where they live, you can read them, and you can delete them at any time.

## What leaves your computers, and only when you ask

| When | What is sent | To whom |
| --- | --- | --- |
| You build with an AI provider you chose | The evidence needed for that CV or letter | That provider (Claude, Gemini, OpenAI…), or nobody with a local model |
| You turn on the Google Drive sign-in | The CV Prism folder: your CVs and career context | Your own Google Drive |
| You put your verify page or portfolio online | The page you made | Your own GitHub Pages site |
| You sync computers | Your evidence | The shared folder or repository you chose |
| About once a day (can be turned off) | A request for cvprism's newest version number | PyPI |

## Google user data

When you choose **Sign in with Google**, cvprism asks Google for:

- `drive.file`: to create the **CV Prism** folder in your Drive and keep the files cvprism made up to date.
  cvprism can't see, read or change any other file in your Drive.
- `openid` and `email`: to show which account is signed in.

cvprism uses this access only to upload the CV Prism folder you asked for. It does not read your other files,
does not send Google data anywhere else, does not use it for advertising and does not let people read it. The
sign-in is stored only on your computer, in the cvprism data folder. **Sign out** on the Google Drive page (or
`cvprism google signout`) removes cvprism's access at Google and deletes the sign-in from your computer; you can
also remove access at [myaccount.google.com/permissions](https://myaccount.google.com/permissions). The files
in your Drive stay yours.

cvprism's use and transfer of information received from Google APIs adheres to the
[Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy),
including the Limited Use requirements.

## Contact

Questions: open an issue at [github.com/sayantanonfire/cvprism/issues](https://github.com/sayantanonfire/cvprism/issues).
