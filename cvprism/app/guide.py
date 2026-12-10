"""The guide built into the app: '?' pop-ups, a 'What is this page for?' box per page, the Getting-started
checklist, the network picture and the FAQ. Plain words only: no file formats, no internal names.

Colour code (used everywhere): main computer = indigo, extra computers = teal, shared meeting folder = amber.
"""
from __future__ import annotations

import html
import itertools
from dataclasses import dataclass

MAIN, EXTRA, SHARED = "#3346C8", "#1E8A7E", "#C98A12"
_ids = itertools.count(1)


def _h(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


# ---- "?" pop-ups ---------------------------------------------------------------------------------------------

TIPS: dict[str, str] = {
    # setup
    "device_name": "A nickname for this computer, like 'home-laptop' or 'office-pc'. It only helps you tell your "
                   "computers apart.",
    "role": "Pick 'My main computer' on the computer that should hold your whole career memory and make your CVs. "
            "Every other computer you use is an 'extra computer': it quietly notes what you work on and passes it to "
            "the main one.",
    "data_folder": "A private folder on this computer where cvprism keeps your career memory. Pick somewhere "
                   "you'll keep, such as Documents. Nothing in it is shared unless you choose to.",
    "meeting_folder": "Your computers never connect to each other directly. They share one folder you already "
                      "have, such as a Google Drive folder or a USB stick. Extra computers drop notes there and "
                      "the main computer collects them.",
    "watch": "Folders where you keep your projects. cvprism only notices which tools and libraries appear, "
             "never what is inside your files.",
    "claude": "If you use Claude Code, cvprism can learn which skills and methods you used in each session. It "
              "never keeps your code, prompts or data.",
    # add
    "what": "One sentence about something you did, in your own words. Write only what you could explain in an "
            "interview.",
    "skills": "The tools, methods or topics you used, separated by commas. These become the skills on your CV.",
    "depth": "How deep you went. 'I used it' is fine. Choose higher levels only if you built, led, published or "
             "taught it. Honest levels make your CV believable.",
    "result": "A number you really measured, like 'setup time, 15, min'. cvprism never makes numbers up, so "
              "leave this empty if you don't have one.",
    "proof_link": "A public web link that shows the work: a paper, a code page, a video, a certificate. Lines "
                  "with links get a blue 'proof' link on your CV.",
    "project": "Group the achievement under one of your projects. Projects decide whether proof links are shown.",
    "not_code": "Tick this for papers, talks, field work, awards or teaching, anything that isn't software.",
    "polish": "Let the AI tidy the wording. It may only rephrase. It can't add claims, skills or numbers you "
              "didn't give.",
    # import
    "import_kind": "A LinkedIn data download (.zip) or an old CV. cvprism reads it once and keeps the lines as "
                   "achievements marked 'to review', because nobody has checked them yet.",
    "import_folder": "Got many old CVs? Choose the folder that holds them. Each file is read once. If you run it "
                     "again, files and lines it has already seen are skipped, so it costs nothing extra.",
    "import_ai": "Lets the AI read the file more carefully and find more achievements. Slower, and it needs an AI "
                 "set up. Without it, cvprism uses simple keyword matching.",
    "links": "Your public profiles. They appear at the top of every CV so employers can check you quickly.",
    # projects
    "visibility": "Public: the CV links to the exact work. Private: the skills still count and the CV says "
                  "'(private repository)'. Local only: the skills count with no label.",
    "project_name": "The name employers see on your CV, such as 'Flood forecasting assistant'.",
    "project_link": "Needed only for public projects: the web page or code page of the project.",
    # build
    "role_pick": "The kind of job you're applying for. cvprism picks your most relevant achievements for it.",
    "job_posting": "Paste the job advert. The CV is tailored to it, and you also get a list of what the job asks "
                   "for that your achievements don't show yet.",
    "formats": "PDF is best for sending. Word lets you edit by hand. Markdown is plain text.",
    "company": "The company you are applying to. It is used in the first and last lines of the letter.",
    "letter_to": "The person the letter is addressed to, if you know their name. Leave it empty for 'Dear Hiring Manager'.",
    "letter_job": "Paste the job advert, so the letter speaks to what the job needs. Skills it asks for that your achievements don't show are left out, and listed for you separately.",
    "build_ai": "Lets the AI write smoother lines. Honesty checks still remove anything your achievements can't "
                "back up.",
    # drive
    "drive_folder": "Choose your Google Drive folder (often 'My Drive'). cvprism makes a 'CV Prism' folder inside "
                    "it with your newest CVs, so you can open them on your phone.",
    "drive_formats": "Which CV files to keep in that folder.",
    "google_signin": "Google's own page opens. cvprism asks only to manage the files it creates (the CV Prism "
                     "folder): it can't see or change anything else in your Drive, and never sees your password.",
    "google_auto": "Uploads the changed files after every CV you build and every sync on this main computer.",
    "google_client": "Only if you want to use your own Google Cloud sign-in ID (a 'Desktop app' OAuth client). "
                     "Most people never need this.",
    # activity
    "github": "Your GitHub user names, if you have any. Separate several with commas.",
    "emails": "The e-mail addresses you use for git. They help count commits made on this computer, including "
              "work that never reaches GitHub.",
    # computers
    "sync_now": "Sends this computer's new achievements to the meeting folder and, on the main computer, collects "
                "everyone's. It also happens by itself every few minutes when the background helper runs.",
    "memory_size": "How much of your working life the memory holds: achievements, and the different skills in them.",
    "autostart": "A small helper that runs quietly when your computer starts. It notes new skills from your work "
                 "and syncs your computers every few minutes, so your memory never falls behind.",
    "ai_context": "A compact summary of your whole career, written for an AI to read: your jobs, skills, how they "
                  "grew, and each achievement with its proof. Paste it into any AI chat and ask for a CV, a cover "
                  "letter or advice.",
    "github_user": "The name in your GitHub address. In github.com/asha-verma it's 'asha-verma'. No account? "
                   "Creating one is free.",
    "portfolio_email": "Show your email address on the public page so people can contact you. It's off unless you "
                       "tick this. Your phone number and street address are never put on the page.",
    "update_check": "Once a day cvprism asks PyPI (where cvprism is published) for the newest version number. "
                    "Nothing about you or your career is sent.",
    "portfolio_publish": "Puts the page online at the main address of the free GitHub site you set up for the "
                         "verify page. Your verify page stays where it is. Untick to only make the folder.",
    "verify_folder": "The last part of your verify page's address, e.g. 'cv' makes asha-verma.github.io/cv. "
                     "The default is fine.",
    "publish": "Puts this CV's verify page on your site and adds the scan-to-verify QR code to the PDF. Your "
               "computer may ask you to sign in to GitHub the first time.",
    "proof_levels": "Public proof: a public link shows the work. Third-party confirmed: someone else, such as a "
                    "publisher, confirmed it. Captured: cvprism saw it happen on your computer. Self-reported: you "
                    "wrote it down, which is fine but the weakest kind of proof.",
    "connection": "How this computer reaches the meeting folder. Each choice is just a different kind of shared "
                  "folder.",
}


def tip(key: str) -> str:
    """A small '?' button that opens a plain-words pop-up. Uses the browser's popover: no script needed."""
    text = TIPS.get(key)
    if not text:
        return ""
    pid = f"tip-{key}-{next(_ids)}"
    return (f'<button type="button" class="tip" popovertarget="{pid}" aria-label="What does this mean?">?</button>'
            f'<span popover id="{pid}" class="tip-pop" role="tooltip">{_h(text)}</span>')


# ---- "What is this page for?" ------------------------------------------------------------------------------------

ABOUT: dict[str, str] = {
    "home": "Your starting point. The checklist below shows the next thing to do, one step at a time.",
    "memory": "cvprism's main job: a private, always-growing record of your real work, kept up to date on all your "
              "computers. Claude, ChatGPT, Gemini or any other AI can read it to write a CV or a cover letter, or to "
              "answer 'what have I done with X?'. A CV is just one thing made from it.",
    "add": "Write down one thing you did: a project, a result, a paper, a talk, a skill you used at work. These "
           "achievements are what your CVs are made from.",
    "import": "Start quickly from what you already have: an old CV, a whole folder of them, or your LinkedIn "
              "download. Add your profile links here too.",
    "projects": "Decide how each project appears on your CV: with public proof links, as private work, or with no "
                "label. Private work never loses its skills.",
    "cards": "Everything cvprism knows about your work. Each line on a CV points back to one of these.",
    "build": "Make a CV for a kind of job, or paste a job advert to tailor it. You get PDF and Word files, and "
             "reports that show what was checked.",
    "letter": "Write a cover letter from the same achievements as your CV. Every sentence is checked the same "
              "way: nothing your achievements can't show is claimed, and skills the job asks for that you "
              "can't prove yet are left out.",
    "drive": "Keep your newest CVs and your career context for AI in Google Drive, so they're on your phone and "
             "every computer. Sign in with Google (nothing to install), or use a Drive folder on this computer.",
    "activity": "One calendar of all your commits, from every GitHub account and every computer, counted once.",
    "watch": "Tell cvprism which folders hold your projects, so it notices new tools you start using.",
    "computers": "See which computer this is and how your computers share your achievements.",
    "help": "Plain answers to common questions, and the ideas cvprism is built on.",
    "verify": "Put a small QR code on every PDF CV. An employer scans it and sees your own web page listing each "
              "line's proof, and can confirm the file wasn't changed after you made it. It's free and takes about "
              "five minutes, once.",
    "updates": "Get the newest cvprism with one click. Your career memory, CVs and settings are kept: they are "
               "stored outside the app, so updating never touches them.",
    "portfolio": "One web page that shows all your work, grouped by project, with the proof behind each line, "
                 "the same as on your CV. Private work keeps its skills but not its code. Make it here, look at "
                 "it, and put it online with one tick.",
}


def about(page: str) -> str:
    text = ABOUT.get(page)
    if not text:
        return ""
    return (f"<aside class='about' aria-label='About this page'><b>What is this page for?</b> {_h(text)}"
            f"</aside>")


# ---- Getting started ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Step:
    title: str
    why: str
    href: str
    done: bool
    optional: bool = False


def checklist(s: dict) -> list[Step]:
    """Steps worked out from real data. Keys: achievements, links, projects, projects_unset, built, drive,
    is_hub."""
    if not s.get("is_hub"):
        return [
            Step("Connected to your main computer", "This computer passes what you do to your main computer.",
                 "/computers", bool(s.get("connected"))),
            Step("Turn on automatic updates", "This computer adds to your memory and syncs by itself.", "/memory",
                 bool(s.get("helper"))),
            Step("Add your first achievement", "Anything you did on this computer counts.", "/add",
                 s.get("achievements", 0) > 0),
        ]
    has = s.get("achievements", 0) > 0
    return [
        Step("Start your career memory", "Upload an old CV or your LinkedIn download, or add one achievement by hand.",
             "/import", has),
        Step("Turn on automatic updates", "Your memory keeps growing and every computer stays in sync by itself.",
             "/memory", bool(s.get("helper"))),
        Step("Add your profile links", "LinkedIn, GitHub, Google Scholar: shown at the top of every CV.",
             "/import#links", s.get("links", 0) > 0),
        Step("Say which projects are public", "Public work gets proof links; private work keeps its skills.",
             "/projects", has and s.get("projects_unset", 0) == 0),
        Step("Build your first CV", "Pick a kind of job or paste a job advert.", "/build", bool(s.get("built"))),
        Step("Keep a copy in Google Drive", "Your newest CVs on your phone and every computer.", "/drive",
             bool(s.get("drive")), optional=True),
    ]


def all_required_done(steps: list[Step]) -> bool:
    return all(st.done for st in steps if not st.optional)


def checklist_html(steps: list[Step]) -> str:
    done_n = sum(st.done for st in steps)
    finished = all_required_done(steps)
    items = []
    nxt = next((st for st in steps if not st.done), None)
    for i, st in enumerate(steps, 1):
        mark = "✓" if st.done else str(i)
        go = (f" <a class='go' href='{_h(st.href)}'>Do this now →</a>" if st is nxt else
              (f" <a class='open' href='{_h(st.href)}'>Open →</a>" if not st.done else ""))
        opt = " <span class='muted'>(optional)</span>" if st.optional else ""
        items.append(f"<li class='{'done' if st.done else 'todo'}{' next' if st is nxt else ''}'>"
                     f"<span class='num' aria-hidden='true'>{mark}</span><div><b>{_h(st.title)}</b>{opt}"
                     f"<span class='why'>{_h(st.why)}</span>{go}</div></li>")
    title = ("You're all set: every step is done" if finished else
             f"Getting started: {done_n} of {len(steps)} done")
    pct = round(100 * done_n / max(len(steps), 1))
    bar = (f"<span class='progress' role='progressbar' aria-valuenow='{pct}' aria-valuemin='0' aria-valuemax='100' "
           f"aria-label='{done_n} of {len(steps)} done'><i style='width:{pct}%'></i></span>")
    return (f"<details class='checklist'{'' if finished else ' open'}><summary>{_h(title)}{bar}</summary>"
            f"<ol>{''.join(items)}</ol></details>")


# ---- How your computers work together ----------------------------------------------------------------------------

def network_figure() -> str:
    """Main computer (indigo) ← shared meeting folder (amber) ← extra computers (teal)."""
    def box(x, y, w, colour, title, sub):
        return (f"<rect x='{x}' y='{y}' width='{w}' height='62' rx='10' fill='#fff' stroke='{colour}' "
                f"stroke-width='3'/><rect x='{x}' y='{y}' width='10' height='62' rx='5' fill='{colour}'/>"
                f"<text x='{x + 24}' y='{y + 27}' font-weight='700' fill='#1A2230'>{_h(title)}</text>"
                f"<text x='{x + 24}' y='{y + 47}' font-size='12.5' fill='#5A6577'>{_h(sub)}</text>")

    def arrow(x1, y1, x2, y2, colour):
        return (f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{colour}' stroke-width='2.5' "
                f"marker-end='url(#ah)'/>")

    return (
        "<svg class='netfig' viewBox='0 0 760 280' role='img' font-family='system-ui,Segoe UI,sans-serif' "
        "font-size='14' aria-labelledby='nf-t nf-d'><title id='nf-t'>How your computers work together</title>"
        "<desc id='nf-d'>Extra computers put their new achievements into a shared meeting folder. The main computer "
        "collects them from there, combines them and builds your CVs.</desc>"
        "<defs><marker id='ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' "
        "orient='auto-start-reverse'><path d='M0 0L10 5L0 10z' fill='#5A6577'/></marker></defs>"
        + box(10, 20, 220, EXTRA, "Extra computer", "e.g. office laptop")
        + box(10, 168, 220, EXTRA, "Extra computer", "e.g. lab workstation")
        + box(270, 94, 220, SHARED, "Shared meeting folder", "Google Drive, USB, GitHub…")
        + box(530, 94, 220, MAIN, "Main computer", "holds your career memory")
        + arrow(230, 51, 268, 112, EXTRA) + arrow(230, 199, 268, 140, EXTRA) + arrow(490, 125, 528, 125, MAIN)
        + "<text x='380' y='268' text-anchor='middle' font-size='12.5' fill='#5A6577'>Only short achievement notes "
          "travel. Never your files, code or data.</text></svg>")


NETWORK_STEPS = [
    "<b>Your main computer</b> (indigo) holds your whole career memory and makes your CVs. You have one.",
    "<b>Extra computers</b> (teal) are any other computers you work on. They note what you do there.",
    "<b>A shared meeting folder</b> (amber) connects them: a folder you already have, such as Google Drive, a "
    "private GitHub repository, a USB stick or Syncthing. There is no cvprism server and no account to create.",
    "Each extra computer only adds its own notes to its own corner of that folder, so two computers never "
    "overwrite each other. The main computer collects all the notes, removes duplicates and merges them.",
    "If a computer is offline, nothing is lost: its notes wait and travel the next time it can reach the folder.",
]


def network_html() -> str:
    lis = "".join(f"<li>{s}</li>" for s in NETWORK_STEPS)
    return f"<div class='panel wide'>{network_figure()}<ol class='plain'>{lis}</ol></div>"


# ---- FAQ ------------------------------------------------------------------------------------------------------

FAQ: list[tuple[str, str]] = [
    ("What is my career memory?",
     "A private, always-growing record of your real work: what you did, the skills you used, how deep you went and "
     "the proof. cvprism keeps it up to date on all your computers. It is the heart of cvprism: CVs, cover letters "
     "and AI answers are all made from it."),
    ("How do I use my career memory with Claude, ChatGPT or another AI?",
     "Open Career memory and press 'Copy for any AI'. Paste it into any AI chat and ask, for example, 'Write a CV for "
     "this job advert' or 'Which of my projects show leadership?'. People who use Claude Code or other AI tools can "
     "also connect cvprism directly, so the AI reads the newest memory itself."),
    ("Why keep it up to date all the time?",
     "Because you forget. A memory that grows a little every week remembers the small wins, the tools you picked "
     "up and when, so any CV you make later is complete and dated correctly, without a weekend of digging."),
    ("What is cvprism, in one sentence?",
     "A private, continuous memory of your real achievements that any AI can turn into CVs where every line can be "
     "checked."),
    ("Why does every line need proof?",
     "Employers now see many CVs polished by AI and trust them less. A line that links to the actual paper, code "
     "or certificate can be checked in seconds, so an honest candidate stands out instead of blending in."),
    ("Will cvprism invent achievements or numbers for me?",
     "No. Numbers are kept only if you typed them. The AI may rephrase a line, but an honesty check removes "
     "anything your achievements don't back up, and the CV comes with a list of what was removed and why."),
    ("My best work is private or confidential. Does it still count?",
     "Yes. Private work keeps every skill. The CV simply says '(private repository)' instead of showing a link, "
     "and work kept only on your computer shows no label at all."),
    ("What does the AI see?",
     "Only short summaries: which skills and methods were used. Never your files, code, prompts or data. "
     "Secrets such as passwords are removed before anything is sent. You can also switch the AI off and use "
     "cvprism without it."),
    ("Where is my data kept?",
     "On your own computers, in the folder you chose during setup. Nothing goes to a cvprism server, because "
     "there isn't one. A Google Drive copy is made only if you turn it on."),
    ("How do my computers work together?",
     "Through a shared meeting folder you already have. Extra computers drop their notes there; the main "
     "computer collects them. See the picture at the top of this page."),
    ("What do the proof badges mean?",
     "Public proof: a public link shows the work. Third-party confirmed: someone else confirmed it, such as a "
     "publisher. Captured: cvprism saw it happen on your computer. Self-reported: you wrote it down; that's fine, "
     "it's just the weakest kind of proof."),
    ("Where are my CVs saved?",
     "In the 'My CVs' folder inside your data folder, with plain names like the job title and date. The Build "
     "page also lets you download them straight away."),
    ("What if I make a mistake?",
     "Nothing is final. Add a corrected achievement, change a project's setting, or build the CV again. Old CVs "
     "are kept, so you can always compare."),
    ("Do I need to use a terminal?",
     "No. Everything in this app works with clicks. The terminal commands are there for people who like them."),
]


def faq_html() -> str:
    return "".join(f"<details class='faq'{' id=proof' if 'badges' in q else ''}><summary>{_h(q)}</summary>"
                   f"<p>{_h(a)}</p></details>" for q, a in FAQ)


def help_page() -> str:
    idea = ("<ol class='plain'><li><b>Your career memory grows every day.</b> cvprism notes the skills in your real work "
            "on every computer, plus what you add or import. Each entry keeps its date and its proof.</li>"
            "<li><b>It stays in sync.</b> All your computers feed one memory on your main computer, by themselves, every "
            "few minutes.</li><li><b>Any AI can use it.</b> Claude, ChatGPT, Gemini or a local model reads your memory to "
            "write a CV or a cover letter, or to answer questions about your work. Every line it writes can point back "
            "to the proof.</li></ol><p><a class='use' href='/memory'>Open your career memory</a></p>")
    return (f"<h1>Help</h1>{about('help')}<h2>The idea in one minute</h2>{idea}"
            f"<h2>How your computers work together</h2>{network_html()}"
            f"<h2>Questions and answers</h2>{faq_html()}"
            "<h2>Still stuck?</h2><p class='muted'>Every field has a small <b>?</b> next to it: click it for a "
            "plain explanation. The full handbook is at github.com/sayantanonfire/cvprism.</p>")
