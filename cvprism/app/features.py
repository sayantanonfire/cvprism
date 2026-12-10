"""Every page of the app, declared once.

The menu, the page titles, the 'What is this page for?' boxes and access checks all read this list, so adding a
page is one line here plus its handler. `plan` says which plan a feature belongs to. Today everything is in the
free, open-source plan. If paid extras are added later (for example hosted sync or premium CV designs), give them
another plan name and teach `active_plans()` how to recognise a paid plan. Nothing else has to change.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    key: str
    title: str
    path: str
    group: str = "main"     # main menu, "more" menu, or "help"
    plan: str = "free"
    hub_only: bool = False  # needs the main computer (it has the full career history)


FEATURES: tuple[Feature, ...] = (
    Feature("home", "Home", "/"),
    Feature("memory", "Career memory", "/memory"),
    Feature("add", "Add achievement", "/add"),
    Feature("import", "Import", "/import"),
    Feature("cards", "Achievements", "/cards"),
    Feature("build", "Build a CV", "/build"),  # on extra computers it explains where CVs are made
    Feature("letter", "Cover letter", "/letter"),
    Feature("computers", "My computers", "/computers", group="more"),
    Feature("projects", "Projects", "/projects", group="more", hub_only=True),
    Feature("drive", "Google Drive", "/drive", group="more", hub_only=True),
    Feature("verify", "Verify page & QR code", "/verify", group="more", hub_only=True),
    Feature("portfolio", "Web portfolio", "/portfolio", group="more", hub_only=True),
    Feature("activity", "Commit activity", "/activity", group="more"),
    Feature("watch", "Folders to watch", "/watch", group="more"),
    Feature("updates", "Updates", "/updates", group="more"),
    Feature("help", "Help", "/help", group="help"),
)

BY_KEY = {f.key: f for f in FEATURES}
BY_PATH = {f.path: f for f in FEATURES}


def active_plans(cfg: dict | None) -> set[str]:
    """The plans this installation may use. The single place a future licence check would go."""
    return {"free"}


def allowed(key: str, cfg: dict | None) -> bool:
    f = BY_KEY.get(key)
    return f is not None and f.plan in active_plans(cfg)


def menu(cfg: dict | None, group: str) -> list[Feature]:
    extra = (cfg or {}).get("role") == "spoke"
    return [f for f in FEATURES if f.group == group and allowed(f.key, cfg) and not (extra and f.hub_only)]
