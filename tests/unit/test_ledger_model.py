"""Context ledger, data model: work dates, monthly usage that reaches the hub, per-skill growth history."""
from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from cvprism import config, paths
from cvprism.cli import app
from cvprism.hub.registry import build_registry
from cvprism.novelty.counters import Counters
from cvprism.novelty.ids import card_id
from cvprism.sync.outbox import Outbox
from tests.conftest import FIXTURES
from tests.conftest_sync import as_device, read_jsonl

runner = CliRunner()


def cli(*args):
    res = runner.invoke(app, list(args))
    assert res.exit_code == 0, res.output
    return res.output


def mk(**kw):
    c = {"v": 1, "k": "skill", "why": "new_skill", "r": None, "ctx": None, "txt": "Did a thing well", "meth": [],
         "tl": [], "dom": [], "t": "2026-11-27T10:00:00Z", "dev": "d-0001", "src": "manual", "conf": 1.0,
         "flags": [], "lang": "en"}
    c.update(kw)
    c["id"] = card_id(c)
    return c


# ---- when the work happened -------------------------------------------------------------------------

def test_log_when_sets_work_date(home, device):
    cli("log", "--raw", "Calibrated a SWAT model for the Damodar basin", "--skill", "swat", "--depth", "3",
        "--when", "2021-06")
    card = next(Outbox(paths.outbox_dir(), device["device_id"]).iter_cards())
    assert card["w"] == "2021-06" and card["t"].startswith("20")   # capture time stays the real time


def test_when_is_validated(home, device):
    res = runner.invoke(app, ["log", "--raw", "Did something useful", "--skill", "x", "--when", "June 2021"])
    assert res.exit_code != 0 and "YYYY" in res.output


def test_linkedin_import_records_work_dates(home, device):
    cli("import-linkedin", str(FIXTURES / "linkedin"), "--no-llm")
    cards = list(Outbox(paths.outbox_dir(), device["device_id"]).iter_cards())
    acme = next(c for c in cards if "hec-ras" in c["s"])
    assert acme["w"] == "2024-03"
    assert acme["t"] > "2026"                                       # recorded now, about work in 2024


# ---- per-skill growth history -----------------------------------------------------------------------

def test_registry_records_depth_milestones_in_work_order():
    cards = [mk(s=["hec-ras"], d=4, w="2025-03", txt="Led flood modelling with HEC-RAS"),
             mk(s=["hec-ras"], d=1, w="2021-05", txt="Ran a HEC-RAS tutorial"),
             mk(s=["hec-ras"], d=3, w="2023-02", txt="Built a 2D HEC-RAS model")]
    reg = build_registry(cards, vault_id="2b7c6f0e-8a8d-4f6a-9a51-0f3e5c8b1d22", epoch=1, rev=1, generated="x")
    e = reg["skills"]["hec-ras"]
    assert e["hist"] == [["2021-05", 1], ["2023-02", 3], ["2025-03", 4]]
    assert e["first"].startswith("2021-05")                          # first by work date, not capture date


# ---- monthly usage reaches the hub ------------------------------------------------------------------

def test_counters_keep_monthly_counts(home):
    c = Counters(home / "counters.json")
    c.bump(["python"], "2026-10-03T10:00:00Z")
    c.bump(["python"], "2026-11-03T10:00:00Z")
    c.bump(["python"], "2026-11-04T10:00:00Z")
    assert Counters(home / "counters.json").get("python")["m"] == {"2026-10": 1, "2026-11": 2}


def test_usage_rollup_syncs_to_hub_and_registry(tmp_path, home):
    drive = tmp_path / "drive"
    hub_home = tmp_path / "hub"
    with as_device(hub_home):
        cli("init", "--name", "hub", "--role", "hub", "--vault", str(tmp_path / "vault"), "--adapter", f"gdrive:{drive}",
            "--yes")
        cli("sync")
    spoke_home = tmp_path / "spoke"
    with as_device(spoke_home):
        cli("init", "--name", "lap", "--role", "spoke", "--adapter", f"gdrive:{drive}", "--yes")
        for _ in range(3):
            cli("log", "--raw", "Wrote a python data tool", "--skill", "python", "--depth", "2")
        cli("sync")
        dev = config.load_device()["device_id"]
        usage_lines = read_jsonl(spoke_home / "outbox" / dev / "usage.jsonl")
        assert usage_lines and usage_lines[-1]["k"] == "usage" and usage_lines[-1]["s"]["python"] == 2
        assert all(c.get("k") != "usage" for c in Outbox(spoke_home / "outbox", dev).iter_cards())
    with as_device(hub_home):
        out = cli("sync")
        assert "quarantined 0" in out
    usage = json.loads((tmp_path / "vault" / "usage.json").read_text(encoding="utf-8"))
    month = next(iter(usage["python"]))
    assert usage["python"][month] == 2
    reg = json.loads((tmp_path / "vault" / "registry.json").read_text(encoding="utf-8"))
    assert reg["skills"]["python"]["months"] == 1 and reg["skills"]["python"]["uses"] == 3   # 1 card + 2 repeats
