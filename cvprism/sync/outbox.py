"""Append-only per-device outbox (ADR-004): outbox/<device-id>/YYYY-MM.jsonl."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterator


def iter_jsonl(path: Path) -> Iterator[dict]:
    """Yield complete lines only; an unterminated final line is a partial write (SYNC.md F2)."""
    data = Path(path).read_bytes()
    for line in data.split(b"\n")[:-1]:
        line = line.strip()
        if line:
            yield json.loads(line)


class Outbox:
    def __init__(self, root: Path, device_id: str):
        self.dir = Path(root) / device_id
        self.device_id = device_id

    def _file_for(self, t: str) -> Path:
        return self.dir / f"{t[:7]}.jsonl"

    def append(self, card: dict) -> Path:
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self._file_for(card["t"])
        line = (json.dumps(card, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        # Ensure any partial tail from a crash cannot glue onto our line.
        if path.exists() and path.stat().st_size:
            with path.open("rb") as f:
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    line = b"\n" + line
        with path.open("ab") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        return path

    USAGE = "usage.jsonl"
    ACTIVITY = "activity.jsonl"
    ROLLUPS = (USAGE, ACTIVITY)

    def files(self) -> list[Path]:
        """Card files only (YYYY-MM.jsonl)."""
        return sorted(p for p in self.dir.glob("*.jsonl") if p.name not in self.ROLLUPS) if self.dir.is_dir() else []

    def sync_files(self) -> list[Path]:
        """Everything a transport carries: card files plus the usage rollup."""
        extra = [self.dir / n for n in self.ROLLUPS if (self.dir / n).is_file()]
        return self.files() + extra

    def write_usage(self, by_month: dict[str, dict[str, int]], now: str) -> int:
        """Append one line per month whose counts changed since the last line (append-only, ADR-001)."""
        path = self.dir / self.USAGE
        latest: dict[str, dict] = {}
        if path.is_file():
            for row in iter_jsonl(path):
                latest[row.get("m")] = row.get("s") or {}
        lines = []
        for month in sorted(by_month):
            if latest.get(month) != by_month[month]:
                lines.append(json.dumps({"v": 1, "k": "usage", "dev": self.device_id, "m": month,
                                         "s": dict(sorted(by_month[month].items())), "t": now},
                                        separators=(",", ":")) + "\n")
        if lines:
            self.dir.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as f:
                f.write("".join(lines))
        return len(lines)

    def write_activity(self, by_month: dict[str, dict[str, list[str]]], now: str) -> int:
        """Monthly commit rollup {DD: [hash prefixes]}; a line only when a month changed (ADR-021)."""
        path = self.dir / self.ACTIVITY
        latest: dict[str, dict] = {}
        if path.is_file():
            for row in iter_jsonl(path):
                latest[row.get("m")] = row.get("days") or {}
        lines = [json.dumps({"v": 1, "k": "activity", "dev": self.device_id, "m": m, "days": by_month[m], "t": now},
                            separators=(",", ":")) + "\n" for m in sorted(by_month) if latest.get(m) != by_month[m]]
        if lines:
            self.dir.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as f:
                f.write("".join(lines))
        return len(lines)

    def iter_cards(self) -> Iterator[dict]:
        for f in self.files():
            yield from iter_jsonl(f)
