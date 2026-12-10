"""A wrong shared meeting folder can be removed, and it never stops the rest of sync."""
from __future__ import annotations

from cvprism import config
from cvprism.app.server import AppServer
from cvprism.setup.wizard import configure
from cvprism.sync.engine import sync
from tests.unit.test_app import Client


def _unreachable(tmp_path):
    """A folder that can't exist: its parent is a file (like a Drive letter that isn't there)."""
    f = tmp_path / "not-a-folder"
    f.write_text("x", encoding="utf-8")
    return f / "My Drive" / "cvprism"


def test_unreachable_drive_folder_does_not_stop_local_sync(home, tmp_path):
    bad = _unreachable(tmp_path)
    cfg = configure(name="pc", role="hub", vault_path=tmp_path / "vault", adapters=[f"gdrive:{bad}"])
    lines = sync(cfg).lines
    assert any(ln.startswith("gdrive:") and "unavailable" in ln for ln in lines), lines
    assert any(ln.startswith("hub: merged") for ln in lines), lines
    assert any(ln.startswith("local:") for ln in lines), lines


def test_hub_never_creates_a_folder_tree_where_the_parent_is_missing(home, tmp_path):
    bad = tmp_path / "gone" / "My Drive" / "cvprism"
    cfg = configure(name="pc", role="hub", vault_path=tmp_path / "vault", adapters=[f"gdrive:{bad}"])
    lines = sync(cfg).lines
    assert not (tmp_path / "gone").exists()
    assert any(ln.startswith("gdrive:") and "unavailable" in ln for ln in lines), lines


def _app():
    s = AppServer()
    s.start()
    return s, Client(s).login()


def test_wrong_meeting_folder_can_be_removed_and_replaced(home, tmp_path):
    wrong, right = tmp_path / "wrong", tmp_path / "right"
    wrong.mkdir()
    right.mkdir()
    configure(name="pc", role="hub", vault_path=tmp_path / "vault", adapters=[f"gdrive:{wrong}"])
    s, c = _app()
    try:
        code, body, _ = c.get("/computers")
        assert code == 200 and "Remove" in body
        code, body, _ = c.post("/computers", {"action": "add", "kind": "gdrive", "folder": str(right)})
        assert code == 200, body[-600:]
        name = next(a["name"] for a in config.load_device()["adapters"] if a.get("path") == str(wrong))
        code, body, _ = c.post("/computers", {"action": "remove", "name": name})
        assert code == 200 and "removed" in body.lower(), body[-600:]
        paths_left = [a.get("path") for a in config.load_device()["adapters"]]
        assert str(wrong) not in paths_left and str(right) in paths_left
        assert str((tmp_path / "vault").resolve()) in paths_left  # the main computer's own folder stays
    finally:
        s.stop()


def test_main_computers_own_folder_cannot_be_removed(home, tmp_path):
    configure(name="pc", role="hub", vault_path=tmp_path / "vault")
    s, c = _app()
    try:
        code, body, _ = c.post("/computers", {"action": "remove", "name": "local"})
        assert code == 400
        assert any(a["type"] == "local" for a in config.load_device()["adapters"])
    finally:
        s.stop()


def test_main_computer_with_only_its_own_folder_can_sync_now(home, tmp_path):
    configure(name="pc", role="hub", vault_path=tmp_path / "vault")
    s, c = _app()
    try:
        for page in ("/computers", "/memory"):
            code, body, _ = c.get(page)
            assert code == 200 and "name='action' value='sync'" in body, page
        code, body, _ = c.post("/computers", {"action": "sync"})
        assert code == 200 and "Synced" in body, body[-600:]
    finally:
        s.stop()


def test_wrong_drive_copy_folder_can_be_turned_off(home, tmp_path):
    drive = tmp_path / "Wrong Drive"
    drive.mkdir()
    configure(name="pc", role="hub", vault_path=tmp_path / "vault")
    s, c = _app()
    try:
        c.post("/drive", {"action": "set", "folder": str(drive), "formats": "pdf"})
        assert (config.load_device().get("cloud") or {}).get("folder")
        code, body, _ = c.get("/drive")
        assert "Stop using this folder" in body
        code, body, _ = c.post("/drive", {"action": "off"})
        assert code == 200 and "no longer copies" in body, body[-600:]
        cloud = config.load_device().get("cloud") or {}
        assert not cloud.get("folder") and not cloud.get("auto")
        assert "Choose the folder" in c.get("/drive")[1]
    finally:
        s.stop()


LINK = "https://drive.google.com/drive/folders/1AbCdEf?usp=sharing"


def test_a_drive_web_link_explains_which_folder_to_pick(home, tmp_path):
    import pytest

    from cvprism.sync.adapters import parse_spec

    with pytest.raises(ValueError, match="Google Drive for desktop"):
        parse_spec(f"gdrive:{LINK}")
    configure(name="pc", role="hub", vault_path=tmp_path / "vault")
    s, c = _app()
    try:
        code, body, _ = c.post("/computers", {"action": "add", "kind": "gdrive", "folder": LINK})
        assert code == 400 and "Google Drive for desktop" in body
        code, body, _ = c.post("/drive", {"action": "set", "folder": LINK, "formats": "pdf"})
        assert code == 400 and "Google Drive for desktop" in body
    finally:
        s.stop()
