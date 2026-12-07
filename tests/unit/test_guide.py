"""Built-in guide: '?' pop-ups, page intros, Getting-started checklist, FAQ."""
from __future__ import annotations

import re

from cvprism.app import guide


def test_tip_renders_a_native_popover_with_unique_id():
    a, b = guide.tip("depth"), guide.tip("depth")
    assert "popovertarget=" in a and "popover" in a and "?" in a
    ida = re.search(r'popover id="([^"]+)"', a).group(1)
    idb = re.search(r'popover id="([^"]+)"', b).group(1)
    assert ida != idb
    assert 'aria-label="What does this mean?"' in a


def test_every_tip_is_plain_and_short():
    jargon = ("vault", "spoke", "ctx", "jsonl", "adapter", "evidence card")
    for key, text in guide.TIPS.items():
        assert 20 < len(text) < 420, key
        assert not any(j in text.lower() for j in jargon), (key, text)


def test_unknown_tip_is_empty():
    assert guide.tip("no-such-key") == ""


def test_about_box_for_each_page():
    for page in ("home", "add", "import", "projects", "cards", "build", "drive", "activity", "watch", "computers",
                 "help"):
        assert "What is this page for?" in guide.about(page), page


def state(**kw):
    base = dict(achievements=0, links=0, projects=0, projects_unset=0, built=False, drive=False, is_hub=True)
    base.update(kw)
    return base


def test_checklist_new_user_starts_at_step_one():
    steps = guide.checklist(state())
    assert [s.done for s in steps] == [False, False, False, False, False]
    assert steps[0].href in ("/import", "/add")
    assert steps[-1].optional


def test_checklist_ticks_from_real_data():
    steps = guide.checklist(state(achievements=3, links=1, projects=2, projects_unset=0, built=True))
    assert [s.done for s in steps[:4]] == [True, True, True, True]
    assert guide.all_required_done(steps)


def test_projects_step_done_when_there_are_no_projects_but_achievements_exist():
    steps = guide.checklist(state(achievements=2, projects=0))
    assert steps[2].done


def test_checklist_html_folds_when_done():
    done = guide.checklist(state(achievements=3, links=1, projects=1, built=True, drive=True))
    html = guide.checklist_html(done)
    assert "<details" in html and " open" not in html.split(">")[0]
    todo = guide.checklist_html(guide.checklist(state()))
    assert "<details class='checklist' open" in todo and "Do this now" in todo


def test_spoke_checklist_is_about_connecting():
    steps = guide.checklist(state(is_hub=False))
    assert any("main computer" in s.title.lower() for s in steps)


def test_faq_explains_philosophy_and_network():
    qs = " ".join(q for q, _ in guide.FAQ).lower()
    for must in ("proof", "invent", "private", "ai", "computers", "where"):
        assert must in qs, must
    assert "<svg" in guide.network_figure()


def test_help_page_has_faq_and_network_section():
    page = guide.help_page()
    assert "How your computers work together" in page
    assert page.count("<details") >= len(guide.FAQ)
