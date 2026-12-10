"""Server-rendered pages for `cvprism app`. Every value is escaped with h().

Plain words only (see guide.py). The only script is /static/app.js, which makes "Browse…" fill a folder box
without a reload; every page also works without it. Colour code: main computer indigo, extra computers teal,
shared meeting folder amber.
"""
from __future__ import annotations

import html
from urllib.parse import quote, urlencode

from . import features, guide
from .guide import EXTRA, MAIN, SHARED, about, tip

CSS = """
:root{--paper:#EEF1F5;--ink:#1A2230;--muted:#5A6577;--line:#CDD3DC;--act:#3346C8;--ok:#1E7A6E;--err:#B3261E;
--field:#FFF;--link:#0052CC;--main:""" + MAIN + """;--extra:""" + EXTRA + """;--shared:""" + SHARED + """}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.spectrum{height:6px;background:linear-gradient(90deg,#3346C8 0 20%,#2A9D8F 20% 40%,#E9C46A 40% 60%,#F4A261 60% 80%,#E5533D 80%)}
header{background:#fff;border-bottom:1px solid var(--line)}
.bar{max-width:1100px;margin:0 auto;padding:10px 24px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.brand{font-weight:700;font-size:18px;color:var(--ink);text-decoration:none}
nav{display:flex;gap:14px;flex-wrap:wrap;align-items:center;flex:1}
nav a,nav summary{color:var(--muted);text-decoration:none;padding:6px 2px;border-bottom:2px solid transparent;cursor:pointer}
nav a[aria-current=page]{color:var(--ink);border-bottom-color:var(--act)}
nav details{position:relative}
nav summary{list-style:none}
nav summary::-webkit-details-marker{display:none}
nav details[open] .menu{display:flex}
nav .menu{display:none;position:absolute;z-index:5;top:34px;left:0;flex-direction:column;background:#fff;
border:1px solid var(--line);border-radius:8px;padding:6px 0;min-width:190px;box-shadow:0 6px 20px #1a22301f}
nav .menu a{padding:7px 14px;border:0}
nav .menu a:hover{background:#F2F4F8}
nav .help{margin-left:auto;font-weight:600;color:var(--act)}
.badge{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:600;padding:3px 10px;border-radius:99px;
color:#fff;text-decoration:none;white-space:nowrap}
.badge.main{background:var(--main)}.badge.extra{background:var(--extra)}.badge.shared{background:var(--shared)}
.dot{width:9px;height:9px;border-radius:50%;background:#fff;display:inline-block}
main{max-width:1040px;margin:0 auto;padding:30px 24px 72px}
h1{font-size:26px;line-height:1.25;margin:0 0 10px;font-weight:650}
h2{font-size:18px;margin:30px 0 10px}
.lede{color:var(--muted);margin:0 0 22px;max-width:70ch}
a{color:var(--link)}
.about{background:#fff;border:1px solid var(--line);border-left:4px solid var(--act);border-radius:0 8px 8px 0;
padding:10px 14px;margin:0 0 22px;max-width:760px}
.tip{margin:0 0 0 6px;padding:0;width:20px;height:20px;border-radius:50%;border:1px solid var(--act);background:#fff;
color:var(--act);font-size:12px;font-weight:700;line-height:18px;cursor:pointer;vertical-align:1px}
.tip:hover{background:var(--act);color:#fff}
.tip-pop{max-width:340px;border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fff;color:var(--ink);
font-weight:400;font-size:14px;line-height:1.5;box-shadow:0 10px 30px #1a223033;margin:auto}
.tip-pop::backdrop{background:#1a22300d}
.actions{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:8px 0 28px}
.action{display:block;background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px;color:var(--ink);text-decoration:none}
.action b{display:block;font-size:16px;margin-bottom:4px}
.action span{color:var(--muted);font-size:14px}
.action:hover{border-color:var(--act)}
.facts{display:flex;gap:28px;flex-wrap:wrap;margin:0 0 18px;color:var(--muted)}
.facts strong{color:var(--ink);font-size:20px;display:block}
form.card,.panel{background:#fff;border:1px solid var(--line);border-radius:10px;padding:20px 22px;max-width:760px}
.panel.wide{max-width:none}
label{display:block;font-weight:550;margin:14px 0 4px}
.hint{display:block;color:var(--muted);font-weight:400;font-size:13.5px}
input[type=text],input[type=url],select,textarea{width:100%;padding:9px 11px;border:1px solid var(--line);border-radius:6px;background:var(--field);font:inherit;color:inherit}
textarea{min-height:170px}
.row{display:grid;grid-template-columns:2fr 1fr 1fr;gap:10px}
.pick{display:flex;gap:8px}
.pick input{flex:1}
a.browse,a.use{display:inline-block;white-space:nowrap;background:#fff;border:1px solid var(--act);color:var(--act);
border-radius:6px;padding:8px 14px;text-decoration:none;font-weight:600}
a.browse:hover{background:#EEF0FB}
a.use{background:var(--act);color:#fff;margin:0 0 12px}
.check{display:flex;gap:8px;align-items:flex-start;font-weight:400}
button{margin-top:20px;background:var(--act);color:#fff;border:0;border-radius:6px;padding:10px 18px;font:inherit;font-weight:600;cursor:pointer}
button.small{margin:0;padding:6px 12px;font-size:14px}
a.button{display:inline-block;background:var(--act);color:#fff;border-radius:6px;padding:10px 18px;font-weight:600;text-decoration:none}
button.ghost{background:#fff;color:var(--err);border:1px solid var(--line)}
:focus-visible{outline:3px solid #9AA8F0;outline-offset:2px}
.msg{border-left:4px solid var(--ok);background:#E7F4F1;padding:10px 14px;margin:0 0 22px;border-radius:0 6px 6px 0;max-width:760px}
.msg.err{border-left-color:var(--err);background:#FBEAE9}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:8px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid #E3E7ED;vertical-align:top}
th{font-weight:600;background:#F6F8FB}
td form{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
td select,td input[type=url]{width:auto;min-width:130px}
.lvl-public{color:var(--ok);font-weight:600}
.muted{color:var(--muted)}
.downloads{display:flex;gap:12px;flex-wrap:wrap;margin:6px 0 24px}
.downloads a{background:var(--act);color:#fff;text-decoration:none;padding:10px 16px;border-radius:6px;font-weight:600}
.letter p{max-width:68ch;line-height:1.6;margin:0 0 14px}
pre{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px 16px;white-space:pre-wrap;font-size:13.5px;max-width:900px}
.checklist{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 20px;margin:0 0 26px;max-width:760px}
.checklist summary{font-weight:650;font-size:17px;cursor:pointer}
.checklist ol{list-style:none;padding:0;margin:12px 0 0}
.checklist li{display:flex;gap:14px;padding:10px 0;border-top:1px solid #E9ECF1}
.checklist .num{flex:none;width:28px;height:28px;border-radius:50%;border:2px solid var(--line);display:grid;place-items:center;
font-weight:700;color:var(--muted)}
.checklist li.done .num{background:var(--ok);border-color:var(--ok);color:#fff}
.checklist li.done b{color:var(--muted);text-decoration:line-through}
.checklist li.next .num{border-color:var(--act);color:var(--act)}
.checklist .why{display:block;color:var(--muted);font-size:14px}
.checklist a.go{display:inline-block;margin-top:6px;background:var(--act);color:#fff;text-decoration:none;padding:6px 12px;border-radius:6px;font-weight:600;font-size:14px}
.netfig{width:100%;max-width:760px;height:auto;display:block}
ol.plain{max-width:760px;padding-left:20px}
ol.plain li{margin:6px 0}
.faq{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 16px;margin:0 0 8px;max-width:760px}
.faq summary{font-weight:600;cursor:pointer}
.faq p{margin:8px 0 2px;color:var(--ink)}
.browser{display:grid;grid-template-columns:220px 1fr;gap:18px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}
.browser ul{list-style:none;margin:0;padding:0}
.browser li a{display:block;padding:6px 8px;border-radius:6px;text-decoration:none;color:var(--ink)}
.browser li a:hover{background:#EEF0FB}
.places{border-right:1px solid var(--line);padding-right:12px}
.here{word-break:break-all}
.devices{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:8px 0 18px}
.conn-folder,.conn-repo{display:none}
.li-hint{display:none}
form:has(#kind option[value=linkedin]:checked) .li-hint{display:block}
form:has(select.conn-kind option[value=gdrive]:checked) .conn-folder,
form:has(select.conn-kind option[value=syncthing]:checked) .conn-folder,
form:has(select.conn-kind option[value=git]:checked) .conn-repo{display:block}
.device{background:#fff;border:1px solid var(--line);border-left:8px solid var(--extra);border-radius:10px;padding:12px 14px}
.device.main{border-left-color:var(--main)}.device.shared{border-left-color:var(--shared)}
.device b{display:block}
.mem{display:block;background:#fff;border:1px solid var(--line);border-left:8px solid var(--main);border-radius:12px;
padding:14px 18px;margin:0 0 10px;max-width:760px;color:var(--ink);text-decoration:none}
.mem:hover{border-color:var(--main)}
.mem-title{display:block;font-weight:700;font-size:17px;color:var(--main)}
.mem-facts{color:var(--muted)}
.update-bar{background:#EEF0FB;border-bottom:1px solid var(--line);padding:8px 20px;font-size:14.5px;text-align:center}
.update-bar a{font-weight:650;margin-left:6px}
.warn{background:#FFF6E0;border-left:4px solid var(--shared);padding:8px 12px;border-radius:0 6px 6px 0;max-width:760px;margin:0 0 14px}
.ok{color:var(--ok);margin:0 0 18px}
.device .muted{font-size:13.5px}
@media (max-width:640px){.row{grid-template-columns:1fr}.browser{grid-template-columns:1fr}.places{border:0}}
"""

DEPTHS = [("1", "I used it"), ("2", "I applied it in real work"), ("3", "I built something with it"),
          ("4", "I led it / it's in production"), ("5", "I published or taught it")]
LEVEL_TEXT = {"public": "Public proof", "confirmed": "Third-party confirmed", "captured": "Captured",
              "self-reported": "Self-reported"}
CONNECTIONS = {"gdrive": "Google Drive (or OneDrive, Dropbox) folder", "git": "Private GitHub repository",
               "usb": "USB stick", "syncthing": "Syncthing folder", "local": "Folder on this computer"}


def h(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def role_badge(role: str | None) -> str:
    if role == "hub":
        return "<a class='badge main' href='/computers' title='Your CVs are made here'><span class='dot'></span>Main computer</a>"
    if role == "spoke":
        return "<a class='badge extra' href='/computers' title='Sends your work to the main computer'><span class='dot'></span>Extra computer</a>"
    return ""


def layout(title: str, active: str, body: str, role: str | None = None, cfg: dict | None = None,
           csrf: str = "") -> bytes:
    def link(f):
        return f'<a href="{f.path}"{" aria-current=page" if f.path == active else ""}>{h(f.title)}</a>'

    main = "".join(link(f) for f in features.menu(cfg, "main"))
    more_items = features.menu(cfg, "more")
    more = (f"<details><summary>More ▾</summary><div class='menu'>{''.join(link(f) for f in more_items)}</div>"
            f"</details>") if more_items else ""
    from .. import update

    new = update.available(cfg) if cfg else None
    bar = (f"<div class='update-bar' role='status'>cvprism {h(new)} is available (you have {h(update.__version__)})."
           f"<a href='/updates'>Update now</a></div>" if new and active != "/updates" else "")
    helpl = "".join(f'<a class="help" href="{f.path}"{" aria-current=page" if f.path == active else ""}>? {h(f.title)}</a>'
                    for f in features.menu(cfg, "help"))
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'><meta name='csrf' content='{h(csrf)}'>"
            f"<title>{h(title)} · cvprism</title><style>{CSS}</style>"
            f"<script src='/static/app.js' defer></script></head><body><div class='spectrum' aria-hidden='true'></div>"
            f"<header><div class='bar'><a class='brand' href='/'>cvprism</a>{role_badge(role)}"
            f"<nav aria-label='Main'>{main}{more}{helpl}</nav></div></header>{bar}<main>{body}</main></body></html>"
            ).encode("utf-8")


def message(text: str | None, error: bool = False) -> str:
    if not text:
        return ""
    return f"<p class='msg{' err' if error else ''}' role='{'alert' if error else 'status'}'>{h(text)}</p>"


def folder_field(fid: str, label: str, value: str, back: str, *, tip_key: str = "", hint: str = "",
                 title: str = "Choose a folder", append: bool = False, name: str | None = None) -> str:
    """A folder box with a Browse… button. With the script the system folder window opens and fills the box;
    without it the link opens the in-page folder browser."""
    href = "/folders?" + urlencode({"field": name or fid, "back": back, "path": value or ""})
    hint_html = f"<span class='hint'>{h(hint)}</span>" if hint else ""
    return (f"<label for='{h(fid)}'>{h(label)}{tip(tip_key)}{hint_html}</label>"
            f"<div class='pick'><input type='text' id='{h(fid)}' name='{h(name or fid)}' value='{h(value)}'>"
            f"<a class='browse' href='{h(href)}' data-browse='{h(fid)}' data-title='{h(title)}'"
            f"{' data-append=1' if append else ''}>Browse…</a></div>")


# ---- pages ---------------------------------------------------------------------------------------------------

def memory_panel(hl: dict) -> str:
    from .memory import ago

    warn = (f"<p class='warn'>⚠ {h(hl['warnings'][0])} <a href='/memory'>Fix it</a></p>" if hl["warnings"] else
            "<p class='ok'>✓ Up to date and growing.</p>")
    return (f"<a class='mem' href='/memory'><span class='mem-title'>Your career memory</span>"
            f"<span class='mem-facts'><b>{hl['achievements']}</b> achievements · <b>{hl['skills']}</b> skills · "
            f"<b>+{hl['added_30d']}</b> in the last 30 days · last synced {h(ago(hl['last_sync_days']))}</span>"
            f"</a>{warn}")


def home(name: str, role: str, counts: dict, projects: int, last_build: str | None, steps: list,
         hl: dict | None = None) -> str:
    total = sum(counts.values())
    facts = (f"<div class='facts'><div><strong>{total}</strong>achievements</div>"
             f"<div><strong>{counts.get('public', 0)}</strong>with public proof</div>"
             f"<div><strong>{projects}</strong>projects</div>"
             f"<div><strong>{h(last_build or 'none yet')}</strong>last CV</div></div>")
    who = f"Welcome, {h(name)}" if name and name != "Your Name" else "Welcome"
    where = ("This is your <b style='color:var(--main)'>main computer</b>: your whole career memory lives here, and "
             "your CVs are made from it." if role == "hub" else
             "This is an <b style='color:var(--extra)'>extra computer</b>: it adds what you do here to your career "
             "memory on your main computer.")
    tiles = [("/memory", "Career memory", "See it grow, keep it in sync, and use it with any AI."),
             ("/add", "Add achievement", "A paper, a talk, field work, a result, a skill you used."),
             ("/import", "Import", "An old CV, a folder of them, or your LinkedIn download.")]
    if role == "hub":
        tiles += [("/projects", "Projects", "Choose which work gets public proof links."),
                  ("/build", "Build a CV", "For a kind of job, or tailored to a job advert.")]
    tiles += [("/computers", "My computers", "How your computers share your achievements."),
              ("/help", "Help", "Plain answers and the ideas behind cvprism.")]
    acts = "".join(f"<a class='action' href='{p}'><b>{h(t)}</b><span>{h(s)}</span></a>" for p, t, s in tiles)
    if not total:
        facts = ""
    if guide.all_required_done(steps):
        rest = f"{guide.checklist_html(steps)}<h2>What would you like to do?</h2><div class='actions'>{acts}</div>"
    else:  # while getting started, one clear path: the checklist
        rest = (f"{guide.checklist_html(steps)}<p class='muted'>New here? <a href='/help'>Read how cvprism works</a> "
                f"(two minutes).</p>")
    mem = memory_panel(hl) if hl and hl["achievements"] else ""
    if mem:
        facts = ""
    return f"<h1>{who}</h1><p class='lede'>{where} Everything stays on your own computers.</p>{mem}{facts}{rest}"


def add_form(projects: list[dict], values: dict | None = None, msg: str = "", error: bool = False) -> str:
    v = values or {}
    opts = "<option value=''>No project</option>" + "".join(
        f"<option value='{h(p['ctx'])}'{' selected' if v.get('project') == p['ctx'] else ''}>{h(p.get('display') or p['ctx'])}</option>"
        for p in projects)
    depth = "".join(f"<option value='{k}'{' selected' if str(v.get('depth', '2')) == k else ''}>{h(t)}</option>"
                    for k, t in DEPTHS)
    return f"""<h1>Add an achievement</h1>{about('add')}{message(msg, error)}
<form class="card" method="post" action="/add"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="what">What did you do?{tip('what')}<span class="hint">One sentence, e.g. "Calibrated a 2D flood model for the Hooghly estuary".</span></label>
<input type="text" id="what" name="what" required value="{h(v.get('what'))}">
<label for="skill">Skills you used{tip('skills')}<span class="hint">Separate with commas, e.g. "HEC-RAS, model calibration".</span></label>
<input type="text" id="skill" name="skill" value="{h(v.get('skill'))}">
<label for="depth">How deep did you go?{tip('depth')}</label><select id="depth" name="depth">{depth}</select>
<label>A result you measured, if any{tip('result')}<span class="hint">e.g. "setup time", "15", "min". Leave empty if there isn't one.</span></label>
<div class="row"><input type="text" name="result_metric" aria-label="What you measured" placeholder="what you measured" value="{h(v.get('result_metric'))}">
<input type="text" name="result_value" aria-label="Number" placeholder="number" value="{h(v.get('result_value'))}">
<input type="text" name="result_unit" aria-label="Unit" placeholder="unit" value="{h(v.get('result_unit'))}"></div>
<label for="link">Proof link{tip('proof_link')}<span class="hint">Optional: a public https:// link to a paper, code, video or certificate.</span></label>
<input type="url" id="link" name="link" value="{h(v.get('link'))}">
<label for="project">Project{tip('project')}</label><select id="project" name="project">{opts}</select>
<label class="check"><input type="checkbox" name="work"{' checked' if v.get('work') else ''}> This isn't software (paper, talk, field work, award, teaching){tip('not_code')}</label>
<label class="check"><input type="checkbox" name="use_ai"{' checked' if v.get('use_ai') else ''}> Let the AI tidy the wording (it can't add claims or numbers){tip('polish')}</label>
<button type="submit">Save achievement</button></form>"""


def import_form(msg: str = "", error: bool = False, links: dict | None = None, folder: str = "") -> str:
    links = links or {}
    link_rows = "".join(
        f"<label for='{k}'>{t}</label><input type='url' id='{k}' name='{k}' value='{h(links.get(t, ''))}' placeholder='https://'>"
        for k, t in (("linkedin", "LinkedIn"), ("scholar", "Google Scholar"), ("github", "GitHub"), ("orcid", "ORCID"),
                     ("website", "Website")))
    return f"""<h1>Import what you already have</h1>{about('import')}{message(msg, error)}
<h2>One file</h2>
<form class="card" method="post" action="/import" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="kind">What are you uploading?{tip('import_kind')}</label>
<select id="kind" name="kind"><option value="cv">An old CV (.docx, .pdf, .md or .txt)</option>
<option value="linkedin">LinkedIn download (.zip)</option></select>
<label for="file">File<span class="hint li-hint">Get it from LinkedIn: Me → Settings → Data privacy → Get a copy of your data.</span></label>
<input type="file" id="file" name="file" required>
<label class="check"><input type="checkbox" name="use_ai"> Let the AI read it more carefully (slower){tip('import_ai')}</label>
<button type="submit">Import this file</button></form>
<h2>A whole folder of old CVs</h2>
<form class="card" method="post" action="/import-folder"><input type="hidden" name="csrf" value="{{csrf}}">
{folder_field('folder', 'Folder with your old CVs', folder, '/import', tip_key='import_folder',
              hint='Every .docx, .pdf, .md and .txt inside is read, oldest first.', title='Choose the folder with your old CVs')}
<label class="check"><input type="checkbox" name="use_ai"> Let the AI read them more carefully (slower){tip('import_ai')}</label>
<button type="submit">Import the folder</button></form>
<h2 id="links">Your profile links{tip('links')}</h2><p class="muted">Shown at the top of every CV. Leave a box empty to remove that link.</p>
<form class="card" method="post" action="/links"><input type="hidden" name="csrf" value="{{csrf}}">
{link_rows}<button type="submit">Save links</button></form>"""


def projects_page(projects: list[dict], is_hub: bool, msg: str = "", error: bool = False) -> str:
    if not is_hub:
        return ("<h1>Projects</h1>" + about("projects") +
                "<p class='panel'>Project settings live on your <b style='color:var(--main)'>main computer</b>.</p>")
    rows = []
    for p in projects:
        vis = p.get("visibility", "local")
        sel = "".join(f"<option value='{k}'{' selected' if vis == k else ''}>{t}</option>"
                      for k, t in (("public", "Public: show proof links"), ("private", "Private: skills only"),
                                   ("local", "Local only: no label")))
        rows.append(f"<tr><td><b>{h(p.get('display') or p['ctx'])}</b></td>"
                    f"<td><form method='post' action='/projects'><input type='hidden' name='csrf' value='{{csrf}}'>"
                    f"<input type='hidden' name='ctx' value='{h(p['ctx'])}'>"
                    f"<select name='visibility' aria-label='How it appears'>{sel}</select>"
                    f"<input type='url' name='url' aria-label='Project link' placeholder='https://…' value='{h(p.get('url'))}'>"
                    f"<button class='small' type='submit'>Save</button></form></td></tr>")
    table = ("<table><thead><tr><th>Project</th><th>How it appears on your CV" + tip("visibility") + "</th></tr></thead><tbody>"
             + "".join(rows) + "</tbody></table>") if rows else "<p class='muted'>No projects yet. Add one below.</p>"
    return f"""<h1>Projects</h1>{about('projects')}{message(msg, error)}{table}
<h2>Add a project</h2>
<form class="card" method="post" action="/projects"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="display">Project name{tip('project_name')}<span class="hint">As employers should see it, e.g. "Flood forecasting assistant".</span></label>
<input type="text" id="display" name="display" required>
<label for="visibility">How it appears on your CV{tip('visibility')}</label><select id="visibility" name="visibility">
<option value="private">Private: skills only</option><option value="public">Public: show proof links</option><option value="local">Local only: no label</option></select>
<label for="url">Link{tip('project_link')}<span class="hint">Only for public projects.</span></label><input type="url" id="url" name="url" placeholder="https://github.com/you/project">
<button type="submit">Add project</button></form>"""


def _month(t: str) -> str:
    from datetime import datetime

    try:
        return datetime.strptime(t[:7], "%Y-%m").strftime("%b %Y")
    except ValueError:
        return t[:10]


def cards_page(rows: list[dict]) -> str:
    if not rows:
        return ("<h1>My achievements</h1>" + about("cards") +
                "<p class='panel'>Nothing yet. <a href='/import'>Import an old CV</a> or "
                "<a href='/add'>add your first achievement</a>.</p>")
    body = "".join(
        f"<tr><td>{h(r['txt'])}</td><td>{h(', '.join(r['s']))}</td>"
        f"<td class='lvl-{h(r['level'])}'>{h(LEVEL_TEXT.get(r['level'], r['level']))}</td>"
        f"<td class='muted' style='white-space:nowrap'>{h(_month(r['t']))}</td></tr>" for r in rows)
    return (f"<h1>My achievements</h1>{about('cards')}<p class='muted'>The {len(rows)} most recent.</p>"
            f"<table><thead><tr><th>What you did</th><th>Skills</th><th>Proof{tip('proof_levels')}</th><th>When</th></tr>"
            f"</thead><tbody>{body}</tbody></table>")


def build_form(roles: list[tuple[str, str]], is_hub: bool, msg: str = "", error: bool = False,
               achievements: int | None = None, verify_url: str | None = None) -> str:
    if is_hub and achievements == 0:
        return ("<h1>Build a CV</h1>" + about("build") +
                "<div class='panel'><b>First, tell cvprism what you've done.</b><p>Your CV is made only from your "
                "achievements, and there aren't any yet. The quickest start is an old CV.</p>"
                "<p><a class='use' href='/import'>Import an old CV</a> &nbsp; or &nbsp; "
                "<a href='/add'>add one achievement by hand</a></p></div>")
    if not is_hub:
        return ("<h1>Build a CV</h1>" + about("build") +
                "<p class='panel'>CVs are made on your <b style='color:var(--main)'>main computer</b>. What you do here "
                "is passed to it automatically. <a href='/computers'>How does this work?</a></p>")
    opts = "<option value=''>Choose a kind of job…</option>" + "".join(
        f"<option value='{h(rid)}'>{h(title)}</option>" for rid, title in roles)
    fmts = "".join(f"<label class='check'><input type='checkbox' name='formats' value='{k}' checked> {t}</label>"
                   for k, t in (("pdf", "PDF"), ("docx", "Word"), ("md", "Markdown")))
    verify_box = (f"<label class='check'><input type='checkbox' name='publish' checked> Publish a verify page and add "
                  f"the scan-to-verify QR code ({h(verify_url)}){tip('publish')}</label>" if verify_url else
                  "<p class='muted'>Want a scan-to-verify QR code on your PDF? <a href='/verify'>Set it up once</a> "
                  "(about five minutes, free).</p>")
    return f"""<h1>Build a CV</h1>{about('build')}{message(msg, error)}
<form class="card" method="post" action="/build"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="role">Kind of job{tip('role_pick')}</label><select id="role" name="role">{opts}</select>
<label for="jd">…or paste a job advert{tip('job_posting')}<span class="hint">The CV is tailored to it, and you see what it asks for that your achievements don't show yet.</span></label>
<textarea id="jd" name="jd"></textarea>
<label>Files to make{tip('formats')}</label>{fmts}
<label class="check"><input type="checkbox" name="use_ai" checked> Let the AI write the lines (honesty checks still apply){tip('build_ai')}</label>
{verify_box}
<button type="submit">Build my CV</button></form>"""


def letter_form(roles: list[tuple[str, str]], is_hub: bool, msg: str = "", error: bool = False,
                achievements: int | None = None) -> str:
    if not is_hub:
        return ("<h1>Cover letter</h1>" + about("letter") +
                "<p class='panel'>Cover letters are made on your <b style='color:var(--main)'>main computer</b>, "
                "which holds all your achievements. <a href='/computers'>How does this work?</a></p>")
    if achievements == 0:
        return ("<h1>Cover letter</h1>" + about("letter") +
                "<div class='panel'><b>First, tell cvprism what you've done.</b><p>A letter is made only from your "
                "achievements, and there aren't any yet.</p><p><a class='use' href='/import'>Import an old CV</a>"
                "</p></div>")
    opts = "<option value=''>Choose a kind of job…</option>" + "".join(
        f"<option value='{h(rid)}'>{h(title)}</option>" for rid, title in roles)
    return f"""<h1>Cover letter</h1>{about('letter')}{message(msg, error)}
<form class="card" method="post" action="/letter"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="role">Kind of job{tip('role_pick')}</label><select id="role" name="role">{opts}</select>
<label for="jd">…or paste the job advert{tip('letter_job')}</label>
<textarea id="jd" name="jd"></textarea>
<label for="company">Company{tip('company')}</label><input id="company" name="company" autocomplete="organization">
<label for="to">Addressed to{tip('letter_to')}<span class="hint">Optional, e.g. Dr Priya Rao</span></label>
<input id="to" name="to">
<label class="check"><input type="checkbox" name="use_ai" checked> Let the AI write it (honesty checks still apply){tip('build_ai')}</label>
<button type="submit">Write my cover letter</button></form>"""


def letter_result(rel_dir: str, files: list[str], text: str, log: list[str], reports: dict[str, str]) -> str:
    names = {"letter.docx": "Download Word", "letter.txt": "Download text", "letter.md": "Download Markdown"}
    dl = "".join(f'<a href="/download/{quote(rel_dir + "/" + f)}">{names[f]}</a>' for f in files if f in names)
    rep = "".join(f"<details class='faq'><summary>{h(REPORT_TITLES.get(title, title))}</summary><pre>{h(body)}</pre>"
                  f"</details>" for title, body in reports.items() if body)
    paras = "".join(f"<p>{h(p).replace(chr(10), '<br>')}</p>" for p in text.strip().split("\n\n"))
    note = next((x for x in log if x.startswith("sentences:")), "")
    saved = next((x.split(": ", 1)[1] for x in log if x.startswith("latest copy: ")), None)
    where = f"<p class='panel'>Also saved with a clear name in <b>My CVs</b>: {h(saved)}</p>" if saved else ""
    return (f"<h1>Your cover letter is ready</h1><p class='lede'>Read it, make it yours, then download it. "
            f"{h(note.replace('sentences:', 'Sentences:'))}.</p><div class='downloads'>{dl}</div>{where}"
            f"<article class='card letter'>{paras}</article>"
            f"<h2>What was checked</h2><p class='muted'>Open each report to see how the letter was checked.</p>{rep}")


REPORT_TITLES = {"ATS read-back": "Can job-application software read it? (ATS check)",
                 "Gap report": "What the job asks for that your achievements don't show yet",
                 "Writing quality": "Writing quality",
                 "Removed claims": "Lines left out because their proof was too weak",
                 "Evidence": "Which achievement each sentence comes from"}


def build_result(rel_dir: str, files: list[str], log: list[str], reports: dict[str, str]) -> str:
    names = {"cv.pdf": "Download PDF", "cv.docx": "Download Word", "cv.md": "Download Markdown"}
    dl = "".join(f'<a href="/download/{quote(rel_dir + "/" + f)}">{names[f]}</a>' for f in files if f in names)
    rep = "".join(f"<details class='faq'><summary>{h(REPORT_TITLES.get(title, title))}</summary><pre>{h(text)}</pre></details>"
                  for title, text in reports.items() if text)
    saved = next((x.split(": ", 1)[1] for x in log if x.startswith("latest copy: ")), None)
    where = f"<p class='panel'>Also saved with a clear name in <b>My CVs</b>: {h(saved)}</p>" if saved else ""
    cloud = next((x for x in log if "file(s) changed" in x), None)
    if cloud:
        where += f"<p class='muted'>Google Drive folder updated: {h(cloud)}</p>"
    return (f"<h1>Your CV is ready</h1><p class='lede'>{h(plain_summary(log))}</p>{verify_note(log)}<div class='downloads'>{dl}</div>"
            f"{where}<h2>What was checked</h2><p class='muted'>Open each report to see how the CV was checked.</p>{rep}")


def verify_note(log: list[str]) -> str:
    bad = next((x for x in log if x.startswith("verify page not published:")), None)
    good = next((x for x in log if x.startswith("published verify page:")), None)
    if bad:
        from .verifypage import plain_error

        return ("<p class='warn'>⚠ Your CV is ready, but its verify page wasn't published: "
                f"{h(plain_error(bad.split(':', 1)[1]))}. <a href='/verify'>Verify page & QR code</a></p>")
    if good:
        url = good.split(":", 1)[1].strip()
        return (f"<p class='ok'>✓ Verify page published: <a href='{h(url)}'>{h(url)}</a>. The QR code on your PDF "
                f"opens it (new pages can take a minute or two to appear).</p>")
    return ""


def plain_summary(log: list[str]) -> str:
    """The build log in everyday words: pages and whether job-application software can read it."""
    import re

    out = []
    for line in log:
        m = re.match(r"pdf: (\d+) page", line)
        if m:
            out.append(f"{m.group(1)} page{'s' if m.group(1) != '1' else ''}")
        m = re.match(r"ATS check: (\d+)/(\d+) passed", line)
        if m:
            ok = m.group(1) == m.group(2)
            out.append("job-application software can read it" if ok else
                       f"job-application software may struggle with it ({m.group(1)} of {m.group(2)} checks passed)")
    return (" · ".join(out) or "Done") + "."


def _folder_value(path: str) -> str:
    p = path.rstrip("\\/")
    return p[: -len("CV Prism")].rstrip("\\/") if p.endswith("CV Prism") else p


def google_box(g: dict) -> str:
    """Sign in with Google: the CV Prism folder without Google Drive for desktop."""
    if g.get("email") is not None:
        who = h(g["email"] or "your Google account")
        link = (f" <a href='{h(g['link'])}' target='_blank' rel='noopener'>Open it in Drive</a>" if g.get("link") else "")
        last = f"<br><span class='muted'>Last upload: {h(g['last'])}</span>" if g.get("last") else ""
        body = (f"<div class='panel'><b>✓ Signed in as {who}.</b> Your CV Prism folder is in its Drive.{link}{last}"
                f"<form method='post' action='/drive'><input type='hidden' name='csrf' value='{{csrf}}'>"
                f"<input type='hidden' name='action' value='google_upload'><button type='submit'>Upload now</button></form>"
                f"<form method='post' action='/drive'><input type='hidden' name='csrf' value='{{csrf}}'>"
                f"<input type='hidden' name='action' value='google_auto'>"
                f"<label class='check'><input type='checkbox' name='auto'{' checked' if g.get('auto') else ''}> "
                f"Keep it up to date automatically{tip('google_auto')}</label>"
                f"<button class='small ghost' type='submit'>Save</button></form>"
                f"<form method='post' action='/drive'><input type='hidden' name='csrf' value='{{csrf}}'>"
                f"<input type='hidden' name='action' value='google_signout'>"
                f"<button class='small ghost' type='submit'>Sign out</button></form></div>")
    elif g.get("ready"):
        body = ("<p><a class='button' href='/google/signin'>Sign in with Google</a>" + tip("google_signin") + "</p>"
                "<p class='muted'>Works on any computer: no Google Drive app needed.</p>")
    else:
        body = ("<p class='panel'>Google sign-in isn't switched on in this copy of cvprism yet. Use a Drive folder on "
                "this computer below, or add your own Google sign-in ID under <b>Advanced</b>.</p>")
    adv = ("<details class='faq'><summary>Advanced: use my own Google sign-in ID</summary>"
           "<form class='card' method='post' action='/drive'><input type='hidden' name='csrf' value='{csrf}'>"
           "<input type='hidden' name='action' value='google_client'>"
           f"<label for='gid'>Client ID{tip('google_client')}</label><input type='text' id='gid' name='client_id' "
           "placeholder='…apps.googleusercontent.com'>"
           "<label for='gsec'>Client secret</label><input type='text' id='gsec' name='client_secret'>"
           "<button type='submit'>Save</button></form>"
           "<p class='muted'>How to make one: see <a href='https://sayantanonfire.github.io/cvprism/guide/google-sign-in-setup/' "
           "target='_blank' rel='noopener'>Google sign-in setup</a>.</p></details>")
    return f"<h2>Sign in with Google (recommended)</h2>{body}{adv}"


def drive_page(current: str | None, found: list[str], formats: list[str], is_hub: bool, status: str = "",
               msg: str = "", error: bool = False, prefill: str = "", google: dict | None = None) -> str:
    intro = "<h1>Google Drive</h1>" + about("drive")
    if not is_hub:
        return intro + ("<p class='panel'>This folder is filled by your <b style='color:var(--main)'>main computer</b>, "
                        "which has all your achievements. Set it up there.</p>")
    suggest = prefill or current or (found[0] if found else "")
    hint = ("Found on this computer: " + ", ".join(found)) if found else (
        "Google Drive for desktop wasn't found. Install it from google.com/drive/download, or pick any synced "
        "folder (OneDrive, Dropbox).")
    fm = "".join(f"<label class='check'><input type='checkbox' name='formats' value='{k}'"
                 f"{' checked' if k in formats else ''}> {t}</label>"
                 for k, t in (("pdf", "PDF"), ("docx", "Word"), ("md", "Markdown")))
    now = (f"<div class='panel'><b>Current folder:</b> {h(current)}<br><span class='muted'>{h(status)}</span>"
           f"<form method='post' action='/drive'><input type='hidden' name='csrf' value='{{csrf}}'>"
           f"<input type='hidden' name='action' value='update'><button type='submit'>Update now</button></form>"
           f"<form method='post' action='/drive'><input type='hidden' name='csrf' value='{{csrf}}'>"
           f"<input type='hidden' name='action' value='off'><button class='small ghost' type='submit'>"
           f"Stop using this folder</button></form></div>"
           if current else "")
    return f"""{intro}{message(msg, error)}{google_box(google or {})}
<h2>Or: a Drive folder on this computer</h2>
<p class="muted">If Google Drive for desktop (or OneDrive, Dropbox) is installed here, cvprism can keep the CV Prism
folder inside it instead.</p>{now}
<h3>{'Change the folder' if current else 'Choose the folder'}</h3>
<form class="card" method="post" action="/drive"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="set">
{folder_field('folder', 'Your cloud folder (Google Drive, OneDrive or Dropbox)', _folder_value(suggest) if suggest else '', '/drive', tip_key='drive_folder',
              hint=hint, title='Choose your Google Drive folder')}
<label>CV files to keep there{tip('drive_formats')}</label>{fm}
<button type="submit">Use this folder</button></form>"""


def activity_page(svg: str | None, summary: str, sources: list[str], github: list[str], emails: list[str],
                  is_hub: bool, msg: str = "", error: bool = False) -> str:
    cal = (f"<div class='panel wide' style='overflow-x:auto'>{svg}</div>"
           f"<p class='muted'>{h(summary)}<br>Sources: {h(', '.join(sources))}</p>" if svg else
           "<p class='panel'>No commits recorded yet. Add your accounts below.</p>")
    gh_hint = "Separate several with commas, e.g. your office and personal accounts."
    if not is_hub:
        gh_hint += " GitHub accounts are read by your main computer: add them there too."
    return f"""<h1>Commit activity</h1>{about('activity')}
{message(msg, error)}{cal if is_hub else ''}
<h2>Accounts</h2>
<form class="card" method="post" action="/activity"><input type="hidden" name="csrf" value="{{csrf}}">
<label for="github">GitHub user names{tip('github')}<span class="hint">{h(gh_hint)}</span></label>
<input type="text" id="github" name="github" value="{h(', '.join(github))}">
<label for="emails">E-mails you use for git{tip('emails')}<span class="hint">Your main git e-mail is always included.</span></label>
<input type="text" id="emails" name="emails" value="{h(', '.join(emails))}">
<button type="submit">Save and update</button></form>
<p class="muted">Private work on GitHub is counted only if you turn on "Include private contributions on my
profile" in your GitHub settings.</p>"""


def watch_page(paths: list[str], msg: str = "", error: bool = False, prefill: str = "") -> str:
    rows = "".join(
        f"<tr><td>{h(p)}</td><td><form method='post' action='/watch'><input type='hidden' name='csrf' value='{{csrf}}'>"
        f"<input type='hidden' name='action' value='remove'><input type='hidden' name='folder' value='{h(p)}'>"
        f"<button class='small ghost' type='submit'>Stop watching</button></form></td></tr>" for p in paths)
    table = (f"<table><thead><tr><th>Folder</th><th></th></tr></thead><tbody>{rows}</tbody></table>" if paths else
             "<p class='panel'>No folders yet. Add the folder where you keep your projects.</p>")
    return f"""<h1>Folders to watch</h1>{about('watch')}{message(msg, error)}{table}
<h2>Add a folder</h2>
<form class="card" method="post" action="/watch"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="add">
{folder_field('folder', 'Project folder', prefill, '/watch', tip_key='watch', title='Choose a project folder')}
<button type="submit">Watch this folder</button></form>
<p class="muted">The background helper picks up changes the next time it starts (for example after a restart).</p>"""


def computers_page(*, role: str, name: str, connections: list[dict], devices: list[dict], msg: str = "",
                   error: bool = False, prefill: str = "", log: list[str] | None = None) -> str:
    is_hub = role == "hub"
    me = (f"<div class='device {'main' if is_hub else ''}'><b>{h(name)} (this computer)</b>"
          f"<span class='muted'>{'Main computer: keeps your full history and makes CVs' if is_hub else 'Extra computer: passes your work on'}</span></div>")
    conns = "".join(
        f"<div class='device shared'><b>{h(CONNECTIONS.get(c['kind'], c['kind']))}</b>"
        f"<span class='muted'>{h(c['detail'])}<br>{'✓ reachable' if c['ok'] else '✗ not reachable right now'}"
        f"{'<br>Main computer: <b>' + h(c['main']) + '</b>' if c.get('main') and not is_hub else ''}</span>"
        f"<form method='post' action='/computers'><input type='hidden' name='csrf' value='{{csrf}}'>"
        f"<input type='hidden' name='action' value='remove'><input type='hidden' name='name' value='{h(c.get('name', ''))}'>"
        f"<button class='small ghost' type='submit' style='margin-top:8px'>Remove</button></form></div>"
        for c in connections) or ("<div class='device shared'><b>No shared meeting folder yet</b><span class='muted'>"
                                  "Only needed if you use more than one computer.</span></div>")
    others = "".join(
        f"<div class='device'><b>{h(d['name'])}</b><span class='muted'>Extra computer · last seen {h(d['last'])}</span></div>"
        for d in devices)
    seen = (f"<h2>Computers your main computer has heard from</h2><div class='devices'>{others}</div>"
            if is_hub and devices else "")
    logs = f"<pre>{h(chr(10).join(log))}</pre>" if log else ""
    sync = ("<form method='post' action='/computers'><input type='hidden' name='csrf' value='{csrf}'>"
            "<input type='hidden' name='action' value='sync'><button type='submit' style='margin-top:0'>Sync now</button>"
            f"{tip('sync_now')}</form>") if connections or is_hub else ""
    if is_hub:
        how = """<ol class='plain'>
<li>Below, add a shared meeting folder that both computers can reach, for example your Google Drive folder. cvprism prepares it straight away.</li>
<li>On the other computer, install cvprism (double-click <code>start.bat</code> on Windows or <code>start.sh</code> on Mac/Linux).</li>
<li>In its setup, choose <b style='color:var(--extra)'>An extra computer</b> and pick <b>the same shared folder</b> (for Google Drive: the same folder inside your Drive, even if Drive has a different drive letter on that computer).</li>
<li>That's it. Each computer syncs by itself every few minutes; you can also press <b>Sync now</b> on either one.</li></ol>
<p class='muted'>Picked the wrong folder? Add the right one below, then press <b>Remove</b> on the wrong one.</p>"""
    else:
        how = """<p>This computer passes your achievements to your <b style='color:var(--main)'>main computer</b> through
the shared meeting folder above. Press <b>Sync now</b> to send them straight away.</p>
<p class='muted'>Picked the wrong folder? Add the right one below, then press <b>Remove</b> on the wrong one.</p>"""
    opts = "".join(f"<option value='{k}'>{h(t)}</option>" for k, t in CONNECTIONS.items() if k != "local")
    add = f"""<h2>{'Add another shared meeting folder' if connections else 'Add a shared meeting folder'}{tip('connection')}</h2>
<form class="card" method="post" action="/computers"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="add">
<label for="kind">Kind</label><select id="kind" name="kind" class="conn-kind">{opts}</select>
<div class="conn-folder">{folder_field('folder', 'The shared folder', prefill, '/computers', tip_key='meeting_folder',
              hint='Pick the same folder on every computer.', title='Choose the shared meeting folder')}</div>
<div class="conn-repo"><label for="repo">Repository address<span class="hint">A private repository, e.g. https://github.com/you/cvprism-sync</span></label>
<input type="text" id="repo" name="repo" placeholder="https://github.com/you/cvprism-sync"></div>
<button type="submit">Add and sync</button></form>"""
    return f"""<h1>My computers</h1>{about('computers')}{message(msg, error)}
<div class='devices'>{me}{conns}</div>
{sync}{logs}{seen}
<h2>How your computers work together</h2>{guide.network_html()}
<h2>{'Connect another computer' if is_hub else 'How this computer is connected'}</h2>{how}
{f"<details class='faq'><summary>Add another shared meeting folder</summary>{add}</details>" if connections else add}"""


def folders_page(path: str, field: str, back: str) -> str:
    from .folders import browser_html

    return browser_html(path, field=field, back=back, href=lambda q: "/folders?" + q)


def memory_page(hl: dict, ctx_text: str, ctx_tokens: int, size: str, is_hub: bool, msg: str = "",
                error: bool = False) -> str:
    from .memory import SIZE_TEXT, STALE_DAYS, ago

    def fact(big, small, tipk=""):
        return f"<div class='device main'><b style='font-size:22px'>{h(big)}</b><span class='muted'>{h(small)}{tip(tipk) if tipk else ''}</span></div>"

    facts = (fact(hl["achievements"], "achievements", "memory_size") + fact(hl["skills"], "different skills")
             + fact(f"+{hl['added_30d']}", "added in the last 30 days")
             + fact(ago(hl["last_added_days"], "nothing yet"), "last added"))
    sync_ok = hl["last_sync_days"] is not None and hl["last_sync_days"] < STALE_DAYS
    helper = ("<div class='device'><b>✓ Automatic updates are on</b><span class='muted'>The helper notes new skills "
              "from your work and syncs every few minutes.</span></div>" if hl["helper_running"] else
              "<div class='device shared'><b>Automatic updates are off</b>"
              "<span class='muted'>Turn them on so your memory grows by itself and your computers stay in sync."
              f"{tip('autostart')}</span><form method='post' action='/memory'><input type='hidden' name='csrf' "
              "value='{csrf}'><input type='hidden' name='action' value='autostart'>"
              "<button class='small' type='submit' style='margin-top:8px'>Turn on automatic updates</button></form></div>")
    syncbox = (f"<div class='device {'' if sync_ok else 'shared'}'><b>{'✓ ' if sync_ok else ''}Last synced "
               f"{h(ago(hl['last_sync_days']))}</b><span class='muted'>"
               + ("Your computers share achievements through the meeting folder." if hl["connected"] else
                  "Only this computer so far. <a href='/computers'>Add another computer</a>")
               + "</span>" + ("<form method='post' action='/computers'><input type='hidden' name='csrf' value='{csrf}'>"
                              "<input type='hidden' name='action' value='sync'><button class='small' type='submit' "
                              "style='margin-top:8px'>Sync now</button></form>" if hl["connected"] or is_hub else "")
               + "</div>")
    warns = "".join(f"<p class='warn'>⚠ {h(w)}</p>" for w in hl["warnings"])
    opts = "".join(f"<option value='{k}'{' selected' if k == size else ''}>{h(t)}</option>" for k, t in SIZE_TEXT.items())
    use = (f"""<h2>Use it with any AI{tip('ai_context')}</h2>
<p class="muted">Copy this into Claude, ChatGPT, Gemini or any other AI, then ask for what you need, for example
<i>"Write a one-page CV for the job advert below"</i> or <i>"Which of my projects show leadership?"</i>. It is
rebuilt from your newest memory every time you open this page.</p>
<form class="card wide" method="get" action="/memory" style="max-width:none">
<label for="size">How much to include</label><div class="pick"><select id="size" name="size">{opts}</select>
<button class="small" type="submit">Show</button></div>
<label for="ctx">Your career context <span class="hint">about {ctx_tokens:,} tokens</span></label>
<textarea id="ctx" readonly style="min-height:260px;font:13px/1.5 ui-monospace,Consolas,monospace">{h(ctx_text)}</textarea>
<div class="downloads" style="margin-top:12px"><a href="#" data-copy="ctx">Copy for any AI</a>
<a href="/memory/download?size={h(size)}">Download as a file</a></div></form>""" if hl["achievements"] else
           "<p class='panel'>Your memory is empty. <a href='/import'>Import an old CV</a> or "
           "<a href='/add'>add an achievement</a> to start it.</p>")
    keep = """<h2>How your memory stays up to date</h2><ol class='plain'>
<li><b>By itself</b>, once automatic updates are on: skills from your Claude Code sessions, your git commits and the project folders you watch.</li>
<li><b>From you</b>: achievements you add, and old CVs or LinkedIn data you import.</li>
<li><b>From all your computers</b>: each one syncs through the shared meeting folder every few minutes, so the main computer always holds the whole story. <a href='/computers'>My computers</a></li></ol>"""
    return (f"<h1>Your career memory</h1>{about('memory')}{message(msg, error)}{warns}"
            f"<div class='devices'>{facts}</div><div class='devices'>{helper}{syncbox}</div>{use}{keep}")


def verify_page(cur: dict | None, qr_svg: str, username: str, msg: str = "", error: bool = False) -> str:
    from urllib.parse import quote as q

    u = (cur or {}).get("github_user") or username
    site = f"{u}.github.io" if u else "YOUR-NAME.github.io"
    new_repo = f"https://github.com/new?name={q(site)}&visibility=public" if u else "https://github.com/new"
    status = (f"<div class='devices'><div class='device main'><b>Your QR code points to</b>"
              f"<span class='muted'><a href='{h(cur['url'])}'>{h(cur['url'])}</a><br>It's added to every PDF you build. "
              f"Tick 'Publish a verify page' on Build a CV to update the page.</span>"
              f"<form method='post' action='/verify'><input type='hidden' name='csrf' value='{{csrf}}'>"
              f"<input type='hidden' name='action' value='check'><button class='small' type='submit' style='margin-top:8px'>"
              f"Check the site</button></form></div><div class='panel' style='text-align:center'>{qr_svg}<br><span class='muted'>Scan me to test</span>"
              f"</div></div>" if cur else "")
    off = ("<form method='post' action='/verify'><input type='hidden' name='csrf' value='{csrf}'>"
           "<input type='hidden' name='action' value='off'><button class='small ghost' type='submit'>Turn off the QR "
           "code</button></form>" if cur else "")
    return f"""<h1>Verify page & QR code</h1>{about('verify')}{message(msg, error)}{status}
<h2>{'Change the set-up' if cur else 'Set it up in three steps'}</h2>
<ol class='plain'>
<li><b>Have a GitHub account.</b> No account? <a href="https://github.com/signup">Create one free</a>.</li>
<li><b>Create your free site:</b> a <b>public</b> repository named exactly <code>{h(site)}</code>.
<a href="{h(new_repo)}">Open GitHub with the name filled in</a>, tick <i>Add a README file</i>, then press
<i>Create repository</i>. GitHub turns the site on by itself.</li>
<li><b>Type your user name below</b> and press <i>Save and check</i>.</li></ol>
<form class="card" method="post" action="/verify"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="save">
<label for="username">GitHub user name{tip('github_user')}</label>
<input type="text" id="username" name="username" value="{h(u)}" placeholder="e.g. asha-verma" required>
<label for="folder">Page name{tip('verify_folder')}</label>
<input type="text" id="folder" name="folder" value="{h((cur or {}).get('path') or 'cv')}">
<button type="submit">Save and check</button></form>
{off}
<p class="muted">What an employer sees: your name, each CV line with its proof link, and a fingerprint that shows the
file is exactly the one you built. It proves the file wasn't changed; the proof links back up the claims.</p>"""


def updates_page(current: str, info: dict, how: str, auto: bool, msg: str = "", error: bool = False,
                 restarting: bool = False) -> str:
    from .. import update

    if restarting:
        return (f"<h1>cvprism is restarting</h1>{message(msg)}<p class='lede'>The new version opens in a new window "
                f"and a new browser tab in a few seconds. You can close this tab and the old cvprism window.</p>")
    latest = info.get("latest")
    when = (info.get("checked") or "")[:16].replace("T", " ")
    if latest and update.newer(latest, current):
        state = (f"<div class='panel'><b>cvprism {h(latest)} is available.</b> You have {h(current)}.<br>"
                 f"<a href='{update.RELEASES}' target='_blank' rel='noopener'>What's new</a></div>")
        if how == "dev":
            act = ("<p class='muted'>This is a developer copy of cvprism, so update it with <code>git pull</code> "
                   "in its folder.</p>")
        else:
            act = ("<form method='post' action='/updates'><input type='hidden' name='csrf' value='{csrf}'>"
                   "<input type='hidden' name='action' value='install'><button type='submit'>Update now</button>"
                   "<span class='muted'> Takes about a minute. cvprism restarts by itself.</span></form>")
    else:
        state = (f"<div class='panel'><b>✓ You have the newest version ({h(current)}).</b>"
                 f"{'<br><span class=muted>Last checked ' + h(when) + ' (UTC)</span>' if when else ''}</div>")
        act = ""
    err = f"<p class='warn'>⚠ {h(info['error'])}</p>" if info.get("error") and not msg else ""
    last = info.get("last_result") or {}
    if last and not last.get("ok") and not msg:
        err += (f"<p class='warn'>⚠ The last update didn't finish, so cvprism stayed on {h(last.get('version'))}. "
                f"You can try again. Details: {h((last.get('error') or '')[-200:])}</p>")
    return f"""<h1>Updates</h1>{about('updates')}{message(msg, error)}{err}{state}{act}
<form method="post" action="/updates"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="check"><button class="ghost" type="submit">Check now</button></form>
<h2>Settings</h2>
<form class="card" method="post" action="/updates"><input type="hidden" name="csrf" value="{{csrf}}">
<input type="hidden" name="action" value="settings">
<label class="check"><input type="checkbox" name="auto"{' checked' if auto else ''}> Check for a new version once a day{tip('update_check')}</label>
<button type="submit">Save</button></form>
<p class="muted">This copy of cvprism is {h(update.KIND_TEXT.get(how, how))}.</p>"""


def help_page() -> str:
    return guide.help_page()


def portfolio_page(is_hub: bool, built: bool, folder: str, site: str, can_publish: bool, email_on: bool,
                   msg: str = "", error: bool = False) -> str:
    intro = "<h1>Web portfolio</h1>" + about("portfolio")
    if not is_hub:
        return intro + ("<p class='panel'>Your portfolio is made on your <b style='color:var(--main)'>main "
                        "computer</b>, which has all your achievements. Make it there.</p>")
    view = (f"<div class='panel'><b>Your portfolio is built.</b> <a href='/portfolio/view/index.html' "
            f"target='_blank' rel='noopener'>Open it</a><br><span class='muted'>Folder: {h(folder)}</span></div>"
            if built else "")
    if can_publish:
        pub = (f"<label class='check'><input type='checkbox' name='publish'> Put it online at "
               f"{h(site)}{tip('portfolio_publish')}</label>")
    else:
        pub = ("<p class='muted'>To put it online, first set up your <a href='/verify'>Verify page &amp; QR "
               "code</a>: the portfolio uses the same free site.</p>")
    return f"""{intro}{message(msg, error)}{view}
<form class="card" method="post" action="/portfolio"><input type="hidden" name="csrf" value="{{csrf}}">
<label class='check'><input type='checkbox' name='email'{' checked' if email_on else ''}> Show my email address{tip('portfolio_email')}</label>
{pub}
<button type="submit">{'Build again' if built else 'Build my portfolio'}</button></form>"""
