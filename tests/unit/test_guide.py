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
    base = dict(achievements=0, links=0, projects=0, projects_unset=0, built=False, drive=False, is_hub=True,
                helper=False)
    base.update(kw)
    return base


def test_checklist_new_user_starts_at_step_one():
    steps = guide.checklist(state())
    assert [s.done for s in steps] == [False] * 6
    assert steps[0].href in ("/import", "/add") and "career memory" in steps[0].title.lower()
    assert steps[1].href == "/memory"
    assert steps[-1].optional


def test_checklist_ticks_from_real_data():
    steps = guide.checklist(state(achievements=3, links=1, projects=2, projects_unset=0, built=True, helper=True))
    assert [s.done for s in steps[:5]] == [True] * 5
    assert guide.all_required_done(steps)


def test_projects_step_done_when_there_are_no_projects_but_achievements_exist():
    steps = guide.checklist(state(achievements=2, projects=0))
    assert steps[3].done


def test_checklist_html_folds_when_done():
    done = guide.checklist(state(achievements=3, links=1, projects=1, built=True, drive=True, helper=True))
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


def test_menu_hides_main_computer_pages_on_extra_computers():
    from cvprism.app import features

    keys = lambda role, g: [f.key for f in features.menu({"role": role}, g)]  # noqa: E731
    assert "projects" in keys("hub", "more") and "drive" in keys("hub", "more")
    assert "projects" not in keys("spoke", "more") and "drive" not in keys("spoke", "more")
    assert keys("hub", "main")[:2] == ["home", "memory"]
