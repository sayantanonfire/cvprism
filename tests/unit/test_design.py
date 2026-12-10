"""The app's look and feel: sidebar groups, progress, friendly empty pages, each message once."""
from __future__ import annotations

import html

from cvprism.app import guide, pages


def _page(cfg=None, active="/"):
    return pages.layout("Home", active, "<p>x</p>", role="hub", cfg=cfg or {"role": "hub"}).decode("utf-8")


def test_sidebar_groups_every_page_with_icons_and_marks_the_current_one():
    out = _page(active="/build")
    for group in ("Your memory", "Make", "Share &amp; settings"):
        assert f"<div class='group'>{group}</div>" in out
    assert out.index("Your memory") < out.index(">Make<") < out.index("Share &amp; settings")
    assert '<a href="/build" aria-current=page><svg' in out
    assert out.split("<body>")[1].count("aria-current=page") == 1
    assert "class='help'" in out                              # help sits at the bottom


def test_small_windows_get_a_menu_button_that_works_without_script():
    out = _page()
    assert "<input type='checkbox' id='nav-t' class='nav-t'>" in out and "<label for='nav-t'" in out
    assert ".nav-t:checked~nav.groups{display:flex}" in pages.CSS


def test_getting_started_shows_progress():
    steps = [guide.Step("A", "why", "/a", True), guide.Step("B", "why", "/b", False),
             guide.Step("C", "why", "/c", False)]
    out = guide.checklist_html(steps)
    assert "role='progressbar' aria-valuenow='33'" in out and "width:33%" in out
    assert "Do this now" in out and "class='open'" in out


def test_empty_pages_have_one_clear_button():
    for out in (pages.cards_page([]), pages.build_form([], True, achievements=0)):
        assert "<div class='empty'>" in out and "<a class='button' href='/import'>Import an old CV</a>" in out
    assert "aren't any yet" in html.unescape(pages.build_form([], True, achievements=0))


def test_memory_page_says_each_thing_once():
    hl = {"achievements": 0, "skills": 0, "added_30d": 0, "last_added_days": None, "last_sync_days": None,
          "helper_running": False, "connected": True,
          "warnings": ["Automatic updates are off: new work is only recorded when you add it.", "Not synced yet.",
                       "Nothing new for 40 days. Add what you've done lately."]}
    out = pages.memory_page(hl, "", 0, "standard", True)
    assert out.count("Automatic updates are off") == 1          # in its own box, not again as a warning
    assert "class='warn'>⚠ Not synced yet" not in out
    assert "Nothing new for 40 days" in out                     # a warning with no box still shows


def test_text_is_readable():
    assert "font:16px/1.6" in pages.CSS                          # not smaller than 16px body text
    assert "--muted:#4D586A" in pages.CSS                       # grey text dark enough on white (> 4.5:1)
    assert ":focus-visible{outline:3px" in pages.CSS             # keyboard users see where they are
