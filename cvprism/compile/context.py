"""Portable career context for any AI (ADR-020).

One compact line per evidence card, oldest first, plus a per-skill growth summary, fitted to a token
budget. Readable by Claude, Gemini, Codex, ChatGPT or a local model, pasted, attached or served via MCP.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .. import paths, yamlio
from ..hub.registry import build_registry, display_name, seed, work_time
from .evidence import LinkIndex, card_proof, short_url

LEGEND = ("How to use: every line below is evidence recorded by cvprism. Use only these facts and cite card ids "
          "(c_...) for anything you write. Depth: L1 used, L2 applied, L3 built, L4 led/production, "
          "L5 published/taught. Proof: public = anyone can open the link; private repo = closed-source work, "
          "skill is real; captured = recorded automatically when it happened; self = self-reported.")


def estimate_tokens(text: str) -> int:
    """~4 characters per token for English and compact data: a conservative, model-neutral estimate."""
    return math.ceil(len(text) / 4)


def _when(c: dict) -> str:
    return work_time(c)[:7]


def _project_display(profile: dict, ctx: str | None) -> str | None:
    if not ctx:
        return None
    p = next((p for p in profile.get("projects") or [] if p.get("ctx") == ctx), None)
    return (p or {}).get("display")


def compact_line(card: dict, profile: dict, index: LinkIndex) -> str:
    from .draft import normnum_in, result_phrase

    proof = card_proof(card, profile, index)
    if proof.links:
        pr = "public " + short_url(proof.links[0])
    elif proof.label:
        pr = "private repo"
    else:
        pr = {"captured": "captured", "self-reported": "self"}.get(proof.level, proof.level)
    txt = card["txt"]
    if card.get("r") and normnum_in(card["r"]["val"], txt) is False:
        txt = txt.rstrip(". ") + f" ({result_phrase(card['r'])})"
    proj = _project_display(profile, card.get("ctx"))
    if proj:
        txt = f"[{proj}] {txt}"
    return f"{_when(card)} | L{card['d']} | {','.join(card['s'])} | {txt} | {pr} | {card['id']}"


@dataclass
class ContextResult:
    text: str
    tokens: int
    shown: int
    omitted: int


def _load(cfg: dict) -> tuple[list[dict], dict, dict, LinkIndex]:
    from ..hub.merge import read_cards, read_usage
    from ..sync.outbox import Outbox

    own = list(Outbox(paths.outbox_dir(), cfg["device_id"]).iter_cards())
    if cfg.get("role") == "hub" and cfg.get("vault_path"):
        v = Path(cfg["vault_path"])
        hidden = set()
        for f in ("suppressed.txt", "purged.txt"):
            if (v / f).is_file():
                hidden |= set((v / f).read_text(encoding="utf-8").split())
        cards = [c for c in read_cards(v) if c["id"] not in hidden]
        ids = {c["id"] for c in cards}
        cards += [c for c in own if c["id"] not in ids and c["id"] not in hidden]
        profile = (yamlio.load(v / "profile.yaml") if (v / "profile.yaml").is_file() else {}) or {}
        return cards, profile, read_usage(v), LinkIndex.load(v)
    return own, {}, {}, LinkIndex()


def _relevance(card: dict, terms: set[str], now: datetime) -> float:
    years = max(0.0, (now - datetime.fromisoformat(work_time(card).replace("Z", "+00:00"))).days / 365.25)
    score = int(card["d"]) + 2 * math.exp(-years / 3) + (1 if card.get("r") else 0)
    if terms:
        score += 4 * len(terms & set(card["s"]))
    return score


def build_context(cfg: dict, *, max_tokens: int = 4000, role: str | None = None, jd_text: str | None = None,
                  since: str | None = None, fmt: str = "md") -> ContextResult:
    cards, profile, usage, index = _load(cfg)
    if since:
        cards = [c for c in cards if _when(c) >= since[:7]]
    cards = sorted(cards, key=lambda c: (work_time(c), c["id"]))
    reg = build_registry(cards, vault_id="00000000-0000-4000-8000-000000000000", epoch=1, rev=0,
                         generated="", usage=usage)["skills"] if cards else {}
    terms: set[str] = set()
    if jd_text:
        from .jd import extract_jd_deterministic

        terms = set(extract_jd_deterministic(jd_text)["skills"])
    elif role:
        from .roles import load_role

        r = load_role(role, Path(cfg["vault_path"]) if cfg.get("vault_path") else None)
        terms = set((r.get("include") or {}).get("skills_any") or []) | {
            s for s in reg if set(reg[s].get("dom") or []) & set((r.get("include") or {}).get("dom") or [])}
    now = datetime.now(timezone.utc)
    rel = {c["id"]: _relevance(c, terms, now) for c in cards}

    name = (profile.get("person") or {}).get("name") or "the candidate"
    positions = [f"- {p.get('start')} → {p.get('end') or 'now'} · {p.get('title')}, {p.get('org')}"
                 for p in sorted(profile.get("positions") or [], key=lambda p: str(p.get("start")))]

    def growth_line(slug: str) -> str:
        e = reg[slug]
        nm = e.get("name") or (seed().get(slug) or {}).get("name") or display_name(slug)
        steps = " → ".join(f"L{d} {m}" for m, d in e.get("hist") or [])
        tail = f" · {e['n']} card(s)"
        if e.get("months"):
            tail += f" · evidence in {e['months']} month(s)"
        if e.get("uses", 0) > e["n"]:
            tail += f" · {e['uses']} recorded uses"
        return f"- {nm}: {steps}{tail}"

    growth_order = sorted(reg, key=lambda s: (-(4 if s in terms else 0) - reg[s]["max_d"], -reg[s].get("uses", 0), s))
    lines = {c["id"]: compact_line(c, profile, index) for c in cards}

    if fmt == "json":
        chosen = _fit_cards(cards, rel, lines, max_tokens * 4)
        data = {"person": name, "generated": now.strftime("%Y-%m-%d"), "legend": LEGEND,
                "positions": profile.get("positions") or [],
                "skills": {s: {k: reg[s].get(k) for k in ("name", "hist", "max_d", "n", "months", "uses")}
                           for s in growth_order},
                "cards": [{"id": c["id"], "when": _when(c), "depth": c["d"], "skills": c["s"],
                           "text": lines[c["id"]].split(" | ")[3], "proof": lines[c["id"]].split(" | ")[4]}
                          for c in cards if c["id"] in chosen]}
        text = json.dumps(data, ensure_ascii=False, indent=1)
        return ContextResult(text, estimate_tokens(text), len(data["cards"]), len(cards) - len(data["cards"]))

    span = f"{_when(cards[0])} → {_when(cards[-1])}" if cards else "no evidence yet"
    head = [f"# Career context: {name}", "",
            f"cvprism evidence ledger · {len(cards)} evidence card(s) · {span} · generated {now:%Y-%m-%d}", "",
            LEGEND, ""]
    if positions:
        head += ["## Positions", *positions, ""]
    budget = max_tokens * 4  # in characters
    base = "\n".join(head) + "\n## Skill growth\n\n## Timeline (oldest first)\n" + "x" * 90  # room for the note
    room = budget - len(base)
    growth: list[str] = []
    for s in growth_order:
        g = growth_line(s)
        if len(g) + 1 > room * 0.4 - sum(len(x) + 1 for x in growth):
            break
        growth.append(g)
    room -= sum(len(x) + 1 for x in growth)
    chosen = _fit_cards(cards, rel, lines, room)
    timeline = [lines[c["id"]] for c in cards if c["id"] in chosen]
    omitted = len(cards) - len(timeline)
    body = head + ["## Skill growth", *growth, "", "## Timeline (oldest first)", *timeline]
    if omitted:
        body += ["", f"({omitted} older or less relevant card(s) not shown; their skills are summarised under "
                     f"Skill growth.)"]
    text = "\n".join(body).rstrip() + "\n"
    return ContextResult(text, estimate_tokens(text), len(timeline), omitted)


def _fit_cards(cards: list[dict], rel: dict, lines: dict, room_chars: int) -> set[str]:
    chosen: set[str] = set()
    used = 0
    for c in sorted(cards, key=lambda c: -rel[c["id"]]):
        n = len(lines[c["id"]]) + 1
        if used + n > room_chars:
            continue
        chosen.add(c["id"])
        used += n
    return chosen


def skill_history_text(cfg: dict, skill: str) -> str:
    from ..novelty.filter import Knowledge

    cards, profile, usage, index = _load(cfg)
    slug = Knowledge.from_registry(None).resolve_alias(skill)
    mine = sorted((c for c in cards if slug in c["s"]), key=lambda c: (work_time(c), c["id"]))
    if not mine:
        return f"No evidence for '{skill}' yet."
    reg = build_registry(cards, vault_id="00000000-0000-4000-8000-000000000000", epoch=1, rev=0, generated="",
                         usage=usage)["skills"][slug]
    steps = " → ".join(f"L{d} ({m})" for m, d in reg.get("hist") or [])
    out = [f"{reg['name']}: {steps}", f"{reg['n']} card(s), evidence in {reg.get('months', 0)} month(s), "
                                      f"{reg.get('uses', reg['n'])} recorded uses", ""]
    out += [compact_line(c, profile, index) for c in mine]
    return "\n".join(out) + "\n"


def timeline_text(cfg: dict, since: str | None = None) -> str:
    cards, profile, _usage, index = _load(cfg)
    if since:
        cards = [c for c in cards if _when(c) >= since[:7]]
    by_year: dict[str, list[dict]] = {}
    for c in sorted(cards, key=lambda c: (work_time(c), c["id"])):
        by_year.setdefault(_when(c)[:4], []).append(c)
    out = []
    for year, cs in by_year.items():
        top = max(int(c["d"]) for c in cs)
        out.append(f"{year}  ({len(cs)} card(s), deepest L{top})")
        for c in cs:
            out.append(f"  {_when(c)}  L{c['d']}  {c['txt'][:90]}")
        out.append("")
    return "\n".join(out) if out else "No evidence yet.\n"
