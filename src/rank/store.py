from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DEFAULTS = {
    "scale_max": 5,
    "buckets": ["no", "maybe", "yes"],
    "tiers": ["S", "A", "B", "C", "F"],
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: Path, data: dict, now: Callable[[], str] = _utc_now):
        self.path = Path(path)
        self.data = data
        self.now = now
        self.warnings: list[str] = []
        # Reentrant so a public mutator can hold the lock while calling save().
        # The web UI fires several rate calls at once (e.g. tier + rank), which
        # FastAPI runs on a threadpool — serialise mutation + write to avoid both
        # corrupt JSON and a temp-file race.
        self._lock = threading.RLock()

    @classmethod
    def open(
        cls,
        path: Path,
        folder: str,
        defaults: dict,
        now: Callable[[], str] = _utc_now,
    ) -> "Store":
        path = Path(path)
        warnings: list[str] = []
        data: dict | None = None
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(loaded, dict) or "items" not in loaded:
                    raise ValueError("schema mismatch")
                data = loaded
            except Exception as exc:
                bak = path.with_suffix(path.suffix + ".bak")
                path.replace(bak)
                warnings.append(
                    f"Existing {path.name} was corrupt ({exc}); backed up to {bak.name} and started fresh."
                )
                data = None
        if data is None:
            ts = now()
            data = {
                "meta": {
                    "folder": folder,
                    "created": ts,
                    "updated": ts,
                    "modes_run": [],
                    **defaults,
                },
                "items": {},
                "comparisons": [],
            }
        store = cls(path, data, now=now)
        store.warnings = warnings
        return store

    def save(self) -> None:
        with self._lock:
            self.data["meta"]["updated"] = self.now()
            payload = json.dumps(self.data, indent=2, ensure_ascii=False)
            # Unique temp file in the target dir → atomic replace with no
            # collision when two saves overlap.
            fd, tmp = tempfile.mkstemp(
                dir=self.path.parent, prefix=".rank-", suffix=".tmp"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(payload)
                os.replace(tmp, self.path)
            except BaseException:
                if os.path.exists(tmp):
                    os.unlink(tmp)
                raise

    def sync_items(self, filenames: list[str], captions: dict[str, str]) -> None:
        with self._lock:
            present = set(filenames)
            items = self.data["items"]
            for name in filenames:
                entry = items.setdefault(name, {})
                entry["missing"] = False
                if name in captions:
                    entry["caption"] = captions[name]
                elif "caption" not in entry:
                    entry["caption"] = None
            for name, entry in items.items():
                if name not in present:
                    entry["missing"] = True
            self.save()

    def set_field(self, item_id: str, field: str, value) -> None:
        with self._lock:
            self.data["items"].setdefault(item_id, {})[field] = value
            self.save()

    def record_comparison(self, a: str, b: str, winner: str, ts: str) -> None:
        with self._lock:
            self.data["comparisons"].append({"a": a, "b": b, "winner": winner, "ts": ts})
            self.save()

    def add_mode_run(self, mode: str) -> None:
        with self._lock:
            runs = self.data["meta"].setdefault("modes_run", [])
            if mode not in runs:
                runs.append(mode)
            self.save()
