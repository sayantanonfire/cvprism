"""Commit activity across all your accounts and computers (ADR-021).

Two sources, combined without double counting:
- GitHub accounts (office + personal): the public contribution calendar on github.com/<user>. Anyone can check it.
- Local git repos on every computer (work that never reaches GitHub, such as an office GitLab): commits by your
  e-mail addresses, rolled up per month in the outbox (activity.jsonl) and synced like usage. The same commit
  seen on two computers counts once (by hash). Repos with a github.com remote are left to GitHub's count.
"""
from __future__ import annotations

import html as _html
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

FILE = "activity.json"
ROLLUP = "activity.jsonl"

_TD = re.compile(r'<td\b[^>]*\bdata-date="(\d{4}-\d{2}-\d{2})"[^>]*\bid="([^"]+)"', re.I)
_TD2 = re.compile(r'<td\b[^>]*\bid="([^"]+)"[^>]*\bdata-date="(\d{4}-\d{2}-\d{2})"', re.I)
_TIP = re.compile(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]*)</tool-tip>', re.I)


# ---- GitHub ---------------------------------------------------------------------------------------------

def parse_github_html(text: str) -> dict[str, int]:
    ids = {i: d for d, i in _TD.findall(text)} | {i: d for i, d in _TD2.findall(text)}
    out: dict[str, int] = {}
    for for_id, tip in _TIP.findall(text):
        d = ids.get(for_id)
        m = re.match(r"\s*([\d,]+)\s+contribution", tip)
        if d and m:
            n = int(m.group(1).replace(",", ""))
            if n:
                out[d] = n
    return dict(sorted(out.items()))


def fetch_github(user: str, years: int = 1) -> dict[str, int]:
    """Public contribution calendar (includes private work only if the user enabled that on their profile)."""
    import urllib.request

    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", user):
        raise ValueError(f"not a GitHub username: {user!r}")
    today = date.today()
    out: dict[str, int] = {}
    for y in range(today.year - years + 1, today.year + 1):
        url = f"https://github.com/users/{user}/contributions?from={y}-01-01&to={y}-12-31"
        req = urllib.request.Request(url, headers={"User-Agent": "cvprism (activity calendar)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            out.update(parse_github_html(r.read().decode("utf-8", "replace")))
    return out


# ---- local repos ----------------------------------------------------------------------------------------

def _git(*a: str) -> str:
    r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return r.stdout if r.returncode == 0 else ""


def emails(cfg: dict) -> list[str]:
    out = list((cfg.get("activity") or {}).get("emails") or [])
    me = _git("config", "--global", "user.email").strip()
    if me and me not in out:
        out.append(me)
    return out


def repos(cfg: dict) -> list[Path]:
    paths = [p.get("path") for p in cfg.get("projects") or [] if p.get("path")]
    paths += list((cfg.get("activity") or {}).get("repos") or [])
    seen, out = set(), []
    for p in paths:
        rp = Path(p).expanduser()
        top = _git("-C", str(rp), "rev-parse", "--show-toplevel").strip() if rp.is_dir() else ""
        if top and top not in seen:
            seen.add(top)
            out.append(Path(top))
    return out


def scan_local(cfg: dict) -> dict[str, dict[str, list[str]]]:
    """{YYYY-MM: {DD: [commit hash prefix, ...]}} for your commits in this computer's repos."""
    act = cfg.get("activity") or {}
    mail = emails(cfg)
    if not mail:
        return {}
    skip_github = bool(act.get("github"))
    months: dict[str, dict[str, set]] = {}
    for repo in repos(cfg):
        if skip_github and "github.com" in _git("-C", str(repo), "remote", "-v"):
            continue
        args = ["-C", str(repo), "log", "--all", "--no-merges", "--format=%H %ad", "--date=short"]
        args += [f"--author={re.escape(m)}" for m in mail]
        for line in _git(*args).splitlines():
            parts = line.split()
            if len(parts) == 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[1]):
                months.setdefault(parts[1][:7], {}).setdefault(parts[1][8:], set()).add(parts[0][:10])
    return {m: {d: sorted(h) for d, h in sorted(days.items())} for m, days in sorted(months.items())}


# ---- hub aggregate --------------------------------------------------------------------------------------

def read(vault: Path) -> dict:
    f = Path(vault) / FILE
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {"local": {}, "github": {}}


def _write(vault: Path, data: dict) -> None:
    from .sync.adapters.base import atomic_write

    atomic_write(Path(vault) / FILE, json.dumps(data, indent=1, sort_keys=True) + "\n")


def aggregate_local(vault: Path) -> bool:
    """Union of commit hashes from every device's latest monthly line -> vault/activity.json["local"]."""
    from .sync.adapters.base import complete_lines

    latest: dict[tuple, dict] = {}
    for f in sorted((Path(vault) / "inbox").glob(f"*/{ROLLUP}")):
        for ln in complete_lines(f.read_bytes()):
            try:
                row = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if row.get("k") != "activity" or row.get("dev") != f.parent.name or not isinstance(row.get("days"), dict):
                continue
            key = (row["dev"], str(row.get("m", ""))[:7])
            if key not in latest or str(row.get("t", "")) >= str(latest[key].get("t", "")):
                latest[key] = row
    hashes: dict[str, set] = {}
    for (_dev, month), row in latest.items():
        for dd, hs in row["days"].items():
            if re.fullmatch(r"\d{2}", str(dd)) and isinstance(hs, list):
                hashes.setdefault(f"{month}-{dd}", set()).update(str(h)[:10] for h in hs)
    local = {d: len(h) for d, h in sorted(hashes.items()) if h}
    data = read(vault)
    if data.get("local") == local:
        return False
    data["local"] = local
    _write(vault, data)
    return True


def update_github(vault: Path, users: list[str], years: int = 1, *, force: bool = False,
                  max_age_h: float = 20) -> list[str]:
    data = read(vault)
    gh, fetched, log = data.setdefault("github", {}), data.setdefault("fetched", {}), []
    now = datetime.now(timezone.utc)
    for u in users:
        last = fetched.get(u)
        if not force and last and now - datetime.fromisoformat(last) < timedelta(hours=max_age_h):
            continue
        try:
            gh[u] = {**gh.get(u, {}), **fetch_github(u, years)}
            fetched[u] = now.replace(microsecond=0).isoformat()
            log.append(f"github.com/{u}: {sum(gh[u].values())} contribution(s)")
        except Exception as e:  # noqa: BLE001 - offline or GitHub changed: keep the last good data
            log.append(f"github.com/{u}: not updated ({type(e).__name__})")
    for u in [u for u in gh if u not in users]:
        gh.pop(u)
        fetched.pop(u, None)
    _write(vault, data)
    return log


# ---- views ----------------------------------------------------------------------------------------------

def combined(data: dict) -> dict[str, int]:
    days: dict[str, int] = dict(data.get("local") or {})
    for cal in (data.get("github") or {}).values():
        for d, n in cal.items():
            days[d] = days.get(d, 0) + int(n)
    return dict(sorted((d, n) for d, n in days.items() if n > 0))


def sources(data: dict) -> list[str]:
    out = [f"github.com/{u}" for u in sorted(data.get("github") or {})]
    if data.get("local"):
        out.append("commits recorded on your computers")
    return out


def _window(days: dict[str, int], end: date, n: int = 365) -> list[tuple[date, int]]:
    start = end - timedelta(days=n - 1)
    return [(start + timedelta(i), days.get((start + timedelta(i)).isoformat(), 0)) for i in range(n)]


def stats(days: dict[str, int], end: date | None = None) -> dict:
    end = end or date.today()
    win = _window(days, end)
    total = sum(n for _, n in win)
    active = [(d, n) for d, n in win if n]
    longest = cur = 0
    for _, n in win:
        cur = cur + 1 if n else 0
        longest = max(longest, cur)
    current = 0
    for _, n in reversed(win):
        if not n:
            break
        current += 1
    wk = [0] * 7
    for d, n in win:
        wk[d.weekday()] += n
    busiest = max(active, key=lambda x: (x[1], x[0])) if active else None
    years: dict[str, int] = {}
    for d, n in days.items():
        years[d[:4]] = years.get(d[:4], 0) + n
    return {"total": total, "active_days": len(active), "longest_streak": longest, "current_streak": current,
            "busiest_day": (busiest[0].isoformat(), busiest[1]) if busiest else None,
            "busiest_weekday": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
                                "Sunday"][wk.index(max(wk))] if total else None,
            "per_active_day": round(total / len(active), 1) if active else 0, "years": dict(sorted(years.items()))}


def summary(s: dict) -> str:
    if not s["total"]:
        return "No commits recorded in the last 12 months."
    bd = s["busiest_day"]
    return (f"{s['total']:,} commits in the last 12 months on {s['active_days']} days · longest streak "
            f"{s['longest_streak']} days · busiest day {bd[0]} ({bd[1]}) · most active on {s['busiest_weekday']}s")


COLORS = ["#eef1f6", "#c6dbf7", "#7fb0ee", "#2f7be0", "#0052cc"]  # matches cvprism's proof-link blue


def svg(days: dict[str, int], end: date | None = None, sources: list[str] | None = None, title: str = "") -> str:
    end = end or date.today()
    s = stats(days, end)
    first = end - timedelta(days=364)
    first -= timedelta(days=(first.weekday() + 1) % 7)  # start on a Sunday, like GitHub
    vals = sorted(n for _, n in _window(days, end) if n)
    q = [vals[int(len(vals) * f)] for f in (0.25, 0.5, 0.75)] if vals else [1, 2, 3]

    def level(n: int) -> int:
        return 0 if n == 0 else 1 if n <= q[0] else 2 if n <= q[1] else 3 if n <= q[2] else 4

    cell, gap, left, top = 11, 3, 34, 38
    rects, months, d, col = [], [], first, 0
    last_month = None
    while d <= end:
        row = (d.weekday() + 1) % 7
        if d.month != last_month and row == 0:
            months.append((col, f"{d:%b}"))
            last_month = d.month
        n = days.get(d.isoformat(), 0)
        rects.append(f'<rect x="{left + col * (cell + gap)}" y="{top + row * (cell + gap)}" width="{cell}" '
                     f'height="{cell}" rx="2" fill="{COLORS[level(n)]}"><title>{n} commit{"s" if n != 1 else ""} '
                     f'on {d:%d %b %Y}</title></rect>')
        if row == 6:
            col += 1
        d += timedelta(days=1)
    width = left + (col + 1) * (cell + gap) + 10
    labels = [f'<text x="{left + c * (cell + gap)}" y="{top - 6}">{m}</text>'
              for i, (c, m) in enumerate(months) if i + 1 == len(months) or months[i + 1][0] - c >= 3]
    height = top + 7 * (cell + gap) + 52
    e = _html.escape
    legend_x = width - 10 - 5 * (cell + gap) - 70
    legend = "".join(f'<rect x="{legend_x + 34 + i * (cell + gap)}" y="{height - 40}" width="{cell}" height="{cell}" '
                     f'rx="2" fill="{c}"/>' for i, c in enumerate(COLORS))
    src = " + ".join(sources or [])
    caption = (f"{s['active_days']} active days · longest streak {s['longest_streak']} days · busiest day "
               f"{s['busiest_day'][0]} ({s['busiest_day'][1]}) · most active on {s['busiest_weekday']}s"
               if s["total"] else "No commits recorded yet")
    head = e(title or f"{s['total']:,} commits in the last 12 months")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-label="{head}" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="10" '
            f'fill="#57606a"><rect width="100%" height="100%" fill="#ffffff"/>'
            f'<text x="{left}" y="14" font-size="13" font-weight="600" fill="#1f2328">{head}</text>'
            + "".join(labels)
            + f'<text x="4" y="{top + 1 * (cell + gap) + 9}">Mon</text><text x="4" y="{top + 3 * (cell + gap) + 9}">Wed'
              f'</text><text x="4" y="{top + 5 * (cell + gap) + 9}">Fri</text>'
            + "".join(rects)
            + f'<text x="{left}" y="{height - 31}">{e(caption)}</text>'
              f'<text x="{left}" y="{height - 14}">Sources: {e(src or "none yet")}</text>'
              f'<text x="{legend_x}" y="{height - 31}">Less</text>{legend}'
              f'<text x="{legend_x + 34 + 5 * (cell + gap) + 4}" y="{height - 31}">More</text></svg>\n')


def for_vault(vault: Path) -> tuple[str, str] | None:
    """(svg, one-line summary) when the vault has any activity, else None."""
    data = read(vault)
    days = combined(data)
    if not days:
        return None
    return svg(days, sources=sources(data)), summary(stats(days))
