"""Folder picking for the app: system dialog with an in-page fallback."""
from __future__ import annotations

import subprocess

import pytest

from cvprism.app import folders


def test_listing_shows_only_visible_subfolders(tmp_path):
    (tmp_path / "b-folder").mkdir()
    (tmp_path / "A-folder").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "secret.txt").write_text("x")
    here, parent, subs = folders.listing(str(tmp_path))
    assert here == str(tmp_path.resolve())
    assert parent == str(tmp_path.resolve().parent)
    assert [n for n, _ in subs] == ["A-folder", "b-folder"]
    assert all(p.startswith(here) for _, p in subs)


def test_listing_of_missing_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        folders.listing(str(tmp_path / "nope"))


def test_listing_is_capped(tmp_path, monkeypatch):
    monkeypatch.setattr(folders, "MAX_ENTRIES", 3)
    for i in range(6):
        (tmp_path / f"d{i}").mkdir()
    assert len(folders.listing(str(tmp_path))[2]) == 3


def test_shortcuts_exist_and_include_home(home):
    sc = folders.shortcuts()
    labels = [l for l, _ in sc]
    assert "Home" in labels
    from pathlib import Path

    assert all(Path(p).is_dir() for _, p in sc)


def test_pick_native_returns_chosen_path(monkeypatch, tmp_path):
    def fake_run(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 0, stdout=str(tmp_path) + "\n", stderr="")

    monkeypatch.setattr(folders.subprocess, "run", fake_run)
    assert folders.pick_native("Choose", str(tmp_path)) == str(tmp_path)


def test_pick_native_cancel_returns_empty(monkeypatch):
    monkeypatch.setattr(folders.subprocess, "run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout="\n", stderr=""))
    assert folders.pick_native("Choose") == ""


def test_pick_native_without_tk_is_unavailable(monkeypatch):
    monkeypatch.setattr(folders.subprocess, "run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 3, stdout="", stderr="no tkinter"))
    with pytest.raises(folders.PickerUnavailable):
        folders.pick_native("Choose")


def test_pick_native_timeout_is_unavailable(monkeypatch):
    def boom(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, 1)

    monkeypatch.setattr(folders.subprocess, "run", boom)
    with pytest.raises(folders.PickerUnavailable):
        folders.pick_native("Choose")


def test_browser_html_escapes_and_links_back(tmp_path):
    (tmp_path / "R&D 'x'").mkdir()
    html = folders.browser_html(str(tmp_path), field="folder", back="/drive",
                                href=lambda q: "/folders?" + q)
    assert "R&amp;D &#x27;x&#x27;" in html and "R&D 'x'" not in html
    assert "Use this folder" in html
    assert "/drive?folder=" in html
