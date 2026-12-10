"""cvprism command-line interface."""
from __future__ import annotations

import json
import os
import platform
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import List, Optional

import typer

from . import __version__, config, llm, paths, vault, yamlio
from .capture.manual import LogError, log_entry
from .novelty.counters import Counters
from .setup import wizard
from .sync.outbox import Outbox

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Turn everyday work across many computers into evidence-backed, role-specific CVs.",
)


def _fail(msg: str, code: int = 1) -> None:
    typer.echo(f"error: {msg}", err=False)
    raise typer.Exit(code)


def _cfg() -> dict:
    try:
        return config.load_device()
    except config.NotInitialised as e:
        _fail(str(e))


@app.callback(invoke_without_command=True)
def _main(version: bool = typer.Option(False, "--version", help="Show version and exit.")) -> None:
    # Pipes and redirects on Windows default to a legacy code page that can't encode "→" or accents;
    # interactive consoles already use Unicode, so only non-terminal streams are switched to UTF-8.
    for stream in (sys.stdout, sys.stderr):
        try:
            if not stream.isatty() and (stream.encoding or "").lower().replace("-", "") != "utf8":
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass
    if version:
        typer.echo(f"cvprism {__version__}")
        raise typer.Exit()


@app.command()
def init(
    name: Optional[str] = typer.Option(None, help="Device name, e.g. office-01."),
    role: Optional[str] = typer.Option(None, help="hub or spoke."),
    vault_path: Optional[Path] = typer.Option(None, "--vault", help="Vault folder (hub) or synced vault folder (spoke)."),
    adapter: List[str] = typer.Option([], "--adapter", "-a",
                                      help="Sync transport (repeatable): git:<url>, gdrive:<folder>, usb, "
                                           "syncthing:<folder>, local:<folder>."),
    watch: List[str] = typer.Option([], "--watch", help="Project folder to watch (repeatable)."),
    no_claude: bool = typer.Option(False, "--no-claude-capture", help="Disable Claude Code session capture."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Non-interactive; requires --name, --role, --vault."),
    force: bool = typer.Option(False, help="Redo setup on an already configured device."),
    web: bool = typer.Option(False, "--web", help="Use a setup page in your browser instead of the terminal."),
) -> None:
    """First-run setup: device name, hub or spoke, vault location, watch paths."""
    if web:
        from .setup import web as webwiz

        if paths.device_file().exists() and not force:
            _fail(f"This device is already set up ({paths.device_file()}). Use --force to redo setup.")
        cfg = webwiz.run(force=force)
        if not cfg:
            _fail("Setup was not completed.")
        typer.echo(f"Ready. This is your {'main' if cfg['role'] == 'hub' else 'extra'} computer.")
        typer.echo("Open the app any time with:  cvprism app   (or double-click start.bat / start.sh)")
        return
    try:
        if yes:
            if not (name and role and (vault_path or adapter)):
                _fail("--yes needs --name, --role and --vault (hub) or --adapter (spoke)")
            cfg = wizard.configure(name=name, role=role, vault_path=vault_path, adapters=adapter, watch_paths=watch,
                                   claude_session=not no_claude, force=force)
        else:
            if paths.device_file().exists() and not force:
                _fail(f"This device is already set up ({paths.device_file()}). Use --force to redo setup.")
            cfg = wizard.interactive()
    except wizard.SetupError as e:
        _fail(str(e))
    typer.echo(f"\nReady. Device {cfg['device_id']} is a {cfg['role']}.")
    typer.echo(f"Config: {paths.device_file()}")
    typer.echo('Try:  cvprism log --raw "Built X with Y" --skill y --depth 3')


@app.command()
def log(
    text: str = typer.Argument(..., help="One line describing what you did."),
    skill: List[str] = typer.Option([], "--skill", "-s", help="Skill name (repeatable)."),
    depth: Optional[int] = typer.Option(None, "--depth", "-d", min=1, max=5,
                                        help="1 used, 2 applied, 3 built, 4 led/production, 5 authored/taught."),
    result: Optional[str] = typer.Option(None, "--result", "-r", help="metric:value:unit[:up|down|abs]"),
    work: bool = typer.Option(False, "--work", help="Non-code achievement (paper, talk, field work, award)."),
    ctx: Optional[str] = typer.Option(None, "--project", help="Project alias (mapped to a display name in profile.yaml)."),
    raw: bool = typer.Option(False, "--raw", help="Skip Claude; store your words as-is."),
    link: List[str] = typer.Option([], "--link", help="Public proof URL, e.g. a DOI, PyPI page or video (repeatable)."),
    when: Optional[str] = typer.Option(None, "--when", help="When the work happened: YYYY, YYYY-MM or YYYY-MM-DD."),
) -> None:
    """Record an achievement manually."""
    import os

    if os.environ.get("CVPRISM_EXTRACTING"):
        return  # never capture from inside an extraction session
    cfg = _cfg()
    try:
        res = log_entry(text, cfg=cfg, skills=skill, depth=depth, result=result, work=work, ctx=ctx, raw=raw,
                        links=link, when=when)
    except LogError as e:
        _fail(str(e))
    for m in res.messages:
        typer.echo(m)


@app.command()
def status() -> None:
    """Show this device's capture and sync state."""
    cfg = _cfg()
    ob = Outbox(paths.outbox_dir(), cfg["device_id"])
    cards = list(ob.iter_cards())
    kinds = Counter(c["k"] for c in cards)
    flagged = sum(1 for c in cards if "needs_metric" in c.get("flags", []))
    counters = Counters(paths.counters_file()).data
    typer.echo(f"device:          {cfg['device_id']} ({cfg['role']})")
    typer.echo(f"vault id:        {cfg['vault_id']}")
    typer.echo(f"cards in outbox: {len(cards)}  " + "  ".join(f"{k}={n}" for k, n in sorted(kinds.items())))
    typer.echo(f"needs metric:    {flagged}")
    typer.echo(f"month files:     {', '.join(p.name for p in ob.files()) or '-'}")
    if counters:
        top = sorted(counters.items(), key=lambda kv: -kv[1]["n"])[:5]
        typer.echo("top repeats:     " + ", ".join(f"{k}×{v['n']}" for k, v in top))
    from .sync.engine import adapters_for

    for a in adapters_for(cfg, include_disabled=True):
        on = next((s.get("enabled") for s in cfg["adapters"] if (s.get("name") or s["type"]) == a.name), False)
        try:
            reach = "reachable" if a.available() else "unreachable"
        except Exception:  # noqa: BLE001
            reach = "unreachable"
        backlog = a.backlog(ob)
        where = a.spec.get("path") or a.spec.get("remote") or a.spec.get("volume_marker") or ""
        typer.echo(f"adapter:         {a.name} [{'on' if on else 'off'}, {reach}, backlog {backlog} file(s)] {where}")
    from .capture.queue import Queue
    from .install import claude as cc
    from .install import githooks

    jobs = Queue(paths.queue_dir()).pending()
    waiting = [j for j in jobs if j.get("attempts")]
    typer.echo(f"queued jobs:     {len(jobs)}" + (f"  (retrying: {len(waiting)}, last error: "
                                                 f"{waiting[-1]['last_error']})" if waiting else ""))
    try:
        hook = "installed" if cc.installed() else "not installed"
    except cc.InstallError as e:
        hook = f"settings unreadable ({e})"
    typer.echo(f"claude hook:     {hook}")
    typer.echo(f"git hooks:       {'installed' if githooks.installed() else 'not installed'}")


def _hook_argv() -> list[str]:
    """argv for the hook entry point: the installed cvprism-hook script, else `python -m`."""
    exe_dir = Path(sys.executable).parent
    for name in ("cvprism-hook.exe", "cvprism-hook"):
        if (exe_dir / name).exists():
            return [str(exe_dir / name)]
    return [sys.executable, "-m", "cvprism.capture.hookentry"]


@app.command()
def install(
    no_claude: bool = typer.Option(False, "--no-claude", help="Skip the Claude Code SessionEnd hook."),
    no_git: bool = typer.Option(False, "--no-git", help="Skip the global git hook dispatcher."),
    no_skills: bool = typer.Option(False, "--no-skills", help="Skip installing /cv-log and /cv-build skills."),
    no_service: bool = typer.Option(False, "--no-service", help="Skip the background agent at login."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would change, change nothing."),
) -> None:
    """Register capture hooks, skills and the background agent (all reversible with `cvprism uninstall`)."""
    from .install import claude as cc
    from .install import githooks, service

    cfg = _cfg()
    argv = _hook_argv()
    cap = cfg.get("capture") or {}
    steps = []
    if not no_claude and (cap.get("claude_session") or {}).get("enabled", True):
        steps.append(("Claude Code SessionEnd hook in " + str(cc.claude_dir() / "settings.json"),
                      lambda: cc.install_hook(argv)))
    if not no_skills:
        steps.append(("skills /cv-log and /cv-build in " + str(cc.claude_dir() / "skills"), cc.install_skills))
    if not no_git and (cap.get("git") or {}).get("enabled", True):
        steps.append((f"git: global core.hooksPath -> {githooks.hooks_dir()} (chains repo-local hooks)",
                      lambda: githooks.install(argv)))
    if not no_service:
        actions = service.plan(service.current_os(), service.default_argv())
        desc = "; ".join(f"write {a.path}" if a.kind == "write" else " ".join(a.cmd[:4]) for a in actions)
        steps.append((f"background agent at login: {desc}", lambda: typer.echo("\n".join(service.execute(actions)))))
    for label, fn in steps:
        if dry_run:
            typer.echo(f"would install: {label}")
            continue
        try:
            fn()
            typer.echo(f"installed: {label}")
        except Exception as e:  # noqa: BLE001
            typer.echo(f"FAILED: {label}: {e}")
    if not dry_run and not no_git:
        from .install import githooks as gh

        roots = ((cap.get("watcher") or {}).get("paths")) or []
        bypass = gh.repos_overriding_hooks([Path(r) for r in roots]) if roots else []
        for r in bypass:
            typer.echo(f"note: {r} sets its own core.hooksPath (e.g. husky); its commits are not captured")


@app.command()
def uninstall(
    no_service: bool = typer.Option(False, "--no-service", help="Leave the login agent registration alone."),
) -> None:
    """Remove hooks, skills and the login agent, restoring previous settings. Data is kept."""
    from .install import claude as cc
    from .install import githooks, service

    for label, fn in [("Claude Code hook", cc.uninstall_hook), ("skills", cc.uninstall_skills),
                      ("git hooks", githooks.uninstall)]:
        try:
            fn()
            typer.echo(f"removed: {label}")
        except Exception as e:  # noqa: BLE001
            typer.echo(f"FAILED: {label}: {e}")
    if not no_service:
        typer.echo("\n".join(service.execute(service.unplan(service.current_os()))))
    typer.echo(f"Your data is untouched in {paths.home()}")


@app.command()
def worker() -> None:
    """Process queued capture jobs once (the agent does this automatically)."""
    from .capture.worker import run_once

    stats = run_once(_cfg())
    typer.echo(" ".join(f"{k}={v}" for k, v in stats.items()))


def _usb_mount_events(cfg: dict, seen: dict) -> bool:
    """True when a configured USB drop-box has just appeared (SYNC.md scheduling: flush on mount)."""
    from .sync.adapters import make_adapter

    fired = False
    for spec in cfg.get("adapters", []):
        if spec["type"] != "usb" or not spec.get("enabled"):
            continue
        a = make_adapter(spec, device_id=cfg["device_id"], vault_id=cfg["vault_id"],
                         state_dir=paths.home() / "state" / "transports")
        try:
            now = a.available()
        except Exception:  # noqa: BLE001
            now = False
        if now and not seen.get(a.name):
            fired = True
        seen[a.name] = now
    return fired


@app.command()
def agent(
    interval: int = typer.Option(30, help="Seconds between queue drains."),
    iterations: int = typer.Option(0, help="Stop after N iterations (0 = run forever)."),
) -> None:
    """Background capture agent: folder watcher + queue worker. Started at login by `cvprism install`."""
    import threading

    from .capture.watcher import SignalScanner, run_observer
    from .capture.worker import run_once
    from .lock import AlreadyRunning, single_instance

    cfg = _cfg()
    try:
        with single_instance(paths.home() / "agent.lock"):
            stop = threading.Event()
            w = (cfg.get("capture") or {}).get("watcher") or {}
            t = None
            if w.get("enabled") and w.get("paths"):
                scanner = SignalScanner(w["paths"], w.get("ignore") or [])
                if not scanner.state:
                    scanner.baseline()
                t = threading.Thread(target=run_observer, args=(scanner, int(w.get("debounce_s", 60)), stop),
                                     daemon=True)
                t.start()
            import time as _time

            from .sync.engine import sync as _sync

            n = 0
            restart = False
            usb_seen: dict = {}
            last_sync = 0.0
            try:
                while True:
                    try:
                        cur = config.load_device()
                        run_once(cur)
                        every = min([int(a.get("interval_s", 900)) for a in cur["adapters"]] or [900])
                        if _usb_mount_events(cur, usb_seen) or _time.monotonic() - last_sync >= every:
                            _sync(cur)
                            last_sync = _time.monotonic()
                    except Exception as e:  # noqa: BLE001 - the agent must survive bad jobs
                        paths.logs_dir().mkdir(parents=True, exist_ok=True)
                        with (paths.logs_dir() / "agent.log").open("a", encoding="utf-8") as f:
                            f.write(f"{type(e).__name__}: {e}\n")
                    n += 1
                    if iterations and n >= iterations:
                        break
                    if update_changed():
                        restart = True  # cvprism was updated: start again on the new code
                        break
                    stop.wait(interval)
            finally:
                stop.set()
                if t:
                    t.join(timeout=5)
    except AlreadyRunning:
        typer.echo("cvprism agent is already running")
        return
    if restart:
        from .app.memory import _spawn

        _spawn()


def update_changed() -> bool:
    """True when the cvprism code on disk is a different version from the one running (after an update)."""
    from . import __version__ as running
    from .update import on_disk_version

    now = on_disk_version()
    return now is not None and now != running


@app.command("update")
def update_cmd(
    check_only: bool = typer.Option(False, "--check", help="Only say whether a new version is available."),
) -> None:
    """Get the newest cvprism. Your career data and settings are kept."""
    from . import update

    try:
        cfg = config.load_device()
    except config.NotInitialised:
        cfg = None
    try:
        info = update.check(cfg, force=True)
    except update.UpdateError as e:
        _fail(str(e))
    latest = info.get("latest")
    if not update.newer(latest):
        typer.echo(f"You have the newest version ({update.__version__}).")
        return
    typer.echo(f"cvprism {latest} is available (you have {update.__version__}).")
    if check_only:
        typer.echo("Run `cvprism update` to install it, or use More → Updates in the app.")
        return
    try:
        if os.name == "nt" and update.kind() == "pip":
            # Windows keeps this running cvprism.exe locked: a helper updates it once this command ends.
            update.start_helper(latest, detach=False)
            typer.echo("Updating in a moment, right after this command ends. Wait for "
                       f"'cvprism updated to {latest}.' below, then reopen cvprism.")
            return
        msg, _mode = update.install(cfg)
    except update.UpdateError as e:
        _fail(str(e))
    typer.echo(msg)
    typer.echo("Close and reopen cvprism to use the new version.")


@app.command()
def doctor() -> None:
    """Check the environment and configuration."""
    ok = True

    def line(good: bool, label: str, detail: str = "") -> None:
        nonlocal ok
        ok = ok and good
        typer.echo(f"[{'ok' if good else '!!'}] {label}{': ' + detail if detail else ''}")

    py_ok = sys.version_info >= (3, 10)
    line(py_ok, "python", f"{platform.python_version()} ({sys.executable})")
    ver = llm.claude_version()
    line(ver is not None, "claude cli", ver or "not found; auto-extraction disabled, `cvprism log --raw` still works")
    line(shutil.which("git") is not None, "git", shutil.which("git") or "not found (git capture/adapter unavailable)")
    try:
        cfg = config.load_device()
        line(True, "device config", str(paths.device_file()))
    except Exception as e:  # noqa: BLE001 - doctor reports everything
        line(False, "device config", str(e))
        raise typer.Exit(1)
    from .sync.engine import adapters_for

    for a in adapters_for(cfg):
        try:
            ok_a = a.available()
            detail = "reachable, vault matches" if ok_a else "not reachable now (cards wait in the outbox)"
        except Exception as e:  # noqa: BLE001
            ok_a, detail = False, str(e)
        line(ok_a, f"adapter {a.name} ({a.kind})", detail)
    if not ok:
        raise typer.Exit(1)


@app.command()
def show(n: int = typer.Option(10, help="How many recent cards.")) -> None:
    """Pretty-print the most recent cards from this device."""
    cfg = _cfg()
    cards = sorted(Outbox(paths.outbox_dir(), cfg["device_id"]).iter_cards(), key=lambda c: c["t"])[-n:]
    for c in cards:
        r = c.get("r")
        rtxt = f"  [{r['m']}: {r['val']}{r['unit']}]" if r else ""
        typer.echo(f"{c['t'][:10]}  {c['id']}  d{c['d']}  {','.join(c['s'])}{rtxt}\n    {c['txt']}")


@app.command()
def build(
    role: Optional[str] = typer.Option(None, "--role", "-r", help="Role profile id (vault/roles or a starter)."),
    jd: Optional[str] = typer.Option(None, "--jd", help="Job description file or URL to tailor to."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Use card text directly; no Claude call."),
    fmt: Optional[str] = typer.Option(None, "--format", "-f", help="Comma list: pdf,docx,md (default: role outputs)."),
    out: Optional[Path] = typer.Option(None, "--out", help="Output root (default: vault/build/<role>/)."),
    check_links: bool = typer.Option(False, "--check-links", help="Open every proof link; drop dead ones."),
    publish: bool = typer.Option(False, "--publish", help="Publish the verify page (profile.yaml `verify:`)."),
    sign: bool = typer.Option(False, "--sign", help="Sign the manifest with your SSH key (profile `verify.signing_key`)."),
) -> None:
    """Build a tailored CV on the hub. Every bullet cites evidence; unsupported numbers are rejected."""
    from .compile.build import BuildError, build_cv
    from .compile.roles import RoleError, starter_roles

    cfg = _cfg()
    formats = [f.strip() for f in fmt.split(",")] if fmt else None
    try:
        if jd:
            from .compile.jd import build_for_jd

            res = build_for_jd(cfg, jd, use_llm=not no_llm, formats=formats, out_root=out, base_role=role,
                               check_links=check_links, publish=publish, sign=sign)
        else:
            if not role:
                _fail("Pass --role <id> or --jd <file-or-url>. Starter roles: " + ", ".join(starter_roles()))
            res = build_cv(cfg, role, use_llm=not no_llm, formats=formats, out_root=out, check_links=check_links,
                           publish=publish, sign=sign)
    except (BuildError, RoleError) as e:
        _fail(str(e))
    for line in res.log:
        typer.echo(line)
    typer.echo(f"formats: {', '.join(res.meta['formats'])}")
    typer.echo(f"output: {res.out_dir}")


@app.command()
def letter(
    role: Optional[str] = typer.Option(None, "--role", "-r", help="Role profile id (vault/roles or a starter)."),
    jd: Optional[str] = typer.Option(None, "--jd", help="Job description file or URL to write the letter for."),
    company: Optional[str] = typer.Option(None, "--company", help="Company name, used in the opening and closing."),
    to: Optional[str] = typer.Option(None, "--to", help="Who the letter is to (default: Hiring Manager)."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Use your achievements' own words; no AI call."),
    fmt: Optional[str] = typer.Option(None, "--format", "-f", help="Comma list: docx,md (md and txt always)."),
    out: Optional[Path] = typer.Option(None, "--out", help="Output root (default: vault/build/<role>/letters/)."),
) -> None:
    """Write a cover letter from the same evidence as your CV. Every claim is checked like a CV line."""
    from .compile.build import BuildError
    from .compile.letter import build_letter
    from .compile.roles import RoleError, starter_roles

    cfg = _cfg()
    if not role and not jd:
        _fail("Pass --role <id> or --jd <file-or-url>. Starter roles: " + ", ".join(starter_roles()))
    formats = [f.strip() for f in fmt.split(",")] if fmt else None
    try:
        res = build_letter(cfg, role, jd=jd, company=company, recipient=to, use_llm=not no_llm, formats=formats,
                           out_root=out)
    except (BuildError, RoleError) as e:
        _fail(str(e))
    for line in res.log:
        typer.echo(line)
    typer.echo(f"formats: {', '.join(res.meta['formats'])}")
    typer.echo(f"output: {res.out_dir}")


def _import_report(rep) -> None:
    for n in rep.notes:
        typer.echo(f"note: {n}")
    if getattr(rep, "skipped_files", 0) or getattr(rep, "skipped_lines", 0):
        typer.echo(f"skipped (no AI cost): {rep.skipped_files} file(s) already imported, "
                   f"{rep.skipped_lines} line(s) already seen in earlier CVs")
    typer.echo(f"{rep.cards} new card(s), {rep.known} already known; {rep.positions} position(s), "
               f"{rep.education} education entr(y/ies), {rep.certifications} certification(s) added to profile")
    if rep.cards:
        typer.echo("Imported cards are flagged needs_review (self-reported). Check them with `cvprism show`.")


@app.command("import-linkedin")
def import_linkedin_cmd(
    src: Path = typer.Argument(..., help="LinkedIn data export (.zip or unzipped folder)."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Keyword matching only."),
) -> None:
    """Bootstrap profile facts and evidence cards from a LinkedIn data export."""
    from .capture.importers import import_linkedin

    try:
        rep = import_linkedin(src, _cfg(), use_llm=not no_llm)
    except (OSError, ValueError) as e:
        _fail(str(e))
    _import_report(rep)


@app.command("import-cv")
def import_cv_cmd(
    path: Path = typer.Argument(..., help="An old CV (.md, .txt, .docx, .pdf) or a folder of them."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Keyword matching on bullet points only."),
) -> None:
    """Turn old CVs into dated evidence cards (flagged for review). Repeats are skipped, so re-running is free."""
    from .capture.importers import import_cv

    try:
        rep = import_cv(path, _cfg(), use_llm=not no_llm)
    except (OSError, ValueError) as e:
        _fail(str(e))
    _import_report(rep)


@app.command("import-orcid")
def import_orcid(orcid: str = typer.Argument(..., help="Your ORCID iD, e.g. 0000-0002-1825-0097.")) -> None:
    """Fetch your public ORCID works and add new ones to the vault's BibTeX file (hub only)."""
    from .compile.orcid import fetch_bulk, merge_into_bib, works_to_entries

    cfg = _hub_cfg()
    vault_dir = Path(cfg["vault_path"])
    prof_file = vault_dir / "profile.yaml"
    prof = yamlio.load(prof_file) if prof_file.is_file() else {}
    bib_name = ((prof or {}).get("publications") or {}).get("bibtex") or "pubs.bib"
    bib = vault_dir / bib_name
    try:
        entries = works_to_entries(fetch_bulk(orcid))
    except Exception as e:  # noqa: BLE001
        _fail(f"ORCID import failed: {e}")
    text, added = merge_into_bib(bib.read_text(encoding="utf-8") if bib.is_file() else "", entries)
    bib.write_text(text, encoding="utf-8")
    typer.echo(f"{added} new publication(s) added to {bib} ({len(entries)} found on ORCID)")
    if not ((prof or {}).get("publications") or {}).get("bibtex"):
        typer.echo(f"Add `publications: {{bibtex: {bib_name}, orcid: \"{orcid}\"}}` to profile.yaml to use them.")


@app.command("import-bibtex")
def import_bibtex(path: Path = typer.Argument(..., help="A .bib file, e.g. exported from Google Scholar.")) -> None:
    """Add publications from a BibTeX file (Google Scholar: My profile > select all > Export > BibTeX). Hub only."""
    from .compile.bibtex import parse_bibtex

    cfg = _hub_cfg()
    vault_dir = Path(cfg["vault_path"])
    prof_file = vault_dir / "profile.yaml"
    prof = (yamlio.load(prof_file) if prof_file.is_file() else None) or {"v": 1, "person": {"name": "Your Name"}}
    bib_name = (prof.get("publications") or {}).get("bibtex") or "pubs.bib"
    bib = vault_dir / bib_name
    have = parse_bibtex(bib.read_text(encoding="utf-8")) if bib.is_file() else []
    dois = {e["doi"].lower() for e in have if e.get("doi")}
    titles = {" ".join(e["title"].lower().split()) for e in have}
    raw = path.read_text(encoding="utf-8", errors="replace")
    added = []
    for chunk in ["@" + c for c in raw.split("\n@") if c.strip()] if raw.lstrip().startswith("@") else []:
        chunk = chunk.replace("@@", "@", 1)
        for e in parse_bibtex(chunk):
            t = " ".join(e["title"].lower().split())
            if not t or t in titles or (e.get("doi") and e["doi"].lower() in dois):
                continue
            titles.add(t)
            added.append(chunk.strip())
    if added:
        old = bib.read_text(encoding="utf-8").rstrip() + "\n\n" if bib.is_file() else ""
        bib.write_text(old + "\n\n".join(added) + "\n", encoding="utf-8")
    if not (prof.get("publications") or {}).get("bibtex"):
        prof.setdefault("publications", {})["bibtex"] = bib_name
        yamlio.dump(prof, prof_file)
    typer.echo(f"{len(added)} new publication(s) added to {bib}")


profile_app = typer.Typer(help="Your profile links (LinkedIn, Google Scholar, GitHub, ORCID, website). Hub only.",
                          no_args_is_help=True)
app.add_typer(profile_app, name="profile")
LINK_LABELS = {"linkedin": "LinkedIn", "scholar": "Google Scholar", "google-scholar": "Google Scholar",
               "github": "GitHub", "gitlab": "GitLab", "orcid": "ORCID", "researchgate": "ResearchGate",
               "website": "Website", "x": "X", "stackoverflow": "StackOverflow", "youtube": "YouTube"}


@profile_app.command("link")
def profile_link(
    name: str = typer.Argument(..., help="linkedin, scholar, github, orcid, researchgate, website, ..."),
    url: str = typer.Argument(..., help="The full https:// address. Use \"\" to remove the link."),
) -> None:
    """Add or change a link shown at the top of every CV."""
    from .compile.evidence import is_https

    cfg = _hub_cfg()
    label = LINK_LABELS.get(name.lower().strip(), name.strip())
    if url and not is_https(url):
        _fail("The link must start with https://")
    pf = Path(cfg["vault_path"]) / "profile.yaml"
    prof = (yamlio.load(pf) if pf.is_file() else None) or {"v": 1, "person": {"name": "Your Name"}}
    links = [l for l in (prof.setdefault("person", {}).get("links") or []) if l.get("label") != label]
    if url:
        links.append({"label": label, "url": url})
    prof["person"]["links"] = links
    yamlio.dump(prof, pf)
    typer.echo(f"{label}: {url}" if url else f"{label} link removed")


@profile_app.command("links")
def profile_links() -> None:
    """List the links shown at the top of your CVs."""
    cfg = _hub_cfg()
    pf = Path(cfg["vault_path"]) / "profile.yaml"
    prof = (yamlio.load(pf) if pf.is_file() else None) or {}
    for l in (prof.get("person") or {}).get("links") or []:
        typer.echo(f"{l.get('label')}: {l.get('url')}")


market_app = typer.Typer(help="Market intel: recurring phrases from job postings you saved (hub only).",
                         no_args_is_help=True)
app.add_typer(market_app, name="market")


@market_app.command("add")
def market_add(role: str = typer.Argument(..., help="Role id, e.g. applied-ai."),
               src: str = typer.Argument(..., help="Posting file or URL.")) -> None:
    """Save a job posting under vault/market/raw/<role>/."""
    from .compile.market import add_posting

    cfg = _hub_cfg()
    try:
        dest = add_posting(Path(cfg["vault_path"]), role, src)
    except (OSError, ValueError) as e:
        _fail(str(e))
    typer.echo(f"saved {dest}")


@market_app.command("extract")
def market_extract(role: str = typer.Argument(..., help="Role id."),
                   no_llm: bool = typer.Option(False, "--no-llm", help="Keyword matching only.")) -> None:
    """Aggregate recurring phrases into vault/market/<role>.json (used as role vocabulary in builds)."""
    from .compile.market import extract

    cfg = _hub_cfg()
    out = extract(Path(cfg["vault_path"]), role, use_llm=not no_llm)
    typer.echo(f"{out['postings']} posting(s), {len(out['phrases'])} phrase(s)")
    for p in out["phrases"][:15]:
        typer.echo(f"  {p['share']:>5.0%}  {p['phrase']}")


@app.command()
def demo(
    out: Path = typer.Option(Path("cvprism-demo"), "--out", help="Folder for the demo vault and CVs."),
    llm_: bool = typer.Option(False, "--llm", help="Draft bullets with Claude (default: offline, card text)."),
    fmt: Optional[str] = typer.Option(None, "--format", "-f", help="Comma list: pdf,docx,md."),
) -> None:
    """Build sample CVs (3 roles + a job posting) for a synthetic person. Needs no setup."""
    from .demo import run_demo

    formats = [f.strip() for f in fmt.split(",")] if fmt else None
    out = out.expanduser().resolve()
    typer.echo(f"Demo vault: {out / 'demo-vault'} (synthetic person, safe to delete)")
    for label, path, log in run_demo(out, use_llm=llm_, formats=formats):
        typer.echo(f"{label}: {log[-1] if log else ''}")
        typer.echo(f"  -> {path}")
    typer.echo("Open cv.pdf / cv.md, then evidence.md to see which card backs every bullet.")


project_app = typer.Typer(help="Projects: public (linked), private or local. Private work always keeps its skills.",
                          no_args_is_help=True)
app.add_typer(project_app, name="project")


@project_app.command("set")
def project_set(
    ctx: str = typer.Argument(..., help="Project alias, e.g. flood-copilot."),
    public: bool = typer.Option(False, "--public", help="Link proof to this project's public repo/page."),
    private: bool = typer.Option(False, "--private", help="Show '(private repository)' instead of links."),
    local: bool = typer.Option(False, "--local", help="Local-only work: no link, no label."),
    url: Optional[str] = typer.Option(None, "--url", help="Repository or project URL (https)."),
    display: Optional[str] = typer.Option(None, "--display", help="Public-safe name shown on CVs."),
) -> None:
    """Set a project's visibility on the hub (profile.yaml). Applies to all past and future cards."""
    from .compile.evidence import is_https, normalise_repo_url
    from .novelty.ids import slugify

    cfg = _hub_cfg()
    if sum([public, private, local]) > 1:
        _fail("Choose one of --public, --private, --local.")
    if url and not is_https(normalise_repo_url(url)):
        _fail("--url must be an https:// address (or a git@host:owner/repo remote).")
    if public and not url:
        _fail("A public project needs --url (its repository or project page).")
    pf = Path(cfg["vault_path"]) / "profile.yaml"
    prof = yamlio.load(pf) or {"v": 1, "person": {"name": "Your Name"}}
    slug = slugify(ctx)
    projects = prof.setdefault("projects", [])
    p = next((x for x in projects if x.get("ctx") == slug), None)
    if p is None:
        p = {"ctx": slug, "display": display or slug.replace("-", " ").capitalize()}
        projects.append(p)
    if display:
        p["display"] = display
    if public or private or local:
        p["visibility"] = "public" if public else "private" if private else "local"
    if url:
        p["url"] = normalise_repo_url(url)
    from .schemas import errors as _errors

    errs = _errors("profile", prof)
    if errs:
        _fail("; ".join(errs[:3]))
    yamlio.dump(prof, pf)
    typer.echo(f"{slug}: {p.get('visibility', 'local')}{' ' + p['url'] if p.get('url') else ''}")


@project_app.command("map")
def project_map(ctx: str = typer.Argument(..., help="Project alias."),
                path: Path = typer.Argument(..., help="Folder whose work belongs to this project.")) -> None:
    """On this computer: tag work captured inside PATH with the project alias."""
    from .novelty.ids import slugify

    cfg = _cfg()
    entry = {"ctx": slugify(ctx), "path": str(path.expanduser().resolve())}
    maps = [m for m in cfg.get("projects") or [] if m["path"] != entry["path"]]
    cfg["projects"] = maps + [entry]
    config.save_device(cfg)
    typer.echo(f"work in {entry['path']} is now tagged as project '{entry['ctx']}'")


@project_app.command("list")
def project_list() -> None:
    """Show projects, their visibility and folder mappings on this computer."""
    cfg = _cfg()
    if cfg.get("vault_path"):
        prof = yamlio.load(Path(cfg["vault_path"]) / "profile.yaml") or {}
        for p in prof.get("projects") or []:
            typer.echo(f"{p['ctx']:<24} {p.get('visibility', 'local'):<8} {p.get('url', '')}  ({p.get('display', '')})")
    for m in cfg.get("projects") or []:
        typer.echo(f"mapped: {m['path']} -> {m['ctx']}")


@app.command("link")
def link_cmd(card_id: str = typer.Argument(..., help="Card ID (see `cvprism show` or evidence.md)."),
             url: str = typer.Argument(..., help="Public proof URL (https).")) -> None:
    """Attach a public proof link to an existing card (hub only)."""
    import json as _json

    from .compile.evidence import is_https
    from .hub.merge import read_cards
    from .vault import utcnow

    cfg = _hub_cfg()
    if not is_https(url):
        _fail("Links must be public https:// URLs.")
    vault_dir = Path(cfg["vault_path"])
    if card_id not in {c["id"] for c in read_cards(vault_dir)}:
        _fail(f"No card {card_id} in this vault.")
    with (vault_dir / "links.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(_json.dumps({"id": card_id, "url": url, "t": utcnow()}) + "\n")
    typer.echo(f"linked {card_id} -> {url}")


@app.command("verify")
def verify_cmd(
    file: Path = typer.Argument(..., help="The CV file you received (PDF, DOCX or MD)."),
    manifest: str = typer.Option(..., "--manifest", help="manifest.json path or URL from the verify page."),
    github: Optional[str] = typer.Option(None, "--github", help="Also check the signature against this GitHub "
                                                               "user's published SSH keys."),
    keys: Optional[Path] = typer.Option(None, "--keys", help="Also check the signature against SSH public keys "
                                                             "in this file."),
) -> None:
    """Check a CV file against its published fingerprint, and optionally who signed it."""
    import json as _json
    import tempfile
    import urllib.request

    from .compile.verify import verify_pdf

    try:
        if manifest.startswith("https://"):
            with urllib.request.urlopen(manifest, timeout=30) as r:
                raw = r.read()
        else:
            raw = Path(manifest).read_bytes()
        m = _json.loads(raw.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        _fail(f"Could not read the manifest: {e}")
    if not verify_pdf(file, m):
        _fail(f"{file.name} does not match the published fingerprint: it was changed or is a different build.")
    typer.echo(f"OK: {file.name} matches the CV {m['name']} published on {m['built'][:10]}.")
    if github or keys:
        from .compile.sign import SignError, github_keys, verify_signature

        try:
            if manifest.startswith("https://"):
                with urllib.request.urlopen(manifest + ".sig", timeout=30) as r:
                    sig_bytes = r.read()
            else:
                sig_bytes = Path(manifest + ".sig").read_bytes()
            pubs = github_keys(github) if github else [
                ln.strip() for ln in keys.read_text(encoding="utf-8").splitlines() if ln.strip()]
        except Exception as e:  # noqa: BLE001
            _fail(f"Could not load the signature or keys: {e}")
        with tempfile.TemporaryDirectory() as td:
            mf, sf = Path(td) / "manifest.json", Path(td) / "manifest.json.sig"
            mf.write_bytes(raw)
            sf.write_bytes(sig_bytes)
            try:
                ok = verify_signature(mf, sf, github or "signer", pubs)
            except SignError as e:
                _fail(str(e))
        if not ok:
            _fail("The signature does not match those keys: this CV was not signed by that person.")
        typer.echo(f"Signed by {'GitHub user ' + github if github else 'the key in ' + keys.name}.")
    typer.echo("This proves the file was not changed. Check the proof links for the claims themselves.")


cloud_app = typer.Typer(help="Keep a 'CV Prism' folder in Google Drive (or any synced folder) with your CVs and "
                             "career context, ready to use from anywhere.", no_args_is_help=True)
app.add_typer(cloud_app, name="cloud")


@cloud_app.command("set")
def cloud_set(
    folder: Optional[Path] = typer.Argument(None, help="Where to put it, e.g. \"G:\\My Drive\". Leave out to find "
                                                       "Google Drive automatically."),
    name: str = typer.Option("CV Prism", "--name", help="Folder name inside it."),
    formats: str = typer.Option("pdf,docx,md", "--formats", help="CV files to copy (fewer = less space)."),
    tokens: int = typer.Option(4000, "--context-tokens", min=500, help="Size of the main AI context file."),
    backup: bool = typer.Option(False, "--backup/--no-backup", help="Also keep a full JSON backup there."),
    auto: bool = typer.Option(True, "--auto/--manual", help="Update after every build and sync (hub)."),
) -> None:
    """Choose the cloud folder. Google Drive for desktop, OneDrive, Dropbox or any synced folder works."""
    from . import cloud

    cfg = _cfg()
    if folder is None:
        found = cloud.detect()
        if not found:
            _fail("Couldn't find Google Drive on this computer. Install Google Drive for desktop "
                  "(https://www.google.com/drive/download/), or give a folder: cvprism cloud set \"G:\\My Drive\"")
        folder = found[0]
    folder = folder.expanduser()
    if not folder.is_dir():
        _fail(f"{folder} doesn't exist. Give an existing folder (for example your Google Drive's My Drive).")
    dest = folder if folder.name == name else folder / name
    fm = [f.strip() for f in formats.split(",") if f.strip()]
    if not fm or any(f not in ("pdf", "docx", "md") for f in fm):
        _fail("--formats takes pdf, docx and/or md, e.g. --formats pdf,docx")
    cfg["cloud"] = {"folder": str(dest), "auto": auto, "formats": fm, "context_tokens": tokens, "backup": backup}
    config.save_device(cfg)
    typer.echo(f"cloud folder: {dest}")
    typer.echo("It updates automatically after builds and syncs." if auto else "Update it with `cvprism cloud update`.")
    if cfg.get("role") == "hub":
        for line in cloud.update(cfg):
            typer.echo(line)


@cloud_app.command("update")
def cloud_update() -> None:
    """Refresh the cloud folder now (only changed files are rewritten)."""
    from . import cloud

    try:
        for line in cloud.update(_cfg()):
            typer.echo(line)
    except RuntimeError as e:
        _fail(str(e))


@cloud_app.command("status")
def cloud_status() -> None:
    """Show where the cloud folder is and what's in it."""
    from . import cloud

    cfg = _cfg()
    t = cloud.target(cfg)
    if not t:
        typer.echo("No cloud folder yet. Run `cvprism cloud set`.")
        found = cloud.detect()
        if found:
            typer.echo("Found on this computer: " + ", ".join(str(f) for f in found))
        return
    files = [f for f in t.rglob("*") if f.is_file() and not f.name.startswith(".")] if t.is_dir() else []
    typer.echo(f"cloud folder: {t} ({'auto' if (cfg.get('cloud') or {}).get('auto') else 'manual'})")
    typer.echo(f"{len(files)} file(s), {sum(f.stat().st_size for f in files) / 1024:.0f} KB")
    for d in sorted({f.relative_to(t).parts[0] for f in files}):
        typer.echo(f"  {d}")


google_app = typer.Typer(help="Keep the CV Prism folder in Google Drive by signing in (no Google Drive app "
                              "needed).", no_args_is_help=True)
app.add_typer(google_app, name="google")


@google_app.command("signin")
def google_signin(
    no_browser: bool = typer.Option(False, "--no-browser", help="Print the link instead of opening it."),
) -> None:
    """Sign in with Google. cvprism can only manage the files it creates in your Drive."""
    from . import google_drive

    cfg = _cfg()
    try:
        email = google_drive.sign_in_here(open_browser=not no_browser)
    except google_drive.GoogleError as e:
        _fail(str(e))
    typer.echo(f"Signed in as {email or 'your Google account'}.")
    if cfg.get("role") == "hub":
        try:
            for line in google_drive.upload(cfg):
                typer.echo(line)
        except (google_drive.GoogleError, RuntimeError) as e:
            _fail(str(e))


@google_app.command("upload")
def google_upload() -> None:
    """Upload the changed files of the CV Prism folder to Google Drive now."""
    from . import google_drive

    try:
        for line in google_drive.upload(_cfg()):
            typer.echo(line)
    except (google_drive.GoogleError, RuntimeError) as e:
        _fail(str(e))


@google_app.command("status")
def google_status() -> None:
    """Who is signed in, and when the CV Prism folder was last uploaded."""
    from . import google_drive

    who = google_drive.signed_in()
    if who is None:
        typer.echo("Not signed in. Run `cvprism google signin`." if google_drive.ready() else
                   "Google sign-in isn't set up in this copy of cvprism yet (see the Google sign-in setup guide).")
        return
    typer.echo(f"Signed in as {who or 'your Google account'}.")
    typer.echo(f"Last upload: {google_drive.last_upload() or 'not yet'}")
    if google_drive.folder_link():
        typer.echo(f"Folder: {google_drive.folder_link()}")


@google_app.command("signout")
def google_signout() -> None:
    """Remove cvprism's access to your Google Drive. The CV Prism folder stays in your Drive."""
    from . import google_drive

    google_drive.sign_out()
    typer.echo("Signed out. The CV Prism folder stays in your Drive.")


activity_app = typer.Typer(help="Commit activity calendar across all your GitHub accounts and computers.",
                           no_args_is_help=True)
app.add_typer(activity_app, name="activity")


@activity_app.command("setup")
def activity_setup(
    github: Optional[List[str]] = typer.Option(None, "--github", help="GitHub username (repeat for office + personal)."),
    email: Optional[List[str]] = typer.Option(None, "--email", help="E-mail you commit with (repeat). Your global git "
                                                                    "e-mail is always included."),
    repo: Optional[List[str]] = typer.Option(None, "--repo", help="Extra local repo folder to count (repeat)."),
    off: bool = typer.Option(False, "--off", help="Stop counting commits on this computer."),
) -> None:
    """Choose which accounts and e-mails count. Run on each computer (e-mails) and on the hub (GitHub accounts)."""
    cfg = _cfg()
    act = dict(cfg.get("activity") or {})
    act["enabled"] = not off
    if github:
        act["github"] = list(dict.fromkeys(g.strip().lstrip("@") for g in github if g.strip()))
    if email:
        act["emails"] = list(dict.fromkeys(e.strip() for e in email if e.strip()))
    if repo:
        act["repos"] = list(dict.fromkeys(str(Path(r).expanduser().resolve()) for r in repo))
    cfg["activity"] = act
    config.save_device(cfg)
    if off:
        typer.echo("Commit counting is off on this computer.")
        return
    from . import activity as A

    typer.echo(f"Counting commits by: {', '.join(A.emails(cfg)) or '(no e-mail yet: add --email)'}")
    if act.get("github"):
        where = "" if cfg.get("role") == "hub" else " (fetched by your hub: run this there too)"
        typer.echo(f"GitHub accounts: {', '.join('github.com/' + g for g in act['github'])}{where}")
    typer.echo("Run `cvprism activity update` now, or it updates on every sync.")


@activity_app.command("update")
def activity_update() -> None:
    """Count this computer's commits now; on the hub, also refresh GitHub calendars."""
    from . import activity as A
    from .vault import utcnow

    cfg = _cfg()
    ob = Outbox(paths.outbox_dir(), cfg["device_id"])
    n = ob.write_activity(A.scan_local(cfg), utcnow())
    typer.echo(f"local commits: {n} month(s) updated")
    if cfg.get("role") == "hub":
        v = Path(cfg["vault_path"])
        inbox = v / "inbox" / cfg["device_id"]
        if (ob.dir / ob.ACTIVITY).is_file():
            inbox.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ob.dir / ob.ACTIVITY, inbox / ob.ACTIVITY)
        A.aggregate_local(v)
        for line in A.update_github(v, (cfg.get("activity") or {}).get("github") or [], force=True):
            typer.echo(line)
        days = A.combined(A.read(v))
        typer.echo(A.summary(A.stats(days)))
    else:
        typer.echo("Run `cvprism sync` to send it to your hub.")


@activity_app.command("show")
def activity_show(svg_out: Optional[Path] = typer.Option(None, "--svg", help="Also save the calendar picture (SVG).")
                  ) -> None:
    """Show the combined calendar summary (hub)."""
    from . import activity as A

    cfg = _cfg()
    if cfg.get("role") != "hub":
        _fail("The combined calendar lives on your hub. Run this there.")
    data = A.read(Path(cfg["vault_path"]))
    days = A.combined(data)
    s = A.stats(days)
    typer.echo(A.summary(s))
    if s["years"]:
        typer.echo("per year: " + ", ".join(f"{y}: {n:,}" for y, n in s["years"].items()))
    typer.echo("sources: " + (", ".join(A.sources(data)) or "none yet: run `cvprism activity setup`"))
    if svg_out:
        svg_out.write_text(A.svg(days, sources=A.sources(data)), encoding="utf-8")
        typer.echo(f"saved {svg_out}")


ai_app = typer.Typer(help="Choose the AI cvprism uses: Claude, Gemini, OpenAI, a local model, or any CLI.",
                     no_args_is_help=True)
app.add_typer(ai_app, name="ai")


@ai_app.command("use")
def ai_use(
    provider: str = typer.Argument(..., help="claude | gemini | openai | ollama | lmstudio | openrouter | command"),
    model: Optional[str] = typer.Option(None, "--model", help="Model name for that provider."),
    base_url: Optional[str] = typer.Option(None, "--base-url", help="Override the API address."),
    api_key_env: Optional[str] = typer.Option(None, "--api-key-env",
                                              help="Name of the environment variable holding your key (never the key)."),
    command: Optional[str] = typer.Option(None, "--command", help="For 'command': the CLI to run, e.g. \"gemini\"."),
) -> None:
    """Switch AI provider. API keys are read from environment variables and never written to disk."""
    cfg = _cfg()
    preset = llm.PRESETS.get(provider)
    if preset is None:
        _fail(f"Unknown provider. Choose one of: {', '.join(llm.PRESETS)}")
    if provider == "command" and not command:
        _fail("Give the command, e.g. --command \"gemini\" (it must read the prompt on stdin and print JSON).")
    if preset["backend"] == "openai" and not model:
        _fail(f"Give a model name, e.g. cvprism ai use {provider} --model <name>")
    ex = dict(cfg.get("extraction") or {})
    for k in ("backend", "base_url", "api_key_env", "command"):
        ex.pop(k, None)
    ex.update({k: v for k, v in preset.items() if v is not None})
    if base_url:
        ex["base_url"] = base_url
    if api_key_env:
        ex["api_key_env"] = api_key_env
    if command:
        ex["command"] = command
    if model:
        ex["model"] = model
    elif provider == "claude":
        ex["model"] = "haiku"
    cfg["extraction"] = ex
    config.save_device(cfg)
    typer.echo(f"cvprism now uses {provider}" + (f" ({model})" if model else ""))
    if ex.get("api_key_env"):
        typer.echo(f"Set your key in the environment variable {ex['api_key_env']} (it is never stored by cvprism).")


@ai_app.command("status")
def ai_status() -> None:
    """Show which AI cvprism uses."""
    _cfg()
    s = llm._settings()
    name = llm.backend_name()
    label = {"openai": "openai-compatible API", "command": "command-line AI", "claude": "Claude Code CLI"}.get(name, name)
    typer.echo(f"backend: {label}")
    if name == "openai":
        typer.echo(f"endpoint: {s.get('base_url')}\nmodel: {s.get('model')}")
        if s.get("api_key_env"):
            typer.echo(f"key from: ${s['api_key_env']} ({'set' if os.environ.get(s['api_key_env']) else 'NOT set'})")
    elif name == "command":
        typer.echo(f"command: {s.get('command')}")
    else:
        typer.echo(f"model: {s.get('model') or 'account default'}")


@app.command("export")
def export_cmd(
    fmt: str = typer.Option("json", "--format", help="json (full cvprism backup) or jsonresume (open standard)."),
    out: Path = typer.Option(..., "--out", help="File to write."),
) -> None:
    """Export everything you own: a full JSON backup, or JSON Resume for other resume tools."""
    from .compile.export import write

    if fmt not in ("json", "jsonresume"):
        _fail("--format must be json or jsonresume")
    p = write(_cfg(), fmt, out)
    typer.echo(f"wrote {p} ({p.stat().st_size / 1024:.0f} KB)")


@app.command("portfolio")
def portfolio_cmd(
    out: Optional[Path] = typer.Option(None, "--out", help="Folder to write (default: vault/build/portfolio)."),
    publish: bool = typer.Option(False, "--publish",
                                 help="Also put it online at the root of your verify page's GitHub Pages site."),
    email: Optional[bool] = typer.Option(None, "--email/--no-email",
                                         help="Show your email address (default: profile portfolio.email, else no)."),
) -> None:
    """Build a web portfolio of all your work, grouped by project, with the proof behind every line."""
    from .compile import portfolio as P

    cfg = _cfg()
    if cfg.get("role") != "hub" or not cfg.get("vault_path"):
        _fail("Build the portfolio on your main computer: it has all your achievements.")
    try:
        folder = P.write(cfg, out, email=email)
    except P.PortfolioError as e:
        _fail(str(e))
    typer.echo(f"wrote {folder / 'index.html'}")
    if not publish:
        return
    vcfg = P.verify_cfg(cfg)
    if not vcfg:
        _fail("The portfolio folder is ready, but it wasn't put online: set up your verify page first "
              "(cvprism app > More > Verify page & QR code). The portfolio uses the same free site.")
    try:
        url = P.publish(folder, vcfg, paths.home() / "state" / "verify-site")
    except RuntimeError as e:
        _fail(f"The portfolio is in {folder}, but it wasn't put online: {e}")
    typer.echo(f"published: {url} (a new page can take a minute or two to appear)")


@app.command("context")
def context_cmd(
    max_tokens: int = typer.Option(4000, "--max-tokens", min=200, help="Token budget for the output."),
    role: Optional[str] = typer.Option(None, "--role", help="Focus on a role profile."),
    jd: Optional[Path] = typer.Option(None, "--jd", help="Focus on a job posting (text file)."),
    since: Optional[str] = typer.Option(None, "--since", help="Only evidence from YYYY or YYYY-MM onwards."),
    fmt: str = typer.Option("md", "--format", help="md (paste into any AI) or json."),
    out: Optional[Path] = typer.Option(None, "--out", help="Write to a file instead of the screen."),
) -> None:
    """Your career evidence as compact, chronological context for any AI (Claude, Gemini, Codex, ChatGPT, local)."""
    from .compile.context import build_context

    res = build_context(_cfg(), max_tokens=max_tokens, role=role,
                        jd_text=jd.read_text(encoding="utf-8") if jd else None, since=since, fmt=fmt)
    if out:
        out.write_text(res.text, encoding="utf-8")
        typer.echo(f"wrote {out}: ~{res.tokens} tokens, {res.shown} card(s) shown, {res.omitted} summarised")
    else:
        typer.echo(res.text)


@app.command("timeline")
def timeline_cmd(
    skill: Optional[str] = typer.Option(None, "--skill", help="Show how one skill grew over time."),
    since: Optional[str] = typer.Option(None, "--since", help="YYYY or YYYY-MM."),
) -> None:
    """Your growth over time: year by year, or one skill's depth milestones."""
    from .compile.context import skill_history_text, timeline_text

    cfg = _cfg()
    typer.echo(skill_history_text(cfg, skill) if skill else timeline_text(cfg, since))


@app.command("mcp")
def mcp_cmd() -> None:
    """Run the MCP server on stdio so any MCP-capable AI assistant can read your evidence and build CVs."""
    from .mcp_server import serve

    serve()


@app.command("app")
def app_cmd(
    no_browser: bool = typer.Option(False, "--no-browser", help="Don't open the browser automatically."),
    port: int = typer.Option(0, "--port", help="Fixed port (default: any free port)."),
) -> None:
    """Open cvprism in your browser: add evidence, import, manage projects and build CVs without a terminal."""
    from .app.server import run

    _cfg()
    run(open_browser=not no_browser, port=port)


@app.command("roles")
def roles_cmd() -> None:
    """List starter roles and the roles in your vault."""
    from .compile.roles import starter_roles

    cfg = _cfg()
    typer.echo("starter roles: " + ", ".join(starter_roles()))
    if cfg.get("vault_path"):
        mine = sorted(p.stem for p in (Path(cfg["vault_path"]) / "roles").glob("*.yaml"))
        typer.echo("vault roles:   " + (", ".join(mine) or "(none; copy a starter from the cvprism repo roles/)"))


@app.command("sync")
def sync_cmd() -> None:
    """Push this device's cards to every transport; on the hub, merge and publish the registry."""
    from .sync.engine import sync

    for line in sync(_cfg()).lines:
        typer.echo(line)


hub_app = typer.Typer(help="Hub-only operations: merge, rebuild, promote.", no_args_is_help=True)
app.add_typer(hub_app, name="hub")


def _hub_cfg() -> dict:
    cfg = _cfg()
    if cfg.get("role") != "hub":
        _fail("This device is a spoke. Run this on the hub, or use `cvprism hub promote`.")
    return cfg


@hub_app.command("merge")
def hub_merge() -> None:
    """Pull every inbox from every transport and merge into cards.jsonl."""
    from .sync.engine import sync

    for line in sync(_hub_cfg()).lines:
        typer.echo(line)


@hub_app.command("rebuild")
def hub_rebuild() -> None:
    """Recreate cards.jsonl and registry.json from inboxes alone."""
    from .hub.merge import merge
    from .sync.engine import adapters_for

    cfg = _hub_cfg()
    rep = merge(cfg, [a for a in adapters_for(cfg) if a.available()], rebuild=True)
    typer.echo(f"rebuilt: {rep.new_cards} card(s), quarantined {rep.quarantined}, registry rev {rep.rev}")


@hub_app.command("promote")
def hub_promote(vault_path: Path = typer.Option(..., "--vault", help="Folder for this device's new hub vault.")) -> None:
    """Make this device the hub (epoch+1) and rebuild the vault from every transport's inboxes."""
    import json as _json

    from .hub.merge import merge
    from .sync.engine import adapters_for, highest_hub

    cfg = _cfg()
    if cfg.get("role") == "hub":
        _fail("This device is already the hub.")
    adapters = adapters_for(cfg)
    current = highest_hub(adapters) or {"epoch": 0}
    vault_path = vault_path.expanduser().resolve()
    try:
        vault.check_vault_location(vault_path)
        if not vault.read_vault_id(vault_path):
            vault.init_vault(vault_path, vault_id=cfg["vault_id"])
    except vault.VaultError as e:
        _fail(str(e))
    hub = {"v": 1, "hub_device_id": cfg["device_id"], "epoch": int(current.get("epoch", 0)) + 1}
    (vault_path / "hub.json").write_text(_json.dumps(hub, indent=2) + "\n", encoding="utf-8")
    cfg["role"] = "hub"
    cfg["vault_path"] = str(vault_path)
    cfg["adapters"] = [{"type": "local", "enabled": True, "name": "local-vault", "path": str(vault_path)}] + [
        a for a in cfg["adapters"] if not (a["type"] == "local" and a.get("path") == str(vault_path))]
    config.save_device(cfg)
    rep = merge(cfg, [a for a in adapters if a.available()], rebuild=True)
    from .sync.engine import sync

    lines = sync(cfg).lines
    typer.echo(f"promoted to hub at epoch {hub['epoch']}; rebuilt {rep.new_cards} card(s)")
    for line in lines:
        typer.echo(line)


@app.command()
def suppress(card_id: str = typer.Argument(..., help="Card ID to hide from CVs (history kept).")) -> None:
    """Hide a card from merge and compile without deleting it (hub only)."""
    from .hub.merge import merge

    cfg = _hub_cfg()
    f = Path(cfg["vault_path"]) / "suppressed.txt"
    have = set(f.read_text(encoding="utf-8").split()) if f.is_file() else set()
    f.write_text("".join(i + "\n" for i in sorted(have | {card_id})), encoding="utf-8")
    merge(cfg)
    typer.echo(f"suppressed {card_id}")


@app.command()
def purge(
    card_id: str = typer.Argument(..., help="Card ID to erase."),
    yes: bool = typer.Option(False, "--yes", help="Confirm the rewrite."),
) -> None:
    """Erase a card everywhere this device can reach (the one deliberate exception to append-only)."""
    from .sync.engine import purge_local

    if not yes:
        typer.confirm(f"Permanently rewrite files to remove {card_id} from this device and its transports?",
                      abort=True)
    for line in purge_local(_cfg(), {card_id}):
        typer.echo(line)


if __name__ == "__main__":  # pragma: no cover
    app()
