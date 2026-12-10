"""Updates from inside cvprism (check once a day, install where cvprism lives)."""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import zipfile
from datetime import datetime, timedelta, timezone

import pytest

from cvprism import __version__, paths, update
from cvprism.update import Release, UpdateError


def test_versions_compare_as_numbers_and_skip_prereleases():
    assert update.newer("1.10.0", "1.9.9")
    assert not update.newer("1.9.10", "1.10.0")
    assert not update.newer("2.0.0rc1", "1.0.0")
    assert not update.newer(None)
    assert not update.newer(__version__)


def _fetcher(v="99.0.0", calls=None):
    def f():
        if calls is not None:
            calls.append(1)
        return Release(v, "https://files.example/cvprism-99.0.0-py3-none-any.whl", "ab" * 32)
    return f


def test_check_runs_at_most_once_a_day_and_can_be_turned_off(home):
    calls: list = []
    c = update.check({}, fetcher=_fetcher(calls=calls))
    assert c["latest"] == "99.0.0" and len(calls) == 1
    update.check({}, fetcher=_fetcher(calls=calls))
    assert len(calls) == 1                                       # cached
    assert update.available({}) == "99.0.0"
    old = json.loads(paths.home().joinpath("state", "update.json").read_text(encoding="utf-8"))
    old["checked"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    paths.home().joinpath("state", "update.json").write_text(json.dumps(old), encoding="utf-8")
    off = {"updates": {"check": False}}
    update.check(off, fetcher=_fetcher(calls=calls))
    assert len(calls) == 1 and update.available(off) is None     # off: no request, no notice
    update.check({}, fetcher=_fetcher(calls=calls))
    assert len(calls) == 2                                       # stale: checks again
    update.check(off, force=True, fetcher=_fetcher(calls=calls))
    assert len(calls) == 3                                       # "Check now" always asks


def test_background_check_never_raises_but_check_now_explains(home):
    def down():
        raise UpdateError("Couldn't reach PyPI")
    assert "error" in update.check({}, fetcher=down)
    with pytest.raises(UpdateError, match="PyPI"):
        update.check({}, force=True, fetcher=down)


def test_kind_of_installation(tmp_path):
    assert update.kind() in ("pip", "dev")                       # this test run is never the zip
    root = tmp_path / "cvprism-windows"
    (root / "python").mkdir(parents=True)
    (root / "python" / "python.exe").write_bytes(b"")
    (root / "lib" / "cvprism").mkdir(parents=True)
    assert update.bundle_root(root / "lib" / "cvprism") == root
    assert update.bundle_root(tmp_path) is None


def test_developer_copy_is_never_updated_from_the_app(home):
    with pytest.raises(UpdateError, match="git pull"):
        update.install({}, how="dev")


def test_pip_install_asks_pip_for_the_exact_new_version(home, monkeypatch):
    monkeypatch.setattr(update, "fetch", _fetcher("99.0.0"))
    seen = {}

    def runner(argv, **kw):
        seen["argv"] = argv
        return subprocess.CompletedProcess(argv, 0, "", "")
    msg, mode = update.install({}, how="pip", runner=runner, background=False)
    assert seen["argv"][1:4] == ["-m", "pip", "install"] and "cvprism==99.0.0" in seen["argv"]
    assert "99.0.0" in msg and mode == "done"

    def fails(argv, **kw):
        return subprocess.CompletedProcess(argv, 1, "", "ERROR: no space left")
    with pytest.raises(UpdateError, match="no space left"):
        update.install({}, how="pip", runner=fails, background=False)


def test_already_newest_does_nothing(home, monkeypatch):
    monkeypatch.setattr(update, "fetch", _fetcher(__version__))
    msg, mode = update.install({}, how="pip", runner=lambda *a, **k: 1 / 0)
    assert "already have" in msg and mode == "none"


def test_on_windows_pip_updates_run_in_a_helper_after_cvprism_closes(home, monkeypatch):
    monkeypatch.setattr(update, "fetch", _fetcher("99.0.0"))
    started = []
    msg, mode = update.install({}, how="pip", background=True, relaunch=True,
                               spawner=lambda v, relaunch: started.append((v, relaunch)))
    assert mode == "background" and started == [("99.0.0", True)] and "closes now" in msg


def test_helper_script_is_valid_python_that_never_imports_cvprism():
    import ast

    tree = ast.parse(update.HELPER)
    names = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
             for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(str(x).startswith("cvprism") for x in names)


# ---- the Windows zip ---------------------------------------------------------------------------------------

def _wheel(version="99.0.0", requires=("PyYAML",)) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("cvprism/__init__.py", f'__version__ = "{version}"\n')
        z.writestr("cvprism/new_module.py", "X = 1\n")
        meta = "Metadata-Version: 2.1\nName: cvprism\nVersion: %s\n" % version
        meta += "".join(f"Requires-Dist: {r}\n" for r in requires)
        meta += 'Requires-Dist: rendercv ; extra == "pdf"\n'
        z.writestr(f"cvprism-{version}.dist-info/METADATA", meta)
    return buf.getvalue()


def _bundle(tmp_path):
    root = tmp_path / "cvprism-windows"
    (root / "python").mkdir(parents=True)
    (root / "python" / "python.exe").write_bytes(b"")
    pkg = root / "lib" / "cvprism"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
    (pkg / "old_module.py").write_text("", encoding="utf-8")
    (root / "lib" / "cvprism-1.0.0.dist-info").mkdir()
    (root / "lib" / "PyYAML-6.0.dist-info").mkdir()
    return root


def test_zip_update_swaps_the_package_after_checking_the_fingerprint(tmp_path):
    root = _bundle(tmp_path)
    data = _wheel()
    info = {"latest": "99.0.0", "wheel_url": "https://x/w.whl", "sha256": hashlib.sha256(data).hexdigest()}
    update.install_wheel_into_bundle(info, root=root, downloader=lambda url: data)
    lib = root / "lib"
    assert update.on_disk_version(lib / "cvprism") == "99.0.0"
    assert (lib / "cvprism" / "new_module.py").is_file() and not (lib / "cvprism" / "old_module.py").exists()
    assert (lib / "cvprism-99.0.0.dist-info").is_dir() and not (lib / "cvprism-1.0.0.dist-info").exists()
    assert (lib / "PyYAML-6.0.dist-info").is_dir()
    assert sorted(p.name for p in root.iterdir()) == ["lib", "python"]  # no leftovers


def test_zip_update_refuses_a_wrong_download_and_changes_nothing(tmp_path):
    root = _bundle(tmp_path)
    info = {"latest": "99.0.0", "wheel_url": "https://x/w.whl", "sha256": "0" * 64}
    with pytest.raises(UpdateError, match="fingerprint"):
        update.install_wheel_into_bundle(info, root=root, downloader=lambda url: _wheel())
    assert update.on_disk_version(root / "lib" / "cvprism") == "1.0.0"


def test_zip_update_with_new_libraries_says_to_download_the_new_zip(tmp_path):
    root = _bundle(tmp_path)
    data = _wheel(requires=("PyYAML", "brand-new-lib"))
    info = {"latest": "99.0.0", "wheel_url": "https://x/w.whl", "sha256": hashlib.sha256(data).hexdigest()}
    with pytest.raises(UpdateError, match="brand-new-lib"):
        update.install_wheel_into_bundle(info, root=root, downloader=lambda url: data)
    assert update.on_disk_version(root / "lib" / "cvprism") == "1.0.0"


def test_every_module_compiles_without_warnings():
    """A bad escape like "G:\\My Drive" in a normal string shipped once; never again."""
    import warnings
    from pathlib import Path

    import cvprism

    for f in Path(cvprism.__file__).parent.rglob("*.py"):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            compile(f.read_text(encoding="utf-8"), str(f), "exec")


# ---- in the app ----------------------------------------------------------------------------------------------

def _app(tmp_path):
    from cvprism.app.server import AppServer
    from cvprism.setup.wizard import configure
    from tests.unit.test_app import Client

    configure(name="pc", role="hub", vault_path=tmp_path / "vault")
    s = AppServer()
    s.start()
    return s, Client(s).login()


def test_app_shows_a_notice_and_updates_with_one_click(home, tmp_path, monkeypatch):
    from cvprism import config

    monkeypatch.setattr(update, "fetch", _fetcher("99.0.0"))
    monkeypatch.setattr(update, "kind", lambda: "pip")
    calls = []
    monkeypatch.setattr(update, "start_helper", lambda v, relaunch=False, detach=True: calls.append((v, relaunch)))
    monkeypatch.setattr(update, "use_helper", lambda: True)  # same on every OS in tests: never runs real pip
    monkeypatch.setattr(update.subprocess, "run", lambda *a, **k: 1 / 0)
    s, c = _app(tmp_path)
    restarted = []
    s.on_updated = lambda relaunch=True: restarted.append(relaunch)
    try:
        assert "is available" not in c.get("/")[1]              # nothing known yet: no notice
        code, body, _ = c.post("/updates", {"action": "check"})
        assert code == 200 and "cvprism 99.0.0 is available" in body and "Update now" in body
        assert "cvprism 99.0.0 is available (you have" in c.get("/")[1]   # the bar on every page
        code, body, _ = c.post("/updates", {"action": "install"})
        assert code == 200 and "restarting" in body, body[body.find("<main>"):][:900]
        assert calls == [("99.0.0", True)]           # the helper installs it and reopens cvprism
        import time
        for _ in range(50):
            if restarted:
                break
            time.sleep(0.05)
        assert restarted == [False]                          # the app closes; the helper reopens it
        code, body, _ = c.post("/updates", {"action": "settings"})  # box unticked: no daily check
        assert config.load_device()["updates"]["check"] is False
        assert "is available (you have" not in c.get("/")[1]
    finally:
        s.stop()


def test_app_explains_when_pypi_cant_be_reached_and_dev_copies(home, tmp_path, monkeypatch):
    def down():
        raise UpdateError("Couldn't reach PyPI to check for updates")
    monkeypatch.setattr(update, "fetch", down)
    s, c = _app(tmp_path)
    try:
        code, body, _ = c.post("/updates", {"action": "check"})
        assert "reach PyPI" in body
        monkeypatch.setattr(update, "fetch", _fetcher("99.0.0"))
        monkeypatch.setattr(update, "kind", lambda: "dev")
        c.post("/updates", {"action": "check"})
        body = c.get("/updates")[1]
        assert "git pull" in body and "name='action' value='install'" not in body
    finally:
        s.stop()


def test_cli_update_check(home, monkeypatch):
    from typer.testing import CliRunner

    from cvprism.cli import app

    monkeypatch.setattr(update, "fetch", _fetcher("99.0.0"))
    out = CliRunner().invoke(app, ["update", "--check"]).output
    assert "99.0.0 is available" in out
    monkeypatch.setattr(update, "fetch", _fetcher(__version__))
    assert "newest version" in CliRunner().invoke(app, ["update", "--check"]).output


def test_background_helper_notices_new_code_on_disk(tmp_path, monkeypatch):
    from cvprism import cli

    pkg = tmp_path / "cvprism"
    pkg.mkdir()
    (pkg / "__init__.py").write_text(f'__version__ = "{__version__}"\n', encoding="utf-8")
    monkeypatch.setattr(update, "package_dir", lambda: pkg)
    assert not cli.update_changed()
    (pkg / "__init__.py").write_text('__version__ = "99.0.0"\n', encoding="utf-8")
    assert cli.update_changed()                      # the helper restarts itself on the new code
