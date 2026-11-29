"""`cvprism demo`: a self-contained showcase on a synthetic person. Touches no device config."""
from __future__ import annotations

import json
import shutil
from importlib import resources
from pathlib import Path

from . import vault
from .compile.build import build_cv
from .compile.jd import build_for_jd
from .hub.merge import read_cards
from .hub.registry import build_registry

ROLES = ("applied-ai", "academic", "hydrodynamics")


def make_demo_vault(root: Path) -> dict:
    vp = Path(root) / "demo-vault"
    if vp.exists():
        shutil.rmtree(vp)
    vid = vault.init_vault(vp)
    src = resources.files("cvprism.data").joinpath("demo")
    for name in ("profile.yaml", "pubs.bib", "cards.jsonl", "sample_jd.txt"):
        (vp / name).write_text(src.joinpath(name).read_text(encoding="utf-8"), encoding="utf-8")
    reg = build_registry(read_cards(vp), vault_id=vid, epoch=1, rev=1, generated=vault.utcnow())
    (vp / "registry.json").write_text(json.dumps(reg, indent=1), encoding="utf-8")
    (vp / "activity.json").write_text(json.dumps(demo_activity(), indent=1), encoding="utf-8")
    return {"v": 1, "device_id": "demo-0000", "name": "demo", "role": "hub", "vault_id": vid,
            "vault_path": str(vp), "extraction": {}, "adapters": []}


def demo_activity(seed: int = 7) -> dict:
    """A plausible year of synthetic commits: personal + office GitHub accounts and an office GitLab."""
    import random
    from datetime import date, timedelta

    rnd = random.Random(seed)
    today = date.today()
    out = {"local": {}, "github": {"ashaverma": {}, "ashaverma-office": {}}}
    for i in range(400):
        d = today - timedelta(days=i)
        work = d.weekday() < 5
        busy = 1.6 if d.month in (3, 4, 10, 11) else 1.0
        for key, p, scale in (("ashaverma-office", 0.75 if work else 0.05, 4), ("ashaverma", 0.2 if work else 0.45, 3),
                              ("local", 0.35 if work else 0.0, 2)):
            if rnd.random() < p:
                n = max(1, int(rnd.expovariate(1 / (scale * busy))))
                bucket = out["local"] if key == "local" else out["github"][key]
                bucket[d.isoformat()] = n
    return out


def run_demo(out: Path, *, use_llm: bool = False, formats: list[str] | None = None) -> list[tuple[str, Path, list[str]]]:
    cfg = make_demo_vault(out)
    results = []
    for role in ROLES:
        r = build_cv(cfg, role, use_llm=use_llm, formats=formats)
        results.append((role, r.out_dir, r.log))
    jd = Path(cfg["vault_path"]) / "sample_jd.txt"
    r = build_for_jd(cfg, str(jd), use_llm=use_llm, formats=formats)
    results.append(("job posting (sample_jd.txt)", r.out_dir, r.log))
    from . import cloud

    cfg["cloud"] = {"folder": str(Path(out) / "CV Prism"), "formats": formats or ["pdf", "docx", "md"]}
    results.append(("cloud folder (as it would look in Google Drive)", Path(out) / "CV Prism", cloud.update(cfg)))
    return results
